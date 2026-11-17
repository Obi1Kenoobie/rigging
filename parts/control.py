import maya.cmds as cmds

from rigging.parts.base import Base, BaseChain
from rigging.utils.shape import create
from rigging.utils import attribute
from rigging.utils.space import add_space


class Control(Base):
    """Base hierarchy whose obj is an animation control: locked channels and a nurbs curve shape.

    Exposes ctrl (the control node, same as obj), control (self), shape and, with pivot_ctrl, pivot_shape
    on top of the Base attributes.

    Args:
        name (str): Base name, completed by the naming convention.
        matrix (om.MMatrix | list[float]): Matrix applied to top.
        parent (str | None): Parent of top.
        zero (bool): Creates the zero group.
        spc (bool): Creates the space group, forced on when space_drivers are given.
        ofs (bool): Creates the offset group.
        obj (bool): Creates the control node.
        mtx (bool): Creates an mtx node under the control.
        mtx_type (str): Node type of the mtx node.
        syntax_list (list[str] | None): Naming syntax passed to the namer.
        add_to_tags (str | list[str] | None): Tags added to the node names.
        suffix (str): Name suffix.
        obj_type (str): Node type of the control.
        offset_matrix (bool): Matrix goes into top offsetParentMatrix (see Base).
        last (bool): If True the name gets the 'end' index.
        keep_rotation (bool): Moves the rotation from top to the control (see Base).
        shape_type (str): Shape file name of the control curve, eg. 'circle'.
        lock_t (str): Translate axes to lock and hide, eg. 'xyz'.
        lock_r (str): Rotate axes to lock and hide, rotate order is shown in the channel box unless 'xyz'.
        lock_s (str): Scale axes to lock and hide.
        size (float): Shape size.
        shape_up (str): Shape up axis, eg. '+y'.
        shape_aim (str): Shape aim axis, eg. '+x'.
        shape_offset (list[float]): Shape offset.
        line_width (float): Shape line width.
        color (str | None): Shape color name.
        rgb_color (list[float] | None): Shape rgb color.
        space_names (list[str] | None): Space attribute names, defaults to space_drivers.
        space_drivers (list[str] | None): Space drivers added on spc, attributes on the control.
        split_channels (bool): Separate translate and rotate space attributes.
        orient_only (bool): Spaces drive rotation only.
        pivot_ctrl (bool): Adds a pivot control (magenta 'joint' shape) driving the control rotate/scale
            pivots, shown by a 'pivotCtrl' switch on the control.
        mirror_axis (str | None): Axis whose top scale is set to -1, for behavior mirrored controls.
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
                 syntax_list=None,
                 add_to_tags=None,
                 suffix='ctrl', 
                 obj_type='transform', 
                 offset_matrix=False,
                 last=False,
                 keep_rotation=False,
                 shape_type='circle',
                 lock_t='',
                 lock_r='',
                 lock_s='',
                 size=1.0,
                 shape_up='+y', 
                 shape_aim='+x', 
                 shape_offset=[0.0, 0.0, 0.0],
                 line_width=1.0,
                 color=None,
                 rgb_color=None,
                 space_names=None,
                 space_drivers=None,
                 split_channels=False,
                 orient_only=False,
                 pivot_ctrl=False,
                 mirror_axis=None):

        super(Control, self).__init__(name,
                                      matrix,
                                      parent=parent, 
                                      zero=zero,
                                      spc=spc, 
                                      ofs=ofs, 
                                      obj=obj, 
                                      mtx=mtx,
                                      mtx_type=mtx_type,
                                      pvt=pivot_ctrl,
                                      syntax_list=syntax_list,
                                      add_to_tags=add_to_tags,
                                      suffix=suffix, 
                                      obj_type=obj_type, 
                                      offset_matrix=offset_matrix,
                                      last=last,
                                      keep_rotation=keep_rotation,
                                      space_names=space_names,
                                      space_drivers=space_drivers,
                                      split_channels=split_channels,
                                      orient_only=orient_only,
                                      mirror_axis=mirror_axis)

        self.ctrl = self.obj
        self.control = self.base
        attribute.lock_srt(self.ctrl, translate=lock_t, rotate=lock_r, scale=lock_s, visibility=True)
        if not lock_r == 'xyz':
            attribute.display_rotate_order(self.ctrl)

        self.shape = create(self.ctrl, 
                            shape_type=shape_type, 
                            shape_aim=shape_aim, 
                            shape_up=shape_up, 
                            offset=shape_offset, 
                            color=color, 
                            rgb_color=rgb_color, 
                            line_width=line_width, 
                            size=size, 
                            parent=self.ctrl)
        
        if pivot_ctrl:
            attribute.add_switch(self.ctrl, 'pivotCtrl', default=False)
            cmds.connectAttr('{}.pivotCtrl'.format(self.ctrl), '{}.v'.format(self.pvt))
            attribute.lock_srt(self.pvt, translate='')
            attribute.lock_hide_visibility(self.pvt)
            self.pivot_shape = create(self.pvt, 
                                      shape_type='joint',
                                      offset=shape_offset, 
                                      color='magenta', 
                                      line_width=line_width, 
                                      size=size * 0.25, 
                                      parent=self.pvt)
            

class ControlChain(BaseChain):
    """BaseChain whose objs are animation controls: locked channels and a nurbs curve shape each.

    Exposes ctrls (control node names, same as objs), controls (the Base objects) and shapes on top of the
    BaseChain attributes. Pivot controls only get the pvt transforms, no switch or shape.

    Args:
        name (str): Base name, chain indices are added per element.
        matrices (list[om.MMatrix]): One matrix per control.
        parent (str | None): Parent of the first element top.
        zero (bool): Creates the zero groups.
        spc (bool): Creates the space groups.
        ofs (bool): Creates the offset groups.
        obj (bool): Creates the control nodes.
        mtx (bool): Creates the mtx nodes.
        mtx_type (str): Node type of the mtx nodes.
        syntax_list (list[str] | None): Naming syntax passed to the namer.
        add_to_tags (str | list[str] | None): Tags added to the node names.
        suffix (str): Name suffix.
        obj_type (str): Node type of the controls.
        offset_matrix (bool): Matrices go into the tops offsetParentMatrix (see Base).
        last (bool): If True the last control gets the 'end' index.
        keep_rotation (bool): Moves the rotation from each top to its control (see Base).
        shape_type (str): Shape file name of the control curves, eg. 'circle'.
        lock_t (str): Translate axes to lock and hide, eg. 'xyz'.
        lock_r (str): Rotate axes to lock and hide, rotate order is shown in the channel box unless 'xyz'.
        lock_s (str): Scale axes to lock and hide.
        size (float): Shape size.
        shape_up (str): Shape up axis, eg. '+y'.
        shape_aim (str): Shape aim axis, eg. '+x'.
        shape_offset (list[float]): Shape offset.
        line_width (float): Shape line width.
        color (str | None): Shape color name.
        rgb_color (list[float] | None): Shape rgb color.
        space_names (list[str] | None): Space attribute names, defaults to space_drivers.
        space_drivers (list[str] | None): Space drivers, added on the first control only.
        split_channels (bool): Separate translate and rotate space attributes.
        orient_only (bool): Spaces drive rotation only.
        pivot_ctrl (bool): Creates the pvt transforms driving the controls rotate/scale pivots.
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
                 syntax_list=None,
                 add_to_tags=None,
                 suffix='ctrl',
                 obj_type='transform',
                 offset_matrix=False,
                 last=False,
                 keep_rotation=False,
                 shape_type='circle',
                 lock_t='',
                 lock_r='',
                 lock_s='',
                 size=1.0,
                 shape_up='+y', 
                 shape_aim='+x', 
                 shape_offset=[0.0, 0.0, 0.0],
                 line_width=1.0,
                 color=None,
                 rgb_color=None, 
                 space_names=None,
                 space_drivers=None,
                 split_channels=False,
                 orient_only=False,
                 pivot_ctrl=False):
        super(ControlChain, self).__init__(name,
                                           matrices,
                                           parent=parent,
                                           zero=zero,
                                           spc=spc,
                                           ofs=ofs,
                                           obj=obj,
                                           mtx=mtx,
                                           mtx_type=mtx_type,
                                           pvt=pivot_ctrl,
                                           syntax_list=syntax_list,
                                           add_to_tags=add_to_tags,
                                           suffix=suffix,
                                           obj_type=obj_type,
                                           offset_matrix=offset_matrix,
                                           last=last,
                                           keep_rotation=keep_rotation,
                                           space_drivers=space_drivers,
                                           space_names=space_names,
                                           split_channels=split_channels,
                                           orient_only=orient_only)

        self.ctrls = self.objs
        self.controls = self.bases

        self.shapes = []
        for ctrl in self.ctrls:
            attribute.lock_srt(ctrl, translate=lock_t, rotate=lock_r, scale=lock_s, visibility=True)
            if not lock_r == 'xyz':
                attribute.display_rotate_order(ctrl)

            self.shapes.append(create(ctrl,
                                      shape_type=shape_type, 
                                      shape_aim=shape_aim, 
                                      shape_up=shape_up, 
                                      offset=shape_offset, 
                                      color=color, 
                                      rgb_color=rgb_color, 
                                      line_width=line_width, 
                                      size=size,
                                      parent=ctrl))