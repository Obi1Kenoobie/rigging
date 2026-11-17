"""Rig modules built from their guides: orientation conventions, mirroring, build/unbuild, module features."""
import math as pymath

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.builder import builder
from rigging.guides import guide
from rigging.utils import math
from rigging.utils.rig import Rig
from rigging.tests.helpers import MayaTestCase, module_classes, position, axis, is_orthonormal, create_drivers

GUIDE_OPTIONS = {'Wing': {'feathers': {'primaries': 5, 'fingers': [2, 3]}}}
# module: [(guide key, aimed guide key, aim axis)] on the default guides
AIMS = {'QuadrupedSpine': [('pelvis', 'chest', '+z')],
        'QuadrupedNeck': [('neck_base', 'base_tangent', '+z')],
        'ZLimb': [('bone01', 'bone02', '+x'), ('bone03', 'bone04', '+x')],
        'QuadrupedFrontLimb': [('bone01', 'bone02', '+x'), ('bone03', 'bone04', '+x')],
        'Foot': [('foot', 'ball', '-y')],
        'Hoof': [('fetlock', 'coffin', '-y'), ('coffin', 'toe', '-y')],
        'Digit': [('metacarpal', 'digit_01', '+x'), ('digit_01', 'digit_02', '+x')],
        'Wing': [('bone03', 'bone04', '+x')]}


def check_pole_vector_line(test, pv_ctrl, hinge, ikfk_attr):
    """ The pole vector control has a templated line from the hinge, following both and hidden in FK. """
    line = pv_ctrl.replace('_ctrl', '_line_crv')
    test.assertTrue(cmds.objExists(line), line)
    shape = cmds.listRelatives(line, shapes=True)[0]
    test.assertEqual(cmds.getAttr(shape + '.overrideDisplayType'), 1)
    cmds.move(3, 4, 5, pv_ctrl, relative=True, worldSpace=True)
    for i, node in enumerate([hinge, pv_ctrl]):
        test.assertVectorsClose(cmds.pointPosition('{}.cv[{}]'.format(line, i), world=True), position(node), msg=node)

    def visible():
        return all(cmds.getAttr(node + '.v') for node in cmds.ls(line, long=True)[0].split('|')[1:])
    test.assertTrue(visible(), line)
    cmds.setAttr(ikfk_attr, 0)
    test.assertFalse(visible(), line)


def degrees_between(a, b):
    """ Angle (degrees) between two rotations (om.MQuaternion). """
    dot = abs(a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w)
    return pymath.degrees(2.0 * pymath.acos(min(1.0, dot)))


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
                    ('QuadrupedFrontLimb', {'name': 'legFrontB_r', 'fk_names': ['upperarm', 'forearm', 'metacarpus', 'pastern']}, None),
                    ('Hoof', {'name': 'hoofBack_r'}, None),
                    ('Wing', {'name': 'wingB_r'}, None)]
        for cls_name, kwargs, options in variants:
            with self.subTest(module=kwargs['name']):
                cmds.file(new=True, force=True)
                cls = classes[cls_name]
                root = builder.add_module(cls, dict(builder.module_defaults(cls), **kwargs), guide_options=options)
                builder.build()
                self.assertOutputsExist(root)

    def test_bind_targets(self):
        Limb = module_classes()['Limb']
        arm = Limb(bind_joints={'bone 01': 'upperarm_l', 'bone 03': ['hand_l', 'wrist_l']})
        self.assertEqual(arm.bind_targets(), {'upperarm_l': 'arm_01_l_ikfk_srt', 'hand_l': 'arm_03_l_ikfk_srt',
                                              'wrist_l': 'arm_03_l_ikfk_srt'})
        # not passed to build()
        self.assertNotIn('bind_joints', arm.build_kwargs)
        with self.assertRaises(ValueError):
            Limb(bind_joints={'bone 04': 'hand_l'}).bind_targets()
        with self.assertRaises(ValueError):
            Limb(bind_joints={'bone 01': 'hand_l', 'bone 03': 'hand_l'}).bind_targets()

    def test_every_preset_builds(self):
        for name, cls in sorted(module_classes().items()):
            for preset in cls.PRESETS:
                with self.subTest(module=name, preset=preset):
                    cmds.file(new=True, force=True)
                    root = builder.add_module(cls, builder.module_defaults(cls, preset), preset=preset)
                    module = guide.module_from_guide(root)
                    for key, matrix in module.module_matrices.items():
                        self.assertTrue(is_orthonormal(matrix), '{} {}'.format(preset, key))
                    if guide.SIDE_TOKEN.search(module.name):
                        builder.mirror_module(root)
                    builder.build()
                    self.assertOutputsExist(root)

    def test_free_biped_guides(self):
        """ Spine, neck and head use the guide locators orientation, the guides above follow a rotation. """
        classes = module_classes()
        roots = {name: builder.add_module(classes[name], builder.module_defaults(classes[name]))
                 for name in ('BipedSpine', 'BipedNeck', 'Head')}
        for name, root in roots.items():
            for key, matrix in guide.module_from_guide(root).module_matrices.items():
                self.assertMatricesClose(list(matrix)[:12], list(om.MMatrix())[:12], msg='{} {}'.format(name, key))
        nodes = guide.get_guide_nodes(roots['BipedSpine'])
        self.assertFalse(cmds.getAttr(nodes['spine_02'] + '.rx', lock=True))
        cmds.setAttr(nodes['spine_02'] + '.rx', 20)
        matrices = guide.module_from_guide(roots['BipedSpine']).module_matrices
        self.assertMatricesClose(list(matrices['spine_03'])[:12], list(math.create_matrix(rotation=[20, 0, 0]))[:12])
        self.assertMatricesClose(list(matrices['spine_01'])[:12], list(om.MMatrix())[:12])
        cmds.setAttr(guide.get_guide_nodes(roots['Head'])['head'] + '.ry', 15)
        head = guide.module_from_guide(roots['Head']).module_matrices['head']
        self.assertMatricesClose(list(head)[:12], list(math.create_matrix(rotation=[0, 15, 0]))[:12])

    def test_wing_feathers_layout(self):
        cls = module_classes()['Wing']
        root = builder.add_module(cls, builder.module_defaults(cls), guide_options=GUIDE_OPTIONS['Wing'])
        feathers = guide.module_from_guide(root).module_matrices['feathers']
        self.assertEqual(list(feathers), ['primaries', 'fingers'])
        self.assertEqual(len(feathers['primaries']), 5)
        self.assertIsInstance(feathers['primaries'][0], om.MMatrix)
        self.assertEqual([len(chain) for chain in feathers['fingers']], [3, 3])

    def test_wing_feather_outputs(self):
        """ Feather/finger items are outputs, so their joints can be bound. """
        cls = module_classes()['Wing']
        root = builder.add_module(cls, builder.module_defaults(cls), guide_options=GUIDE_OPTIONS['Wing'])
        outputs = guide.module_from_guide(root).outputs()
        labels = ['primaries 01', 'primaries 05', 'fingers 01 01', 'fingers 01 02', 'fingers 01 end', 'fingers 02 end']
        for label in labels:
            self.assertIn(label, outputs)
        self.assertNotIn('fingers 01 03', outputs)
        builder.build()
        for label in labels:
            self.assertTrue(cmds.objExists(outputs[label]), label)

    def test_wing_ik_hand_mirror_behaviour(self):
        """ Same values on both IK hand controls give mirrored wings, like the Hand module IK control. """
        cls = module_classes()['Wing']
        builder.mirror_module(builder.add_module(cls, builder.module_defaults(cls), guide_options=GUIDE_OPTIONS['Wing']))
        builder.build()
        world = lambda node: om.MMatrix(cmds.xform(node, q=True, ws=True, m=True))
        left, right = world('wingHand_l_ik_ctrl'), world('wingHand_r_ik_ctrl')
        for axis_name in ('+x', '+y', '+z'):
            left_axis = axis(left, axis_name)
            self.assertVectorsClose(axis(right, axis_name), [-left_axis.x, left_axis.y, left_axis.z], msg=axis_name)
        rest = world('wingHand_02_l_ikfk_srt')
        for side in 'lr':
            cmds.setAttr('global_ctrl.{}_wing'.format(side), 1)
            cmds.setAttr('wingHand_{}_ik_ctrl.translate'.format(side), -4.0, 3.0, 2.0)
            cmds.setAttr('wingHand_{}_ik_ctrl.rotate'.format(side), 10.0, 25.0, -15.0)
        self.assertGreater(max(abs(a - b) for a, b in zip(rest, world('wingHand_02_l_ikfk_srt'))), 1.0)
        for node in ('wing_02_{}_ikfk_srt', 'wingHand_01_{}_ikfk_srt', 'wingHand_02_{}_ikfk_srt', 'wing_01_{}_primaries_feather_ctrl'):
            self.assertMatricesClose(world(node.format('r')), guide.mirror_matrix(world(node.format('l'))), tolerance=1e-3,
                                     msg=node.format('r'))

    def test_wing_masters_aim_at_pole_vector(self):
        """ pv_aim_rows masters aim at the pole vector in IK, blended by aimPoleVector, rest pose kept. """
        cls = module_classes()['Wing']
        root = builder.add_module(cls, dict(builder.module_defaults(cls), pv_aim_rows=['fingers']),
                                  guide_options=GUIDE_OPTIONS['Wing'])
        rest = guide.module_from_guide(root).module_matrices['feathers']['fingers'][0][0]
        builder.build()
        master, item = 'wing_01_l_fingers_master_ctrl', 'wingFingersA_01_l_ctrl'
        self.assertMatricesClose(cmds.xform(item, q=True, ws=True, m=True), list(rest))

        def turn(weight, ikfk):
            cmds.setAttr(master + '.aimPoleVector', weight)
            cmds.setAttr('global_ctrl.l_wing', ikfk)
            before = om.MMatrix(cmds.getAttr(item + '_ofs.offsetParentMatrix'))
            cmds.setAttr('wing_l_pv_ik_ctrl.tx', 30)
            after = om.MMatrix(cmds.getAttr(item + '_ofs.offsetParentMatrix'))
            cmds.setAttr('wing_l_pv_ik_ctrl.tx', 0)
            return max(abs(a - b) for a, b in zip(list(before)[:12], list(after)[:12]))

        self.assertGreater(turn(1.0, 1), 1e-2)
        self.assertLess(turn(0.0, 1), 1e-6)
        self.assertLess(turn(1.0, 0), 1e-6)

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


