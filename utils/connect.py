import maya.cmds as cmds

from rigging.utils import common, math
from rigging.utils.globals import AXIS_STR_TO_VEC, AXIS_PREV, NODES_SUFFIX
from rigging.utils.name import Name
from rigging.utils.attribute import set_attribute_dict



def connect(source, destination, attr='srt', axis='xyz', store=False):
    """Directly connects transform channels of source to destination (forced).

    Args:
        source (str): Source transform.
        destination (str): Destination transform.
        attr (str): Channels to connect, any of 's', 'r', 't'.
        axis (str): Axes to connect, any of 'x', 'y', 'z'.
        store (bool): Unused, kept for a consistent signature.
    """
    for at in attr:
        for ax in axis:
            cmds.connectAttr(source + '.{}{}'.format(at, ax), destination + '.{}{}'.format(at, ax), f=True)


def connect_rotateorder(source, destination, store=False):
    """Connects rotateOrder of source to destination (forced).

    Args:
        source (str): Source transform.
        destination (str): Destination transform.
        store (bool): Unused, kept for a consistent signature.
    """
    cmds.connectAttr(source + '.rotateOrder', destination + '.rotateOrder', f=True)


def connect_visibility(source_attr, destination, store=False):
    """Connects source_attr to the visibility of destination (forced).

    Args:
        source_attr (str): Source plug, eg. 'node.attribute'.
        destination (str): Node whose visibility is driven.
        store (bool): Unused, kept for a consistent signature.
    """
    cmds.connectAttr(source_attr, destination + '.v', f=True)


def matrix_constraint(driver, driven, snap=False, attr='srt', store=False):
    """Constrains driven to driver with multMatrix/decomposeMatrix nodes.

    driver worldMatrix is multiplied by driven parentInverseMatrix and decomposed into driven channels,
    using the driven rotate order. For joints the jointOrient is removed from the rotation.

    Args:
        driver (str): Driver transform.
        driven (str): Driven transform or joint.
        snap (bool): If False the current offset between driver and driven is kept, else driven snaps to driver.
        attr (str): Channels to drive, any of 's', 'r', 't'.
        store (bool): If True stores the connection dictionary (conn_dict) on the driver so it can be rebuilt
            with rebuild_connection (see rig.replace_temporary_inputs).
    """
    # dictionary used to store connection information
    conn_dict = {'type' : 'matrix_constraint',
                 'attributes' : [driver, driven, snap, attr, store],
                 'nodes' : []}

    mult = common.create_node('multMatrix', driver, add_to_tags=['cnst'])
    decomp = common.create_node('decomposeMatrix', driver, add_to_tags=['cnst'])
    conn_dict['nodes'] = [mult, decomp]
    
    
    attrs = {'t': 'outputTranslate',
             'r': 'outputRotate',
             's': 'outputScale'}

    driver_matrix = math.get_matrix(driver)
    driven_matrix = math.get_matrix(driven)

    if not snap:
        offset_matrix = math.offset_matrix(driver_matrix, driven_matrix)
        cmds.setAttr(mult + '.matrixIn[0]', offset_matrix, type='matrix')
        cmds.connectAttr(driver + '.worldMatrix[0]', mult + '.matrixIn[1]')
        cmds.connectAttr(driven + '.parentInverseMatrix[0]', mult + '.matrixIn[2]')
    else:
        cmds.connectAttr(driver + '.worldMatrix[0]', mult + '.matrixIn[0]')
        cmds.connectAttr(driven + '.parentInverseMatrix[0]', mult + '.matrixIn[1]')

    cmds.connectAttr(mult + '.matrixSum', decomp + '.inputMatrix')

    # rotation gets its own decompose when the driven is a joint, removing the jointOrient
    # (joint local rotation = rotate * jointOrient) so the joint doesn't get it twice
    rot_decomp = decomp
    if 'r' in attr and cmds.objectType(driven, isType='joint'):
        jo_mult = common.create_node('multMatrix', driver, add_to_tags=['jo', 'cnst'])
        rot_decomp = common.create_node('decomposeMatrix', driver, add_to_tags=['jo', 'cnst'])
        conn_dict['nodes'].extend([jo_mult, rot_decomp])

        joint_orient = cmds.getAttr(driven + '.jointOrient')[0]
        cmds.connectAttr(mult + '.matrixSum', jo_mult + '.matrixIn[0]')
        cmds.setAttr(jo_mult + '.matrixIn[1]', math.create_matrix(rotation=joint_orient).inverse(), type='matrix')
        cmds.connectAttr(jo_mult + '.matrixSum', rot_decomp + '.inputMatrix')

    # decomposing rotation in the driven rotate order
    cmds.connectAttr(driven + '.rotateOrder', rot_decomp + '.inputRotateOrder')

    for at in attr:
        source = rot_decomp if at == 'r' else decomp
        cmds.connectAttr(source + '.{}'.format(attrs[at]), driven + '.{}'.format(at))

    if store:
        set_attribute_dict(conn_dict['attributes'][0], 
                           '{}_{}_to_{}_{}_cnst'.format(conn_dict['type'], 
                                                        conn_dict['attributes'][0], 
                                                        conn_dict['attributes'][1], 
                                                        attr), 
                           conn_dict)


