"""Rig builder backend: module library, guide workflow, build/unbuild, temporary inputs."""
import json
import os
import tempfile

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.builder import builder
from rigging.guides import guide
from rigging.utils import math
from rigging.utils.rig import replace_temporary_inputs
from rigging.tests.helpers import MayaTestCase, module_classes, position, axis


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
        self.assertEqual(builder.guide_option_defaults(classes['Tail']), {'count': 6, 'sample_guides': False})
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
        self.assertIn('hand_l_ik_ctrl_tmpinp', result['missing_inputs'])
        builder.unbuild()
        self.assertFalse(builder.is_built())
        self.assertEqual(len(cmds.ls()), node_count)
        self.assertTrue(builder.guides_visible())
        builder.build()
        builder.unbuild()
        self.assertEqual(len(cmds.ls()), node_count)

    def test_build_progress(self):
        calls = []
        builder.build(progress=lambda step, total, message: calls.append((step, total, message)))
        total = builder.build_steps(guide.list_guides())
        self.assertEqual(total, 7)
        self.assertEqual([step for step, _, _ in calls], list(range(total + 1)))
        self.assertEqual({count for _, count, _ in calls}, {total})
        self.assertTrue(calls[0][2].startswith('Building '))
        self.assertEqual(calls[-1][2], 'Done')

    def test_build_cancelled_by_progress(self):
        """ An error raised by the progress callback (eg. cancel) deletes the partial build. """
        node_count = len(cmds.ls())

        def cancel(step, total, message):
            if step == 2:
                raise RuntimeError('cancelled')

        with self.assertRaises(RuntimeError):
            builder.build(progress=cancel)
        self.assertFalse(builder.is_built())
        self.assertEqual(len(cmds.ls()), node_count)


class TestGuidePresets(MayaTestCase):
    """ Whole guide sets saved as named presets, without the rig settings. """

    def setUp(self):
        super(TestGuidePresets, self).setUp()
        self.shipped_path = builder.PRESETS_PATH
        self.temp_dir = tempfile.mkdtemp()
        builder.PRESETS_PATH = os.path.join(self.temp_dir, '_presets')

    def tearDown(self):
        builder.PRESETS_PATH = self.shipped_path
        super(TestGuidePresets, self).tearDown()

    def test_round_trip_keeps_the_scene_settings(self):
        Limb = module_classes()['Limb']
        builder.set_rig_settings(asset_name='chSaved')
        builder.mirror_module(builder.add_module(Limb, dict(builder.module_defaults(Limb), stretch=True)))
        self.assertEqual(builder.guide_presets(), [])
        builder.save_preset('arms')
        self.assertEqual(builder.guide_presets(), ['arms'])
        with open(builder.preset_path('arms')) as preset_file:
            self.assertNotIn('rig', json.load(preset_file))
        with self.assertRaises(RuntimeError):
            builder.save_preset('arms')
        builder.save_preset('arms', overwrite=True)

        cmds.file(new=True, force=True)
        builder.set_rig_settings(asset_name='chOther')
        roots = builder.load_preset('arms')
        self.assertEqual(sorted(guide.get_guide_data(root)['kwargs']['name'] for root in roots), ['arm_l', 'arm_r'])
        self.assertTrue(guide.module_kwargs(builder.find_module('arm_r'))['stretch'])
        self.assertEqual(builder.rig_settings()['asset_name'], 'chOther')

    def test_errors(self):
        with self.assertRaises(RuntimeError):
            builder.save_preset('empty')
        builder.add_module(module_classes()['Head'], builder.module_defaults(module_classes()['Head']))
        for name in ('', 'with space', '../outside'):
            with self.assertRaises(ValueError, msg=name):
                builder.save_preset(name)
        with self.assertRaises(RuntimeError):
            builder.load_preset('missing')

    def test_shipped_presets_build(self):
        builder.PRESETS_PATH = self.shipped_path
        self.assertTrue({'biped', 'quadruped', 'biped_metahuman'}.issubset(builder.guide_presets()))
        for name in builder.guide_presets():
            with self.subTest(preset=name):
                cmds.file(new=True, force=True)
                builder.load_preset(name)
                self.assertEqual([issue for issue in builder.check() if issue['severity'] == 'error'], [])
                result = builder.build()
                self.assertEqual(result['missing_inputs'], [])