class TestQuadrupedFrontLimb(MayaTestCase):
    """ QuadrupedFrontLimb and Hoof built from their default guides, both sides, in IK. """

    def setUp(self):
        super(TestQuadrupedFrontLimb, self).setUp()
        classes = module_classes()
        for cls_name in ('QuadrupedFrontLimb', 'Hoof'):
            root = builder.add_module(classes[cls_name], builder.module_defaults(classes[cls_name]))
            builder.mirror_module(root)
        builder.build()
        for side in 'lr':
            cmds.setAttr('global_ctrl.{}_legFront'.format(side), 1)

    def carpus(self, side):
        """ Carpus distance in front of the shoulder to fetlock line (+z), carpus angle (degrees). """
        shoulder, elbow, carpus, fetlock = [position('legFront_{:02d}_{}_ikfk_srt'.format(i, side)) for i in range(1, 5)]
        line = (shoulder - fetlock).normal()
        offset = (carpus - fetlock) - line * ((carpus - fetlock) * line)
        return offset.z, om.MAngle((carpus - elbow).angle(fetlock - carpus)).asDegrees()

    def test_pole_vector_lines(self):
        for side in 'lr':
            check_pole_vector_line(self, 'legFront_{}_pv_ik_ctrl'.format(side), 'legFront_02_{}_ik_jnt'.format(side),
                                   'global_ctrl.{}_legFront'.format(side))

    def test_hoof_drives_the_leg(self):
        for side in 'lr':
            cmds.move(0, 10, 0, 'hoofFront_{}_ik_ctrl'.format(side), relative=True, worldSpace=True)
            self.assertVectorsClose(position('legFront_04_{}_ikfk_srt'.format(side)), position('hoofFront_01_{}_ikfk_srt'.format(side)))
            self.assertVectorsClose(position('hoofFront_01_{}_ikfk_srt'.format(side)), [15.2 * (1 if side == 'l' else -1), 28.8, 56.4])

    def test_auto_carpus_flexes_forward(self):
        for side in 'lr':
            rest_offset, rest_angle = self.carpus(side)
            self.assertLess(rest_offset, 0.0, side)
            # hoof lifted up and back: the carpus ("knee") goes in front of the leg
            cmds.move(0, 25, -10, 'hoofFront_{}_ik_ctrl'.format(side), relative=True, worldSpace=True)
            offset, angle = self.carpus(side)
            self.assertGreater(offset, 10.0, side)
            self.assertGreater(angle, rest_angle + 45.0, side)
            # carpusFlex scales the flexion, autoCarpus off keeps the cannon at its rest angle to the aim
            cmds.setAttr('cannon_{}_ik_ctrl.carpusFlex'.format(side), 45.0)
            self.assertLess(self.carpus(side)[1], angle - 10.0, side)
            cmds.setAttr('cannon_{}_ik_ctrl.autoCarpus'.format(side), 0.0)
            self.assertLess(self.carpus(side)[0], 0.0, side)

    def test_auto_carpus_is_symmetric(self):
        for side in 'lr':
            cmds.setAttr('hoofFront_{}_ik_ctrl.translate'.format(side), 2.0, 15.0, -5.0)
            cmds.setAttr('hoofFront_{}_ik_ctrl.rotate'.format(side), 10.0, 5.0, 3.0)
        for i in range(1, 5):
            left, right = position('legFront_{:02d}_l_ikfk_srt'.format(i)), position('legFront_{:02d}_r_ikfk_srt'.format(i))
            self.assertVectorsClose(right, [-left.x, left.y, left.z], msg='bone {:02d}'.format(i))

    def test_leg_straightens_at_full_extension(self):
        cmds.move(0, -30, 0, 'hoofFront_l_ik_ctrl', relative=True, worldSpace=True)
        self.assertLess(self.carpus('l')[1], 1.0)

    def test_hoof_roll(self):
        for side in 'lr':
            roll, fetlock, coffin = 'hoofFront_roll_{}_ctrl'.format(side), 'hoofFront_01_{}_ikfk_srt'.format(side), 'hoofFront_02_{}_ikfk_srt'.format(side)
            fetlock_rest, coffin_rest = position(fetlock), position(coffin)
            # up to rollAngle the pastern rotates over the planted hoof
            cmds.setAttr(roll + '.rz', -20)
            self.assertGreater(position(fetlock).y - fetlock_rest.y, 1.0, side)
            self.assertVectorsClose(position(coffin), coffin_rest, msg=side)
            # then the hoof breaks over at the toe
            cmds.setAttr(roll + '.rz', -40)
            self.assertGreater(position(coffin).y - coffin_rest.y, 1.0, side)
            self.assertAlmostEqual(position(coffin).x, coffin_rest.x, delta=1e-3, msg=side)
            # rocks back on the heel
            cmds.setAttr(roll + '.rz', 20)
            self.assertGreater(position(coffin).y - coffin_rest.y, 0.3, side)
            cmds.setAttr(roll + '.rz', 0)

    def test_hoof_bank(self):
        for side, sign in (('l', 1.0), ('r', -1.0)):
            roll, coffin = 'hoofFront_roll_{}_ctrl'.format(side), 'hoofFront_02_{}_ikfk_srt'.format(side)
            rest = position(coffin)
            # positive on the outer rim, negative on the inner rim, the hoof lifts both ways
            for value, direction in ((20.0, 1.0), (-20.0, -1.0)):
                cmds.setAttr(roll + '.bank', value)
                self.assertGreater((position(coffin).x - rest.x) * sign * direction, 2.0, '{} {}'.format(side, value))
                self.assertGreater(position(coffin).y - rest.y, 0.5, '{} {}'.format(side, value))
            cmds.setAttr(roll + '.bank', 0.0)

    def test_pastern_control_sinks_the_fetlock(self):
        coffin_rest, fetlock_rest = position('hoofFront_02_l_ikfk_srt'), position('hoofFront_01_l_ikfk_srt')
        cmds.setAttr('hoofFront_pastern_l_ctrl.rz', 15)
        self.assertVectorsClose(position('hoofFront_02_l_ikfk_srt'), coffin_rest)
        moved = position('hoofFront_01_l_ikfk_srt')
        self.assertGreater((moved - fetlock_rest).length(), 1.0)
        self.assertAlmostEqual((moved - coffin_rest).length(), (fetlock_rest - coffin_rest).length(), delta=1e-3)


