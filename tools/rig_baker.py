"""Bakes skeleton animation (eg. an imported FBX) onto the controls of a rig built with the rig builder.

The rig skeleton and the animation skeleton share joint names (namespaces ignored) and joint orientations.
Each control is matched to a skeleton joint (control_joint_map(): the joint the control moves with the rig
in FK, or a matcher JSON file), then driven by the animation joint keeping its rest offset to the rig joint,
and its free channels are baked. IK controls (named with an 'ik' token, eg. hand_l_ik_ctrl) are matched the
same way with the rig in IK and baked with the FK controls, so the rig can be switched to IK afterwards. Pole
vectors follow their limb bend: the frame halfway between the upper and middle joints of their IK chain.
Controls driving no single joint (masters, foot roll) keep their rest pose. The rig joints are then compared
with the animation joints (see measure()), in FK and in IK.

    from rigging.tools import rig_baker
    report = rig_baker.bake_animation('C:/anims/fly_idle.fbx', namespace='LadyVox:')

Matcher files use the Controls Matcher tool format (controlsMatcher, editable there), names without
namespace: {"skeletonRoot": "root", "entries": [{"control": "humerus_l_fk_ctrl", "parent": "L_Wing_Arm"}, ...]}
(older "joint" keys are read too, entries without joint are skipped).
"""
import json
import logging
import math as pymath
import os

import maya.cmds as cmds
import maya.mel as mel
import maya.api.OpenMaya as om

from rigging.utils.globals import NODES_SUFFIX

logger = logging.getLogger(__name__)

SOURCE_NAMESPACE = 'bakeSource'
TRANSFORM_ATTRS = {'t': ['tx', 'ty', 'tz'], 'r': ['rx', 'ry', 'rz'], 's': ['sx', 'sy', 'sz']}
DECOMPOSE_OUTPUTS = {'t': 'outputTranslate', 'r': 'outputRotate', 's': 'outputScale'}
# nudges used to find what a control moves
PROBE_ROTATION = 10.0
PROBE_TRANSLATION = 1.0
PROBE_TOLERANCE = 1e-4
# Wing master controls aiming at the pole vector in IK, turned off when IK controls are baked
PV_AIM_ATTR = 'aimPoleVector'


# ------------------------------------------------------------------ rig queries

def find_rigs():
    """ list[str]: Namespaces ('' or 'name:') of the rigs in the scene (found by their global_ctrl). """
    controls = cmds.ls('*global_ctrl', recursive=True, type='transform') or []
    return sorted(set(ctrl.rpartition('global_ctrl')[0] for ctrl in controls if short_name(ctrl) == 'global_ctrl'))


def rig_group(namespace=''):
    """ str: Rig top group (long name), the top ancestor of the namespace global_ctrl. """
    global_ctrl = namespace + 'global_ctrl'
    if not cmds.objExists(global_ctrl):
        raise RuntimeError('No rig found: "{}" does not exist.'.format(global_ctrl))
    return '|' + cmds.ls(global_ctrl, long=True)[0].split('|')[1]


def rig_controls(group):
    """ list[str]: Rig controls (transforms named *_ctrl with curve shapes), long names, parents first. """
    curves = cmds.listRelatives(group, allDescendents=True, type='nurbsCurve', fullPath=True) or []
    controls = set(cmds.listRelatives(curves, parent=True, fullPath=True) or [])
    controls = [ctrl for ctrl in controls if short_name(ctrl).endswith('_ctrl')]
    return sorted(controls, key=lambda ctrl: (ctrl.count('|'), ctrl))


def bound_joints(group):
    """ dict{str:str}: {joint name without namespace: long name} of the skeleton joints the rig drives: bind
    constraints named <joint>_cns (see utils.skeleton.constrain()) targeting rig nodes. The skeleton can be
    outside the rig group. """
    joints = {}
    for joint in cmds.ls(type='joint', long=True) or []:
        name = short_name(joint)
        constraints = cmds.listConnections(joint, source=True, destination=False, type='parentConstraint') or []
        for cns in set(constraints):
            if short_name(cns) != '{}_{}'.format(name, NODES_SUFFIX['parentConstraint']):
                continue
            targets = cmds.ls(cmds.parentConstraint(cns, query=True, targetList=True) or [], long=True)
            if any(target.startswith(group + '|') for target in targets):
                joints[name] = joint
    return joints


def ikfk_attributes(namespace=''):
    """ list[str]: IKFK blend attributes of the rig (global_ctrl attributes with a *Reversed twin). """
    global_ctrl = namespace + 'global_ctrl'
    attrs = cmds.listAttr(global_ctrl, userDefined=True) or []
    return ['{}.{}'.format(global_ctrl, attr) for attr in attrs if attr + 'Reversed' in attrs]


def short_name(node):
    """ Node name without path and namespace. """
    return node.split('|')[-1].rpartition(':')[2]


