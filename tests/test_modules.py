"""Rig modules built from their guides: orientation conventions, mirroring, build/unbuild, module features."""
import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.builder import builder
from rigging.guides import guide
from rigging.utils import math
from rigging.utils.rig import Rig
from rigging.tests.helpers import MayaTestCase, module_classes, position, axis, is_orthonormal, create_drivers

GUIDE_OPTIONS = {'Wing': {'feathers': {'primaries': 5, 'fingers': [2, 3]}}}
# module: [(guide key, aimed guide key, aim axis)] on the default guides
AIMS = {'BipedSpine': [('pelvis', 'spine_01', '+y'), ('spine_02', 'spine_03', '+y')],
        'BipedNeck': [('neck_01', 'neck_02', '+y')],
        'QuadrupedSpine': [('pelvis', 'chest', '+z')],
        'QuadrupedNeck': [('neck_base', 'base_tangent', '+z')],
        'ZLimb': [('bone01', 'bone02', '+x'), ('bone03', 'bone04', '+x')],
        'Foot': [('foot', 'ball', '-y')],
        'Digit': [('metacarpal', 'digit_01', '+x'), ('digit_01', 'digit_02', '+x')],
        'Wing': [('bone03', 'bone04', '+x')]}


class TestEveryModule(MayaTestCase):

    def test_every_module_has_a_guide_spec(self):
        missing = [name for name, cls in module_classes().items() if not builder.has_guide_spec(cls)]
        self.assertEqual(missing, [])

    def test_guides_build_and_unbuild(self):
        for name, cls in sorted(module_classes().items()):
            with self.subTest(module=name):
                cmds.file(new=True, force=True)
                kwargs = builder.module_defaults(cls)
                root = builder.add_module(cls, kwargs, guide_options=GUIDE_OPTIONS.get(name))
                module = guide.module_from_guide(root)
                matrices = module.module_matrices
                items = list(enumerate(matrices)) if isinstance(matrices, list) else \
                    [(key, value) for key, value in matrices.items() if key != 'feathers']
                for key, matrix in items:
                    self.assertTrue(is_orthonormal(matrix), '{} {}'.format(name, key))

                for key, target, aim in AIMS.get(name, []):
                    direction = (math.translation_from_matrix(matrices[target]) -
                                 math.translation_from_matrix(matrices[key])).normal()
                    self.assertVectorsClose(axis(matrices[key], aim), direction, msg='{} {} aim'.format(name, key))

                if guide.SIDE_TOKEN.search(kwargs['name']):
                    mirrored = guide.module_from_guide(builder.mirror_module(root)).module_matrices
                    specs = {spec['key']: spec for spec in module.guide_spec(**guide.get_guide_data(root)['guide_options'])}
                    for key, matrix in items:
                        if specs.get(key, {}).get('orient') != 'world':
                            self.assertMatricesClose(mirrored[key], guide.mirror_matrix(matrix), msg='{} {} mirror'.format(name, key))

                node_count = len(cmds.ls())
                result = builder.build()
                self.assertTrue(result['modules'] and builder.is_built())
                self.assertOutputsExist(root)
                builder.unbuild()
                self.assertEqual(len(cmds.ls()), node_count, '{} unbuild left nodes'.format(name))

    def assertOutputsExist(self, root):
        outputs = builder.module_outputs(root)
        name = guide.get_guide_data(root)['kwargs']['name']
        self.assertTrue(outputs, '{} declares no outputs'.format(name))
        missing = ['{}: {}'.format(label, node) for label, node in outputs.items() if not cmds.objExists(node)]
        self.assertEqual(missing, [], '{} outputs not created'.format(name))

    def test_outputs_follow_the_options(self):
        classes = module_classes()
        variants = [('Limb', {'name': 'leg_l', 'fk_names': ['upperleg', 'lowerleg', 'ankle'], 'isLeg': True,
                              'inputs': {'input_fk': 'a', 'polevector': 'b', 'input_ik': 'c', 'input_footroll': 'd'}}, None),
                    ('Limb', {'name': 'armB_r'}, None),
                    ('Digit', {'name': 'thumb_l', 'is_thumb': True}, None),
                    ('QuadrupedNeck', {'name': 'neckB', 'neck_controls': 3, 'bones_number': 7}, None),
                    ('QuadrupedSpine', {'name': 'back', 'bones_number': 3}, None),
                    ('GenericChain', {'name': 'antenna_l'}, {'count': 5}),
                    ('GenericSpline', {'name': 'whip', 'samples': 6}, {'count': 5}),
                    ('Tail', {'name': 'tailB', 'bones_number': 8}, {'count': 4}),
                    ('Tail', {'name': 'tailC', 'ik_layer': False}, None),
                    ('Foot', {'name': 'footFront_r'}, None),
                    ('Wing', {'name': 'wingB_r'}, None)]
        for cls_name, kwargs, options in variants:
            with self.subTest(module=kwargs['name']):
                cmds.file(new=True, force=True)
                cls = classes[cls_name]
                root = builder.add_module(cls, dict(builder.module_defaults(cls), **kwargs), guide_options=options)
                builder.build()
                self.assertOutputsExist(root)

    def test_wing_feathers_layout(self):
        cls = module_classes()['Wing']
        root = builder.add_module(cls, builder.module_defaults(cls), guide_options=GUIDE_OPTIONS['Wing'])
        feathers = guide.module_from_guide(root).module_matrices['feathers']
        self.assertEqual(list(feathers), ['primaries', 'fingers'])
        self.assertEqual(len(feathers['primaries']), 5)
        self.assertIsInstance(feathers['primaries'][0], om.MMatrix)
        self.assertEqual([len(chain) for chain in feathers['fingers']], [3, 3])

    def _full_rig(self, asset, modules):
        classes = module_classes()
        builder.set_rig_settings(asset_name=asset)
        for cls_name, kwargs in modules:
            cls = classes[cls_name]
            root = builder.add_module(cls, dict(builder.module_defaults(cls), **kwargs), guide_options=GUIDE_OPTIONS.get(cls_name))
            if guide.SIDE_TOKEN.search(guide.get_guide_data(root)['kwargs']['name']):
                builder.mirror_module(root)
        builder.build()
        self.assertTrue(builder.is_built())

    def test_biped_rig(self):
        leg = {'name': 'leg_l', 'fk_names': ['upperleg', 'lowerleg', 'ankle'], 'isLeg': True, 'ikfk': 'global_ctrl.l_leg',
               'inputs': {'input_fk': 'pelvis_ctrl', 'polevector': 'main_space', 'input_ik': 'foot_l_ik_ctrl',
                          'input_footroll': 'foot_l_ik_ctrl'},
               'spaces': {'body': 'body_ctrl', 'global': 'main_space', 'foot': 'foot_l_ik_ctrl'}}
        self._full_rig('chBiped', [('BipedSpine', {}), ('BipedNeck', {}), ('Head', {}), ('Clavicle', {}), ('Limb', {}),
                                   ('Hand', {}), ('Digit', {}), ('Digit', {'name': 'thumb_l', 'is_thumb': True}),
                                   ('Limb', leg), ('Foot', {})])

    def test_quadruped_rig(self):
        self._full_rig('chQuad', [('QuadrupedSpine', {}), ('QuadrupedNeck', {}), ('Head', {}), ('Tail', {'name': 'tail'}),
                                  ('ZLimb', {}), ('Wing', {})])


