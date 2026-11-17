"""Guide system: placement locators the rig modules read their matrices from.

A module describes its guides in guide_spec(), a list of dictionaries (parents listed before their
children) with these keys:

    key (str): Guide name, the module_matrices key it outputs (eg. 'bone01').
    position (list[float]): Default position in guide root space, authored for the left/center side
        (x is negated on right side modules).
    parent (str | None): Parent guide key, None parents the guide under the guide root.
    orient (str): How the guide matrix rotation is computed:
        'aim' (default): aims at the 'aim' guide, falls back to 'parent' if there is nothing to aim at.
        'parent': copies the parent guide orientation.
        'free': the locator rotation is used as is.
        'world': world aligned.
    aim (str | None): Guide key aimed at, defaults to the first child guide.
    up (str | list[str]): Up target, either a guide key, a world axis ('+y', '-z', ...) or a list of
        three guide keys forming a plane, the up vector then points toward the bend (pole vector).
    up_fallback (str): World axis used when the plane is degenerate (straight chain), default '+y'.
    aim_axis (str): Matrix axis pointing at the aim target, default '+x'.
    up_axis (str): Matrix axis pointing at the up target, default '+y'.
    output (bool): If False the guide is a helper (aim/up target) and isn't returned as a matrix.
    size (float): Locator display size.
    line (bool): If False no line is drawn to the parent guide (default True).
    source (str): Virtual guide (no locator): position from this guide key, rotation from its own
        orient rule (eg. a world aligned IK control at the ankle guide).
    mirror (str): Virtual guide (no locator): behavior mirrored copy of this guide key across YZ
        (eg. a center module right hip following the left hip guide).
    sample (bool): Spline sample guide (see sample_specs()): a helper placing a spline sample (eg. on the
        joint it drives), read by RigModule.load_guide() into module.sample_positions. Never a default aim
        target of its parent.
    along (list[str]), fraction (float): Places the guide at this length fraction of the polyline through
        these guide keys, instead of 'position' (eg. sample guides spread along a chain).

Two guide options override the spec of any module (see apply_spec_overrides(), used by module presets):
'positions' {guide key: [x, y, z]} and 'up_fallback' (axis, or {guide key: axis}).

Right side modules (side 'r') get behavior mirrored matrices: aim and up axes are negated so
mirrored controls rotate symmetrically.

Example:
    from rigging.modules.limb.limb import Limb
    from rigging.guides import guide

    Limb(name='arm_l', ikfk='global_ctrl.l_arm').guide()
    guide.mirror_guide('arm_l_guide')
    guide.export_guides('C:/path/creature_guides.json')
    ...
    modules = guide.build_modules()     # builds every module guided in the scene
"""
import importlib
import json
import logging
import re

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.utils import math
from rigging.utils.attribute import add_string_attribute
from rigging.utils.common import set_override_color


logger = logging.getLogger(__name__)

GUIDES_GROUP = 'guides_grp'
GUIDE_DATA_ATTR = 'guideData'
GUIDE_KEY_ATTR = 'guideKey'
GUIDE_FILE_VERSION = 1

AXIS_VECTORS = {'+x': om.MVector(1, 0, 0), '-x': om.MVector(-1, 0, 0),
                '+y': om.MVector(0, 1, 0), '-y': om.MVector(0, -1, 0),
                '+z': om.MVector(0, 0, 1), '-z': om.MVector(0, 0, -1)}

SIDE_COLORS = {'l': 6, 'r': 13}
CENTER_COLOR = 17
HELPER_COLOR = 9

# side tokens between start/end of string, '_' or '.' (eg. arm_l, global_ctrl.l_arm, leg_rf)
SIDE_TOKEN = re.compile(r'(?<![^_.])([lr])([fb]?)(?![^_.])')


def guide_root_name(module_name):
    return '{}_guide'.format(module_name)


def guide_node_name(module_name, key):
    return '{}_{}_guide'.format(module_name, key)


def flip_side(value):
    """ Swaps l/r side tokens in strings, recursively in lists and dicts. Other values are returned as is. """
    if isinstance(value, str):
        return SIDE_TOKEN.sub(lambda m: {'l': 'r', 'r': 'l'}[m.group(1)] + m.group(2), value)
    if isinstance(value, (list, tuple)):
        return type(value)(flip_side(item) for item in value)
    if isinstance(value, dict):
        return {key: flip_side(item) for key, item in value.items()}
    return value