def is_ik_control(ctrl):
    """ bool: The control is an IK one: its name has an 'ik' token (eg. foot_l_ik_ctrl, arm_l_pv_ik_ctrl). """
    return 'ik' in short_name(ctrl).split('_')


def pole_vector_chain(ctrl):
    """ list[str]: Start joint, middle joint and end effector of the IK chain the control is the pole vector
    of, [] for other controls. """
    constraints = set(cmds.listConnections(ctrl, source=False, destination=True, type='poleVectorConstraint') or [])
    for cns in sorted(constraints):
        handles = cmds.listConnections(cns, source=False, destination=True, type='ikHandle') or []
        if handles:
            joints = cmds.ikHandle(handles[0], query=True, jointList=True) or []
            effector = cmds.ikHandle(handles[0], query=True, endEffector=True)
            if len(joints) >= 2 and effector:
                return joints[:2] + [effector]
    return []


def _nearest_joint(node, joints):
    """ tuple(str, float): Joint nearest to the node and its distance, the highest in the hierarchy on ties
    (None, None) without joints. """
    position = om.MVector(cmds.xform(node, query=True, worldSpace=True, translation=True))
    distance = {joint: (om.MVector(cmds.xform(joint, query=True, worldSpace=True, translation=True)) - position).length()
                for joint in joints}
    if not distance:
        return None, None
    closest = min(distance.values())
    nearest = [joint for joint in joints if distance[joint] - closest <= max(1e-4, closest * 1e-3)]
    joint = min(nearest, key=lambda joint: (joint.count('|'), joint))
    return joint, closest


def free_attrs(node, channels='trs'):
    """ list[str]: Unlocked keyable transform attributes (eg. ['rx', 'ry', 'rz']) not driven by other nodes
    (keys are fine). """
    attrs = []
    for channel in channels:
        for attr in TRANSFORM_ATTRS[channel]:
            plug = '{}.{}'.format(node, attr)
            if not cmds.getAttr(plug, keyable=True) or cmds.getAttr(plug, lock=True):
                continue
            inputs = cmds.listConnections(plug, source=True, destination=False, skipConversionNodes=True) or []
            if all(cmds.nodeType(node_input).startswith('animCurve') for node_input in inputs):
                attrs.append(attr)
    return attrs


def clear_animation(controls):
    """ Deletes the transform keys of the controls. """
    cmds.cutKey(controls, attribute=[attr for attrs in TRANSFORM_ATTRS.values() for attr in attrs], clear=True)


def reset_controls(controls):
    """ Sets the controls free transform attributes back to their default value (rest pose). """
    for ctrl in controls:
        for attr in free_attrs(ctrl):
            default = cmds.attributeQuery(attr, node=ctrl, listDefault=True)[0]
            cmds.setAttr('{}.{}'.format(ctrl, attr), default)


def _world_matrix_plugs(nodes):
    plugs = {}
    for node in nodes:
        selection = om.MSelectionList()
        selection.add(node)
        plug = om.MFnDependencyNode(selection.getDependNode(0)).findPlug('worldMatrix', False)
        plugs[node] = plug.elementByLogicalIndex(0)
    return plugs


def _read(plugs):
    return {node: om.MFnMatrixData(plug.asMObject()).matrix() for node, plug in plugs.items()}


def _moved(a, b):
    return max(abs(x - y) for x, y in zip(a, b)) > PROBE_TOLERANCE


def _rigid(root, joints, rest, poses):
    """ bool: The joints keep their rest offset to root in every pose. """
    for pose in poses:
        for joint in joints:
            if _moved(rest[joint] * rest[root].inverse(), pose[joint] * pose[root].inverse()):
                return False
    return True


# ------------------------------------------------------------------ control -> joint map

def control_joint_map(namespace='', progress=None, ik=True):
    """ Matches the rig controls to the skeleton joints they drive, with the rig in FK at rest, then the IK
    controls (see _match_ik_controls()).

    The rig is probed in FK at rest, its IKFK blends and control values are restored afterwards (keyed
    controls are evaluated with their keys, see clear_animation()). Each control is nudged (a free rotate
    axis and a free translate axis). A control moving one joint and its moved children rigidly (FK) matches
    that joint, a control deforming them (eg. spline controls) matches the moved joint closest to its pivot,
    the highest one on ties. Controls moving nothing are skipped (eg. IK controls in FK), so are ties between several joints at the
    same level. When several controls match a joint the most specific one is kept: the one moving the fewest
    joints, then the deepest in the hierarchy (eg. root_ctrl over global_ctrl), then not a master control.
    The others are kept too when they place joints it doesn't move, following the joint these hang from (see
    _placed_joints(), _hanging_from()).

    Args:
        namespace (str): Rig namespace ('' or 'name:').
        progress (callable | None): Called with (index, count, control) before each control is nudged.
        ik (bool): Matches the IK controls too.

    Returns:
        tuple(dict{str:str}, dict{str:str}): {control: joint} (names without namespace), and the skipped
            controls {control: reason}.
    """
    group = rig_group(namespace)
    controls = rig_controls(group)
    saved = {plug: cmds.getAttr(plug) for plug in ikfk_attributes(namespace) +
             ['{}.{}'.format(ctrl, attr) for ctrl in controls for attr in free_attrs(ctrl)]}
    try:
        set_rest_pose(namespace, controls)
        joints = bound_joints(group)
        mapping, skipped = _match_controls(joints, controls, progress)
        if ik:
            # IK only controls, not the ones losing a joint to an FK control (eg. spline IK controls)
            candidates = [ctrl for ctrl in controls if is_ik_control(ctrl) and
                          'moves no joint' in skipped.get(short_name(ctrl), '')]
            ik_mapping, ik_skipped = _match_ik_controls(namespace, joints, candidates, progress)
            for ctrl in ik_mapping:
                skipped.pop(ctrl, None)
            mapping.update(ik_mapping)
            skipped.update(ik_skipped)
        return mapping, skipped
    finally:
        for plug, value in saved.items():
            cmds.setAttr(plug, value)


