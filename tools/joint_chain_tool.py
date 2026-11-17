"""Joint Chain Tool: lays out joint chains in the scene and renames them.

Layout:
    - one joint per selected object / component (component selections are averaged per item)
    - N joints between the first and last selected item
    - N joints evenly spaced (by arc length) along a selected curve
    - orient, insert joints, mirror, toggle local axes on existing chains

Guides (similar to the rig builder guides, under joint_chain_guides_grp):
    - two point guide: start / end locators, joints evenly spaced between them
    - curve guide: locators driving the CVs of a curve, joints evenly spaced (arc length) along it
    - both have an up locator defining the chain plane (up axis points at it) and a jointCount attribute
      on the guide root, editable in the channel box before building

Rename:
    - template based naming (eg. {name}_{index}_{side}_{suffix} -> spine_01_jnt, finger_02_l_jnt)
    - search & replace, prefix / suffix
    - live preview of the old -> new names before applying

Usage:
    from rigging.tools import joint_chain_tool
    joint_chain_tool.run()
"""
import math
import re
from contextlib import contextmanager

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.ui.qt import QtCore, QtWidgets, is_valid, maya_main_window
from rigging.utils.common import set_override_color
from rigging.utils.globals import NODES_SUFFIX


WINDOW_TITLE = 'Joint Chain Tool'
DEFAULT_TEMPLATE = '{name}_{index}_{side}_{suffix}'
AXES = ('x', 'y', 'z')
UP_DIRECTIONS = ('yup', 'ydown', 'zup', 'zdown', 'xup', 'xdown')
UP_VECTORS = {'xup': om.MVector(1, 0, 0), 'xdown': om.MVector(-1, 0, 0),
              'yup': om.MVector(0, 1, 0), 'ydown': om.MVector(0, -1, 0),
              'zup': om.MVector(0, 0, 1), 'zdown': om.MVector(0, 0, -1)}

GUIDES_GROUP = 'joint_chain_guides_grp'
GUIDE_TYPE_ATTR = 'jointChainGuide'
GUIDE_COUNT_ATTR = 'jointCount'
GUIDE_NAME_ATTR = 'chainName'
GUIDE_SIDE_ATTR = 'chainSide'
GUIDE_ROLE_ATTR = 'guideRole'
GUIDE_TYPES = ('line', 'curve')
GUIDE_LENGTH = 10.0

# same colors as the rig builder guides
SIDE_COLORS = {'l': 6, 'r': 13}
CENTER_COLOR = 17
HELPER_COLOR = 9

_window = None


# region UTILS
@contextmanager
def undo_chunk(name='jointChainTool'):
    """ Groups everything done inside the block into a single undo step. """
    cmds.undoInfo(openChunk=True, chunkName=name)
    try:
        yield
    finally:
        cmds.undoInfo(closeChunk=True)


def get_item_position(item):
    """ World position of a transform (rotate pivot) or of a component (average of its points). """
    if '.' in item:
        values = cmds.xform(item, q=True, ws=True, t=True)
        points = [values[i:i + 3] for i in range(0, len(values), 3)]
        return [sum(axis) / len(points) for axis in zip(*points)]
    return cmds.xform(item, q=True, ws=True, rp=True)


def get_selection_positions():
    """ list[list[float]]: One world position per selected item, in selection order. """
    selection = cmds.ls(orderedSelection=True, flatten=True) or []
    return [get_item_position(item) for item in selection]


def positions_between(start, end, count):
    """ list[list[float]]: count positions evenly spaced from start to end (both included). """
    if count < 2:
        return [list(start)]
    return [[s + (e - s) * i / float(count - 1) for s, e in zip(start, end)] for i in range(count)]


def positions_along_curve(curve, count):
    """ list[list[float]]: count positions evenly spaced by arc length along a nurbs curve (ends included). """
    shapes = cmds.listRelatives(curve, shapes=True, type='nurbsCurve', fullPath=True, noIntermediate=True)
    if cmds.nodeType(curve) == 'nurbsCurve':
        shapes = [curve]
    if not shapes:
        raise ValueError('"{}" is not a nurbs curve.'.format(curve))

    dag_path = om.MSelectionList().add(shapes[0]).getDagPath(0)
    fn_curve = om.MFnNurbsCurve(dag_path)
    length = fn_curve.length()
    positions = []
    for i in range(count):
        dist = length * i / float(max(count - 1, 1))
        param = fn_curve.findParamFromLength(min(dist, length))
        point = fn_curve.getPointAtParam(param, om.MSpace.kWorld)
        positions.append([point.x, point.y, point.z])
    return positions


def get_orient_string(aim_axis, up_axis):
    """ Maya joint -orientJoint string, eg. aim x / up y -> 'xyz'. """
    rest = [axis for axis in AXES if axis not in (aim_axis, up_axis)][0]
    return aim_axis + up_axis + rest


def get_child_joints(joint):
    """ list[str]: Direct child joints (long names). """
    return cmds.listRelatives(joint, children=True, type='joint', fullPath=True) or []


def get_chain(root, first_branch_only=False):
    """ list[str]: root and its descendant joints in depth-first order (long names). """
    chain = [root]
    children = get_child_joints(root)
    if first_branch_only:
        children = children[:1]
    for child in children:
        chain.extend(get_chain(child, first_branch_only))
    return chain