def mirror_matrix(matrix):
    """ Behavior mirrors a matrix across the YZ plane (axes negated, keeps a positive scale). """
    mirror = om.MMatrix([-1, 0, 0, 0,
                         0, 1, 0, 0,
                         0, 0, 1, 0,
                         0, 0, 0, 1])
    flip_axes = om.MMatrix([-1, 0, 0, 0,
                            0, -1, 0, 0,
                            0, 0, -1, 0,
                            0, 0, 0, 1])
    return flip_axes * matrix * mirror


def _flip_axis(axis):
    return ('-' if axis[0] == '+' else '+') + axis[1:]


def _is_mirrored(module):
    return module.side == 'r'


def chain(keys, positions, parent=None, **options):
    """ Guide descriptions of a chain, each guide parented to the previous one.

    Args:
        keys (list[str]): Guide keys from root to tip.
        positions (list[list[float]]): Default positions.
        parent (str | None): Parent guide key of the first guide.
        **options: Description keys shared by every guide (up, aim_axis, size...).

    Returns:
        list[dict]: Guide descriptions.
    """
    return [dict(options, key=key, position=position, parent=keys[i - 1] if i else parent)
            for i, (key, position) in enumerate(zip(keys, positions))]


def sample_specs(count, along, prefix='sample'):
    """ Spline sample guides (keys prefix_01, prefix_02...) evenly spread along guide keys, each parented to
    the along guide before it so it follows the chain.

    Args:
        count (int): Number of samples.
        along (list[str]): Guide keys the spline goes through, root to tip.

    Returns:
        list[dict]: Guide descriptions, listed after the along guides.
    """
    specs = []
    for i in range(count):
        fraction = i / (count - 1.0) if count > 1 else 0.5
        parent = along[min(int(fraction * (len(along) - 1)), len(along) - 1)]
        specs.append({'key': '{}_{:02d}'.format(prefix, i + 1), 'sample': True, 'along': along,
                      'fraction': fraction, 'parent': parent, 'orient': 'world', 'output': False,
                      'line': False, 'size': 1.0})
    return specs


def sample_keys(specs):
    """ list[str]: Sample guide keys of a guide spec, in order. """
    return [spec['key'] for spec in specs if spec.get('sample')]


def _position_along(nodes, keys, fraction):
    """ World position at a length fraction of the polyline through guide nodes. """
    points = [om.MVector(cmds.xform(nodes[key], query=True, translation=True, worldSpace=True)) for key in keys]
    lengths = [(b - a).length() for a, b in zip(points, points[1:])]
    remaining = sum(lengths) * fraction
    for start, length, end in zip(points, lengths, points[1:]):
        if remaining <= length and length > 0.0:
            return start + (end - start) * (remaining / length)
        remaining -= length
    return points[-1]


def _place_along(nodes, specs):
    """ Places the guides of specs with an 'along' key (see sample_specs()). """
    for spec in specs:
        if spec.get('along') and spec['key'] in nodes:
            position = _position_along(nodes, spec['along'], spec.get('fraction', 0.0))
            cmds.xform(nodes[spec['key']], translation=list(position), worldSpace=True)


def place_sample_guides(guide_root):
    """ Spreads the sample guides of a guide evenly along their chain again. """
    module = module_instance(guide_root)
    specs = _ordered_spec(module, module.guide_options)
    _place_along(get_guide_nodes(guide_root), [spec for spec in specs if spec.get('sample')])


def sample_positions(module, guide_root):
    """ Returns the world positions of a guide sample guides (see sample_specs()), None if it has none. """
    specs = _ordered_spec(module, get_guide_data(guide_root).get('guide_options', {}))
    nodes = get_guide_nodes(guide_root)
    keys = [key for key in sample_keys(specs) if key in nodes]
    if not keys:
        return None
    return [cmds.xform(nodes[key], query=True, translation=True, worldSpace=True) for key in keys]


def _is_virtual(spec):
    return 'source' in spec or 'mirror' in spec


# guide options overriding any module guide spec, see apply_spec_overrides()
SPEC_OVERRIDE_OPTIONS = ('positions', 'up_fallback')