class TestSkeleton(MayaTestCase):
    """ Bind joints (module bind_joints) are driven by parent and scale constraints, unbuild restores their pose. """

    JOINTS = (('upperarm_l', (17.0, 145.0, -2.0)), ('lowerarm_l', (44.0, 145.0, -6.0)), ('hand_l', (70.0, 145.0, -2.0)))

    def setUp(self):
        super(TestSkeleton, self).setUp()
        # referenced/imported skeletons live in a namespace, bind_joints names don't
        cmds.namespace(add='SK')
        cmds.select(clear=True)
        for joint_name, joint_position in self.JOINTS:
            cmds.joint(name='SK:' + joint_name, position=joint_position)
        self.joints = ['SK:' + joint_name for joint_name, _ in self.JOINTS]
        Limb = module_classes()['Limb']
        bind_joints = {'bone 01': 'upperarm_l', 'bone 02': 'lowerarm_l', 'bone 03': 'hand_l', 'fk wrist': 'finger_l'}
        builder.add_module(Limb, dict(builder.module_defaults(Limb), bind_joints=bind_joints))

    def test_joints_follow_the_rig(self):
        node_count = len(cmds.ls())
        bind_matrices = [cmds.xform(joint, query=True, matrix=True, worldSpace=True) for joint in self.joints]
        bind_pose = [cmds.getAttr(joint + '.r')[0] for joint in self.joints]
        result = builder.build()
        self.assertEqual(result['missing_joints'], ['finger_l'])
        for joint, matrix in zip(self.joints, bind_matrices):
            self.assertTrue(cmds.objExists(joint.split(':')[1] + '_cns'))
            self.assertTrue(cmds.objExists(joint.split(':')[1] + '_scns'))
            # offsets are maintained, building doesn't move the skeleton
            self.assertMatricesClose(cmds.xform(joint, query=True, matrix=True, worldSpace=True), matrix, msg=joint)

        cmds.setAttr('global_ctrl.translateZ', 50)
        cmds.setAttr('global_ctrl.rotateY', 30)
        for i, joint in enumerate(self.joints, 1):
            self.assertVectorsClose(position(joint), position('arm_{:02d}_l_ikfk_srt'.format(i)), msg=joint)

        builder.unbuild()
        self.assertEqual(len(cmds.ls()), node_count)
        for joint, matrix, rotate in zip(self.joints, bind_matrices, bind_pose):
            self.assertMatricesClose(cmds.xform(joint, query=True, matrix=True, worldSpace=True), matrix, msg=joint)
            self.assertVectorsClose(cmds.getAttr(joint + '.r')[0], rotate, msg=joint)

    def test_root_joint_follows_the_root_control(self):
        node_count = len(cmds.ls())
        cmds.select(clear=True)
        root = cmds.joint(name='SK:root', position=(0.0, 0.0, 0.0))
        cmds.parent('SK:upperarm_l', root)
        result = builder.build()
        self.assertTrue(cmds.objExists('root_cns') and cmds.objExists('root_scns'))
        self.assertEqual(result['missing_joints'], ['finger_l'])
        cmds.setAttr('root_ctrl.translateX', 12.0)
        self.assertVectorsClose(position(root), [12.0, 0.0, 0.0])
        builder.unbuild()
        self.assertVectorsClose(position(root), [0.0, 0.0, 0.0])
        self.assertEqual(len(cmds.ls()), node_count + 1)

    def test_root_joint_bound_by_a_module(self):
        """ A module binding the root joint wins over the root control. """
        cmds.select(clear=True)
        cmds.joint(name='SK:root')
        Generic = module_classes()['Generic']
        builder.add_module(Generic, dict(builder.module_defaults(Generic), name='prop', bind_joints={'control': 'root'}))
        builder.build()
        targets = cmds.parentConstraint('root_cns', query=True, targetList=True)
        self.assertEqual(targets, [builder.module_outputs(builder.find_module('prop'))['control']])

    def test_several_root_joints_are_skipped(self):
        cmds.select(clear=True)
        cmds.joint(name='SK:root')
        cmds.select(clear=True)
        cmds.joint(name='root')
        builder.build()
        self.assertFalse(cmds.objExists('root_cns'))

    def test_joint_bound_twice(self):
        Clavicle = module_classes()['Clavicle']
        builder.add_module(Clavicle, dict(builder.module_defaults(Clavicle), bind_joints={'control': 'upperarm_l'}))
        node_count = len(cmds.ls())
        with self.assertRaises(ValueError):
            builder.build()
        self.assertEqual(len(cmds.ls()), node_count)

    def test_ambiguous_joint_name(self):
        cmds.select(clear=True)
        cmds.joint(name='upperarm_l')
        with self.assertRaises(ValueError):
            builder.build()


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
        self.add('Limb', **builder.module_defaults(self.classes['Limb'], 'leg'))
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

    def test_presets(self):
        Limb = self.classes['Limb']
        self.assertEqual(builder.module_presets(Limb), ['arm', 'leg'])
        self.assertEqual(builder.module_presets(self.classes['Wing']), ['default'])
        self.assertEqual(builder.module_defaults(Limb, 'arm'), builder.module_defaults(Limb))
        leg = builder.module_defaults(Limb, 'leg')
        self.assertEqual((leg['name'], leg['fk_names'], leg['isLeg'], leg['ikfk']),
                         ('leg_l', ['thigh', 'calf', 'foot'], True, 'global_ctrl.l_leg'))
        self.assertEqual(leg['inputs'], {'input_fk': 'pelvis_ctrl', 'polevector': 'main_space',
                                         'input_ik': 'foot_l_ankle_srt', 'input_footroll': 'foot_l_ik_ctrl'})
        self.assertEqual(list(leg['spaces']), ['body', 'global', 'foot'])
        # presets are copies
        leg['inputs']['input_fk'] = 'x'
        self.assertEqual(Limb.PRESETS['leg']['inputs']['input_fk'], 'pelvis_ctrl')
        # the leg guide only stores what differs from the defaults, and mirrors
        root = self.add('Limb', **builder.module_defaults(Limb, 'leg'))
        self.assertEqual(guide.module_kwargs(builder.mirror_module(root))['inputs']['input_ik'], 'foot_r_ankle_srt')

    def test_preset_guides(self):
        Digit, Limb = self.classes['Digit'], self.classes['Limb']
        self.assertEqual(builder.module_presets(Digit), ['thumb', 'index', 'middle', 'ring', 'pinky'])
        self.assertEqual(builder.module_defaults(Digit, 'thumb')['name'], 'thumb_l')
        self.assertTrue(builder.module_defaults(Digit, 'thumb')['is_thumb'])
        self.assertNotIn('guide', builder.module_defaults(Digit, 'ring'))
        # positions from the preset, mirrored on the right side
        root = builder.add_module(Digit, builder.module_defaults(Digit, 'pinky'), preset='pinky')
        expected = Digit.PRESETS['pinky']['guide']['positions']['digit_02']
        self.assertVectorsClose(position('pinky_l_digit_02_guide'), expected)
        builder.mirror_module(root)
        self.assertVectorsClose(position('pinky_r_digit_02_guide'), [-expected[0]] + list(expected[1:]))
        leg = builder.add_module(Limb, builder.module_defaults(Limb, 'leg'), preset='leg')
        self.assertVectorsClose(position('leg_l_bone02_guide'), Limb.PRESETS['leg']['guide']['positions']['bone02'])
        self.assertEqual(guide.get_guide_data(leg)['guide_options']['up_fallback'], '+z')

    def test_up_fallback_option(self):
        """ A straight limb bends toward its up fallback (+y of the bones). """
        Limb = self.classes['Limb']
        straight = {'bone01': [10, 100, 0], 'bone02': [30, 100, 0], 'bone03': [50, 100, 0]}
        for name, fallback in (('armA_l', '-z'), ('armB_l', '+y')):
            root = builder.add_module(Limb, dict(builder.module_defaults(Limb), name=name),
                                      guide_options={'positions': straight, 'up_fallback': fallback})
            matrix = guide.module_from_guide(root).module_matrices['bone02']
            self.assertVectorsClose(axis(matrix, '+y'), guide.AXIS_VECTORS[fallback], msg=name)


