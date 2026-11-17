import maya.cmds as cmds

from rigging.utils.name import Name
from rigging.utils.common import create_node
from rigging.utils.connect import connect_decompose
from rigging.utils.attribute import add_attribute
from rigging.parts.base import BaseChain


class IKFK(object):
    """Builds two driver chains and a driven chain blending between them with blendMatrix nodes.

    Each driven obj gets its local matrix blended from driverA (at 0) to driverB (at 1). Exposes driverA,
    driverB and driven (BaseChain objects, no zero groups), blend_nodes and, with attr_obj, blend_attribute.

    Args:
        name (str): Base name of the chains.
        matrices (list[om.MMatrix]): One matrix per chain element.
        attr_obj (str | None): Node holding the blend attribute (created if missing), connected to the
            blendMatrix envelopes.
        blend_attr (str): Blend attribute name.
        parent (str | None): Parent of the three chains.
        driverA_tags (str): Tags of the driverA chain names (FK by default).
        driverB_tags (str): Tags of the driverB chain names (IK by default).
        driven_tags (str): Tags of the driven chain and blend node names.
    """
    def __init__(self,
                 name,
                 matrices,
                 attr_obj=None,
                 blend_attr='blend',
                 parent=None,
                 driverA_tags='driver_fk',
                 driverB_tags='driver_ik',
                 driven_tags='result_ikfk'):
        
        driverA_name = Name(name).create_name(add_to_tags=driverA_tags)
        self.driverA = BaseChain(driverA_name,
                                 matrices,
                                 zero=False,
                                 parent=parent)
        
        driverB_name = Name(name).create_name(add_to_tags=driverB_tags)
        self.driverB = BaseChain(driverB_name,
                                 matrices,
                                 zero=False,
                                 parent=parent)
        
        driven_name = Name(name).create_name(add_to_tags=driven_tags)
        self.driven = BaseChain(driven_name,
                                matrices,
                                zero=False,
                                parent=parent)

        self.blend_nodes=[]
        for i, driven in enumerate(self.driven.objs):
            blend_node = create_node('blendMatrix', name=driven, add_to_tags=driven_tags)
            self.blend_nodes.append(blend_node)
            driverA = self.driverA.objs[i]
            driverB = self.driverB.objs[i]

            cmds.connectAttr('{}.matrix'.format(driverA), '{}.inputMatrix'.format(blend_node))
            cmds.connectAttr('{}.matrix'.format(driverB), '{}.target[0].targetMatrix'.format(blend_node))

            connect_decompose('{}.outputMatrix'.format(blend_node), driven)

        if attr_obj:
            self.blend_attribute = '{}.{}'.format(attr_obj, blend_attr)
            if not cmds.attributeQuery(blend_attr, node=attr_obj, exists=True):
                add_attribute(attr_obj, blend_attr, max=1.0, min=0.0)
            for blend_node in self.blend_nodes:
                cmds.connectAttr(self.blend_attribute, '{}.envelope'.format(blend_node))