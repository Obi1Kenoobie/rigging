import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.modules.module import RigModule

from rigging.parts.base import Base
from rigging.parts.control import Control

from rigging.utils import math
from rigging.utils.connect import matrix_constraint



class Head(RigModule):
    """Head module: single control with split translate/rotate spaces, and a head output (head_srt) to bind the
    head joint to.

    The head output follows the head control rotation (and scale), its position follows the 'head_position'
    input, eg. the last bone of a neck module (neck_05_bone_srt): the head stays on the neck end when the neck
    doesn't reach the head control. Without the 'head_position' input (eg. guides saved before it existed) it
    follows the head control.

    Args:
        name (str): Module name.
        inputs (dict): 'head' drives the head control, optional 'head_position' the head output position.
        spaces (dict): Space names and drivers for the head control.
        matrices (dict): 'head' matrix.
        parent (str): Module top group parent.
        shape_up (str): Control shape up axis.
        shape_aim (str): Control shape aim axis.
        shape_offset (list[float]): Optional control shape offset.
    """
    def __init__(self,
                 name='head',
                 inputs={'head' : 'neck_02_ctrl',
                         'head_position' : 'neck_02_ctrl'},
                 spaces = {'body' : 'body_ctrl'},
                 matrices={'head' : om.MMatrix()},
                 parent='rig_grp',
                 shape_up='+y',
                 shape_aim='+x',
                 **kwargs):

        self.head_ctrl = None
        self.head_srt = None
        super(Head, self).__init__(name=name,
                                   inputs=inputs,
                                   spaces=spaces,
                                   matrices=matrices,
                                   parent=parent,
                                   shape_up=shape_up,
                                   shape_aim=shape_aim,
                                   **kwargs)

    def guide_spec(self, **guide_options):
        # free guide: the control uses the locator orientation (world aligned by default: +y up, +z forward)
        return [{'key': 'head', 'position': (0.0, 160.0, 0.0), 'orient': 'free', 'size': 4.0}]

    def required_inputs(self):
        # 'head_position' is optional, the head output follows the head control without it
        return ['head']

    def outputs(self):
        return {'control': self.node_name(suffix='ctrl'),
                'output': self.node_name(suffix='srt')}

    def build(self, **kwargs):
        # Building controls
        head_ctrl = Control(self.name,
                            self.module_matrices['head'],
                            parent=self.hierarchy['fk'],
                            lock_s='xyz',
                            shape_type='fourArrows',
                            line_width=3.0,
                            size=7.0,
                            shape_offset=kwargs.get('shape_offset', [0.0, 0.0, 0.0]),
                            shape_aim=self.shape_aim,
                            shape_up=self.shape_up,
                            space_names=self.spaces.keys(),
                            space_drivers=self.spaces.values(),
                            split_channels=True
                            )

        matrix_constraint(self.inputs['head'], head_ctrl.top, store=True)

        self.module_ctrls.append(head_ctrl.ctrl)

        # Head output: rotation and scale from the head control, position from the head position input
        head_srt = Base(self.name,
                        self.module_matrices['head'],
                        parent=self.hierarchy['ikfk'],
                        zero=False)

        matrix_constraint(head_ctrl.ctrl, head_srt.obj, attr='rs')
        if self.inputs.get('head_position'):
            matrix_constraint(self.inputs['head_position'], head_srt.obj, attr='t', store=True)
        else:
            matrix_constraint(head_ctrl.ctrl, head_srt.obj, attr='t')

        self.head_ctrl = head_ctrl
        self.head_srt = head_srt
