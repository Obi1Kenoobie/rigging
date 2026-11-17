"""Picker pose tools: mirror names, select mirror, mirror / flip / reset / key poses, IK/FK match (no Qt).

Sides are name tokens: 'l' / 'r' with optional f/m/b and digits ('_l_', '_r', '_lf2_'), see rigging.utils.name.

Mirror and flip work in local (channel) space, so a left arm pose copies to the right arm whatever the spine is
doing. For a control A and its mirror control B the local sign matrix F maps B channel space to A's:

    F = P_B * X * P_A^-1  (row vectors as in Maya), snapped to the closest signed axis permutation

where P_A, P_B are the rest frames their rotate (or translate) channels live in, in global control space, and X
the mirror reflection. B's channels are then  R_B = F * R_A * F^-1,  t_B = t_A * F^-1, which handles behavior
mirrored (negatively scaled) and orientation mirrored setups alike.

The rest frames are read once per rig (rest_frames()): every control is set to its default values with the undo
queue off, the frames are read and the pose is put back. They're cached per rig (global control uuid), call
clear_cache() when a rig changes (eg. reference reloaded).

Center controls are their own mirror: flip reflects them, mirror makes them symmetrical.
"""
import re

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.picker import data


SIDE_TOKEN = re.compile(r'^([lr])([fmb]?\d*)$')
SIDE_SWAP = {'l': 'r', 'r': 'l'}
MIRROR_AXES = {'x': 0, 'y': 1, 'z': 2}
TRANSFORM_ATTRS = ('translateX', 'translateY', 'translateZ', 'rotateX', 'rotateY', 'rotateZ')
SKIPPED_ATTRS = TRANSFORM_ATTRS + ('scaleX', 'scaleY', 'scaleZ', 'visibility')

# {global control uuid: {control: (rotate frame, translate frame)}}, see rest_frames()
_REST_CACHE = {}


# ------------------------------------------------------------------ names

def _split(name):
    namespace, _, short = name.split('|')[-1].rpartition(':')
    return (namespace + ':' if namespace else ''), short


def side(name):
    """ 'l', 'r' or '' (center) from the side tokens of name. """
    for token in _split(name)[1].split('_'):
        match = SIDE_TOKEN.match(token)
        if match:
            return match.group(1)
    return ''


def mirror_name(name):
    """ name with its side tokens swapped (l <-> r), namespace kept. Center names come back unchanged. """
    namespace, short = _split(name)
    tokens = []
    for token in short.split('_'):
        match = SIDE_TOKEN.match(token)
        tokens.append(SIDE_SWAP[match.group(1)] + match.group(2) if match else token)
    return namespace + '_'.join(tokens)


def mirror_controls(controls):
    """ Existing mirror controls of controls (centers return themselves), order kept, no duplicates. """
    result = []
    for ctrl in controls:
        mirrored = mirror_name(ctrl)
        if cmds.objExists(mirrored) and mirrored not in result:
            result.append(mirrored)
    return result


def select_mirror(controls, add=False):
    mirrored = mirror_controls(controls)
    if add:
        cmds.select(mirrored, add=True)
    else:
        cmds.select(mirrored, replace=True)
    return mirrored


# ------------------------------------------------------------------ frames

def _rotation(matrix):
    """ Rotation part of matrix with normalized rows (scale removed), as an MMatrix. """
    rows = []
    for i in range(3):
        row = om.MVector(matrix[i * 4], matrix[i * 4 + 1], matrix[i * 4 + 2])
        row = row.normal() if row.length() > 1e-9 else row
        rows.extend([row.x, row.y, row.z, 0.0])
    return om.MMatrix(rows + [0.0, 0.0, 0.0, 1.0])


def _snap(matrix):
    """ Closest signed axis permutation of a rotation/reflection matrix (unchanged if rows share an axis). """
    rows, used = [], set()
    for i in range(3):
        values = [matrix[i * 4 + j] for j in range(3)]
        j = max(range(3), key=lambda k: abs(values[k]))
        used.add(j)
        row = [0.0, 0.0, 0.0, 0.0]
        row[j] = 1.0 if values[j] > 0 else -1.0
        rows.extend(row)
    if len(used) < 3:
        return matrix
    return om.MMatrix(rows + [0.0, 0.0, 0.0, 1.0])


