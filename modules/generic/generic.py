import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.guides.guide import sample_specs
from rigging.modules.module import RigModule

from rigging.parts.control import Control, ControlChain
from rigging.parts.spline import SplineSampler
from rigging.parts.base import Base

from rigging.utils import math
from rigging.utils.connect import matrix_constraint
from rigging.utils.name import create_chain_names



class Generic(RigModule):
    """Generic single control module. Control options are passed through to Control.

    Args:
        name (str): Module name.
        inputs (dict): 'input' drives the control.
        spaces (dict): Space names and drivers for the control.
        matrices (dict): 'matrix' control matrix.
        parent (str): Module top group parent.
    """
    def __init__(self, 
                 name='head', 
                 inputs={'input' : 'global_ctrl'},
                 spaces = {}, 
                 matrices={'matrix' : om.MMatrix()}, 
                 parent='rig_grp',
                 shape_up='+y', 
                 shape_aim='+x',
                 ofs=False, 
                mtx=False,
                syntax_list=None,
                add_to_tags=None,
                shape_type='circle',
                lock_t='',
                lock_r='',
                lock_s='xyz',
                size=1.0, 
                shape_offset=[0.0, 0.0, 0.0],
                line_width=1.0,
                color=None,
                rgb_color=None,
                pivot_ctrl=False,
                 **kwargs):
        
        self.ctrl = None
        super(Generic, self).__init__(name=name, 
                                    inputs=inputs,
                                    spaces=spaces, 
                                    matrices=matrices, 
                                    parent=parent, 
                                    shape_up=shape_up, 
                                    shape_aim=shape_aim,
                                    ofs=ofs, 
                                    mtx=mtx,
                                    syntax_list=syntax_list,
                                    add_to_tags=add_to_tags,
                                    shape_type=shape_type,
                                    lock_t=lock_t,
                                    lock_r=lock_r,
                                    lock_s=lock_s,
                                    size=size, 
                                    shape_offset=shape_offset,
                                    line_width=line_width,
                                    color=color,
                                    rgb_color=rgb_color,
                                    pivot_ctrl=pivot_ctrl,
                                    **kwargs)

    def guide_spec(self, **guide_options):
        return [{'key': 'matrix', 'orient': 'free', 'size': 3.0}]

    def outputs(self):
        return {'control': self.node_name(suffix='ctrl')}
    
    def build(self, **kwargs):
        # Building controls
        self.ctrl = Control(
                        self.name,
                        self.module_matrices['matrix'],
                        parent=self.hierarchy['fk'],
                        lock_t=kwargs['lock_t'],
                        lock_r=kwargs['lock_r'],
                        lock_s=kwargs['lock_s'],
                        ofs=kwargs['ofs'], 
                        mtx=kwargs['mtx'],
                        mtx_type='transform',
                        syntax_list=kwargs['syntax_list'],
                        add_to_tags=self.add_to_tags,
                        shape_type=kwargs['shape_type'],
                        color=kwargs['color'],
                        rgb_color=kwargs['rgb_color'],
                        line_width=kwargs['line_width'],
                        size=kwargs['size'],
                        shape_offset=kwargs['shape_offset'],
                        shape_aim=self.shape_aim,
                        shape_up=self.shape_up,
                        space_names=self.spaces.keys(),
                        space_drivers=self.spaces.values(),
                        pivot_ctrl=kwargs['pivot_ctrl'],
                        )

        matrix_constraint(self.inputs['input'], self.ctrl.top, store=True)
        
        self.module_ctrls.append(self.ctrl.ctrl)