def set_rest_pose(namespace, controls):
    """ Switches the rig to FK and resets the controls to their rest pose. """
    for attr in ikfk_attributes(namespace):
        cmds.setAttr(attr, 0)
    reset_controls(controls)


def _match_controls(joints, controls, progress):
    plugs = _world_matrix_plugs(joints.values())
    rest = _read(plugs)
    depth = {joint: joint.count('|') for joint in joints.values()}

    positions = {joint: om.MTransformationMatrix(matrix).translation(om.MSpace.kWorld) for joint, matrix in rest.items()}

    candidates, skipped, moved_by = {}, {}, {}
    for index, ctrl in enumerate(controls):
        if progress:
            progress(index, len(controls), short_name(ctrl))
        probes = [(attrs[0], value) for attrs, value in ((free_attrs(ctrl, 'r'), PROBE_ROTATION),
                                                           (free_attrs(ctrl, 't'), PROBE_TRANSLATION)) if attrs]
        if not probes:
            skipped[short_name(ctrl)] = 'no free rotate/translate channel'
            continue
        moved, poses = set(), []
        for attr, value in probes:
            plug = '{}.{}'.format(ctrl, attr)
            cmds.setAttr(plug, cmds.getAttr(plug) + value)
            pose = _read(plugs)
            cmds.setAttr(plug, cmds.getAttr(plug) - value)
            moved.update(joint for joint, matrix in pose.items() if _moved(matrix, rest[joint]))
            poses.append(pose)
        if not moved:
            skipped[short_name(ctrl)] = 'moves no joint (IK or unbound)'
            continue

        # FK like: the control moves one joint and its moved children rigidly, it matches that joint
        roots = [joint for joint in moved if not any(joint.startswith(other + '|') for other in moved)]
        if len(roots) == 1 and _rigid(roots[0], moved, rest, poses):
            match = roots[0]
        else:
            # deforming (eg. spline controls): the moved joint nearest the control pivot
            pivot = om.MVector(cmds.xform(ctrl, query=True, worldSpace=True, rotatePivot=True))
            distance = {joint: (positions[joint] - pivot).length() for joint in moved}
            closest = min(distance.values())
            nearest = [joint for joint in moved if distance[joint] - closest <= max(1e-3, closest * 1e-3)]
            top = min(depth[joint] for joint in nearest)
            tops = [joint for joint in nearest if depth[joint] == top]
            if len(tops) > 1:
                skipped[short_name(ctrl)] = 'ambiguous, moves {}'.format(', '.join(sorted(short_name(j) for j in tops)[:4]))
                continue
            match = tops[0]
        candidates.setdefault(short_name(match), []).append((len(moved), -ctrl.count('|'), '_master' in ctrl, ctrl))
        moved_by[ctrl] = moved

    for ctrls in candidates.values():
        ctrls.sort()
    kept = {joint: ctrls[0][-1] for joint, ctrls in candidates.items()}
    mapping = {short_name(ctrl): joint for joint, ctrl in kept.items()}
    for joint, ctrls in candidates.items():
        for item in ctrls[1:]:
            ctrl = item[-1]
            placed = [] if item[2] else _placed_joints(moved_by[ctrl] - moved_by[kept[joint]], kept)
            if placed:
                mapping[short_name(ctrl)] = _hanging_from(placed, joints) or joint
            else:
                skipped[short_name(ctrl)] = '{} is matched by {}'.format(joint, short_name(kept[joint]))
    return mapping, skipped


