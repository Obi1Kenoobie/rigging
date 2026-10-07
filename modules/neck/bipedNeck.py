import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.guides.guide import chain
from rigging.modules.module import RigModule

from rigging.parts.control import ControlChain

from rigging.utils import math
from rigging.utils.connect import matrix_constraint



class BipedNeck(RigModule):
    """Biped neck module: 2 controls FK chain.

    Args:
        name (str): Module name.
        inputs (dict): 'neck' drives the neck chain.
        matrices (dict): 'neck_01', 'neck_02' matrices.
        parent (str): Module top group parent.
        shape_up (str): Controls shape up axis.
        shape_aim (str): Controls shape aim axis.
    """
    def __init__(self, 
                 name='neck', 
                 inputs={'neck' : 'spine_03_ctrl'}, 
                 matrices={'neck_01' : om.MMatrix(),
                           'neck_02' : om.MMatrix()}, 
                 parent='rig_grp', 
                 shape_up='+y', 
                 shape_aim='+x', 
                 **kwargs):
        super(BipedNeck, self).__init__(name=name, 
                                        inputs=inputs, 
                                        matrices=matrices, 
                                        parent=parent,
                                        shape_up=shape_up, 
                                        shape_aim=shape_aim,  
                                        **kwargs)
    
    def guide_spec(self, **guide_options):
        # neck aims +y up the chain, +z faces forward, the end guide (head base) gives neck_02 its aim
        specs = chain(['neck_01', 'neck_02', 'neck_end'],
                      [(0.0, 148.0, -3.0), (0.0, 154.0, -2.0), (0.0, 160.0, 0.0)],
                      aim_axis='+y', up_axis='+z', up='+z', size=3.0)
        specs[-1]['output'] = False
        return specs

    def outputs(self):
        return {'{:02d}'.format(i): self.node_name(index=i, suffix='ctrl') for i in (1, 2)}

    def build(self, **kwargs):
        # Building controls
        neck_ctrls = ControlChain(self.name,
                                  [self.module_matrices['neck_01'],
                                  self.module_matrices['neck_02']],
                                  parent=self.hierarchy['fk'],
                                  lock_s='xyz',
                                  shape_aim=self.shape_aim,
                                  shape_up=self.shape_up,
                                  line_width=3.0,
                                  size=10.0
                                  )
        
        matrix_constraint(self.inputs['neck'], neck_ctrls.top, store=True)
        
        self.module_ctrls.extend(neck_ctrls.ctrls)