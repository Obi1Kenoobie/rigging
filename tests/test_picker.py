"""Rig picker: names, scene rigs, picker files, mirror / flip / reset poses, IK/FK, capture projection, UI."""
import os
import shutil
import tempfile
import unittest
from unittest import mock

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.builder import builder
from rigging.picker import capture, data, pose
from rigging.tests.helpers import MayaTestCase


def build_biped():
    builder.load_preset('biped')
    return builder.build()['rig']


def world(node):
    return om.MMatrix(cmds.getAttr(node + '.worldMatrix[0]'))


def position(node):
    return om.MVector(cmds.xform(node, query=True, rotatePivot=True, worldSpace=True))


def mirrored(vector):
    return om.MVector(-vector.x, vector.y, vector.z)


class NameTest(unittest.TestCase):

    def test_side_and_mirror_name(self):
        self.assertEqual(pose.side('upperarm_l_fk_ctrl'), 'l')
        self.assertEqual(pose.side('ns:foot_bk1_r_ctrl'), 'r')
        self.assertEqual(pose.side('spine_01_ctrl'), '')
        self.assertEqual(pose.mirror_name('upperarm_l_fk_ctrl'), 'upperarm_r_fk_ctrl')
        self.assertEqual(pose.mirror_name('a:b:foot_bk1_r_ctrl'), 'a:b:foot_bk1_l_ctrl')
        self.assertEqual(pose.mirror_name('wing_lf2_ctrl'), 'wing_rf2_ctrl')
        self.assertEqual(pose.mirror_name('l_arm'), 'r_arm')
        # the namespace is never touched, center names unchanged
        self.assertEqual(pose.mirror_name('l:spine_01_ctrl'), 'l:spine_01_ctrl')
        self.assertEqual(pose.mirror_name('global_ctrl'), 'global_ctrl')

    def test_mirror_buttons(self):
        buttons = [data.new_button(x=10, w=20, label='L', controls=['hand_l_ik_ctrl', 'spine_01_ctrl'])]
        result = data.mirror_buttons(buttons, 100.0, pose.mirror_name)
        self.assertEqual(result[0]['x'], 170)
        self.assertEqual(result[0]['controls'], ['hand_r_ik_ctrl', 'spine_01_ctrl'])
        self.assertEqual(result[0]['label'], 'R')
        self.assertNotEqual(result[0]['id'], buttons[0]['id'])


class ProjectionTest(unittest.TestCase):

    def test_project_front(self):
        camera = capture.camera_for([-10, 0, -5, 10, 100, 5], view='front', size=(400, 800), padding=0.0)
        self.assertAlmostEqual(camera['ortho_width'], 50.0)  # height 100 * aspect 0.5
        x, y = capture.project(camera, (0, 50, 0))
        self.assertAlmostEqual(x, 200.0, places=4)
        self.assertAlmostEqual(y, 400.0, places=4)
        # +x (character left) is on the image right, up is up
        x, y = capture.project(camera, (10, 100, 3))
        self.assertAlmostEqual(x, 280.0, places=4)
        self.assertAlmostEqual(y, 0.0, places=4)

    def test_project_left(self):
        camera = capture.camera_for([-10, 0, -10, 10, 20, 10], view='left', size=(200, 200), padding=0.0)
        # camera on +x looking down -x: +z is on the image left
        x, _ = capture.project(camera, (0, 10, 10))
        self.assertAlmostEqual(x, 0.0, places=4)

    def test_relax(self):
        points = {'a': [0, 0], 'b': [0, 0], 'c': [1, 0], 'd': [100, 100]}
        result = capture.relax(points, 10.0)
        names = sorted(result)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                dx = abs(result[a][0] - result[b][0])
                dy = abs(result[a][1] - result[b][1])
                self.assertTrue(dx >= 10.0 - 1e-6 or dy >= 10.0 - 1e-6, '{} {} overlap'.format(a, b))
        self.assertEqual(result['d'], (100.0, 100.0))


