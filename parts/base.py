import maya.cmds as cmds

from rigging.utils import math, common
from rigging.utils.space import add_space
from rigging.utils.name import Name, create_chain_names


class Base(object):
    """Builds a transform hierarchy (zero > spc > ofs > obj) placed at matrix, optional groups skipped.

    Exposes the created node names as zero, spc, ofs, obj, mtx (child of bottom), mtx_shape (locator mtx
    only) and pvt (None when not created), plus top/bottom (first/last node of the hierarchy), name, side,
    namer and matrix.

    Args:
        name (str): Base name, completed by the naming convention (suffix, 'zero'/'spc'/'ofs'/'mtx' added).
        matrix (om.MMatrix | list[float]): Matrix applied to top.
        parent (str | None): Parent of top (relative for joints, absolute otherwise).
        zero (bool): Creates the zero group.
        spc (bool): Creates the space group, forced on when space_drivers are given.
        ofs (bool): Creates the offset group.
        obj (bool): Creates the main object.
        mtx (bool): Creates an mtx node parented under bottom.
        mtx_type (str): Node type of the mtx node, a 'locator' gets its shape hidden.
        pvt (bool): Creates a pivot transform next to obj whose translate drives obj rotate/scale pivots.
            Needs obj.
        syntax_list (list[str] | None): Naming syntax passed to the namer.
        add_to_tags (str | list[str] | None): Tags added to the node names.
        suffix (str): Name suffix.
        obj_type (str): Node type of obj, eg. 'transform' or 'joint'.
        joint_display (str): Joint draw style when obj_type is 'joint': 'bone', 'multi' or 'none'.
        offset_matrix (bool): If True matrix goes into top offsetParentMatrix (made relative to parent)
            and top transforms are zeroed, otherwise it is set on top transforms.
        last (bool): If True the name gets the 'end' index.
        keep_rotation (bool): Moves the rotation from top to obj, top keeping the position only.
        space_drivers (list[str] | None): Space drivers added on spc, attributes on obj.
        space_names (list[str] | None): Space attribute names, defaults to space_drivers.
        split_channels (bool): Separate translate and rotate space attributes.
        orient_only (bool): Spaces drive rotation only.
        mirror_axis (str | None): Axis ('x', 'y' or 'z') whose top scale is set to -1, for behavior mirrored
            controls. Set before the spaces are added.
    """
    def __init__(self,
                 name, 
                 matrix,
                 parent=None, 
                 zero=True,
                 spc=False, 
                 ofs=False, 
                 obj=True, 
                 mtx=False,
                 mtx_type='transform',
                 pvt=False,
                 syntax_list=None,
                 add_to_tags=None,
                 suffix='srt', 
                 obj_type='transform',
                 joint_display='bone',
                 offset_matrix=False,
                 last=False,
                 keep_rotation=False,
                 space_drivers=None,
                 space_names=None,
                 split_channels=False,
                 orient_only=False,
                 mirror_axis=None):
        self.syntax_list = syntax_list
        self.add_to_tags = add_to_tags
        self.suffix = suffix
        # 'end' is an index in the naming convention, never a suffix (eg. tail_end_srt)
        index = 'end' if last else None

        self.namer = Name(name, index=index, suffix=self.suffix)
        self.name = self.namer.create_name(syntax_list=self.syntax_list)
        self.side = self.namer.side
        self.matrix = matrix
        self.zero = None
        self.spc = None
        self.ofs = None
        self.obj = None
        self.mtx = None
        self.mtx_type = mtx_type
        self.mtx_shape = None
        self.pvt=None
        self.top = None
        self.bottom = None
        self.base = self
        hierarchy_list = []
        joint_display_dict = {'bone' : 0,
                              'multi' : 1,
                              'none' : 2}
        if not spc and space_drivers:
            spc = True

        if zero:
            self.zero = self.create_zero()
            hierarchy_list.append(self.zero)
        if spc:
            self.spc = self.create_spc()
            hierarchy_list.append(self.spc)
        if ofs:
            self.ofs = self.create_ofs()
            hierarchy_list.append(self.ofs)
        if obj:
            self.obj = self.create_obj(obj_type)
            hierarchy_list.append(self.obj)
            if obj_type == 'joint':
                cmds.setAttr('{}.drawStyle'.format(self.obj), joint_display_dict[joint_display])
        if mtx:
            self.mtx = self.create_mtx()
            if self.mtx_type == 'locator':
                self.mtx_shape = common.get_shape(self.mtx)
                cmds.setAttr(self.mtx_shape + '.visibility', False)
        if pvt:
            self.pvt = self.create_pvt()

        self.top = hierarchy_list[0]
        self.bottom = hierarchy_list[-1]
        
        # parenting stuff
        for i in range(1, len(hierarchy_list)):
            cmds.parent(hierarchy_list[i], hierarchy_list[i-1], absolute=True)

        if mtx:
            cmds.parent(self.mtx, self.bottom, absolute=True)
        
        if pvt and obj:
            obj_parent = common.get_parent(self.obj)
            cmds.parent(self.pvt, obj_parent, relative=True)
            # connecting pvt transform to rotate and scale pivot of main object transform
            cmds.connectAttr('{}.translate'.format(self.pvt), '{}.rotatePivot'.format(self.obj))
            cmds.connectAttr('{}.translate'.format(self.pvt), '{}.scalePivot'.format(self.obj))
            
            
        if parent:
            if obj_type == 'joint':
                cmds.parent(self.top, parent, relative=True)
            else:
                cmds.parent(self.top, parent, absolute=True)

        if offset_matrix:
            if parent:
                parent_matrix = math.get_matrix(parent)
                self.matrix = math.offset_matrix(parent_matrix, self.matrix)
            math.set_offset_parent_matrix(self.top, self.matrix)
            common.zero(self.top)
        else:
            math.set_matrix(self.top, self.matrix)
        
        if keep_rotation:
            if offset_matrix:
                parent_offset_matrix = math.get_offset_parent_matrix(self.top)
                rotation = math.rotation_from_matrix(parent_offset_matrix)
                position_matrix = math.get_translation_matrix(math.translation_from_matrix(parent_offset_matrix))
                cmds.xform(self.obj, ro=rotation)    
                math.set_offset_parent_matrix(self.top, position_matrix)
            else:
                rotation = cmds.xform(self.top, q=True, ro=True)
                cmds.xform(self.obj, ro=rotation)
                common.zero(self.zero, translation=False)
        
        # behavior mirrored right side controls get a negative scale, set before the spaces compute their
        # offsets (set afterwards, the spaces flip the control when they're switched on)
        if mirror_axis:
            cmds.setAttr('{}.scale{}'.format(self.top, mirror_axis.upper()), -1.0)

        if space_drivers:
            if not space_names:
                space_names = space_drivers

            add_space(self.spc,
                      attr_obj=self.obj,
                      space_drivers=space_drivers,
                      space_names=space_names,
                      split_channels=split_channels,
                      orient_only=orient_only,
                      store=True)

    def create_zero(self):
        """Creates the zero group transform.

        Returns:
            str: Zero group name.
        """
        return common.create_node('transform', self.name, syntax_list=self.syntax_list, suffix=self.suffix, add_to_tags=self.add_to_tags, add_to_suffix='zero')
    
    def create_spc(self):
        """Creates the space group transform.

        Returns:
            str: Space group name.
        """
        return common.create_node('transform', self.name, syntax_list=self.syntax_list, suffix=self.suffix, add_to_tags=self.add_to_tags, add_to_suffix='spc')

    def create_ofs(self):
        """Creates the offset group transform.

        Returns:
            str: Offset group name.
        """
        return common.create_node('transform', self.name, syntax_list=self.syntax_list, suffix=self.suffix, add_to_tags=self.add_to_tags, add_to_suffix='ofs')

    def create_obj(self, obj_type):
        """Creates the main object node.

        Args:
            obj_type (str): Node type to create, eg. 'transform' or 'joint'.

        Returns:
            str: Object name.
        """
        return common.create_node(obj_type, self.name, syntax_list=self.syntax_list,  add_to_tags=self.add_to_tags, suffix=self.suffix)
        
    def create_mtx(self):
        """Creates the mtx node, of type mtx_type.

        Returns:
            str: Mtx node name.
        """
        return common.create_node(self.mtx_type, self.name, syntax_list=self.syntax_list, suffix=self.suffix, add_to_tags=self.add_to_tags, add_to_suffix='mtx')
    
    def create_pvt(self):
        """Creates the pivot transform (suffix prefixed with 'pvt_').

        Returns:
            str: Pivot transform name.
        """
        return common.create_node('transform', self.name, syntax_list=self.syntax_list, suffix='pvt_' + self.suffix, add_to_tags=self.add_to_tags)


