import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.modules.module import RigModule

from rigging.parts.control import Control
from rigging.parts.ikfk import IKFK
from rigging.parts.footroll import FootRoll

from rigging.utils import math
from rigging.utils.connect import matrix_constraint, connect, constraint
from rigging.utils.attribute import add_attribute
from rigging.utils.common import create_node


# foot guide up axis (world up), the roll pivots rotate around the remaining axis (z)
FOOT_UP_AXIS = '+x'
# IK foot control rotation per side (the right control also gets a -1 y scale, see build())
FOOT_IK_ROTATION = {'l': [-90.0, 0.0, 0.0], 'r': [90.0, 0.0, 180.0]}


def pivot_control(module, sub, pivot, parent):
    """ Foot roll pivot control (eg. heel, tip) oriented like the IK foot control (behavior mirrored on the right
    side), the foot roll pivot is reparented under it and keeps its own orientation. Shared by the Foot and
    Hoof modules.

    The pivot control translate (control space) drives the foot roll pivot rotate/scale pivots, converted
    to the foot roll pivot space.

    Args:
        module (RigModule): Module the control is named after (see RigModule.sub_name()).
        sub (str): Sub part name ('heel', 'tip').
        pivot (Base): Foot roll pivot (footroll.heel, footroll.tip).
        parent (str): Control parent.

    Returns:
        Control: Pivot control.
    """
    matrix = math.create_matrix(translation=math.translation_from_matrix(math.get_matrix(pivot.top)),
                                rotation=FOOT_IK_ROTATION['r' if module.side == 'r' else 'l'])
    ctrl = Control(module.sub_name(sub),
                   matrix,
                   parent=parent,
                   lock_r='',
                   lock_t='xyz',
                   lock_s='xyz',
                   shape_type='joint',
                   size=3.0,
                   line_width=1.0,
                   pivot_ctrl=True,
                   mirror_axis='y' if module.side == 'r' else None)

    cmds.parent(pivot.top, ctrl.bottom, absolute=True)

    # control space position -> foot roll pivot space (the pivot top doesn't move under the control)
    pivot_space = create_node('vectorProduct', module.sub_name(sub), add_to_tags='pvt')
    cmds.setAttr(pivot_space + '.operation', 4)
    local = om.MMatrix(cmds.xform(pivot.top, query=True, matrix=True, objectSpace=True))
    cmds.setAttr(pivot_space + '.matrix', list(local.inverse()), type='matrix')
    cmds.connectAttr(ctrl.pvt + '.translate', pivot_space + '.input1')
    cmds.connectAttr(pivot_space + '.output', pivot.ofs + '.rotatePivot')
    cmds.connectAttr(pivot_space + '.output', pivot.ofs + '.scalePivot')
    return ctrl


