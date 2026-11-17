"""Modular rig builder: guide workflow and rig build, used by the rig builder UI (no Qt in here).

Rig settings (asset name, rig type, control scale) and the build state are stored on the guides group, so a guide
scene can be saved, reopened and rebuilt.

Example:
    from rigging.builder import builder
    from rigging.modules.limb.limb import Limb

    builder.set_rig_settings(asset_name='chDragon')
    root = builder.add_module(Limb, {'name': 'arm_l', 'ikfk': 'global_ctrl.l_arm'})
    builder.mirror_module(root)
    builder.build()        # guides -> rig
    builder.unbuild()      # rig -> guides
"""
import copy
import hashlib
import importlib
import inspect
import json
import logging
import os
import re

import maya.cmds as cmds

import rigging.modules
from rigging.guides import guide
from rigging.modules.module import RigModule
from rigging.utils import globals as rig_globals
from rigging.utils import ikfk_switch
from rigging.utils import shape, skeleton
from rigging.utils.attribute import add_string_attribute
from rigging.utils.rig import Rig


logger = logging.getLogger(__name__)

RIG_DATA_ATTR = 'rigBuilderData'
DEFAULT_SETTINGS = {'asset_name': 'asset', 'rig_type': 'anim', 'control_scale': 1.0}
# constructor arguments the builder handles itself
HIDDEN_KWARGS = ('matrices',)
# driver names created by Rig, offered as drivers
RIG_DRIVERS = ['global_ctrl', 'body_offset_ctrl', 'root_ctrl', 'global_space', 'main_space']
# other Rig nodes (module parents)
RIG_NODES = RIG_DRIVERS + ['rig_grp', 'skeleton_grp', 'geo_grp', 'spaces_grp', 'extras_grp']
CONNECTION_KINDS = ('inputs', 'spaces')
# preset entry holding guide options instead of constructor arguments
PRESET_GUIDE_KEY = 'guide'
# guide presets: whole guide sets (eg. biped, quadruped) saved as json files
PRESETS_PATH = os.path.join(os.path.dirname(os.path.realpath(__file__)), '_presets')
PRESET_NAME = re.compile(r'^[\w-]+$')


class GuideRig(Rig):
    """ Rig building its modules from guides.

    Args:
        asset_name (str): Asset name.
        guide_roots (list[str]): Guides to build.
        progress (callable | None): Called with (step, total, message), see build().
        **kwargs: Passed to Rig.
    """
    def __init__(self, asset_name, guide_roots, progress=None, **kwargs):
        self.guide_roots = guide_roots
        self.progress = progress
        super(GuideRig, self).__init__(asset_name, **kwargs)

    def _report(self, step, message):
        if self.progress:
            self.progress(step, build_steps(self.guide_roots), message)

    def build(self):
        self.rig_modules = guide.build_modules(
            self.guide_roots, progress=lambda index, module: self._report(index, 'Building {}'.format(module.name)))
        self._report(len(self.guide_roots), 'Connecting modules')

    def post_build(self):
        # IK/FK match data read by rigging.tools.ikfk_match, every module connected
        ikfk_switch.setup(self.top_group)

    def attach_skeleton(self):
        self._report(len(self.guide_roots) + 1, 'Attaching skeleton')
        super(GuideRig, self).attach_skeleton()


def build_steps(guide_roots):
    """ int: Progress steps of a build: one per module, connecting, attaching the skeleton, control shapes. """
    return len(guide_roots) + 3


# ------------------------------------------------------------------ module library

def module_library():
    """ Returns the rig modules found in rigging.modules.

    Returns:
        dict{str:list[type]}: Module classes by category (sub package name). Classes without a guide
            spec are included, see has_guide_spec().
    """
    library = {}
    # module folders are namespace packages (no __init__.py), so files are listed directly
    modules_dir = os.path.dirname(rigging.modules.__file__)
    for folder, _, files in os.walk(modules_dir):
        if '__pycache__' in folder:
            continue
        relative = os.path.relpath(folder, modules_dir)
        package = rigging.modules.__name__ + ('' if relative == '.' else '.' + relative.replace(os.sep, '.'))
        category = 'other' if relative == '.' else relative.split(os.sep)[0]
        for file_name in sorted(files):
            if not file_name.endswith('.py') or file_name.startswith('_'):
                continue
            module_name = '{}.{}'.format(package, file_name[:-3])
            try:
                module = importlib.import_module(module_name)
            except Exception:
                logger.exception('Rig builder: could not import %s', module_name)
                continue
            for _, cls in inspect.getmembers(module, inspect.isclass):
                if cls.__module__ != module.__name__ or not issubclass(cls, RigModule) or cls is RigModule:
                    continue
                library.setdefault(category, []).append(cls)
    for classes in library.values():
        classes.sort(key=lambda cls: cls.__name__)
    return dict(sorted(library.items()))


