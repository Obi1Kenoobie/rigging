"""Guide system: placement, orientation, mirroring, stored arguments, export/import."""
import json
import os
import tempfile

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.builder import builder
from rigging.guides import guide
from rigging.utils import math
from rigging.tests.helpers import MayaTestCase, module_classes, position, axis, is_orthonormal


class TestGuideOrientation(MayaTestCase):

    def setUp(self):
        super(TestGuideOrientation, self).setUp()
        self.Limb = module_classes()['Limb']

    def test_construction_does_not_build(self):
        self.Limb(name='arm_l', ikfk='global_ctrl.l_arm')
        self.assertFalse(cmds.objExists('arm_l_module'))

    def test_limb_aims_and_bends(self):
        arm = self.Limb(name='arm_l', ikfk='global_ctrl.l_arm')
        root = arm.guide()
        cmds.xform(guide.get_guide_nodes(root)['bone02'], translation=[44, 145, -12], worldSpace=True)
        arm.load_guide()
        matrices = arm.module_matrices
        for key in ('bone01', 'bone02', 'bone03'):
            self.assertTrue(is_orthonormal(matrices[key]), key)
        p1, p2 = math.translation_from_matrix(matrices['bone01']), math.translation_from_matrix(matrices['bone02'])
        self.assertVectorsClose(axis(matrices['bone01'], '+x'), (p2 - p1).normal())
        # +y toward the bend: the elbow was moved back
        self.assertGreater(axis(matrices['bone01'], '+y') * om.MVector(0, 0, -1), 0.9)
        # the last bone has nothing to aim at, it keeps its parent orientation
        self.assertMatricesClose(list(matrices['bone03'])[:12], list(matrices['bone02'])[:12])
        # children follow their parent guide
        self.assertVectorsClose(math.translation_from_matrix(matrices['bone03']), [70, 145, -8])

    def test_straight_limb_uses_the_fallback_up(self):
        arm = self.Limb(name='arm_l', ikfk='global_ctrl.l_arm')
        root = arm.guide()
        for i, key in enumerate(['bone01', 'bone02', 'bone03']):
            cmds.xform(guide.get_guide_nodes(root)[key], translation=[17 + 25 * i, 145, 0], worldSpace=True)
        arm.load_guide()
        self.assertGreater(axis(arm.module_matrices['bone01'], '+y') * om.MVector(0, 0, -1), 0.99)

    def test_mirror_is_behavior_mirrored(self):
        root = builder.add_module(self.Limb, builder.module_defaults(self.Limb))
        cmds.xform(guide.get_guide_nodes(root)['bone02'], translation=[40, 132, -9], worldSpace=True)
        left = guide.module_from_guide(root)
        right = guide.module_from_guide(guide.mirror_guide(root))
        for key in ('bone01', 'bone02', 'bone03'):
            self.assertMatricesClose(right.module_matrices[key], guide.mirror_matrix(left.module_matrices[key]), msg=key)