def _euler(node):
    values = [om.MAngle(value, om.MAngle.kDegrees).asRadians() for value in cmds.getAttr(node + '.rotate')[0]]
    return om.MEulerRotation(values, cmds.getAttr(node + '.rotateOrder'))


def rotate_frame(node):
    """ World rotation the rotate channels of node live in (world = R * frame), joint orient included. """
    world = om.MMatrix(cmds.getAttr(node + '.worldMatrix[0]'))
    return _rotation(_euler(node).asMatrix().inverse() * _rotation(world))


def translate_frame(node):
    """ World rotation the translate channels of node live in (offset parent matrix * parent matrix). """
    parent = om.MMatrix(cmds.getAttr(node + '.parentMatrix[0]'))
    if cmds.attributeQuery('offsetParentMatrix', node=node, exists=True):
        parent = om.MMatrix(cmds.getAttr(node + '.offsetParentMatrix')) * parent
    return _rotation(parent)


def reflection(axis='x'):
    """ Reflection matrix across the plane normal to axis. """
    scale = [1.0, 1.0, 1.0]
    scale[MIRROR_AXES[axis]] = -1.0
    return om.MMatrix([scale[0], 0, 0, 0, 0, scale[1], 0, 0, 0, 0, scale[2], 0, 0, 0, 0, 1])


def rig_of(node):
    """ Global control of the rig node belongs to (the global_ctrl of its namespace), None if there's none. """
    candidate = _split(node)[0] + data.GLOBAL_CTRL
    return candidate if cmds.objExists(candidate) else None


def _global_space(global_ctrl):
    """ Inverse rotation of the global control (world -> global space), identity without one. """
    if not global_ctrl:
        return om.MMatrix()
    return _rotation(om.MMatrix(cmds.getAttr(global_ctrl + '.worldMatrix[0]'))).inverse()


def _keyable_plugs(node):
    plugs = []
    for attr in cmds.listAttr(node, keyable=True, scalar=True) or []:
        plug = '{}.{}'.format(node, attr)
        if attr != 'visibility' and cmds.getAttr(plug, settable=True):
            plugs.append(plug)
    return plugs


def rest_frames(global_ctrl):
    """ {control: (rotate frame, translate frame)} of the rig controls at their default values, in global
    control space (cached, see the module doc).

    Args:
        global_ctrl (str): Global control of the rig (namespace included).
    """
    key = cmds.ls(global_ctrl, uuid=True)[0]
    if key in _REST_CACHE:
        return _REST_CACHE[key]
    rig = {'top': '|' + cmds.ls(global_ctrl, long=True)[0].split('|')[1], 'namespace': _split(global_ctrl)[0]}
    controls = data.resolve(data.rig_controls(rig), rig['namespace'])

    saved = []
    undo_state = cmds.undoInfo(query=True, state=True)
    cmds.undoInfo(stateWithoutFlush=False)
    try:
        for ctrl in controls:
            for plug in _keyable_plugs(ctrl):
                default = cmds.attributeQuery(plug.split('.', 1)[1], node=ctrl, listDefault=True)
                value = cmds.getAttr(plug)
                if default and abs(default[0] - value) > 1e-9:
                    saved.append((plug, value))
                    cmds.setAttr(plug, default[0])
        space = _global_space(global_ctrl)
        frames = {_split(ctrl)[1]: (rotate_frame(ctrl) * space, translate_frame(ctrl) * space) for ctrl in controls}
    finally:
        for plug, value in reversed(saved):
            cmds.setAttr(plug, value)
        cmds.undoInfo(stateWithoutFlush=undo_state)
    _REST_CACHE[key] = frames
    return frames


def clear_cache():
    _REST_CACHE.clear()