class BaseChain(object):
    """Builds a chain of Base hierarchies, one per matrix, each top parented under the previous bottom.

    Exposes per element lists zeros, spcs, ofsts, objs, mtxs, mtx_shapes (locator mtx only), pvts, tops,
    bottoms and bases (the Base objects), plus top (first top) and bottom (last bottom).

    Args:
        name (str): Base name, chain indices are added per element.
        matrices (list[om.MMatrix]): One matrix per chain element.
        parent (str | None): Parent of the first element top.
        zero (bool): Creates the zero groups.
        spc (bool): Creates the space groups.
        ofs (bool): Creates the offset groups.
        obj (bool): Creates the main objects.
        mtx (bool): Creates the mtx nodes.
        mtx_type (str): Node type of the mtx nodes.
        pvt (bool): Creates the pivot transforms.
        syntax_list (list[str] | None): Naming syntax passed to the namer.
        add_to_tags (str | list[str] | None): Tags added to the node names.
        suffix (str): Name suffix.
        obj_type (str): Node type of the objects, eg. 'transform' or 'joint'.
        freeze_joint (bool): If True and obj_type is 'joint', freezes the joint rotations (into jointOrient).
        joint_display (str): Joint draw style: 'bone', 'multi' or 'none'.
        offset_matrix (bool): Matrices go into the tops offsetParentMatrix (see Base).
        last (bool): If True the last element gets the 'end' index.
        keep_rotation (bool): Moves the rotation from each top to its obj (see Base).
        space_drivers (list[str] | None): Space drivers, added on the first element only.
        space_names (list[str] | None): Space attribute names, defaults to space_drivers.
        split_channels (bool): Separate translate and rotate space attributes.
        orient_only (bool): Spaces drive rotation only.
    """
    def __init__(self,
                 name,
                 matrices,
                 parent=None,
                 zero=True,
                 spc=False,
                 ofs=False,
                 obj=True,
                 mtx=False,
                 mtx_type='transform',
                 pvt=False,
                 syntax_list=None,
                 add_to_tags=None,
                 suffix='srt',
                 obj_type='transform',
                 freeze_joint=False,
                 joint_display='bone',
                 offset_matrix=False,
                 last=False,
                 keep_rotation=False,
                 space_drivers=None,
                 space_names=None,
                 split_channels=False,
                 orient_only=False):
        self.syntax_list = syntax_list
        self.suffix = suffix
        self.namer = Name(name, suffix=self.suffix)
        self.name = self.namer.create_name()
        self.side = self.namer.side
        self.matrices = matrices
        self.parent = parent
        self.zeros = []
        self.spcs = []
        self.ofsts = []
        self.objs = []
        self.mtxs = []
        self.mtx_shapes = []
        self.pvts = []
        self.top = None
        self.bottom = None
        self.tops = []
        self.bottoms = []
        self.bases = []
        self.base_cain = self

        name_list = create_chain_names(len(self.matrices), last_is_end=last, name=self.name)
        obj_parent = self.parent
        is_last = False
        for i in range(len(self.matrices)):
            if i != 0:
                space_names = None
                space_drivers = None
            if last and i == len(self.matrices)-1:
                is_last = True
            obj_name = name_list[i]
            matrix = matrices[i]
            base_obj = Base(obj_name, 
                            matrix, 
                            parent=obj_parent,
                            zero=zero,
                            spc=spc,
                            ofs=ofs,
                            obj=obj,
                            mtx=mtx,
                            mtx_type=mtx_type,
                            pvt=pvt,
                            add_to_tags=add_to_tags,
                            syntax_list=syntax_list,
                            suffix=suffix,
                            obj_type=obj_type,
                            joint_display=joint_display,
                            offset_matrix=offset_matrix,
                            last=is_last,
                            keep_rotation=keep_rotation,
                            space_drivers=space_drivers,
                            space_names=space_names,
                            split_channels=split_channels,
                            orient_only=orient_only)

            self.zeros.append(base_obj.zero)
            self.spcs.append(base_obj.spc)
            self.ofsts.append(base_obj.ofs)
            self.objs.append(base_obj.obj)
            self.mtxs.append(base_obj.mtx)
            if mtx_type == 'locator':
                self.mtx_shapes.append(base_obj.mtx_shape)
            self.pvts.append(base_obj.pvt)
            self.bases.append(base_obj.base)
            self.tops.append(base_obj.top)
            self.bottoms.append(base_obj.bottom)

            if obj_type == 'joint' and freeze_joint:
                cmds.makeIdentity(base_obj.obj, apply=True, rotate=True)
            obj_parent = base_obj.bottom

        self.top = self.tops[0]
        self.bottom = self.bottoms[-1]