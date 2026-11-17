import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.modules.module import RigModule

from rigging.parts.control import Control
from rigging.parts.ikfk import IKFK

from rigging.utils import math
from rigging.utils.connect import matrix_constraint, connect, constraint



class Hand(RigModule):
    """IK/FK hand module. The blended hand transform is stored in self.output.

    Args:
        name (str): Module name.
        inputs (dict): 'hand_fk' drives the FK hand control, 'hand_ik' the IK hand control,
            'hand_ik_driver_position' the IK side position of the IKFK blend.
        matrices (dict): 'hand' matrix.
        spaces (dict): Space names and drivers for the IK hand control.
        parent (str): Module top group parent.
        ikfk (str): IKFK blend attribute (eg. 'global_ctrl.l_arm').
    """
    def __init__(self, 
                 name='hand_l', 
                 inputs={'hand_fk' : 'lowerarm_l_fk_ctrl', 
                         'hand_ik' : 'body_ctrl',
                         'hand_ik_driver_position' : 'arm_03_l_ikfk_srt'}, 
                 matrices={'hand' : om.MMatrix()},
                 spaces={'clavicle' : 'clavicle_l_ctrl', 
                         'body' : 'body_ctrl', 
                         'global': 'main_space'},
                 parent='rig_grp',
                 ikfk='global_ctrl.l_arm',
                 **kwargs):
        
        self.ikfk = ikfk
        self.output = None
        super(Hand, self).__init__(name=name, 
                                   inputs=inputs, 
                                   matrices=matrices, 
                                   parent=parent,
                                   spaces=spaces, 
                                   **kwargs)

    def guide_spec(self, **guide_options):
        # hand aims +x at the end guide, +y points back like the arm bend
        return [{'key': 'hand', 'position': (70.0, 145.0, -2.0), 'up': '-z', 'size': 3.0},
                {'key': 'hand_end', 'position': (80.0, 145.0, -2.0), 'parent': 'hand', 'output': False, 'size': 1.5}]

    def outputs(self):
        return {'output': self.node_name(index=1, tags='ikfk'),
                'fk': self.node_name(tags='fk', suffix='ctrl'),
                'ik': self.node_name(tags='ik', suffix='ctrl'),
                'ik output': self.node_name(index=1, tags='ik'),
                'fk output': self.node_name(index=1, tags='fk')}

    def build(self, **kwargs):
        # module ik/fk groups visibility follows the IKFK blend
        cmds.connectAttr(self.ikfk, '{}.ik'.format(self.top_group))
        cmds.connectAttr(self.ikfk + 'Reversed', '{}.fk'.format(self.top_group))

        # Building controls
        
        # FK hand control
        hand_fk_name = self.namer.create_name(add_to_tags='fk_tmp')
        hand_fk_ctrl = Control(hand_fk_name, 
                               self.module_matrices['hand'],
                               parent=self.hierarchy['fk'],
                               lock_t='xyz',
                               lock_s='xyz',
                               shape_up='+x', 
                               shape_aim='+z', 
                               size=7.0, 
                               line_width=3.0)


        matrix_constraint(self.inputs['hand_fk'], hand_fk_ctrl.top, store=True)

        self.module_ctrls.append(hand_fk_ctrl.ctrl)

        # IK hand control, behavior mirrored on the right side: the right guide axes are the left ones mirrored
        # and negated (mirrored rotations only), turned 180 degrees around z with a -1 z scale its axes are the
        # left ones mirrored, so translations mirror too (the constraints it drives keep their offset)
        hand_ik_mtx = self.module_matrices['hand']
        if self.side == 'r':
            hand_ik_mtx = math.create_matrix(rotation=[0.0, 0.0, 180.0]) * hand_ik_mtx
        hand_ik_name = self.namer.create_name(add_to_tags='ik_tmp')
        hand_ik_ctrl = Control(hand_ik_name,
                               hand_ik_mtx,
                               parent=self.hierarchy['ik'],
                               lock_s='xyz',
                               shape_type='cube',
                               size=8.0,
                               line_width=3.0,
                               space_names=self.spaces.keys(),
                               space_drivers=self.spaces.values(),
                               mirror_axis='z' if self.side == 'r' else None)
        
        matrix_constraint(self.inputs['hand_ik'], hand_ik_ctrl.top, store=True)
        self.module_ctrls.append(hand_ik_ctrl.ctrl)
        # Build IKFK setup
        hand_ikfk = IKFK(self.name,
                          [self.module_matrices['hand']],
                          attr_obj=self.ikfk.split('.')[0],
                          blend_attr=self.ikfk.split('.')[-1],
                          parent=self.hierarchy['ikfk'],
                          driverA_tags='fk_tmp',
                          driverB_tags='ik_tmp',
                          driven_tags='ikfk_tmp')

        matrix_constraint(hand_ik_ctrl.bottom, hand_ikfk.driverB.top, attr='r')
        matrix_constraint(self.inputs['hand_ik_driver_position'], hand_ikfk.driverB.top, attr='ts',store=True)
        matrix_constraint(hand_fk_ctrl.ctrl, hand_ikfk.driverA.top, store=True)
        
        self.output = hand_ikfk.driven.top
        
        
        