def _match_ik_controls(namespace, joints, controls, progress):
    """ Matches IK controls (moving no joint in FK) with the rig switched to IK at rest, like FK controls (eg.
    hand_l_ik_ctrl matches the hand joint, footBall_l_ik_ctrl the toe joint). Pole vectors match the upper
    joint of their IK chain, connect_controls() makes them follow the limb bend. """
    for attr in ikfk_attributes(namespace):
        cmds.setAttr(attr, 1)
    chains = {ctrl: pole_vector_chain(ctrl) for ctrl in controls}
    mapping, skipped = _match_controls(joints, [ctrl for ctrl in controls if not chains[ctrl]], progress)
    for ctrl, chain in chains.items():
        if not chain:
            continue
        upper, distance = _nearest_joint(chain[0], joints.values())
        length = om.MVector([a - b for a, b in zip(cmds.xform(chain[-1], query=True, worldSpace=True, translation=True),
                                                    cmds.xform(chain[0], query=True, worldSpace=True, translation=True))]).length()
        if upper is None or distance > max(1e-3, length * 0.01):
            skipped[short_name(ctrl)] = 'pole vector of a chain starting on no skeleton joint'
        else:
            mapping[short_name(ctrl)] = short_name(upper)
    return mapping, skipped


def _placed_joints(extra, kept):
    """ list[str]: A control matching an already matched joint is baked too when it moves joints the kept
    control doesn't (extra) whose own control can't translate (eg. FK legs attached to body_offset_ctrl while
    body_ctrl matches the same joint): it places them. Returns these joints (long names), [] when not needed. """
    roots = [joint for joint in extra if not any(joint.startswith(other + '|') for other in extra)]
    placed = []
    for root in roots:
        ctrl = kept.get(short_name(root))
        if ctrl and not free_attrs(ctrl, 't'):
            placed.append(root)
    return placed


def _hanging_from(placed, joints):
    """ str | None: Skeleton joint (name) most of the placed joints are children of (eg. Pelvis for the legs): the
    control placing them follows it, so they keep their offset to it like in the skeleton. None when they hang
    from no bound joint. """
    bound = set(joints.values())
    parents = []
    for joint in placed:
        parent = cmds.listRelatives(joint, parent=True, fullPath=True)
        if parent and parent[0] in bound:
            parents.append(parent[0])
    if not parents:
        return None
    return short_name(max(sorted(set(parents)), key=parents.count))


def skeleton_root(joints):
    """ str: Top joint (name without namespace) of the skeleton holding the joints (long names), '' without
    joints. """
    if not joints:
        return ''
    joint = min(joints, key=lambda joint: joint.count('|'))
    parent = cmds.listRelatives(joint, parent=True, fullPath=True)
    while parent and cmds.nodeType(parent[0]) == 'joint':
        joint = parent[0]
        parent = cmds.listRelatives(joint, parent=True, fullPath=True)
    return short_name(joint)


def save_matcher(file_path, mapping, root=''):
    """ Writes a {control: joint} map as a matcher JSON file (names without namespace), in the Controls Matcher
    format (controlsMatcher tool): {"skeletonRoot": root, "entries": [{"control": ..., "parent": joint}]}. """
    entries = [{'control': ctrl, 'parent': joint} for ctrl, joint in sorted(mapping.items())]
    with open(file_path, 'w') as handle:
        json.dump({'skeletonRoot': root, 'entries': entries}, handle, indent=2)
    return file_path


def load_matcher(file_path):
    """ dict{str:str}: {control: joint} read from a matcher JSON file (namespaces stripped), entries without
    joint skipped. """
    with open(file_path) as handle:
        data = json.load(handle)
    mapping = {}
    for entry in data.get('entries', []):
        joint = entry.get('parent') or entry.get('joint')
        if entry.get('control') and joint:
            mapping[short_name(entry['control'])] = short_name(joint)
    return mapping


# ------------------------------------------------------------------ animation source

def import_animation(fbx_path, namespace=SOURCE_NAMESPACE, use_frame_rate=True):
    """ Imports an FBX animation in its own namespace.

    Args:
        fbx_path (str): FBX file.
        namespace (str): Namespace the file is imported in (emptied first if it exists).
        use_frame_rate (bool): Sets the scene frame rate and playback range to the FBX ones.

    Returns:
        tuple(str, float, float): Namespace (with ':'), start and end frames of the animation.
    """
    if not os.path.isfile(fbx_path):
        raise RuntimeError('FBX file not found: {}'.format(fbx_path))
    if not cmds.pluginInfo('fbxmaya', query=True, loaded=True):
        cmds.loadPlugin('fbxmaya', quiet=True)
    remove_namespace(namespace)
    cmds.namespace(add=namespace)
    current = cmds.namespaceInfo(currentNamespace=True, absoluteName=True)
    cmds.namespace(set=':' + namespace)
    try:
        mel.eval('FBXResetImport')
        mel.eval('FBXImportMode -v add')
        mel.eval('FBXImportSetMayaFrameRate -v {}'.format('true' if use_frame_rate else 'false'))
        mel.eval('FBXImportFillTimeline -v {}'.format('true' if use_frame_rate else 'false'))
        for option in ('FBXImportCameras', 'FBXImportLights', 'FBXImportSkins', 'FBXImportShapes'):
            mel.eval('{} -v false'.format(option))
        mel.eval('FBXImport -f "{}"'.format(fbx_path.replace('\\', '/')))
    finally:
        cmds.namespace(set=current)

    joints = list(source_joints(namespace + ':').values())
    times = (cmds.keyframe(joints, query=True, timeChange=True) or []) if joints else []
    if use_frame_rate or not times:
        start, end = cmds.playbackOptions(query=True, minTime=True), cmds.playbackOptions(query=True, maxTime=True)
    else:
        start, end = min(times), max(times)
    return namespace + ':', start, end


