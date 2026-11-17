import os
import re
import logging

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.utils import data_io, common, api, globals, math
from rigging.utils.name import Name


logger = logging.getLogger(__name__)

SHAPES_PATH = os.path.dirname(os.path.realpath(__file__)) + "\\_shapes"


def create(name, 
           shape_type=None, 
           shape_up='+y', 
           shape_aim='+x', 
           color=None,
           rgb_color=None, 
           size=1.0,
           line_width=1.0,
           offset=[0.0, 0.0, 0.0], 
           parent=None, 
           positions=[], 
           knots=[], 
           degree=1, 
           form=1):
    """Creates nurbs curve shapes named name + 'Shape' (then 'Shape1'...), from a shape library file (every
    curve it holds) or explicit curve data.

    Positions are scaled by size, rotated to shape_aim/shape_up, then offset. Without color the side color
    is used (yellow for center).

    Args:
        name (str): Name of the control, used for the shape name, side and the new transform.
        shape_type (str | None): Shape file name in the _shapes folder, overrides positions, knots, degree, form.
        shape_up (str): Up axis of the shape (eg. '+y').
        shape_aim (str): Aim axis of the shape (eg. '+x').
        color (str | None): Override color name.
        rgb_color (list[float] | None): Override RGB color.
        size (float): Scale of the CV positions.
        line_width (float): Curve line width.
        offset (list[float]): Translation offset applied to the CV positions.
        parent (str | None): Transform receiving the shape, a new transform named name is created if None.
        positions (list[list[float]]): CV positions.
        knots (list[float]): Knot values.
        degree (int): Curve degree.
        form (int): Curve form (MFnNurbsCurve form value).

    Returns:
        str: Name of the first created shape.
    """

    namer = Name(name)
    side = namer.side
    shape_name = name + 'Shape'

    curves = [(positions, knots, degree, form)]
    if shape_type:
        data = import_shape(file_name=shape_type, file_path=SHAPES_PATH)
        curves = [(shp['positions'], shp['knots'], shp['degree'], shp['form']) for shp in data['shapes'].values()]

    if not color and side:
        color = globals.COLOR_SIDE_TO_STR[side]
    if not parent:
        parent = cmds.createNode('transform', name=name)
    if side == '' and not color:
        color = 'yellow'
    parent = api.get_mobj(parent)

    shape_names = []
    for i, (positions, knots, degree, form) in enumerate(curves):
        # scaling things up
        positions = [[pos[0]*size, pos[1]*size, pos[2]*size] for pos in positions]

        # rotating points to alignt to aim and up axis
        rotated_positions = []
        for pos in positions:
            new_pos = math.rotate_position(pos, shape_aim, shape_up)
            rotated_positions.append([new_pos.x, new_pos.y, new_pos.z])
        positions = rotated_positions

        # apply offset
        positions = [[pos[0]+offset[0], pos[1]+offset[1], pos[2]+offset[2]] for pos in positions]

        nurbsFn = om.MFnNurbsCurve()
        shape = nurbsFn.create(om.MPointArray(positions), om.MDoubleArray(knots), degree, form, False, False, parent=parent)
        om.MFnDependencyNode(shape).setName(shape_name + (str(i) if i else ''))
        # full path, the short name may not be unique
        shape_path = om.MDagPath.getAPathTo(shape).fullPathName()
        common.set_override_color(shape_path, color=color, rgb_color=rgb_color)
        cmds.setAttr('{}.lineWidth'.format(shape_path), line_width)
        shape_names.append(shape_path.split('|')[-1])
    return shape_names[0]


# l/r side token between start/end of the name or '_' (eg. arm_l_pv_ik_ctrl, footHeel_r_ctrl, leg_lf_ctrl)
SIDE_TOKEN_RE = re.compile(r'(?<![^_|:])([lr])([fb]?)(?![^_])')


