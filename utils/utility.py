import maya.api.OpenMaya as om
import maya.cmds as cmds
from rigging.utils import math, common
from rigging.utils.globals import AXIS_STR_TO_MVEC


def create_aim_locator(points, aim_axis='+z', up_axis='+y'):
    """Creates a locator at the midpoint of the first two points, named after the node of the first point.

    With more than two points the locator aims at the third point, up vector from the cross product of the
    vectors to the third and second points. With two points it aims at the second point with up_axis
    pointing along the same world axis, translation only if the points are aligned with that world axis.

    Args:
        points (list[str]): Components or nodes to query with xform (at least two).
        aim_axis (str): Aim axis of the locator (eg. '+z').
        up_axis (str): Up axis of the locator (eg. '+y').
    """
    basename = points[0].split('.')[0]
    positions = [om.MVector(cmds.xform(vtx, q=True, t=True, ws=True)) for vtx in points]

    position = (positions[0] + positions[1]) / 2

    up_position = position + AXIS_STR_TO_MVEC[up_axis]
    matrix = math.get_translation_matrix(position)
    aim = positions[1] - position
    if len(positions) == 2 and aim.length() > 1e-6 and (aim.normal() ^ AXIS_STR_TO_MVEC[up_axis]).length() > 1e-3:
        matrix = math.get_aim_matrix(position, positions[1], up_position, aim_axis=aim_axis, up_axis=up_axis)
    if len(positions) > 2:
        up_position = position + ((positions[2] - position) ^ (positions[1] - position))
        matrix = math.get_aim_matrix(position, positions[2], up_position, aim_axis=aim_axis, up_axis=up_axis)
    
    common.create_node('locator', basename, matrix=matrix)

