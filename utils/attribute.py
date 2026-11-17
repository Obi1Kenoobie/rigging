import logging

import maya.cmds as cmds

from rigging.utils.common import create_node


logger = logging.getLogger(__name__)


def move_attributes(holder, node, attrs):
    """ Moves the animator facing attributes of holder to node: node gets the same attributes (range, default,
    current value) driving the holder ones, which are hidden. Attributes holder doesn't have are skipped,
    node attributes are never replaced. Used to put a module attributes on another module control (eg. the limb
    IK stretch attributes on the foot IK control, see the modules 'ik_attr_obj' argument).

    Proxy attributes aren't used, they share the keyable/channel box state of the attribute they point to. Proxies
    of the holder attributes on other nodes keep their own state: hide them separately (their attribute is driven).

    Args:
        holder (str): Node holding the attributes (real attributes, not proxies).
        node (str): Node receiving the attributes.
        attrs (list[str]): Attributes to move.

    Returns:
        list[str]: Moved attributes.
    """
    if not cmds.objExists(node):
        logger.warning('%s does not exist, the attributes stay on %s.', node, holder)
        return []
    moved = []
    for attr in attrs:
        if not cmds.attributeQuery(attr, node=holder, exists=True):
            continue
        if cmds.attributeQuery(attr, node=node, exists=True):
            logger.warning('%s already has a "%s" attribute, it stays on %s.', node, attr, holder)
            continue
        holder_plug = '{}.{}'.format(holder, attr)
        limits = {}
        if cmds.attributeQuery(attr, node=holder, minExists=True):
            limits['min'] = cmds.attributeQuery(attr, node=holder, minimum=True)[0]
        if cmds.attributeQuery(attr, node=holder, maxExists=True):
            limits['max'] = cmds.attributeQuery(attr, node=holder, maximum=True)[0]
        add_attribute(node, attr, dv=cmds.addAttr(holder_plug, query=True, defaultValue=True), **limits)
        cmds.setAttr('{}.{}'.format(node, attr), cmds.getAttr(holder_plug))
        cmds.connectAttr('{}.{}'.format(node, attr), holder_plug)
        cmds.setAttr(holder_plug, keyable=False, channelBox=False)
        moved.append(attr)
    return moved


def add_attribute(dag_node, attribute_name, attr_type='float', keyable=True, channel_box=True, lock=False, reverse=False, **kwargs):
    """Adds an attribute to dag_node and sets its lock, channel box and keyable state.

    If the attribute already exists a warning is printed and only the state flags are applied.

    Args:
        dag_node (str): Node to add the attribute to.
        attribute_name (str): Long name of the attribute.
        attr_type (str): Maya attributeType, eg. 'float', 'bool', 'enum'.
        keyable (bool): Keyable state.
        channel_box (bool): Channel box visibility (when not keyable).
        lock (bool): Lock state.
        reverse (bool): If True also adds a hidden '<attribute_name>Reversed' attribute driven by a
            reverse node (1 - value).
        **kwargs: Passed to cmds.addAttr, eg. min, max, defaultValue.

    Returns:
        str: attribute_name.
    """
    if cmds.attributeQuery(attribute_name, node=dag_node, exists=True):
        cmds.warning('{} already an attribute of {}.'.format(attribute_name, dag_node))
    else:
        cmds.addAttr(dag_node, longName=attribute_name, attributeType=attr_type, **kwargs)
    cmds.setAttr('{}.{}'.format(dag_node, attribute_name), lock=lock, channelBox=channel_box)
    cmds.setAttr('{}.{}'.format(dag_node, attribute_name), channelBox=channel_box)
    cmds.setAttr('{}.{}'.format(dag_node, attribute_name), keyable=keyable)
    if reverse:
        rev_node = create_node('reverse', dag_node, add_to_tags='attr')
        cmds.addAttr(dag_node, longName=attribute_name + 'Reversed', attributeType=attr_type, **kwargs)
        cmds.setAttr('{}.{}'.format(dag_node, attribute_name + 'Reversed'), channelBox=False)
        cmds.connectAttr('{}.{}'.format(dag_node, attribute_name), '{}.inputX'.format(rev_node))
        cmds.connectAttr('{}.outputX'.format(rev_node), '{}.{}'.format(dag_node, attribute_name + 'Reversed'))
    return attribute_name