class TestQuadrupedFrontLimbFlipCarpus(MayaTestCase):

    def lifted_carpus(self, flip):
        """ Builds the default front legs and hooves (flip_carpus), lifts the hooves.

        Returns:
            dict: {side: (cannon IK control offset rotation, carpus distance in front of the leg)} at rest and lifted.
        """
        cmds.file(new=True, force=True)
        classes = module_classes()
        for cls_name, kwargs in (('QuadrupedFrontLimb', {'flip_carpus': flip}), ('Hoof', {})):
            cls = classes[cls_name]
            builder.mirror_module(builder.add_module(cls, dict(builder.module_defaults(cls), **kwargs)))
        builder.build()
        result = {}
        for side in 'lr':
            cmds.setAttr('global_ctrl.{}_legFront'.format(side), 1)
            values = []
            for move in (0.0, 1.0):
                # world space: up and back (the IK control axes are +z up, +y back)
                cmds.move(0.0, 25.0 * move, -10.0 * move, 'hoofFront_{}_ik_ctrl'.format(side), relative=True, worldSpace=True)
                shoulder, carpus, fetlock = [position('legFront_{:02d}_{}_ikfk_srt'.format(i, side)) for i in (1, 3, 4)]
                line = (shoulder - fetlock).normal()
                offset = (carpus - fetlock) - line * ((carpus - fetlock) * line)
                values.append((cmds.getAttr('cannon_{}_ik_ctrl_ofs.rz'.format(side)), offset.z))
            result[side] = values
        return result

    def test_flip_reverses_the_flex(self):
        default, flipped = self.lifted_carpus(False), self.lifted_carpus(True)
        for side in 'lr':
            (rest_rz, rest_offset), (lifted_rz, lifted_offset) = default[side]
            (flip_rest_rz, flip_rest_offset), (flip_lifted_rz, flip_lifted_offset) = flipped[side]
            # same rest pose
            self.assertAlmostEqual(flip_rest_rz, rest_rz, delta=1e-3, msg=side)
            self.assertAlmostEqual(flip_rest_offset, rest_offset, delta=1e-3, msg=side)
            # same flexion the other way: the carpus goes in front of the leg by default, behind with the flip
            self.assertGreater(abs(lifted_rz), 10.0, side)
            self.assertAlmostEqual(flip_lifted_rz, -lifted_rz, delta=1e-2, msg=side)
            self.assertGreater(lifted_offset, rest_offset + 5.0, side)
            self.assertLess(flip_lifted_offset, rest_offset - 5.0, side)