def shape_types():
    """ Returns the control shape names (rigging/utils/_shapes json files). """
    return sorted(os.path.splitext(file_name)[0] for file_name in os.listdir(shape.SHAPES_PATH)
                  if file_name.endswith('.json'))


def color_names():
    """ Returns the control color names that have a Maya color index. """
    return [name for name in rig_globals.COLOR_STR if name in rig_globals.COLOR_STR_TO_INDEX]


def class_path(cls):
    return '{}.{}'.format(cls.__module__, cls.__name__)


def has_guide_spec(cls):
    return cls.guide_spec is not RigModule.guide_spec


def has_count_option(cls):
    """ True if the module guide spec takes a guide count (chain modules). """
    return 'count' in inspect.signature(cls.guide_spec).parameters


def guide_option_defaults(cls):
    """ Returns the guide options a module guide spec takes (eg. count, Wing feathers) with their defaults.
    A count defaulting to None (count from matrices) gets the default guide count. """
    options = {}
    for name, param in inspect.signature(cls.guide_spec).parameters.items():
        if name == 'self' or param.kind in (param.VAR_KEYWORD, param.VAR_POSITIONAL):
            continue
        default = None if param.default is param.empty else param.default
        if name == 'count' and default is None:
            default = len([spec for spec in cls().guide_spec() if spec.get('output', True)])
        options[name] = default
    return options


def module_presets(cls):
    """ Returns the preset names of a module in PRESETS order, the default one first if it has no entry
    (see RigModule.PRESETS). """
    names = list(cls.PRESETS)
    return names if cls.DEFAULT_PRESET in names else [cls.DEFAULT_PRESET] + names


def module_defaults(cls, preset=None):
    """ Returns the module constructor arguments with their defaults (matrices excluded).

    Args:
        preset (str | None): Preset applied over the defaults (eg. Limb 'leg'), None or the default
            preset name for the plain defaults.
    """
    kwargs = cls().init_kwargs
    for key in HIDDEN_KWARGS:
        kwargs.pop(key, None)
    if preset:
        values = copy.deepcopy(cls.PRESETS.get(preset, {}))
        values.pop(PRESET_GUIDE_KEY, None)
        kwargs.update(values)
    return kwargs


def preset_guide_options(cls, preset=None):
    """ Returns the guide options of a preset ('positions', 'up_fallback', see guide.apply_spec_overrides()),
    {} without preset or guide values. """
    if not preset:
        return {}
    return copy.deepcopy(cls.PRESETS.get(preset, {}).get(PRESET_GUIDE_KEY, {}))


# ------------------------------------------------------------------ settings

def _guides_group(create=False):
    if not cmds.objExists(guide.GUIDES_GROUP):
        if not create:
            return None
        cmds.createNode('transform', name=guide.GUIDES_GROUP)
    return guide.GUIDES_GROUP


def _get_data():
    group = _guides_group()
    if group and cmds.attributeQuery(RIG_DATA_ATTR, node=group, exists=True):
        return json.loads(cmds.getAttr('{}.{}'.format(group, RIG_DATA_ATTR)) or '{}')
    return {}


def _set_data(data):
    group = _guides_group(create=True)
    add_string_attribute(group, RIG_DATA_ATTR)
    cmds.setAttr('{}.{}'.format(group, RIG_DATA_ATTR), json.dumps(data), type='string')


def rig_settings():
    """ dict: asset_name, rig_type and control_scale. """
    data = _get_data()
    return {key: data.get(key, value) for key, value in DEFAULT_SETTINGS.items()}


def set_rig_settings(**settings):
    """ Stores rig settings. A new control_scale rescales the controls of a built rig right away. """
    data = _get_data()
    if 'control_scale' in settings:
        settings['control_scale'] = float(settings['control_scale'])
        if settings['control_scale'] <= 0.0:
            raise ValueError('The control scale must be positive.')
        old_scale = data.get('control_scale', DEFAULT_SETTINGS['control_scale'])
        if is_built() and settings['control_scale'] != old_scale:
            scale_controls(rig_controls(), settings['control_scale'] / old_scale)
    data.update({key: value for key, value in settings.items() if key in DEFAULT_SETTINGS})
    _set_data(data)