def orient_chain(root, aim_axis='x', up_axis='y', world_up='yup', end_to_parent=True):
    """ Orients root and all its children; end joints get zero joint orient (match their parent). """
    if aim_axis == up_axis:
        raise ValueError('Aim axis and up axis must be different.')
    cmds.joint(root, e=True, orientJoint=get_orient_string(aim_axis, up_axis),
               secondaryAxisOrient=world_up, children=True, zeroScaleOrient=True)
    if end_to_parent:
        for joint in get_chain(root):
            if not get_child_joints(joint):
                cmds.joint(joint, e=True, orientJoint='none', zeroScaleOrient=True)


def create_chain(positions, radius=1.0, parent=None, connected=True):
    """ Creates joints at positions, parented one under the other when connected is True.

    Returns:
        list[str]: Created joints (long names).
    """
    joints = []
    for position in positions:
        cmds.select(clear=True)
        joint = cmds.joint(position=position, radius=radius)
        joint = cmds.ls(joint, long=True)[0]
        if connected and joints:
            joint = cmds.parent(joint, joints[-1])[0]
        elif parent:
            joint = cmds.parent(joint, parent)[0]
        joints.append(cmds.ls(joint, long=True)[0])
    cmds.select(clear=True)
    return joints


def insert_joints(joint, count):
    """ Inserts count evenly spaced joints between joint and its first child joint.

    Returns:
        list[str]: Inserted joints (long names).
    """
    children = get_child_joints(joint)
    if not children:
        raise ValueError('"{}" has no child joint to insert towards.'.format(joint))
    child_uuid = cmds.ls(children[0], uuid=True)[0]
    start = cmds.xform(joint, q=True, ws=True, t=True)
    end = cmds.xform(children[0], q=True, ws=True, t=True)
    radius = cmds.getAttr(joint + '.radius')

    inserted = []
    parent = joint
    for position in positions_between(start, end, count + 2)[1:-1]:
        cmds.select(parent, replace=True)
        new_joint = cmds.joint(position=position, radius=radius)
        parent = cmds.ls(new_joint, long=True)[0]
        inserted.append(cmds.ls(new_joint, uuid=True)[0])
    child = cmds.ls(child_uuid, long=True)[0]
    cmds.parent(child, parent)
    cmds.select(clear=True)
    return cmds.ls(inserted, long=True)


def build_name(template, name='', index=None, padding=2, side='', suffix=''):
    """ Fills a naming template; empty tokens are removed together with their separators.

    Example:
        build_name('{name}_{index}_{side}_{suffix}', 'spine', 1, 2, '', 'jnt') -> 'spine_01_jnt'
    """
    if isinstance(index, int):
        index = str(index).zfill(padding)
    result = template.format(name=name, index=index or '', side=side, suffix=suffix)
    result = re.sub(r'_+', '_', result).strip('_')
    return result


def short_name(node):
    return node.split('|')[-1]


def rename_nodes(nodes, new_names):
    """ Renames nodes, resolving them by UUID so renaming parents does not break child paths.

    Returns:
        list[str]: Final names (Maya may add digits if a name clashes).
    """
    uuids = cmds.ls(nodes, uuid=True)
    result = []
    for uuid, new_name in zip(uuids, new_names):
        node = cmds.ls(uuid, long=True)[0]
        if short_name(node) != new_name:
            node = cmds.rename(node, new_name)
        result.append(short_name(node))
    return result


def aim_matrix(position, aim_vector, up_vector, aim_axis='x', up_axis='y'):
    """ om.MMatrix at position with aim_axis along aim_vector and up_axis toward up_vector. """
    aim = om.MVector(aim_vector).normal()
    side = (aim ^ up_vector).normal()
    axes = {aim_axis: aim, up_axis: (side ^ aim).normal()}
    third = [axis for axis in AXES if axis not in axes][0]
    # right handed: x = y ^ z, y = z ^ x, z = x ^ y
    i = AXES.index(third)
    axes[third] = axes[AXES[(i + 1) % 3]] ^ axes[AXES[(i + 2) % 3]]
    x, y, z = axes['x'], axes['y'], axes['z']
    return om.MMatrix([x.x, x.y, x.z, 0, y.x, y.y, y.z, 0, z.x, z.y, z.z, 0,
                       position.x, position.y, position.z, 1])


def orient_chain_to_up(joints, up_position, aim_axis='x', up_axis='y', world_up='yup'):
    """ Orients a chain (each joint parent of the next) aiming down the chain with up_axis pointing at
    up_position (world_up is used where the chain points straight at it). The last joint matches its parent.
    Rotations go into jointOrient, rotate and rotateAxis are zeroed.
    """
    if aim_axis == up_axis:
        raise ValueError('Aim axis and up axis must be different.')
    if len(joints) < 2:
        return
    positions = [om.MVector(cmds.xform(j, q=True, ws=True, t=True)) for j in joints]
    up_point = om.MVector(up_position)

    matrices = []
    for i, position in enumerate(positions):
        if i == len(positions) - 1:
            matrix = om.MMatrix(matrices[-1])
            for axis, value in enumerate((position.x, position.y, position.z)):
                matrix.setElement(3, axis, value)
        else:
            aim = positions[i + 1] - position
            up = up_point - position
            if (aim.normal() ^ up).length() < 1e-4:
                up = UP_VECTORS[world_up]
            matrix = aim_matrix(position, aim, up, aim_axis, up_axis)
        matrices.append(matrix)

    parent_inverse = om.MMatrix(cmds.getAttr(joints[0] + '.parentInverseMatrix'))
    for joint, matrix in zip(joints, matrices):
        local = om.MTransformationMatrix(matrix * parent_inverse)
        rotation = local.rotation()
        translation = local.translation(om.MSpace.kTransform)
        cmds.setAttr(joint + '.translate', translation.x, translation.y, translation.z)
        cmds.setAttr(joint + '.rotate', 0, 0, 0)
        cmds.setAttr(joint + '.rotateAxis', 0, 0, 0)
        cmds.setAttr(joint + '.jointOrient', *[math.degrees(a) for a in (rotation.x, rotation.y, rotation.z)])
        parent_inverse = matrix.inverse()