def apply_spec_overrides(specs, guide_options):
    """ Applies the guide options overriding any module guide spec (eg. from module presets):

    - 'positions' {guide key: [x, y, z]}: default positions (left side, mirrored for right side modules).
    - 'up_fallback' (str | {guide key: str}): up fallback axis of the guides that have one, or per guide key.

    Returns:
        list[dict]: specs, modified in place.
    """
    positions = guide_options.get('positions') or {}
    up_fallback = guide_options.get('up_fallback')
    for spec in specs:
        key = spec['key']
        if key in positions:
            spec['position'] = tuple(positions[key])
        if isinstance(up_fallback, dict):
            if key in up_fallback:
                spec['up_fallback'] = up_fallback[key]
        elif up_fallback and 'up_fallback' in spec:
            spec['up_fallback'] = up_fallback
    return specs


def _ordered_spec(module, guide_options):
    specs = apply_spec_overrides(module.guide_spec(**guide_options), guide_options)
    if not specs:
        raise NotImplementedError('{} has no guide spec.'.format(type(module).__name__))
    keys = set()
    for spec in specs:
        parent = spec.get('parent')
        if parent and parent not in keys:
            raise ValueError('Guide "{}" parent "{}" must be listed before it.'.format(spec['key'], parent))
        keys.add(spec['key'])
    return specs


def _serializable(options):
    data = {}
    for key, value in options.items():
        if key == 'matrices':
            continue
        try:
            json.dumps(value)
        except TypeError:
            logger.warning('Guide data: skipping "%s", value is not serializable: %r', key, value)
            continue
        data[key] = value
    return data


def _same(a, b):
    # json comparison: tuples and lists, int and float default values compare as stored
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def class_defaults(cls):
    """ Returns a module class constructor arguments defaults (json serializable ones). """
    return _serializable(cls().init_kwargs)


def _overrides(cls, kwargs):
    """ Returns the arguments differing from the class defaults ('name' is always kept), so guides don't
    freeze defaults: changing a module default reaches existing guides. """
    kwargs = _serializable(kwargs)
    defaults = class_defaults(cls)
    return {key: value for key, value in kwargs.items()
            if key == 'name' or key not in defaults or not _same(value, defaults[key])}


def get_guide_data(guide_root):
    """ Returns the module data stored on a guide root (module class, constructor arguments overriding the
    class defaults, guide options). See module_kwargs() for the full arguments. """
    return json.loads(cmds.getAttr('{}.{}'.format(guide_root, GUIDE_DATA_ATTR)))


def module_kwargs(guide_root=None, data=None):
    """ Returns the full module constructor arguments of a guide: class defaults updated with the stored ones. """
    data = data or get_guide_data(guide_root)
    kwargs = class_defaults(_import_class(data['module']))
    kwargs.update(data['kwargs'])
    return kwargs


def _set_guide_data(guide_root, data):
    add_string_attribute(guide_root, GUIDE_DATA_ATTR)
    cmds.setAttr('{}.{}'.format(guide_root, GUIDE_DATA_ATTR), json.dumps(data), type='string')


def list_guides():
    """ Returns every guide root in the scene. """
    return cmds.ls('*.{}'.format(GUIDE_DATA_ATTR), recursive=True, objectsOnly=True, long=True) or []


def get_guide_nodes(guide_root):
    """ Returns {key: guide node} of a guide root. """
    nodes = {}
    for node in cmds.listRelatives(guide_root, allDescendents=True, type='transform', fullPath=True) or []:
        if cmds.attributeQuery(GUIDE_KEY_ATTR, node=node, exists=True):
            nodes[cmds.getAttr('{}.{}'.format(node, GUIDE_KEY_ATTR))] = node
    return nodes


def _create_curve(name, nodes, parent, degree=1):
    """ Template curve whose control points follow guide locators. """
    curve = cmds.curve(name=name, degree=degree, point=[(0, 0, 0)] * len(nodes))
    curve = cmds.parent(curve, parent)[0]
    cmds.setAttr(curve + '.inheritsTransform', False)
    shape = cmds.listRelatives(curve, shapes=True, fullPath=True)[0]
    for i, node in enumerate(nodes):
        locator_shape = cmds.listRelatives(node, shapes=True, fullPath=True)[0]
        cmds.connectAttr(locator_shape + '.worldPosition[0]', '{}.controlPoints[{}]'.format(shape, i))
    cmds.setAttr(curve + '.overrideEnabled', True)
    cmds.setAttr(curve + '.overrideDisplayType', 1)
    return curve