# ------------------------------------------------------------------ guides

def list_modules():
    """ Returns the guided modules in the scene.

    Returns:
        list[dict]: {'root', 'name', 'class', 'kwargs', 'guide_options'} sorted by name.
    """
    modules = []
    for root in guide.list_guides():
        data = guide.get_guide_data(root)
        modules.append({'root': root,
                        'name': data['kwargs'].get('name', root),
                        'class': data['module'],
                        'kwargs': guide.module_kwargs(data=data),
                        'guide_options': data.get('guide_options', {})})
    return sorted(modules, key=lambda module: module['name'])


def find_module(name):
    """ Returns the guide root of a module name, None if there is no such guide. """
    for module in list_modules():
        if module['name'] == name:
            return module['root']
    return None


def add_module(cls, kwargs, count=None, guide_options=None, preset=None):
    """ Creates the guide of a module.

    Args:
        cls (type): RigModule class.
        kwargs (dict): Constructor arguments, 'name' is required (see module_defaults() for a preset ones).
        count (int | None): Guide count for chain modules.
        guide_options (dict | None): Guide spec options (see guide_option_defaults()), None values are skipped.
        preset (str | None): Preset whose guide positions/up fallback are used (guide_options win).

    Returns:
        str: Guide root.
    """
    if find_module(kwargs['name']):
        raise RuntimeError('A module named "{}" already exists.'.format(kwargs['name']))
    _guides_group(create=True)
    options = preset_guide_options(cls, preset)
    options.update({key: value for key, value in (guide_options or {}).items() if value is not None})
    if count and has_count_option(cls):
        options['count'] = count
    return guide.create_guide(cls(**kwargs), **options)


def shown_guide_options(guide_root=None, data=None):
    """ Returns the guide options of a guide that can be edited (see guide_option_defaults()): the module
    defaults updated with the stored ones, without the preset overrides (positions, up fallback). """
    data = data or guide.get_guide_data(guide_root)
    options = guide_option_defaults(guide._import_class(data['module']))
    options.update({key: value for key, value in data.get('guide_options', {}).items()
                    if key not in guide.SPEC_OVERRIDE_OPTIONS})
    return options


def update_module(guide_root, kwargs, guide_options=None):
    """ Replaces the module arguments stored on a guide, renaming it if the name changed.

    Args:
        guide_options (dict | None): New guide options (see shown_guide_options()), None values are skipped.
            The guide is recreated if they changed, the guides still in the spec keep their placement
            (see guide.set_guide_options()). The preset overrides (positions, up fallback) are kept.

    Returns:
        str: Guide root.
    """
    name = kwargs.get('name')
    existing = find_module(name)
    if existing and cmds.ls(existing, long=True) != cmds.ls(guide_root, long=True):
        raise RuntimeError('A module named "{}" already exists.'.format(name))
    old_keys = [spec['key'] for spec in guide.module_instance(guide_root).guide_spec(
        **guide.get_guide_data(guide_root).get('guide_options', {}))]
    guide_root = guide.set_guide_kwargs(guide_root, kwargs)
    data = guide.get_guide_data(guide_root)
    module = guide.module_instance(data=data)
    if [spec['key'] for spec in module.guide_spec(**module.guide_options)] != old_keys:
        # an argument changed the guides (eg. bones_number with sample guides)
        guide_root = guide.set_guide_options(guide_root, module.guide_options)
    if guide_options is not None:
        data = guide.get_guide_data(guide_root)
        # unspecified options keep their default
        new_options = guide_option_defaults(guide._import_class(data['module']))
        new_options.update(guide_options)
        new_options = {key: value for key, value in new_options.items() if value is not None}
        shown = {key: value for key, value in shown_guide_options(data=data).items() if value is not None}
        if json.dumps(new_options, sort_keys=True) != json.dumps(shown, sort_keys=True):
            options = {key: value for key, value in data.get('guide_options', {}).items()
                       if key in guide.SPEC_OVERRIDE_OPTIONS}
            options.update(new_options)
            guide_root = guide.set_guide_options(guide_root, options)
    return guide_root


def has_sample_guides(guide_root):
    """ True if a guide has spline sample guides (see guide.sample_specs()). """
    module = guide.module_instance(guide_root)
    return bool(guide.sample_keys(module.guide_spec(**module.guide_options)))


