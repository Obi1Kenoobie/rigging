"""Picker documents, picker library and scene rig detection (no Qt in here).

A picker is a json file in its own folder, next to its background images:

    <library>/<asset>/<asset>.json
    <library>/<asset>/body.png

    {
        "version": 1,
        "asset": "chHuman",                 rigs whose asset name matches use this picker
        "rigs": ["chHumanAnimRig"],         extra rig top group names using it (optional)
        "views": [
            {
                "name": "Body",
                "background": "body.png",   path relative to the json folder ('' for none)
                "size": [600, 800],         canvas size (the background image size once loaded)
                "camera": {...},            capture camera (capture.py), places buttons from controls
                "buttons": [
                    {"id": "b3f1...", "x": 10, "y": 20, "w": 16, "h": 16,
                     "shape": "rect", "color": "#d04040", "label": "", "text_color": "#ffffff",
                     "controls": ["upperarm_l_fk_ctrl"],  without namespace
                     "action": "select",                select | script | view
                     "script": "",                      python run by script buttons
                     "target": "",                      view shown by view buttons
                     "tooltip": ""}
                ]
            }
        ]
    }

Library folders: the RIG_PICKER_PATH environment variable (os.pathsep separated, pickers are saved in the first
one), else rigging/picker/_pickers.

Scene rigs are found from their global control (global_ctrl in any namespace), their top group is the global
control top level parent and the asset name is read from its rigAsset attribute (rigs built before it existed:
from its <asset><Type>Rig name).
"""
import copy
import json
import os
import re
import uuid

import maya.cmds as cmds


VERSION = 1
PICKER_PATH_ENV = 'RIG_PICKER_PATH'
DEFAULT_LIBRARY = os.path.join(os.path.dirname(os.path.realpath(__file__)), '_pickers')
GLOBAL_CTRL = 'global_ctrl'
ASSET_ATTR = 'rigAsset'
TYPE_ATTR = 'rigType'
RIG_TYPES = ('anim', 'cfx', 'skin', 'muscle')
# scene picker assignments (rig top group short name -> picker file), saved with the scene
FILE_INFO_PREFIX = 'rigPicker_'

# 'text': label only (eg. "R" / "L" marks), no background
SHAPES = ('rect', 'round', 'ellipse', 'diamond', 'text')
ACTIONS = ('select', 'script', 'view')
BUTTON_DEFAULTS = {'x': 0.0, 'y': 0.0, 'w': 16.0, 'h': 16.0, 'shape': 'round', 'color': '#e0c040', 'label': '',
                   'text_color': '#ffffff', 'controls': [], 'action': 'select', 'script': '', 'target': '',
                   'tooltip': ''}
# Maya default index colors (overrideColor), used when the session has no palette
INDEX_COLORS = [(0.47, 0.47, 0.47), (0, 0, 0), (0.25, 0.25, 0.25), (0.6, 0.6, 0.6), (0.608, 0, 0.157),
                (0, 0.016, 0.376), (0, 0, 1), (0, 0.275, 0.098), (0.149, 0, 0.263), (0.784, 0, 0.784),
                (0.541, 0.282, 0.2), (0.247, 0.137, 0.122), (0.6, 0.149, 0), (1, 0, 0), (0, 1, 0),
                (0, 0.255, 0.6), (1, 1, 1), (1, 1, 0), (0.392, 0.863, 1), (0.263, 1, 0.639), (1, 0.69, 0.69),
                (0.894, 0.675, 0.475), (1, 1, 0.388), (0, 0.6, 0.329), (0.631, 0.416, 0.188),
                (0.62, 0.631, 0.188), (0.408, 0.631, 0.188), (0.188, 0.631, 0.365), (0.188, 0.631, 0.631),
                (0.188, 0.404, 0.631), (0.435, 0.188, 0.631), (0.631, 0.188, 0.416)]
VIEW_DEFAULTS = {'name': 'Body', 'background': '', 'size': [500, 700], 'camera': None, 'buttons': []}


# ------------------------------------------------------------------ documents

def new_button(**values):
    """ Returns a button dictionary (BUTTON_DEFAULTS updated with values) with a new id. """
    button = copy.deepcopy(BUTTON_DEFAULTS)
    button.update(copy.deepcopy(values))
    button['id'] = values.get('id') or uuid.uuid4().hex[:12]
    return button


def new_view(name='Body', **values):
    view = copy.deepcopy(VIEW_DEFAULTS)
    view.update(copy.deepcopy(values))
    view['name'] = name
    return view


def new_picker(asset, rigs=None, views=None):
    return {'version': VERSION, 'asset': asset, 'rigs': list(rigs or []), 'views': views or [new_view()]}