# endregion


# region GUIDES
def _add_string(node, attr, value):
    cmds.addAttr(node, longName=attr, dataType='string')
    cmds.setAttr('{}.{}'.format(node, attr), value, type='string', lock=True)


def _create_guide_locator(name, parent, position, color, role, size=1.0):
    node = cmds.spaceLocator(name=name)[0]
    node = cmds.parent(node, parent)[0]
    cmds.xform(node, worldSpace=True, translation=position)
    cmds.setAttr(node + '.localScale', size, size, size)
    set_override_color(node, color=color)
    _add_string(node, GUIDE_ROLE_ATTR, role)
    for attr in ('r', 's'):
        for axis in 'xyz':
            cmds.setAttr('{}.{}{}'.format(node, attr, axis), lock=True, keyable=False, channelBox=False)
    return cmds.ls(node, long=True)[0]


def _create_guide_curve(name, nodes, parent, role, degree=1):
    """ Template curve whose control points follow the guide locators. """
    curve = cmds.curve(name=name, degree=degree, point=[(0, 0, 0)] * len(nodes))
    curve = cmds.parent(curve, parent)[0]
    cmds.setAttr(curve + '.inheritsTransform', False)
    shape = cmds.listRelatives(curve, shapes=True, fullPath=True)[0]
    for i, node in enumerate(nodes):
        locator_shape = cmds.listRelatives(node, shapes=True, fullPath=True)[0]
        cmds.connectAttr(locator_shape + '.worldPosition[0]', '{}.controlPoints[{}]'.format(shape, i))
    cmds.setAttr(curve + '.overrideEnabled', True)
    cmds.setAttr(curve + '.overrideDisplayType', 1)
    _add_string(curve, GUIDE_ROLE_ATTR, role)
    return cmds.ls(curve, long=True)[0]


def default_up_position(points, world_up='zup'):
    """ Up locator position: off the chain start along world_up, or another world axis if the chain is
    parallel to it. """
    start, end = om.MVector(points[0]), om.MVector(points[-1])
    length = (end - start).length() or GUIDE_LENGTH
    direction = (end - start).normal()
    for key in (world_up, 'zup', 'yup', 'xup'):
        vector = UP_VECTORS[key]
        if abs(direction * vector) < 0.9:
            up = start + vector * length * 0.5
            return [up.x, up.y, up.z]


def create_chain_guide(name, guide_type, points, count=5, side='', up_position=None, size=1.0, degree=3):
    """ Creates a joint chain guide under joint_chain_guides_grp.

    Args:
        name (str): Chain name (stored on the guide, used to name the joints).
        guide_type (str): 'line' (first and last of points are used) or 'curve' (one CV locator per point).
        points (list[list[float]]): World positions.
        count (int): Joint count, stored as the guide root jointCount attribute.
        side (str): Chain side ('l', 'r' or ''), sets the guide color.
        up_position (list[float] | None): Up locator position, see default_up_position().
        size (float): Locator display size.
        degree (int): Curve guide degree (lowered if there are not enough points).

    Returns:
        str: Guide root node.
    """
    if guide_type not in GUIDE_TYPES:
        raise ValueError('Unknown guide type "{}".'.format(guide_type))
    if guide_type == 'line':
        points = [points[0], points[-1]]
    if len(points) < 2:
        raise ValueError('A guide needs at least two points.')

    root_name = build_name('{name}_{side}_{suffix}', name=name, side=side, suffix='guide')
    if cmds.objExists(root_name):
        raise ValueError('Guide "{}" already exists.'.format(root_name))
    if not cmds.objExists(GUIDES_GROUP):
        cmds.createNode('transform', name=GUIDES_GROUP)
    root = cmds.ls(cmds.createNode('transform', name=root_name, parent=GUIDES_GROUP), long=True)[0]
    _add_string(root, GUIDE_TYPE_ATTR, guide_type)
    _add_string(root, GUIDE_NAME_ATTR, name)
    _add_string(root, GUIDE_SIDE_ATTR, side)
    cmds.addAttr(root, longName=GUIDE_COUNT_ATTR, attributeType='long', minValue=2, defaultValue=count, keyable=True)

    color = SIDE_COLORS.get(side, CENTER_COLOR)
    if guide_type == 'line':
        keys = ['start', 'end']
    else:
        keys = [str(i + 1).zfill(2) for i in range(len(points))]
    nodes = []
    for key, point in zip(keys, points):
        node_name = build_name('{name}_{index}_{side}_{suffix}', name=name, index=key, side=side, suffix='guide')
        nodes.append(_create_guide_locator(node_name, root, point, color, 'point', size))

    up_name = build_name('{name}_{index}_{side}_{suffix}', name=name, index='up', side=side, suffix='guide')
    up_node = _create_guide_locator(up_name, root, up_position or default_up_position(points), HELPER_COLOR,
                                    'up', size * 0.5)

    curve_degree = min(degree, len(nodes) - 1) if guide_type == 'curve' else 1
    _create_guide_curve(root_name + '_crv', nodes, root, 'path', degree=curve_degree)
    _create_guide_curve(up_name + '_crv', [nodes[0], up_node], root, 'line')

    cmds.select(root)
    return root


