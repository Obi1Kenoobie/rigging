"""Skeleton (bind joints) helpers: finding joints by name in any namespace, driving them from the rig and
saving/restoring their local pose.
"""
import maya.cmds as cmds

from rigging.utils.globals import NODES_SUFFIX


POSE_ATTRS = ('translate', 'rotate', 'scale')


def find_joint(name):
    """ Finds a joint by name, in the root or any namespace (eg. upperarm_l matches SK:upperarm_l).

    Raises:
        ValueError: Several joints have that name.

    Returns:
        str | None: Joint long name, None if there is no such joint.
    """
    joints = cmds.ls(name, type='joint', recursive=True, long=True) or []
    if len(joints) > 1:
        raise ValueError('Several joints are named "{}": {}.'.format(name, ', '.join(joints)))
    return joints[0] if joints else None


def constrain(driver, joint):
    """ Drives a joint with parent and scale constraints, offsets maintained.

    Constraints are named after the joint without its namespace (eg. upperarm_l_cns, upperarm_l_scns).

    Returns:
        list[str]: Parent and scale constraint nodes.
    """
    short_name = joint.split('|')[-1].rpartition(':')[2]
    constraints = []
    for command, constraint_type in ((cmds.parentConstraint, 'parentConstraint'), (cmds.scaleConstraint, 'scaleConstraint')):
        name = '{}_{}'.format(short_name, NODES_SUFFIX[constraint_type])
        constraints.append(command(driver, joint, name=name, maintainOffset=True)[0])
    return constraints


def get_local_pose(joint):
    """ list[float]: Joint local translate, rotate and scale values. """
    values = []
    for attr in POSE_ATTRS:
        values.extend(cmds.getAttr('{}.{}'.format(joint, attr))[0])
    return values


def set_local_pose(joint, values):
    """ Sets the joint local translate, rotate and scale values (see get_local_pose()), skipping locked or
    connected channels. """
    for i, attr in enumerate(POSE_ATTRS):
        for j, axis in enumerate('XYZ'):
            plug = '{}.{}{}'.format(joint, attr, axis)
            if cmds.getAttr(plug, settable=True):
                cmds.setAttr(plug, values[i * 3 + j])