def opposite_name(dag_node):
    """ Returns the opposite side name of a node (l <> r), None for a center node. """
    short_name = dag_node.split('|')[-1]
    if not SIDE_TOKEN_RE.search(short_name):
        return None
    return SIDE_TOKEN_RE.sub(lambda match: ('r' if match.group(1) == 'l' else 'l') + match.group(2), short_name)


def mirror(dag_node, target=None):
    """ Mirrors the curve shapes of a control onto its opposite side control, across the world YZ plane.

    The CVs are mirrored in world space so behavior mirrored controls (right side axes negated) get a matching
    shape. The target keeps its colors, its curves are rebuilt if their topology differs from the source.

    Args:
        dag_node (str): Source control.
        target (str | None): Target control, defaults to the opposite side control (l <> r in the name).

    Returns:
        str | None: Target control, None if there is none.
    """
    target = target or opposite_name(dag_node)
    if not target or not cmds.objExists(target):
        logger.warning('Mirror shapes: no opposite control for %s.', dag_node)
        return None
    source_shapes = [shp for shp in cmds.listRelatives(dag_node, shapes=True, type='nurbsCurve', fullPath=True) or []
                     if not cmds.getAttr(shp + '.intermediateObject')]
    target_data = get_curve_shapes(target)
    target_inverse = om.MMatrix(cmds.getAttr(target + '.worldInverseMatrix[0]'))
    shapes = []
    for i, (shp, data) in enumerate(zip(source_shapes, get_curve_shapes(dag_node))):
        positions = []
        for point in get_cv_positions(shp, world=True):
            mirrored = om.MPoint(-point.x, point.y, point.z) * target_inverse
            positions.append([mirrored.x, mirrored.y, mirrored.z])
        data['positions'] = positions
        # the target keeps its colors and line width
        if i < len(target_data):
            data['color'] = target_data[i]['color']
            data['line_width'] = target_data[i]['line_width']
        shapes.append(data)
    set_curve_shapes(target, shapes)
    return target


def mirror_selected(nodes=None):
    """ Mirrors the selected controls shapes to the opposite side: left controls to the right, right controls
    to the left. When both sides of a pair are selected the first one selected is the source.

    Args:
        nodes (list[str] | None): Controls (or their curve shapes / CVs), defaults to the selection.

    Returns:
        list[str]: Mirrored target controls.
    """
    nodes = nodes if nodes is not None else cmds.ls(selection=True, long=True, objectsOnly=True)
    controls = []
    for node in nodes:
        if cmds.objectType(node, isAType='shape'):
            node = cmds.listRelatives(node, parent=True, fullPath=True)[0]
        if node not in controls:
            controls.append(node)
    targets = []
    for ctrl in controls:
        if cmds.ls(ctrl, long=True)[0] in targets:
            # already mirrored onto from its selected opposite
            continue
        target = mirror(ctrl)
        if target:
            targets.append(cmds.ls(target, long=True)[0])
    return targets


def export_shape(dag_node, file_name=None, asset_name=None, file_path=None, world=False, force_export=False):
    """Exports the curve shape data of dag_node (see get_shape_data) to a controlShape json file.

    Args:
        dag_node (str): Transform with nurbs curve shapes.
        file_name (str | None): File name, defaults to dag_node.
        asset_name (str | None): Asset name passed to data_io.
        file_path (str | None): Export folder passed to data_io.
        world (bool): If True CV positions are stored in world space.
        force_export (bool): Passed to data_io force_export.
    """
    if not file_name:
        file_name = dag_node
    data = get_shape_data(dag_node, world=world)
    data_io.data_io(data=data, mode='export', file_name=file_name, asset_name=asset_name, file_path=file_path, file_type='controlShape', force_export=force_export)
    logger.info('Exported %s shape data to: %s/%s.json', dag_node, file_path, dag_node)