class TestFoot(MayaTestCase):

    def test_heel_and_tip_guides(self):
        cls = module_classes()['Foot']
        root = builder.add_module(cls, builder.module_defaults(cls))
        nodes = guide.get_guide_nodes(root)
        cmds.xform(nodes['heel'], translation=[11, 0.5, -9], worldSpace=True)
        cmds.xform(nodes['tip'], translation=[9, 0, 21], worldSpace=True)
        builder.mirror_module(root)
        builder.build()
        for side, sign in (('l', 1), ('r', -1)):
            self.assertVectorsClose(position('footHeel_{}_ctrl'.format(side)), [11 * sign, 0.5, -9])
            self.assertVectorsClose(position('footTip_{}_ctrl'.format(side)), [9 * sign, 0, 21])

    def test_offsets_without_heel_and_tip(self):
        Foot = module_classes()['Foot']

        class FootRig(Rig):
            def build(self):
                ankle, ball = math.create_matrix([10, 9, -2]), math.create_matrix([10, 2, 12])
                self.rig_modules = [Foot(matrices={'foot': ankle, 'foot_ik': ankle, 'ball': ball}).create()]

        FootRig('chFoot', ikfk=['l_leg'])
        aim = (om.MVector(10, 2, 12) - om.MVector(10, 9, -2)).normal()
        heel, tip = om.MVector(10, 9, -2) + aim * -6.0, om.MVector(10, 2, 12) + aim * 6.0
        self.assertVectorsClose(position('footHeel_l_ctrl'), [heel.x, 0, heel.z])
        self.assertVectorsClose(position('footTip_l_ctrl'), [tip.x, 0, tip.z])