class TestQuadrupedFrontLimbStretch(MayaTestCase):
    """ Stretching QuadrupedFrontLimb, its attributes moved to the Hoof IK control built after it. """

    def setUp(self):
        super(TestQuadrupedFrontLimbStretch, self).setUp()
        classes = module_classes()
        for cls_name, kwargs in (('QuadrupedFrontLimb', {'stretch': True}), ('Hoof', {})):
            cls = classes[cls_name]
            builder.mirror_module(builder.add_module(cls, dict(builder.module_defaults(cls), **kwargs)))
        builder.build()
        for side in 'lr':
            cmds.setAttr('global_ctrl.{}_legFront'.format(side), 1)

    def bone(self, index, side='l'):
        return position('legFront_{:02d}_{}_ikfk_srt'.format(index, side))

    def test_attributes_on_the_hoof_control(self):
        for side in 'lr':
            hoof, cannon = 'hoofFront_{}_ik_ctrl'.format(side), 'cannon_{}_ik_ctrl'.format(side)
            for attr in ('stretch', 'upperLength', 'lowerLength', 'cannonLength'):
                self.assertIn(attr, cmds.listAttr(hoof, keyable=True) or [], '{}.{}'.format(hoof, attr))
                self.assertFalse(cmds.getAttr('{}.{}'.format(cannon, attr), keyable=True), '{}.{}'.format(cannon, attr))
            for ctrl in ('humerus', 'radius', 'cannon'):
                self.assertTrue(cmds.attributeQuery('length', node='{}_{}_fk_ctrl'.format(ctrl, side), exists=True))

    def test_rest_pose(self):
        for i, rest in enumerate([(16.4, 120.5, 65.9), (15.2, 92.3, 54.4), (15.2, 53.3, 58.2), (15.2, 18.8, 56.4)], 1):
            self.assertVectorsClose(self.bone(i), rest, msg='bone {:02d}'.format(i))

    def test_stretches_out_of_reach(self):
        # out of reach: the leg keeps reaching the hoof control, straight, the hoof stays on the leg end. Without
        # stretch the leg (and the hoof attached to it) stops short
        target = self.bone(4) + om.MVector(0, -40, 0)
        cmds.move(0, -40, 0, 'hoofFront_l_ik_ctrl', relative=True, worldSpace=True)
        self.assertVectorsClose(self.bone(4), target, tolerance=1e-2)
        self.assertVectorsClose(self.bone(4), position('hoofFront_01_l_ikfk_srt'), tolerance=1e-2)
        shoulder, elbow, carpus, fetlock = [self.bone(i) for i in range(1, 5)]
        self.assertLess(om.MAngle((carpus - elbow).angle(fetlock - carpus)).asDegrees(), 1.0)
        self.assertLess(om.MAngle((elbow - shoulder).angle(carpus - elbow)).asDegrees(), 1.0)
        cmds.setAttr('hoofFront_l_ik_ctrl.stretch', 0)
        self.assertGreater((self.bone(4) - target).length(), 10.0)
        self.assertVectorsClose(self.bone(4), position('hoofFront_01_l_ikfk_srt'), tolerance=1e-2)

    def test_segment_lengths(self):
        rest = [(self.bone(i + 1) - self.bone(i)).length() for i in range(1, 4)]
        fetlock = self.bone(4)
        for i, attr in enumerate(('upperLength', 'lowerLength', 'cannonLength')):
            cmds.setAttr('hoofFront_l_ik_ctrl.' + attr, 1.25)
            length = (self.bone(i + 2) - self.bone(i + 1)).length()
            self.assertAlmostEqual(length, rest[i] * 1.25, delta=1e-2, msg=attr)
            # the leg still ends on the hoof
            self.assertVectorsClose(self.bone(4), fetlock, tolerance=1e-2, msg=attr)
            cmds.setAttr('hoofFront_l_ik_ctrl.' + attr, 1.0)

    def test_longer_leg_straightens_at_its_new_length(self):
        """ The automatic carpus straightens the cannon at the leg length scaled by the length attributes. """
        def cannon_to_shoulder():
            return om.MAngle((self.bone(3) - self.bone(4)).angle(self.bone(1) - self.bone(4))).asDegrees()
        cmds.setAttr('hoofFront_l_ik_ctrl.stretch', 0)
        cmds.setAttr('hoofFront_l_ik_ctrl.cannonLength', 1.2)
        full_length = sum((self.bone(i + 1) - self.bone(i)).length() for i in range(1, 4))
        # past the rest leg length, short of the new one: the cannon isn't aligned with the shoulder yet (~1.4
        # degrees, a full length not following cannonLength would have aligned it, ~0.5 degrees: the default
        # guides aren't planar, only the hinge axis rest angle is removed)
        cmds.move(0, -4, 0, 'hoofFront_l_ik_ctrl', relative=True, worldSpace=True)
        self.assertLess((self.bone(1) - self.bone(4)).length(), full_length - 3.0)
        self.assertGreater(cannon_to_shoulder(), 1.0)
        # out of reach: the leg reaches its new full length, straight
        cmds.move(0, -20, 0, 'hoofFront_l_ik_ctrl', relative=True, worldSpace=True)
        self.assertAlmostEqual((self.bone(1) - self.bone(4)).length(), full_length, delta=1e-2)
        self.assertLess(cannon_to_shoulder(), 0.6)


class TestHoof(MayaTestCase):

    def test_pivot_guides(self):
        cls = module_classes()['Hoof']
        root = builder.add_module(cls, builder.module_defaults(cls))
        nodes = guide.get_guide_nodes(root)
        cmds.xform(nodes['heel'], translation=[16, 0.5, 56], worldSpace=True)
        cmds.xform(nodes['toe'], translation=[14, 0, 74], worldSpace=True)
        builder.mirror_module(root)
        builder.build()
        for side, sign in (('l', 1), ('r', -1)):
            self.assertVectorsClose(position('hoofFrontHeel_{}_ctrl'.format(side)), [16 * sign, 0.5, 56])
            self.assertVectorsClose(position('hoofFrontToe_{}_ctrl'.format(side)), [14 * sign, 0, 74])
            # IK control on the sole center, world aligned (+z up)
            sole = sum((position(nodes[key]) for key in ('heel', 'toe', 'bank_in', 'bank_out')), om.MVector()) / 4.0
            self.assertVectorsClose(position('hoofFront_{}_ik_ctrl'.format(side)), [sole.x * sign, sole.y, sole.z])
            self.assertVectorsClose(axis(math.get_matrix('hoofFront_{}_ik_ctrl'.format(side)), '+z'), [0, 1, 0])


