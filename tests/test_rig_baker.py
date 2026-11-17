"""Rig baker: control/joint matching, baking a skeleton animation (in the scene or an FBX file) onto a rig."""
import json
import os
import shutil
import tempfile
import unittest

import maya.cmds as cmds
import maya.mel as mel

from rigging.builder import builder
from rigging.tools import rig_baker
from rigging.tests.helpers import MayaTestCase, module_classes

try:
    from rigging.ui import rig_baker as rig_baker_ui
    from rigging.ui.qt import QtWidgets
    HAS_APP = isinstance(QtWidgets.QApplication.instance(), QtWidgets.QApplication)
except ImportError:
    HAS_APP = False

JOINTS = (('upperarm_l', (17.0, 145.0, -2.0)), ('lowerarm_l', (44.0, 145.0, -6.0)), ('hand_l', (70.0, 145.0, -2.0)),
          ('hand_end_l', (80.0, 145.0, -2.0)))


class RigBakerTestCase(MayaTestCase):
    """ An arm rig driving a namespaced skeleton, and an animated copy of the skeleton (anim namespace). """
    # adds a Hand module (IK hand control) driving hand_l
    hand = False

    def setUp(self):
        super(RigBakerTestCase, self).setUp()
        cmds.namespace(add='SK')
        cmds.select(clear=True)
        for name, position in JOINTS:
            cmds.joint(name='SK:' + name, position=position)
        cmds.joint('SK:upperarm_l', edit=True, orientJoint='xyz', secondaryAxisOrient='yup', children=True)
        Limb = module_classes()['Limb']
        bind_joints = {'bone 01': 'upperarm_l', 'bone 02': 'lowerarm_l', 'bone 03': 'hand_l'}
        if self.hand:
            del bind_joints['bone 03']
            Hand = module_classes()['Hand']
            builder.add_module(Hand, dict(builder.module_defaults(Hand), bind_joints={'output': 'hand_l'},
                                          inputs={'hand_fk': 'lowerarm_l_fk_ctrl', 'hand_ik': 'global_ctrl',
                                                  'hand_ik_driver_position': 'arm_03_l_ikfk_srt'},
                                          spaces={'global': 'main_space'}))
        builder.add_module(Limb, dict(builder.module_defaults(Limb), bind_joints=bind_joints))
        builder.build()
        # IK by default, the baker works in FK
        cmds.setAttr('global_ctrl.l_arm', 1)

        cmds.namespace(add='anim')
        cmds.select(clear=True)
        copy = cmds.duplicate('SK:upperarm_l', name='anim:upperarm_l')[0]
        for child in cmds.listRelatives(copy, allDescendents=True, fullPath=True) or []:
            if cmds.objExists(child) and cmds.nodeType(child).endswith('Constraint'):
                cmds.delete(child)
        for child in cmds.listRelatives(copy, allDescendents=True, fullPath=True, type='joint') or []:
            cmds.rename(child, 'anim:' + child.split('|')[-1])
        cmds.playbackOptions(minTime=1, maxTime=10)
        for frame, values in ((1, (0, 0, 0)), (10, (20, -35, 50))):
            for joint, scale in (('anim:upperarm_l', 1.0), ('anim:lowerarm_l', -0.8), ('anim:hand_l', 0.5)):
                cmds.setKeyframe(joint, attribute='rotate', time=frame, value=0)
                for attr, value in zip('xyz', values):
                    cmds.setKeyframe(joint, attribute='r' + attr, time=frame, value=value * scale)

    def assertMatches(self, result, joints=('upperarm_l', 'lowerarm_l'), tolerance=1e-3):
        """ The joints match the animation. The hand joint isn't rotated by any control (no Hand module), its
        position matches. """
        errors = {name: (distance, angle) for name, distance, angle in result['errors']}
        for joint in joints:
            self.assertLess(errors[joint][0], tolerance, joint)
            self.assertLess(errors[joint][1], 0.01, joint)
        if 'lowerarm_l' in joints:
            self.assertLess(errors['hand_l'][0], tolerance)