def aim_matrix_constraint(aim_obj, dag_node, up_obj=None, aim='+x', up='+y', skip_rotate='', use_up_obj=False, snap=True, store=False):
    """Aims the rotation of dag_node at aim_obj with an aimMatrix node.

    Only rotation is driven (decomposed through multMatrix/decomposeMatrix into dag_node parent space).

    Args:
        aim_obj (str): Aim target, the driver.
        dag_node (str): Driven transform.
        up_obj (str | None): Up object, used only with use_up_obj.
        aim (str): Aim axis of dag_node, eg. '+x' (globals.AXIS_STR_TO_VEC key).
        up (str): Up axis of dag_node, eg. '+y'.
        skip_rotate (str): Rotate axes not to connect, eg. 'xz'.
        use_up_obj (bool): If True up aims at up_obj, otherwise the up axis is aligned to the fixed vector
            globals.AXIS_PREV[up] (secondary align mode).
        snap (bool): If False the current offset is kept, else dag_node snaps to the aim result.
        store (bool): If True stores the connection dictionary (conn_dict) on aim_obj so it can be rebuilt
            with rebuild_connection (see rig.replace_temporary_inputs).

    Returns:
        str: aimMatrix node.
    """
    # dictionary used to store connection information.
    # attributes follow the function signature and the driver (aim_obj) comes first,
    # as replace_temporary_inputs expects the dictionary on the driver and swaps attributes[0]
    conn_dict = {'type' : 'aim_matrix_constraint',
                 'attributes' : [aim_obj, dag_node, up_obj, aim, up, skip_rotate, use_up_obj, snap, store],
                 'nodes' : []}
    aim_vec = AXIS_STR_TO_VEC[aim]
    up_vec = AXIS_STR_TO_VEC[up]
    aim_node = common.create_node('aimMatrix', aim_obj, add_to_tags=['aim', 'cnst'])
    decomp = common.create_node('decomposeMatrix', aim_obj, add_to_tags=['aim', 'cnst'])
    mult = common.create_node('multMatrix', aim_obj, add_to_tags=['aim', 'cnst'])
    conn_dict['nodes'] = [aim_node, decomp, mult]
    
    skip = [i for i in skip_rotate]
    
    cmds.setAttr(aim_node + '.secondaryMode', 1)
    
    for axis in ['x', 'y', 'z']:
        if not axis in skip:
            cmds.connectAttr(decomp + '.outputRotate{}'.format(axis.upper()), dag_node + '.r{}'.format(axis))

    cmds.connectAttr(dag_node + '.parentMatrix', aim_node + '.inputMatrix')
    cmds.connectAttr(aim_obj + '.worldMatrix[0]', aim_node + '.primaryTargetMatrix')
    cmds.setAttr(aim_node + '.primaryInputAxis', *aim_vec, type='double3')
    cmds.setAttr(aim_node + '.secondaryInputAxis', *up_vec, type='double3')
    cmds.setAttr(aim_node + '.primaryTargetVector', *aim_vec, type='double3')
    cmds.setAttr(aim_node + '.secondaryTargetVector', *up_vec, type='double3')
    if use_up_obj and up_obj:
        cmds.connectAttr(up_obj + '.worldMatrix[0]', aim_node + '.secondaryTargetMatrix')
    else:
        cmds.setAttr(aim_node + '.secondaryTargetVector', *AXIS_STR_TO_VEC[AXIS_PREV[up]], type='double3')
        cmds.setAttr(aim_node + '.secondaryMode', 2)

    if not snap:
        aim_matrix = math.to_mmatrix(cmds.getAttr(aim_node + '.outputMatrix'))
        offset_matrix = math.offset_matrix(aim_matrix, math.get_matrix(dag_node))
        cmds.setAttr(mult + '.matrixIn[0]', offset_matrix, type='matrix')
        cmds.connectAttr(aim_node + '.outputMatrix', mult + '.matrixIn[1]')
        cmds.connectAttr(dag_node + '.parentInverseMatrix[0]', mult + '.matrixIn[2]')
    else:
        cmds.connectAttr(aim_node + '.outputMatrix', mult + '.matrixIn[0]')
        cmds.connectAttr(dag_node + '.parentInverseMatrix[0]', mult + '.matrixIn[1]')

    cmds.connectAttr(mult + '.matrixSum', decomp + '.inputMatrix')
    if store:
        set_attribute_dict(conn_dict['attributes'][0],
                           '{}_{}_to_{}_cnst'.format(conn_dict['type'],
                                                     conn_dict['attributes'][0],
                                                     conn_dict['attributes'][1]),
                           conn_dict)
    
    return aim_node

