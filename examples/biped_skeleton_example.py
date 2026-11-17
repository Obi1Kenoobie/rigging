"""Example biped rig driving an existing skinned skeleton (UE/MetaHuman joint names).

The skeleton is imported in a namespace (its joints are named like rig nodes, eg. head, pelvis), the
biped guides are placed on its joints and every module binds the joints it drives (bind_joints). The
control to joint mapping follows the MW5 pilot rig (Male_SJPilot_Maya_Rig.ma): 3 spine controls over
the 5 spine joints, metacarpal + 3 controls fingers, ball joint driven by the foot. Twist and helper
joints are left to the body dna, the root joint follows root_ctrl (see Rig.attach_skeleton()).

Example:
    from rigging.examples import biped_skeleton_example
    biped_skeleton_example.build(r'C:/path/to/character_SKM.FBX')
"""
import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.builder import builder
from rigging.guides import guide


NAMESPACE = 'SK'
FINGERS = ('index', 'middle', 'ring', 'pinky')

# module class, preset, extra arguments, {guide key: joint (or position callable)}, bind_joints. Left side
# modules are mirrored. Guides without a joint are given positions by guide_positions()
MODULES = [
    ('BipedSpine', None, {}, {'pelvis': 'pelvis', 'spine_01': 'spine_01', 'spine_02': 'spine_03', 'spine_03': 'spine_05'},
     {'pelvis': 'pelvis', 'spine 01': ['spine_01', 'spine_02'], 'spine 02': ['spine_03', 'spine_04'], 'spine 03': 'spine_05'}),
    ('BipedNeck', None, {}, {'neck_01': 'neck_01', 'neck_02': 'neck_02'},
     {'01': 'neck_01', '02': 'neck_02'}),
    ('Head', None, {}, {'head': 'head'},
     {'control': 'head'}),
    ('Clavicle', None, {}, {'clavicle': 'clavicle_l', 'clavicle_end': 'upperarm_l'},
     {'control': 'clavicle_l'}),
    ('Limb', None, {}, {'bone01': 'upperarm_l', 'bone02': 'lowerarm_l', 'bone03': 'hand_l'},
     {'bone 01': 'upperarm_l', 'bone 02': 'lowerarm_l'}),
    ('Hand', None, {}, {'hand': 'hand_l', 'hand_end': 'middle_01_l'},
     {'output': 'hand_l'}),
    ('Limb', 'leg', {}, {'bone01': 'thigh_l', 'bone02': 'calf_l', 'bone03': 'foot_l'},
     {'bone 01': 'thigh_l', 'bone 02': 'calf_l'}),
    ('Foot', None, {}, {'foot': 'foot_l', 'ball': 'ball_l'},
     {'output': 'foot_l', 'ball output': 'ball_l'}),
    ('Digit', 'thumb', {}, {'digit_01': 'thumb_01_l', 'digit_02': 'thumb_02_l', 'digit_03': 'thumb_03_l'},
     {'01': 'thumb_01_l', '02': 'thumb_02_l', '03': 'thumb_03_l'}),
] + [('Digit', finger, {}, {'metacarpal': '{}_metacarpal_l'.format(finger), 'digit_01': '{}_01_l'.format(finger),
                            'digit_02': '{}_02_l'.format(finger), 'digit_03': '{}_03_l'.format(finger)},
      {'metacarpal': '{}_metacarpal_l'.format(finger), '01': '{}_01_l'.format(finger),
       '02': '{}_02_l'.format(finger), '03': '{}_03_l'.format(finger)}) for finger in FINGERS]


def import_skeleton(file_path, namespace=NAMESPACE):
    """ Imports a skinned skeleton fbx, its transforms (joints and meshes) moved to a namespace. """
    cmds.loadPlugin('fbxmaya', quiet=True)
    # the fbx importer ignores the namespace flag, the transforms are renamed instead
    nodes = cmds.file(file_path, i=True, type='FBX', ignoreVersion=True, options='fbx', returnNewNodes=True) or []
    if not cmds.namespace(exists=namespace):
        cmds.namespace(add=namespace)
    transforms = cmds.ls(nodes, type='transform', long=True) or []
    # deepest first so the parents long names stay valid
    for node in sorted(transforms, key=lambda n: n.count('|'), reverse=True):
        cmds.rename(node, '{}:{}'.format(namespace, node.split('|')[-1]))


def joint_position(name, namespace=NAMESPACE):
    return om.MVector(cmds.xform('{}:{}'.format(namespace, name), query=True, translation=True, worldSpace=True))


def guide_positions(cls_name, joints, namespace=NAMESPACE):
    """ {guide key: world position} of a module: its joints plus the guides without a joint (digit ends,
    foot heel and tip). """
    positions = {key: joint_position(joint, namespace) for key, joint in joints.items()}
    if 'digit_03' in positions:
        # digit end continuing the last phalanx
        positions['digit_end'] = positions['digit_03'] + (positions['digit_03'] - positions['digit_02']) * 0.8
    if cls_name == 'Foot':
        foot, ball = positions['foot'], positions['ball']
        positions['heel'] = om.MVector(foot.x, 0.0, foot.z - 8.0)
        positions['tip'] = om.MVector(ball.x, 0.0, ball.z + 8.0)
    return positions


def place_guide(root, cls, positions):
    """ Moves the guide locators to world positions, parents first (children follow their parent). """
    nodes = guide.get_guide_nodes(root)
    module = guide.module_from_guide(root)
    for spec in module.guide_spec(**guide.get_guide_data(root).get('guide_options', {})):
        key = spec['key']
        if key in nodes and key in positions:
            cmds.xform(nodes[key], translation=list(positions[key]), worldSpace=True)


def add_guides(namespace=NAMESPACE):
    """ Creates the biped guides on the skeleton, left side modules mirrored.

    Returns:
        list[str]: Guide roots.
    """
    classes = {cls.__name__: cls for group in builder.module_library().values() for cls in group}
    roots = []
    for cls_name, preset, kwargs, joints, bind_joints in MODULES:
        cls = classes[cls_name]
        module_kwargs = dict(builder.module_defaults(cls, preset), bind_joints=bind_joints, **kwargs)
        root = builder.add_module(cls, module_kwargs, preset=preset)
        place_guide(root, cls, guide_positions(cls_name, joints, namespace))
        roots.append(root)
        if guide.SIDE_TOKEN.search(module_kwargs['name']):
            roots.append(builder.mirror_module(root))
    return roots


def build(file_path, asset_name='chBiped', namespace=NAMESPACE, new_scene=True):
    """ Imports the skeleton, creates the guides and builds the rig driving the skeleton.

    Returns:
        dict: builder.build() result.
    """
    if new_scene:
        cmds.file(new=True, force=True)
    import_skeleton(file_path, namespace)
    builder.set_rig_settings(asset_name=asset_name)
    add_guides(namespace)
    return builder.build()
