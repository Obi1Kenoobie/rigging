"""Utilities: colors table, data_io import, python source health."""
import importlib
import os
import unittest
import warnings

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.utils import common, shape
from rigging.utils import globals as rig_globals
from rigging.tests.helpers import MayaTestCase

RIGGING_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestColors(MayaTestCase):

    def test_every_color_name_has_an_index(self):
        self.assertEqual(len(rig_globals.COLOR_INDEX), len(rig_globals.COLOR_STR))
        self.assertEqual(set(rig_globals.COLOR_STR), set(rig_globals.COLOR_STR_TO_INDEX))
        self.assertEqual(rig_globals.COLOR_STR_TO_INDEX['black'], 1)
        self.assertEqual(rig_globals.COLOR_STR_TO_INDEX['dark grey'], 2)

    def test_index_to_name(self):
        self.assertEqual(rig_globals.COLOR_INDEX_TO_STR[13], 'red')
        self.assertEqual(rig_globals.COLOR_INDEX_TO_STR[17], 'yellow')
        self.assertEqual(rig_globals.COLOR_INDEX_TO_STR[3], 'grey')

    def test_override_color_round_trip(self):
        node = cmds.createNode('transform')
        for name in rig_globals.COLOR_STR:
            common.set_override_color(node, color=name)
            expected = rig_globals.COLOR_INDEX_TO_STR[rig_globals.COLOR_STR_TO_INDEX[name]]
            self.assertEqual(common.get_override_color(node, asString=True), expected, name)


class TestImports(unittest.TestCase):

    def test_data_io_imports_without_user(self):
        from rigging.utils import data_io
        user = os.environ.pop('USER', None)
        try:
            importlib.reload(data_io)
            self.assertIn('Documents', data_io.DEFAULT_PATH)
        finally:
            if user is not None:
                os.environ['USER'] = user
            importlib.reload(data_io)

    def test_no_invalid_escape_sequences(self):
        """ Invalid escapes warn on python 3.12+ (Maya 2027) and will become errors. """
        problems = []
        for folder, _, files in os.walk(RIGGING_DIR):
            if '__pycache__' in folder:
                continue
            for file_name in files:
                if not file_name.endswith('.py'):
                    continue
                path = os.path.join(folder, file_name)
                with open(path, encoding='utf-8') as source_file:
                    source = source_file.read()
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter('always')
                    compile(source, path, 'exec')
                problems += ['{}:{} {}'.format(path, w.lineno, w.message) for w in caught]
        self.assertEqual(problems, [])


