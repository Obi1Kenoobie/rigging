import maya.api.OpenMaya as om
import maya.api.OpenMayaAnim as oma
import maya.cmds as cmds

from rigging.utils.common import get_shape


def get_mselectionlist(dag_node):
    """Returns an MSelectionList containing dag_node.

    Args:
        dag_node (str): Node (or plug) name.

    Returns:
        om.MSelectionList: Selection list with dag_node as its only item.
    """
    msel_list = om.MSelectionList()
    msel_list.add(dag_node)
    return msel_list
    

def get_dagpath(dag_node):
    """Returns the MDagPath of dag_node.

    Args:
        dag_node (str): DAG node name.

    Returns:
        om.MDagPath: Dag path of dag_node.
    """
    msel_list = get_mselectionlist(dag_node)
    return msel_list.getDagPath(0)
    

def get_mobj(dag_node):
    """Returns the MObject of dag_node.

    Args:
        dag_node (str): Node name (DAG or DG).

    Returns:
        om.MObject: Dependency node of dag_node.
    """
    msel_list = get_mselectionlist(dag_node)
    return msel_list.getDependNode(0)


def get_mplug(dag_node):
    """Returns the MPlug of an attribute.

    Args:
        dag_node (str): Plug name, eg. 'node.attribute'.

    Returns:
        om.MPlug: Plug of the given attribute.
    """
    msel_list = get_mselectionlist(dag_node)
    return msel_list.getPlug(0)


def get_mfn_nurbsCurve(dag_node):
    """Returns an MFnNurbsCurve for a curve, using its first shape when given the transform.

    Args:
        dag_node (str): NurbsCurve shape or its transform.

    Returns:
        om.MFnNurbsCurve: Function set attached to the curve shape.
    """
    if cmds.objectType(dag_node, isType='transform'):
        dag_node = get_shape(dag_node)
    mdagpath = get_dagpath(dag_node)
    return om.MFnNurbsCurve(mdagpath)


def get_mfn_mesh(dag_node):
    """Returns an MFnMesh for a mesh, using its first shape when given the transform.

    Args:
        dag_node (str): Mesh shape or its transform.

    Returns:
        om.MFnMesh: Function set attached to the mesh shape.
    """
    if cmds.objectType(dag_node, isType='transform'):
        dag_node = get_shape(dag_node)
    mdagpath = get_dagpath(dag_node)
    return om.MFnMesh(mdagpath)


def get_mfn_skinCluster(dag_node):
    """Returns an MFnSkinCluster for a skinCluster node.

    Args:
        dag_node (str): SkinCluster node name.

    Returns:
        oma.MFnSkinCluster: Function set attached to the skinCluster.
    """
    mdagpath = get_mobj(dag_node)
    return oma.MFnSkinCluster(mdagpath)


def mpoint_to_list(mpoint):
    """Converts a point to a list of its x, y, z values.

    Args:
        mpoint (om.MPoint): Point to convert (any object with x, y, z works).

    Returns:
        list[float]: [x, y, z].
    """
    return [mpoint.x, mpoint.y, mpoint.z]