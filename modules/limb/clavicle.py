import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.modules.module import RigModule

from rigging.parts.control import Control

from rigging.utils import math
from rigging.utils.connect import matrix_constraint



class Clavicle(RigModule):
    """Clavicle module: single FK control.

    Args:
        name (str): Module name.
        inputs (dict): 'clavicle' drives the clavicle control.
        matrices (dict): 'clavicle' matrix.
        parent (str): Module top group parent.
    """
    def __init__(self, 
                 name='clavicle_l', 
                 inputs={'clavicle' : 'spine_03_ctrl'}, 
                 matrices={'clavicle' : om.MMatrix()}, 
                 parent='rig_grp', 
                 **kwargs):
        super(Clavicle, self).__init__(name=name, 
                                       inputs=inputs, 
                                       matrices=matrices, 
                                       parent=parent, 
                                       **kwargs)
    
    def guide_spec(self, **guide_options):
        # clavicle aims (+x) at the helper end guide
        return [{'key': 'clavicle', 'position': (3.0, 145.0, 0.0), 'up': '+y', 'size': 3.0},
                {'key': 'clavicle_end', 'position': (15.0, 146.0, -3.0), 'parent': 'clavicle', 'output': False, 'size': 1.5}]

    def outputs(self):
        return {'control': self.node_name(suffix='ctrl')}

    def build(self, **kwargs):
        # Building controls
        clavicle_ctrl = Control(self.name, 
                                self.module_matrices['clavicle'],
                                parent=self.hierarchy['fk'], 
                                shape_type='arrow',
                                lock_s='xyz',
                                size=5.0,
                                shape_up='+z', 
                                shape_aim='+x', 
                                shape_offset=[8.0, 0.0, 10.0],
                                line_width=4.0)


        matrix_constraint(self.inputs['clavicle'], clavicle_ctrl.top, store=True)
        
        self.module_ctrls.append(clavicle_ctrl.ctrl)