class TestWolfExample(MayaTestCase):
    """ Wolf rig driving the wolf_test.ma skeleton (rigging/examples/wolf_example.py). """

    @classmethod
    def setUpClass(cls):
        from rigging.examples import wolf_example
        wolf_example.open_scene()
        cls.joints = cmds.ls(type='joint')
        cls.rest = {joint: position(joint) for joint in cls.joints}
        builder.set_rig_settings(asset_name='chWolf')
        wolf_example.add_guides()
        cls.result = builder.build()

    def setUp(self):
        # one build for the class, every test starts from the rest pose in IK
        for ctrl in builder.rig_controls():
            for attr in cmds.listAttr(ctrl, keyable=True) or []:
                plug = '{}.{}'.format(ctrl, attr)
                if cmds.getAttr(plug, settable=True) and cmds.attributeQuery(attr, node=ctrl, listDefault=True):
                    cmds.setAttr(plug, cmds.attributeQuery(attr, node=ctrl, listDefault=True)[0])
        for attr in builder.ikfk_attributes():
            cmds.setAttr('global_ctrl.' + attr, 1)

    def test_every_joint_is_bound(self):
        self.assertEqual(len(self.result['modules']), 17)
        self.assertEqual(self.result['missing_inputs'], [])
        self.assertEqual(self.result['missing_joints'], [])
        unbound = [joint for joint in self.joints if not cmds.listConnections(joint, type='parentConstraint', source=True, destination=False)]
        self.assertEqual(unbound, [])
        for joint in self.joints:
            self.assertVectorsClose(position(joint), self.rest[joint], msg=joint)

    def test_stretch_attributes_on_the_paw_controls(self):
        for side in 'lr':
            for paw, attrs in (('footFront_{}_ik_ctrl', ('stretch', 'upperLength', 'lowerLength', 'cannonLength')),
                               ('foot_{}_ik_ctrl', ('stretch', 'upperLength', 'lowerLength'))):
                keyable = cmds.listAttr(paw.format(side), keyable=True) or []
                for attr in attrs:
                    self.assertIn(attr, keyable, '{}.{}'.format(paw.format(side), attr))
            for ctrl in ('metacarpus_{}_ik_ctrl', 'humerus_{}_fk_ctrl', 'upperleg_{}_fk_ctrl'):
                ctrl = ctrl.format(side)
                attrs = ('autoCarpus', 'carpusFlex') if 'metacarpus' in ctrl else ('length',)
                for attr in attrs:
                    self.assertTrue(cmds.attributeQuery(attr, node=ctrl, exists=True), '{}.{}'.format(ctrl, attr))

    def test_body_moves_over_planted_paws(self):
        cmds.setAttr('body_ctrl.ty', -6.0)
        self.assertAlmostEqual(position('spine_02').y, self.rest['spine_02'].y - 6.0, delta=0.5)
        for joint in ('Fingers1_l', 'Fingers1_r', 'Toes1_l', 'Toes1_r', 'middle_03_l', 'MiddleToe3_r'):
            self.assertVectorsClose(position(joint), self.rest[joint], tolerance=1e-2, msg=joint)
        # the legs fold: the carpus and hock move
        self.assertGreater((position('hand_l') - self.rest['hand_l']).length(), 0.5)
        self.assertGreater((position('foot_l') - self.rest['foot_l']).length(), 0.5)

    def test_paw_roll_lifts_the_knuckle(self):
        for paw, knuckle, toe_tip in (('footFront', 'Fingers1', 'middle_03'), ('foot', 'Toes1', 'MiddleToe3')):
            for side in 'lr':
                cmds.setAttr('{}_roll_{}_ctrl.rz'.format(paw, side), -20)
                self.assertGreater(position('{}_{}'.format(knuckle, side)).y - self.rest['{}_{}'.format(knuckle, side)].y, 1.0)
                self.assertVectorsClose(position('{}_{}'.format(toe_tip, side)), self.rest['{}_{}'.format(toe_tip, side)],
                                        tolerance=1e-2, msg='{} {}'.format(paw, side))

    def test_legs_are_symmetric(self):
        for side in 'lr':
            for ctrl in ('footFront_{}_ik_ctrl', 'foot_{}_ik_ctrl'):
                cmds.setAttr(ctrl.format(side) + '.translate', 2.0, 8.0, -4.0)
                cmds.setAttr(ctrl.format(side) + '.rotate', 15.0, 5.0, -5.0)
        for joint in ('lowerarm', 'hand', 'Fingers1', 'middle_03', 'calf', 'foot', 'Toes1', 'MiddleToe3'):
            left, right = position(joint + '_l'), position(joint + '_r')
            self.assertVectorsClose(right, [-left.x, left.y, left.z], tolerance=1e-2, msg=joint)

    def test_tarsal_controls_dont_flip(self):
        """ The metacarpus/tarsal IK controls stay in the leg plane (shoulder, knuckle, pole vector) whatever the
        paw rotation: they used to flip when the paw rotated around several axes (aim without up vector). """
        def rotation(node):
            return om.MTransformationMatrix(math.get_matrix(node)).rotation(asQuaternion=True)
        for paw, ctrl, pv in (('footFront_{}_ik_ctrl', 'metacarpus_{}_ik_ctrl', 'legFront_{}_pv_ik_ctrl'),
                              ('foot_{}_ik_ctrl', 'tarsal_{}_ik_ctrl', 'leg_{}_pv_ik_ctrl')):
            for side in 'lr':
                paw_ctrl, tarsal, pole = paw.format(side), ctrl.format(side), pv.format(side)
                cmds.setAttr(paw_ctrl + '.rz', 30)
                previous = rotation(tarsal)
                for value in range(-180, 181, 4):
                    cmds.setAttr(paw_ctrl + '.rx', value)
                    current = rotation(tarsal)
                    self.assertLess(degrees_between(previous, current), 5.0, '{} rx {}'.format(tarsal, value))
                    previous = current
                cmds.setAttr(paw_ctrl + '.rotate', 0, 0, 0)
                # the pole vector swings it
                before = rotation(tarsal)
                cmds.setAttr(pole + '.tx', 20.0 if side == 'l' else -20.0)
                self.assertGreater(degrees_between(before, rotation(tarsal)), 5.0, tarsal)
                cmds.setAttr(pole + '.tx', 0.0)

    def test_neck_attributes_on_the_head_control(self):
        keyable = cmds.listAttr('head_ctrl', keyable=True) or []
        for attr in ('neck_stretch', 'neck_compress', 'neck_spline_scale', 'neck_spline_offset', 'autoAim', 'aimEaseIn'):
            self.assertIn(attr, keyable, attr)
            for ctrl in ('neck_base_ctrl', 'neck_ctrl'):
                self.assertFalse(cmds.getAttr('{}.{}'.format(ctrl, attr), keyable=True), '{}.{}'.format(ctrl, attr))
        cmds.setAttr('head_ctrl.autoAim', 0.5)
        self.assertAlmostEqual(cmds.getAttr('neck_base_ctrl.autoAim'), 0.5)

    def test_head_stays_on_the_neck(self):
        def rotation(node):
            return om.MTransformationMatrix(math.get_matrix(node)).rotation(asQuaternion=True)
        rest_rotation = rotation('head')
        cmds.setAttr('head_ctrl.translate', 0.0, 4.0, 12.0)
        cmds.setAttr('head_ctrl.rx', 25.0)
        # head joint on the last neck bone, rotated like the head control
        self.assertVectorsClose(position('head'), position('neck_03_bone_srt'), tolerance=1e-2)
        self.assertAlmostEqual(degrees_between(rest_rotation, rotation('head')), 25.0, delta=0.1)

    def test_head_and_tail(self):
        cmds.setAttr('head_ctrl.rx', 20)
        self.assertGreater((position('Jaw1') - self.rest['Jaw1']).length(), 2.0)
        cmds.setAttr('tail_01_ctrl.ry', 30)
        self.assertGreater((position('Tail03') - self.rest['Tail03']).length(), 10.0)