class Foot(RigModule):
    """IK/FK foot module with foot roll setup.

    The default inputs follow the Limb 'leg' preset (leg_l: FK foot driver and foot roll chain end).

    Every control is named after the module (eg. footBall_l_fk_ctrl, footHeel_l_ctrl), so several feet per
    side (eg. footFront_l, footBack_l) don't collide.

    Args:
        name (str): Module name.
        inputs (dict): 'foot_fk' drives the FK foot control, 'foot_ik' the IK foot control,
            'foot_ik_driver_position' the IK side position of the IKFK blend.
        matrices (dict): 'foot', 'foot_ik' and 'ball' matrices, optional 'heel' and 'tip' foot roll pivots
            (positions used, default to heel_offset/tip_offset along the foot on the ground).
        spaces (dict): Space names and drivers for the IK foot control.
        parent (str): Module top group parent.
        ikfk (str): IKFK blend attribute (eg. 'global_ctrl.l_leg').
        heel_offset (float): Heel pivot offset along the foot, used without a 'heel' matrix.
        tip_offset (float): Toe tip pivot offset along the foot, used without a 'tip' matrix.
        aim_axis (str): Foot aim axis (toward the ball).
        up_axis (str): Foot roll ankle up vector axis (the foot side axis, z with the guides).
    """
    def __init__(self, 
                 name='foot_l', 
                 inputs={'foot_fk' : 'foot_l_fk_srt',
                         'foot_ik' : 'main_space',
                         'foot_ik_driver_position' : 'leg_03_l_ik_footroll_jnt'},
                 matrices={'foot' : om.MMatrix(),
                           'foot_ik':om.MMatrix(),
                           'ball' : om.MMatrix()},
                 spaces={'pelvis' : 'pelvis_ctrl',
                         'body' : 'body_ctrl', 
                         'global': 'main_space'},
                 parent='rig_grp',
                 ikfk='global_ctrl.l_leg',
                 heel_offset=-6.0, 
                 tip_offset=6.0, 
                 aim_axis='-y', 
                 up_axis='+z',
                 **kwargs):
        
        self.ikfk = ikfk
        self.output = None
        super(Foot, self).__init__(name=name, 
                                   inputs=inputs, 
                                   matrices=matrices, 
                                   parent=parent,
                                   spaces=spaces,
                                   heel_offset=heel_offset, 
                                   tip_offset=tip_offset, 
                                   aim_axis=aim_axis, 
                                   up_axis=up_axis,  
                                   **kwargs)

    def guide_spec(self, **guide_options):
        # the foot aims its aim_axis at the ball with +x up, so its z axis points sideways: the foot roll pivots
        # rotate around z. The IK control orientation is set in set_matrices()
        return [{'key': 'foot', 'position': (10.0, 9.0, -2.0), 'aim': 'ball', 'up': '+y',
                 'aim_axis': self.build_kwargs['aim_axis'], 'up_axis': FOOT_UP_AXIS, 'size': 3.0},
                {'key': 'ball', 'position': (10.0, 2.0, 12.0), 'parent': 'foot', 'orient': 'parent', 'size': 2.0},
                # foot roll pivots, on the ground (only their positions are used)
                {'key': 'heel', 'position': (10.0, 0.0, -8.0), 'parent': 'foot', 'orient': 'world', 'size': 1.5},
                {'key': 'tip', 'position': (10.0, 0.0, 19.0), 'parent': 'ball', 'orient': 'world', 'size': 1.5},
                {'key': 'foot_ik', 'source': 'foot', 'orient': 'world'}]

    def outputs(self):
        return {'output': self.node_name(index=1, tags='ikfk'),
                'ball output': self.node_name(index=2, tags='ikfk'),
                'ankle': self.node_name(tags='ankle'),
                'fk': self.node_name(tags='fk', suffix='ctrl'),
                'ik': self.node_name(tags='ik', suffix='ctrl'),
                'roll': self.node_name(tags='roll', suffix='ctrl', tags_first=True),
                'bank': self.node_name(tags='bk1', suffix='ctrl', tags_first=True),
                'heel': self.node_name(part=self.sub_part('heel'), suffix='ctrl'),
                'tip': self.node_name(part=self.sub_part('tip'), suffix='ctrl'),
                'ball fk': self.node_name(part=self.sub_part('ball'), tags='fk', suffix='ctrl'),
                'ball ik': self.node_name(part=self.sub_part('ball'), tags='ik', suffix='ctrl')}

    def set_matrices(self, matrices):
        # IK control: world aligned (+z up, +y back) at the ankle, behavior mirrored on the right side
        matrices = dict(matrices)
        if 'foot_ik' in matrices:
            rotation = FOOT_IK_ROTATION['r' if self.side == 'r' else 'l']
            matrices['foot_ik'] = math.create_matrix(translation=math.translation_from_matrix(matrices['foot_ik']),
                                                     rotation=rotation)
        self.module_matrices = matrices

    def _pivot_position(self, key):
        """ Foot roll pivot position from the optional 'heel'/'tip' matrices, None uses the offsets. """
        matrix = self.module_matrices.get(key)
        return math.translation_from_matrix(matrix) if matrix is not None else None

    def _pivot_control(self, sub, pivot, parent):
        """ Foot roll pivot control (heel, tip), see pivot_control(). """
        return pivot_control(self, sub, pivot, parent)

    def build(self, **kwargs):
        # module ik/fk groups visibility follows the IKFK blend
        cmds.connectAttr(self.ikfk, '{}.ik'.format(self.top_group))
        cmds.connectAttr(self.ikfk + 'Reversed', '{}.fk'.format(self.top_group))

        # control color
        ctrl_color = [0.2, 0.2, 1.0]
        if self.side == 'r':
           ctrl_color = [1.0, 0.3, 0.3]

        # foot roll controls syntax list
        syntax_list = ['namespace', 'part', 'tags', 'partindex', 'index', 'side', 'suffix']

        # Calculating important matrices
        ball_mtx = math.get_align_matrix(self.module_matrices['foot'], self.module_matrices['ball'])
        ball_ik_mtx = math.get_align_matrix(ball_mtx, self.module_matrices['ball'], source_aim='+z', source_up='+y', target_aim='+x', target_up='+y')

        # Building controls
        
        
        ### FK CONTROLS ###
        # FK foot control
        foot_fk_name = self.namer.create_name(add_to_tags='fk_tmp')
        foot_fk_ctrl = Control(foot_fk_name, 
                               self.module_matrices['foot'],
                               parent=self.hierarchy['fk'],
                               lock_t='xyz',
                               lock_s='xyz',
                               shape_up='+x', 
                               shape_aim='+z', 
                               size=7.0, 
                               line_width=3.0)


        matrix_constraint(self.inputs['foot_fk'], foot_fk_ctrl.top, store=True)
        
        # FK ball control
        ball_fk_ctrl = Control(self.sub_name('ball'), 
                               ball_mtx,
                               parent=foot_fk_ctrl.bottom,
                               add_to_tags=['fk'],
                               lock_r='',
                               lock_t='xyz',
                               lock_s='xyz',
                               shape_up='+y', 
                               shape_aim='+z', 
                               size=6.0, 
                               line_width=3.0)
        
        self.module_ctrls.extend([foot_fk_ctrl.ctrl, ball_fk_ctrl.ctrl])
        
        # Building foot roll setup
        footroll = FootRoll(self.name, 
                            self.module_matrices['foot'], 
                            ball_mtx, 
                            parent=self.hierarchy['ik'], 
                            heel_offset=kwargs['heel_offset'], 
                            tip_offset=kwargs['tip_offset'], 
                            aim_axis=kwargs['aim_axis'], 
                            up_axis=kwargs['up_axis'],
                            heel_position=self._pivot_position('heel'),
                            tip_position=self._pivot_position('tip'))
        
        matrix_constraint(self.inputs['foot_ik_driver_position'], footroll.foot.top, attr='t', store=True)
        
        ### IK CONTROLS ###
        # IK foot control
        foot_ik_ctrl = Control(self.name, 
                               self.module_matrices['foot_ik'],
                               parent=self.hierarchy['ik'],
                               add_to_tags=['ik'],
                               lock_s='xyz',
                               shape_type='cube',
                               size=10.0, 
                               line_width=3.0,
                               space_names=self.spaces.keys(),
                               space_drivers=self.spaces.values(),
                               mirror_axis='y' if self.side == 'r' else None)
        
        matrix_constraint(foot_ik_ctrl.ctrl, footroll.foot.top, attr='rs')
        
        constraint(self.inputs['foot_ik'], foot_ik_ctrl.top, type='parentConstraint', store=True)
        constraint(self.inputs['foot_ik'], foot_ik_ctrl.top, type='scaleConstraint', store=True)

        # Foot Roll control
        footroll_ctrl = Control(self.name, 
                                self.module_matrices['foot'],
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
                                
        add_attribute(footroll_ctrl.ctrl, 'footroll_angle', dv=30.0, min=0.0)
        cmds.connectAttr('{}.rz'.format(footroll_ctrl.ctrl), '{}.footroll'.format(footroll.foot.top))
        cmds.connectAttr('{}.footroll_angle'.format(footroll_ctrl.ctrl), '{}.footroll_angle'.format(footroll.foot.top))

        # Foot bk control
        foot_bk_ctrl = Control(self.name, 
                               ball_mtx,
                               parent=footroll.ball.bottom,
                               add_to_tags=['bk1'],
                               syntax_list=syntax_list,
                               lock_r='',
                               lock_t='xyz',
                               lock_s='xyz',
                               shape_type='cube',
                               shape_up='+x', 
                               shape_aim='+z',
                               rgb_color=ctrl_color,
                               size=6.0, 
                               line_width=2.0)
        
        
        # Heel and tip controls, oriented like the IK foot control
        heel_ctrl = self._pivot_control('heel', footroll.heel, footroll.foot.top)
        tip_ctrl = self._pivot_control('tip', footroll.tip, footroll.heel.bottom)
        
        # IK ball control
        ball_ik_ctrl = Control(self.sub_name('ball'), 
                               ball_ik_mtx,
                               parent=footroll.tip.bottom,
                               add_to_tags=['ik'],
                               lock_r='',
                               lock_t='xyz',
                               lock_s='xyz',
                               size=6.0, 
                               line_width=3.0)
        
        # reparenting footroll ankle zero under ball bk1 control
        cmds.parent(footroll.ankle.top, foot_bk_ctrl.bottom, r=True)
        
        self.module_ctrls.extend([foot_ik_ctrl.ctrl, 
                                  ball_ik_ctrl.ctrl, 
                                  footroll_ctrl.ctrl, 
                                  foot_bk_ctrl.ctrl, 
                                  heel_ctrl.ctrl, 
                                  tip_ctrl.ctrl])

        # Build IKFK setup
        foot_ikfk = IKFK(self.name,
                         [self.module_matrices['foot'],
                         ball_mtx],
                         attr_obj=self.ikfk.split('.')[0],
                         blend_attr=self.ikfk.split('.')[-1],
                         parent=self.hierarchy['ikfk'],
                         driverA_tags='fk_tmp',
                         driverB_tags='ik_tmp',
                         driven_tags='ikfk_tmp')


        matrix_constraint(footroll.ankle.bottom, foot_ikfk.driverB.top)
        matrix_constraint(ball_ik_ctrl.ctrl, foot_ikfk.driverB.bottom)

        matrix_constraint(foot_fk_ctrl.ctrl, foot_ikfk.driverA.top)
        matrix_constraint(ball_fk_ctrl.ctrl, foot_ikfk.driverA.bottom)

        self.output = foot_ikfk.driven.top
        
        
        