def spread_sample_guides(guide_root):
    """ Spreads the sample guides of a guide evenly along their chain again. """
    guide.place_sample_guides(guide_root)


def snap_sample_guides(guide_root):
    """ Moves each sample guide onto the first joint bound to the output its sample drives (bind_joints,
    eg. 'bone 01' for sample_01).

    Returns:
        tuple(list[str], list[str]): Snapped sample guide keys, sample guide keys without a joint.
    """
    module = guide.module_instance(guide_root)
    nodes = guide.get_guide_nodes(guide_root)
    snapped = []
    missing = []
    for i, key in enumerate(guide.sample_keys(module.guide_spec(**module.guide_options))):
        joints = module.bind_joints.get(module.SAMPLE_OUTPUT.format(i + 1))
        joints = [joints] if isinstance(joints, str) else list(joints or [])
        joint = skeleton.find_joint(joints[0]) if joints else None
        if not joint or key not in nodes:
            missing.append(key)
            continue
        cmds.xform(nodes[key], translation=cmds.xform(joint, query=True, translation=True, worldSpace=True),
                   worldSpace=True)
        snapped.append(key)
    return snapped, missing


def mirrored_name(guide_root):
    return guide.flip_side(guide.get_guide_data(guide_root)['kwargs']['name'])


def mirror_module(guide_root, replace=False):
    """ Mirrors a guide to the opposite side.

    Args:
        guide_root (str): Guide to mirror.
        replace (bool): If True an existing opposite guide is deleted first.

    Returns:
        str: Mirrored guide root.
    """
    existing = find_module(mirrored_name(guide_root))
    if existing:
        if not replace:
            raise RuntimeError('"{}" already exists.'.format(mirrored_name(guide_root)))
        cmds.delete(existing)
    return guide.mirror_guide(guide_root)


def delete_modules(guide_roots):
    existing = [root for root in guide_roots if cmds.objExists(root)]
    if existing:
        cmds.delete(existing)


def guides_visible():
    group = _guides_group()
    return bool(group) and cmds.getAttr(group + '.visibility')


def set_guides_visible(visible):
    group = _guides_group()
    if group:
        cmds.setAttr(group + '.visibility', visible)


def module_outputs(guide_root=None, data=None):
    """ Returns the outputs a guided module declares (see RigModule.outputs()), {label: node}. """
    return guide.module_instance(guide_root, data=data).outputs()


def driver_catalog():
    """ Returns the drivers modules can connect to: the rig drivers then every guided module outputs.

    Returns:
        list[dict]: {'node', 'label', 'module' (None for rig drivers), 'root' (guide root or None)}.
    """
    catalog = [{'node': node, 'label': node, 'module': None, 'root': None} for node in RIG_DRIVERS]
    for module in list_modules():
        try:
            outputs = module_outputs(module['root'])
        except Exception:
            logger.exception('Rig builder: could not read the outputs of %s', module['name'])
            continue
        catalog.extend({'node': node, 'label': label, 'module': module['name'], 'root': module['root']}
                       for label, node in outputs.items())
    return catalog


def driver_suggestions(catalog=None):
    """ Driver names offered by the UI completion: the driver catalog, scene controls/spaces/srts and the
    drivers guided modules already use. """
    catalog = catalog if catalog is not None else driver_catalog()
    names = set(entry['node'] for entry in catalog)
    for pattern in ('*_ctrl', '*_space', '*_srt', '*_jnt'):
        names.update(cmds.ls(pattern, type='transform') or [])
    for module in list_modules():
        for key in CONNECTION_KINDS:
            values = module['kwargs'].get(key)
            if isinstance(values, dict):
                names.update(value for value in values.values() if isinstance(value, str))
    return sorted(name for name in names if not name.endswith('_tmpinp'))


def _is_guide_node(node):
    long_names = cmds.ls(node, long=True)
    return bool(long_names) and long_names[0].startswith('|{}|'.format(guide.GUIDES_GROUP))


def driver_status(node, providers):
    """ Returns how a driver name resolves: 'empty', 'module' (a module output or rig driver, see providers),
    'scene' (an existing node), 'guide' (a guide locator, deleted with the guides) or 'missing'. Attribute
    paths (eg. global_ctrl.l_arm) are resolved by node. """
    node = (node or '').split('.')[0].strip()
    if not node:
        return 'empty'
    if node in providers:
        return 'module'
    if cmds.objExists(node):
        return 'guide' if _is_guide_node(node) else 'scene'
    return 'missing'