class TestMatching(RigBakerTestCase):

    def test_rig_queries(self):
        self.assertEqual(rig_baker.find_rigs(), [''])
        group = rig_baker.rig_group()
        self.assertEqual(sorted(rig_baker.bound_joints(group)), ['hand_l', 'lowerarm_l', 'upperarm_l'])
        self.assertEqual(rig_baker.ikfk_attributes(), ['global_ctrl.l_arm', 'global_ctrl.r_arm'][:1])

    def test_fk_controls_match_their_joint(self):
        cmds.setAttr('lowerarm_l_fk_ctrl.rz', 15)
        mapping, skipped = rig_baker.control_joint_map(ik=False)
        self.assertEqual(mapping['upperarm_l_fk_ctrl'], 'upperarm_l')
        self.assertEqual(mapping['lowerarm_l_fk_ctrl'], 'lowerarm_l')
        self.assertIn('moves no joint', skipped['arm_l_pv_ik_ctrl'])
        # the rig is left as it was
        self.assertEqual(cmds.getAttr('global_ctrl.l_arm'), 1)
        self.assertAlmostEqual(cmds.getAttr('lowerarm_l_fk_ctrl.rz'), 15)

    def test_hanging_from(self):
        """ A control kept to place joints follows the skeleton joint they hang from (eg. body_offset_ctrl placing
        the FK legs follows the pelvis). """
        joints = rig_baker.bound_joints(rig_baker.rig_group())
        self.assertEqual(rig_baker._hanging_from([joints['lowerarm_l'], joints['hand_l']], joints), 'upperarm_l')
        self.assertIsNone(rig_baker._hanging_from([joints['upperarm_l']], joints))
        kept = {'lowerarm_l': 'lowerarm_l_fk_ctrl', 'upperarm_l': 'upperarm_l_fk_ctrl'}
        self.assertEqual(rig_baker._placed_joints({joints['lowerarm_l'], joints['hand_l']}, kept), [joints['lowerarm_l']])
        self.assertEqual(rig_baker._placed_joints({joints['hand_l']}, kept), [])

    def test_matcher_round_trip(self):
        path = os.path.join(tempfile.mkdtemp(), 'matcher.json')
        self.addCleanup(shutil.rmtree, os.path.dirname(path))
        root = rig_baker.skeleton_root(list(rig_baker.bound_joints(rig_baker.rig_group()).values()))
        self.assertEqual(root, 'upperarm_l')
        rig_baker.save_matcher(path, {'upperarm_l_fk_ctrl': 'upperarm_l'}, root)
        self.assertEqual(rig_baker.load_matcher(path), {'upperarm_l_fk_ctrl': 'upperarm_l'})
        # Controls Matcher tool format (controlsMatcher.ui)
        with open(path) as handle:
            self.assertEqual(json.load(handle), {'skeletonRoot': 'upperarm_l',
                                                 'entries': [{'control': 'upperarm_l_fk_ctrl', 'parent': 'upperarm_l'}]})
        # its entries without parent are skipped, older "joint" keys still read
        with open(path, 'w') as handle:
            json.dump({'skeletonRoot': '', 'entries': [{'control': 'SK:a_ctrl', 'parent': 'SK:a'}, {'control': 'b_ctrl', 'parent': ''},
                                                       {'control': 'c_ctrl', 'joint': 'c'}]}, handle)
        self.assertEqual(rig_baker.load_matcher(path), {'a_ctrl': 'a', 'c_ctrl': 'c'})