class TestQuadrupedNeck(MayaTestCase):

    def setUp(self):
        super(TestQuadrupedNeck, self).setUp()
        self.cls = module_classes()['QuadrupedNeck']

    def _curve_fn(self, transform):
        shape = cmds.listRelatives(transform, shapes=True, fullPath=True)[0]
        return om.MFnNurbsCurve(om.MSelectionList().add(shape).getDagPath(0))

    def test_middle_controls_on_their_guides(self):
        root = builder.add_module(self.cls, dict(builder.module_defaults(self.cls), neck_controls=3))
        nodes = guide.get_guide_nodes(root)
        fn = self._curve_fn('neck_spline_guide_crv')
        targets = [om.MVector(fn.getPointAtParam(fn.findParamFromLength(fn.length() * t), om.MSpace.kWorld))
                   for t in (0.15, 0.3, 0.8)]
        for key, target in zip(['mid_01', 'mid_02', 'mid_03'], targets):
            cmds.xform(nodes[key], translation=list(target), worldSpace=True)
        # off the spline sideways: slides back onto it
        cmds.xform(nodes['mid_03'], translation=list(targets[2] + om.MVector(8, 0, 0)), worldSpace=True)
        builder.build()
        for ctrl, target in zip(['neck_01_ctrl', 'neck_02_ctrl', 'neck_03_ctrl'], targets):
            self.assertVectorsClose(position(ctrl), target, tolerance=0.5, msg=ctrl)
        bone = 'neck_03_bone_srt'
        before = position(bone)
        cmds.setAttr('neck_02_ctrl.tx', 5)
        self.assertGreater((position(bone) - before).length(), 0.1)

    def test_tangent_zeros_follow_the_curve(self):
        root = builder.add_module(self.cls, builder.module_defaults(self.cls))
        nodes = guide.get_guide_nodes(root)
        cmds.xform(nodes['end_tangent'], translation=[0, 135, 50], worldSpace=True)
        points = {key: position(nodes[key]) for key in ('neck_base', 'base_tangent', 'end_tangent', 'neck_end')}
        create_drivers('spineEnd_srt', 'head_ctrl')
        builder.build()
        for tag, origin, handle, sign in (('base', 'neck_base', 'base_tangent', 1), ('end', 'neck_end', 'end_tangent', -1)):
            zero = 'neck_{}_tangent_ctrl_zero'.format(tag)
            self.assertVectorsClose(position(zero), points[handle], msg=zero)
            tangent = ((points[handle] - points[origin]) * sign).normal()
            self.assertVectorsClose(axis(math.get_matrix(zero), '+z'), tangent, msg=zero)
            # auto aim off at rest
            self.assertVectorsClose(position('neck_{}_tangent_ctrl'.format(tag)), points[handle])

    def test_auto_aim_swings_the_tangents(self):
        builder.add_module(self.cls, builder.module_defaults(self.cls))
        create_drivers('spineEnd_srt', 'head_ctrl')
        builder.build()
        rest_handle = position('neck_base_tangent_ctrl') - position('neck_base_ctrl')
        end_rest = position('neck_end_srt')
        rest_angle = rest_handle.normal().angle((end_rest - position('neck_base_ctrl')).normal())
        cmds.setAttr('head_ctrl.t', 0, 30, 45)
        handle = position('neck_base_tangent_ctrl') - position('neck_base_ctrl')
        angle = handle.normal().angle((position('neck_end_srt') - position('neck_base_ctrl')).normal())
        self.assertLess(angle, rest_angle - 0.05)
        self.assertAlmostEqual(handle.length(), rest_handle.length(), delta=1e-2)
        cmds.setAttr('neck_base_ctrl.autoAim', 0)
        self.assertVectorsClose(position('neck_base_tangent_ctrl') - position('neck_base_ctrl'), rest_handle, tolerance=1e-2)

    def test_custom_name(self):
        # a second neck no longer collides: every node is named after the module
        builder.add_module(self.cls, builder.module_defaults(self.cls))
        builder.add_module(self.cls, dict(builder.module_defaults(self.cls), name='neckB'))
        builder.build()
        for name in ('neck', 'neckB'):
            for node in ('{}_base_ctrl', '{}_ctrl', '{}_base_tangent_ctrl', '{}_end_tangent_ctrl', '{}_03_bone_srt'):
                self.assertTrue(cmds.objExists(node.format(name)), node.format(name))


class TestSplineBones(MayaTestCase):

    def _check_bones_aim(self, prefix):
        bones = ['{}_{:02d}_bone_srt'.format(prefix, i) for i in range(1, 6)]
        for i, bone in enumerate(bones[:-1]):
            self.assertVectorsClose(axis(math.get_matrix(bone), '+z'), (position(bones[i + 1]) - position(bone)).normal(), msg=bone)

    def test_bones_aim_at_the_next_bone(self):
        classes = module_classes()
        for cls_name, prefix, ctrl in (('QuadrupedNeck', 'neck', 'neck_base_ctrl'), ('QuadrupedSpine', 'spine', 'chest_ctrl')):
            with self.subTest(module=cls_name):
                cmds.file(new=True, force=True)
                builder.add_module(classes[cls_name], builder.module_defaults(classes[cls_name]))
                builder.build()
                self._check_bones_aim(prefix)
                cmds.setAttr(ctrl + '.ty', 8)
                self._check_bones_aim(prefix)

    def test_quadruped_spine_custom_name(self):
        cls = module_classes()['QuadrupedSpine']
        builder.add_module(cls, dict(builder.module_defaults(cls), name='back'))
        builder.build()
        self.assertTrue(cmds.objExists('back_ctrl'))
        self.assertTrue(cmds.objExists('back_03_bone_srt'))