def find_guide_root(node):
    """ str | None: Guide root of node (node itself or one of its parents). """
    node = cmds.ls(node, long=True)[0]
    while node:
        if cmds.attributeQuery(GUIDE_TYPE_ATTR, node=node, exists=True):
            return node
        parents = cmds.listRelatives(node, parent=True, fullPath=True)
        node = parents[0] if parents else None
    return None


def _guide_children(root, role):
    nodes = []
    for node in cmds.listRelatives(root, children=True, type='transform', fullPath=True) or []:
        if cmds.attributeQuery(GUIDE_ROLE_ATTR, node=node, exists=True) and \
                cmds.getAttr('{}.{}'.format(node, GUIDE_ROLE_ATTR)) == role:
            nodes.append(node)
    return nodes


def get_guide_info(root):
    """ dict: Guide name, side, joint count, joint positions and up position. """
    count = cmds.getAttr('{}.{}'.format(root, GUIDE_COUNT_ATTR))
    if cmds.getAttr('{}.{}'.format(root, GUIDE_TYPE_ATTR)) == 'curve':
        positions = positions_along_curve(_guide_children(root, 'path')[0], count)
    else:
        points = [cmds.xform(node, q=True, ws=True, t=True) for node in _guide_children(root, 'point')]
        positions = positions_between(points[0], points[-1], count)
    up_nodes = _guide_children(root, 'up')
    return {'name': cmds.getAttr('{}.{}'.format(root, GUIDE_NAME_ATTR)),
            'side': cmds.getAttr('{}.{}'.format(root, GUIDE_SIDE_ATTR)),
            'count': count,
            'positions': positions,
            'up': cmds.xform(up_nodes[0], q=True, ws=True, t=True) if up_nodes else None}
# endregion