class TestControlShapes(MayaTestCase):
    """ Control shapes edited on the built rig survive unbuild/build and are saved with the guides. """

    def setUp(self):
        super(TestControlShapes, self).setUp()
        classes = module_classes()
        builder.add_module(classes['Clavicle'], dict(builder.module_defaults(classes['Clavicle']),
                                                     inputs={'clavicle': 'global_ctrl'}))
        builder.add_module(classes['Generic'], dict(builder.module_defaults(classes['Generic']), name='prop'))
        builder.build()

    def cvs(self, ctrl):
        shape_node = cmds.listRelatives(ctrl, shapes=True, fullPath=True)[0]
        return [list(cv) for cv in cmds.getAttr(shape_node + '.cv[*]')]

    def edit_clavicle(self):
        """ Scales the clavicle control CVs, colors it red, thicker line. """
        shape_node = cmds.listRelatives('clavicle_l_ctrl', shapes=True, fullPath=True)[0]
        cmds.scale(2, 2, 2, shape_node + '.cv[*]', relative=True, objectCenterPivot=True)
        cmds.setAttr(shape_node + '.overrideColor', 13)
        cmds.setAttr(shape_node + '.lineWidth', 5)
        return self.cvs('clavicle_l_ctrl')

    def test_unbuild_keeps_the_shapes(self):
        edited = self.edit_clavicle()
        builder.unbuild()
        node_count = len(cmds.ls())
        self.assertIn('clavicle_l_ctrl', builder.control_shapes())
        result = builder.build()
        self.assertIn('clavicle_l_ctrl', result['control_shapes'])
        for a, b in zip(self.cvs('clavicle_l_ctrl'), edited):
            self.assertVectorsClose(a, b)
        shape_node = cmds.listRelatives('clavicle_l_ctrl', shapes=True)[0]
        self.assertEqual(cmds.getAttr(shape_node + '.overrideColor'), 13)
        self.assertEqual(cmds.getAttr(shape_node + '.lineWidth'), 5)
        builder.unbuild()
        self.assertEqual(len(cmds.ls()), node_count)

    def test_replaced_curve(self):
        """ A control given another curve (other CV count) gets it back, unbuild removes everything. """
        circle = cmds.circle(sections=12, radius=7, constructionHistory=False)[0]
        old_shape = cmds.listRelatives('prop_ctrl', shapes=True, fullPath=True)
        cmds.parent(cmds.listRelatives(circle, shapes=True, fullPath=True)[0], 'prop_ctrl', shape=True, relative=True)
        cmds.delete(old_shape, circle)
        edited = self.cvs('prop_ctrl')
        builder.unbuild()
        before = len(cmds.ls())
        builder.build()
        self.assertEqual(len(self.cvs('prop_ctrl')), len(edited))
        for a, b in zip(self.cvs('prop_ctrl'), edited):
            self.assertVectorsClose(a, b)
        self.assertEqual(cmds.listRelatives('prop_ctrl', shapes=True), ['prop_ctrlShape'])
        builder.unbuild()
        self.assertEqual(len(cmds.ls()), before)

    def test_saved_with_the_guides(self):
        edited = self.edit_clavicle()
        file_path = os.path.join(tempfile.mkdtemp(), 'guides.json')
        builder.save(file_path)
        with open(file_path) as guide_file:
            self.assertIn('clavicle_l_ctrl', json.load(guide_file)['control_shapes'])
        cmds.file(new=True, force=True)
        builder.load(file_path)
        builder.build()
        for a, b in zip(self.cvs('clavicle_l_ctrl'), edited):
            self.assertVectorsClose(a, b)

    def test_control_scale(self):
        """ The control scale scales the default and the stored shapes, live on a built rig and on build. """
        default = self.cvs('clavicle_l_ctrl')
        edited = self.edit_clavicle()
        prop_default = self.cvs('prop_ctrl')
        builder.set_rig_settings(control_scale=3.0)
        for a, b in zip(self.cvs('clavicle_l_ctrl'), edited):
            self.assertVectorsClose(a, [value * 3.0 for value in b])
        builder.unbuild()
        # shapes are stored without the control scale
        stored = builder.control_shapes()['clavicle_l_ctrl'][0]['positions']
        for a, b in zip(stored, edited):
            self.assertVectorsClose(a, b)
        builder.set_rig_settings(control_scale=2.0)
        builder.build()
        for a, b in zip(self.cvs('clavicle_l_ctrl'), edited):
            self.assertVectorsClose(a, [value * 2.0 for value in b])
        for a, b in zip(self.cvs('prop_ctrl'), prop_default):
            self.assertVectorsClose(a, [value * 2.0 for value in b])
        builder.unbuild()
        builder.clear_control_shapes()
        builder.build()
        for a, b in zip(self.cvs('clavicle_l_ctrl'), default):
            self.assertVectorsClose(a, [value * 2.0 for value in b])
        with self.assertRaises(ValueError):
            builder.set_rig_settings(control_scale=0.0)

    def test_changed_shape_options_win(self):
        """ A module shape option change replaces the stored shapes of its controls only, other edited
        shapes are kept. Guide placement doesn't outdate a stored shape. """
        edited = self.edit_clavicle()
        prop_default = self.cvs('prop_ctrl')
        builder.unbuild()
        cmds.move(5, 5, 5, guide.get_guide_nodes(builder.find_module('clavicle_l'))['clavicle'], relative=True)
        builder.build()
        for a, b in zip(self.cvs('clavicle_l_ctrl'), edited):
            self.assertVectorsClose(a, b)
        builder.unbuild()
        prop = builder.find_module('prop')
        builder.update_module(prop, dict(guide.module_kwargs(prop), shape_up='-z'))
        result = builder.build()
        self.assertEqual(result['outdated_shapes'], ['prop_ctrl'])
        self.assertNotIn('clavicle_l_ctrl', result['outdated_shapes'])
        self.assertTrue(any((om.MVector(a) - om.MVector(b)).length() > 1e-3
                            for a, b in zip(self.cvs('prop_ctrl'), prop_default)))
        for a, b in zip(self.cvs('clavicle_l_ctrl'), edited):
            self.assertVectorsClose(a, b)
        # the new default is stored on unbuild, the next build doesn't drop it
        builder.unbuild()
        self.assertEqual(builder.build()['outdated_shapes'], [])

    def test_reset(self):
        default = self.cvs('clavicle_l_ctrl')
        self.edit_clavicle()
        builder.unbuild()
        builder.clear_control_shapes()
        result = builder.build()
        self.assertEqual(result['control_shapes'], [])
        for a, b in zip(self.cvs('clavicle_l_ctrl'), default):
            self.assertVectorsClose(a, b)
