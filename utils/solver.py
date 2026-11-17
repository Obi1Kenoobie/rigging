import maya.cmds as cmds
import re

import rigging.utils.globals as globals
from rigging.utils.connect import constraint
from rigging.utils.name import Name



def ik(name, start_joint, end_effector, parent=None, syntax_list=None, add_to_suffix=None, add_to_tags=None, suffix=None, solver='ikSCsolver', pole_vector=None, **kwargs):
    """Creates an ikHandle from start_joint to end_effector and renames handle and effector.

    Args:
        name (str): Base name for the handle and effector.
        start_joint (str): Start joint of the chain.
        end_effector (str): End joint of the chain.
        parent (str | None): Parent for the ikHandle.
        syntax_list (list[str] | None): Name elements used to build the names.
        add_to_suffix (str | None): Additional suffix.
        add_to_tags (str | None): Additional tags.
        suffix (str | None): Suffix override, defaults to the node type suffix from globals.NODES_SUFFIX.
        solver (str): IK solver type.
        pole_vector (str | None): Pole vector node, constrained only when solver is 'ikRPsolver'.
        **kwargs: Extra flags passed to cmds.ikHandle.

    Returns:
        list[str]: ikHandle and effector.
    """
    handle_name = _generate_suffix(name, syntax_list, add_to_tags, suffix, 'ikHandle', add_to_suffix)
    effector_name = _generate_suffix(name, syntax_list, add_to_tags, suffix, 'ikEffector', add_to_suffix)

    ik_list = cmds.ikHandle(name=handle_name, startJoint=start_joint, endEffector=end_effector, solver=solver, **kwargs)

    ik_handle = ik_list[0]
    ik_effector = cmds.rename(ik_list[1], effector_name)

    if parent:
        cmds.parent(ik_handle, parent, absolute=True)

    if solver == 'ikRPsolver' and pole_vector:
        constraint(pole_vector, ik_handle, type='poleVectorConstraint')

    return [ik_handle, ik_effector]



def _generate_suffix(name, syntax_list, add_to_tags, suffix, node_type, add_to_suffix):
    """returns name and shape-suffix as list

    Args:
        name (str): name of a node
        add_to_tags (str|None): additional tags
        suffix (str|None): suffix
        node_type (str): node_type of node
        add_to_suffix (str|None): additional suffix

    Returns:
       str: name
    """
    
    if not suffix:
        suffix=globals.NODES_SUFFIX[node_type]
    namer = Name(name, add_to_tags=add_to_tags, add_to_suffix=add_to_suffix, suffix=suffix)
    name = namer.create_name(syntax_list=syntax_list)
    return name