def normalize(picker):
    """ Fills the missing keys of a loaded picker (older or hand written files), in place. """
    picker.setdefault('version', VERSION)
    picker.setdefault('asset', '')
    picker.setdefault('rigs', [])
    views = picker.setdefault('views', [])
    if not views:
        views.append(new_view())
    for view in views:
        for key, value in VIEW_DEFAULTS.items():
            view.setdefault(key, copy.deepcopy(value))
        for button in view['buttons']:
            for key, value in BUTTON_DEFAULTS.items():
                button.setdefault(key, copy.deepcopy(value))
            button.setdefault('id', uuid.uuid4().hex[:12])
    return picker


def find_view(picker, name):
    for view in picker['views']:
        if view['name'] == name:
            return view
    return None


def unique_view_name(picker, name):
    names = {view['name'] for view in picker['views']}
    result, index = name, 2
    while result in names:
        result = '{}{}'.format(name, index)
        index += 1
    return result


def mirror_buttons(buttons, axis_x, rename):
    """ Returns mirrored copies of buttons: reflected around the vertical line x = axis_x, their controls renamed.

    Args:
        buttons (list[dict]): Buttons to mirror.
        axis_x (float): Mirror line (canvas x).
        rename (callable): Control name -> mirrored control name (eg. pose.mirror_name).
    """
    result = []
    for button in buttons:
        mirrored = new_button(**{key: value for key, value in button.items() if key != 'id'})
        mirrored['x'] = 2.0 * axis_x - button['x'] - button['w']
        mirrored['controls'] = [rename(ctrl) for ctrl in button['controls']]
        mirrored['label'] = _mirror_label(button['label'])
        result.append(mirrored)
    return result


def _mirror_label(label):
    swap = {'L': 'R', 'R': 'L', 'l': 'r', 'r': 'l'}
    return label if label not in swap else swap[label]


# ------------------------------------------------------------------ files

def library_paths():
    """ Picker library folders, pickers are saved in the first one. """
    paths = [path for path in os.environ.get(PICKER_PATH_ENV, '').split(os.pathsep) if path.strip()]
    return paths or [DEFAULT_LIBRARY]


def default_path(asset):
    """ File a new picker of asset is saved to: <first library>/<asset>/<asset>.json. """
    return os.path.join(library_paths()[0], asset, asset + '.json')


def load(path):
    with open(path, 'r') as handle:
        return normalize(json.load(handle))


