"""Example wolf rig driving the wolf example skeleton (rigging/examples/wolf_test.ma, UE joint names).

The guides are placed on the skeleton joints, every module binds the joints it drives (bind_joints), left side
modules are mirrored (the joints are named with l/r tokens, the mirrored modules bind the right side joints).

    - QuadrupedSpine: pelvis and spine_01..04 (5 spine bones from the pelvis to spine_04).
    - QuadrupedNeck: neck_01 and Neck1 (3 neck bones, the last one on the head), its attributes (neck_stretch,
      neck_compress, neck_spline_scale, neck_spline_offset, autoAim, aimEaseIn) on head_ctrl. Head: head, bound
      to the head output (head_srt): head control rotation, last neck bone position, the head stays on the neck end.
    - GenericChain jaw: Jaw, Jaw1. Generic ears: Ear_l, Ear_r.
    - Tail: Tail0..Tail03 (4 FK controls, IK spline layer bones).
    - Front legs: Clavicle (scapula): clavicle, QuadrupedFrontLimb: upperarm, lowerarm, hand (metacarpus),
      ending at the paw knuckle (Fingers1). The elbow bends back and the carpus forward: the carpus flexes
      when the paw comes closer to the shoulder and straightens at full extension ('autoCarpus' and
      'carpusFlex' on metacarpus_l_ik_ctrl).
    - Hind legs: ZLimb: thigh, calf, foot (metatarsus), ending at the paw knuckle (Toes1).
    - Paws: Foot modules from the knuckle to the ball, placed at the middle toe joints (*_02) so the toes
      bind on the two foot bones: the knuckle and first phalanges (*_01) on the foot, the other phalanges on
      the ball. The foot roll lifts the knuckle around the toe pads, then breaks over at the toe tips.

The metacarpus and tarsal IK controls (metacarpus_l_ik_ctrl, tarsal_l_ik_ctrl) pivot at the paw knuckle and
stay in the leg plane, aiming at the shoulder/hip with their up axis at the leg pole vector control: moving the
pole vector swings them with the leg, rotating the paw doesn't.

The legs stretch: 'stretch', 'upperLength' and 'lowerLength' attributes on the paw IK controls
(footFront_l_ik_ctrl, foot_l_ik_ctrl), plus 'cannonLength' (metacarpus length) on the front paws. The FK
controls get a 'length' attribute.

The root joint follows root_ctrl (see Rig.attach_skeleton()).

Example:
    from rigging.examples import wolf_example
    wolf_example.build()            # opens wolf_test.ma, creates the guides and builds the rig

    wolf_example.open_scene()       # or create the guides only, to edit them in the rig builder
    wolf_example.add_guides()
"""
import os

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.builder import builder
from rigging.guides import guide


SCENE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wolf_test.ma')

FINGERS = ('index', 'middle', 'ring', 'pinky')
TOES = ('IndexToe', 'MiddleToe', 'RingToe', 'PinkyToe')


def joint_position(name):
    return om.MVector(cmds.xform(name, query=True, translation=True, worldSpace=True))


def average(*joints):
    """ Guide position callable: average position of joints. """
    return lambda: sum((joint_position(joint) for joint in joints), om.MVector()) / len(joints)


def lerp(start, end, weight):
    """ Guide position callable: position between two joints (weight > 1 extrapolates past end). """
    return lambda: joint_position(start) + (joint_position(end) - joint_position(start)) * weight


