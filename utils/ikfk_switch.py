""" IK/FK match data of built rigs, read by rigging.tools.ikfk_match.

Every control of the modules switched by an IKFK attribute gets a 'switcher' string attribute:
{switch attribute: {'IK': {control: entry}, 'FK': {control: entry}}}, the controls of a mode in the order they
have to be set (upstream controls first). Entries (control and node names without namespace):

    {'match': node, 'offset': [16 floats]}  the control world matrix is offset * node world matrix.
    {'pole': [start, middle, end], 'distance': d, 'match': middle, 'offset': [16 floats]}
                                            pole vector control placed d away from the middle node, in
                                            the plane of the three nodes (offset from the middle node when
                                            they're aligned).
    {'reset': True}                         translate/rotate set to 0 (eg. foot roll and bank controls).

Everything is found by probing the built rig, no module needs to describe its controls:
    - the IKFK parts blendMatrix nodes whose envelope is driven by the switch attribute give the
      (FK driver, IK driver) node pairs,
    - the modules top groups whose 'ik'/'fk' attributes are driven by the switch attribute give the controls,
    - each control is moved: a control matches the driver node it moves rigidly (the one at its pivot first,
      else the topmost), several controls moving the same driver keep the topmost (the one moving the others),
      controls moving the limb without matching a driver are reset, others (eg. pivot controls) are left
      alone,
    - IK controls driving a poleVectorConstraint are placed from the FK drivers matching the IK chain.
"""
import logging

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.utils.attribute import set_attribute_dict

logger = logging.getLogger(__name__)

SWITCHER_ATTR = 'switcher'
MODES = {'FK': 0, 'IK': 1}
TOLERANCE = 1e-3


def _world(node):
    return om.MMatrix(cmds.xform(node, query=True, matrix=True, worldSpace=True))


def _position(matrix):
    return om.MVector(matrix[12], matrix[13], matrix[14])


def _matrix_list(matrix):
    return [round(value, 6) for value in matrix]


def _free_channels(ctrl):
    return [attr for attr in ('rx', 'ry', 'rz', 'tx', 'ty', 'tz')
            if cmds.getAttr('{}.{}'.format(ctrl, attr), settable=True)]


def _is_control(node):
    return node.endswith('_ctrl') and bool(cmds.listRelatives(node, shapes=True, type='nurbsCurve'))


def _short(node):
    return node.split('|')[-1]


def switch_attributes(rig_group=None):
    """ Returns {switch attribute: [(FK driver, IK driver)]} from the IKFK blendMatrix nodes envelopes.

    Args:
        rig_group (str | None): Only the blendMatrix nodes under this group's nodes connections (all if None).
    """
    switches = {}
    for blend in cmds.ls(type='blendMatrix'):
        envelope = cmds.listConnections(blend + '.envelope', plugs=True, source=True, destination=False)
        fk = cmds.listConnections(blend + '.inputMatrix', source=True, destination=False)
        ik = cmds.listConnections(blend + '.target[0].targetMatrix', source=True, destination=False)
        if not (envelope and fk and ik) or cmds.nodeType(envelope[0]) == 'unitConversion':
            continue
        if rig_group and not cmds.ls(fk[0], long=True)[0].startswith(cmds.ls(rig_group, long=True)[0] + '|'):
            continue
        switches.setdefault(envelope[0], []).append((fk[0], ik[0]))
    return switches


def switch_controls(switch_attr):
    """ Returns {'FK': controls, 'IK': controls} of the modules whose fk/ik groups follow switch_attr. """
    controls = {'FK': [], 'IK': []}
    tops = [plug.split('.')[0] for plug in cmds.listConnections(switch_attr, plugs=True, source=False, destination=True) or []
            if plug.endswith('.ik')]
    for top in tops:
        for mode in controls:
            for group in cmds.listConnections('{}.{}'.format(top, mode.lower()), source=False, destination=True) or []:
                nodes = cmds.listRelatives(group, allDescendents=True, type='transform') or []
                controls[mode].extend(node for node in reversed(nodes) if _is_control(node) and node not in controls[mode])
    return controls