class GenericChain(RigModule):
    """Generic FK chain module, one control per matrix. Control options are passed through to ControlChain.

    Args:
        name (str): Module name.
        inputs (dict): 'input' drives the chain.
        spaces (dict): Space names and drivers for the first control.
        matrices (list[om.MMatrix]): Controls matrices ordered from root to tip.
        parent (str): Module top group parent.
    """
    GUIDE_MATRICES = list

    def __init__(
                self, 
                name='chain', 
                inputs={'input' : 'global_ctrl'},
                spaces = {}, 
                matrices=[], 
                parent='rig_grp',
                shape_up='+y', 
                shape_aim='+x',
                ofs=False, 
                mtx=False,
                syntax_list=None,
                add_to_tags=None,
                shape_type='circle',
                lock_t='',
                lock_r='',
                lock_s='xyz',
                size=1.0, 
                shape_offset=[0.0, 0.0, 0.0],
                line_width=1.0,
                color=None,
                rgb_color=None,
                pivot_ctrl=False,
                 **kwargs):
        
        self.ctrls = None
        super(GenericChain, self).__init__(
                                    name=name, 
                                    inputs=inputs,
                                    spaces=spaces, 
                                    matrices=matrices, 
                                    parent=parent, 
                                    shape_up=shape_up, 
                                    shape_aim=shape_aim,
                                    ofs=ofs, 
                                    mtx=mtx,
                                    syntax_list=syntax_list,
                                    add_to_tags=add_to_tags,
                                    shape_type=shape_type,
                                    lock_t=lock_t,
                                    lock_r=lock_r,
                                    lock_s=lock_s,
                                    size=size, 
                                    shape_offset=shape_offset,
                                    line_width=line_width,
                                    color=color,
                                    rgb_color=rgb_color,
                                    pivot_ctrl=pivot_ctrl,
                                    **kwargs
                                )

    def guide_spec(self, count=None, **guide_options):
        """ Chain guides along +x, each aiming at the next one (the last one keeps its parent orientation).

        Args:
            count (int | None): Number of guides, defaults to the number of matrices (3 if none).
        """
        count = count or len(self.module_matrices) or 3
        keys = ['{:02d}'.format(i) for i in range(count)]
        return [{'key': key,
                 'position': (i * 10.0, 0.0, 0.0),
                 'parent': keys[i - 1] if i else None,
                 'up': '+y',
                 'size': 2.0} for i, key in enumerate(keys)]

    def outputs(self):
        return {'{:02d}'.format(i): self.node_name(index=i, suffix='ctrl') for i in range(1, self.guide_count() + 1)}
    
    def build(self, **kwargs):
        # Building controls at matrices
        self.ctrls = ControlChain(
                        self.name,
                        self.module_matrices,
                        parent=self.hierarchy['fk'],
                        lock_t=kwargs['lock_t'],
                        lock_r=kwargs['lock_r'],
                        lock_s=kwargs['lock_s'],
                        ofs=kwargs['ofs'], 
                        mtx=kwargs['mtx'],
                        mtx_type='transform',
                        syntax_list=kwargs['syntax_list'],
                        add_to_tags=self.add_to_tags,
                        shape_type=kwargs['shape_type'],
                        color=kwargs['color'],
                        rgb_color=kwargs['rgb_color'],
                        line_width=kwargs['line_width'],
                        size=kwargs['size'],
                        shape_offset=kwargs['shape_offset'],
                        shape_aim=self.shape_aim,
                        shape_up=self.shape_up,
                        space_names=self.spaces.keys(),
                        space_drivers=self.spaces.values(),
                        pivot_ctrl=kwargs['pivot_ctrl'],
                    )

        matrix_constraint(self.inputs['input'], self.ctrls.top, store=True)
        
        self.module_ctrls.extend(self.ctrls.ctrls)