class PickerFileTest(MayaTestCase):

    def setUp(self):
        super(PickerFileTest, self).setUp()
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder, True)
        patch = mock.patch.dict(os.environ, {data.PICKER_PATH_ENV: self.folder})
        patch.start()
        self.addCleanup(patch.stop)

    def test_save_load_find(self):
        top = build_biped()
        rigs = data.find_rigs()
        self.assertEqual(len(rigs), 1)
        rig = rigs[0]
        self.assertEqual(rig['top'], '|' + top)
        self.assertEqual(rig['asset'], 'asset')
        self.assertEqual(rig['namespace'], '')
        self.assertIsNone(data.find_picker(rig))

        picker = data.new_picker('asset')
        picker['views'][0]['buttons'].append(data.new_button(controls=['head_ctrl']))
        path = data.save(picker, data.default_path('asset'))
        self.assertEqual(data.find_picker(rig), path)
        loaded = data.load(path)
        self.assertEqual(loaded['views'][0]['buttons'][0]['controls'], ['head_ctrl'])

        # a picker listing the rig top group wins over the asset one, a scene assignment over both
        other = data.new_picker('other', rigs=[rig['top_name']])
        other_path = data.save(other, os.path.join(self.folder, 'other', 'other.json'))
        self.assertEqual(os.path.normcase(data.find_picker(rig)), os.path.normcase(other_path))
        assigned = data.save(data.new_picker('x'), os.path.join(self.folder, 'elsewhere.json'))
        data.assign_picker(rig['top'], assigned)
        self.assertEqual(os.path.normcase(os.path.normpath(data.find_picker(rig))), os.path.normcase(assigned))

    def test_normalize_and_background(self):
        picker = data.normalize({'asset': 'a', 'views': [{'name': 'Face', 'buttons': [{'x': 3}]}]})
        button = picker['views'][0]['buttons'][0]
        self.assertEqual(button['shape'], data.BUTTON_DEFAULTS['shape'])
        self.assertTrue(button['id'])
        path = os.path.join(self.folder, 'a', 'a.json')
        image = os.path.join(self.folder, 'a', 'face.png')
        self.assertEqual(data.relative_background(image, path), 'face.png')
        picker['views'][0]['background'] = 'face.png'
        self.assertEqual(data.background_path(picker['views'][0], path), os.path.normpath(image))

    def test_rig_controls_and_colors(self):
        build_biped()
        rig = data.find_rigs()[0]
        controls = data.rig_controls(rig)
        self.assertIn('upperarm_l_fk_ctrl', controls)
        self.assertIn('global_ctrl', controls)
        self.assertTrue(all(ctrl.endswith('_ctrl') for ctrl in controls))
        self.assertRegex(data.control_color('global_ctrl'), r'^#[0-9a-f]{6}$')

    def test_referenced_rigs(self):
        build_biped()
        path = os.path.join(self.folder, 'rig.ma')
        cmds.file(rename=path)
        cmds.file(save=True, type='mayaAscii', force=True)
        cmds.file(new=True, force=True)
        cmds.file(path, reference=True, namespace='heroA')
        cmds.file(path, reference=True, namespace='heroB')
        rigs = data.find_rigs()
        self.assertEqual([rig['namespace'] for rig in rigs], ['heroA:', 'heroB:'])
        self.assertEqual([data.rig_label(rig) for rig in rigs], ['heroA', 'heroB'])
        self.assertEqual(rigs[0]['asset'], 'asset')
        controls = data.rig_controls(rigs[1])
        self.assertIn('head_ctrl', controls)
        self.assertEqual(data.resolve(['head_ctrl', 'missing_ctrl'], 'heroB:'), ['heroB:head_ctrl'])
        self.assertEqual(data.strip_namespace(['|a|heroB:head_ctrl'], 'heroB:'), ['head_ctrl'])