class TestGuideArguments(MayaTestCase):
    """ Guides store the arguments differing from the class defaults, mirroring flips the defaults. """

    def setUp(self):
        super(TestGuideArguments, self).setUp()
        self.Limb = module_classes()['Limb']

    def test_defaults_are_not_stored(self):
        root = builder.add_module(self.Limb, builder.module_defaults(self.Limb))
        self.assertEqual(guide.get_guide_data(root)['kwargs'], {'name': 'arm_l'})
        # the full arguments are still available
        kwargs = guide.module_kwargs(root)
        self.assertEqual(kwargs['ikfk'], 'global_ctrl.l_arm')
        self.assertEqual(kwargs['pv_distance'], 50.0)

    def test_overrides_are_stored(self):
        root = builder.add_module(self.Limb, dict(builder.module_defaults(self.Limb), stretch=True, pv_distance=30.0))
        self.assertEqual(guide.get_guide_data(root)['kwargs'], {'name': 'arm_l', 'stretch': True, 'pv_distance': 30.0})
        module = guide.module_from_guide(root)
        self.assertTrue(module.stretch)
        self.assertEqual(module.pv_distance, 30.0)

    def test_mirror_flips_the_defaults(self):
        root = builder.add_module(self.Limb, builder.module_defaults(self.Limb))
        mirror_root = guide.mirror_guide(root)
        kwargs = guide.module_kwargs(mirror_root)
        self.assertEqual(kwargs['name'], 'arm_r')
        self.assertEqual(kwargs['ikfk'], 'global_ctrl.r_arm')
        self.assertEqual(kwargs['inputs']['input_fk'], 'clavicle_r_ctrl')
        self.assertEqual(kwargs['spaces']['hand'], 'hand_r_ik_ctrl')
        # only what differs from the (left side) defaults is stored
        stored = guide.get_guide_data(mirror_root)['kwargs']
        self.assertNotIn('pv_distance', stored)
        self.assertIn('inputs', stored)

    def test_bind_joints_are_stored_and_mirrored(self):
        bind_joints = {'bone 01': 'upperarm_l', 'bone 02': 'lowerarm_l', 'bone 03': 'hand_l'}
        root = builder.add_module(self.Limb, dict(builder.module_defaults(self.Limb), bind_joints=bind_joints))
        self.assertEqual(guide.get_guide_data(root)['kwargs']['bind_joints'], bind_joints)
        self.assertEqual(guide.module_from_guide(root).bind_joints, bind_joints)
        mirror = guide.module_from_guide(guide.mirror_guide(root))
        self.assertEqual(mirror.bind_joints, {'bone 01': 'upperarm_r', 'bone 02': 'lowerarm_r', 'bone 03': 'hand_r'})

    def test_update_prunes_defaults(self):
        root = builder.add_module(self.Limb, dict(builder.module_defaults(self.Limb), stretch=True))
        root = builder.update_module(root, dict(guide.module_kwargs(root), stretch=False))
        self.assertEqual(guide.get_guide_data(root)['kwargs'], {'name': 'arm_l'})

    def test_old_guides_with_full_arguments_still_load(self):
        root = builder.add_module(self.Limb, builder.module_defaults(self.Limb))
        data = guide.get_guide_data(root)
        data['kwargs'] = guide.module_kwargs(root)
        cmds.setAttr('{}.{}'.format(root, guide.GUIDE_DATA_ATTR), json.dumps(data), type='string')
        module = guide.module_from_guide(root)
        self.assertEqual(module.name, 'arm_l')
        builder.update_module(root, guide.module_kwargs(root))
        self.assertEqual(guide.get_guide_data(root)['kwargs'], {'name': 'arm_l'})


