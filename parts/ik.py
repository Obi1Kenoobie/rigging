import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.utils.solver import ik
from rigging.utils.common import create_node
from rigging.utils.attribute import add_attribute
from rigging.parts.base import BaseChain


class IK(BaseChain):
    """Joint chain (rotations frozen) with an IK handle from the first to the last joint.

    Exposes jnts (joint names, same as objs), joints (the Base objects), ik_handle, ik_effector and solver
    on top of the BaseChain attributes.

    Args:
        name (str): Base name, also used for the IK handle and effector.
        matrices (list[om.MMatrix]): One matrix per joint.
        add_to_suffix (str | None): Added to the IK handle and effector suffix.
        add_to_tags (str | list[str] | None): Tags added to the joint, handle and effector names.
        parent (str | None): Parent of the first joint top.
        handle_parent (str | None): Parent of the IK handle.
        pole_vector (str | None): Pole vector constraint driver, used with the 'ikRPsolver' only.
        solver (str): IK solver, eg. 'ikRPsolver' or 'ikSCsolver'.
        joint_display (str): Joint draw style: 'bone', 'multi' or 'none'.
        zero (bool): Creates the zero groups.
        ofs (bool): Creates the offset groups.
        obj (bool): Creates the joints.
        mtx (bool): Creates the mtx nodes.
        suffix (str): Joint name suffix.
        syntax_list (list[str] | None): Naming syntax passed to the namer.
        last (bool): If True the last joint gets the 'end' index.
        keep_rotation (bool): Moves the rotation from each top to its joint (see Base).
        **kwargs: Passed to cmds.ikHandle.
    """
    def __init__(self,
                 name,
                 matrices,
                 add_to_suffix=None,
                 add_to_tags=None,
                 parent=None,
                 handle_parent=None,
                 pole_vector=None,
                 solver='ikRPsolver',
                 joint_display='bone',
                 zero=False,
                 ofs=False,
                 obj=True,
                 mtx=False,
                 suffix='jnt',
                 syntax_list=None,
                 last=False,
                 keep_rotation=False,
                 **kwargs):
        super(IK, self).__init__(name,
                                 matrices,
                                 parent=parent,
                                 zero=zero,
                                 spc=False,
                                 ofs=ofs,
                                 obj=obj,
                                 mtx=mtx,
                                 suffix=suffix,
                                 syntax_list=syntax_list,
                                 add_to_tags=add_to_tags,
                                 obj_type='joint',
                                 joint_display=joint_display,
                                 freeze_joint=True,
                                 last=last,
                                 keep_rotation=keep_rotation)

        # joint names
        self.jnts = self.objs

        # joint base objects
        self.joints = self.bases

        ik_list = ik(name,
                     self.objs[0],
                     self.objs[-1],
                     parent=handle_parent,
                     add_to_suffix=add_to_suffix,
                     add_to_tags=add_to_tags,
                     suffix=None,
                     solver=solver,
                     pole_vector=pole_vector, 
                     **kwargs)

        self.ik_handle = ik_list[0]
        self.ik_effector = ik_list[1]
        self.solver = solver

    def add_stretch(self, attr_obj, stretch_attr='stretch', length_attrs=None):
        """ Stretches the chain when the IK handle goes further than the chain length.

            The distance is measured in the chain start space (rig scale independent), between helper
            transforms following the start joint translate/scale and sitting on the IK handle under its
            parent: reading the joints or the ikHandle node itself would create a cycle with the solver.

            Rotate plane chains reach up to the sum of their segments, single chain (SC) solver chains
            keep their shape, so they reach up to their rest start to end distance.

            Args:
                attr_obj (str): node holding the stretch attributes (created if missing).
                stretch_attr (str): stretch blend attribute (0: off, 1: on).
                length_attrs (list[str|None] | None): one length multiplier attribute per segment
                    (None entries keep the segment length), eg. ['upperLength', 'lowerLength'].

            Returns:
                str: the stretch factor plug (1.0 when not stretching).
        """
        start = self.objs[0]
        children = self.objs[1:]
        length_attrs = list(length_attrs or [])
        length_attrs += [None] * (len(children) - len(length_attrs))

        if not cmds.attributeQuery(stretch_attr, node=attr_obj, exists=True):
            add_attribute(attr_obj, stretch_attr, min=0.0, max=1.0, dv=1.0)
        for attr in length_attrs:
            if attr and not cmds.attributeQuery(attr, node=attr_obj, exists=True):
                add_attribute(attr_obj, attr, min=0.001, dv=1.0)

        # handle position in the chain start space
        base = create_node('transform', start, add_to_tags='stretch', suffix='srt', parent=cmds.listRelatives(start, parent=True)[0])
        cmds.connectAttr(start + '.translate', base + '.translate')
        cmds.connectAttr(start + '.scale', base + '.scale')
        end = create_node('transform', self.objs[-1], add_to_tags=['stretch', 'end'], suffix='srt',
                          parent=cmds.listRelatives(self.ik_handle, parent=True)[0])
        cmds.xform(end, matrix=cmds.xform(self.ik_handle, q=True, matrix=True))
        local_mtx = create_node('multMatrix', start, add_to_tags='stretch')
        cmds.connectAttr(end + '.worldMatrix[0]', local_mtx + '.matrixIn[0]')
        cmds.connectAttr(base + '.worldInverseMatrix[0]', local_mtx + '.matrixIn[1]')
        local_pos = create_node('decomposeMatrix', start, add_to_tags='stretch')
        cmds.connectAttr(local_mtx + '.matrixSum', local_pos + '.inputMatrix')
        distance = create_node('distanceBetween', start, add_to_tags='stretch')
        cmds.connectAttr(local_pos + '.outputTranslate', distance + '.point1')

        # chain reach including the segment length multipliers. SC chains keep their shape: segments
        # are scaled so their sum matches the rest start to end distance
        rest_lengths = [om.MVector(cmds.getAttr(child + '.translate')[0]).length() for child in children]
        reach_scale = 1.0
        if self.solver == 'ikSCsolver':
            # ratio of world lengths, independent from the rig scale at build time
            positions = [om.MVector(cmds.xform(j, q=True, ws=True, t=True)) for j in self.objs]
            world_lengths = [(b - a).length() for a, b in zip(positions[:-1], positions[1:])]
            reach_scale = (positions[-1] - positions[0]).length() / sum(world_lengths)

        chain_length = create_node('plusMinusAverage', start, add_to_tags=['stretch', 'length'])
        segment_lengths = []
        for i, (child, attr, rest) in enumerate(zip(children, length_attrs, rest_lengths)):
            segment = create_node('multDoubleLinear', child, add_to_tags=['stretch', 'length'])
            cmds.setAttr(segment + '.input1', rest * reach_scale)
            if attr:
                cmds.connectAttr('{}.{}'.format(attr_obj, attr), segment + '.input2')
            else:
                cmds.setAttr(segment + '.input2', 1.0)
            cmds.connectAttr(segment + '.output', chain_length + '.input1D[{}]'.format(i))
            segment_lengths.append(segment)

        # stretch factor: max(1, distance / length) blended by the stretch attribute
        ratio = create_node('multiplyDivide', start, add_to_tags=['stretch', 'ratio'])
        cmds.setAttr(ratio + '.operation', 2)
        cmds.connectAttr(distance + '.distance', ratio + '.input1X')
        cmds.connectAttr(chain_length + '.output1D', ratio + '.input2X')
        clamp = create_node('condition', start, add_to_tags=['stretch', 'ratio'])
        cmds.setAttr(clamp + '.operation', 2)
        cmds.setAttr(clamp + '.secondTerm', 1.0)
        cmds.setAttr(clamp + '.colorIfFalseR', 1.0)
        cmds.connectAttr(ratio + '.outputX', clamp + '.firstTerm')
        cmds.connectAttr(ratio + '.outputX', clamp + '.colorIfTrueR')
        factor = create_node('blendTwoAttr', start, add_to_tags=['stretch', 'factor'])
        cmds.setAttr(factor + '.input[0]', 1.0)
        cmds.connectAttr(clamp + '.outColorR', factor + '.input[1]')
        cmds.connectAttr('{}.{}'.format(attr_obj, stretch_attr), factor + '.attributesBlender')

        # child translation = rest translation * segment length multiplier * stretch factor
        for child, attr in zip(children, length_attrs):
            rest = cmds.getAttr(child + '.translate')[0]
            scale = create_node('multDoubleLinear', child, add_to_tags=['stretch', 'scale'])
            cmds.connectAttr(factor + '.output', scale + '.input1')
            if attr:
                cmds.connectAttr('{}.{}'.format(attr_obj, attr), scale + '.input2')
            else:
                cmds.setAttr(scale + '.input2', 1.0)
            translate = create_node('multiplyDivide', child, add_to_tags=['stretch', 'translate'])
            cmds.setAttr(translate + '.input1', *rest, type='double3')
            for axis in 'XYZ':
                cmds.connectAttr(scale + '.output', translate + '.input2' + axis)
            cmds.connectAttr(translate + '.output', child + '.translate')

        return factor + '.output'