def add_switch(dag_node, attribute_name, keyable=False, lock=False, default=True, **kwargs):
    """Adds a bool attribute to dag_node.

    Args:
        dag_node (str): Node to add the attribute to.
        attribute_name (str): Long name of the attribute.
        keyable (bool): Keyable state.
        lock (bool): Lock state.
        default (bool): Default value.
        **kwargs: Passed to add_attribute.

    Returns:
        str: attribute_name.
    """
    return add_attribute(dag_node, attribute_name, attr_type='bool', keyable=keyable, lock=lock, defaultValue=default, **kwargs)


def add_blend_attribute(dag_node, attribute_name, min=0.0, max=1.0, default=0.0, keyable=True, lock=False, **kwargs):
    """Adds a float attribute with min/max limits to dag_node, eg. a 0-1 blend.

    Args:
        dag_node (str): Node to add the attribute to.
        attribute_name (str): Long name of the attribute.
        min (float): Minimum value.
        max (float): Maximum value.
        default (float): Default value.
        keyable (bool): Keyable state.
        lock (bool): Lock state.
        **kwargs: Passed to add_attribute.

    Returns:
        str: attribute_name.
    """
    return add_attribute(dag_node, attribute_name, keyable=keyable, lock=lock, min=min, max=max, defaultValue=default, **kwargs)


def add_enum_attribute(dag_node, attribute_name, enum_names=[], keyable=True, lock=False, **kwargs):
    """Adds an enum attribute to dag_node.

    Args:
        dag_node (str): Node to add the attribute to.
        attribute_name (str): Long name of the attribute.
        enum_names (list[str]): Enum entries, in index order.
        keyable (bool): Keyable state.
        lock (bool): Lock state.
        **kwargs: Passed to add_attribute.
    """
    add_attribute(dag_node, attribute_name, attr_type='enum', keyable=keyable, lock=lock, enumName=':'.join(enum_names), **kwargs)


def add_header_attribute(dag_node, attribute_name, **kwargs):
    """Adds a locked, non-keyable enum attribute used as a channel box section header.

    The nice name is '_' and the only enum entry is attribute_name, so the label shows in the value field.

    Args:
        dag_node (str): Node to add the attribute to.
        attribute_name (str): Long name of the attribute, also the displayed header text.
        **kwargs: Passed to add_attribute.
    """
    add_attribute(dag_node, attribute_name, attr_type='enum', keyable=False, lock=True, niceName='_', enumName='{}:'.format(attribute_name), **kwargs)


def add_proxy_attribute(dag_nodes, attribute_name, attr_type='float', keyable=True, channel_box=True, lock=False, **kwargs):
    """Adds an attribute to the first node and proxy attributes pointing to it on the other nodes.

    Args:
        dag_nodes (list[str]): Nodes to add the attribute to, the first one holds the real attribute.
        attribute_name (str): Long name of the attribute.
        attr_type (str): Maya attributeType.
        keyable (bool): Keyable state.
        channel_box (bool): Channel box visibility (when not keyable).
        lock (bool): Lock state.
        **kwargs: Passed to add_attribute for the real attribute.

    Returns:
        str: attribute_name.
    """
    attr = add_attribute(dag_nodes[0],
                         attribute_name,
                         attr_type=attr_type,
                         keyable=keyable,
                         channel_box=channel_box,
                         lock=lock,
                         **kwargs)
    for dag_node in dag_nodes[1:]:
        cmds.addAttr(dag_node, longName=attr, proxy='{}.{}'.format(dag_nodes[0],attr))

    return attr