class TestGuideFeatures(MayaTestCase):

    def test_virtual_guides(self):
        classes = module_classes()
        foot = guide.module_from_guide(builder.add_module(classes['Foot'], builder.module_defaults(classes['Foot'])))
        # world aligned, +z up and +y back (Foot.set_matrices())
        self.assertMatricesClose(list(foot.module_matrices['foot_ik'])[:12],
                                 list(math.create_matrix(rotation=[-90, 0, 0]))[:12])
        self.assertVectorsClose(math.translation_from_matrix(foot.module_matrices['foot_ik']),
                                math.translation_from_matrix(foot.module_matrices['foot']))
        spine = guide.module_from_guide(builder.add_module(classes['QuadrupedSpine'],
                                                           builder.module_defaults(classes['QuadrupedSpine'])))
        self.assertMatricesClose(spine.module_matrices['hip_r'], guide.mirror_matrix(spine.module_matrices['hip_l']))

    def test_preview_curve_follows_the_guides(self):
        cls = module_classes()['QuadrupedNeck']
        root = builder.add_module(cls, builder.module_defaults(cls))
        nodes = guide.get_guide_nodes(root)
        cmds.xform(nodes['end_tangent'], translation=[0, 135, 50], worldSpace=True)
        shape = cmds.listRelatives('neck_spline_guide_crv', shapes=True, fullPath=True)[0]
        cvs = [om.MVector(cv) for cv in cmds.getAttr(shape + '.cv[*]')]
        for cv, key in zip(cvs, ['neck_base', 'base_tangent', 'end_tangent', 'neck_end']):
            self.assertVectorsClose(cv, position(nodes[key]), msg=key)

    def test_export_import_round_trip(self):
        classes = module_classes()
        builder.set_rig_settings(asset_name='chTest')
        root = builder.add_module(classes['Limb'], builder.module_defaults(classes['Limb']))
        cmds.xform(guide.get_guide_nodes(root)['bone02'], translation=[40, 132, -9], worldSpace=True)
        builder.mirror_module(root)
        builder.add_module(classes['GenericChain'], dict(builder.module_defaults(classes['GenericChain']), name='tail'),
                           guide_options={'count': 5})
        saved = {module['name']: guide.module_from_guide(module['root']).module_matrices for module in builder.list_modules()}
        path = os.path.join(tempfile.mkdtemp(), 'guides.json')
        builder.save(path)

        cmds.file(new=True, force=True)
        builder.load(path)
        self.assertEqual(builder.rig_settings()['asset_name'], 'chTest')
        loaded = {module['name']: guide.module_from_guide(module['root']).module_matrices for module in builder.list_modules()}
        self.assertEqual(sorted(loaded), sorted(saved))
        for name, matrices in saved.items():
            if isinstance(matrices, dict):
                for key, matrix in matrices.items():
                    self.assertMatricesClose(loaded[name][key], matrix, msg='{} {}'.format(name, key))
            else:
                for a, b in zip(loaded[name], matrices):
                    self.assertMatricesClose(a, b, msg=name)

    def test_change_guide_count(self):
        """ Changing the guide count recreates the guide: kept guides keep their placement, new guides
        continue the chain last segment, the name and options are kept. """
        cls = module_classes()['Tail']
        root = builder.add_module(cls, dict(builder.module_defaults(cls), name='tail', stretch=False),
                                  guide_options={'count': 4})
        cmds.xform(root, translation=[0, 10, 0], worldSpace=True)
        nodes = guide.get_guide_nodes(root)
        cmds.xform(nodes['02'], translation=[0, 120, -100], worldSpace=True)
        cmds.xform(nodes['03'], translation=[0, 130, -120], worldSpace=True)
        placed = {key: position(node) for key, node in nodes.items()}

        root = builder.update_module(root, guide.module_kwargs(root), guide_options={'count': 6})
        self.assertEqual(guide.get_guide_data(root)['guide_options']['count'], 6)
        self.assertFalse(guide.module_kwargs(root)['stretch'])
        nodes = guide.get_guide_nodes(root)
        self.assertEqual(sorted(nodes), ['00', '01', '02', '03', '04', '05'])
        for key, value in placed.items():
            self.assertVectorsClose(position(nodes[key]), value, msg=key)
        self.assertVectorsClose(position(nodes['04']), [0, 140, -140])
        self.assertVectorsClose(position(nodes['05']), [0, 150, -160])
        self.assertEqual(len(guide.module_from_guide(root).module_matrices), 6)

        root = builder.update_module(root, guide.module_kwargs(root), guide_options={'count': 3})
        self.assertEqual(sorted(guide.get_guide_nodes(root)), ['00', '01', '02'])
        self.assertVectorsClose(position(guide.get_guide_nodes(root)['02']), placed['02'])
        self.assertEqual(guide.list_guides(), cmds.ls(root, long=True))
        # unchanged options don't recreate the guide
        uuid = cmds.ls(root, uuid=True)
        builder.update_module(root, guide.module_kwargs(root), guide_options={'count': 3})
        self.assertEqual(cmds.ls(root, uuid=True), uuid)

    def test_change_guide_options_keeps_preset_overrides(self):
        cls = module_classes()['GenericChain']
        root = builder.add_module(cls, dict(builder.module_defaults(cls), name='chain'),
                                  guide_options={'count': 3, 'up_fallback': '+z'})
        root = builder.update_module(root, guide.module_kwargs(root), guide_options={'count': 5})
        self.assertEqual(guide.get_guide_data(root)['guide_options'], {'count': 5, 'up_fallback': '+z'})
        self.assertEqual(builder.shown_guide_options(root), {'count': 5})

    def test_rename(self):
        cls = module_classes()['GenericChain']
        root = builder.add_module(cls, dict(builder.module_defaults(cls), name='tail'), guide_options={'count': 4})
        builder.update_module(root, dict(guide.module_kwargs(root), name='tailB'))
        self.assertTrue(cmds.objExists('tailB_guide'))
        self.assertTrue(cmds.objExists('tailB_03_guide'))
        self.assertFalse(cmds.objExists('tail_guide'))


