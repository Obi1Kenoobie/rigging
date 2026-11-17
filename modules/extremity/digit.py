import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.guides.guide import chain
from rigging.modules.module import RigModule

from rigging.parts.control import Control, ControlChain

from rigging.utils import math, globals
from rigging.utils.connect import matrix_constraint



FINGER_KEYS = ['metacarpal', 'digit_01', 'digit_02', 'digit_03', 'digit_end']
THUMB_KEYS = ['digit_01', 'digit_02', 'digit_03', 'digit_end']


def _digit_preset(name, keys, positions, up_fallback='+y', **kwargs):
    """ Digit preset: left side name, guide positions (keys order) and the up fallback of straight digits. """
    return dict(kwargs, name=name + '_l', guide={'positions': dict(zip(keys, positions)), 'up_fallback': up_fallback})


class Digit(RigModule):
    """Finger/toe module: FK metacarpal control plus a 3 controls FK digit chain.

    Args:
        name (str): Module name.
        inputs (dict): 'digit' drives the metacarpal control (or the digit chain if is_thumb).
        matrices (dict): 'metacarpal', 'digit_01', 'digit_02', 'digit_03' matrices.
        parent (str): Module top group parent.
        is_thumb (bool): If True skips the metacarpal control.

    Presets: thumb, index (defaults), middle, ring and pinky, placed on the default hand guide. The up
    fallback is used by straight digits: +y points toward the back of the hand.
    """
    DEFAULT_PRESET = 'index'
    PRESETS = {'thumb': _digit_preset('thumb', THUMB_KEYS,
                                      [(73.0, 143.0, 3.0), (75.0, 142.0, 7.0), (77.0, 141.5, 10.0), (79.0, 141.0, 12.5)],
                                      is_thumb=True),
               'index': _digit_preset('index', FINGER_KEYS,
                                      [(73.0, 145.0, 1.0), (80.0, 145.0, 2.0), (84.0, 145.0, 2.0), (87.0, 145.0, 2.0),
                                       (89.5, 145.0, 2.0)]),
               'middle': _digit_preset('middle', FINGER_KEYS,
                                       [(73.0, 145.0, -0.5), (80.5, 145.0, 0.0), (85.0, 145.0, 0.0), (88.5, 145.0, 0.0),
                                        (91.0, 145.0, 0.0)]),
               'ring': _digit_preset('ring', FINGER_KEYS,
                                     [(73.0, 145.0, -2.0), (80.0, 145.0, -2.0), (84.5, 145.0, -2.0), (87.5, 145.0, -2.0),
                                      (90.0, 145.0, -2.0)]),
               'pinky': _digit_preset('pinky', FINGER_KEYS,
                                      [(72.5, 145.0, -3.5), (79.0, 145.0, -4.0), (82.5, 145.0, -4.0), (85.0, 145.0, -4.0),
                                       (87.0, 145.0, -4.0)])}

    def __init__(self,
                 name='index_l', 
                 inputs={'digit' : 'hand_01_l_ikfk_srt'}, 
                 matrices={'metacarpal' : om.MMatrix(),
                           'digit_01' : om.MMatrix(), 
                           'digit_02' : om.MMatrix(), 
                           'digit_03' : om.MMatrix()},  
                 parent='rig_grp',
                 is_thumb=False, 
                 **kwargs):
        
        self.is_thumb = is_thumb
        
        super(Digit, self).__init__(name=name, 
                                    inputs=inputs, 
                                    matrices=matrices, 
                                    parent=parent, 
                                    **kwargs)
    
    def guide_spec(self, **guide_options):
        # bones aim down +x, +y points toward the bend (back of the hand), the end guide gives digit_03 its aim
        if self.is_thumb:
            keys = ['digit_01', 'digit_02', 'digit_03', 'digit_end']
            positions = [(73.0, 143.0, 3.0), (75.0, 142.0, 7.0), (77.0, 141.5, 10.0), (79.0, 141.0, 12.5)]
        else:
            keys = ['metacarpal', 'digit_01', 'digit_02', 'digit_03', 'digit_end']
            positions = [(73.0, 145.0, 1.0), (80.0, 145.0, 2.0), (84.0, 145.0, 2.0), (87.0, 145.0, 2.0), (89.5, 145.0, 2.0)]
        specs = chain(keys, positions, up='+y', size=1.0)
        for spec in specs:
            if spec['key'].startswith('digit_0'):
                spec['up'] = ['digit_01', 'digit_02', 'digit_03']
                spec['up_fallback'] = '+y'
        specs[-1]['output'] = False
        return specs

    def outputs(self):
        outputs = {} if self.is_thumb else {'metacarpal': self.node_name(tags='metacarpal', suffix='ctrl', tags_first=True)}
        for i in range(1, 4):
            outputs['{:02d}'.format(i)] = self.node_name(index=i, suffix='ctrl')
        return outputs

    def build(self, **kwargs):
        parent = self.hierarchy['fk']
        
        # Building controls
        
        # Building metacarpal control and setting it as new parent for digit controls
        if not self.is_thumb:
            syntax_list = ['namespace', 'part', 'tags', 'partindex', 'index', 'side', 'suffix']
            metacarpal_ctrl = Control(self.name, 
                                      self.module_matrices['metacarpal'],
                                      parent=parent,
                                      syntax_list=syntax_list,
                                      add_to_tags='metacarpal',
                                      ofs=True, 
                                      shape_type='arrow',
                                      color=globals.COLOR_SIDE_TO_STR[self.side],
                                      lock_s='xyz',
                                      size=1.0,
                                      shape_up='+z', 
                                      shape_aim='-y', 
                                      shape_offset=[0.0, -1.0, 0.0],
                                      line_width=4.0)

            matrix_constraint(self.inputs['digit'], metacarpal_ctrl.top, store=True)
            
            self.module_ctrls.append(metacarpal_ctrl.ctrl)
            
            parent = metacarpal_ctrl.bottom

        # Building digit controls
        digit_ctrls = ControlChain(self.name,
                                  [self.module_matrices['digit_01'],
                                   self.module_matrices['digit_02'],
                                   self.module_matrices['digit_03']],
                                   parent=parent,
                                   ofs=True, 
                                   shape_type='arrow',
                                   lock_s='xyz',
                                   size=1.0,
                                   shape_up='+z', 
                                   shape_aim='-y', 
                                   shape_offset=[0.0, -1.0, 0.0],
                                   line_width=4.0)

        # Constraining top group of digit chain if digit is thumb
        if self.is_thumb:
            matrix_constraint(self.inputs['digit'], digit_ctrls.top, store=True)
            self.module_ctrls.extend(digit_ctrls.ctrls)
        else:
            # Creating specific set for digit controls
            digit_ctrls_set = cmds.sets(digit_ctrls.ctrls, name=self.namer.create_name(add_to_tags='digit',add_to_suffix='controls'))
            cmds.setAttr('{}.ihi'.format(digit_ctrls_set), True)
            self.module_ctrls.append(digit_ctrls_set)