"""Rig builder backend: module library, guide workflow, build/unbuild, temporary inputs."""
import maya.cmds as cmds

from rigging.builder import builder
from rigging.guides import guide
from rigging.utils import math
from rigging.utils.rig import replace_temporary_inputs
from rigging.tests.helpers import MayaTestCase, module_classes, position


class TestLibrary(MayaTestCase):

    def test_library(self):
        classes = module_classes()
        self.assertIn('Limb', classes)
        self.assertTrue(builder.has_count_option(classes['GenericChain']))
        self.assertFalse(builder.has_count_option(classes['Limb']))
        defaults = builder.module_defaults(classes['Limb'])
        self.assertNotIn('matrices', defaults)
        self.assertEqual(defaults['name'], 'arm_l')

    def test_guide_option_defaults(self):
        classes = module_classes()
        self.assertEqual(builder.guide_option_defaults(classes['GenericChain']), {'count': 3})
        self.assertEqual(builder.guide_option_defaults(classes['Tail']), {'count': 6})
        self.assertEqual(builder.guide_option_defaults(classes['Wing']), {'feathers': None})
        self.assertEqual(builder.guide_option_defaults(classes['Limb']), {})

    def test_shapes_and_colors(self):
        self.assertIn('circle', builder.shape_types())
        self.assertIn('cube', builder.shape_types())
        self.assertIn('black', builder.color_names())


class TestWorkflow(MayaTestCase):

    def setUp(self):
        super(TestWorkflow, self).setUp()
        classes = module_classes()
        builder.set_rig_settings(asset_name='chTest')
        builder.add_module(classes['Clavicle'], dict(builder.module_defaults(classes['Clavicle']),
                                                     inputs={'clavicle': 'global_ctrl'}))
        self.arm = builder.add_module(classes['Limb'], builder.module_defaults(classes['Limb']))
        builder.mirror_module('clavicle_l_guide')
        builder.mirror_module(self.arm)

    def test_mirror_existing(self):
        with self.assertRaises(RuntimeError):
            builder.mirror_module(self.arm)
        builder.mirror_module(self.arm, replace=True)
        self.assertIsNotNone(builder.find_module('arm_r'))

    def test_existing_name(self):
        with self.assertRaises(RuntimeError):
            builder.add_module(module_classes()['Limb'], builder.module_defaults(module_classes()['Limb']))

    def test_rig_wiring_data(self):
        self.assertEqual(builder.ikfk_attributes(), ['l_arm', 'r_arm'])
        self.assertIn('global_ctrl', builder.driver_suggestions())

    def test_build_unbuild(self):
        node_count = len(cmds.ls())
        result = builder.build()
        self.assertTrue(builder.is_built())
        self.assertTrue(cmds.objExists('chTestAnimRig'))
        self.assertTrue(cmds.isConnected('global_ctrl.l_arm', 'arm_l_module.ik'))
        self.assertFalse(builder.guides_visible())
        # drivers not in the scene are reported and kept as temporary inputs
        self.assertIn('hand_01_l_ik_srt_tmpinp', result['missing_inputs'])
        builder.unbuild()
        self.assertFalse(builder.is_built())
        self.assertEqual(len(cmds.ls()), node_count)
        self.assertTrue(builder.guides_visible())
        builder.build()
        builder.unbuild()
        self.assertEqual(len(cmds.ls()), node_count)


class TestTemporaryInputs(MayaTestCase):

    def test_missing_drivers_keep_their_temporary_input(self):
        Clavicle = module_classes()['Clavicle']
        cmds.createNode('transform', name='rig_grp')
        Clavicle(name='clavicle_l', inputs={'clavicle': 'spine_03_ctrl'},
                 matrices={'clavicle': math.create_matrix([5, 140, 0])}).create()
        Clavicle(name='clavicle_r', inputs={'clavicle': 'chest_ctrl'},
                 matrices={'clavicle': math.create_matrix([-5, 140, 0])}).create()
        cmds.createNode('transform', name='chest_ctrl')
        self.assertEqual(replace_temporary_inputs(), ['spine_03_ctrl_tmpinp'])
        self.assertFalse(cmds.objExists('chest_ctrl_tmpinp'))
        for driver, ctrl in (('spine_03_ctrl_tmpinp', 'clavicle_l_ctrl'), ('chest_ctrl', 'clavicle_r_ctrl')):
            before = position(ctrl)
            cmds.setAttr(driver + '.ty', 10)
            self.assertAlmostEqual(position(ctrl).y - before.y, 10, delta=1e-3, msg=ctrl)


