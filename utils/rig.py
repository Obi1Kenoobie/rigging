import logging

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.parts.control import Control
from rigging.utils import common, math, attribute, connect, name, globals, skeleton


logger = logging.getLogger(__name__)


class Rig(object):
    """ Asset Rig base class.
            Args:
            asset_name (str): asset name (eg. chHuman, vhCar, ppProp)
            rig_type (str): type of rig (eg. anim, cfx, muscle, skin)
            rig (bool): if True will create rig_GRP
            extras (bool): if Ture will create extras_GRP
            geo (bool): if True will create geo_GRP
            skeleton (bool): if True will create skeleton_GRP
            lods (list[str]): list of different level of detail groups (created only if geo is True)
            ikfk (list[str]): list of IKFK switch attributes to add to the global control
            global_ctrl (str): global control base name
            main_ctrl (str): main control base name
            root_ctrl (str): root control base name 
    """

    def __init__(self, asset_name, matrix=om.MMatrix(), shape_up='+y', shape_aim='+z', rig_type='anim', rig=True, extras=True, geo=True, skeleton=True, spaces=True,
                 lods=['proxy', 'anim', 'render'], ikfk=None, global_ctrl='global', main_ctrl='body_offset_tmp',
                 root_ctrl='root', root_joint='root'):
        """Builds the rig: base hierarchy, build(), temporary input replacement, modules finalize(), post_build(),
        attach_skeleton(), control sets and clean_up().

        Args:
            asset_name (str): Asset name (eg. chHuman, vhCar, ppProp).
            matrix (om.MMatrix): Matrix of the global, main and root controls.
            shape_up (str): Up axis of the default control shapes (eg. '+y').
            shape_aim (str): Aim axis of the default control shapes (eg. '+z').
            rig_type (str): Type of rig (eg. anim, cfx, muscle, skin), used in the top group name.
            rig (bool): If True creates the rig group.
            extras (bool): If True creates the extras group.
            geo (bool): If True creates the geo group with LOD groups.
            skeleton (bool): If True creates the skeleton group.
            spaces (bool): If True creates the spaces group.
            lods (list[str]): Level of detail groups (created only if geo is True).
            ikfk (list[str] | None): IKFK switch attributes to add to the global control.
            global_ctrl (str): Global control base name.
            main_ctrl (str): Main control base name.
            root_ctrl (str): Root control base name.
            root_joint (str | None): Skeleton root joint name (any namespace) driven by the root control
                when it's in the scene and no module binds it, None to skip it.
        """
        # main rig object variables.
        self.asset_name = asset_name
        self.global_matrix = matrix
        self.shape_up = shape_up
        self.shape_aim = shape_aim
        self.rig_type = rig_type
        self.rig_hierarchy = {
            'rig' : rig,
            'skeleton' : skeleton,
            'geo' : geo,
            'spaces' : spaces,
            'extras' : extras
        }
        self.global_space = None
        self.main_space = None
        self.lods = lods
        
        self.top_group = None
        self.global_ctrl = global_ctrl
        self.main_ctrl = main_ctrl
        self.root_ctrl = root_ctrl
        self.controls_set = None

        self.rig_modules = []
        self.rig_controls = []
        self.rig_modules_ctrl_sets=[]
        self.ikfk = ikfk
        # skeleton joints driven by the modules and the root control (see attach_skeleton())
        self.root_joint = root_joint
        self.bind_pose = {}
        self.missing_joints = []
        
        # creating rig structure.
        self._build_rig_structure()
        
        # rig modules get built here.
        logger.info('--------BUILDING MODULES START-------')
        self.build()
        logger.info('--------BUILDING MODULES END-------')

        # replacing temporary inputs with driver objects
        logger.info('--------REPLACING TEMPORARY INPUTS-------')
        replace_temporary_inputs()

        # modules work needing every other module built
        for module in self.rig_modules:
            module.finalize()

        # anything that needs to be done after building the rig goes here.
        logger.info('--------POST BUILD START-------')
        self.post_build()
        logger.info('--------POST BUILD END-------')

        logger.info('--------ATTACHING SKELETON-------')
        self.attach_skeleton()

        # parenting modules control sets under main control set.
        for module in self.rig_modules:
            self.rig_controls.extend(module.module_ctrls)
            self.rig_modules_ctrl_sets.append(module.module_ctrls_set)
            cmds.sets(module.module_ctrls_set, add=self.controls_set)
        
        # cleaning up
        logger.info('--------CLEAN UP START-------')
        self.clean_up()
        logger.info('--------CLEAN UP END-------')

        
    def _build_rig_structure(self):
        """ Method used to create rig base hierarchy.
        """

        self.top_group = cmds.createNode('transform', name='{}{}Rig'.format(self.asset_name, self.rig_type.capitalize()))
        # read by the rig picker (rigging.picker.data.find_rigs) to load the asset picker
        for attr, value in (('rigAsset', self.asset_name), ('rigType', self.rig_type)):
            attribute.add_string_attribute(self.top_group, attr)
            cmds.setAttr('{}.{}'.format(self.top_group, attr), value, type='string', lock=True)
        
        # Default rig controls.
        self.global_ctrl = Control(self.global_ctrl,
                                   self.global_matrix,
                                   shape_type='hexagon',
                                   parent=self.top_group,
                                   zero=True,
                                   color='yellow',
                                   shape_up=self.shape_up,
                                   shape_aim = self.shape_aim,
                                   size=40,
                                   line_width=4.0)

        self.main_ctrl = Control(self.main_ctrl,
                                 self.global_matrix,
                                 shape_type='square',
                                 parent=self.global_ctrl.obj,
                                 zero=False,
                                 lock_s='xyz',
                                 shape_up=self.shape_up,
                                 shape_aim = self.shape_aim,
                                 size=40,
                                 color='yellow',
                                 line_width=4.0)
        
        shp_ofs = math.to_mvector(globals.AXIS_STR_TO_VEC[self.shape_aim]) * -10
        self.root_ctrl = Control(self.root_ctrl,
                                 self.global_matrix,
                                 shape_type='arrow',
                                 parent=self.global_ctrl.obj,
                                 zero=False,
                                 lock_s='xyz',
                                 shape_up = self.shape_up,
                                 shape_aim=self.shape_aim,
                                 size=10,
                                 shape_offset=[shp_ofs.x, shp_ofs.y, shp_ofs.z],
                                 color='yellow',
                                 line_width=4.0)
        
        self.rig_controls.extend([self.global_ctrl.ctrl, self.main_ctrl.ctrl, self.root_ctrl.ctrl])

        # create rig controls set.
        self.controls_set = cmds.sets([self.global_ctrl.ctrl, self.main_ctrl.ctrl, self.root_ctrl.ctrl], name=self.top_group + 'Controls')
        cmds.setAttr('{}.ihi'.format(self.controls_set), True)
        
        # Default rig spaces.
        self.global_space = common.create_node('transform', 'global', suffix='space', parent=self.top_group)
        self.main_space = common.create_node('transform', 'main', suffix='space', parent=self.top_group)

        connect.matrix_constraint(self.global_ctrl.obj, self.global_space)
        connect.matrix_constraint(self.main_ctrl.obj, self.main_space)
        
        # Rig main groups.
        attribute.add_header_attribute(self.global_ctrl.obj, 'VISIBILITY')

        if self.rig_hierarchy['rig']:
            rig_group = common.create_node('transform', 'rig', suffix='grp', parent=self.top_group)
            attr = attribute.add_switch(self.global_ctrl.obj, 'controls', keyable=False, nn='CONTROLS')
            cmds.connectAttr(self.global_ctrl.obj + '.{}'.format(attr), rig_group + '.v')

        if self.rig_hierarchy['skeleton']:
            skeleton_group = common.create_node('transform', 'skeleton', suffix='grp', parent=self.top_group)
            attr = attribute.add_switch(self.global_ctrl.obj, 'skeleton', keyable=False, nn='SKELETON')
            cmds.connectAttr(self.global_ctrl.obj + '.{}'.format(attr), skeleton_group + '.v')

        if self.rig_hierarchy['geo']:
            geo_group = common.create_node('transform', 'geo', suffix='grp', parent=self.top_group)
            attr = attribute.add_switch(self.global_ctrl.obj, 'geo', keyable=False, nn='GEO')
            cmds.connectAttr(self.global_ctrl.obj + '.{}'.format(attr), geo_group + '.v')
            attribute.add_header_attribute(self.global_ctrl.obj, 'GEOMETRY')
            attribute.add_enum_attribute(self.global_ctrl.obj, 'LOD', enum_names=self.lods, keyable=False)
            attribute.add_enum_attribute(self.global_ctrl.obj, 'status', enum_names=['unlocked', 'template', 'locked'], keyable=False)
            cmds.setAttr(geo_group + '.overrideEnabled', True)
            cmds.connectAttr(self.global_ctrl.obj + '.status', geo_group + '.overrideDisplayType')
            for i, lod in enumerate(self.lods):
                group = common.create_node('transform', lod, suffix='grp', parent=geo_group)
                connect.sdk(self.global_ctrl.obj + '.LOD', [i-1, i, i+1], group + '.v', [0, 1, 0])
        
        if self.rig_hierarchy['spaces']:
            extras_group = common.create_node('transform', 'spaces', suffix='grp', parent=self.top_group)
        
        if self.rig_hierarchy['extras']:
            extras_group = common.create_node('transform', 'extras', suffix='grp', parent=self.top_group)
        

        if self.ikfk:
            attribute.add_header_attribute(self.global_ctrl.obj, 'IKFK')
            for attr in self.ikfk:
                attribute.add_switch(self.global_ctrl.obj, attr, keyable=True, reverse=True)
            
    def build(self):
        """ Method meant to be overriden by child class.
        """
        pass
        
    def post_build(self):
        """ Method meant to be overriden by child class.
        """
        pass
        
    def clean_up(self):
        """ Method meant to be overriden by child class.
        """
        pass

    def attach_skeleton(self):
        """ Drives the modules bind joints (RigModule bind_joints) with parent and scale constraints, and the
        root joint (root_joint) with the root control when it's in the scene and no module binds it.

        The joints local pose is saved first in bind_pose ({joint uuid: values}, see skeleton.get_local_pose())
        so it can be restored once the constraints are deleted. Joints missing from the scene are skipped
        and listed in missing_joints.

        Raises:
            ValueError: A bind joint output doesn't exist, or a joint is bound by several modules.
        """
        bound = {}
        for module in self.rig_modules:
            for joint_name, output in module.bind_targets().items():
                if joint_name in bound:
                    raise ValueError('Joint "{}" is bound by {} and {}.'.format(joint_name, bound[joint_name], module.name))
                bound[joint_name] = module.name
                joint = skeleton.find_joint(joint_name)
                if joint is None:
                    self.missing_joints.append(joint_name)
                    continue
                self._bind(output, joint)
        if self.missing_joints:
            logger.warning('Bind joints not found: %s', ', '.join(self.missing_joints))

        # optional: the root joint isn't required, several ones are skipped instead of failing the build
        if self.root_joint and self.root_joint not in bound:
            try:
                joint = skeleton.find_joint(self.root_joint)
            except ValueError as error:
                logger.warning('Root joint not driven: %s', error)
                joint = None
            if joint is not None:
                self._bind(self.root_ctrl.ctrl, joint)

    def _bind(self, driver, joint):
        """ Saves the joint local pose (bind_pose) and constrains it to driver. """
        self.bind_pose[cmds.ls(joint, uuid=True)[0]] = skeleton.get_local_pose(joint)
        skeleton.constrain(driver, joint)

def replace_temporary_inputs():
    """ Reconnects the stored connections of temporary inputs (*_tmpinp) to their real input node
    and deletes them. Temporary inputs whose real node doesn't exist are kept, so the modules
    they drive stay connected, and reported.

    Returns:
        list[str]: Temporary inputs left in the scene (real input node missing).
    """
    missing = []
    for node in cmds.ls('*_tmpinp'):
        input_node = node.replace('_tmpinp', '')
        if not cmds.objExists(input_node):
            missing.append(node)
            continue

        dict_attrs = cmds.listAttr(node, ud=True) or []
        logger.debug('Replacing %s with %s, connections: %s', node, input_node, dict_attrs)
        for attr in dict_attrs:
            conn_dict = attribute.get_attribute_dict(node, attr)
            conn_dict['attributes'][0] = input_node
            connect.rebuild_connection(conn_dict)
            logger.info('%s has been rebuilt.', attr)
        cmds.delete(node)

    if missing:
        logger.warning('Temporary inputs kept, input nodes not found: %s', ', '.join(missing))
    return missing
    