class TestHorseExample(MayaTestCase):
    """ Horse legs example driving the horse_test.ma skeleton (rigging/examples/horse_example.py). """

    def test_drives_the_skeleton(self):
        from rigging.examples import horse_example
        result = horse_example.build()
        self.assertEqual(len(result['modules']), 10)
        self.assertEqual(result['missing_joints'], [])
        joints = ['f_toe_L', 'f_hoof_R', 'forefoot_L', 'r_hoof_R', 'hind_foot_L']
        rest = {joint: position(joint) for joint in joints}
        for side in 'lr':
            cmds.setAttr('global_ctrl.{}_legFront'.format(side), 1)
            cmds.setAttr('global_ctrl.{}_legBack'.format(side), 1)
        for joint in joints:
            self.assertVectorsClose(position(joint), rest[joint], msg=joint)

        cmds.move(0, 20, -5, 'hoofFront_l_ik_ctrl', relative=True, worldSpace=True)
        cmds.move(0, 20, 0, 'hoofBack_r_ik_ctrl', relative=True, worldSpace=True)
        self.assertVectorsClose(position('f_toe_L'), rest['f_toe_L'] + om.MVector(0, 20, -5))
        self.assertGreater((position('forefoot_L') - rest['forefoot_L']).length(), 5.0)
        self.assertVectorsClose(position('r_hoof_R'), rest['r_hoof_R'] + om.MVector(0, 20, 0))

        builder.unbuild()
        for joint in joints:
            self.assertVectorsClose(position(joint), rest[joint], msg='{} unbuild'.format(joint))


class TestHead(MayaTestCase):

    def rotation(self, node):
        return om.MTransformationMatrix(math.get_matrix(node)).rotation(asQuaternion=True)

    def test_output_follows_the_position_input(self):
        cls = module_classes()['Head']
        create_drivers('neck_02_ctrl', 'neckEnd_srt')
        cmds.setAttr('neckEnd_srt.translate', 0.0, 160.0, 0.0)
        root = builder.add_module(cls, dict(builder.module_defaults(cls),
                                            inputs={'head': 'neck_02_ctrl', 'head_position': 'neckEnd_srt'}))
        self.assertEqual([issue['message'] for issue in builder.check([root]) if issue['severity'] == 'error'], [])
        builder.build()
        self.assertVectorsClose(position('head_srt'), [0.0, 160.0, 0.0])
        # the control translation doesn't move it, its rotation does
        cmds.setAttr('head_ctrl.translate', 5.0, 3.0, 8.0)
        cmds.setAttr('head_ctrl.rotate', 20.0, -10.0, 5.0)
        self.assertVectorsClose(position('head_srt'), [0.0, 160.0, 0.0])
        self.assertLess(degrees_between(self.rotation('head_srt'), self.rotation('head_ctrl')), 1e-3)
        # the position input does
        cmds.setAttr('neckEnd_srt.translate', 2.0, 158.0, 4.0)
        self.assertVectorsClose(position('head_srt'), [2.0, 158.0, 4.0])

    def test_output_without_position_input(self):
        """ Guides saved before the position input store the 'head' input only: the output follows the control. """
        cls = module_classes()['Head']
        create_drivers('neck_02_ctrl')
        root = builder.add_module(cls, dict(builder.module_defaults(cls), inputs={'head': 'neck_02_ctrl'}))
        self.assertEqual([issue['message'] for issue in builder.check([root]) if issue['severity'] == 'error'], [])
        builder.build()
        cmds.setAttr('head_ctrl.translate', 5.0, 3.0, 8.0)
        cmds.setAttr('head_ctrl.rotate', 20.0, -10.0, 5.0)
        self.assertMatricesClose(math.get_matrix('head_srt'), math.get_matrix('head_ctrl'))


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

    def test_attributes_on_another_control(self):
        """ ik_attr_obj: the neck attributes move to the head control, hidden on the neck controls. """
        builder.add_module(self.cls, dict(builder.module_defaults(self.cls), ik_attr_obj='head_ctrl'))
        create_drivers('spineEnd_srt', 'head_ctrl')
        builder.build()
        attrs = ['neck_stretch', 'neck_compress', 'neck_spline_scale', 'neck_spline_offset', 'autoAim', 'aimEaseIn']
        keyable = cmds.listAttr('head_ctrl', keyable=True) or []
        for attr in attrs:
            self.assertIn(attr, keyable, attr)
            for ctrl in ('neck_base_ctrl', 'neck_ctrl', 'neck_base_tangent_ctrl', 'neck_end_tangent_ctrl'):
                plug = '{}.{}'.format(ctrl, attr)
                self.assertFalse(cmds.getAttr(plug, keyable=True) or cmds.getAttr(plug, channelBox=True), plug)
        # tangents visibility stays on the neck controls
        self.assertTrue(cmds.getAttr('neck_base_ctrl.tangentsVisibility', keyable=True))
        # the head control drives the neck: auto aim off from it
        rest_handle = position('neck_base_tangent_ctrl') - position('neck_base_ctrl')
        cmds.setAttr('head_ctrl.t', 0, 30, 45)
        self.assertGreater((position('neck_base_tangent_ctrl') - position('neck_base_ctrl') - rest_handle).length(), 0.05)
        cmds.setAttr('head_ctrl.autoAim', 0)
        self.assertVectorsClose(position('neck_base_tangent_ctrl') - position('neck_base_ctrl'), rest_handle, tolerance=1e-2)
        # and the stretch: the end bone reaches the moved head with stretch on, not with stretch off
        cmds.setAttr('head_ctrl.neck_stretch', 1)
        stretched = position('neck_05_bone_srt')
        cmds.setAttr('head_ctrl.neck_stretch', 0)
        self.assertGreater((position('neck_05_bone_srt') - stretched).length(), 1.0)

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


