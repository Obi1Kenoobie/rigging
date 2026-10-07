import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.modules.module import RigModule

from rigging.parts.control import Control
from rigging.parts.ikfk import IKFK
from rigging.parts.footroll import FootRoll

from rigging.utils import math
from rigging.utils.connect import matrix_constraint, connect, constraint
from rigging.utils.attribute import add_attribute


class Foot(RigModule):
    """IK/FK foot module with foot roll setup.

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
        aim_axis (str): Foot aim axis.
        up_axis (str): Foot up axis.
    """
    def __init__(self, 
                 name='foot_l', 
                 inputs={'foot_fk' : 'lowerleg_l_fk_ctrl',
                         'foot_ik' : 'body_offset_ctrl',
                         'foot_ik_driver_position' : 'leg_03_l_ikfk_srt'}, 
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
        # the foot aims its aim_axis at the ball and its up_axis up, the IK control is world aligned at the ankle
        return [{'key': 'foot', 'position': (10.0, 9.0, -2.0), 'aim': 'ball', 'up': '+y',
                 'aim_axis': self.build_kwargs['aim_axis'], 'up_axis': self.build_kwargs['up_axis'], 'size': 3.0},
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

    def _pivot_position(self, key):
        """ Foot roll pivot position from the optional 'heel'/'tip' matrices, None uses the offsets. """
        matrix = self.module_matrices.get(key)
        return math.translation_from_matrix(matrix) if matrix is not None else None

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
                               space_drivers=self.spaces.values())
        
        # mirroring fix cus Maya doesn't like scaling the way I tell it to
        if self.side == 'r':
            cmds.setAttr('{}.scaleY'.format(foot_ik_ctrl.top), -1.0)
        
        matrix_constraint(foot_ik_ctrl.ctrl, footroll.foot.top, attr='rs')
        
        constraint(self.inputs['foot_ik'], foot_ik_ctrl.top, type='parentConstraint', store=True)
        constraint(self.inputs['foot_ik'], foot_ik_ctrl.top, type='scaleConstraint', store=True)

        # Foot Roll control
        footroll_ctrl = Control(self.name, 
                                self.module_matrices['foot'],
                                parent=footroll.ankle.bottom,
                                add_to_tags=['roll'],
                                syntax_list=syntax_list,
                                lock_r='',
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
        
        
        # Heel Control
        heel_ctrl = Control(self.sub_name('heel'), 
                             math.get_matrix(footroll.heel.top),
                            parent=footroll.foot.top,
                            lock_r='',
                            lock_t='xyz',
                            lock_s='xyz',
                            shape_type='joint',
                            shape_up='+x', 
                            shape_aim='+z', 
                            size=3.0,
                            line_width=1.0,
                            pivot_ctrl=True)
        
        # connecting heel pivot control to footroll ofs pivot 
        cmds.connectAttr('{}.translate'.format(heel_ctrl.pvt), '{}.rotatePivot'.format(footroll.heel.ofs))
        cmds.connectAttr('{}.translate'.format(heel_ctrl.pvt), '{}.scalePivot'.format(footroll.heel.ofs))
        
        # reparenting footroll heel zero under heel control
        cmds.parent(footroll.heel.top, heel_ctrl.bottom, a=True)
        
        # Tip Control
        tip_ctrl = Control(self.sub_name('tip'), 
                            math.get_matrix(footroll.tip.top),
                            parent=footroll.heel.bottom,
                            lock_r='',
                            lock_t='xyz',
                            lock_s='xyz',
                            shape_type='joint',
                            size=3.0, 
                            line_width=1.0,
                            pivot_ctrl=True)
        
        # reparenting footroll tip zero under tip control
        cmds.parent(footroll.tip.top, tip_ctrl.bottom, a=True)
        
        # connecting tip pivot control to footroll ofs pivot 
        cmds.connectAttr('{}.translate'.format(tip_ctrl.pvt), '{}.rotatePivot'.format(footroll.tip.ofs))
        cmds.connectAttr('{}.translate'.format(tip_ctrl.pvt), '{}.scalePivot'.format(footroll.tip.ofs))
        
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
        
        
        