class TestBaking(RigBakerTestCase):

    def test_bake_from_source(self):
        cmds.setKeyframe('upperarm_l_fk_ctrl', attribute='rx', time=5, value=90)
        result = rig_baker.bake_from_source('anim:')
        self.assertEqual(result['frames'], (1.0, 10.0))
        self.assertEqual(result['missing_joints'], [])
        self.assertMatches(result)
        self.assertEqual(cmds.getAttr('global_ctrl.l_arm'), 0)
        # keyed every frame, the previous animation is replaced
        self.assertEqual(cmds.keyframe('upperarm_l_fk_ctrl.rx', query=True, keyframeCount=True), 10)
        self.assertEqual(cmds.ls('*_bake_mmtx', '*_bake_dmtx'), [])
        # the baked controls drive the skeleton without the animation
        cmds.delete('anim:upperarm_l')
        cmds.currentTime(10)
        self.assertGreater(abs(cmds.getAttr('SK:upperarm_l.rx')) + abs(cmds.getAttr('SK:upperarm_l.ry')), 1.0)

    def test_matcher_limits_the_baked_controls(self):
        result = rig_baker.bake_from_source('anim:', matcher={'upperarm_l_fk_ctrl': 'upperarm_l'})
        self.assertEqual(result['baked'], {'upperarm_l_fk_ctrl': 'upperarm_l'})
        self.assertMatches(result, joints=['upperarm_l'])
        errors = {name: angle for name, _, angle in result['errors']}
        self.assertGreater(errors['lowerarm_l'], 1.0)

    def test_rest_offsets_before_connecting(self):
        """ A control matched to a joint another control moves keeps its rest offset to it (the pole vector is
        connected after the FK controls moving lowerarm_l). """
        import maya.api.OpenMaya as om
        world = lambda node: om.MMatrix(cmds.getAttr(node + '.worldMatrix[0]'))
        cmds.setAttr('global_ctrl.l_arm', 0)
        offset = world('arm_l_pv_ik_ctrl') * world('SK:lowerarm_l').inverse()
        # connected on a posed frame: the FK controls connected first move lowerarm_l right away
        cmds.currentTime(5)
        rig_baker.bake_from_source('anim:', start=5, end=10, matcher={'upperarm_l_fk_ctrl': 'upperarm_l', 'lowerarm_l_fk_ctrl': 'lowerarm_l',
                                                     'arm_l_pv_ik_ctrl': 'lowerarm_l'})
        cmds.currentTime(10)
        # translation only, its rotation is locked
        expected = om.MTransformationMatrix(offset * world('anim:lowerarm_l')).translation(om.MSpace.kWorld)
        self.assertVectorsClose(om.MTransformationMatrix(world('arm_l_pv_ik_ctrl')).translation(om.MSpace.kWorld), expected)

    def test_bake_fbx(self):
        if not cmds.pluginInfo('fbxmaya', query=True, loaded=True):
            try:
                cmds.loadPlugin('fbxmaya', quiet=True)
            except RuntimeError:
                self.skipTest('fbxmaya plugin not available')
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        fbx_path = os.path.join(folder, 'arm_anim.fbx').replace('\\', '/')
        cmds.select('anim:upperarm_l')
        mel.eval('FBXResetExport')
        mel.eval('FBXExportBakeComplexAnimation -v true')
        mel.eval('FBXExportBakeComplexStart -v 1')
        mel.eval('FBXExportBakeComplexEnd -v 10')
        mel.eval('FBXExport -f "{}" -s'.format(fbx_path))
        cmds.delete('anim:upperarm_l')
        cmds.namespace(removeNamespace='anim', deleteNamespaceContent=True)

        result = rig_baker.bake_animation(fbx_path)
        self.assertMatches(result)
        self.assertFalse(cmds.namespace(exists=rig_baker.SOURCE_NAMESPACE))

        result = rig_baker.bake_animation(fbx_path, keep_source=True)
        self.assertIn('upperarm_l', rig_baker.source_joints(rig_baker.SOURCE_NAMESPACE + ':'))

    def test_errors(self):
        with self.assertRaises(RuntimeError):
            rig_baker.bake_from_source('anim:', namespace='missing:')
        with self.assertRaises(RuntimeError):
            rig_baker.bake_from_source('nothing:')
        with self.assertRaises(RuntimeError):
            rig_baker.bake_animation('C:/missing/file.fbx')


class TestIKBaking(RigBakerTestCase):
    hand = True

    def test_ik_controls_match(self):
        mapping, skipped = rig_baker.control_joint_map()
        self.assertEqual(mapping['hand_l_fk_ctrl'], 'hand_l')
        self.assertEqual(mapping['hand_l_ik_ctrl'], 'hand_l')
        # pole vectors match the upper joint of their chain
        self.assertEqual(mapping['arm_l_pv_ik_ctrl'], 'upperarm_l')
        self.assertEqual(rig_baker.pole_vector_chain('arm_l_pv_ik_ctrl')[:2], ['arm_01_l_ik_jnt', 'arm_02_l_ik_jnt'])
        self.assertEqual(rig_baker.pole_vector_chain('hand_l_ik_ctrl'), [])
        self.assertEqual(cmds.getAttr('global_ctrl.l_arm'), 1)

        mapping, skipped = rig_baker.control_joint_map(ik=False)
        self.assertNotIn('hand_l_ik_ctrl', mapping)
        self.assertIn('moves no joint', skipped['arm_l_pv_ik_ctrl'])

    def test_bake_ik(self):
        """ The animation plays in FK and in IK: the twisted lowerarm (rotated on every axis) bends the IK chain
        the same way, only its roll around the bone differs. """
        result = rig_baker.bake_from_source('anim:')
        self.assertMatches(result, joints=('upperarm_l', 'lowerarm_l', 'hand_l'))
        self.assertIn('hand_l_ik_ctrl', result['baked'])
        errors = {name: (distance, angle) for name, distance, angle in result['ik_errors']}
        for joint in ('upperarm_l', 'lowerarm_l', 'hand_l'):
            self.assertLess(errors[joint][0], 1e-3, joint)
        self.assertLess(errors['hand_l'][1], 0.01)
        self.assertEqual(cmds.getAttr('global_ctrl.l_arm'), 0)
        self.assertEqual(cmds.ls('*_bake_*'), [])
        # IK keys, played in IK without the animation
        cmds.delete('anim:upperarm_l')
        cmds.setAttr('global_ctrl.l_arm', 1)
        cmds.currentTime(10)
        self.assertGreater(abs(cmds.getAttr('SK:lowerarm_l.rx')) + abs(cmds.getAttr('SK:lowerarm_l.ry')) +
                           abs(cmds.getAttr('SK:lowerarm_l.rz')), 1.0)

    def test_ik_options(self):
        cmds.setKeyframe('global_ctrl.l_arm', time=3, value=1)
        result = rig_baker.bake_from_source('anim:', ik_mode=True)
        # previous IKFK keys are deleted
        self.assertEqual(cmds.keyframe('global_ctrl.l_arm', query=True, keyframeCount=True), 0)
        self.assertEqual(cmds.getAttr('global_ctrl.l_arm'), 1)
        self.assertTrue(result['ik_errors'])

        result = rig_baker.bake_from_source('anim:', ik=False)
        self.assertEqual(result['ik_errors'], [])
        self.assertNotIn('hand_l_ik_ctrl', result['baked'])
        self.assertEqual(cmds.keyframe('hand_l_ik_ctrl.tx', query=True, keyframeCount=True), 0)
        self.assertEqual(cmds.getAttr('global_ctrl.l_arm'), 0)
        # IK entries of a matcher are ignored too
        result = rig_baker.bake_from_source('anim:', ik=False, matcher={'hand_l_ik_ctrl': 'hand_l', 'hand_l_fk_ctrl': 'hand_l'})
        self.assertEqual(result['baked'], {'hand_l_fk_ctrl': 'hand_l'})


