"""Modular rig builder: guide workflow and rig build, used by the rig builder UI (no Qt in here).

Rig settings (asset name, rig type) and the build state are stored on the guides group, so a guide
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
import importlib
import inspect
import json
import logging
import os

import maya.cmds as cmds

import rigging.modules
from rigging.guides import guide
from rigging.modules.module import RigModule
from rigging.utils import globals as rig_globals
from rigging.utils import shape
from rigging.utils.attribute import add_string_attribute
from rigging.utils.rig import Rig


logger = logging.getLogger(__name__)

RIG_DATA_ATTR = 'rigBuilderData'
DEFAULT_SETTINGS = {'asset_name': 'asset', 'rig_type': 'anim'}
# constructor arguments the builder handles itself
HIDDEN_KWARGS = ('matrices',)
# driver names created by Rig, offered as drivers
RIG_DRIVERS = ['global_ctrl', 'body_offset_ctrl', 'root_ctrl', 'global_space', 'main_space']
# other Rig nodes (module parents)
RIG_NODES = RIG_DRIVERS + ['rig_grp', 'skeleton_grp', 'geo_grp', 'spaces_grp', 'extras_grp']
CONNECTION_KINDS = ('inputs', 'spaces')


class GuideRig(Rig):
    """ Rig building its modules from guides.

    Args:
        asset_name (str): Asset name.
        guide_roots (list[str]): Guides to build.
        **kwargs: Passed to Rig.
    """
    def __init__(self, asset_name, guide_roots, **kwargs):
        self.guide_roots = guide_roots
        super(GuideRig, self).__init__(asset_name, **kwargs)

    def build(self):
        self.rig_modules = guide.build_modules(self.guide_roots)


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


def module_defaults(cls):
    """ Returns the module constructor arguments with their defaults (matrices excluded). """
    kwargs = cls().init_kwargs
    for key in HIDDEN_KWARGS:
        kwargs.pop(key, None)
    return kwargs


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
    """ dict: asset_name and rig_type. """
    data = _get_data()
    return {key: data.get(key, value) for key, value in DEFAULT_SETTINGS.items()}


def set_rig_settings(**settings):
    data = _get_data()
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


def add_module(cls, kwargs, count=None, guide_options=None):
    """ Creates the guide of a module.

    Args:
        cls (type): RigModule class.
        kwargs (dict): Constructor arguments, 'name' is required.
        count (int | None): Guide count for chain modules.
        guide_options (dict | None): Guide spec options (see guide_option_defaults()), None values are skipped.

    Returns:
        str: Guide root.
    """
    if find_module(kwargs['name']):
        raise RuntimeError('A module named "{}" already exists.'.format(kwargs['name']))
    _guides_group(create=True)
    options = {key: value for key, value in (guide_options or {}).items() if value is not None}
    if count and has_count_option(cls):
        options['count'] = count
    return guide.create_guide(cls(**kwargs), **options)


def update_module(guide_root, kwargs):
    """ Replaces the module arguments stored on a guide, renaming it if the name changed.

    Returns:
        str: Guide root.
    """
    name = kwargs.get('name')
    existing = find_module(name)
    if existing and cmds.ls(existing, long=True) != cmds.ls(guide_root, long=True):
        raise RuntimeError('A module named "{}" already exists.'.format(name))
    return guide.set_guide_kwargs(guide_root, kwargs)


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


# ------------------------------------------------------------------ save / load

def save(file_path):
    """ Saves every guide and the rig settings to a json file. """
    guide.export_guides(file_path, extra={'rig': rig_settings()})


def load(file_path, clear=True):
    """ Loads guides and rig settings from a json file.

    Args:
        file_path (str): Json file.
        clear (bool): If True deletes the scene guides first.

    Returns:
        list[str]: Created guide roots.
    """
    with open(file_path) as guide_file:
        settings = json.load(guide_file).get('rig', {})
    if clear:
        delete_modules(guide.list_guides())
    _guides_group(create=True)
    roots = guide.import_guides(file_path, parent=guide.GUIDES_GROUP)
    set_rig_settings(**settings)
    return roots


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


def build(guide_roots=None, hide_guides=True):
    """ Builds the rig from the guides (all scene guides by default).

    Everything created is recorded so unbuild() can remove it. If a module fails the partial build
    is deleted and the error raised.

    Returns:
        dict: {'rig': top group, 'modules': built module names, 'missing_inputs': temporary inputs
            whose driver doesn't exist}.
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
                       rig_type=settings['rig_type'],
                       ikfk=ikfk_attributes() or None)
    except Exception:
        _delete_uuids(set(cmds.ls(uuid=True)) - before)
        raise
    created = list(set(cmds.ls(uuid=True)) - before)

    data = _get_data()
    data.update({'built_nodes': created, 'built_rig': rig.top_group})
    _set_data(data)
    if hide_guides:
        set_guides_visible(False)

    return {'rig': rig.top_group,
            'modules': [module.name for module in rig.rig_modules],
            'missing_inputs': cmds.ls('*_tmpinp', type='transform') or []}


def _delete_uuids(uuids):
    # deleting a node can delete others (children, unused utility nodes), so they're checked one by one
    for uuid in uuids:
        nodes = cmds.ls(uuid, long=True)
        if nodes:
            try:
                cmds.delete(nodes)
            except RuntimeError:
                pass


def unbuild(show_guides=True):
    """ Deletes the built rig, the guides are kept. """
    data = _get_data()
    built = data.pop('built_nodes', [])
    data.pop('built_rig', None)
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
    _set_data(data)
    if show_guides:
        set_guides_visible(True)