# module class, arguments, guide options, {guide key: joint, world position or position callable}, bind_joints.
# Left side modules (l name token) are mirrored
MODULES = [
    ('QuadrupedSpine', {'name': 'spine', 'bones_number': 5}, None,
     {'pelvis': 'pelvis', 'chest': 'spine_03', 'spine_end': 'spine_04', 'hip_l': 'thigh_l'},
     {'pelvis': 'pelvis', 'bone 02': 'spine_01', 'bone 03': 'spine_02', 'bone 04': 'spine_03', 'bone 05': 'spine_04'}),
    ('QuadrupedNeck', {'name': 'neck', 'bones_number': 3, 'ik_attr_obj': 'head_ctrl'}, None,
     {'neck_base': 'neck_01', 'base_tangent': lerp('neck_01', 'Neck1', 0.5), 'mid_01': 'Neck1',
      'end_tangent': lerp('head', 'Neck1', 0.5), 'neck_end': 'head'},
     {'bone 01': 'neck_01', 'bone 02': 'Neck1'}),
    ('Head', {'name': 'head', 'inputs': {'head': 'neck_base_ctrl', 'head_position': 'neck_03_bone_srt'}}, None,
     {'head': 'head'},
     {'output': 'head'}),
    ('GenericChain', {'name': 'jaw', 'inputs': {'input': 'head_ctrl'}, 'size': 4.0}, {'count': 2},
     {'00': 'Jaw', '01': 'Jaw1'},
     {'01': 'Jaw', '02': 'Jaw1'}),
    ('Generic', {'name': 'ear_l', 'inputs': {'input': 'head_ctrl'}, 'size': 3.0}, None,
     {'matrix': 'Ear_l'},
     {'control': 'Ear_l'}),
    ('Tail', {'name': 'tail', 'bones_number': 5}, {'count': 5},
     {'00': 'Tail0', '01': 'Tail01', '02': 'Tail02', '03': 'Tail03', '04': lerp('Tail02', 'Tail03', 2.0)},
     {'bone 01': 'Tail0', 'bone 02': 'Tail01', 'bone 03': 'Tail02', 'bone 04': 'Tail03'}),
    ('Clavicle', {'name': 'scapula_l', 'inputs': {'clavicle': 'chest_ctrl'}}, None,
     {'clavicle': 'clavicle_l', 'clavicle_end': 'upperarm_l'},
     {'control': 'clavicle_l'}),
    ('QuadrupedFrontLimb', {'name': 'legFront_l',
                            'fk_names': ['humerus', 'radius', 'metacarpus', 'pawFront'],
                            'inputs': {'input_fk': 'scapula_l_ctrl',
                                       'polevector': 'main_space',
                                       'input_ik': 'footFront_l_ankle_srt',
                                       'input_footroll': 'footFront_l_ik_ctrl'},
                            'spaces': {'chest': 'chest_ctrl', 'body': 'body_ctrl', 'global': 'main_space',
                                       'foot': 'footFront_l_ankle_srt'},
                            'ik_attr_obj': 'footFront_l_ik_ctrl',
                            'stretch': True}, None,
     {'bone01': 'upperarm_l', 'bone02': 'lowerarm_l', 'bone03': 'hand_l', 'bone04': 'Fingers1_l'},
     {'bone 01': 'upperarm_l', 'bone 02': 'lowerarm_l', 'bone 03': 'hand_l'}),
    ('Foot', {'name': 'footFront_l',
              'inputs': {'foot_fk': 'pawFront_l_fk_srt',
                         'foot_ik': 'main_space',
                         'foot_ik_driver_position': 'legFront_04_l_ik_footroll_jnt'},
              'spaces': {'chest': 'chest_ctrl', 'body': 'body_ctrl', 'global': 'main_space'},
              'ikfk': 'global_ctrl.l_legFront'}, None,
     {'foot': 'Fingers1_l', 'ball': average(*['{}_02_l'.format(f) for f in FINGERS]),
      'heel': (15.8, 1.6, 31.5), 'tip': (15.0, 1.6, 50.0)},
     {'output': ['Fingers1_l'] + ['{}_01_l'.format(f) for f in FINGERS],
      'ball output': ['{}_{}_l'.format(f, i) for f in FINGERS for i in ('02', '03')]}),
    ('ZLimb', {'name': 'leg_l',
               'inputs': {'input_fk': 'hip_l_ctrl',
                          'polevector': 'main_space',
                          'input_ik': 'foot_l_ankle_srt',
                          'input_footroll': 'foot_l_ik_ctrl'},
               'ik_attr_obj': 'foot_l_ik_ctrl',
               'stretch': True}, None,
     {'bone01': 'thigh_l', 'bone02': 'calf_l', 'bone03': 'foot_l', 'bone04': 'Toes1_l'},
     {'bone 01': 'thigh_l', 'bone 02': 'calf_l', 'bone 03': 'foot_l'}),
    ('Foot', {'name': 'foot_l',
              'inputs': {'foot_fk': 'ankle_l_fk_srt',
                         'foot_ik': 'main_space',
                         'foot_ik_driver_position': 'leg_04_l_ik_footroll_jnt'}}, None,
     {'foot': 'Toes1_l', 'ball': average(*['{}2_l'.format(t) for t in TOES]),
      'heel': (16.25, 1.1, -45.0), 'tip': (17.5, 1.1, -30.0)},
     {'output': ['Toes1_l'] + ['{}1_l'.format(t) for t in TOES],
      'ball output': ['{}{}_l'.format(t, i) for t in TOES for i in ('2', '3')]}),
]


def guide_positions(targets):
    """ {guide key: world position} from joint names, positions or position callables. """
    positions = {}
    for key, target in targets.items():
        if isinstance(target, str):
            positions[key] = joint_position(target)
        elif callable(target):
            positions[key] = target()
        else:
            positions[key] = om.MVector(target)
    return positions


def place_guide(root, positions):
    """ Moves the guide locators to world positions, parents first (children follow their parent). """
    nodes = guide.get_guide_nodes(root)
    module = guide.module_from_guide(root)
    for spec in module.guide_spec(**guide.get_guide_data(root).get('guide_options', {})):
        key = spec['key']
        if key in nodes and key in positions:
            cmds.xform(nodes[key], translation=list(positions[key]), worldSpace=True)


def open_scene(scene=SCENE):
    cmds.file(scene, open=True, force=True)


def add_guides():
    """ Creates the wolf guides on the skeleton, left side modules mirrored.

    Returns:
        list[str]: Guide roots.
    """
    classes = {cls.__name__: cls for group in builder.module_library().values() for cls in group}
    roots = []
    for cls_name, kwargs, guide_options, targets, bind_joints in MODULES:
        cls = classes[cls_name]
        module_kwargs = dict(builder.module_defaults(cls), bind_joints=bind_joints, **kwargs)
        root = builder.add_module(cls, module_kwargs, guide_options=guide_options)
        place_guide(root, guide_positions(targets))
        roots.append(root)
        if guide.SIDE_TOKEN.search(module_kwargs['name']):
            roots.append(builder.mirror_module(root))
    return roots


def build(scene=SCENE, asset_name='chWolf'):
    """ Opens the wolf skeleton scene, creates the guides and builds the rig driving the skeleton.

    Returns:
        dict: builder.build() result.
    """
    open_scene(scene)
    builder.set_rig_settings(asset_name=asset_name)
    add_guides()
    return builder.build()