class TestConnections(MayaTestCase):
    """ Module outputs, driver catalog and the connection check. """

    LEG = {'name': 'leg_l', 'fk_names': ['upperleg', 'lowerleg', 'ankle'], 'isLeg': True, 'ikfk': 'global_ctrl.l_leg',
           'inputs': {'input_fk': 'pelvis_ctrl', 'polevector': 'main_space', 'input_ik': 'foot_l_ik_ctrl',
                      'input_footroll': 'foot_l_ik_ctrl'},
           'spaces': {'body': 'body_ctrl', 'global': 'main_space', 'foot': 'foot_l_ik_ctrl'}}

    def setUp(self):
        super(TestConnections, self).setUp()
        self.classes = module_classes()

    def add(self, cls_name, **kwargs):
        cls = self.classes[cls_name]
        return builder.add_module(cls, dict(builder.module_defaults(cls), **kwargs))

    def biped(self):
        for cls_name in ('BipedSpine', 'BipedNeck', 'Head', 'Clavicle', 'Limb', 'Hand', 'Digit'):
            self.add(cls_name)
        self.add('Limb', **self.LEG)
        self.add('Foot')

    def messages(self, severity=None):
        return [(issue['module'], issue['key'], issue['message']) for issue in builder.check()
                if severity in (None, issue['severity'])]

    def test_default_biped_connects(self):
        """ The default drivers of the biped modules all point at other modules outputs. """
        self.biped()
        self.assertEqual(self.messages(), [])
        mirrored = [builder.mirror_module(builder.find_module(name)) for name in
                    ('clavicle_l', 'arm_l', 'hand_l', 'index_l', 'leg_l', 'foot_l')]
        self.assertEqual(self.messages(), [])
        builder.build()
        self.assertEqual(cmds.ls('*_tmpinp'), [])
        self.assertTrue(mirrored)

    def test_catalog(self):
        self.add('Clavicle')
        catalog = builder.driver_catalog()
        nodes = [entry['node'] for entry in catalog]
        self.assertEqual(nodes[:len(builder.RIG_DRIVERS)], builder.RIG_DRIVERS)
        entry = catalog[nodes.index('clavicle_l_ctrl')]
        self.assertEqual((entry['module'], entry['label']), ('clavicle_l', 'control'))
        self.assertIn('clavicle_l_ctrl', builder.driver_suggestions(catalog))

    def test_missing_driver(self):
        self.add('Clavicle', inputs={'clavicle': 'spine_03_ctrl'})
        self.assertEqual(self.messages('warning'),
                         [('clavicle_l', 'clavicle', 'Nothing creates spine_03_ctrl ("clavicle" input), it will stay a temporary input.')])
        # an existing scene node is fine, a guide locator isn't
        cmds.createNode('transform', name='spine_03_ctrl')
        self.assertEqual(self.messages(), [])
        self.add('Generic', name='prop')
        root = builder.find_module('clavicle_l')
        builder.update_module(root, dict(guide.module_kwargs(root), inputs={'clavicle': 'prop_matrix_guide'}))
        self.assertIn('guide locator', self.messages('warning')[0][2])

    def test_errors(self):
        self.add('BipedSpine')
        # a second module creating body_ctrl
        self.add('Generic', name='body', inputs={'input': 'global_ctrl'})
        # the leg build needs input_footroll
        leg = dict(self.LEG, inputs={'input_fk': 'pelvis_ctrl', 'polevector': 'main_space', 'input_ik': 'global_ctrl'})
        self.add('Limb', **leg)
        # driven by its own control
        self.add('Clavicle', inputs={'clavicle': 'clavicle_l_ctrl'})
        errors = self.messages('error')
        self.assertIn(('body', None, 'body_ctrl is also created by spine.'), errors)
        self.assertIn(('spine', None, 'body_ctrl is also created by body.'), errors)
        self.assertIn(('leg_l', 'input_footroll', 'The "input_footroll" input is missing, the build needs it.'), errors)
        self.assertIn(('clavicle_l', 'clavicle', 'The "clavicle" input is driven by the module itself (clavicle_l_ctrl).'), errors)
        self.assertEqual(len(errors), 4)
        # errors are listed first
        self.assertEqual([issue['severity'] for issue in builder.check()][:4], ['error'] * 4)

    def test_ikfk_and_parent(self):
        self.add('Clavicle', inputs={'clavicle': 'global_ctrl'}, parent='missing_grp')
        self.add('Hand', ikfk='settings_ctrl.l_arm', inputs={'hand_fk': 'global_ctrl', 'hand_ik': 'global_ctrl',
                                                              'hand_ik_driver_position': 'global_ctrl'},
                 spaces={'global': 'main_space'})
        self.assertEqual(sorted(key for _, key, _ in self.messages('warning')), ['ikfk', 'parent'])

    def test_check_selected_modules(self):
        self.add('Clavicle', inputs={'clavicle': 'spine_03_ctrl'})
        self.add('Head')
        self.assertEqual({module for module, _, _ in self.messages()}, {'clavicle_l', 'head'})
        issues = builder.check([builder.find_module('head')])
        self.assertEqual({issue['module'] for issue in issues}, {'head'})

    def test_extremities_never_collide(self):
        """ Several feet per side and a wing next to a hand build without name conflicts. """
        for name in ('foot_l', 'footFront_l', 'footB_l'):
            self.add('Foot', name=name)
        self.add('Hand')
        self.add('Wing')
        self.assertEqual([message for _, _, message in self.messages('error')], [])
        builder.build()
        for module in builder.list_modules():
            for label, node in builder.module_outputs(module['root']).items():
                self.assertEqual(len(cmds.ls(node)), 1, '{} {}: {}'.format(module['name'], label, node))
        self.assertTrue(cmds.objExists('footFrontBall_l_fk_ctrl'))
        self.assertTrue(cmds.objExists('footHeelB_l_ctrl'))
        self.assertTrue(cmds.objExists('wingHand_l_ik_ctrl'))
        self.assertTrue(cmds.objExists('hand_l_ik_ctrl'))
