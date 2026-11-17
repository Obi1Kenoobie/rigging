import maya.cmds as cmds

from rigging.utils import attribute, connect
from rigging.utils.math import get_matrix
from rigging.utils.common import get_parent, create_node


def add_space(dag_node, space_drivers=[], space_names=[], attr_obj=None, split_channels=False, store=False, orient_only=False):
    """Adds blended spaces to dag_node, one weight attribute per space on attr_obj.

    Args:
        dag_node (str): Transform driven by the spaces (usually a control spc group).
        space_drivers (list[str]): Nodes driving each space.
        space_names (list[str]): Space names, used as attribute names.
        attr_obj (str | None): Node holding the space attributes, defaults to dag_node.
        split_channels (bool): If True translate and rotate get separate space attributes.
        store (bool): If True stores the space data on dag_node for rebuilding.
        orient_only (bool): If True spaces drive rotation only, translation keeps following the parent.
            Takes precedence over split_channels.
    """
    if not attr_obj:
        attr_obj = dag_node

    space_drivers = list(space_drivers)

    space_names = list(space_names)
    if orient_only:
        split_channels = False
    # dictionary used to store space information, created per call so nodes don't accumulate across calls
    conn_dict = {'type' : 'space',
                 'attributes' : [dag_node, space_drivers, space_names, attr_obj, split_channels, store, orient_only],
                 'nodes' : []}
    
    if not len(space_drivers) == len(space_names):
        return cmds.warning('You need to provide the same number of space drivers and space names')

    matrix = get_matrix(dag_node)
    parent = get_parent(dag_node)
    
    decomp_nodes = []
    blends = []
    if split_channels:
        blends.append(create_node('blendMatrix', dag_node, add_to_tags=['space', 'translate']))
        blends.append(create_node('blendMatrix', dag_node, add_to_tags=['space', 'rotate']))

        decomp_nodes.append(create_node('decomposeMatrix', dag_node, add_to_tags=['space', 'translate']))
        decomp_nodes.append(create_node('decomposeMatrix', dag_node, add_to_tags=['space', 'rotate']))
        
        cmds.connectAttr(blends[0] + '.outputMatrix', decomp_nodes[0] + '.inputMatrix')
        cmds.connectAttr(blends[1] + '.outputMatrix', decomp_nodes[1] + '.inputMatrix')
        cmds.connectAttr(decomp_nodes[0] + '.outputTranslate', dag_node + '.translate')
        cmds.connectAttr(decomp_nodes[1] + '.outputRotate', dag_node + '.rotate')
    else:
        blends.append(create_node('blendMatrix', dag_node, add_to_tags='space'))
        decomp_nodes.append(create_node('decomposeMatrix', dag_node, add_to_tags='space'))

        cmds.connectAttr(blends[0] + '.outputMatrix', decomp_nodes[0] + '.inputMatrix')
        if not orient_only:
            cmds.connectAttr(decomp_nodes[0] + '.outputTranslate', dag_node + '.translate')
        cmds.connectAttr(decomp_nodes[0] + '.outputRotate', dag_node + '.rotate')

    conn_dict['nodes'].extend(decomp_nodes)
    conn_dict['nodes'].extend(blends)

    attribute.add_header_attribute(attr_obj, 'SPACES')
    for i, space in enumerate(space_names):
        space_transform = create_node('transform', dag_node, parent=parent, matrix=matrix, add_to_tags=space, suffix='SPACE')
        conn_dict['nodes'].append(space_transform)
        # drivers built later are temporary inputs (*_tmpinp): the constraint is stored on them so
        # replace_temporary_inputs() rebuilds it with the real driver, otherwise the space loses its driver
        connect.matrix_constraint(space_drivers[i], space_transform, attr='rt',
                                  store=space_drivers[i].endswith('_tmpinp'))
        if split_channels:
            t_attr = attribute.add_blend_attribute(attr_obj, space + '_translate')
            r_attr = attribute.add_blend_attribute(attr_obj, space + '_rotate')
            cmds.connectAttr(attr_obj + '.{}'.format(t_attr), blends[0] + '.target[{}].weight'.format(i))
            cmds.connectAttr(attr_obj + '.{}'.format(r_attr), blends[1] + '.target[{}].weight'.format(i))
            cmds.connectAttr(space_transform + '.matrix', blends[0] + '.target[{}].targetMatrix'.format(i))
            cmds.connectAttr(space_transform + '.matrix', blends[1] + '.target[{}].targetMatrix'.format(i))
        else:
            attr = attribute.add_blend_attribute(attr_obj, space)
            cmds.connectAttr(attr_obj + '.{}'.format(attr), blends[0] + '.target[{}].weight'.format(i))
            cmds.connectAttr(space_transform + '.matrix', blends[0] + '.target[{}].targetMatrix'.format(i))
    
    if store:
        attribute.set_attribute_dict(dag_node, 'space_dict', conn_dict)


def rebuild_space(conn_dict, isStorable=True):
    """Deletes the stored space nodes and rebuilds the space with add_space from the stored attributes.

    Args:
        conn_dict (dict): Space data stored by add_space ('nodes' and 'attributes').
        isStorable (bool): Passed as add_space store, the stored store value is ignored.
    """
    cmds.delete(conn_dict['nodes'])

    attrs = conn_dict['attributes']
    add_space(attrs[0],
              attrs[1],
              attrs[2],
              attrs[3],
              attrs[4],
              isStorable,
              # orient_only was added later, older stored data doesn't have it
              orient_only=attrs[6] if len(attrs) > 6 else False)