class TestLimbStretchAttributes(MayaTestCase):
    """ IK stretch attributes on the hand and foot IK controls (ik_attr_obj), built before or after the limb. """

    def setUp(self):
        super(TestLimbStretchAttributes, self).setUp()
        classes = module_classes()
        # the hand is built before the arm (attributes added on it), the foot after the leg (proxy attributes)
        for cls_name, preset, kwargs in [('BipedSpine', None, {}), ('Clavicle', None, {}), ('Hand', None, {}),
                                         ('Limb', 'arm', {'stretch': True, 'ik_attr_obj': 'hand_l_ik_ctrl'}),
                                         ('Limb', 'leg', {'stretch': True, 'ik_attr_obj': 'foot_l_ik_ctrl'}),
                                         ('Foot', None, {})]:
            cls = classes[cls_name]
            root = builder.add_module(cls, dict(builder.module_defaults(cls, preset), **kwargs), preset=preset)
            if guide.SIDE_TOKEN.search(guide.get_guide_data(root)['kwargs']['name']):
                builder.mirror_module(root)
        builder.build()
        for side in 'lr':
            cmds.setAttr('global_ctrl.{}_arm'.format(side), 1)
            cmds.setAttr('global_ctrl.{}_leg'.format(side), 1)

    def test_attributes_on_the_ik_controls(self):
        for side in 'lr':
            for ik_ctrl, pv_ctrl in (('hand_{}_ik_ctrl', 'arm_{}_pv_ik_ctrl'), ('foot_{}_ik_ctrl', 'leg_{}_pv_ik_ctrl')):
                ik_ctrl, pv_ctrl = ik_ctrl.format(side), pv_ctrl.format(side)
                keyable = cmds.listAttr(ik_ctrl, keyable=True) or []
                for attr in ('stretch', 'upperLength', 'lowerLength'):
                    self.assertIn(attr, keyable, '{}.{}'.format(ik_ctrl, attr))
                    if cmds.attributeQuery(attr, node=pv_ctrl, exists=True):
                        self.assertFalse(cmds.getAttr('{}.{}'.format(pv_ctrl, attr), keyable=True))
                        self.assertFalse(cmds.getAttr('{}.{}'.format(pv_ctrl, attr), channelBox=True))

    def test_moved_attributes_drive_the_leg(self):
        knee = position('leg_02_l_ikfk_srt')
        cmds.setAttr('foot_l_ik_ctrl.upperLength', 1.3)
        self.assertGreater((position('leg_02_l_ikfk_srt') - knee).length(), 1.0)
        cmds.setAttr('foot_l_ik_ctrl.upperLength', 1.0)
        # out of reach: the stretching leg keeps reaching the foot control, without stretch it stops short
        cmds.move(0, 0, 40, 'foot_l_ik_ctrl', relative=True, worldSpace=True)
        self.assertVectorsClose(position('leg_03_l_ikfk_srt'), position('foot_l_ik_ctrl'), tolerance=1e-2)
        cmds.setAttr('foot_l_ik_ctrl.stretch', 0)
        self.assertGreater((position('leg_03_l_ikfk_srt') - position('foot_l_ik_ctrl')).length(), 1.0)

    def test_arm_stretch_from_the_hand_control(self):
        cmds.move(30, 0, 0, 'hand_l_ik_ctrl', relative=True, worldSpace=True)
        self.assertVectorsClose(position('arm_03_l_ikfk_srt'), position('hand_l_ik_ctrl'), tolerance=1e-2)
        cmds.setAttr('hand_l_ik_ctrl.stretch', 0)
        self.assertGreater((position('arm_03_l_ikfk_srt') - position('hand_l_ik_ctrl')).length(), 1.0)