def check(guide_roots=None):
    """ Checks the guided modules connections before building.

    Errors break the build or its wiring: two modules creating the same node, a module driven by its own
    outputs, input keys the build needs missing, guides that can't be read. Warnings build but leave parts
    disconnected: drivers nothing creates (kept as temporary inputs), guide locators used as drivers, IKFK
    nodes or parents that don't exist.

    Args:
        guide_roots (list[str] | None): Modules to check (all scene guides by default), every module
            output is still used to resolve drivers.

    Returns:
        list[dict]: {'severity': 'error'|'warning', 'module', 'root', 'field' (option the issue is about:
            'inputs', 'spaces', 'ikfk', 'parent' or None), 'key', 'message'}, errors first.
    """
    issues = []

    def issue(severity, module, root, key, message, field=None):
        issues.append({'severity': severity, 'module': module, 'root': root, 'field': field, 'key': key,
                       'message': message})

    # node -> [module names creating it], 'rig' for the Rig nodes
    providers = {node: ['rig'] for node in RIG_NODES}
    modules = []
    for info in list_modules():
        try:
            module = guide.module_instance(info['root'])
            outputs = module.outputs()
        except Exception as error:
            issue('error', info['name'], info['root'], None, 'The guide data can\'t be read: {}'.format(error))
            continue
        modules.append((info, module, outputs))
        for node in set(outputs.values()):
            providers.setdefault(node, []).append(info['name'])

    roots = None if guide_roots is None else set(cmds.ls(guide_roots, long=True))
    for info, module, outputs in modules:
        if roots is not None and info['root'] not in roots:
            continue
        name, root = info['name'], info['root']
        own = set(outputs.values())

        for node in sorted(own):
            others = [owner for owner in providers[node] if owner != name]
            if others:
                owners = ', '.join('the rig' if owner == 'rig' else owner for owner in sorted(set(others)))
                issue('error', name, root, None, '{} is also created by {}.'.format(node, owners))

        for key in module.required_inputs():
            if key not in module.inputs:
                issue('error', name, root, key, 'The "{}" input is missing, the build needs it.'.format(key), 'inputs')

        for kind in CONNECTION_KINDS:
            label = kind[:-1]
            for key, driver in getattr(module, kind).items():
                status = driver_status(driver, providers)
                if status == 'empty':
                    issue('error', name, root, key, 'The "{}" {} has no driver.'.format(key, label), kind)
                elif driver in own:
                    issue('error', name, root, key, 'The "{}" {} is driven by the module itself ({}).'.format(key, label, driver), kind)
                elif status == 'guide':
                    issue('warning', name, root, key, 'The "{}" {} is driven by a guide locator ({}).'.format(key, label, driver), kind)
                elif status == 'missing':
                    issue('warning', name, root, key, 'Nothing creates {} ("{}" {}), it will stay a temporary input.'.format(driver, key, label), kind)

        ikfk = getattr(module, 'ikfk', None)
        if isinstance(ikfk, str) and ikfk:
            node = ikfk.split('.')[0]
            # the IKFK attributes are added to global_ctrl by the build, other nodes need them already
            if '.' not in ikfk:
                issue('error', name, root, 'ikfk', 'The IKFK attribute "{}" needs a node.attribute path.'.format(ikfk), 'ikfk')
            elif node != 'global_ctrl' and driver_status(node, providers) == 'missing':
                issue('warning', name, root, 'ikfk', 'The IKFK node {} doesn\'t exist.'.format(node), 'ikfk')

        if module.parent and driver_status(module.parent, providers) == 'missing':
            issue('warning', name, root, 'parent', 'The parent {} doesn\'t exist, the module is built at the scene root.'.format(module.parent), 'parent')

    return sorted(issues, key=lambda item: item['severity'] != 'error')


# ------------------------------------------------------------------ control shapes

CONTROL_SHAPES_KEY = 'control_shapes'
# fingerprints of the default shapes the stored shapes were edited from, {control name: fingerprint}
CONTROL_DEFAULTS_KEY = 'control_shape_defaults'


def control_shapes():
    """ Returns the stored control shapes, {control name: shapes data} (see shape.get_curve_shapes()).
    CV positions are stored at control scale 1, see rig_settings(). """
    return _get_data().get(CONTROL_SHAPES_KEY, {})