def _probe(ctrls, targets):
    """ Moves each control channel by channel, both ways.

    Returns:
        tuple(dict, dict, dict): {ctrl: targets moved rigidly}, {ctrl: set of controls it moves},
            {ctrl: bool moves anything}.
    """
    rigid, moves, active = {}, {}, {}
    nodes = list(ctrls) + list(targets)
    rest = {node: _world(node) for node in nodes}
    for ctrl in ctrls:
        # {(strict, 'r'/'t'): {target: True while every rotate/translate channel moving it kept it rigid}}: the
        # rotations decide, the translations only when no rotation moves the target (eg. an IK base control whose
        # rotation does nothing). Strict: both ways of the channels keep it rigid, else one way is enough (the
        # other way can stretch a nearly straight limb out of reach), used when the control has no strict target.
        followers = {(strict, kind): {} for strict in (True, False) for kind in 'rt'}
        moves[ctrl], active[ctrl] = set(), False
        for attr in _free_channels(ctrl):
            plug = '{}.{}'.format(ctrl, attr)
            value = cmds.getAttr(plug)
            ways = {}
            for step in (1.0, -1.0):
                cmds.setAttr(plug, value + step * (10.0 if attr[0] == 'r' else 2.0))
                moved = _world(ctrl)
                for target in targets:
                    world = _world(target)
                    if world.isEquivalent(rest[target], TOLERANCE):
                        continue
                    active[ctrl] = True
                    expected = rest[target] * rest[ctrl].inverse() * moved
                    if attr[0] == 'r':
                        rigid_way = world.isEquivalent(expected, TOLERANCE)
                    else:
                        # (a translated IK base re-solves the chain: only the position follows)
                        rigid_way = (_position(world) - _position(expected)).length() < TOLERANCE
                    ways.setdefault(target, []).append(rigid_way)
                for other in ctrls:
                    if other != ctrl and not _world(other).isEquivalent(rest[other], TOLERANCE):
                        moves[ctrl].add(other)
                        active[ctrl] = True
            cmds.setAttr(plug, value)
            for target, results in ways.items():
                for strict, rigid_channel in ((True, all(results)), (False, any(results))):
                    found = followers[strict, attr[0]]
                    found[target] = found.get(target, True) and rigid_channel

        def followed(strict):
            rotated, translated = followers[strict, 'r'], followers[strict, 't']
            return [target for target in targets
                    if rotated.get(target, target not in rotated and translated.get(target))]
        rigid[ctrl] = followed(True) or followed(False)
    return rigid, moves, active


def _upstream(target, targets):
    """ True if no other target is a dag ancestor of target. """
    path = cmds.ls(target, long=True)[0]
    return not any(path.startswith(cmds.ls(other, long=True)[0] + '|') for other in targets if other != target)


def _pole_vector_chain(ctrl):
    """ [start, middle, end] joints of the first ikHandle whose pole vector ctrl drives, [] if none. """
    for constraint in cmds.listConnections(ctrl, source=False, destination=True,
                                           type='poleVectorConstraint') or []:
        for handle in cmds.listConnections(constraint, source=False, destination=True, type='ikHandle') or []:
            joints = cmds.ikHandle(handle, query=True, jointList=True) or []
            effector = cmds.ikHandle(handle, query=True, endEffector=True)
            end = cmds.listConnections(effector + '.translateX', source=True, destination=False, type='joint')
            if len(joints) >= 2 and end:
                return [joints[-2], joints[-1], end[0]]
    return []


def _nearest(node, candidates):
    position = _position(_world(node))
    return min(candidates, key=lambda candidate: (_position(_world(candidate)) - position).length())