def remove_namespace(namespace):
    """ Deletes a namespace and its content (the imported animation). """
    if cmds.namespace(exists=':' + namespace):
        cmds.namespace(removeNamespace=':' + namespace, deleteNamespaceContent=True)


def source_joints(namespace):
    """ dict{str:str}: {joint name without namespace: node} of the animation joints, nested namespaces
    included (eg. an FBX exported from a namespace). """
    if not namespace.strip(':'):
        nodes = cmds.ls(type='joint', long=True)
    elif cmds.namespace(exists=':' + namespace.strip(':')):
        content = cmds.namespaceInfo(':' + namespace.strip(':'), listOnlyDependencyNodes=True, recurse=True) or []
        nodes = cmds.ls(content, type='joint', long=True)
    else:
        nodes = []
    return {short_name(joint): joint for joint in nodes or []}


# ------------------------------------------------------------------ baking

def connect_controls(mapping, rig_joints, anim_joints, namespace=''):
    """ Drives the matched controls with the animation joints: control world = rest offset to the rig
    joint * animation joint world, converted to the control parent space (multMatrix/decomposeMatrix on its
    free translate/rotate channels). Pole vectors follow their limb plane instead (see _pole_vector_world()).
    Call with the rig at rest.

    Returns:
        tuple(dict{str:list[str]}, list[str]): {control: driven attributes} and the created nodes.
    """
    # every rest offset first: a connected control moves the rig (eg. body_ctrl moves the joint body_offset_ctrl
    # is matched to)
    offsets, nodes = {}, []
    for ctrl_name, joint in mapping.items():
        ctrl = namespace + ctrl_name
        if not cmds.objExists(ctrl) or joint not in rig_joints or joint not in anim_joints:
            continue
        attrs = free_attrs(ctrl, 'tr')
        if not attrs:
            continue
        world = om.MMatrix(cmds.getAttr(ctrl + '.worldMatrix[0]'))
        pole_joints = _pole_vector_joints(ctrl, rig_joints[joint], rig_joints)
        if pole_joints and all(name in anim_joints for name in pole_joints):
            middle, end = pole_joints
            rig_blend = _halfway(ctrl_name + '_rest', rig_joints[joint], rig_joints[middle])
            offset = world * om.MMatrix(cmds.getAttr(rig_blend + '.outputMatrix')).inverse()
            cmds.delete(rig_blend)
            distance = (om.MTransformationMatrix(world).translation(om.MSpace.kWorld) -
                        om.MVector(cmds.xform(rig_joints[middle], query=True, worldSpace=True, translation=True))).length()
            driver, pole_nodes = _pole_vector_world(ctrl_name, offset, distance, anim_joints[joint],
                                                    anim_joints[middle], anim_joints[end])
            nodes += pole_nodes
            offsets[ctrl_name] = (attrs, om.MMatrix(), driver)
        else:
            offset = world * om.MMatrix(cmds.getAttr(rig_joints[joint] + '.worldInverseMatrix[0]'))
            offsets[ctrl_name] = (attrs, offset, anim_joints[joint] + '.worldMatrix[0]')

    driven = {}
    for ctrl_name, (attrs, offset, driver) in offsets.items():
        ctrl = namespace + ctrl_name
        mult = cmds.createNode('multMatrix', name='{}_bake_mmtx'.format(ctrl_name))
        decomp = cmds.createNode('decomposeMatrix', name='{}_bake_dmtx'.format(ctrl_name))
        nodes += [mult, decomp]
        cmds.setAttr(mult + '.matrixIn[0]', list(offset), type='matrix')
        cmds.connectAttr(driver, mult + '.matrixIn[1]')
        cmds.connectAttr(ctrl + '.parentInverseMatrix[0]', mult + '.matrixIn[2]')
        cmds.connectAttr(mult + '.matrixSum', decomp + '.inputMatrix')
        cmds.connectAttr(ctrl + '.rotateOrder', decomp + '.inputRotateOrder')
        for attr in attrs:
            channel, axis = attr[0], attr[1].upper()
            cmds.connectAttr('{}.{}{}'.format(decomp, DECOMPOSE_OUTPUTS[channel], axis), '{}.{}'.format(ctrl, attr), force=True)
        driven[ctrl] = attrs
    return driven, nodes


def _pole_vector_joints(ctrl, upper, rig_joints):
    """ tuple(str, str) | None: Names of the skeleton joints matching the middle joint and the end of the IK
    chain the control is the pole vector of (under upper, the joint it's matched to), None for other controls. """
    chain = pole_vector_chain(ctrl)
    if not chain:
        return None
    middle, _ = _nearest_joint(chain[1], [joint for joint in rig_joints.values() if joint.startswith(upper + '|')])
    end, _ = _nearest_joint(chain[2], [joint for joint in rig_joints.values() if middle and joint.startswith(middle + '|')])
    return (short_name(middle), short_name(end)) if end else None