def create_guide(module, matrix=None, parent=None, **guide_options):
    """ Creates the guide locators of a module.

    Args:
        module (RigModule): Module to guide.
        matrix (om.MMatrix | None): Guide root world matrix.
        parent (str | None): Guide root parent, defaults to guides_grp (created if missing).
        **guide_options: Passed to module.guide_spec() and stored on the guide.

    Returns:
        str: Guide root node.
    """
    specs = _ordered_spec(module, guide_options)
    root_name = guide_root_name(module.name)
    if cmds.objExists(root_name):
        raise RuntimeError('Guide "{}" already exists.'.format(root_name))

    if parent is None:
        if not cmds.objExists(GUIDES_GROUP):
            cmds.createNode('transform', name=GUIDES_GROUP)
        parent = GUIDES_GROUP

    root = cmds.createNode('transform', name=root_name, parent=parent)
    _set_guide_data(root, {'module': '{}.{}'.format(type(module).__module__, type(module).__name__),
                           'kwargs': _overrides(type(module), module.init_kwargs),
                           'guide_options': guide_options})

    mirrored = _is_mirrored(module)
    side_color = SIDE_COLORS.get(module.side, CENTER_COLOR)
    nodes = {}
    for spec in specs:
        key = spec['key']
        if _is_virtual(spec):
            continue
        node = cmds.spaceLocator(name=guide_node_name(module.name, key))[0]
        node = cmds.parent(node, root)[0]
        position = list(spec.get('position', (0, 0, 0)))
        if mirrored:
            position[0] *= -1
        cmds.setAttr(node + '.translate', *position)

        size = spec.get('size', 1.0)
        cmds.setAttr(node + '.localScale', size, size, size)
        set_override_color(node, color=side_color if spec.get('output', True) else HELPER_COLOR)

        add_string_attribute(node, GUIDE_KEY_ATTR)
        cmds.setAttr('{}.{}'.format(node, GUIDE_KEY_ATTR), key, type='string', lock=True)
        # only free guides use their rotation
        if spec.get('orient', 'aim') != 'free':
            for axis in 'xyz':
                cmds.setAttr('{}.r{}'.format(node, axis), lock=True, keyable=False, channelBox=False)

        if spec.get('parent'):
            node = cmds.parent(node, nodes[spec['parent']])[0]
            if spec.get('line', True):
                _create_curve(guide_node_name(module.name, key) + '_crv', [nodes[spec['parent']], node], root)
        nodes[key] = cmds.ls(node, long=True)[0]

    _place_along(nodes, specs)

    # preview curves through guides (eg. the neck spline)
    for curve in module.guide_curves(**guide_options):
        _create_curve(guide_node_name(module.name, curve['name']) + '_crv', [nodes[key] for key in curve['keys']],
                      root, degree=curve.get('degree', 1))

    if matrix is not None:
        cmds.xform(root, matrix=list(matrix), worldSpace=True)

    cmds.select(root)
    return root


def _up_vector(spec, position, positions, mirrored):
    """ Returns the up direction of an aim guide. """
    up = spec.get('up', '+y')
    if isinstance(up, (list, tuple)):
        plane = [math.create_matrix(translation=[positions[key].x, positions[key].y, positions[key].z]) for key in up]
        bend = math.get_polevector_position_vector(plane, pv_distance=1.0) - positions[up[1]]
        if bend.length() > 1e-4:
            return bend
        up = spec.get('up_fallback', '+y')
    if up in AXIS_VECTORS:
        vector = om.MVector(AXIS_VECTORS[up])
        if mirrored:
            vector.x *= -1
        return vector
    return positions[up] - position


