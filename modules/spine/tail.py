import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.guides.guide import chain, sample_specs
from rigging.modules.module import RigModule

from rigging.parts.control import Control, ControlChain
from rigging.parts.base import Base
from rigging.parts.spline import SplineSampler

from rigging.utils.connect import matrix_constraint
from rigging.utils.name import create_chain_names



class Tail(RigModule):
    """FK tail module with an optional IK spline layer.

    Builds an FK control chain from an ordered list of matrices (root to tip).
    The last matrix is used as the tail end transform, so N matrices produce
    N-1 FK controls plus one end node.

    With ik_layer enabled, an IK control follows each FK control and the tail end.
    The IK controls drive a spline sampled into bones_number bone transforms
    (similar to the quadruped spine), with stretch/compress and twist.

    Args:
        name (str): Module name.
        inputs (dict): 'tail' is the node driving the tail root (eg. pelvis control).
        spaces (dict): Optional space names/drivers for the first tail control.
        matrices (list[om.MMatrix]): Tail matrices ordered from root to tip.
        orient_only (bool): If True the spaces only drive the tail root orientation,
            its position keeps following the tail input.
        ik_layer (bool): If True builds the IK spline layer driven by the FK controls.
        bones_number (int): Number of bone transforms sampled along the IK spline.
        ik_shape_type (str): IK controls shape.
        ik_size (float | None): IK controls size, defaults to 80% of size.
        ik_rgb_color (list[float]): IK controls color.
        aim_axis (str): Bones aim axis, along the tail.
        up_axis (str): Bones up axis, used for twist.
        stretch (bool): If True the IK spline can stretch and compress.
        aim_next (bool): If True each bone aims at the next bone instead of following the
            spline tangent (the last bone aims away from the previous one), twist is unchanged.
    """

    GUIDE_MATRICES = list


    def __init__(self,
                 name='tail',
                 inputs={'tail' : 'pelvis_ctrl'},
                 spaces={},
                 matrices=[om.MMatrix(), om.MMatrix()],
                 parent='rig_grp',
                 shape_up='+y',
                 shape_aim='+x',
                 shape_type='circle',
                 size=5.0,
                 line_width=2.0,
                 color=None,
                 rgb_color=[0.8, 0.5, 0.0],
                 lock_t='',
                 lock_s='xyz',
                 orient_only=True,
                 ik_layer=True,
                 bones_number=5,
                 ik_shape_type='square',
                 ik_size=None,
                 ik_rgb_color=[0.1, 0.6, 1.0],
                 aim_axis='+x',
                 up_axis='+y',
                 stretch=True,
                 aim_next=False,
                 **kwargs):

        self.tail_ctrls = None
        self.tail_end = None
        self.ik_ctrls = []
        self.bones_samples = []
        self.bones_spline = None
        self.shape_type = shape_type
        self.size = size
        self.line_width = line_width
        self.color = color
        self.rgb_color = rgb_color
        self.lock_t = lock_t
        self.lock_s = lock_s
        self.orient_only = orient_only
        self.ik_layer = ik_layer
        self.bones_number = bones_number
        self.ik_shape_type = ik_shape_type
        self.ik_size = ik_size if ik_size is not None else size * 0.8
        self.ik_rgb_color = ik_rgb_color
        self.aim_axis = aim_axis
        self.up_axis = up_axis
        self.stretch = stretch
        self.aim_next = aim_next

        super(Tail, self).__init__(name=name,
                                   inputs=inputs,
                                   spaces=spaces,
                                   matrices=matrices,
                                   parent=parent,
                                   shape_up=shape_up,
                                   shape_aim=shape_aim,
                                   **kwargs)

    def _tags(self, *tags):
        # module tags followed by the given tags. Tags must be passed as add_to_tags (not baked
        # into the name), otherwise the last one is parsed as the suffix and replaced
        module_tags = self.add_to_tags or []
        if isinstance(module_tags, str):
            module_tags = [module_tags]
        return list(module_tags) + list(tags)

    def _build_ik_controls(self):
        # one IK control per FK control plus one at the tail end, each following its FK driver
        fk_drivers = self.tail_ctrls.ctrls + [self.tail_end.obj]
        names = create_chain_names(len(fk_drivers), last_is_end=True, name=self.name)
        for name, matrix, fk_driver in zip(names, self.module_matrices, fk_drivers):
            ik_ctrl = Control(name,
                              matrix,
                              parent=self.hierarchy['ik'],
                              add_to_tags=self._tags('ik'),
                              shape_type=self.ik_shape_type,
                              lock_s='xyz',
                              size=self.ik_size,
                              line_width=self.line_width,
                              rgb_color=self.ik_rgb_color,
                              shape_aim=self.shape_aim,
                              shape_up=self.shape_up)

            matrix_constraint(fk_driver, ik_ctrl.top, store=True)
            self.ik_ctrls.append(ik_ctrl.ctrl)

    def _create_bone_samples(self):
        base_names = create_chain_names(self.bones_number, name=self.name)
        for name in base_names:
            sample_srt = Base(name, om.MMatrix(), parent=self.hierarchy['ikfk'], zero=False, add_to_tags=self._tags('bone'))
            self.bones_samples.append(sample_srt.obj)

        degree = 3
        if len(self.ik_ctrls) <= 3:
            degree = len(self.ik_ctrls) - 1

        self.bones_spline = SplineSampler(self.name,
                                          drivers=self.ik_ctrls,
                                          driven=self.bones_samples,
                                          sample_positions=self.sample_positions,
                                          attr_objs=self.ik_ctrls,
                                          degree=degree,
                                          bezier=False,
                                          use_tangents=False,
                                          aim_axis=self.aim_axis,
                                          up_axis=self.up_axis,
                                          offset_matrix=True,
                                          twist=True,
                                          object_up=None,
                                          scale=True,
                                          periodic=False,
                                          add_to_tags=['bones'],
                                          suffix='crv',
                                          stretch=self.stretch,
                                          length_attr=True,
                                          aim_next=self.aim_next)

        cmds.setAttr(f'{self.bones_spline.curve}.v', False)
        cmds.parent(self.bones_spline.curve, self.hierarchy['ik'])

    def guide_spec(self, count=6, sample_guides=False, **guide_options):
        """ Tail guides from root to tip (the last one is the end node).

        Args:
            count (int): Number of guides.
            sample_guides (bool): Adds a guide per bone sample (IK layer), each bone starts at the closest
                spline point to its guide (eg. snapped on the joint it drives).
        """
        keys = ['{:02d}'.format(i) for i in range(count)]
        specs = chain(keys, [(0.0, 100.0, -55.0 - i * 12.0) for i in range(count)],
                      aim_axis=self.aim_axis, up_axis=self.up_axis, up='+y', size=3.0)
        if sample_guides and self.ik_layer:
            specs.extend(sample_specs(self.bones_number, keys))
        return specs

    def outputs(self):
        # N guides: N-1 FK controls and the end node
        count = self.guide_count()
        outputs = {'{:02d}'.format(i): self.node_name(index=i, suffix='ctrl') for i in range(1, count)}
        outputs['end'] = self.node_name(index='end')
        if self.ik_layer:
            for i in range(1, self.bones_number + 1):
                outputs['bone {:02d}'.format(i)] = self.node_name(index=i, tags='bone')
            for i in range(1, count):
                outputs['ik {:02d}'.format(i)] = self.node_name(index=i, tags='ik', suffix='ctrl')
            outputs['ik end'] = self.node_name(index='end', tags='ik', suffix='ctrl')
        return outputs

    def build(self, **kwargs):
        # Building controls
        self.tail_ctrls = ControlChain(self.name,
                                       self.module_matrices[:-1],
                                       parent=self.hierarchy['fk'],
                                       add_to_tags=self.add_to_tags,
                                       shape_type=self.shape_type,
                                       lock_t=self.lock_t,
                                       lock_s=self.lock_s,
                                       size=self.size,
                                       line_width=self.line_width,
                                       color=self.color,
                                       rgb_color=self.rgb_color,
                                       shape_aim=self.shape_aim,
                                       shape_up=self.shape_up,
                                       space_names=list(self.spaces.keys()),
                                       space_drivers=list(self.spaces.values()),
                                       orient_only=self.orient_only)

        # building tail end transform under last control
        self.tail_end = Base(self.name,
                             self.module_matrices[-1],
                             zero=False,
                             parent=self.tail_ctrls.bottom,
                             add_to_tags=self.add_to_tags,
                             last=True)

        # constraining tail chain to tail input
        matrix_constraint(self.inputs['tail'], self.tail_ctrls.top, store=True)

        self.module_ctrls.extend(self.tail_ctrls.ctrls)

        # IK spline layer driven by the FK controls
        if self.ik_layer:
            self._build_ik_controls()
            self._create_bone_samples()
            self.module_ctrls.extend(self.ik_ctrls)