def import_shape(file_name=None, file_path=None):
    """Imports shape data from a json file.

    Args:
        file_name (str | None): File name.
        file_path (str | None): Folder of the file.

    Returns:
        dict: Imported shape data.
    """
    data = data_io.data_io(mode='import', file_name=file_name, file_path=file_path)
    # debug level: this runs for every control built
    logger.debug('Imported %s shape data from: %s/%s.json', file_name, file_path, file_name)
    return data

def is_nurbsCurve(curve_shape):
    """Returns True if curve_shape (or the shape of a given transform) is a nurbsCurve.

    Args:
        curve_shape (str): Shape or transform node.

    Returns:
        bool: True for a nurbs curve.
    """
    if cmds.objectType(curve_shape) == 'transform':
        curve_shape = common.get_shape(curve_shape)

    return cmds.objectType(curve_shape) == 'nurbsCurve'


def get_shape_degree(curve_shape):
    """Returns the degree (int) of a nurbs curve shape."""
    return api.get_mfn_nurbsCurve(curve_shape).degree


def get_shape_spans(curve_shape):
    """Returns the number of spans (int) of a nurbs curve shape."""
    return api.get_mfn_nurbsCurve(curve_shape).numSpans


def get_cvs(curve_shape):
    """Returns the flattened CV component names (list[str]) of a curve shape."""
    return cmds.ls(curve_shape + '.cv[*]', flatten=True)


def get_cv_num(curve_shape):
    """Returns the number of CVs (int) of a nurbs curve shape."""
    return api.get_mfn_nurbsCurve(curve_shape).numCVs


def get_cv_positions(curve_shape, world=False, as_list=False):
    """Returns the CV positions of a nurbs curve shape.

    Args:
        curve_shape (str): Nurbs curve shape.
        world (bool): If True positions are in world space, otherwise object space.
        as_list (bool): If True returns plain [x, y, z] lists.

    Returns:
        om.MPointArray | list[list[float]]: CV positions.
    """
    space = om.MSpace.kObject
    if world:
        space = om.MSpace.kWorld
    cvs_pos = api.get_mfn_nurbsCurve(curve_shape).cvPositions(space=space)
    if as_list:
        return [[pos[0], pos[1], pos[2]] for pos in cvs_pos]
    else:
        return cvs_pos


def set_cv_positions(curve_shape, cv_positions, world=False):
    """Sets the CV positions of a nurbs curve shape and updates the curve.

    Args:
        curve_shape (str): Nurbs curve shape.
        cv_positions (om.MPointArray | list[list[float]]): New CV positions.
        world (bool): If True positions are in world space, otherwise object space.
    """
    space = om.MSpace.kObject
    if world:
        space = om.MSpace.kWorld
    positions_marray = cv_positions
    if isinstance(cv_positions, list):
        positions_marray = om.MPointArray(cv_positions)
    curve_fn = api.get_mfn_nurbsCurve(curve_shape)
    curve_fn.setCVPositions(positions_marray, space=space)
    curve_fn.updateCurve()


def get_shape_form(curve_shape):
    """Returns the form (int, MFnNurbsCurve form value) of a nurbs curve shape."""
    return api.get_mfn_nurbsCurve(curve_shape).form


def get_shape_knots(curve_shape, as_list=False):
    """Returns the knots of a nurbs curve shape.

    Args:
        curve_shape (str): Nurbs curve shape.
        as_list (bool): If True returns a plain list.

    Returns:
        om.MDoubleArray | list[float]: Knot values.
    """
    knots = api.get_mfn_nurbsCurve(curve_shape).knots()
    if as_list:
        return [knot for knot in knots]
    return knots


