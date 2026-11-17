import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.modules.module import RigModule
from rigging.modules.extremity.foot import FOOT_IK_ROTATION, pivot_control

from rigging.parts.base import Base
from rigging.parts.control import Control
from rigging.parts.ikfk import IKFK
from rigging.parts.footroll import FootRoll

from rigging.utils import math
from rigging.utils.connect import matrix_constraint, constraint
from rigging.utils.attribute import add_attribute
from rigging.utils.common import create_node


# like the Foot guides: x toward world up, the aim axis down the bone, z sideways (the roll axis)
HOOF_AIM_AXIS = '-y'
HOOF_UP_AXIS = '+x'
# hoof rim pivots, on the ground (only their positions are used)
HOOF_PIVOTS = ('toe', 'heel', 'bank_in', 'bank_out')


class Hoof(RigModule):
    """IK/FK hoof module (horse front or hind hoof): pastern and hoof bones with hoof roll and bank.

    The pastern goes from the fetlock to the coffin joint, the hoof from the coffin joint to the toe. The foot
    roll (see FootRoll) uses the fetlock as ankle, the coffin joint as ball and the toe as tip: a negative roll
    first rotates the pastern over the coffin joint (the hoof stays planted, the fetlock rises) until
    'rollAngle', then the hoof breaks over at the toe. A positive roll rocks back on the heel. 'bank' tilts the
    hoof on its outer (positive) or inner (negative) rim, the same way on both sides.

    Controls, named after the module (eg. hoofFront_l):
        - hoofFront_l_ik_ctrl: IK control, world aligned on the ground under the hoof (sole center).
        - hoofFront_roll_l_ctrl: rotate z drives the roll, 'rollAngle' and 'bank' attributes.
        - hoofFrontHeel_l_ctrl, hoofFrontToe_l_ctrl: roll pivots, their pivot controls move them.
        - hoofFront_pastern_l_ctrl: rotates the fetlock around the coffin joint (fetlock sink).
        - hoofFrontCoffin_l_ik_ctrl: rotates the hoof around the coffin joint.
        - hoofFront_l_fk_ctrl, hoofFrontCoffin_l_fk_ctrl: FK pastern and hoof.

    The default inputs follow the QuadrupedFrontLimb defaults (legFront_l: FK fetlock driver and foot roll chain
    end), the leg IK end is driven by the fetlock (the 'ankle' output, hoofFront_l_ankle_srt).

    Args:
        name (str): Module name.
        inputs (dict): 'hoof_fk' drives the FK pastern control, 'hoof_ik' the IK hoof control,
            'hoof_ik_driver_position' the fetlock position of the IK side (the leg foot roll chain end).
        matrices (dict): 'fetlock' and 'coffin' matrices, 'toe', 'heel', 'bank_in' and 'bank_out' hoof rim
            pivots (positions used).
        spaces (dict): Space names and drivers for the IK hoof control.
        parent (str): Module top group parent.
        ikfk (str): IKFK blend attribute (eg. 'global_ctrl.l_legFront').
        roll_angle (float): Default 'rollAngle' attribute value, the pastern rotation before the hoof breaks
            over at the toe.
    """
    def __init__(self,
                 name='hoofFront_l',
                 inputs={'hoof_fk': 'fetlockFront_l_fk_srt',
                         'hoof_ik': 'main_space',
                         'hoof_ik_driver_position': 'legFront_04_l_ik_footroll_jnt'},
                 matrices={'fetlock': om.MMatrix(),
                           'coffin': om.MMatrix(),
                           'toe': om.MMatrix(),
                           'heel': om.MMatrix(),
                           'bank_in': om.MMatrix(),
                           'bank_out': om.MMatrix()},
                 spaces={'chest': 'chest_ctrl',
                         'body': 'body_ctrl',
                         'global': 'main_space'},
                 parent='rig_grp',
                 ikfk='global_ctrl.l_legFront',
                 roll_angle=20.0,
                 **kwargs):

        self.ikfk = ikfk
        self.roll_angle = roll_angle
        self.output = None
        super(Hoof, self).__init__(name=name,
                                   inputs=inputs,
                                   matrices=matrices,
                                   parent=parent,
                                   spaces=spaces,
                                   **kwargs)

    def guide_spec(self, **guide_options):
        # the pastern and hoof aim down their -y axis with +x up, so their z axis points sideways: the roll
        # pivots rotate around z. Default positions from the horse example front hoof (rigging/examples/horse_test.ma)
        bone = {'up': '+y', 'aim_axis': HOOF_AIM_AXIS, 'up_axis': HOOF_UP_AXIS}
        return [dict(bone, key='fetlock', position=(15.2, 18.8, 56.4), aim='coffin', size=3.0),
                dict(bone, key='coffin', position=(15.2, 11.1, 61.5), parent='fetlock', aim='toe', size=2.0),
                {'key': 'toe', 'position': (15.2, 0.0, 72.5), 'parent': 'coffin', 'orient': 'world', 'size': 1.5},
                {'key': 'heel', 'position': (15.2, 0.0, 57.5), 'parent': 'coffin', 'orient': 'world', 'size': 1.5},
                {'key': 'bank_in', 'position': (9.8, 0.0, 65.0), 'parent': 'coffin', 'orient': 'world', 'size': 1.5},
                {'key': 'bank_out', 'position': (23.3, 0.0, 65.0), 'parent': 'coffin', 'orient': 'world', 'size': 1.5}]

    def outputs(self):
        return {'output': self.node_name(index=1, tags='ikfk'),
                'hoof output': self.node_name(index=2, tags='ikfk'),
                'ankle': self.node_name(tags='ankle'),
                'fk': self.node_name(tags='fk', suffix='ctrl'),
                'ik': self.node_name(tags='ik', suffix='ctrl'),
                'roll': self.node_name(tags='roll', suffix='ctrl', tags_first=True),
                'pastern': self.node_name(tags='pastern', suffix='ctrl', tags_first=True),
                'heel': self.node_name(part=self.sub_part('heel'), suffix='ctrl'),
                'toe': self.node_name(part=self.sub_part('toe'), suffix='ctrl'),
                'coffin fk': self.node_name(part=self.sub_part('coffin'), tags='fk', suffix='ctrl'),
                'coffin ik': self.node_name(part=self.sub_part('coffin'), tags='ik', suffix='ctrl')}

    def _position(self, key):
        return math.translation_from_matrix(self.module_matrices[key])

    def _bank_pivots(self, parent, bank_attr):
        """ Bank pivots on the hoof rim (inner > outer), oriented like the IK hoof control: a positive y
        rotation around the outer pivot lifts the inner rim on both sides (behavior mirrored orientation).
        Positive bank values rotate the outer pivot, negative ones the inner pivot.

        Args:
            parent (str): Inner pivot parent.
            bank_attr (str): Bank attribute plug.

        Returns:
            Base: Outer pivot, the heel goes under its bottom.
        """
        side = 'r' if self.side == 'r' else 'l'
        clamp = create_node('clamp', self.name, add_to_tags='bank')
        cmds.setAttr(clamp + '.maxR', 360.0)
        cmds.setAttr(clamp + '.minG', -360.0)
        cmds.connectAttr(bank_attr, clamp + '.inputR')
        cmds.connectAttr(bank_attr, clamp + '.inputG')
        for key, channel in (('bank_in', 'G'), ('bank_out', 'R')):
            matrix = math.create_matrix(translation=self._position(key), rotation=FOOT_IK_ROTATION[side])
            pivot = Base(self.name, matrix, parent=parent, obj=False, ofs=True, add_to_tags=key.split('_'))
            cmds.connectAttr(clamp + '.output' + channel, pivot.ofs + '.rotateY')
            parent = pivot.bottom
        return pivot

    def build(self, **kwargs):
        # module ik/fk groups visibility follows the IKFK blend
        cmds.connectAttr(self.ikfk, '{}.ik'.format(self.top_group))
        cmds.connectAttr(self.ikfk + 'Reversed', '{}.fk'.format(self.top_group))

        side = 'r' if self.side == 'r' else 'l'
        mirror_axis = 'y' if side == 'r' else None
        ctrl_color = [1.0, 0.3, 0.3] if side == 'r' else [0.2, 0.2, 1.0]

        # foot roll controls syntax list
        syntax_list = ['namespace', 'part', 'tags', 'partindex', 'index', 'side', 'suffix']

        fetlock_mtx = self.module_matrices['fetlock']
        coffin_mtx = self.module_matrices['coffin']
        # coffin joint position with the fetlock orientation, the foot roll pivots orientation
        coffin_roll_mtx = math.get_align_matrix(fetlock_mtx, coffin_mtx)

        ### FK CONTROLS ###
        pastern_fk_ctrl = Control(self.namer.create_name(add_to_tags='fk_tmp'),
                                  fetlock_mtx,
                                  parent=self.hierarchy['fk'],
                                  lock_t='xyz',
                                  lock_s='xyz',
                                  shape_up='+y',
                                  shape_aim='+z',
                                  size=7.0,
                                  line_width=3.0)

        matrix_constraint(self.inputs['hoof_fk'], pastern_fk_ctrl.top, store=True)

        coffin_fk_ctrl = Control(self.sub_name('coffin'),
                                 coffin_mtx,
                                 parent=pastern_fk_ctrl.bottom,
                                 add_to_tags=['fk'],
                                 lock_t='xyz',
                                 lock_s='xyz',
                                 shape_up='+y',
                                 shape_aim='+z',
                                 size=8.0,
                                 line_width=3.0)

        self.module_ctrls.extend([pastern_fk_ctrl.ctrl, coffin_fk_ctrl.ctrl])

        ### HOOF ROLL ###
        # right side matrices are behavior mirrored: their +y points down the pastern
        footroll = FootRoll(self.name,
                            fetlock_mtx,
                            coffin_roll_mtx,
                            parent=self.hierarchy['ik'],
                            aim_axis='+y' if side == 'r' else HOOF_AIM_AXIS,
                            up_axis='+z',
                            heel_position=self._position('heel'),
                            tip_position=self._position('toe'))

        matrix_constraint(self.inputs['hoof_ik_driver_position'], footroll.foot.top, attr='t', store=True)

        ### IK CONTROLS ###
        # IK hoof control, world aligned at the sole center
        sole = sum((self._position(key) for key in HOOF_PIVOTS), om.MVector()) / len(HOOF_PIVOTS)
        hoof_ik_ctrl = Control(self.name,
                               math.create_matrix(translation=[sole.x, sole.y, sole.z], rotation=FOOT_IK_ROTATION[side]),
                               parent=self.hierarchy['ik'],
                               add_to_tags=['ik'],
                               lock_s='xyz',
                               shape_type='square',
                               shape_up='+z',
                               shape_aim='+y',
                               size=18.0,
                               line_width=3.0,
                               space_names=self.spaces.keys(),
                               space_drivers=self.spaces.values(),
                               mirror_axis=mirror_axis)

        matrix_constraint(hoof_ik_ctrl.ctrl, footroll.foot.top, attr='rs')

        constraint(self.inputs['hoof_ik'], hoof_ik_ctrl.top, type='parentConstraint', store=True)
        constraint(self.inputs['hoof_ik'], hoof_ik_ctrl.top, type='scaleConstraint', store=True)

        # Hoof roll control
        roll_ctrl = Control(self.name,
                            fetlock_mtx,
                            parent=footroll.ankle.bottom,
                            add_to_tags=['roll'],
                            syntax_list=syntax_list,
                            # rotate z drives the roll
                            lock_r='xy',
                            lock_t='xyz',
                            lock_s='xyz',
                            shape_type='joint',
                            shape_up='+x',
                            shape_aim='+z',
                            rgb_color=ctrl_color,
                            size=6.0,
                            line_width=2.0)

        add_attribute(roll_ctrl.ctrl, 'rollAngle', dv=self.roll_angle, min=0.0)
        add_attribute(roll_ctrl.ctrl, 'bank')
        cmds.connectAttr('{}.rz'.format(roll_ctrl.ctrl), '{}.footroll'.format(footroll.foot.top))
        cmds.connectAttr('{}.rollAngle'.format(roll_ctrl.ctrl), '{}.footroll_angle'.format(footroll.foot.top))

        # Bank pivots between the IK control and the heel
        bank_out = self._bank_pivots(footroll.foot.bottom, '{}.bank'.format(roll_ctrl.ctrl))

        # Heel and toe controls, oriented like the IK hoof control
        heel_ctrl = pivot_control(self, 'heel', footroll.heel, bank_out.bottom)
        toe_ctrl = pivot_control(self, 'toe', footroll.tip, footroll.heel.bottom)

        # Pastern control: the fetlock rotates around the coffin joint
        pastern_ctrl = Control(self.name,
                               coffin_roll_mtx,
                               parent=footroll.ball.bottom,
                               add_to_tags=['pastern'],
                               syntax_list=syntax_list,
                               lock_t='xyz',
                               lock_s='xyz',
                               shape_type='cube',
                               shape_up='+x',
                               shape_aim='+z',
                               rgb_color=ctrl_color,
                               size=5.0,
                               line_width=2.0)

        # reparenting footroll ankle zero under the pastern control
        cmds.parent(footroll.ankle.top, pastern_ctrl.bottom, r=True)

        # IK coffin control: the hoof rotates around the coffin joint
        coffin_ik_ctrl = Control(self.sub_name('coffin'),
                                 coffin_mtx,
                                 parent=footroll.tip.bottom,
                                 add_to_tags=['ik'],
                                 lock_t='xyz',
                                 lock_s='xyz',
                                 shape_up='+y',
                                 shape_aim='+z',
                                 size=8.0,
                                 line_width=3.0)

        self.module_ctrls.extend([hoof_ik_ctrl.ctrl,
                                  coffin_ik_ctrl.ctrl,
                                  roll_ctrl.ctrl,
                                  pastern_ctrl.ctrl,
                                  heel_ctrl.ctrl,
                                  toe_ctrl.ctrl])

        # Build IKFK setup
        hoof_ikfk = IKFK(self.name,
                         [fetlock_mtx, coffin_mtx],
                         attr_obj=self.ikfk.split('.')[0],
                         blend_attr=self.ikfk.split('.')[-1],
                         parent=self.hierarchy['ikfk'],
                         driverA_tags='fk_tmp',
                         driverB_tags='ik_tmp',
                         driven_tags='ikfk_tmp')

        matrix_constraint(footroll.ankle.bottom, hoof_ikfk.driverB.top)
        matrix_constraint(coffin_ik_ctrl.ctrl, hoof_ikfk.driverB.bottom)

        matrix_constraint(pastern_fk_ctrl.ctrl, hoof_ikfk.driverA.top)
        matrix_constraint(coffin_fk_ctrl.ctrl, hoof_ikfk.driverA.bottom)

        self.output = hoof_ikfk.driven.top
