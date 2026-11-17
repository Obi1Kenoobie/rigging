"""Picker backgrounds from the viewport: orthographic snapshots of the character and world -> image projection.

capture() renders the framed nodes through a temporary orthographic camera and returns the camera description
stored on the picker view ('camera'), project() then gives the image position of any world point so buttons
can be placed on their controls (place_controls()).

    camera = {'view': 'front', 'matrix': [16 floats], 'ortho_width': 210.0, 'size': [600, 800]}
"""
import os

import maya.cmds as cmds
import maya.api.OpenMaya as om


# camera direction (from the framed center towards the camera) and up axis per view, Y up scenes
VIEWS = {'front': ((0, 0, 1), (0, 1, 0)),
         'back': ((0, 0, -1), (0, 1, 0)),
         'left': ((1, 0, 0), (0, 1, 0)),
         'right': ((-1, 0, 0), (0, 1, 0)),
         'top': ((0, 1, 0), (0, 0, -1))}


def bounding_box(nodes):
    """ World bounding box (xmin, ymin, zmin, xmax, ymax, zmax) of nodes and their hierarchy. """
    nodes = cmds.ls(nodes, long=True) or []
    if not nodes:
        raise ValueError('Nothing to frame.')
    return cmds.exactWorldBoundingBox(nodes, calculateExactly=True, ignoreInvisible=True)


def camera_for(bbox, view='front', size=(600, 800), padding=0.08):
    """ Camera description framing bbox from view at size (pixels), padding is a fraction of the frame. """
    direction, up = (om.MVector(axis) for axis in VIEWS[view])
    center = om.MVector((bbox[0] + bbox[3]) * 0.5, (bbox[1] + bbox[4]) * 0.5, (bbox[2] + bbox[5]) * 0.5)
    extent = om.MVector(bbox[3] - bbox[0], bbox[4] - bbox[1], bbox[5] - bbox[2])
    side = up ^ direction
    width = abs(extent.x * side.x) + abs(extent.y * side.y) + abs(extent.z * side.z)
    height = abs(extent.x * up.x) + abs(extent.y * up.y) + abs(extent.z * up.z)
    depth = abs(extent.x * direction.x) + abs(extent.y * direction.y) + abs(extent.z * direction.z)
    aspect = float(size[0]) / float(size[1])
    ortho_width = max(width, height * aspect, 1e-3) * (1.0 + 2.0 * padding)
    position = center + direction * (depth + ortho_width)
    matrix = om.MMatrix([side.x, side.y, side.z, 0.0,
                         up.x, up.y, up.z, 0.0,
                         direction.x, direction.y, direction.z, 0.0,
                         position.x, position.y, position.z, 1.0])
    return {'view': view, 'matrix': list(matrix), 'ortho_width': ortho_width, 'size': [int(size[0]), int(size[1])]}


def project(camera, point):
    """ Image position (x right, y down, pixels) of a world point seen by a camera description. """
    local = om.MPoint(point) * om.MMatrix(camera['matrix']).inverse()
    width, height = camera['size']
    scale = width / camera['ortho_width']
    return (width * 0.5 + local.x * scale, height * 0.5 - local.y * scale)


def control_position(node):
    """ World pivot of a control. """
    return cmds.xform(node, query=True, rotatePivot=True, worldSpace=True)