def _frames(node):
    """ (rotate frame, translate frame) of node in global space: its rest frames, else its current ones. """
    global_ctrl = rig_of(node)
    if global_ctrl:
        frames = rest_frames(global_ctrl).get(_split(node)[1])
        if frames:
            return frames
    space = _global_space(global_ctrl)
    return rotate_frame(node) * space, translate_frame(node) * space


def sign_matrices(source, target, axis='x'):
    """ (rotate F, translate F) mapping target local channels to source ones, see the module doc. """
    mirror = reflection(axis)
    source_rotate, source_translate = _frames(source)
    target_rotate, target_translate = _frames(target)
    return (_snap(target_rotate * mirror * source_rotate.inverse()),
            _snap(target_translate * mirror * source_translate.inverse()))


# ------------------------------------------------------------------ values

def _settable(node, attr):
    plug = '{}.{}'.format(node, attr)
    return cmds.objExists(plug) and cmds.getAttr(plug, settable=True)


def _user_attrs(node):
    """ Keyable numeric user attributes of node. """
    attrs = []
    for attr in cmds.listAttr(node, userDefined=True, keyable=True, scalar=True) or []:
        if attr in SKIPPED_ATTRS:
            continue
        if cmds.getAttr('{}.{}'.format(node, attr), type=True) in ('string', 'message', 'matrix'):
            continue
        attrs.append(attr)
    return attrs


def mirrored_values(source, target, axis='x'):
    """ Channel values of target mirroring the source pose: {attr: value}.

    Args:
        source (str): Control posed.
        target (str): Its mirror control (source itself for a center control).
        axis (str): Mirror plane normal in global control space.
    """
    rotate_sign, translate_sign = sign_matrices(source, target, axis)
    values = {}

    rotation = rotate_sign * _euler(source).asMatrix() * rotate_sign.inverse()
    current = _euler(target)
    euler = om.MTransformationMatrix(rotation).rotation().reorder(current.order).closestSolution(current)
    for attr, value in zip(('rotateX', 'rotateY', 'rotateZ'), (euler.x, euler.y, euler.z)):
        values[attr] = om.MAngle(value).asDegrees()

    translate = om.MVector(cmds.getAttr(source + '.translate')[0]) * translate_sign.inverse()
    for attr, value in zip(('translateX', 'translateY', 'translateZ'), (translate.x, translate.y, translate.z)):
        values[attr] = value

    for attr in ('scaleX', 'scaleY', 'scaleZ'):
        values[attr] = cmds.getAttr('{}.{}'.format(source, attr))

    # user attributes: same name on the mirror control, side named ones swapped on a center control
    for attr in _user_attrs(source):
        target_attr = mirror_name(attr) if source == target else attr
        if cmds.attributeQuery(target_attr, node=target, exists=True):
            values[target_attr] = cmds.getAttr('{}.{}'.format(source, attr))
    return values


def _apply(node, values):
    for attr, value in values.items():
        if _settable(node, attr):
            cmds.setAttr('{}.{}'.format(node, attr), value)


def _symmetrical(node, axis):
    """ Center control translate/rotate halfway between its pose and its flipped pose. """
    flipped = mirrored_values(node, node, axis)
    return {attr: 0.5 * (cmds.getAttr('{}.{}'.format(node, attr)) + flipped[attr]) for attr in TRANSFORM_ATTRS}


# ------------------------------------------------------------------ pose commands

def _undoable(func):
    def wrapper(*args, **kwargs):
        cmds.undoInfo(openChunk=True, chunkName=func.__name__)
        try:
            return func(*args, **kwargs)
        finally:
            cmds.undoInfo(closeChunk=True)
    wrapper.__name__ = func.__name__
    wrapper.__doc__ = func.__doc__
    return wrapper


def _prepare(controls):
    """ Existing controls, their rigs rest frames read before the undo chunk changes anything. """
    controls = [ctrl for ctrl in controls if cmds.objExists(ctrl)]
    for global_ctrl in {rig_of(ctrl) for ctrl in controls} - {None}:
        rest_frames(global_ctrl)
    return controls


