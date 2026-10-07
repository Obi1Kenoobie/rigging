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
        self.assertEqual(kwargs['spaces']['hand'], 'hand_01_r_ik_srt')
        # only what differs from the (left side) defaults is stored
        stored = guide.get_guide_data(mirror_root)['kwargs']
        self.assertNotIn('pv_distance', stored)
        self.assertIn('inputs', stored)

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
        self.assertMatricesClose(list(foot.module_matrices['foot_ik'])[:12], list(om.MMatrix())[:12])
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

    def test_rename(self):
        cls = module_classes()['GenericChain']
        root = builder.add_module(cls, dict(builder.module_defaults(cls), name='tail'), guide_options={'count': 4})
        builder.update_module(root, dict(guide.module_kwargs(root), name='tailB'))
        self.assertTrue(cmds.objExists('tailB_guide'))
        self.assertTrue(cmds.objExists('tailB_03_guide'))
        self.assertFalse(cmds.objExists('tail_guide'))
