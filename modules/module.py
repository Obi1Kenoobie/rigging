import copy
import inspect
import logging

import maya.cmds as cmds

from rigging.utils.common import create_node
from rigging.utils.attribute import add_switch, set_attribute_dict
from rigging.utils.name import Name
from rigging.utils.connect import matrix_constraint


logger = logging.getLogger(__name__)


class RigModule(object):
    """Rig Module Base Class handling core module methods.

    Construction only stores the module settings, nothing is created in the scene until create()
    is called. create() builds the module hierarchy (top group with ik/fk/ikfk/extra groups),
    creates temporary transforms for missing inputs/spaces, calls build() and collects the controls
    in a set. Child classes override build(), and outputs() to declare the nodes other modules can
    connect to (used by the rig builder driver dropdowns and connection check).

    Modules can also be placed with guides (see rigging.guides.guide): guide() creates the guide
    locators described by guide_spec(), load_guide() reads them back into the module matrices.

    Example:
        arm = Limb(name='arm_l', ikfk='global_ctrl.l_arm')
        arm.guide()        # place the locators in the scene, then
        arm.load_guide()   # read their matrices back
        arm.create()       # build the rig module

    Args:
        name (str | None): The name that should be used/analysed.
        matrices (dict{str:om.MMatrix} | list[om.MMatrix] | None): Matrices used by the module.
        inputs (dict{str:str} | None): Input nodes driving the module, keyed by input name.
        spaces (dict{str:str} | None): Space names and their driver nodes.
        parent (str): Module top group parent.
        shape_up (str): Controls shape up axis.
        shape_aim (str): Controls shape aim axis.
        add_to_tags (str | list[str] | None): Extra name tags added to module nodes.
        bind_joints (dict{str:str | list[str]} | None): Skeleton joints driven by the module, {output label:
            joint or joints}, eg. {'bone 01': 'upperarm_l', 'spine 01': ['spine_01', 'spine_02']} (labels from
            outputs(), joint names without namespace). Every module takes it, l/r tokens are flipped with the
            other arguments when mirroring.
        **kwargs: Passed through to build().
    """

    # module_matrices container type read back from guides: dict (keyed by guide key) or list
    GUIDE_MATRICES = dict
    # named argument sets applied over the defaults, offered by the rig builder (eg. Limb 'leg'), left side.
    # A preset 'guide' entry holds guide options instead of arguments: 'positions' {guide key: [x, y, z]}
    # and 'up_fallback' (see guides.guide.apply_spec_overrides()). DEFAULT_PRESET names the defaults, it
    # can have an entry too (eg. its guide positions)
    PRESETS = {}
    DEFAULT_PRESET = 'default'
    # outputs() label of the transform driven by sample guide N (see guide.sample_specs()), from 1
    SAMPLE_OUTPUT = 'bone {:02d}'

    def __new__(cls, *args, **kwargs):
        instance = super(RigModule, cls).__new__(cls)
        # constructor arguments as given by the caller, stored on guides to rebuild the module
        instance._init_args = (args, kwargs)
        return instance

    def __init__(self, name=None, matrices=None, inputs=None, spaces=None, parent='rig_grp', shape_up='+y', shape_aim='+x', add_to_tags=None, bind_joints=None, **kwargs):
        self.name = name
        self.namer = Name(name)
        self.add_to_tags = add_to_tags
        self.bind_joints = dict(bind_joints or {})
        self.side = self.namer.side
        # copying containers so temporary inputs/spaces never modify the caller's (or a default) argument
        self.inputs = dict(inputs or {})
        self.spaces = dict(spaces or {})
        self.module_matrices = copy.copy(matrices) if matrices is not None else {}
        self.shape_up = shape_up
        self.shape_aim = shape_aim
            
        self.top_group = None
        self.hierarchy = {'ik' : None,
                          'fk' : None,
                          'ikfk' : None,
                          'extra' : None}

        self.parent = parent
        self.module_parent = None

        self.module_ctrls = []
        # every node created by the module (long names), useful to select/delete/rebuild a module
        self.module_nodes = set()
        self.module_ctrls_set = None
        self.build_kwargs = kwargs
        self.guide_options = {}
        # world positions of the sample guides (see guide.sample_specs()), None without them
        self.sample_positions = None
        self.is_built = False

    def create(self):
        """ Builds the module in the scene.

        Returns:
            RigModule: self, so a module can be created and built in one line.
        """
        if self.is_built:
            raise RuntimeError('{} module is already built.'.format(self.name))

        # parent is resolved at build time, it can be created after the module is defined
        if self.module_parent is None and cmds.objExists(self.parent):
            self.module_parent = self.parent

        pre_build_nodes = set(cmds.ls(l=True))

        self._build_structure()
        self._build_spaces_inputs()
        self._build_temp_inputs()

        logger.info('Building %s: %s', self.__class__.__name__, self.name)
        self.build(**self.build_kwargs)

        self._create_controls_set()

        post_build_nodes = set(cmds.ls(l=True))

        self.module_nodes = post_build_nodes - pre_build_nodes
        self.is_built = True
        return self

    @property
    def init_kwargs(self):
        """ dict: Constructor arguments as keyword arguments, defaults included (guides store the ones
        differing from the class defaults, mirroring flips the full set). """
        args, kwargs = self._init_args
        bound = inspect.signature(type(self).__init__).bind(self, *args, **kwargs)
        bound.apply_defaults()
        init_kwargs = {}
        for key, value in bound.arguments.items():
            if key == 'self':
                continue
            if key == 'kwargs' and isinstance(value, dict):
                init_kwargs.update(value)
            else:
                init_kwargs[key] = value
        # base settings every module takes, child classes don't list them in their signature
        init_kwargs.setdefault('bind_joints', {})
        return init_kwargs

    def node_name(self, index=None, tags=None, suffix='srt', part=None, tags_first=False):
        """ Builds a module node name the way the parts name them, eg. arm_01_l_ikfk_srt.

        Args:
            index (int | str | None): Index (padded) or 'end'.
            tags (str | list[str] | None): Tags, after the side unless tags_first.
            suffix (str): Node suffix.
            part (str | None): Part name, defaults to the module part (eg. 'arm' for arm_l).
            tags_first (bool): Puts the tags right after the part (eg. foot_roll_l_ctrl), the part index
                then follows the tags like the parts name them (footB_l -> foot_rollB_l_ctrl).
        """
        tags = [tags] if isinstance(tags, str) else list(tags or [])
        partindex = self.namer.partindex or ''
        if tags_first and tags and part is None:
            tokens = [self.namer.part or ''] + tags[:-1] + [tags[-1] + partindex]
        else:
            tokens = [part or '{}{}'.format(self.namer.part or '', partindex)]
            if tags_first:
                tokens += tags
        if index is not None:
            tokens.append(index if isinstance(index, str) else '{:02d}'.format(index))
        if self.side:
            tokens.append(self.side)
        if not tags_first:
            tokens += tags
        tokens.append(suffix)
        return '_'.join(tokens)

    def sub_part(self, sub):
        """ Module part extended with a sub part, keeping the part index: foot_l + 'ball' -> 'footBall',
        footB_l -> 'footBallB'. Sub parts named after the module never collide between modules. """
        return '{}{}{}{}'.format(self.namer.part or '', sub[0].upper(), sub[1:], self.namer.partindex or '')

    def sub_name(self, sub):
        """ Module name with a sub part, eg. foot_l + 'ball' -> 'footBall_l' (see sub_part()). """
        return '{}_{}'.format(self.sub_part(sub), self.side) if self.side else self.sub_part(sub)

    def guide_count(self):
        """ int: Number of guides read back as matrices (chain modules: the guide count option). """
        return len([spec for spec in self.guide_spec(**self.guide_options) if spec.get('output', True)])

    def outputs(self):
        """ Nodes other modules can connect their inputs/spaces to, meant to be overriden by child class.

        Names are known before building (from the module name, options and guide options), the rig
        builder offers them as drivers and checks connections with them. They follow the default
        naming (custom syntax_list/add_to_tags aren't taken into account).

        Returns:
            dict{str:str}: {label: node name}, most useful first.
        """
        return {}

    def bind_targets(self):
        """ Resolves bind_joints output labels to the module output nodes.

        Raises:
            ValueError: A label isn't one of the module outputs, or a joint is bound twice.

        Returns:
            dict{str:str}: {joint: output node}, in bind_joints order.
        """
        outputs = self.outputs()
        targets = {}
        for label, joints in self.bind_joints.items():
            if label not in outputs:
                raise ValueError('{}: bind joints {} output "{}" does not exist, outputs are: {}.'.format(
                    self.name, joints, label, ', '.join(outputs)))
            for joint in [joints] if isinstance(joints, str) else joints:
                if joint in targets:
                    raise ValueError('{}: joint "{}" is bound to more than one output.'.format(self.name, joint))
                targets[joint] = outputs[label]
        return targets

    def required_inputs(self):
        """ list[str]: Input keys the module build reads, defaults to the keys of the class default inputs. """
        param = inspect.signature(type(self).__init__).parameters.get('inputs')
        if param is not None and isinstance(param.default, dict):
            return list(param.default)
        return []

    def guide_spec(self, **guide_options):
        """ Describes the guide locators of the module, meant to be overriden by child class.

        See rigging.guides.guide for the guide dictionary keys.

        Args:
            **guide_options: Options given to guide(), eg. count for chain modules.

        Returns:
            list[dict]: Guide descriptions, parents listed before their children.
        """
        return []

    def guide_curves(self, **guide_options):
        """ Describes template preview curves drawn through guides, meant to be overriden by child class.

        Returns:
            list[dict]: {'name': curve name, 'keys': guide keys used as control points, 'degree': curve degree}.
        """
        return []

    def set_matrices(self, matrices):
        """ Sets the module matrices, child classes can override it when matrices need splitting. """
        self.module_matrices = matrices

    def guide(self, matrix=None, **guide_options):
        """ Creates the module guide locators in the scene.

        Args:
            matrix (om.MMatrix | None): World matrix of the guide root.
            **guide_options: Passed to guide_spec() and stored on the guide.

        Returns:
            str: Guide root node.
        """
        from rigging.guides import guide
        return guide.create_guide(self, matrix=matrix, **guide_options)

    def load_guide(self, guide_root=None):
        """ Reads the module matrices from its guide locators.

        Args:
            guide_root (str | None): Guide root node, defaults to the module guide root name.
        """
        from rigging.guides import guide
        guide_root = guide_root or guide.guide_root_name(self.name)
        # options the guide was created with (eg. chain count), set_matrices() overrides can use them
        self.guide_options = guide.get_guide_data(guide_root).get('guide_options', {})
        self.set_matrices(guide.read_matrices(self, guide_root))
        self.sample_positions = guide.sample_positions(self, guide_root)

    @classmethod
    def from_guide(cls, guide_root):
        """ Creates the module stored on a guide root with its matrices loaded (not built).

        Args:
            guide_root (str): Guide root node.

        Returns:
            RigModule: Module instance, call create() to build it.
        """
        from rigging.guides import guide
        return guide.module_from_guide(guide_root)

    def _build_structure(self):
        self.top_group = create_node('transform', self.name, parent=self.module_parent, add_to_tags=self.add_to_tags, suffix='module')
        
        for key in self.hierarchy:
            self.hierarchy[key] = create_node('transform', self.name, parent=self.top_group, add_to_tags=self.add_to_tags, suffix=key)
            # Add module groups visibility switches
            add_switch(self.top_group, key, nn=key.upper())
            cmds.connectAttr('{}.{}'.format(self.top_group, key), '{}.v'.format(self.hierarchy[key]))

    def _build_spaces_inputs(self):
        spcs_parent = None
        if cmds.objExists('spaces_grp'):
            spcs_parent = 'spaces_grp'
        
        for key, value in self.spaces.items():
            space_driver = value
            # creating temporary space input if space object is missing
            if not cmds.objExists(space_driver):
                namer = Name(space_driver, add_to_suffix='tmpinp')
                name = namer.create_name()
                self.spaces[key] = name
                space_driver = name
                # making sure not to create same transform if already exsists under other modules
                if not cmds.objExists(name):
                    create_node('transform', name, parent=self.hierarchy['extra'])

    def _build_temp_inputs(self):
        for key, value in self.inputs.items():
            if not cmds.objExists(value):
                namer = Name(value, add_to_suffix='tmpinp')
                name = namer.create_name()
                self.inputs[key] = name
                
                # making sure not to create same transform if already exsists under other modules
                if not cmds.objExists(name):
                    create_node('transform', name, parent=self.hierarchy['extra'])
    
    def build(self, **kwargs):
        """ Method meant to be overriden by child class.
        """
        pass

    def finalize(self):
        """ Called by the rig once every module is built and the temporary inputs are replaced, meant to be
        overriden by child class for work on other modules nodes (eg. attributes on their controls).
        """
        pass

    def _create_controls_set(self):
        self.module_ctrls_set = cmds.sets(self.module_ctrls, name=self.top_group + '_controls')
        cmds.setAttr('{}.ihi'.format(self.module_ctrls_set), True)