def place_controls(camera, controls, button_size=16.0, gap=2.0, mirror_name=None):
    """ Returns {control: (x, y)} button top left corners of controls projected by camera, pushed apart so
    buttons of controls at the same place (eg. FK and IK) don't overlap.

    Args:
        mirror_name (callable | None): Control -> mirror control (eg. pose.mirror_name). When given, the right
            side buttons whose left control is placed too are mirrored from it so the layout stays symmetrical.
    """
    centers = {ctrl: list(project(camera, control_position(ctrl))) for ctrl in controls}
    pairs = {}
    if mirror_name:
        for ctrl in controls:
            other = mirror_name(ctrl)
            if other != ctrl and other in centers and _side_rank(ctrl, other, centers) > 0:
                pairs[ctrl] = other
    axis = None
    if pairs:
        middles = sorted((centers[ctrl][0] + centers[other][0]) * 0.5 for ctrl, other in pairs.items())
        axis = middles[len(middles) // 2]
    relaxed = relax(centers, button_size + gap, pairs=pairs, axis=axis)
    half = button_size * 0.5
    return {ctrl: (x - half, y - half) for ctrl, (x, y) in relaxed.items()}


def _side_rank(ctrl, other, centers):
    """ > 0 when ctrl is the image left one of a pair (its buttons are mirrored from the image right ones). """
    return centers[other][0] - centers[ctrl][0]


def relax(points, distance, iterations=100, pairs=None, axis=None):
    """ Moves points (name -> [x, y]) apart until they're at least distance from each other (square metric),
    deterministic: coincident points are spread along x in name order.

    Args:
        pairs (dict | None): {name: mirror name} kept mirrored across the vertical line x = axis.
    """
    names = sorted(points)
    positions = {name: [float(points[name][0]), float(points[name][1])] for name in names}
    pairs = pairs or {}

    def symmetrize():
        for name, other in pairs.items():
            a, b = positions[name], positions[other]
            x = ((2.0 * axis - a[0]) + b[0]) * 0.5
            y = (a[1] + b[1]) * 0.5
            b[0], b[1] = x, y
            a[0], a[1] = 2.0 * axis - x, y

    if pairs:
        symmetrize()
    for _ in range(iterations):
        moved = False
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                pa, pb = positions[a], positions[b]
                dx, dy = pb[0] - pa[0], pb[1] - pa[1]
                if abs(dx) >= distance or abs(dy) >= distance:
                    continue
                moved = True
                # push along the axis needing the smallest move, x when they coincide
                coincident = abs(dx) < 1e-6 and abs(dy) < 1e-6
                if abs(dx) >= abs(dy) or coincident:
                    if coincident:
                        # name order, mirrored on the other side of the axis so mirrored pairs agree
                        direction = -1.0 if axis is not None and pa[0] < axis else 1.0
                    else:
                        direction = 1.0 if dx >= 0 else -1.0
                    push = (distance - abs(dx)) * 0.5 * direction
                    pa[0] -= push
                    pb[0] += push
                else:
                    push = (distance - abs(dy)) * 0.5 * (1.0 if dy >= 0 else -1.0)
                    pa[1] -= push
                    pb[1] += push
        if pairs:
            symmetrize()
        if not moved:
            break
    return {name: tuple(positions[name]) for name in names}


def capture(path, nodes, view='front', size=(600, 800), padding=0.08, show_controls=False, frame=None):
    """ Renders nodes (framed) through a temporary orthographic camera to an image file.

    Args:
        path (str): Image file (.png or .jpg).
        nodes (list[str]): Nodes to frame (eg. the character meshes or the rig top group).
        view (str): One of VIEWS.
        size (tuple[int, int]): Image width and height.
        padding (float): Margin around the framed nodes, fraction of the frame.
        show_controls (bool): Draws the control curves too.
        frame (float | None): Time to capture, the current time if None.

    Returns:
        dict: Camera description (see module doc), to store on the picker view.
    """
    if cmds.about(batch=True):
        raise RuntimeError('Viewport captures need an interactive Maya session.')
    camera = camera_for(bounding_box(nodes), view=view, size=size, padding=padding)
    folder = os.path.dirname(path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    image_format = 'jpg' if path.lower().endswith(('.jpg', '.jpeg')) else 'png'

    transform, shape = cmds.camera(orthographic=True, name='pickerCapture_cam')
    window = cmds.window(title='Picker Capture', widthHeight=(size[0] + 20, size[1] + 40))
    current_format = cmds.getAttr('defaultRenderGlobals.imageFormat')
    try:
        cmds.xform(transform, matrix=camera['matrix'], worldSpace=True)
        cmds.setAttr(shape + '.orthographicWidth', camera['ortho_width'])
        cmds.setAttr(shape + '.filmFit', 1)  # horizontal: orthographicWidth spans the image width
        cmds.setAttr(shape + '.overscan', 1.0)
        cmds.setAttr(shape + '.nearClipPlane', 0.1)
        cmds.setAttr(shape + '.farClipPlane', camera['ortho_width'] * 10.0 + 10000.0)
        cmds.setAttr(shape + '.horizontalFilmAperture', 1.0)
        cmds.setAttr(shape + '.verticalFilmAperture', float(size[1]) / float(size[0]))

        cmds.paneLayout()
        panel = cmds.modelPanel(camera=transform, menuBarVisible=False)
        editor = cmds.modelPanel(panel, query=True, modelEditor=True)
        cmds.modelEditor(editor, edit=True, allObjects=False, polymeshes=True, nurbsSurfaces=True,
                         subdivSurfaces=True, nurbsCurves=show_controls, grid=False, headsUpDisplay=False,
                         manipulators=False, selectionHiliteDisplay=False, displayAppearance='smoothShaded',
                         displayTextures=True, displayLights='default', camera=transform)
        cmds.showWindow(window)
        cmds.setFocus(panel)
        cmds.refresh(force=True)
        # 32 = png, 8 = jpg
        cmds.setAttr('defaultRenderGlobals.imageFormat', 8 if image_format == 'jpg' else 32)
        time = cmds.currentTime(query=True) if frame is None else frame
        result = cmds.playblast(frame=[time], format='image', compression=image_format, completeFilename=path,
                                widthHeight=size, percent=100, viewer=False, showOrnaments=False,
                                offScreen=True, clearCache=True, editorPanelName=panel, forceOverwrite=True)
        if not result or not os.path.isfile(path):
            raise RuntimeError('The capture failed: {}'.format(path))
    finally:
        cmds.setAttr('defaultRenderGlobals.imageFormat', current_format)
        if cmds.window(window, exists=True):
            cmds.deleteUI(window)
        if cmds.objExists(transform):
            cmds.delete(transform)
    return camera