def control_shape_defaults():
    """ Returns the fingerprints of the default shapes the stored shapes come from, {control name: str}.
    Shapes stored before fingerprints existed have none. """
    return _get_data().get(CONTROL_DEFAULTS_KEY, {})


def _set_control_shapes(shapes, defaults=None):
    data = _get_data()
    data[CONTROL_SHAPES_KEY] = shapes
    data[CONTROL_DEFAULTS_KEY] = {name: value for name, value in (defaults or {}).items() if name in shapes}
    _set_data(data)


def _shape_fingerprint(shapes):
    """ Returns a short hash of curve shapes data (see shape.get_curve_shapes()), rounded so float noise
    doesn't change it. """
    def rounded(value):
        if isinstance(value, float):
            return round(value, 4) + 0.0
        if isinstance(value, (list, tuple)):
            return [rounded(item) for item in value]
        if isinstance(value, dict):
            return {key: rounded(item) for key, item in value.items()}
        return value
    return hashlib.md5(json.dumps(rounded(shapes), sort_keys=True).encode('utf-8')).hexdigest()[:12]


def rig_controls(rig_group=None):
    """ Returns the controls of the built rig (transforms named *_ctrl with curve shapes), long names. """
    rig_group = rig_group or _get_data().get('built_rig')
    if not rig_group or not cmds.objExists(rig_group):
        return []
    curves = cmds.listRelatives(rig_group, allDescendents=True, type='nurbsCurve', fullPath=True) or []
    controls = set(cmds.listRelatives(curves, parent=True, fullPath=True) or [])
    return sorted(ctrl for ctrl in controls if ctrl.split('|')[-1].endswith('_ctrl'))


def _scaled_shapes(shapes, factor):
    """ Returns a copy of curve shapes data (see shape.get_curve_shapes()) with the CV positions scaled. """
    shapes = copy.deepcopy(shapes)
    for data in shapes:
        data['positions'] = [[value * factor for value in position] for position in data['positions']]
    return shapes


def scale_controls(controls, factor):
    """ Scales the curve shapes of controls around their pivot (undoable). """
    for ctrl in controls:
        curves = [shp for shp in cmds.listRelatives(ctrl, shapes=True, type='nurbsCurve', fullPath=True) or []
                  if not cmds.getAttr(shp + '.intermediateObject')]
        if curves:
            pivot = cmds.xform(ctrl, query=True, worldSpace=True, translation=True)
            cmds.scale(factor, factor, factor, [shp + '.cv[*]' for shp in curves], relative=True, pivot=pivot)


def capture_control_shapes():
    """ Stores the shapes of the built rig controls: edited shapes come back on the next build and are saved
    with the guides. Stored shapes of controls not in the rig (eg. a module not built) are kept. The shapes
    are stored without the control scale, so a new control scale applies to them too.

    Returns:
        int: Number of controls captured.
    """
    shapes = control_shapes()
    defaults = control_shape_defaults()
    built_defaults = _get_data().get('built_shape_defaults', {})
    controls = rig_controls()
    inverse_scale = 1.0 / rig_settings()['control_scale']
    for ctrl in controls:
        name = ctrl.split('|')[-1]
        shapes[name] = _scaled_shapes(shape.get_curve_shapes(ctrl), inverse_scale)
        if name in built_defaults:
            defaults[name] = built_defaults[name]
        else:
            defaults.pop(name, None)
    _set_control_shapes(shapes, defaults)
    return len(controls)


def apply_control_shapes(rig_group=None):
    """ Gives the built rig controls their stored shapes, or scales their default shapes, by the control
    scale.

    A stored shape is outdated if the control default shape changed since it was stored (eg. the module
    shape_up, shape_type or size option): it's forgotten and the control keeps its new default shape.
    The default shapes fingerprints are recorded for capture_control_shapes().

    Returns:
        tuple(list[str], list[str]): Controls whose shapes were applied, controls whose stored shape was
            outdated.
    """
    shapes = control_shapes()
    defaults = control_shape_defaults()
    control_scale = rig_settings()['control_scale']
    built_defaults = {}
    applied = []
    outdated = []
    for ctrl in rig_controls(rig_group):
        name = ctrl.split('|')[-1]
        fingerprint = _shape_fingerprint(shape.get_curve_shapes(ctrl))
        built_defaults[name] = fingerprint
        if shapes.get(name) and defaults.get(name, fingerprint) != fingerprint:
            outdated.append(name)
            del shapes[name]
        if shapes.get(name):
            shape.set_curve_shapes(ctrl, _scaled_shapes(shapes[name], control_scale))
            applied.append(name)
        elif control_scale != 1.0:
            scale_controls([ctrl], control_scale)
    _set_control_shapes(shapes, defaults)
    data = _get_data()
    data['built_shape_defaults'] = built_defaults
    _set_data(data)
    return applied, outdated