def save(picker, path):
    folder = os.path.dirname(path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    with open(path, 'w') as handle:
        json.dump(picker, handle, indent=2, sort_keys=True)
    return path


def background_path(view, picker_path):
    """ Absolute path of the view background image ('' if it has none). """
    background = view.get('background') or ''
    if not background:
        return ''
    if os.path.isabs(background) or not picker_path:
        return background
    return os.path.normpath(os.path.join(os.path.dirname(picker_path), background))


def relative_background(image_path, picker_path):
    """ Stores image_path relative to the picker folder when it's inside it, absolute otherwise. """
    if not picker_path:
        return image_path.replace('\\', '/')
    folder = os.path.normcase(os.path.abspath(os.path.dirname(picker_path)))
    image = os.path.abspath(image_path)
    if os.path.normcase(image).startswith(folder + os.sep):
        return os.path.relpath(image, os.path.dirname(picker_path)).replace('\\', '/')
    return image.replace('\\', '/')


def list_pickers():
    """ Returns [(json path, picker)] of the library pickers (unreadable files skipped). """
    pickers = []
    for library in library_paths():
        if not os.path.isdir(library):
            continue
        for folder in sorted(os.listdir(library)):
            folder_path = os.path.join(library, folder)
            if not os.path.isdir(folder_path):
                continue
            for name in sorted(os.listdir(folder_path)):
                if name.lower().endswith('.json'):
                    path = os.path.join(folder_path, name)
                    try:
                        pickers.append((path, load(path)))
                    except (IOError, OSError, ValueError):
                        pass
    return pickers


def find_picker(rig):
    """ Returns the picker file of a scene rig (see find_rigs()), None if there's none.

    Lookup order: the scene assignment (assign_picker()), a library picker listing the rig top group in 'rigs',
    a library picker of the rig asset.
    """
    assigned = assigned_picker(rig['top'])
    if assigned and os.path.isfile(assigned):
        return assigned
    by_asset = None
    for path, picker in list_pickers():
        if rig['top_name'] in picker.get('rigs', []):
            return path
        if by_asset is None and picker.get('asset') == rig['asset']:
            by_asset = path
    return by_asset


def assign_picker(top_group, path):
    """ Saves in the scene (fileInfo) that the rig of top_group uses the picker file path ('' to clear). """
    key = FILE_INFO_PREFIX + re.sub(r'\W', '_', _short(top_group))
    if path:
        cmds.fileInfo(key, path.replace('\\', '/'))
    else:
        cmds.fileInfo(remove=key)


def assigned_picker(top_group):
    key = FILE_INFO_PREFIX + re.sub(r'\W', '_', _short(top_group))
    value = cmds.fileInfo(key, query=True)
    # fileInfo strings come back escaped
    return value[0].encode('utf-8').decode('unicode_escape') if value else ''


# ------------------------------------------------------------------ scene rigs

def _short(node):
    return node.split('|')[-1]


def _namespace(node):
    short = _short(node)
    return short.rpartition(':')[0] + ':' if ':' in short else ''


def asset_name(top_group):
    """ Rig asset name: the rigAsset attribute of the top group, else its <asset><Type>Rig name. """
    if cmds.attributeQuery(ASSET_ATTR, node=top_group, exists=True):
        value = cmds.getAttr('{}.{}'.format(top_group, ASSET_ATTR))
        if value:
            return value
    name = _short(top_group).rpartition(':')[2]
    if name.endswith('Rig'):
        name = name[:-3]
    for rig_type in RIG_TYPES:
        if name.endswith(rig_type.capitalize()) and len(name) > len(rig_type):
            return name[:-len(rig_type)]
    return name


def find_rigs():
    """ Returns the scene rigs: [{'top': top group (long name), 'top_name': its name without namespace,
    'namespace': 'ns:' or '', 'asset': asset name, 'global': global control}], sorted by namespace. """
    rigs = []
    seen = set()
    for ctrl in cmds.ls(GLOBAL_CTRL, recursive=True, long=True, type='transform') or []:
        top = '|' + ctrl.split('|')[1]
        if top in seen:
            continue
        seen.add(top)
        namespace = _namespace(ctrl)
        rigs.append({'top': top,
                     'top_name': _short(top).rpartition(':')[2],
                     'namespace': namespace,
                     'asset': asset_name(top),
                     'global': ctrl})
    return sorted(rigs, key=lambda rig: (rig['namespace'], rig['top']))


def rig_label(rig):
    """ Tab name of a scene rig: its namespace (without ':') or its asset name. """
    return rig['namespace'].rstrip(':').rpartition(':')[2] or rig['asset']


def rig_controls(rig):
    """ Controls of a scene rig without namespace (its <top>Controls set, else its *_ctrl curves), sorted. """
    top_short = _short(rig['top'])
    controls_set = top_short + 'Controls'
    members = []
    if cmds.objExists(controls_set) and cmds.nodeType(controls_set) == 'objectSet':
        members = _set_members(controls_set)
    if not members:
        curves = cmds.listRelatives(rig['top'], allDescendents=True, type='nurbsCurve', fullPath=True) or []
        members = [_short(node) for node in set(cmds.listRelatives(curves, parent=True, fullPath=True) or [])
                   if node.endswith('_ctrl')]
    namespace = rig['namespace']
    return sorted(set(node[len(namespace):] if node.startswith(namespace) else node for node in members))


def _set_members(object_set):
    result = []
    for member in cmds.sets(object_set, query=True) or []:
        if cmds.nodeType(member) == 'objectSet':
            result.extend(_set_members(member))
        else:
            result.append(_short(member))
    return result


def resolve(controls, namespace):
    """ Scene names of picker controls (namespace added), the missing ones left out. """
    return [namespace + ctrl for ctrl in controls if cmds.objExists(namespace + ctrl)]


def strip_namespace(nodes, namespace):
    """ Picker control names of scene nodes: short names, the rig namespace removed. """
    result = []
    for node in nodes:
        short = _short(node)
        if namespace and short.startswith(namespace):
            short = short[len(namespace):]
        result.append(short)
    return result


def control_color(node):
    """ '#rrggbb' drawing color of a control (its curve shape or transform override color), None if unset. """
    for target in (cmds.listRelatives(node, shapes=True, fullPath=True) or []) + [node]:
        if not cmds.getAttr(target + '.overrideEnabled'):
            continue
        if cmds.attributeQuery('overrideRGBColors', node=target, exists=True) and \
                cmds.getAttr(target + '.overrideRGBColors'):
            rgb = cmds.getAttr(target + '.overrideColorRGB')[0]
        else:
            index = cmds.getAttr(target + '.overrideColor')
            if index <= 0:
                continue
            # colorIndex gives the user palette, batch sessions have none
            rgb = cmds.colorIndex(index, query=True) or INDEX_COLORS[index % len(INDEX_COLORS)]
        return '#{:02x}{:02x}{:02x}'.format(*[max(0, min(255, int(round(c * 255)))) for c in rgb])
    return None