def get_shape_data(dag_node, world=False):
    """Collects the nurbs curve shape data of dag_node for export.

    Args:
        dag_node (str): Transform with nurbs curve shapes.
        world (bool): If True CV positions are in world space, otherwise object space.

    Returns:
        data_io.Data: Data with type, name, side and shapes (dict per shape: degree, spans, form, knots,
            positions, color). shapes is only set if dag_node has shapes.
    """
    data = data_io.Data()

    data.type = 'nurbsCurve'
    data.name = dag_node
    data.side = Name(data.name).side

    shapes_list = common.get_shapes(dag_node)
    shapes_dict = data_io.Data()
    if shapes_list:
        for shp in shapes_list:
            if is_nurbsCurve(shp):
                shape_dict = data_io.Data()
                shape_dict.degree = get_shape_degree(shp)
                shape_dict.spans = get_shape_spans(shp)
                shape_dict.form = get_shape_form(shp)
                shape_dict.knots = get_shape_knots(shp, as_list=True)
                shape_dict.positions = get_cv_positions(shp, world=world, as_list=True)
                shape_dict.color = common.get_override_color(shp)

                shapes_dict[shp] = shape_dict.__dict__
            else:
                continue

        data.shapes = shapes_dict.__dict__

    return data


def get_curve_shapes(dag_node):
    """ Returns the nurbs curve shapes of a control as plain data (json friendly), CVs in object space.

    Returns:
        list[dict]: One dict per curve shape: 'degree', 'form', 'knots', 'positions', 'line_width' and
            'color' ({'enabled', 'index', 'use_rgb', 'rgb'}).
    """
    shapes = []
    for shp in cmds.listRelatives(dag_node, shapes=True, type='nurbsCurve', fullPath=True) or []:
        if cmds.getAttr(shp + '.intermediateObject'):
            continue
        shapes.append({'degree': get_shape_degree(shp),
                       'form': get_shape_form(shp),
                       'knots': get_shape_knots(shp, as_list=True),
                       'positions': get_cv_positions(shp, as_list=True),
                       'line_width': cmds.getAttr(shp + '.lineWidth'),
                       'color': {'enabled': cmds.getAttr(shp + '.overrideEnabled'),
                                 'index': cmds.getAttr(shp + '.overrideColor'),
                                 'use_rgb': cmds.getAttr(shp + '.overrideRGBColors'),
                                 'rgb': list(cmds.getAttr(shp + '.overrideColorRGB')[0])}})
    return shapes


def set_curve_shapes(dag_node, shapes):
    """ Restores curve shapes captured by get_curve_shapes(). Shapes with the same topology (degree, form,
    CV count) get their CVs moved, otherwise the control curve shapes are replaced. """
    current = [shp for shp in cmds.listRelatives(dag_node, shapes=True, type='nurbsCurve', fullPath=True) or []
               if not cmds.getAttr(shp + '.intermediateObject')]
    same_topology = len(current) == len(shapes) and all(
        get_shape_degree(shp) == data['degree'] and get_shape_form(shp) == data['form'] and
        get_cv_num(shp) == len(data['positions']) for shp, data in zip(current, shapes))
    if not same_topology:
        short_name = dag_node.split('|')[-1]
        if current:
            cmds.delete(current)
        parent = api.get_mobj(dag_node)
        current = []
        for i, data in enumerate(shapes):
            shape = om.MFnNurbsCurve().create(om.MPointArray(data['positions']), om.MDoubleArray(data['knots']),
                                              data['degree'], data['form'], False, False, parent=parent)
            node = om.MFnDependencyNode(shape)
            node.setName('{}Shape{}'.format(short_name, i or ''))
            current.append(om.MDagPath.getAPathTo(shape).fullPathName())
    for shp, data in zip(current, shapes):
        if same_topology:
            set_cv_positions(shp, data['positions'])
        cmds.setAttr(shp + '.lineWidth', data['line_width'])
        color = data['color']
        cmds.setAttr(shp + '.overrideEnabled', color['enabled'])
        cmds.setAttr(shp + '.overrideRGBColors', color['use_rgb'])
        cmds.setAttr(shp + '.overrideColor', color['index'])
        cmds.setAttr(shp + '.overrideColorRGB', *color['rgb'])