def compute_matrices(module, specs, nodes):
    """ Computes the guide matrices.

    Args:
        module (RigModule): Guided module, its side drives the behavior mirroring.
        specs (list[dict]): Module guide spec.
        nodes (dict{str:str}): Guide nodes by key.

    Returns:
        dict{str:om.MMatrix}: Matrices of every guide (helpers included) by key.
    """
    mirrored = _is_mirrored(module)
    specs_by_key = {spec['key']: spec for spec in specs}
    children = {}
    for spec in specs:
        if not spec.get('sample'):
            children.setdefault(spec.get('parent'), []).append(spec['key'])

    positions = {key: math.translation_from_matrix(math.get_matrix(node)) for key, node in nodes.items()}
    matrices = {}

    def compute(key):
        if key in matrices:
            return matrices[key]
        spec = specs_by_key[key]
        if spec.get('mirror'):
            matrices[key] = mirror_matrix(compute(spec['mirror']))
            return matrices[key]
        # virtual guides take their source guide position
        source = spec.get('source', key)
        position = positions[source]
        orient = spec.get('orient', 'aim')
        aim = spec.get('aim') or (children.get(key) or [None])[0]
        if orient == 'aim' and aim is None:
            orient = 'parent'

        if orient == 'free':
            matrix = math.get_matrix(nodes[source])
        elif orient == 'aim':
            aim_axis = spec.get('aim_axis', '+x')
            up_axis = spec.get('up_axis', '+y')
            if mirrored:
                aim_axis, up_axis = _flip_axis(aim_axis), _flip_axis(up_axis)
            up_vector = _up_vector(spec, position, positions, mirrored)
            matrix = math.get_aim_matrix(position, positions[aim], position + up_vector,
                                         aim_axis=aim_axis, up_axis=up_axis)
        elif orient == 'parent' and spec.get('parent'):
            matrix = om.MMatrix(compute(spec['parent']))
        else:
            matrix = om.MMatrix()
        matrix = om.MMatrix(matrix)
        # position always comes from the guide itself
        matrix[12], matrix[13], matrix[14] = position.x, position.y, position.z
        matrices[key] = matrix
        return matrix

    for spec in specs:
        compute(spec['key'])
    return matrices


def read_matrices(module, guide_root=None):
    """ Reads a module matrices from its guide.

    Args:
        module (RigModule): Guided module.
        guide_root (str | None): Guide root, defaults to the module guide root name.

    Returns:
        dict{str:om.MMatrix} | list[om.MMatrix]: Matrices in the module container type, dict matrices
            not described by the guide (eg. Wing feathers) are kept from the module.
    """
    guide_root = guide_root or guide_root_name(module.name)
    if not cmds.objExists(guide_root):
        raise RuntimeError('Guide "{}" does not exist.'.format(guide_root))

    specs = _ordered_spec(module, get_guide_data(guide_root).get('guide_options', {}))
    nodes = get_guide_nodes(guide_root)
    missing = [spec['key'] for spec in specs if not _is_virtual(spec) and spec['key'] not in nodes]
    if missing:
        raise RuntimeError('Guide "{}" is missing: {}'.format(guide_root, ', '.join(missing)))

    matrices = compute_matrices(module, specs, nodes)
    output_keys = [spec['key'] for spec in specs if spec.get('output', True)]
    if module.GUIDE_MATRICES is list:
        return [matrices[key] for key in output_keys]

    result = dict(module.module_matrices) if isinstance(module.module_matrices, dict) else {}
    result.update({key: matrices[key] for key in output_keys})
    return result


def _import_class(path):
    module_path, class_name = path.rsplit('.', 1)
    return getattr(importlib.import_module(module_path), class_name)


def _instance_from_data(data):
    return _import_class(data['module'])(**data['kwargs'])


def module_instance(guide_root=None, data=None):
    """ Creates the module stored on a guide with its guide options, matrices not loaded (eg. to query its
    outputs without reading the locators). See module_from_guide() to build it. """
    data = data or get_guide_data(guide_root)
    module = _instance_from_data(data)
    module.guide_options = data.get('guide_options', {})
    return module


def module_from_guide(guide_root):
    """ Creates the module stored on a guide root with its matrices loaded (not built). """
    module = _instance_from_data(get_guide_data(guide_root))
    module.load_guide(guide_root)
    return module


def build_modules(guide_roots=None, progress=None):
    """ Builds the modules of the given guides (all scene guides by default).

    Modules are linked by input names and temporary inputs, so the build order doesn't matter.
    Run rigging.utils.rig.replace_temporary_inputs() afterwards (Rig does it after build()).

    Args:
        guide_roots (list[str] | None): Guides to build.
        progress (callable | None): Called with (index, module) before each module is built.

    Returns:
        list[RigModule]: Built modules.
    """
    guide_roots = guide_roots if guide_roots is not None else list_guides()
    modules = [module_from_guide(root) for root in guide_roots]
    built = []
    for index, module in enumerate(modules):
        if progress:
            progress(index, module)
        built.append(module.create())
    return built