def _halfway(name, first, second):
    """ str: blendMatrix node halfway between two nodes world matrices. """
    blend = cmds.createNode('blendMatrix', name='{}_bmtx'.format(name))
    cmds.connectAttr(first + '.worldMatrix[0]', blend + '.inputMatrix')
    cmds.connectAttr(second + '.worldMatrix[0]', blend + '.target[0].targetMatrix')
    cmds.setAttr(blend + '.target[0].weight', 0.5)
    return blend


def _pole_vector_world(name, offset, distance_to_middle, upper, middle, end):
    """ Pole vector world matrix following an animated limb (joints upper, middle, end): out from the middle
    joint, square to the upper/end line, at its rest distance to the middle joint (like the IK/FK match tool),
    so the IK chain bends like the animation, on the same side. Straightening limbs (under 10 degrees bend)
    blend to its rest offset to the frame halfway between upper and middle, where the bend direction is
    undefined.

    Returns:
        tuple(str, list[str]): World matrix plug and the created nodes.
    """
    nodes = []

    def node(node_type, suffix, **values):
        new = cmds.createNode(node_type, name='{}_bake_{}'.format(name, suffix))
        nodes.append(new)
        for attr, value in values.items():
            cmds.setAttr('{}.{}'.format(new, attr), value)
        return new

    def position(joint, suffix):
        decomp = node('decomposeMatrix', suffix + '_dmtx')
        cmds.connectAttr(joint + '.worldMatrix[0]', decomp + '.inputMatrix')
        return decomp + '.outputTranslate'

    def subtract(first, second, suffix):
        pma = node('plusMinusAverage', suffix + '_pma', operation=2)
        cmds.connectAttr(first, pma + '.input3D[0]')
        cmds.connectAttr(second, pma + '.input3D[1]')
        return pma + '.output3D'

    def vector_product(first, second, operation, suffix, normalize=False):
        product = node('vectorProduct', suffix + '_vprd', operation=operation, normalizeOutput=normalize)
        cmds.connectAttr(first, product + '.input1')
        if second:
            cmds.connectAttr(second, product + '.input2')
        return product + '.output'

    def distance(first, second, suffix):
        between = node('distanceBetween', suffix + '_dist')
        cmds.connectAttr(first, between + '.point1')
        if second:
            cmds.connectAttr(second, between + '.point2')
        return between + '.distance'

    # rest offset to the halfway frame
    blend = _halfway(name + '_bake', upper, middle)
    nodes.append(blend)
    frame = node('multMatrix', 'frame_mmtx')
    cmds.setAttr(frame + '.matrixIn[0]', list(offset), type='matrix')
    cmds.connectAttr(blend + '.outputMatrix', frame + '.matrixIn[1]')
    frame_decomp = node('decomposeMatrix', 'frame_dmtx')
    cmds.connectAttr(frame + '.matrixSum', frame_decomp + '.inputMatrix')
    frame_position = frame_decomp + '.outputTranslate'

    # bend direction: the middle joint offset from the upper/end line
    upper_position, middle_position, end_position = (position(upper, 'upper'), position(middle, 'middle'),
                                                      position(end, 'end'))
    first, second = subtract(middle_position, upper_position, 'first'), subtract(end_position, middle_position, 'second')
    line = subtract(end_position, upper_position, 'line')
    ratio = node('multiplyDivide', 'ratio_mdv', operation=2)
    cmds.connectAttr(vector_product(first, line, 1, 'first_dot') + 'X', ratio + '.input1X')
    cmds.connectAttr(vector_product(line, line, 1, 'line_dot') + 'X', ratio + '.input2X')
    projection = node('multiplyDivide', 'projection_mdv')
    cmds.connectAttr(line, projection + '.input1')
    for axis in 'XYZ':
        cmds.connectAttr(ratio + '.outputX', projection + '.input2' + axis)
    bend = vector_product(subtract(first, projection + '.output', 'bend'), None, 0, 'bend', normalize=True)
    reach = node('multiplyDivide', 'reach_mdv')
    cmds.connectAttr(bend, reach + '.input1')
    for axis in 'XYZ':
        cmds.setAttr(reach + '.input2' + axis, distance_to_middle)
    bent = node('plusMinusAverage', 'bent_pma')
    cmds.connectAttr(middle_position, bent + '.input3D[0]')
    cmds.connectAttr(reach + '.output', bent + '.input3D[1]')
    cross = vector_product(first, second, 2, 'cross')

    # weight: sine of the bend angle (|first x second| / (|first| |second|)), full at 10 degrees
    lengths = node('multDoubleLinear', 'lengths_mdl')
    cmds.connectAttr(distance(upper_position, middle_position, 'first'), lengths + '.input1')
    cmds.connectAttr(distance(middle_position, end_position, 'second'), lengths + '.input2')
    sine = node('multiplyDivide', 'sine_mdv', operation=2)
    cmds.connectAttr(distance(cross, None, 'cross'), sine + '.input1X')
    cmds.connectAttr(lengths + '.output', sine + '.input2X')
    weight = node('clamp', 'weight_clp', maxR=1.0)
    scale = node('multDoubleLinear', 'weight_mdl', input2=1.0 / pymath.sin(pymath.radians(10.0)))
    cmds.connectAttr(sine + '.outputX', scale + '.input1')
    cmds.connectAttr(scale + '.output', weight + '.inputR')
    world_position = node('blendColors', 'position_bcl')
    cmds.connectAttr(bent + '.output3D', world_position + '.color1')
    cmds.connectAttr(frame_position, world_position + '.color2')
    cmds.connectAttr(weight + '.outputR', world_position + '.blender')

    world = node('composeMatrix', 'world_cmtx')
    cmds.connectAttr(world_position + '.output', world + '.inputTranslate')
    cmds.connectAttr(frame_decomp + '.outputQuat', world + '.inputQuat')
    cmds.setAttr(world + '.useEulerRotation', False)
    return world + '.outputMatrix', nodes