class JointChainToolUI(QtWidgets.QDialog):

    def __init__(self, parent=None):
        super(JointChainToolUI, self).__init__(parent or maya_main_window())

        self.setWindowTitle(WINDOW_TITLE)
        self.setObjectName('jointChainToolUI')
        self.setWindowFlags(QtCore.Qt.WindowType.Window)
        self.setMinimumWidth(380)
        self.setAttribute(QtCore.Qt.WA_DeleteOnClose)

        self.create_widgets()
        self.create_layout()
        self.create_connections()
        self.update_layout_mode()
        self.refresh_preview()

        self._selection_job = cmds.scriptJob(event=['SelectionChanged', self.refresh_preview])

    def closeEvent(self, event):
        if cmds.scriptJob(exists=self._selection_job):
            cmds.scriptJob(kill=self._selection_job, force=True)
        super(JointChainToolUI, self).closeEvent(event)

    # region UI
    def create_widgets(self):
        self.tabs = QtWidgets.QTabWidget()

        # --- Layout tab
        self.mode_combo = QtWidgets.QComboBox()
        self.mode_combo.addItems(['On Selected Items', 'Between First And Last Selected', 'Along Selected Curve'])
        self.mode_combo.setToolTip('On Selected Items: one joint per selected object / component.\n'
                                   'Between: N joints from the first to the last selected item.\n'
                                   'Along Curve: N joints evenly spaced along the selected curve.')
        self.count_spin = QtWidgets.QSpinBox()
        self.count_spin.setRange(2, 500)
        self.count_spin.setValue(5)
        self.count_spin.setToolTip('Used by the Between and Along Curve modes\n'
                                   '(On Selected Items creates one joint per selected item)')
        self.radius_spin = QtWidgets.QDoubleSpinBox()
        self.radius_spin.setRange(0.01, 1000.0)
        self.radius_spin.setValue(1.0)
        self.connected_check = QtWidgets.QCheckBox('Connect As Chain')
        self.connected_check.setChecked(True)
        self.name_on_create_check = QtWidgets.QCheckBox('Name With Rename Tab Settings')
        self.name_on_create_check.setChecked(True)
        self.parent_line = QtWidgets.QLineEdit()
        self.parent_line.setPlaceholderText('optional parent for the new chain')
        self.parent_btn = QtWidgets.QPushButton('<<')
        self.parent_btn.setFixedWidth(30)
        self.parent_btn.setToolTip('Use selected object as parent')
        self.create_btn = QtWidgets.QPushButton('Create Joints')
        self.create_btn.setMinimumHeight(32)

        self.guide_type_combo = QtWidgets.QComboBox()
        self.guide_type_combo.addItems(['Two Point Guide', 'Curve Guide'])
        self.guide_type_combo.setToolTip('Two Point: start / end locators, placed on the first and last selected '
                                         'items if any.\n'
                                         'Curve: one locator per CV, taken from the selected curve or the '
                                         'selected items if any.\n'
                                         'Both get an up locator (grey) defining the chain plane.')
        self.guide_cv_spin = QtWidgets.QSpinBox()
        self.guide_cv_spin.setRange(2, 100)
        self.guide_cv_spin.setValue(5)
        self.guide_cv_spin.setToolTip('Curve guide CV count when nothing is selected')
        self.guide_count_spin = QtWidgets.QSpinBox()
        self.guide_count_spin.setRange(2, 500)
        self.guide_count_spin.setValue(5)
        self.guide_count_spin.setToolTip('Joint count of new guides.\n'
                                         'Changing it also updates the jointCount of the selected guides.')
        self.create_guide_btn = QtWidgets.QPushButton('Create Guide')
        self.build_guide_btn = QtWidgets.QPushButton('Build Joints From Guide')
        self.build_guide_btn.setToolTip('Builds a chain for each selected guide (select any guide node).\n'
                                        'Joint count is the jointCount attribute on the guide root.\n'
                                        'Names come from the Rename tab, the guide name and side are used '
                                        'when the Rename tab name is empty.')
        self.build_guide_btn.setMinimumHeight(32)
        self.delete_guide_check = QtWidgets.QCheckBox('Delete Guide After Build')

        self.aim_combo = QtWidgets.QComboBox()
        self.aim_combo.addItems(AXES)
        self.up_combo = QtWidgets.QComboBox()
        self.up_combo.addItems(AXES)
        self.up_combo.setCurrentIndex(1)
        self.world_up_combo = QtWidgets.QComboBox()
        self.world_up_combo.addItems(UP_DIRECTIONS)
        self.end_to_parent_check = QtWidgets.QCheckBox('End Joints Match Parent')
        self.end_to_parent_check.setChecked(True)
        self.orient_on_create_check = QtWidgets.QCheckBox('Orient On Create')
        self.orient_on_create_check.setChecked(True)
        self.orient_btn = QtWidgets.QPushButton('Orient Selected Chains')
        self.local_axis_btn = QtWidgets.QPushButton('Toggle Local Axes')

        self.insert_spin = QtWidgets.QSpinBox()
        self.insert_spin.setRange(1, 100)
        self.insert_spin.setValue(1)
        self.insert_btn = QtWidgets.QPushButton('Insert Joints')
        self.insert_btn.setToolTip('Insert joints between each selected joint and its first child')

        self.mirror_combo = QtWidgets.QComboBox()
        self.mirror_combo.addItems(['YZ', 'XY', 'XZ'])
        self.mirror_behavior_check = QtWidgets.QCheckBox('Behavior')
        self.mirror_behavior_check.setChecked(True)
        self.mirror_search_line = QtWidgets.QLineEdit('_l_')
        self.mirror_replace_line = QtWidgets.QLineEdit('_r_')
        self.mirror_btn = QtWidgets.QPushButton('Mirror Selected Chains')

        # --- Rename tab
        self.template_line = QtWidgets.QLineEdit(DEFAULT_TEMPLATE)
        self.template_line.setToolTip('Tokens: {name} {index} {side} {suffix}\n'
                                      'Empty tokens are removed with their underscores.')
        self.name_line = QtWidgets.QLineEdit()
        self.name_line.setPlaceholderText('eg. spine, finger, tail')
        self.side_combo = QtWidgets.QComboBox()
        self.side_combo.setEditable(True)
        self.side_combo.addItems(['', 'l', 'r', 'm'])
        self.suffix_line = QtWidgets.QLineEdit(NODES_SUFFIX.get('joint', 'jnt'))
        self.start_spin = QtWidgets.QSpinBox()
        self.start_spin.setRange(0, 9999)
        self.start_spin.setValue(1)
        self.padding_spin = QtWidgets.QSpinBox()
        self.padding_spin.setRange(1, 6)
        self.padding_spin.setValue(2)
        self.end_check = QtWidgets.QCheckBox('Last Joint Index "end"')
        self.scope_combo = QtWidgets.QComboBox()
        self.scope_combo.addItems(['Hierarchy (all branches)', 'Hierarchy (first branch only)', 'Selected Only'])
        self.rename_btn = QtWidgets.QPushButton('Rename')
        self.rename_btn.setMinimumHeight(32)

        self.search_line = QtWidgets.QLineEdit()
        self.search_line.setPlaceholderText('search')
        self.replace_line = QtWidgets.QLineEdit()
        self.replace_line.setPlaceholderText('replace')
        self.search_replace_btn = QtWidgets.QPushButton('Replace')
        self.affix_line = QtWidgets.QLineEdit()
        self.affix_line.setPlaceholderText('text')
        self.prefix_btn = QtWidgets.QPushButton('Add Prefix')
        self.suffix_btn = QtWidgets.QPushButton('Add Suffix')

        self.preview_table = QtWidgets.QTableWidget(0, 2)
        self.preview_table.setHorizontalHeaderLabels(['Current', 'New'])
        self.preview_table.horizontalHeader().setStretchLastSection(True)
        self.preview_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.preview_table.verticalHeader().setVisible(False)
        self.preview_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.refresh_btn = QtWidgets.QPushButton('Refresh Preview From Selection')

    def create_layout(self):
        # --- Layout tab
        layout_widget = QtWidgets.QWidget()
        layout_tab = QtWidgets.QVBoxLayout(layout_widget)

        create_group = QtWidgets.QGroupBox('Create')
        create_form = QtWidgets.QFormLayout(create_group)
        create_form.addRow('Mode:', self.mode_combo)
        create_form.addRow('Joint Count:', self.count_spin)
        create_form.addRow('Radius:', self.radius_spin)
        parent_row = QtWidgets.QHBoxLayout()
        parent_row.addWidget(self.parent_line)
        parent_row.addWidget(self.parent_btn)
        create_form.addRow('Parent:', parent_row)
        create_form.addRow('', self.connected_check)
        create_form.addRow('', self.name_on_create_check)
        create_form.addRow('', self.orient_on_create_check)
        create_form.addRow(self.create_btn)

        guide_group = QtWidgets.QGroupBox('Guides')
        guide_form = QtWidgets.QFormLayout(guide_group)
        guide_row = QtWidgets.QHBoxLayout()
        guide_row.addWidget(self.guide_type_combo)
        guide_row.addWidget(QtWidgets.QLabel('CVs:'))
        guide_row.addWidget(self.guide_cv_spin)
        guide_row.addWidget(QtWidgets.QLabel('Joints:'))
        guide_row.addWidget(self.guide_count_spin)
        guide_form.addRow(guide_row)
        guide_form.addRow(self.create_guide_btn)
        guide_form.addRow('', self.delete_guide_check)
        guide_form.addRow(self.build_guide_btn)

        orient_group = QtWidgets.QGroupBox('Orient')
        orient_form = QtWidgets.QFormLayout(orient_group)
        axes_row = QtWidgets.QHBoxLayout()
        axes_row.addWidget(QtWidgets.QLabel('Aim'))
        axes_row.addWidget(self.aim_combo)
        axes_row.addWidget(QtWidgets.QLabel('Up'))
        axes_row.addWidget(self.up_combo)
        axes_row.addWidget(QtWidgets.QLabel('World Up'))
        axes_row.addWidget(self.world_up_combo)
        orient_form.addRow(axes_row)
        orient_form.addRow('', self.end_to_parent_check)
        orient_buttons = QtWidgets.QHBoxLayout()
        orient_buttons.addWidget(self.orient_btn)
        orient_buttons.addWidget(self.local_axis_btn)
        orient_form.addRow(orient_buttons)

        edit_group = QtWidgets.QGroupBox('Edit')
        edit_form = QtWidgets.QFormLayout(edit_group)
        insert_row = QtWidgets.QHBoxLayout()
        insert_row.addWidget(self.insert_spin)
        insert_row.addWidget(self.insert_btn)
        edit_form.addRow('Insert:', insert_row)
        mirror_row = QtWidgets.QHBoxLayout()
        mirror_row.addWidget(self.mirror_combo)
        mirror_row.addWidget(self.mirror_behavior_check)
        mirror_row.addWidget(self.mirror_search_line)
        mirror_row.addWidget(QtWidgets.QLabel('>'))
        mirror_row.addWidget(self.mirror_replace_line)
        edit_form.addRow('Mirror:', mirror_row)
        edit_form.addRow(self.mirror_btn)

        layout_tab.addWidget(create_group)
        layout_tab.addWidget(guide_group)
        layout_tab.addWidget(orient_group)
        layout_tab.addWidget(edit_group)
        layout_tab.addStretch(1)

        # --- Rename tab
        rename_widget = QtWidgets.QWidget()
        rename_tab = QtWidgets.QVBoxLayout(rename_widget)

        template_group = QtWidgets.QGroupBox('Template')
        template_form = QtWidgets.QFormLayout(template_group)
        template_form.addRow('Template:', self.template_line)
        template_form.addRow('Name:', self.name_line)
        side_row = QtWidgets.QHBoxLayout()
        side_row.addWidget(self.side_combo)
        side_row.addWidget(QtWidgets.QLabel('Suffix:'))
        side_row.addWidget(self.suffix_line)
        template_form.addRow('Side:', side_row)
        index_row = QtWidgets.QHBoxLayout()
        index_row.addWidget(self.start_spin)
        index_row.addWidget(QtWidgets.QLabel('Padding:'))
        index_row.addWidget(self.padding_spin)
        template_form.addRow('Start Index:', index_row)
        template_form.addRow('', self.end_check)
        template_form.addRow('Scope:', self.scope_combo)
        template_form.addRow(self.rename_btn)

        quick_group = QtWidgets.QGroupBox('Quick Edit (selected only)')
        quick_form = QtWidgets.QFormLayout(quick_group)
        replace_row = QtWidgets.QHBoxLayout()
        replace_row.addWidget(self.search_line)
        replace_row.addWidget(self.replace_line)
        replace_row.addWidget(self.search_replace_btn)
        quick_form.addRow(replace_row)
        affix_row = QtWidgets.QHBoxLayout()
        affix_row.addWidget(self.affix_line)
        affix_row.addWidget(self.prefix_btn)
        affix_row.addWidget(self.suffix_btn)
        quick_form.addRow(affix_row)

        rename_tab.addWidget(template_group)
        rename_tab.addWidget(quick_group)
        rename_tab.addWidget(QtWidgets.QLabel('Preview:'))
        rename_tab.addWidget(self.preview_table, 1)
        rename_tab.addWidget(self.refresh_btn)

        self.tabs.addTab(layout_widget, 'Layout')
        self.tabs.addTab(rename_widget, 'Rename')

        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.addWidget(self.tabs)

    def create_connections(self):
        self.mode_combo.currentIndexChanged.connect(self.update_layout_mode)
        self.parent_btn.clicked.connect(self.set_parent_from_selection)
        self.create_btn.clicked.connect(self.create_joints)
        self.guide_type_combo.currentIndexChanged.connect(self.update_layout_mode)
        self.create_guide_btn.clicked.connect(self.create_guide)
        self.guide_count_spin.valueChanged.connect(self.set_selected_guides_count)
        self.build_guide_btn.clicked.connect(self.build_from_guides)
        self.orient_btn.clicked.connect(self.orient_selected)
        self.local_axis_btn.clicked.connect(self.toggle_local_axes)
        self.insert_btn.clicked.connect(self.insert_selected)
        self.mirror_btn.clicked.connect(self.mirror_selected)

        for widget in (self.template_line, self.name_line, self.suffix_line):
            widget.textChanged.connect(self.refresh_preview)
        self.side_combo.editTextChanged.connect(self.refresh_preview)
        for widget in (self.start_spin, self.padding_spin):
            widget.valueChanged.connect(self.refresh_preview)
        self.scope_combo.currentIndexChanged.connect(self.refresh_preview)
        self.end_check.stateChanged.connect(self.refresh_preview)
        self.tabs.currentChanged.connect(self.refresh_preview)
        self.refresh_btn.clicked.connect(self.refresh_preview)

        self.rename_btn.clicked.connect(self.rename_template)
        self.search_replace_btn.clicked.connect(self.rename_search_replace)
        self.prefix_btn.clicked.connect(lambda: self.rename_affix(prefix=True))
        self.suffix_btn.clicked.connect(lambda: self.rename_affix(prefix=False))
    # endregion

    # region HELPERS
    def warn(self, message):
        cmds.warning(message)

    def update_layout_mode(self):
        self.count_spin.setEnabled(self.mode_combo.currentIndex() != 0)
        self.guide_cv_spin.setEnabled(self.guide_type_combo.currentIndex() == 1)

    def set_parent_from_selection(self):
        selection = cmds.ls(selection=True, long=True) or []
        self.parent_line.setText(selection[0] if selection else '')

    def get_orient_settings(self):
        return dict(aim_axis=self.aim_combo.currentText(),
                    up_axis=self.up_combo.currentText(),
                    world_up=self.world_up_combo.currentText(),
                    end_to_parent=self.end_to_parent_check.isChecked())

    def get_selected_joints(self):
        return cmds.ls(orderedSelection=True, type='joint', long=True) or []

    def get_selected_roots(self):
        """ Selected joints that do not have a selected ancestor. """
        joints = self.get_selected_joints()
        return [j for j in joints if not any(j.startswith(other + '|') for other in joints)]

    def get_rename_targets(self):
        """ list[str]: Joints to rename, in naming order, according to the scope option. """
        scope = self.scope_combo.currentIndex()
        if scope == 2:
            return self.get_selected_joints()
        targets = []
        for root in self.get_selected_roots():
            for joint in get_chain(root, first_branch_only=scope == 1):
                if joint not in targets:
                    targets.append(joint)
        return targets

    def get_template_names(self, count, name=None, side=None):
        """ Rename tab names, name / side override the fields when given. """
        names = []
        for i in range(count):
            index = self.start_spin.value() + i
            if self.end_check.isChecked() and i == count - 1 and count > 1:
                index = 'end'
            names.append(build_name(self.template_line.text(),
                                    name=self.name_line.text().strip() if name is None else name,
                                    index=index,
                                    padding=self.padding_spin.value(),
                                    side=self.side_combo.currentText().strip() if side is None else side,
                                    suffix=self.suffix_line.text().strip()))
        return names

    def refresh_preview(self, *args):
        if self.tabs.currentIndex() != 1:
            return
        targets = self.get_rename_targets()
        new_names = self.get_template_names(len(targets)) if self.name_line.text().strip() else []
        self.preview_table.setRowCount(len(targets))
        for row, joint in enumerate(targets):
            self.preview_table.setItem(row, 0, QtWidgets.QTableWidgetItem(short_name(joint)))
            new_name = new_names[row] if new_names else ''
            self.preview_table.setItem(row, 1, QtWidgets.QTableWidgetItem(new_name))
    # endregion

    # region ACTIONS
    def create_joints(self):
        mode = self.mode_combo.currentIndex()
        count = self.count_spin.value()
        try:
            if mode == 0:
                positions = get_selection_positions()
            elif mode == 1:
                positions = get_selection_positions()
                if len(positions) < 2:
                    raise ValueError('Select at least two objects / components.')
                positions = positions_between(positions[0], positions[-1], count)
            else:
                curves = cmds.ls(selection=True, long=True) or []
                if not curves:
                    raise ValueError('Select a nurbs curve.')
                positions = positions_along_curve(curves[0], count)
        except ValueError as error:
            self.warn(str(error))
            return

        if not positions:
            self.warn('Nothing selected to place joints on.')
            return

        parent = self.parent_line.text().strip() or None
        if parent and not cmds.objExists(parent):
            self.warn('Parent "{}" does not exist.'.format(parent))
            return

        with undo_chunk('createJointChain'):
            joints = create_chain(positions, radius=self.radius_spin.value(),
                                  parent=parent, connected=self.connected_check.isChecked())
            if self.orient_on_create_check.isChecked() and self.connected_check.isChecked():
                orient_chain(joints[0], **self.get_orient_settings())
            if self.name_on_create_check.isChecked() and self.name_line.text().strip():
                rename_nodes(joints, self.get_template_names(len(joints)))
                joints = cmds.ls(cmds.ls(joints, uuid=True), long=True)
            cmds.select(joints[0] if self.connected_check.isChecked() else joints, replace=True)

    def create_guide(self):
        guide_type = GUIDE_TYPES[self.guide_type_combo.currentIndex()]
        size = self.radius_spin.value()
        selection = cmds.ls(orderedSelection=True, flatten=True) or []
        curves = [node for node in cmds.ls(selection, long=True) if '.' not in node and
                  (cmds.nodeType(node) == 'nurbsCurve' or
                   cmds.listRelatives(node, shapes=True, type='nurbsCurve', noIntermediate=True))]
        degree = 3

        if guide_type == 'curve' and curves:
            values = cmds.xform(curves[0] + '.cv[*]', q=True, ws=True, t=True)
            points = [values[i:i + 3] for i in range(0, len(values), 3)]
            degree = cmds.getAttr(curves[0] + '.degree')
        elif len(selection) >= 2:
            points = get_selection_positions()
        else:
            # default guide standing up from the origin
            point_count = 2 if guide_type == 'line' else self.guide_cv_spin.value()
            points = positions_between([0, 0, 0], [0, GUIDE_LENGTH * size, 0], point_count)

        name = self.name_line.text().strip() or 'chain'
        try:
            with undo_chunk('createJointChainGuide'):
                create_chain_guide(name, guide_type, points, count=self.guide_count_spin.value(),
                                   side=self.side_combo.currentText().strip(), size=size, degree=degree)
        except ValueError as error:
            self.warn(str(error))

    def get_selected_guides(self):
        roots = []
        for node in cmds.ls(selection=True, long=True, objectsOnly=True) or []:
            root = find_guide_root(node)
            if root and root not in roots:
                roots.append(root)
        return roots

    def set_selected_guides_count(self, value):
        roots = self.get_selected_guides()
        if roots:
            with undo_chunk('setGuideJointCount'):
                for root in roots:
                    cmds.setAttr('{}.{}'.format(root, GUIDE_COUNT_ATTR), value)

    def build_from_guides(self):
        roots = self.get_selected_guides()
        if not roots:
            self.warn('Select a joint chain guide.')
            return

        parent = self.parent_line.text().strip() or None
        if parent and not cmds.objExists(parent):
            self.warn('Parent "{}" does not exist.'.format(parent))
            return
        orient = self.get_orient_settings()
        built = []
        with undo_chunk('buildJointChainFromGuide'):
            for root in roots:
                info = get_guide_info(root)
                joints = create_chain(info['positions'], radius=self.radius_spin.value(), parent=parent)
                if self.orient_on_create_check.isChecked():
                    try:
                        if info['up'] is None:
                            orient_chain(joints[0], **orient)
                        else:
                            orient_chain_to_up(joints, info['up'], orient['aim_axis'], orient['up_axis'],
                                               orient['world_up'])
                    except ValueError as error:
                        self.warn(str(error))
                use_fields = bool(self.name_line.text().strip())
                rename_nodes(joints, self.get_template_names(len(joints),
                                                             name=None if use_fields else info['name'],
                                                             side=None if use_fields else info['side']))
                built.append(cmds.ls(cmds.ls(joints[0], uuid=True), long=True)[0])
                if self.delete_guide_check.isChecked():
                    cmds.delete(root)
            if cmds.objExists(GUIDES_GROUP) and not cmds.listRelatives(GUIDES_GROUP, children=True):
                cmds.delete(GUIDES_GROUP)
            cmds.select(built, replace=True)

    def orient_selected(self):
        roots = self.get_selected_roots()
        if not roots:
            self.warn('Select the root joint(s) of the chain(s) to orient.')
            return
        with undo_chunk('orientJointChain'):
            for root in roots:
                try:
                    orient_chain(root, **self.get_orient_settings())
                except ValueError as error:
                    self.warn(str(error))
                    return

    def toggle_local_axes(self):
        joints = []
        for root in self.get_selected_roots():
            joints.extend(get_chain(root))
        if not joints:
            self.warn('Select joint(s).')
            return
        state = not cmds.getAttr(joints[0] + '.displayLocalAxis')
        with undo_chunk('toggleLocalAxes'):
            for joint in joints:
                cmds.setAttr(joint + '.displayLocalAxis', state)

    def insert_selected(self):
        joints = self.get_selected_joints()
        if not joints:
            self.warn('Select the joint(s) to insert after.')
            return
        uuids = cmds.ls(joints, uuid=True)
        with undo_chunk('insertJoints'):
            for uuid in uuids:
                try:
                    insert_joints(cmds.ls(uuid, long=True)[0], self.insert_spin.value())
                except ValueError as error:
                    self.warn(str(error))

    def mirror_selected(self):
        roots = self.get_selected_roots()
        if not roots:
            self.warn('Select the root joint(s) of the chain(s) to mirror.')
            return
        kwargs = {'mirror' + self.mirror_combo.currentText(): True,
                  'mirrorBehavior': self.mirror_behavior_check.isChecked()}
        search = self.mirror_search_line.text()
        if search:
            kwargs['searchReplace'] = (search, self.mirror_replace_line.text())
        with undo_chunk('mirrorJointChain'):
            new_roots = []
            for root in roots:
                new_roots.append(cmds.mirrorJoint(root, **kwargs)[0])
            cmds.select(new_roots, replace=True)

    def rename_template(self):
        if not self.name_line.text().strip():
            self.warn('Enter a name.')
            return
        targets = self.get_rename_targets()
        if not targets:
            self.warn('Select joint(s) to rename.')
            return
        with undo_chunk('renameJointChain'):
            rename_nodes(targets, self.get_template_names(len(targets)))
        self.refresh_preview()

    def rename_search_replace(self):
        search = self.search_line.text()
        nodes = cmds.ls(orderedSelection=True, long=True) or []
        if not search or not nodes:
            self.warn('Enter a search string and select node(s).')
            return
        new_names = [short_name(node).replace(search, self.replace_line.text()) for node in nodes]
        with undo_chunk('searchReplaceNames'):
            rename_nodes(nodes, new_names)
        self.refresh_preview()

    def rename_affix(self, prefix=True):
        text = self.affix_line.text()
        nodes = cmds.ls(orderedSelection=True, long=True) or []
        if not text or not nodes:
            self.warn('Enter text and select node(s).')
            return
        new_names = [text + short_name(n) if prefix else short_name(n) + text for n in nodes]
        with undo_chunk('affixNames'):
            rename_nodes(nodes, new_names)
        self.refresh_preview()
    # endregion


def run():
    """ Shows the tool, replacing any previously opened instance. """
    global _window
    # needed for orderedSelection to return components in click order
    cmds.selectPref(trackSelectionOrder=True)
    if _window is not None and is_valid(_window):
        _window.close()
    _window = JointChainToolUI()
    _window.show()
    return _window