class PoseTest(MayaTestCase):

    def setUp(self):
        super(PoseTest, self).setUp()
        pose.clear_cache()
        build_biped()

    def assertMirroredPose(self, left, right, tolerance=1e-3):
        """ right is the mirror of left: mirrored position, mirrored axes up to their sign. """
        self.assertVectorsClose(position(right), mirrored(position(left)), tolerance)
        a, b = world(left), world(right)
        for i in range(3):
            axis_a = mirrored(om.MVector(a[i * 4], a[i * 4 + 1], a[i * 4 + 2])).normal()
            axis_b = om.MVector(b[i * 4], b[i * 4 + 1], b[i * 4 + 2]).normal()
            self.assertAlmostEqual(abs(axis_a * axis_b), 1.0, delta=tolerance)

    def test_mirror_arm(self):
        cmds.setAttr('upperarm_l_fk_ctrl.rotate', 10, 25, -40)
        cmds.setAttr('lowerarm_l_fk_ctrl.rotate', 0, 0, 55)
        cmds.setAttr('hand_l_fk_ctrl.rotate', 20, -10, 5)
        changed = pose.mirror_pose(['upperarm_l_fk_ctrl', 'lowerarm_l_fk_ctrl', 'hand_l_fk_ctrl'])
        self.assertEqual(changed, ['upperarm_r_fk_ctrl', 'lowerarm_r_fk_ctrl', 'hand_r_fk_ctrl'])
        for name in ('upperarm', 'lowerarm', 'hand'):
            self.assertMirroredPose('{}_l_fk_ctrl'.format(name), '{}_r_fk_ctrl'.format(name))

    def test_mirror_ik_with_translate_and_user_attrs(self):
        cmds.setAttr('foot_l_ik_ctrl.translate', 5, 8, 12)
        cmds.setAttr('foot_l_ik_ctrl.rotate', 15, 30, -10)
        cmds.setAttr('arm_l_pv_ik_ctrl.translate', 3, -4, 6)
        user_attrs = pose._user_attrs('foot_roll_l_ctrl')
        for attr in user_attrs:
            cmds.setAttr('foot_roll_l_ctrl.' + attr, 0.5)
        pose.mirror_pose(['foot_l_ik_ctrl', 'arm_l_pv_ik_ctrl', 'foot_roll_l_ctrl'])
        self.assertMirroredPose('foot_l_ik_ctrl', 'foot_r_ik_ctrl')
        self.assertVectorsClose(position('arm_r_pv_ik_ctrl'), mirrored(position('arm_l_pv_ik_ctrl')))
        for attr in user_attrs:
            self.assertAlmostEqual(cmds.getAttr('foot_roll_r_ctrl.' + attr), 0.5)

    def test_mirror_directions(self):
        cmds.setAttr('hand_l_fk_ctrl.rotateX', 30)
        cmds.setAttr('hand_r_fk_ctrl.rotateX', -60)
        before = cmds.getAttr('hand_l_fk_ctrl.rotate')[0]
        # both sides given: the left one wins
        pose.mirror_pose(['hand_r_fk_ctrl', 'hand_l_fk_ctrl'])
        self.assertMirroredPose('hand_l_fk_ctrl', 'hand_r_fk_ctrl')
        self.assertVectorsClose(cmds.getAttr('hand_l_fk_ctrl.rotate')[0], before)
        cmds.setAttr('hand_r_fk_ctrl.rotateY', 40)
        right = cmds.getAttr('hand_r_fk_ctrl.rotate')[0]
        pose.mirror_pose(['hand_l_fk_ctrl'], direction='r>l')
        self.assertVectorsClose(cmds.getAttr('hand_r_fk_ctrl.rotate')[0], right)
        self.assertMirroredPose('hand_r_fk_ctrl', 'hand_l_fk_ctrl')

    def test_mirror_local_space_under_asymmetric_parent(self):
        # the spine twist doesn't change how the arm pose is copied (channel space)
        cmds.setAttr('spine_03_ctrl.rotate', 5, 25, 10)
        cmds.setAttr('upperarm_l_fk_ctrl.rotate', 10, 25, -40)
        pose.mirror_pose(['upperarm_l_fk_ctrl'])
        twisted = cmds.getAttr('upperarm_r_fk_ctrl.rotate')[0]
        cmds.setAttr('spine_03_ctrl.rotate', 0, 0, 0)
        cmds.setAttr('upperarm_r_fk_ctrl.rotate', 0, 0, 0)
        pose.mirror_pose(['upperarm_l_fk_ctrl'])
        expected = cmds.getAttr('upperarm_r_fk_ctrl.rotate')[0]
        self.assertVectorsClose(twisted, expected)

    def test_flip(self):
        cmds.setAttr('upperarm_l_fk_ctrl.rotate', 10, 25, -40)
        cmds.setAttr('upperarm_r_fk_ctrl.rotate', -5, 0, 30)
        cmds.setAttr('spine_01_ctrl.rotate', 4, 20, 12)
        left = cmds.getAttr('upperarm_l_fk_ctrl.rotate')[0]
        right = cmds.getAttr('upperarm_r_fk_ctrl.rotate')[0]
        head = position('head_ctrl')
        hand_l, hand_r = position('hand_l_fk_ctrl'), position('hand_r_fk_ctrl')
        changed = pose.flip_pose(['upperarm_l_fk_ctrl', 'spine_01_ctrl'])
        self.assertEqual(set(changed), {'upperarm_l_fk_ctrl', 'upperarm_r_fk_ctrl', 'spine_01_ctrl'})
        # the whole posed chain is mirrored: the head, and the hands swapped
        self.assertVectorsClose(position('head_ctrl'), mirrored(head))
        self.assertVectorsClose(position('hand_r_fk_ctrl'), mirrored(hand_l))
        self.assertVectorsClose(position('hand_l_fk_ctrl'), mirrored(hand_r))
        # flipping twice gives the pose back
        pose.flip_pose(['upperarm_r_fk_ctrl', 'spine_01_ctrl'])
        self.assertVectorsClose(cmds.getAttr('upperarm_l_fk_ctrl.rotate')[0], left)
        self.assertVectorsClose(cmds.getAttr('upperarm_r_fk_ctrl.rotate')[0], right)

    def test_center_symmetrical(self):
        cmds.setAttr('spine_02_ctrl.rotate', 15, 20, 12)
        cmds.setAttr('body_ctrl.translate', 6, 3, 2)
        pose.mirror_pose(['spine_02_ctrl', 'body_ctrl'])
        self.assertAlmostEqual(position('head_ctrl').x, 0.0, places=3)

    def test_rotated_global(self):
        cmds.setAttr('global_ctrl.rotateY', 90)
        cmds.setAttr('global_ctrl.translate', 30, 0, -12)
        cmds.setAttr('upperarm_l_fk_ctrl.rotate', 10, 25, -40)
        pose.mirror_pose(['upperarm_l_fk_ctrl'])
        cmds.setAttr('global_ctrl.rotateY', 0)
        cmds.setAttr('global_ctrl.translate', 0, 0, 0)
        self.assertMirroredPose('hand_l_fk_ctrl', 'hand_r_fk_ctrl')

    def test_reset_key_select(self):
        cmds.setAttr('hand_l_ik_ctrl.translate', 1, 2, 3)
        cmds.setAttr('global_ctrl.l_arm', 1)
        pose.reset_pose(['hand_l_ik_ctrl', 'global_ctrl'], transforms_only=True)
        self.assertEqual(cmds.getAttr('hand_l_ik_ctrl.translate')[0], (0.0, 0.0, 0.0))
        self.assertEqual(cmds.getAttr('global_ctrl.l_arm'), 1)
        pose.reset_pose(['global_ctrl'])
        self.assertEqual(cmds.getAttr('global_ctrl.l_arm'), cmds.attributeQuery('l_arm', node='global_ctrl', listDefault=True)[0])
        pose.key_pose(['hand_l_ik_ctrl'])
        self.assertTrue(cmds.keyframe('hand_l_ik_ctrl.tx', query=True, keyframeCount=True))
        self.assertEqual(pose.select_mirror(['hand_l_ik_ctrl', 'head_ctrl']), ['hand_r_ik_ctrl', 'head_ctrl'])
        self.assertEqual(cmds.ls(selection=True), ['hand_r_ik_ctrl', 'head_ctrl'])

    def test_ikfk(self):
        switches = pose.ikfk_switches(['hand_l_ik_ctrl', 'upperarm_l_fk_ctrl', 'head_ctrl', 'foot_r_ik_ctrl'])
        self.assertEqual([attr for _, attr, _ in switches], ['global_ctrl.l_arm', 'global_ctrl.r_leg'])
        mode = switches[0][2]
        cmds.setAttr('upperarm_l_fk_ctrl.rotate', 10, 25, -40)
        cmds.setAttr('lowerarm_l_fk_ctrl.rotateZ', 45)
        joint_before = position('hand_l_fk_ctrl')
        result = pose.ikfk_match(['hand_l_ik_ctrl'], key=False)
        self.assertEqual(len(result), 1)
        self.assertNotEqual(pose.ikfk_switches(['hand_l_ik_ctrl'])[0][2], mode)
        if result[0] == 'IK':
            self.assertVectorsClose(position('hand_l_ik_ctrl'), joint_before, 1e-2)