def bake_controls(driven, start, end):
    """ Bakes the driven control attributes every frame, then applies an euler filter to the rotations. """
    plugs = ['{}.{}'.format(ctrl, attr) for ctrl, attrs in driven.items() for attr in attrs]
    if not plugs:
        return []
    cmds.bakeResults(plugs, time=(start, end), sampleBy=1.0, simulation=True, disableImplicitControl=True,
                     preserveOutsideKeys=False, sparseAnimCurveBake=False, minimizeRotation=True)
    curves = cmds.listConnections([plug for plug in plugs if plug.rpartition('.')[2].startswith('r')],
                                  source=True, destination=False, type='animCurve') or []
    if curves:
        cmds.filterCurve(curves, filter='euler')
    return plugs


def measure(rig_joints, anim_joints, start, end, step=1.0):
    """ Compares the rig joints with the animation joints over a frame range.

    Returns:
        list[tuple(str, float, float)]: (joint, max position distance, max rotation angle in degrees), furthest first.
    """
    pairs = [(name, rig_joints[name], anim_joints[name]) for name in rig_joints if name in anim_joints]
    rig_plugs = _world_matrix_plugs([rig for _, rig, _ in pairs])
    anim_plugs = _world_matrix_plugs([anim for _, _, anim in pairs])
    errors = {name: [0.0, 0.0] for name, _, _ in pairs}
    frame = start
    while frame <= end + 1e-6:
        cmds.currentTime(frame, update=True)
        rig, anim = _read(rig_plugs), _read(anim_plugs)
        for name, rig_joint, anim_joint in pairs:
            a, b = om.MTransformationMatrix(rig[rig_joint]), om.MTransformationMatrix(anim[anim_joint])
            distance = (a.translation(om.MSpace.kWorld) - b.translation(om.MSpace.kWorld)).length()
            dot = abs(sum(x * y for x, y in zip(a.rotation(asQuaternion=True), b.rotation(asQuaternion=True))))
            angle = pymath.degrees(2.0 * pymath.acos(min(1.0, dot)))
            errors[name][0] = max(errors[name][0], distance)
            errors[name][1] = max(errors[name][1], angle)
        frame += step
    return sorted(((name, d, a) for name, (d, a) in errors.items()), key=lambda item: (-item[1], -item[2]))