class TestMirrorShapes(MayaTestCase):
    """ Control shapes mirrored to the opposite side in world space (toolbar Mirror Control Shapes). """

    def setUp(self):
        super(TestMirrorShapes, self).setUp()
        from rigging.tests.test_modules import TestBipedBehaviour
        TestBipedBehaviour.build_biped()

    def world_cvs(self, ctrl):
        shape_node = cmds.listRelatives(ctrl, shapes=True, fullPath=True)[0]
        return [om.MVector(p) for p in shape.get_cv_positions(shape_node, world=True)]

    def assertMirrored(self, source, target):
        source_cvs, target_cvs = self.world_cvs(source), self.world_cvs(target)
        self.assertEqual(len(source_cvs), len(target_cvs))
        for a, b in zip(source_cvs, target_cvs):
            self.assertVectorsClose(om.MVector(-a.x, a.y, a.z), b, msg='{} > {}'.format(source, target))

    def edit(self, ctrl):
        shape_node = cmds.listRelatives(ctrl, shapes=True, fullPath=True)[0]
        cmds.scale(1.5, 0.5, 2, shape_node + '.cv[*]', relative=True, objectCenterPivot=True)
        cmds.move(1, 2, 3, shape_node + '.cv[0]', relative=True, worldSpace=True)

    def test_opposite_name(self):
        self.assertEqual(shape.opposite_name('foot_l_ik_ctrl'), 'foot_r_ik_ctrl')
        self.assertEqual(shape.opposite_name('|a|footHeel_r_ctrl'), 'footHeel_l_ctrl')
        self.assertEqual(shape.opposite_name('leg_lf_pv_ik_ctrl'), 'leg_rf_pv_ik_ctrl')
        self.assertIsNone(shape.opposite_name('pelvis_ctrl'))
        self.assertIsNone(shape.opposite_name('tail_01_ctrl'))

    def test_left_to_right_and_back(self):
        # the right foot IK control has a negative scale, the arm pole vector behavior mirrored axes
        for ctrl in ('foot_l_ik_ctrl', 'arm_l_pv_ik_ctrl', 'clavicle_l_ctrl'):
            self.edit(ctrl)
        targets = shape.mirror_selected(['foot_l_ik_ctrl', 'arm_l_pv_ik_ctrl', 'clavicle_l_ctrl'])
        self.assertEqual([target.split('|')[-1] for target in targets], ['foot_r_ik_ctrl', 'arm_r_pv_ik_ctrl', 'clavicle_r_ctrl'])
        for ctrl in ('foot_l_ik_ctrl', 'arm_l_pv_ik_ctrl', 'clavicle_l_ctrl'):
            self.assertMirrored(ctrl, shape.opposite_name(ctrl))
        self.edit('hand_r_ik_ctrl')
        cmds.select('hand_r_ik_ctrlShape')
        shape.mirror_selected()
        self.assertMirrored('hand_r_ik_ctrl', 'hand_l_ik_ctrl')

    def test_target_keeps_its_color_and_takes_the_topology(self):
        target_shape = cmds.listRelatives('clavicle_r_ctrl', shapes=True)[0]
        color = cmds.getAttr(target_shape + '.overrideColor')
        circle = cmds.circle(sections=16, radius=3, constructionHistory=False)[0]
        cmds.parent(cmds.listRelatives(circle, shapes=True)[0], 'clavicle_l_ctrl', shape=True, relative=True)
        cmds.delete(cmds.listRelatives('clavicle_l_ctrl', shapes=True, fullPath=True)[0], circle)
        shape.mirror('clavicle_l_ctrl')
        self.assertMirrored('clavicle_l_ctrl', 'clavicle_r_ctrl')
        self.assertEqual(cmds.getAttr(cmds.listRelatives('clavicle_r_ctrl', shapes=True)[0] + '.overrideColor'), color)

    def test_pairs_and_center_controls(self):
        """ Both sides selected: the first one is the source. Center controls are skipped. """
        self.edit('hand_r_ik_ctrl')
        targets = shape.mirror_selected(['hand_r_ik_ctrl', 'hand_l_ik_ctrl', 'body_ctrl'])
        self.assertEqual([target.split('|')[-1] for target in targets], ['hand_l_ik_ctrl'])
        self.assertMirrored('hand_r_ik_ctrl', 'hand_l_ik_ctrl')