def mirror_pose(controls, direction='auto', axis='x'):
    """ Copies the pose of controls to their mirror controls, center controls are made symmetrical.

    Args:
        controls (list[str]): Scene controls.
        direction (str): 'auto' (each control to its mirror, the left one wins when both sides are given),
            'l>r' or 'r>l' (the given controls and their mirrors, from one side to the other).
        axis (str): Mirror plane normal in global control space ('x', 'y' or 'z').

    Returns:
        list[str]: Controls changed.
    """
    return _mirror_pose(_prepare(controls), direction, axis)


@_undoable
def _mirror_pose(controls, direction, axis):
    pairs, centers = [], []
    pool = list(controls)
    if direction in ('l>r', 'r>l'):
        pool += [ctrl for ctrl in mirror_controls(controls) if ctrl not in pool]
    given = set(pool)
    for ctrl in pool:
        target = mirror_name(ctrl)
        if target == ctrl:
            centers.append(ctrl)
            continue
        if not cmds.objExists(target):
            continue
        ctrl_side = side(ctrl)
        if direction in ('l>r', 'r>l') and ctrl_side != direction[0]:
            continue
        if direction == 'auto' and target in given and ctrl_side != 'l':
            continue
        pairs.append((ctrl, target))

    # values read before anything moves
    updates = [(target, mirrored_values(source, target, axis)) for source, target in pairs]
    updates += [(ctrl, _symmetrical(ctrl, axis)) for ctrl in centers]
    for node, values in updates:
        _apply(node, values)
    return [node for node, _ in updates]


def flip_pose(controls, axis='x'):
    """ Swaps the mirrored poses of controls and their mirror controls, center controls are reflected.

    Returns:
        list[str]: Controls changed.
    """
    return _flip_pose(_prepare(controls), axis)


@_undoable
def _flip_pose(controls, axis):
    nodes = list(controls) + [ctrl for ctrl in mirror_controls(controls) if ctrl not in controls]
    updates = []
    for ctrl in nodes:
        target = mirror_name(ctrl)
        if cmds.objExists(target):
            updates.append((target, mirrored_values(ctrl, target, axis)))
    for node, values in updates:
        _apply(node, values)
    return [node for node, _ in updates]


@_undoable
def reset_pose(controls, transforms_only=False):
    """ Sets the keyable channels of controls to their default values.

    Args:
        transforms_only (bool): Only translate/rotate/scale, user attributes (eg. IK/FK switches) kept.
    """
    for ctrl in controls:
        if not cmds.objExists(ctrl):
            continue
        for plug in _keyable_plugs(ctrl):
            attr = plug.split('.', 1)[1]
            if transforms_only and not attr.startswith(('translate', 'rotate', 'scale')):
                continue
            default = cmds.attributeQuery(attr, node=ctrl, listDefault=True)
            if default:
                cmds.setAttr(plug, default[0])
    return controls


def key_pose(controls):
    controls = [ctrl for ctrl in controls if cmds.objExists(ctrl)]
    if controls:
        cmds.setKeyframe(controls)
    return controls


# ------------------------------------------------------------------ IK/FK

def ikfk_switches(controls):
    """ Returns [(control holding the switch data, switch attribute (scene name), current mode 'IK' | 'FK')],
    one per switch attribute of controls (see rigging.utils.ikfk_switch). """
    from rigging.utils.attribute import get_attribute_dict

    result, seen = [], set()
    for ctrl in controls:
        if not cmds.objExists(ctrl) or not cmds.attributeQuery('switcher', node=ctrl, exists=True):
            continue
        switcher = get_attribute_dict(ctrl, 'switcher') or {}
        if not switcher:
            continue
        attr = _split(ctrl)[0] + next(iter(switcher))
        if attr in seen or not cmds.objExists(attr):
            continue
        seen.add(attr)
        result.append((ctrl, attr, 'IK' if cmds.getAttr(attr) else 'FK'))
    return result


def ikfk_match(controls, key=True):
    """ Switches the IK/FK mode of the limbs of controls, matching the new mode controls to the current pose.

    Returns:
        list[str]: New mode of each switched limb.
    """
    from rigging.tools.ikfk_match import switch

    return [switch(ctrl, key_controls=key) for ctrl, _, _ in ikfk_switches(controls)]