def bake_from_source(source, namespace='', start=None, end=None, matcher=None, progress=None, ik=True, ik_mode=False):
    """ Bakes an animated skeleton of the scene (eg. an imported FBX) onto a rig.

    The rig controls and IKFK blend keys are deleted, the rig is switched to FK and reset to its rest pose,
    the matched controls (matcher file, or control_joint_map()) are baked over the frame range, the others
    keep their rest pose. The rig joints are then compared with the animation joints (see measure()), in FK
    and with the rig switched to IK when IK controls were baked.

    Args:
        source (str): Namespace of the animation joints ('' or 'name:'), named like the rig skeleton joints.
        namespace (str): Rig namespace ('' or 'name:').
        start (float | None): First frame, defaults to the playback start.
        end (float | None): Last frame, defaults to the playback end.
        matcher (str | dict | None): Matcher JSON file or {control: joint}, None matches automatically.
        progress (callable | None): Called with (step, total, message), 4 steps.
        ik (bool): Bakes the IK controls too (matcher entries of IK controls are ignored otherwise), the
            controls aiming at pole vectors (PV_AIM_ATTR) are set to 0.
        ik_mode (bool): Leaves the rig in IK, otherwise in FK.

    Returns:
        dict: {'frames': (start, end), 'baked': {control: joint}, 'skipped': {control: reason},
            'missing_joints': rig joints missing from the animation, 'errors': see measure(), 'ik_errors':
            errors with the rig in IK, [] when no IK control is baked}.
    """
    def report(step, message):
        if progress:
            progress(step, 4, message)

    start = cmds.playbackOptions(query=True, minTime=True) if start is None else start
    end = cmds.playbackOptions(query=True, maxTime=True) if end is None else end
    group = rig_group(namespace)
    rig_joints = bound_joints(group)
    if not rig_joints:
        raise RuntimeError('{} drives no skeleton joint.'.format(group))
    anim_joints = source_joints(source)
    if not any(name in anim_joints for name in rig_joints):
        raise RuntimeError('The animation has no joint named like the {} skeleton joints.'.format(group))

    report(0, 'Matching controls')
    # previous animation is replaced: the rest pose is the baking reference
    controls = rig_controls(group)
    clear_animation(controls)
    ikfk = ikfk_attributes(namespace)
    if ikfk:
        cmds.cutKey(ikfk, clear=True)
    if matcher is None:
        mapping, skipped = control_joint_map(namespace, ik=ik)
    else:
        mapping = load_matcher(matcher) if isinstance(matcher, str) else dict(matcher)
        skipped = {}
        if not ik:
            mapping = {ctrl: joint for ctrl, joint in mapping.items() if not is_ik_control(ctrl)}
    if ik:
        # aims added in IK only would turn the baked controls away from the animation (Wing pv_aim_rows)
        aims = ['{}.{}'.format(ctrl, PV_AIM_ATTR) for ctrl in controls if cmds.attributeQuery(PV_AIM_ATTR, node=ctrl, exists=True)]
        if aims:
            cmds.cutKey(aims, clear=True)
            for aim in aims:
                cmds.setAttr(aim, 0)
    set_rest_pose(namespace, controls)

    driven, nodes = connect_controls(mapping, rig_joints, anim_joints, namespace)
    try:
        report(1, 'Baking {} controls'.format(len(driven)))
        cmds.refresh(suspend=True)
        try:
            bake_controls(driven, start, end)
        finally:
            cmds.refresh(suspend=False)
    finally:
        existing = [node for node in nodes if cmds.objExists(node)]
        if existing:
            cmds.delete(existing)

    report(2, 'Checking the result')
    errors = measure(rig_joints, anim_joints, start, end)
    ik_errors = []
    if ikfk and any(is_ik_control(ctrl) for ctrl in driven):
        report(3, 'Checking the result in IK')
        for attr in ikfk:
            cmds.setAttr(attr, 1)
        ik_errors = measure(rig_joints, anim_joints, start, end)
    for attr in ikfk:
        cmds.setAttr(attr, 1 if ik_mode else 0)
    cmds.currentTime(start)
    report(4, 'Done')

    unmatched = [ctrl for ctrl in mapping if namespace + ctrl not in driven]
    for ctrl in unmatched:
        skipped[ctrl] = 'control or joint not found'
    return {'frames': (start, end),
            'baked': {ctrl: joint for ctrl, joint in mapping.items() if ctrl not in unmatched},
            'skipped': skipped,
            'missing_joints': sorted(name for name in rig_joints if name not in anim_joints),
            'errors': errors,
            'ik_errors': ik_errors}


def bake_animation(fbx_path, namespace='', matcher=None, use_frame_rate=True, keep_source=False, progress=None,
                   ik=True, ik_mode=False):
    """ Imports an FBX skeleton animation and bakes it onto a rig of the scene (see bake_from_source()).

    Args:
        fbx_path (str): Animation FBX (skeleton joints named like the rig skeleton).
        namespace (str): Rig namespace ('' or 'name:').
        matcher (str | dict | None): Matcher JSON file or {control: joint}, None matches automatically.
        use_frame_rate (bool): Uses the FBX frame rate and range for the scene.
        keep_source (bool): Keeps the imported animation (SOURCE_NAMESPACE), otherwise deleted once baked.
        progress (callable | None): Called with (step, total, message).
        ik (bool): Bakes the IK controls too.
        ik_mode (bool): Leaves the rig in IK, otherwise in FK.

    Returns:
        dict: See bake_from_source().
    """
    if progress:
        progress(0, 5, 'Importing {}'.format(os.path.basename(fbx_path)))
    rig_group(namespace)
    source, start, end = import_animation(fbx_path, use_frame_rate=use_frame_rate)
    try:
        step = (lambda index, total, message: progress(index + 1, 5, message)) if progress else None
        return bake_from_source(source, namespace, start, end, matcher=matcher, progress=step, ik=ik, ik_mode=ik_mode)
    finally:
        if not keep_source:
            remove_namespace(source.rstrip(':'))


def reference_rig(rig_path, namespace=None):
    """ References a rig file, namespace defaults to the file name. Returns the namespace with ':'. """
    namespace = namespace or os.path.splitext(os.path.basename(rig_path))[0]
    reference = cmds.file(rig_path, reference=True, namespace=namespace)
    return cmds.referenceQuery(reference, namespace=True).lstrip(':') + ':'