def clear_control_shapes():
    """ Forgets the stored control shapes, the next build uses the modules default shapes. """
    _set_control_shapes({}, {})


# ------------------------------------------------------------------ save / load

def save(file_path, settings=True):
    """ Saves every guide, the rig settings and the control shapes to a json file (the shapes of a built rig
    are captured first, see capture_control_shapes()).

    Args:
        file_path (str): Json file.
        settings (bool): If False the rig settings (asset name, rig type, control scale) are not saved, loading the file
            keeps the scene ones (presets).
    """
    if is_built():
        capture_control_shapes()
    extra = {CONTROL_SHAPES_KEY: control_shapes(), CONTROL_DEFAULTS_KEY: control_shape_defaults()}
    if settings:
        extra['rig'] = rig_settings()
    guide.export_guides(file_path, extra=extra)


def load(file_path, clear=True):
    """ Loads guides and rig settings from a json file.

    Args:
        file_path (str): Json file.
        clear (bool): If True deletes the scene guides first.

    Returns:
        list[str]: Created guide roots.
    """
    with open(file_path) as guide_file:
        file_data = json.load(guide_file)
    if clear:
        delete_modules(guide.list_guides())
    _guides_group(create=True)
    roots = guide.import_guides(file_path, parent=guide.GUIDES_GROUP)
    set_rig_settings(**file_data.get('rig', {}))
    shapes = {} if clear else control_shapes()
    shapes.update(file_data.get(CONTROL_SHAPES_KEY, {}))
    defaults = {} if clear else control_shape_defaults()
    defaults = {name: value for name, value in defaults.items() if name not in file_data.get(CONTROL_SHAPES_KEY, {})}
    defaults.update(file_data.get(CONTROL_DEFAULTS_KEY, {}))
    _set_control_shapes(shapes, defaults)
    return roots


# ------------------------------------------------------------------ guide presets

def preset_path(name):
    """ str: Json file of a guide preset (PRESETS_PATH/<name>.json). """
    return os.path.join(PRESETS_PATH, name + '.json')


def guide_presets():
    """ list[str]: Guide preset names (eg. biped, quadruped), the json files of PRESETS_PATH. """
    if not os.path.isdir(PRESETS_PATH):
        return []
    return sorted(os.path.splitext(file_name)[0] for file_name in os.listdir(PRESETS_PATH)
                  if file_name.endswith('.json'))


def save_preset(name, overwrite=False):
    """ Saves the scene guides and control shapes as a guide preset (the rig settings are not saved).

    Args:
        name (str): Preset name, used as file name (letters, digits, '_' and '-').
        overwrite (bool): If False an existing preset raises.

    Returns:
        str: Preset file.
    """
    if not name or not PRESET_NAME.match(name):
        raise ValueError('Invalid preset name "{}": use letters, digits, "_" and "-".'.format(name))
    if not guide.list_guides():
        raise RuntimeError('There are no guides to save.')
    file_path = preset_path(name)
    if os.path.exists(file_path) and not overwrite:
        raise RuntimeError('Guide preset "{}" already exists.'.format(name))
    if not os.path.isdir(PRESETS_PATH):
        os.makedirs(PRESETS_PATH)
    save(file_path, settings=False)
    return file_path


def load_preset(name, clear=True):
    """ Loads a guide preset (see load()), the scene rig settings are kept.

    Returns:
        list[str]: Created guide roots.
    """
    file_path = preset_path(name)
    if not os.path.exists(file_path):
        raise RuntimeError('There is no guide preset "{}".'.format(name))
    return load(file_path, clear=clear)


# ------------------------------------------------------------------ build

def is_built():
    built = _get_data().get('built_nodes')
    return bool(built) and bool(cmds.ls(built))


def ikfk_attributes(global_ctrl='global_ctrl'):
    """ IKFK switch attributes the guided modules expect on the global control (from their 'ikfk' argument). """
    attrs = []
    for module in list_modules():
        ikfk = module['kwargs'].get('ikfk')
        if isinstance(ikfk, str) and '.' in ikfk:
            node, attr = ikfk.split('.', 1)
            if node == global_ctrl and attr not in attrs:
                attrs.append(attr)
    return attrs