class TestSampleGuides(MayaTestCase):
    """ Spline sample guides: bones start at the closest spline point to their guide. """

    def add_tail(self, **guide_options):
        cls = module_classes()['Tail']
        options = dict({'count': 4, 'sample_guides': True}, **guide_options)
        return builder.add_module(cls, dict(builder.module_defaults(cls), name='tail', inputs={'tail': 'global_ctrl'},
                                            bones_number=3), guide_options=options)

    def test_spread_along_the_chain(self):
        root = self.add_tail()
        nodes = guide.get_guide_nodes(root)
        self.assertEqual(sorted(key for key in nodes if key.startswith('sample')), ['sample_01', 'sample_02', 'sample_03'])
        self.assertVectorsClose(position(nodes['sample_01']), position(nodes['00']))
        self.assertVectorsClose(position(nodes['sample_02']), (position(nodes['00']) + position(nodes['03'])) / 2.0)
        self.assertVectorsClose(position(nodes['sample_03']), position(nodes['03']))
        # sample guides are helpers: no matrices, the tip guide aim is unchanged
        with_samples = guide.module_from_guide(root).module_matrices
        cmds.delete(root)
        plain = guide.module_from_guide(self.add_tail(sample_guides=False)).module_matrices
        self.assertEqual(len(with_samples), 4)
        for a, b in zip(with_samples, plain):
            self.assertMatricesClose(a, b)

    def test_bones_follow_their_guides(self):
        root = self.add_tail()
        nodes = guide.get_guide_nodes(root)
        start, end = position(nodes['00']), position(nodes['03'])
        targets = [start + (end - start) * fraction for fraction in (0.1, 0.25, 0.7)]
        for key, target in zip(['sample_01', 'sample_02', 'sample_03'], targets):
            # off the spline: the bone goes to the closest spline point
            cmds.xform(nodes[key], translation=list(target + om.MVector(0, 4, 0)), worldSpace=True)
        builder.build()
        for i, target in enumerate(targets):
            self.assertVectorsClose(position('tail_{:02d}_bone_srt'.format(i + 1)), target, tolerance=0.05)

    def test_snap_to_bind_joints(self):
        root = self.add_tail()
        joint = cmds.createNode('joint', name='tail_02_jnt')
        cmds.xform(joint, translation=[1, 2, 3], worldSpace=True)
        root = builder.update_module(root, dict(guide.module_kwargs(root), bind_joints={'bone 02': 'tail_02_jnt'}))
        self.assertTrue(builder.has_sample_guides(root))
        snapped, missing = builder.snap_sample_guides(root)
        self.assertEqual((snapped, missing), (['sample_02'], ['sample_01', 'sample_03']))
        self.assertVectorsClose(position(guide.get_guide_nodes(root)['sample_02']), [1, 2, 3])
        builder.spread_sample_guides(root)
        nodes = guide.get_guide_nodes(root)
        self.assertVectorsClose(position(nodes['sample_02']), (position(nodes['00']) + position(nodes['03'])) / 2.0)

    def test_bones_number_change_recreates_the_samples(self):
        root = self.add_tail()
        cmds.xform(guide.get_guide_nodes(root)['sample_01'], translation=[0, 1, 0], relative=True)
        moved = position(guide.get_guide_nodes(root)['sample_01'])
        root = builder.update_module(root, dict(guide.module_kwargs(root), bones_number=5))
        nodes = guide.get_guide_nodes(root)
        self.assertIn('sample_05', nodes)
        self.assertVectorsClose(position(nodes['sample_01']), moved)
        root = builder.update_module(root, guide.module_kwargs(root), guide_options={'count': 4, 'sample_guides': False})
        self.assertFalse(builder.has_sample_guides(root))

    def test_modules_build_with_sample_guides(self):
        classes = module_classes()
        for name in ('Tail', 'QuadrupedSpine', 'QuadrupedNeck', 'GenericSpline'):
            cls = classes[name]
            self.assertIn('sample_guides', builder.guide_option_defaults(cls), name)
            root = builder.add_module(cls, builder.module_defaults(cls), guide_options={'sample_guides': True})
            self.assertTrue(builder.has_sample_guides(root), name)
        builder.build()