@unittest.skipUnless(HAS_APP, 'needs a QApplication (run through run_tests.py)')
class TestBakerUI(RigBakerTestCase):

    def export_fbx(self, folder):
        if not cmds.pluginInfo('fbxmaya', query=True, loaded=True):
            try:
                cmds.loadPlugin('fbxmaya', quiet=True)
            except RuntimeError:
                self.skipTest('fbxmaya plugin not available')
        fbx_path = os.path.join(folder, 'arm_anim.fbx').replace('\\', '/')
        cmds.select('anim:upperarm_l')
        mel.eval('FBXResetExport')
        mel.eval('FBXExportBakeComplexAnimation -v true')
        mel.eval('FBXExportBakeComplexStart -v 1')
        mel.eval('FBXExportBakeComplexEnd -v 10')
        mel.eval('FBXExport -f "{}" -s'.format(fbx_path))
        return fbx_path

    def test_entries_and_session(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        fbx_path = self.export_fbx(folder)
        cmds.delete('anim:upperarm_l')
        ui = rig_baker_ui.RigBakerUI()
        self.addCleanup(ui.deleteLater)
        ui.set_folder('fbx', folder)
        ui.set_folder('output', '')
        ui.refresh_entries()
        entry = ui.add_entry()
        self.assertEqual([entry.fbx_combo.itemData(i) for i in range(entry.fbx_combo.count())], [None, fbx_path])
        entry.set_data(*ui.all_items(), data={'rig': rig_baker_ui.SCENE_RIG, 'namespace': '', 'fbx': fbx_path})
        # a new entry copies the last one rig, its animation is picked
        second = ui.add_entry()
        self.assertEqual(second.data()['rig'], rig_baker_ui.SCENE_RIG)
        self.assertIsNone(second.data()['fbx'])
        self.assertEqual(ui.entries[1].styleSheet().count('#333333'), 1)
        ui.remove_entry(second)
        ui.add_all_animations()
        self.assertEqual(len(ui.entries), 1)

        # same rig twice in the current scene
        ui.add_entry(dict(entry.data()))
        with self.assertRaises(RuntimeError):
            ui.checked_entries()
        ui.entries[-1].check.setChecked(False)

        session = ui.session()
        other = rig_baker_ui.RigBakerUI()
        self.addCleanup(other.deleteLater)
        other.set_session(json.loads(json.dumps(session)))
        self.assertEqual(other.session(), session)

        ui.bake.__wrapped__(ui)
        text = ui.report_edit.toPlainText()
        self.assertIn('(no namespace) <- arm_anim.fbx: frames 1-10', text)
        self.assertGreater(cmds.keyframe('upperarm_l_fk_ctrl.rx', query=True, keyframeCount=True), 1)

    def test_window(self):
        ui = rig_baker_ui.RigBakerUI()
        self.addCleanup(ui.deleteLater)
        ui.ik_check.setChecked(False)
        self.assertFalse(ui.ik_mode_check.isEnabled())
        result = rig_baker.bake_from_source('anim:', ik=False)
        text = rig_baker_ui.report_text('arm_anim.fbx', result)
        self.assertIn('frames 1-10', text)
        self.assertIn('hand_l', text)
        self.assertNotIn('upperarm_l:', text)
        self.assertNotIn('IK:', text)
        text = rig_baker_ui.report_text('arm_anim.fbx', rig_baker.bake_from_source('anim:'))
        self.assertIn('  IK: ', text)