def add_string_attribute(dag_node, attribute_name, **kwargs):
    """Adds a string attribute to dag_node if it doesn't exist yet.

    Args:
        dag_node (str): Node to add the attribute to.
        attribute_name (str): Long name of the attribute.
        **kwargs: Passed to cmds.addAttr.

    Returns:
        str: attribute_name.
    """
    if not cmds.attributeQuery(attribute_name, n=dag_node, exists=True):
        cmds.addAttr(dag_node, longName=attribute_name, dataType='string', **kwargs)
    return attribute_name


def lock_srt(dag_node, translate='xyz', rotate='xyz', scale='xyz', hide=True, visibility=False):
    """Locks the given translate, rotate and scale axes of dag_node.

    Args:
        dag_node (str): Node to lock.
        translate (str): Translate axes to lock, eg. 'xyz', '' for none.
        rotate (str): Rotate axes to lock.
        scale (str): Scale axes to lock.
        hide (bool): If True locked channels are also made non-keyable (hidden from the channel box).
        visibility (bool): If True also locks visibility.
    """
    attrs = {'t': translate.lower(),
             'r': rotate.lower(),
             's': scale.lower()}

    for key in attrs:
        for elem in attrs[key]:
            cmds.setAttr('{}.{}{}'.format(dag_node, key, elem), lock=True, keyable=not hide)
    
    if visibility:
        cmds.setAttr('{}.visibility'.format(dag_node), lock=True, keyable=not hide)


def unlock_srt(dag_node, channels='srt', visibility=False):
    """Unlocks and makes keyable all xyz axes of the given channels of dag_node.

    Args:
        dag_node (str): Node to unlock.
        channels (str): Channels to unlock, any of 's', 'r', 't'.
        visibility (bool): If True also unlocks visibility.
    """
    for channel in channels:
        for axis in 'xyz':
            cmds.setAttr('{}.{}{}'.format(dag_node, channel, axis), lock=False, keyable=True)
    if visibility:
        cmds.setAttr('{}.visibility'.format(dag_node), lock=False, keyable=True)


def display_rotate_order(dag_node):
    """Shows rotateOrder in the channel box as a non-keyable attribute.

    Args:
        dag_node (str): Transform node.
    """
    cmds.setAttr(dag_node + '.rotateOrder', channelBox=True, keyable=False)


def lock_hide_visibility(dag_node):
    """Locks visibility and makes it non-keyable (hidden from the channel box).

    Args:
        dag_node (str): DAG node.
    """
    cmds.setAttr('{}.visibility'.format(dag_node), lock=True, keyable=False)


def str_to_dict(string):
    """Converts a str(dict) string back to a dictionary.

    Single quotes are replaced by double quotes and the result is evaluated with eval().

    Args:
        string (str): String representation of a dictionary.

    Returns:
        dict: Evaluated dictionary.
    """
    return eval(string.replace("'", "\""))
    

def set_attribute_dict(dag_node, attribute_name, dictionary, lock=False):
    """Stores a dictionary as a string attribute on dag_node, creating the attribute if needed.

    Args:
        dag_node (str): Node to store the dictionary on.
        attribute_name (str): Name of the string attribute.
        dictionary (dict): Dictionary to store, saved as str(dictionary).
        lock (bool): Lock state of the attribute.
    """
    add_string_attribute(dag_node, attribute_name)
    cmds.setAttr('{}.{}'.format(dag_node, attribute_name), str(dictionary), type='string')
    cmds.setAttr('{}.{}'.format(dag_node, attribute_name), lock=lock)

def get_attribute_dict(dag_node, attribute_name):
    """Reads a dictionary stored with set_attribute_dict.

    Args:
        dag_node (str): Node holding the attribute.
        attribute_name (str): Name of the string attribute.

    Returns:
        dict | None: Stored dictionary, None if the attribute value isn't a string.
    """
    attr_str = cmds.getAttr('{}.{}'.format(dag_node, attribute_name))
    if isinstance(attr_str, str):
        return str_to_dict(attr_str)