class GenericSpline(GenericChain):
    """Generic FK chain driving a spline sampled into transforms.

    The last matrix is used as the spline end driver, so N matrices produce N-1 controls.

    Args:
        name (str): Module name.
        inputs (dict): 'input' drives the chain.
        spaces (dict): Space names and drivers for the first control.
        matrices (list[om.MMatrix]): Matrices ordered from root to tip.
        samples (int): Number of transforms sampled along the spline.
        sample_params (list[float] | None): Optional explicit sample parameters.
        bezier (bool): If True builds a bezier curve.
        use_tangents (bool): If True uses drivers tangents.
        aim_axis (str): Samples aim axis.
        up_axis (str): Samples up axis.
        twist (bool): If True samples follow the drivers twist.
        scale (bool): If True samples follow the drivers scale.
        stretch (bool): If True the spline can stretch.
        length_attr (bool): If True adds a length attribute to the controls.
        parent (str): Module top group parent.
    """
    def __init__(
                self, 
                name='chain', 
                inputs={'input' : 'global_ctrl'},
                spaces = {}, 
                matrices=[],
                samples=3,
                sample_params=None,
                bezier=False,
                use_tangents=False,
                aim_axis='+x',
                up_axis='+y',
                twist=True,
                scale=True,
                stretch=True,
                length_attr=False,
                parent='rig_grp',
                shape_up='+y', 
                shape_aim='+x',
                ofs=False, 
                mtx=False,
                syntax_list=None,
                add_to_tags=None,
                shape_type='circle',
                lock_t='',
                lock_r='',
                lock_s='xyz',
                size=1.0, 
                shape_offset=[0.0, 0.0, 0.0],
                line_width=1.0,
                color=None,
                rgb_color=None,
                pivot_ctrl=False,
                 **kwargs):
        
        self.bezier= bezier
        self.samples = samples
        self.sample_params = sample_params
        self.use_tangents = use_tangents
        self.aim_axis = aim_axis
        self.up_axis = up_axis
        self.twist = twist
        self.scale = scale
        self.stretch = stretch
        self.length_attr = length_attr
        self.spline = None
        self.matrices = matrices
        super(GenericSpline, self).__init__(
                                    name=name, 
                                    inputs=inputs,
                                    spaces = spaces, 
                                    matrices=matrices[:-1], 
                                    parent=parent,
                                    shape_up=shape_up, 
                                    shape_aim=shape_aim,
                                    ofs=ofs, 
                                    mtx=mtx,
                                    syntax_list=syntax_list,
                                    add_to_tags=add_to_tags,
                                    shape_type=shape_type,
                                    lock_t=lock_t,
                                    lock_r=lock_r,
                                    lock_s=lock_s,
                                    size=size, 
                                    shape_offset=shape_offset,
                                    line_width=line_width,
                                    color=None,
                                    rgb_color=None,
                                    pivot_ctrl=False,
                                    **kwargs
                                )

    SAMPLE_OUTPUT = 'sample {:02d}'

    def guide_spec(self, count=None, sample_guides=False, **guide_options):
        """ Chain guides, the last one is the spline end driver.

        Args:
            count (int | None): Number of guides, defaults to the number of matrices (4 if none).
            sample_guides (bool): Adds a guide per sample, each sample starts at the closest spline point to
                its guide (eg. snapped on the joint it drives), sample_params is then ignored.
        """
        specs = super(GenericSpline, self).guide_spec(count=count or len(self.matrices) or 4, **guide_options)
        if sample_guides:
            specs.extend(sample_specs(self.samples, [spec['key'] for spec in specs]))
        return specs

    def outputs(self):
        # the last guide is the spline end driver
        outputs = {'{:02d}'.format(i): self.node_name(index=i, suffix='ctrl') for i in range(1, self.guide_count())}
        outputs['end'] = self.node_name(index='end')
        for i in range(1, self.samples + 1):
            outputs['sample {:02d}'.format(i)] = self.node_name(index=i)
        return outputs

    def set_matrices(self, matrices):
        # the last matrix is the spline end driver, not a control
        self.matrices = matrices
        self.module_matrices = matrices[:-1]

    def build(self, **kwargs):
        super(GenericSpline, self).build(**kwargs)
        self.build_spline_sampler()
        
    def build_spline_sampler(self):
        end_driver = Base(
                    self.name,
                    self.matrices[-1],
                    zero=False,
                    parent=self.ctrls.bottom,
                    last=True)
        
        # copying the list so the end driver doesn't get added to the module controls
        drivers = list(self.ctrls.ctrls)
        drivers.append(end_driver.obj)
        degree = 3
        if len(drivers) <= 3:
            degree = len(drivers) - 1
        
        names = create_chain_names(self.samples, name=self.name, add_to_tags='sample')
        driven = [Base(name, om.MMatrix(), zero=False, parent=self.hierarchy['fk']).obj for name in names]
        sampler = SplineSampler(
                        self.name,
                        drivers=drivers,
                        driven=driven,
                        attr_objs=drivers,
                        sample_params=self.sample_params,
                        sample_positions=self.sample_positions,
                        degree=degree,
                        bezier=self.bezier,
                        use_tangents=self.use_tangents,
                        aim_axis=self.aim_axis,
                        up_axis=self.up_axis,
                        offset_matrix=True,
                        twist=self.twist,
                        object_up=None,
                        scale=self.scale,
                        periodic=False,
                        add_to_tags='fk',
                        suffix='crv',
                        stretch=self.stretch,
                        length_attr=self.length_attr
        )
        
        cmds.setAttr(f'{sampler.curve}.v', False)
        cmds.parent(sampler.curve, self.hierarchy['fk'])