class TestBipedBehaviour(MayaTestCase):
    """ Biped built from the default guides, behaving like the production biped rig (Male_SJPilot): no cycle
    between arm and hand, spaces that hold and follow on both sides, a foot roll pitching the foot. """

    @classmethod
    def build_biped(cls):
        classes = module_classes()
        # hand and leg before the clavicle and foot: their spaces are built on temporary inputs
        order = [('BipedSpine', None), ('Hand', None), ('Limb', 'arm'), ('Limb', 'leg'), ('Clavicle', None), ('Foot', None)]
        for cls_name, preset in order:
            module_cls = classes[cls_name]
            root = builder.add_module(module_cls, builder.module_defaults(module_cls, preset), preset=preset)
            if guide.SIDE_TOKEN.search(guide.get_guide_data(root)['kwargs']['name']):
                builder.mirror_module(root)
        builder.build()
        for side in 'lr':
            cmds.setAttr('global_ctrl.{}_arm'.format(side), 1)
            cmds.setAttr('global_ctrl.{}_leg'.format(side), 1)

    def setUp(self):
        super(TestBipedBehaviour, self).setUp()
        self.build_biped()

    def world(self, node):
        return om.MMatrix(cmds.xform(node, query=True, matrix=True, worldSpace=True))

    def space_attrs(self, ctrl):
        return [attr for attr in cmds.listAttr(ctrl, userDefined=True) or []
                if attr != 'SPACES' and cmds.getAttr('{}.{}'.format(ctrl, attr), type=True) in ('double', 'float')]

    def test_pole_vector_lines(self):
        for limb in ('arm', 'leg'):
            for side in 'lr':
                check_pole_vector_line(self, '{}_{}_pv_ik_ctrl'.format(limb, side), '{}_02_{}_ik_jnt'.format(limb, side),
                                       'global_ctrl.{}_{}'.format(side, limb))

    def test_arm_ik_follows_the_hand_control(self):
        """ The arm IK end is driven by the hand IK control, not by a hand node placed from the arm (cycle). """
        arm = guide.module_kwargs(builder.find_module('arm_l'))
        self.assertEqual(arm['inputs']['input_ik'], 'hand_l_ik_ctrl')
        before = position('arm_03_l_ikfk_srt')
        # toward the shoulder, the default arm is almost straight
        cmds.move(-10, -5, 0, 'hand_l_ik_ctrl', relative=True, worldSpace=True)
        self.assertVectorsClose(position('arm_03_l_ikfk_srt'), before + om.MVector(-10, -5, 0))

    def test_spaces_hold_on_both_sides(self):
        """ Switching any space on keeps the control in place (right side controls used to flip). """
        for side in 'lr':
            for ctrl in ['arm_{}_pv_ik_ctrl', 'leg_{}_pv_ik_ctrl', 'foot_{}_ik_ctrl', 'hand_{}_ik_ctrl']:
                ctrl = ctrl.format(side)
                rest = self.world(ctrl)
                for attr in self.space_attrs(ctrl):
                    cmds.setAttr('{}.{}'.format(ctrl, attr), 1)
                    self.assertMatricesClose(self.world(ctrl), rest, tolerance=1e-3, msg='{} {}'.format(ctrl, attr))
                    cmds.setAttr('{}.{}'.format(ctrl, attr), 0)

    def test_spaces_follow_drivers_built_later(self):
        for ctrl, space, driver in [('hand_l_ik_ctrl', 'clavicle', 'clavicle_l_ctrl'),
                                    ('hand_r_ik_ctrl', 'clavicle', 'clavicle_r_ctrl'),
                                    ('leg_l_pv_ik_ctrl', 'foot', 'foot_l_ik_ctrl'),
                                    ('arm_l_pv_ik_ctrl', 'hand', 'hand_l_ik_ctrl')]:
            cmds.setAttr('{}.{}'.format(ctrl, space), 1)
            before, driver_before = position(ctrl), position(driver)
            cmds.setAttr(driver + '.ty', cmds.getAttr(driver + '.ty') + 5)
            moved = position(driver) - driver_before
            self.assertGreater(moved.length(), 1.0, driver)
            self.assertVectorsClose(position(ctrl) - before, moved, msg='{} {} space'.format(ctrl, space))

    def test_foot_roll_pitches_the_foot(self):
        for side in 'lr':
            roll, ankle, ball = 'foot_roll_{}_ctrl'.format(side), 'foot_{}_ankle_srt'.format(side), 'foot_02_{}_ikfk_srt'.format(side)
            ankle_rest, ball_rest = position(ankle), position(ball)
            self.assertTrue(cmds.getAttr(roll + '.rx', lock=True) and cmds.getAttr(roll + '.ry', lock=True))
            # negative: rolls on the ball, the ankle goes up and the ball stays
            cmds.setAttr(roll + '.rz', -30)
            self.assertGreater(position(ankle).y - ankle_rest.y, 3.0, side)
            self.assertVectorsClose(position(ball), ball_rest, msg=side)
            # positive: rocks back on the heel, the ball goes up
            cmds.setAttr(roll + '.rz', 30)
            self.assertGreater(position(ball).y - ball_rest.y, 3.0, side)
            # a pitch: nothing moves sideways
            for value in (-60, 30):
                cmds.setAttr(roll + '.rz', value)
                self.assertAlmostEqual(position(ankle).x, ankle_rest.x, delta=1e-3, msg=side)
            cmds.setAttr(roll + '.rz', 0)

    def test_foot_ik_control_orientation(self):
        """ +z up, +y back, the right control behavior mirrored (negative y scale). """
        left, right = self.world('foot_l_ik_ctrl'), self.world('foot_r_ik_ctrl')
        self.assertVectorsClose(axis(left, '+z'), [0, 1, 0])
        self.assertVectorsClose(axis(left, '+y'), [0, 0, -1])
        self.assertVectorsClose(axis(right, '+z'), [0, 1, 0])
        self.assertVectorsClose(axis(right, '+x'), [-1, 0, 0])

    def test_hand_ik_control_mirror_behaviour(self):
        """ Same values on both IK hand controls give mirrored hands: the right control axes are the left ones
        mirrored (negative z scale), the hand output keeps its behavior mirrored orientation. """
        left, right = self.world('hand_l_ik_ctrl'), self.world('hand_r_ik_ctrl')
        for axis_name in ('+x', '+y', '+z'):
            left_axis = axis(left, axis_name)
            self.assertVectorsClose(axis(right, axis_name), [-left_axis.x, left_axis.y, left_axis.z], msg=axis_name)
        for ctrl in ('hand_l_ik_ctrl', 'hand_r_ik_ctrl'):
            cmds.setAttr(ctrl + '.translate', -4.0, 3.0, 2.0)
            cmds.setAttr(ctrl + '.rotate', 10.0, 25.0, -15.0)
        for left_node, right_node in (('hand_01_l_ikfk_srt', 'hand_01_r_ikfk_srt'), ('arm_03_l_ikfk_srt', 'arm_03_r_ikfk_srt')):
            self.assertMatricesClose(self.world(right_node), guide.mirror_matrix(self.world(left_node)), tolerance=1e-3,
                                     msg=right_node)

    def test_heel_and_tip_controls_oriented_like_the_ik_control(self):
        for side in 'lr':
            ik = self.world('foot_{}_ik_ctrl'.format(side))
            for ctrl in ('footHeel_{}_ctrl', 'footTip_{}_ctrl'):
                ctrl = ctrl.format(side)
                for axis_name in ('+x', '+y', '+z'):
                    self.assertVectorsClose(axis(self.world(ctrl), axis_name), axis(ik, axis_name),
                                            msg='{} {}'.format(ctrl, axis_name))

    def test_pivot_controls_move_the_foot_roll_pivots(self):
        """ The pivot control position (control space) is the foot roll pivot (its own space) on both sides. """
        for side in 'lr':
            for sub, pivot in (('Heel', 'heel'), ('Tip', 'tip')):
                pvt = 'foot{}_{}_pvt_ctrl'.format(sub, side)
                converter = cmds.listConnections(pvt + '.translate', destination=True, type='vectorProduct')[0]
                ofs = cmds.listConnections(converter + '.output', destination=True)[0]
                self.assertIn(pivot, ofs)
                cmds.setAttr(pvt + '.translate', 2.0, 1.0, -3.0)
                rotate_pivot = cmds.xform(ofs, query=True, rotatePivot=True, worldSpace=True)
                self.assertVectorsClose(rotate_pivot, position(pvt), msg=pvt)
                cmds.setAttr(pvt + '.translate', 0.0, 0.0, 0.0)