def build(guide_roots=None, hide_guides=True, progress=None):
    """ Builds the rig from the guides (all scene guides by default).

    Everything created is recorded so unbuild() can remove it. If a module fails (or progress raises,
    eg. to cancel) the partial build is deleted and the error raised.

    Args:
        guide_roots (list[str] | None): Guides to build.
        hide_guides (bool): Hides the guides once built.
        progress (callable | None): Called with (step, total, message) as the build goes, from step 0
            (first module) to total (done), see build_steps().

    Returns:
        dict: {'rig': top group, 'modules': built module names, 'missing_inputs': temporary inputs
            whose driver doesn't exist, 'missing_joints': bind joints not found in the scene,
            'control_shapes': controls given their stored shape, 'outdated_shapes': controls whose
            stored shape was dropped, their default shape changed (see apply_control_shapes())}.
    """
    if is_built():
        raise RuntimeError('The rig is already built, unbuild it first.')
    guide_roots = guide_roots if guide_roots is not None else guide.list_guides()
    if not guide_roots:
        raise RuntimeError('There are no guides to build.')

    settings = rig_settings()
    before = set(cmds.ls(uuid=True))
    try:
        rig = GuideRig(settings['asset_name'],
                       guide_roots,
                       progress=progress,
                       rig_type=settings['rig_type'],
                       ikfk=ikfk_attributes() or None)
        if progress:
            progress(len(guide_roots) + 2, build_steps(guide_roots), 'Applying control shapes')
        # stored (or scaled) shapes first, replaced curve shapes are then recorded with the rest of the build
        applied, outdated = apply_control_shapes(rig.top_group)
    except Exception:
        _delete_uuids(set(cmds.ls(uuid=True)) - before)
        raise
    created = list(set(cmds.ls(uuid=True)) - before)
    if progress:
        progress(build_steps(guide_roots), build_steps(guide_roots), 'Done')

    data = _get_data()
    # bind joints pose, restored by unbuild() once their constraints are deleted
    data.update({'built_nodes': created, 'built_rig': rig.top_group, 'bind_pose': rig.bind_pose})
    _set_data(data)
    if hide_guides:
        set_guides_visible(False)

    return {'rig': rig.top_group,
            'modules': [module.name for module in rig.rig_modules],
            'missing_inputs': cmds.ls('*_tmpinp', type='transform') or [],
            'missing_joints': rig.missing_joints,
            'control_shapes': applied,
            'outdated_shapes': outdated}


def _delete_uuids(uuids):
    # deleting a node can delete others (children, unused utility nodes), so they're checked one by one
    for uuid in uuids:
        nodes = cmds.ls(uuid, long=True)
        if nodes:
            try:
                cmds.delete(nodes)
            except RuntimeError:
                pass


def unbuild(show_guides=True, keep_shapes=True):
    """ Deletes the built rig, the guides are kept.

    Args:
        keep_shapes (bool): Captures the control shapes first, the next build gives them back.
    """
    if keep_shapes and is_built():
        capture_control_shapes()
    data = _get_data()
    built = data.pop('built_nodes', [])
    data.pop('built_rig', None)
    data.pop('built_shape_defaults', None)
    bind_pose = data.pop('bind_pose', {})
    # built holds uuids, or names for the few nodes ls(uuid=True) reports by name, so nodes are resolved first
    nodes = cmds.ls(built, long=True) or []
    dag_nodes = set(cmds.ls(nodes, type='dagNode', long=True) or [])
    # dependency nodes first so nothing evaluates a deleted dag node (eg. curveInfo of a deleted curve)
    for node in nodes:
        if node not in dag_nodes and cmds.objExists(node):
            try:
                cmds.delete(node)
            except RuntimeError:
                pass
    # top level dag nodes first, everything below goes with them
    for node in sorted(dag_nodes, key=lambda n: n.count('|')):
        if cmds.objExists(node):
            cmds.delete(node)
    _delete_uuids(built)
    # the bind joints keep the last rig pose when their constraints are deleted
    for uuid, values in bind_pose.items():
        joints = cmds.ls(uuid, long=True)
        if joints:
            skeleton.set_local_pose(joints[0], values)
    _set_data(data)
    if show_guides:
        set_guides_visible(True)