def sdk(driver_attr, driver_values, driven_attr, driven_values, interpolation='linear', store=False):
    """Creates set driven keys, one per driver/driven value pair.

    Nothing is created if the value lists are empty or of different length.

    Args:
        driver_attr (str): Driver plug, eg. 'node.attribute'.
        driver_values (list[float]): Driver values.
        driven_attr (str): Driven plug.
        driven_values (list[float]): Driven values, matching driver_values.
        interpolation (str): In and out tangent type, eg. 'linear', 'spline'.
        store (bool): Unused, kept for a consistent signature.
    """
    if driver_values and driven_values and len(driver_values) == len(driven_values):
        for i in range(len(driven_values)):
            cmds.setDrivenKeyframe(driven_attr,
                                   cd=driver_attr,
                                   dv=driver_values[i],
                                   v=driven_values[i],
                                   itt=interpolation,
                                   ott=interpolation)


def connect_decompose(driver_matrix, driven, attr='srt', axis='xyz', store=False, **kwargs):
    """Decomposes a matrix plug into the channels of driven.

    Args:
        driver_matrix (str): Matrix plug, eg. 'node.worldMatrix[0]'.
        driven (str): Driven transform, also used to name the decomposeMatrix.
        attr (str): Channels to connect, any of 's', 'r', 't'.
        axis (str): Axes to connect, any of 'x', 'y', 'z'.
        store (bool): Unused, kept for a consistent signature.
        **kwargs: Passed to common.create_node, eg. add_to_tags.

    Returns:
        str: decomposeMatrix node.
    """
    decompose_node = common.create_node('decomposeMatrix', name=driven, **kwargs)
    cmds.connectAttr(driver_matrix, '{}.inputMatrix'.format(decompose_node))
    output_attr_dict = {'s' : 'outputScale',
                        'r' : 'outputRotate',
                        't' : 'outputTranslate'}
    for at in attr:
        for ax in axis:
            cmds.connectAttr('{}.{}{}'.format(decompose_node, output_attr_dict[at], ax.upper()),
                             '{}.{}{}'.format(driven, at, ax))

    return decompose_node


