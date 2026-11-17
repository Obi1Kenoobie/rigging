"""Example horse legs rig driving the horse example skeleton (rigging/examples/horse_test.ma).

Front legs: Clavicle (scapula), QuadrupedFrontLimb and Hoof modules. Hind legs: ZLimb and Hoof modules. The guides
are placed on the skeleton joints and the hoof pivots on the hoof rims, every module binds the joints it
drives (bind_joints). Helper joints (forefootStable_L, upper_arm_Elbow_L, Knee_L...) follow their parent joint.

The skeleton joints are suffixed _L/_R (not l/r name tokens), so the right side modules are mirrored from the
left ones, then given their own bind joints and placed on the right side joints.

The spine, neck, head and tail are not part of the example: their drivers (chest_ctrl, body_ctrl,
hip_l_ctrl...) stay temporary inputs, see the builder.build() 'missing_inputs'.

Example:
    from rigging.examples import horse_example
    horse_example.build()
"""
import os

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.builder import builder
from rigging.guides import guide


SCENE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'horse_test.ma')

HIND_LEG = {'name': 'legBack_l',
            'fk_names': ['femur', 'tibia', 'metatarsus', 'fetlockBack'],
            'inputs': {'input_fk': 'hip_l_ctrl',
                       'polevector': 'main_space',
                       'input_ik': 'hoofBack_l_ankle_srt',
                       'input_footroll': 'hoofBack_l_ik_ctrl'},
            'spaces': {'body': 'body_ctrl', 'global': 'main_space', 'hoof': 'hoofBack_l_ankle_srt'},
            'ikfk': 'global_ctrl.l_legBack'}
HIND_HOOF = {'name': 'hoofBack_l',
             'inputs': {'hoof_fk': 'fetlockBack_l_fk_srt',
                        'hoof_ik': 'main_space',
                        'hoof_ik_driver_position': 'legBack_04_l_ik_footroll_jnt'},
             'spaces': {'body': 'body_ctrl', 'global': 'main_space'},
             'ikfk': 'global_ctrl.l_legBack'}

# module class, extra arguments, {guide key: joint or left side world position}, bind_joints (left side)
MODULES = [
    ('Clavicle', {'name': 'scapula_l', 'inputs': {'clavicle': 'chest_ctrl'}},
     {'clavicle': 'shoulder_L', 'clavicle_end': 'upper_arm_L'},
     {'control': 'shoulder_L'}),
    ('QuadrupedFrontLimb', {'stretch': True},
     {'bone01': 'upper_arm_L', 'bone02': 'forearm_L', 'bone03': 'forefoot_L', 'bone04': 'f_toe_L'},
     {'bone 01': 'upper_arm_L', 'bone 02': 'forearm_L', 'bone 03': 'forefoot_L'}),
    ('Hoof', {},
     {'fetlock': 'f_toe_L', 'coffin': 'f_hoof_L', 'toe': (15.2, 0.0, 72.5), 'heel': (15.2, 0.0, 57.5),
      'bank_in': (9.8, 0.0, 65.0), 'bank_out': (23.3, 0.0, 65.0)},
     {'output': 'f_toe_L', 'hoof output': 'f_hoof_L'}),
    ('ZLimb', HIND_LEG,
     {'bone01': 'thigh_L', 'bone02': 'lower_leg_L', 'bone03': 'hind_foot_L', 'bone04': 'r_toe_L'},
     {'bone 01': 'thigh_L', 'bone 02': 'lower_leg_L', 'bone 03': 'hind_foot_L'}),
    ('Hoof', HIND_HOOF,
     {'fetlock': 'r_toe_L', 'coffin': 'r_hoof_L', 'toe': (19.3, 0.0, -62.2), 'heel': (19.3, 0.0, -77.0),
      'bank_in': (12.3, 0.0, -69.6), 'bank_out': (25.5, 0.0, -69.6)},
     {'output': 'r_toe_L', 'hoof output': 'r_hoof_L'}),
]


def right_side(value):
    """ Left skeleton joint names and positions to the right side ones (_L -> _R, x negated). """
    if isinstance(value, str):
        return value[:-2] + '_R' if value.endswith('_L') else value
    if isinstance(value, dict):
        return {key: right_side(item) for key, item in value.items()}
    if isinstance(value, list):
        return [right_side(item) for item in value]
    return (-value[0], value[1], value[2])


def guide_positions(targets):
    """ {guide key: world position} from joint names or positions. """
    return {key: om.MVector(cmds.xform(target, query=True, translation=True, worldSpace=True))
            if isinstance(target, str) else om.MVector(target) for key, target in targets.items()}


def place_guide(root, positions):
    """ Moves the guide locators to world positions, parents first (children follow their parent). """
    nodes = guide.get_guide_nodes(root)
    module = guide.module_from_guide(root)
    for spec in module.guide_spec(**guide.get_guide_data(root).get('guide_options', {})):
        key = spec['key']
        if key in nodes and key in positions:
            cmds.xform(nodes[key], translation=list(positions[key]), worldSpace=True)


def add_guides():
    """ Creates the horse legs guides on the skeleton, both sides.

    Returns:
        list[str]: Guide roots.
    """
    classes = {cls.__name__: cls for group in builder.module_library().values() for cls in group}
    roots = []
    for cls_name, kwargs, targets, bind_joints in MODULES:
        cls = classes[cls_name]
        root = builder.add_module(cls, dict(builder.module_defaults(cls), bind_joints=bind_joints, **kwargs))
        place_guide(root, guide_positions(targets))
        mirror = builder.mirror_module(root)
        mirror = builder.update_module(mirror, dict(guide.module_kwargs(mirror), bind_joints=right_side(bind_joints)))
        place_guide(mirror, guide_positions(right_side(targets)))
        roots.extend([root, mirror])
    return roots


def build(scene=SCENE, asset_name='anHorse'):
    """ Opens the horse skeleton scene, creates the guides and builds the rig driving the skeleton.

    Returns:
        dict: builder.build() result.
    """
    cmds.file(scene, open=True, force=True)
    builder.set_rig_settings(asset_name=asset_name)
    add_guides()
    return builder.build()