def rename_guide(guide_root, new_name):
    """ Renames a guide (root, locators and lines) and the module name stored on it.

    Returns:
        str: Renamed guide root.
    """
    data = get_guide_data(guide_root)
    old_name = data['kwargs']['name']
    if new_name == old_name:
        return guide_root
    if cmds.objExists(guide_root_name(new_name)):
        raise RuntimeError('Guide "{}" already exists.'.format(guide_root_name(new_name)))

    root = cmds.ls(guide_root, long=True)[0]
    nodes = [root] + (cmds.listRelatives(root, allDescendents=True, type='transform', fullPath=True) or [])
    new_root = root
    # deepest first so the parents long names stay valid
    for node in sorted(nodes, key=lambda n: n.count('|'), reverse=True):
        short_name = node.split('|')[-1]
        if short_name.startswith(old_name + '_'):
            renamed = cmds.rename(node, new_name + short_name[len(old_name):])
            if node == root:
                new_root = renamed

    data['kwargs']['name'] = new_name
    _set_guide_data(new_root, data)
    return cmds.ls(new_root, long=True)[0]


def set_guide_kwargs(guide_root, kwargs):
    """ Replaces the module constructor arguments stored on a guide (renames it if the name changed).

    Returns:
        str: Guide root.
    """
    data = get_guide_data(guide_root)
    guide_root = rename_guide(guide_root, kwargs.get('name', data['kwargs']['name']))
    data = get_guide_data(guide_root)
    data['kwargs'] = _overrides(_import_class(data['module']), kwargs)
    _set_guide_data(guide_root, data)
    return guide_root


def set_guide_options(guide_root, guide_options):
    """ Recreates a guide with new guide options (eg. chain count), keeping its placement: the root and the
    guides whose key is still in the spec keep their transforms. New guides added at the tip of a chain
    continue its last segment, other new guides get their default offset from their parent guide.

    Returns:
        str: Guide root.
    """
    data = get_guide_data(guide_root)
    root = cmds.ls(guide_root, long=True)[0]
    module = _instance_from_data(data)
    old_parents = {spec.get('parent') for spec in _ordered_spec(module, data.get('guide_options', {}))}
    # validated before deleting anything
    specs = _ordered_spec(module, guide_options)

    parent = (cmds.listRelatives(root, parent=True, fullPath=True) or [None])[0]
    siblings = cmds.listRelatives(parent, children=True, fullPath=True) if parent else cmds.ls(assemblies=True, long=True)
    index = siblings.index(root)
    matrix = cmds.xform(root, query=True, matrix=True, worldSpace=True)
    local_matrices = {key: cmds.xform(node, query=True, matrix=True, objectSpace=True)
                      for key, node in get_guide_nodes(root).items()}
    cmds.delete(root)

    new_root = create_guide(module, matrix=matrix, parent=parent, **guide_options)
    if not parent:
        new_root = cmds.parent(new_root, world=True)[0]
    cmds.reorder(new_root, front=True)
    cmds.reorder(new_root, relative=index)
    nodes = get_guide_nodes(new_root)
    for key, matrix in local_matrices.items():
        if key in nodes:
            _set_local_matrix(nodes[key], matrix)
    # parents first, so a chain grown by several guides keeps going
    spec_parents = {spec['key']: spec.get('parent') for spec in specs}
    for spec in specs:
        key, parent_key = spec['key'], spec.get('parent')
        if key in local_matrices or key not in nodes or parent_key not in nodes or spec.get('along'):
            continue
        grand_parent_key = spec_parents.get(parent_key)
        was_tip = parent_key in local_matrices and parent_key not in old_parents
        if grand_parent_key in nodes and (was_tip or parent_key not in local_matrices):
            parent_position = om.MVector(cmds.xform(nodes[parent_key], query=True, translation=True, worldSpace=True))
            grand_parent_position = om.MVector(cmds.xform(nodes[grand_parent_key], query=True, translation=True,
                                                          worldSpace=True))
            position = parent_position * 2 - grand_parent_position
            cmds.xform(nodes[key], translation=[position.x, position.y, position.z], worldSpace=True)
    _place_along(nodes, [spec for spec in specs if spec['key'] not in local_matrices])
    cmds.select(new_root)
    return cmds.ls(new_root, long=True)[0]