def constraint(driver, driven, snap=False, skip_translate='', skip_rotate='', skip_scale='', aim_vector=[1.0, 0.0, 0.0], 
               up_vector=[0.0, 1.0, 0.0], world_up_object=None, world_up_type='', world_up_vector=[0.0, 1.0, 0.0], type='parentConstraint', store=False):
    """Creates a Maya constraint of the given type, named after driven.

    Args:
        driver (str): Driver node.
        driven (str): Driven node.
        snap (bool): If False the offset is maintained (maintainOffset), not used by poleVectorConstraint.
        skip_translate (str): Translate axes to skip, eg. 'xz' (parent and point constraints).
        skip_rotate (str): Rotate axes to skip (parent, orient and aim constraints).
        skip_scale (str): Scale axes to skip (scale constraint).
        aim_vector (list[float]): Aim vector (aim constraint).
        up_vector (list[float]): Up vector (aim constraint).
        world_up_object (str | None): World up object (aim constraint).
        world_up_type (str): World up type (aim constraint), Maya's default ('vector') when empty.
        world_up_vector (list[float]): World up vector (aim constraint).
        type (str): One of 'parentConstraint', 'orientConstraint', 'pointConstraint', 'scaleConstraint',
            'poleVectorConstraint', 'aimConstraint'.
        store (bool): If True stores the connection dictionary (conn_dict) on the driver so it can be rebuilt
            with rebuild_connection (see rig.replace_temporary_inputs).

    Returns:
        str: Constraint node.
    """
    # dictionary used to store connection information
    conn_dict = {'type' : 'constraint',
                 'attributes' : [driver, driven, snap, skip_translate, skip_rotate, skip_scale, aim_vector,
                                 up_vector, world_up_object, world_up_type, world_up_vector, type, store],
                 'nodes' : []}
    name = Name(driven, add_to_suffix=NODES_SUFFIX[type]).name
    constraint_node = None
    if type == 'parentConstraint':
        constraint_node = cmds.parentConstraint(driver,
                                               driven,
                                               name=name,
                                               maintainOffset=not snap,
                                               skipTranslate=list(skip_translate),
                                               skipRotate=list(skip_rotate))

    if type == 'orientConstraint':
        constraint_node = cmds.orientConstraint(driver,
                                               driven,
                                               name=name,
                                               maintainOffset=not snap,
                                               skip=list(skip_rotate))

    if type == 'pointConstraint':
        constraint_node = cmds.pointConstraint(driver,
                                               driven,
                                               name=name,
                                               maintainOffset=not snap,
                                               skip=list(skip_translate))

    if type == 'scaleConstraint':
        constraint_node = cmds.scaleConstraint(driver,
                                                driven,
                                                name=name,
                                                maintainOffset=not snap,
                                                skip=list(skip_scale))

    if type == 'poleVectorConstraint':
        constraint_node = cmds.poleVectorConstraint(driver,
                                                    driven,
                                                    name=name)

    if type == 'aimConstraint':
       # world up type and object only when given, Maya refuses an empty type
       world_up = {'worldUpType': world_up_type or 'vector'}
       if world_up_object:
           world_up['worldUpObject'] = world_up_object
       constraint_node = cmds.aimConstraint(driver, 
                                            driven , 
                                            aimVector=aim_vector, 
                                            maintainOffset=not snap, 
                                            name=name, 
                                            skip=list(skip_rotate), 
                                            upVector=up_vector, 
                                            worldUpVector=world_up_vector,
                                            **world_up)

    conn_dict['nodes'] = [constraint_node[0]]
    if store:
        attr = ''
        if skip_translate:
            attr += '{}_'.format(skip_translate)
        if skip_rotate:
            attr += '{}_'.format(skip_rotate)
        if skip_scale:
            attr += '{}_'.format(skip_scale)
        set_attribute_dict(conn_dict['attributes'][0], 
                           '{}_{}_to_{}_{}_cnst'.format(type, 
                                                        conn_dict['attributes'][0], 
                                                        conn_dict['attributes'][1], 
                                                        attr), 
                           conn_dict)

    return constraint_node[0]


def rebuild_connection(conn_dict, isStorable=True):
    """Deletes the nodes of a stored connection and recreates it from its stored arguments.

    Used by rig.replace_temporary_inputs, which swaps conn_dict['attributes'][0] for the real driver first.
    Handles 'matrix_constraint', 'aim_matrix_constraint' (including the legacy 8 argument layout) and
    'constraint' types.

    Args:
        conn_dict (dict): Connection dictionary stored by a connect function with store=True.
        isStorable (bool): Passed as store to the rebuilt connection.

    Returns:
        str | None: Return value of the rebuilding function (None for matrix_constraint or unknown types).
    """
    # deleting old nodes
    for node in conn_dict['nodes']:
        if cmds.objExists(node):
            cmds.delete(node)

    if conn_dict['type'] == 'matrix_constraint':
        return matrix_constraint(conn_dict['attributes'][0], 
                                 conn_dict['attributes'][1], 
                                 conn_dict['attributes'][2], 
                                 conn_dict['attributes'][3], 
                                 isStorable)

    if conn_dict['type'] == 'aim_matrix_constraint':
        attrs = conn_dict['attributes']
        if len(attrs) == 8:
            # legacy layout: [dag_node, aim_obj, up_obj, aim, up, use_up_obj, snap, store] (no skip_rotate)
            attrs = [attrs[1], attrs[0], attrs[2], attrs[3], attrs[4], '', attrs[5], attrs[6], attrs[7]]
        return aim_matrix_constraint(attrs[0],
                                     attrs[1],
                                     up_obj=attrs[2],
                                     aim=attrs[3],
                                     up=attrs[4],
                                     skip_rotate=attrs[5],
                                     use_up_obj=attrs[6],
                                     snap=attrs[7],
                                     store=isStorable)
    if conn_dict['type'] == 'constraint':
        return constraint(conn_dict['attributes'][0], 
                          conn_dict['attributes'][1], 
                          conn_dict['attributes'][2], 
                          conn_dict['attributes'][3], 
                          conn_dict['attributes'][4], 
                          conn_dict['attributes'][5], 
                          conn_dict['attributes'][6],
                          conn_dict['attributes'][7], 
                          conn_dict['attributes'][8], 
                          conn_dict['attributes'][9], 
                          conn_dict['attributes'][10], 
                          conn_dict['attributes'][11],  
                          isStorable)