class TestUtilityFixes(MayaTestCase):
    """ Fixes found while documenting parts/ and utils/. """

    def test_matrices_from_lists(self):
        from rigging.utils import math as rig_math
        values = list(rig_math.create_matrix(translation=[1, 2, 3], rotation=[10, 20, 30]))
        node = cmds.createNode('transform')
        rig_math.set_matrix(node, values, world=True)
        self.assertMatricesClose(rig_math.get_matrix(node), om.MMatrix(values))
        self.assertEqual(rig_math.matrix_to_list(values), values)
        self.assertMatricesClose(rig_math.to_tmatrix(values).asMatrix(), om.MMatrix(values))

    def test_vector_between_dags(self):
        from rigging.utils import math as rig_math
        start, end = cmds.createNode('transform'), cmds.createNode('transform')
        cmds.setAttr(start + '.t', 1, 0, 0)
        cmds.setAttr(end + '.t', 4, 2, 0)
        self.assertVectorsClose(rig_math.get_vector_between_dags(start, end), [3, 2, 0])

    def test_world_offset_parent_matrix(self):
        from rigging.utils import math as rig_math
        parent = cmds.createNode('transform')
        cmds.setAttr(parent + '.t', 5, 0, 0)
        cmds.setAttr(parent + '.r', 0, 45, 0)
        node = cmds.createNode('transform', parent=parent)
        cmds.setAttr(node + '.t', 1, 1, 1)
        world = rig_math.create_matrix(translation=[0, 10, 0], rotation=[0, 0, 90])
        rig_math.set_offset_parent_matrix(node, world, world=True)
        common.zero(node)
        self.assertMatricesClose(rig_math.get_matrix(node), world)

    def test_length_attribute_next_to_a_length_attribute(self):
        from rigging.parts.spline import add_length_attribute
        from rigging.utils import attribute
        curve = cmds.curve(name='tail_bones_crv', degree=1, point=[(0, 0, 0), (0, 10, 0)])
        ctrl = cmds.createNode('transform', name='tail_01_ctrl')
        attribute.add_attribute(ctrl, 'length', dv=1.0)
        add_length_attribute(curve, [ctrl])
        attr = [a for a in cmds.listAttr(ctrl, userDefined=True) if a.endswith('_length')][0]
        self.assertAlmostEqual(cmds.getAttr('{}.{}'.format(ctrl, attr)), 1.0)
        cmds.setAttr(curve + '.sy', 2)
        self.assertAlmostEqual(cmds.getAttr('{}.{}'.format(ctrl, attr)), 2.0)

    def test_skin_weights_round_trip(self):
        from rigging.utils import skin
        mesh = cmds.polyCube(name='box_geo', subdivisionsY=4, height=10, constructionHistory=False)[0]
        cmds.select(clear=True)
        joints = [cmds.joint(name='a_jnt', position=(0, -5, 0)), cmds.joint(name='b_jnt', position=(0, 5, 0))]
        skin_cluster = cmds.skinCluster(joints, mesh, toSelectedBones=True)[0]
        weights = skin.get_weights_dict(skin_cluster)
        cmds.delete(skin_cluster)
        cmds.setAttr('b_jnt.liw', True)
        skin.apply_weights(mesh, weights)
        self.assertFalse(cmds.getAttr('b_jnt.liw'))
        new_skin = cmds.ls(cmds.listHistory(mesh), type='skinCluster')[0]
        for vtx_id, vtx_weights in weights['weights'].items():
            for inf_id, value in vtx_weights.items():
                self.assertAlmostEqual(cmds.getAttr('{}.weightList[{}].weights[{}]'.format(new_skin, vtx_id, inf_id)),
                                       value, places=4)

    def test_aim_constraint_skip(self):
        from rigging.utils import connect
        target, driven = cmds.createNode('transform'), cmds.createNode('transform')
        cmds.setAttr(target + '.t', 5, 5, 5)
        connect.constraint(target, driven, type='aimConstraint', skip_rotate='xz', snap=True)
        self.assertFalse(cmds.listConnections(driven + '.rx', source=True, destination=False))
        self.assertFalse(cmds.listConnections(driven + '.rz', source=True, destination=False))
        self.assertTrue(cmds.listConnections(driven + '.ry', source=True, destination=False))

    def test_shape_file_with_several_curves(self):
        from unittest import mock
        curve = {'positions': [[0, 0, 0], [1, 0, 0]], 'knots': [0, 1], 'degree': 1, 'form': 1}
        data = {'shapes': {'aShape': curve, 'bShape': dict(curve, positions=[[0, 0, 0], [0, 1, 0]])}}
        with mock.patch.object(shape, 'import_shape', return_value=data):
            first = shape.create('prop_ctrl', shape_type='twoCurves')
        self.assertEqual(first, 'prop_ctrlShape')
        self.assertEqual(cmds.listRelatives('prop_ctrl', shapes=True), ['prop_ctrlShape', 'prop_ctrlShape1'])

    def test_aim_locator_from_two_points(self):
        from rigging.utils.utility import create_aim_locator
        a, b = cmds.createNode('transform', name='pa'), cmds.createNode('transform', name='pb')
        cmds.setAttr(b + '.t', 0, 0, 10)
        cmds.setAttr(a + '.t', 10, 0, 0)
        create_aim_locator([a, b], aim_axis='+z', up_axis='+y')
        locator = cmds.listRelatives(cmds.ls(type='locator')[0], parent=True)[0]
        matrix = om.MMatrix(cmds.xform(locator, query=True, matrix=True, worldSpace=True))
        self.assertVectorsClose(om.MVector(matrix[12], matrix[13], matrix[14]), [5, 0, 5])
        self.assertVectorsClose(om.MVector(matrix[8], matrix[9], matrix[10]), om.MVector(-10, 0, 10).normal())
        self.assertVectorsClose(om.MVector(matrix[4], matrix[5], matrix[6]), [0, 1, 0])