def mirror_guide(guide_root):
    """ Creates the opposite side guide: l/r tokens in the name, inputs, spaces and string options are
    swapped, positions are mirrored across YZ and free guides rotations are behavior mirrored.

    Returns:
        str: Mirrored guide root.
    """
    data = get_guide_data(guide_root)
    # the full arguments are flipped, defaults included (eg. a left side default input), the mirrored
    # guide then stores whatever differs from the defaults
    mirror_data = dict(data, kwargs=flip_side(module_kwargs(data=data)))
    if mirror_data['kwargs'].get('name') == data['kwargs'].get('name'):
        raise RuntimeError('Guide "{}" has no l/r side to mirror.'.format(guide_root))

    source_root = cmds.ls(guide_root, long=True)[0]
    root_parent = (cmds.listRelatives(source_root, parent=True, fullPath=True) or [None])[0]
    module = _instance_from_data(mirror_data)
    specs = _ordered_spec(module, data.get('guide_options', {}))
    mirror_root = create_guide(module, parent=root_parent, **data.get('guide_options', {}))

    source_position = cmds.xform(source_root, query=True, translation=True, worldSpace=True)
    cmds.xform(mirror_root, translation=[-source_position[0]] + source_position[1:], worldSpace=True)

    source_nodes = get_guide_nodes(source_root)
    mirror_nodes = get_guide_nodes(mirror_root)
    # parents first so children world positions are not offset afterwards
    for spec in specs:
        key = spec['key']
        if key not in source_nodes:
            continue
        source_matrix = math.get_matrix(source_nodes[key])
        if spec.get('orient', 'aim') == 'free':
            cmds.xform(mirror_nodes[key], matrix=list(mirror_matrix(source_matrix)), worldSpace=True)
        else:
            position = math.translation_from_matrix(source_matrix)
            cmds.xform(mirror_nodes[key], translation=[-position.x, position.y, position.z], worldSpace=True)
    return mirror_root


def export_guides(file_path, guide_roots=None, extra=None):
    """ Exports guides (all scene guides by default) to a json file.

    Guide nodes are stored with their local matrices, so they import back under any root placement.

    Args:
        file_path (str): Json file path.
        guide_roots (list[str] | None): Guides to export, defaults to every scene guide.
        extra (dict | None): Extra top level data stored in the file (eg. rig settings).
    """
    guides = []
    for root in (guide_roots if guide_roots is not None else list_guides()):
        nodes = {key: cmds.xform(node, query=True, matrix=True, objectSpace=True)
                 for key, node in get_guide_nodes(root).items()}
        guides.append({'data': get_guide_data(root),
                       'matrix': cmds.xform(root, query=True, matrix=True, worldSpace=True),
                       'nodes': nodes})

    with open(file_path, 'w') as guide_file:
        file_data = dict(extra or {})
        file_data.update({'version': GUIDE_FILE_VERSION, 'guides': guides})
        json.dump(file_data, guide_file, indent=2)
    logger.info('Exported %d guides to %s', len(guides), file_path)


def import_guides(file_path, parent=None):
    """ Creates the guides stored in a json file. Guide keys missing from the file keep their
    default position, keys no longer in the module spec are ignored.

    Returns:
        list[str]: Created guide roots.
    """
    with open(file_path) as guide_file:
        guide_data = json.load(guide_file)

    roots = []
    for guide in guide_data['guides']:
        module = _instance_from_data(guide['data'])
        root = create_guide(module, parent=parent, **guide['data'].get('guide_options', {}))
        cmds.xform(root, matrix=guide['matrix'], worldSpace=True)
        nodes = get_guide_nodes(root)
        for key, matrix in guide['nodes'].items():
            if key in nodes:
                _set_local_matrix(nodes[key], matrix)
        roots.append(root)
    logger.info('Imported %d guides from %s', len(roots), file_path)
    return roots


def _set_local_matrix(node, matrix):
    # rotations of non free guides are locked, only free guides take the stored rotation
    if cmds.getAttr(node + '.rx', lock=True):
        cmds.setAttr(node + '.translate', *matrix[12:15])
    else:
        cmds.xform(node, matrix=matrix, objectSpace=True)