def mode_entries(mode, ctrls, pairs):
    """ Match entries of the mode controls, the switch set to mode (see module docstring).

    Args:
        mode (str): 'FK' or 'IK'.
        ctrls (list[str]): Controls of the mode.
        pairs (list[tuple(str, str)]): (FK driver, IK driver) pairs.

    Returns:
        dict: {control: entry} in setting order.
    """
    # the controls of a mode pose the drivers of that mode, matched to the drivers of the other one
    index = 0 if mode == 'FK' else 1
    targets = [pair[index] for pair in pairs]
    counterpart = {pair[index]: pair[1 - index] for pair in pairs}
    rigid, moves, active = _probe(ctrls, targets)
    upstream = {ctrl: len([other for other in ctrls if ctrl in moves[other]]) for ctrl in ctrls}

    # rigid target of each control: the one at its pivot, else the topmost
    owners = {}
    for ctrl in ctrls:
        if not rigid[ctrl]:
            continue
        position = _position(_world(ctrl))
        pivot = [target for target in rigid[ctrl] if (_position(_world(target)) - position).length() < TOLERANCE * 10]
        target = pivot[0] if pivot else next(target for target in rigid[ctrl] if _upstream(target, rigid[ctrl]))
        owners.setdefault(target, []).append(ctrl)

    entries = {}
    for target, owner_ctrls in owners.items():
        ctrl = min(owner_ctrls, key=lambda owner: upstream[owner])
        offset = _world(ctrl) * _world(target).inverse()
        entries[ctrl] = {'match': counterpart[target], 'offset': _matrix_list(offset)}

    for ctrl in ctrls:
        if ctrl in entries:
            continue
        chain = _pole_vector_chain(ctrl) if mode == 'IK' else []
        if chain:
            nodes = [counterpart[_nearest(joint, targets)] for joint in chain]
            middle = _world(chain[1])
            entries[ctrl] = {'pole': nodes,
                             'distance': round((_position(_world(ctrl)) - _position(middle)).length(), 6),
                             'match': nodes[1],
                             'offset': _matrix_list(_world(ctrl) * _world(counterpart[_nearest(chain[1], targets)]).inverse())}
        elif active[ctrl]:
            entries[ctrl] = {'reset': True}

    # resets (local values) first: a matched control world matrix needs every control above it set, foot roll
    # controls can drive each other both ways (roll -> tip -> roll)
    order = sorted(entries, key=lambda ctrl: (not entries[ctrl].get('reset'), upstream[ctrl], ctrls.index(ctrl)))
    return {_short(ctrl): _short_entry(entries[ctrl]) for ctrl in order}


def _short_entry(entry):
    entry = dict(entry)
    if 'match' in entry:
        entry['match'] = _short(entry['match'])
    if 'pole' in entry:
        entry['pole'] = [_short(node) for node in entry['pole']]
    return entry


def setup(rig_group=None):
    """ Adds the 'switcher' attribute (see module docstring) to the controls of every IKFK switch.

    The switches and controls are restored once probed.

    Args:
        rig_group (str | None): Rig top group, all the scene IKFK switches if None.

    Returns:
        dict: {switch attribute: {'IK': {...}, 'FK': {...}}}.
    """
    result = {}
    for switch_attr, pairs in sorted(switch_attributes(rig_group).items()):
        controls = switch_controls(switch_attr)
        if not controls['FK'] and not controls['IK']:
            continue
        value = cmds.getAttr(switch_attr)
        data = {}
        try:
            for mode, mode_value in MODES.items():
                cmds.setAttr(switch_attr, mode_value)
                data[mode] = mode_entries(mode, controls[mode], pairs)
        finally:
            cmds.setAttr(switch_attr, value)
        switcher = {_short(switch_attr) if '|' in switch_attr else switch_attr: data}
        for ctrl in controls['FK'] + controls['IK']:
            set_attribute_dict(ctrl, SWITCHER_ATTR, switcher)
        result.update(switcher)
        logger.debug('IKFK match data of %s: %s', switch_attr, data)
    return result
