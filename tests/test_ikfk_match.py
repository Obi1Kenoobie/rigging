"""IK/FK match data written by the builder (rigging.utils.ikfk_switch) and the ikfk_match tool switching with it."""
import os
import shutil
import tempfile

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.builder import builder
from rigging.tools import ikfk_match
from rigging.utils import ikfk_switch
from rigging.utils.attribute import get_attribute_dict, set_attribute_dict
from rigging.tests.helpers import MayaTestCase, module_classes, position
from rigging.tests.test_modules import TestBipedBehaviour


def world(node):
    return om.MMatrix(cmds.xform(node, query=True, matrix=True, worldSpace=True))


class SwitchTestCase(MayaTestCase):

    def results(self, nodes):
        return {node: world(node) for node in nodes}

    def assertPoseKept(self, before, msg=''):
        for node, matrix in before.items():
            self.assertMatricesClose(world(node), matrix, tolerance=1e-3, msg='{} {}'.format(msg, node))

    def pose_ik(self, end, ctrls, root, rotate=15.0):
        """ End control pulled toward the limb root (stays in reach), other IK controls rotated. """
        for i, ctrl in enumerate(ctrls):
            for attr in ikfk_match._transform_channels(ctrl):
                if attr[0] == 'r':
                    cmds.setAttr('{}.{}'.format(ctrl, attr), rotate * (1 if (i + 'xyz'.index(attr[1])) % 2 else -0.5))
        offset = (position(root) - position(end)) * 0.2 + om.MVector(1.0, -1.0, 0.5)
        cmds.move(offset.x, offset.y, offset.z, end, relative=True, worldSpace=True)

    def pose_fk(self, ctrls, hinge, chain, bend=30.0):
        """ FK controls rotated, the hinge bent further around the limb plane normal only. """
        a, b, c = [position(node) for node in chain]
        normal = ((b - a) ^ (c - b)).normal()
        matrix = world(hinge)
        axes = [om.MVector(matrix[i * 4], matrix[i * 4 + 1], matrix[i * 4 + 2]).normal() for i in range(3)]
        index = max(range(3), key=lambda i: abs(axes[i] * normal))
        for i, ctrl in enumerate(ctrls):
            for attr in ikfk_match._transform_channels(ctrl):
                if attr[0] != 'r':
                    continue
                if ctrl == hinge:
                    value = bend * (1 if axes[index] * normal > 0 else -1) if attr == 'r' + 'xyz'[index] else 0.0
                else:
                    value = 20.0 * (1 if (i + 'xyz'.index(attr[1])) % 2 else -1)
                cmds.setAttr('{}.{}'.format(ctrl, attr), value)

    def check_round_trip(self, switch_attr, ns=''):
        """ IK pose -> FK and FK pose -> IK keep the blended chain in place. """
        data = get_attribute_dict(ikfk_switch.switch_controls(ns + switch_attr)['IK'][0], 'switcher')[switch_attr]
        pole = next(entry['pole'] for entry in data['IK'].values() if 'pole' in entry)
        end = ns + next(ctrl for ctrl, entry in data['IK'].items()
                        if 'match' in entry and 'pole' not in entry and entry['match'] != pole[0])
        hinge = ns + next(ctrl for ctrl, entry in data['FK'].items() if entry.get('match') == pole[1].replace('_fk_srt', '_ik_srt'))
        results = [ns + pair[0].split(':')[-1].replace('_fk_srt', '_ikfk_srt')
                   for pair in ikfk_switch.switch_attributes()[ns + switch_attr]]

        cmds.setAttr(ns + switch_attr, 1)
        self.pose_ik(end, [ns + ctrl for ctrl in data['IK']], ns + pole[0])
        before = self.results(results)
        self.assertEqual(ikfk_match.switch(end, key_controls=False), 'FK')
        self.assertEqual(cmds.getAttr(ns + switch_attr), 0)
        self.assertPoseKept(before, 'IK -> FK')

        self.pose_fk([ns + ctrl for ctrl in data['FK']], hinge, [ns + node for node in pole])
        before = self.results(results)
        self.assertEqual(ikfk_match.switch(hinge, key_controls=False), 'IK')
        self.assertEqual(cmds.getAttr(ns + switch_attr), 1)
        self.assertPoseKept(before, 'FK -> IK')


class TestBipedSwitch(SwitchTestCase):
    """ Arms (Hand module, mirrored right IK controls) and legs (Foot module roll controls). """

    def setUp(self):
        super(TestBipedSwitch, self).setUp()
        TestBipedBehaviour.build_biped()

    def test_every_switched_control_has_the_data(self):
        for side in 'lr':
            for limb in ('arm', 'leg'):
                switch_attr = 'global_ctrl.{}_{}'.format(side, limb)
                controls = ikfk_switch.switch_controls(switch_attr)
                self.assertTrue(controls['FK'] and controls['IK'], switch_attr)
                for ctrl in controls['FK'] + controls['IK']:
                    self.assertEqual(list(get_attribute_dict(ctrl, 'switcher')), [switch_attr], ctrl)

    def test_entries(self):
        arm = get_attribute_dict('hand_l_ik_ctrl', 'switcher')['global_ctrl.l_arm']
        self.assertEqual(list(arm['FK']), ['upperarm_l_fk_ctrl', 'lowerarm_l_fk_ctrl', 'hand_l_fk_ctrl'])
        self.assertEqual(arm['FK']['lowerarm_l_fk_ctrl']['match'], 'arm_02_l_ik_srt')
        self.assertEqual(arm['IK']['hand_l_ik_ctrl']['match'], 'hand_01_l_fk_srt')
        self.assertEqual(arm['IK']['arm_l_pv_ik_ctrl']['pole'], ['arm_01_l_fk_srt', 'arm_02_l_fk_srt', 'hand_01_l_fk_srt'])
        leg = get_attribute_dict('foot_l_ik_ctrl', 'switcher')['global_ctrl.l_leg']['IK']
        self.assertEqual(leg['foot_l_ik_ctrl']['match'], 'foot_01_l_fk_srt')
        self.assertEqual(leg['footBall_l_ik_ctrl']['match'], 'foot_02_l_fk_srt')
        for ctrl in ('footHeel_l_ctrl', 'footTip_l_ctrl', 'foot_bk1_l_ctrl', 'foot_roll_l_ctrl'):
            self.assertEqual(leg[ctrl], {'reset': True}, ctrl)
        # pivot controls move nothing: left alone
        self.assertNotIn('footHeel_l_pvt_ctrl', leg)
        # resets first, then upstream controls before the ones they move
        order = list(leg)
        self.assertTrue(all(leg[ctrl].get('reset') for ctrl in order[:4]))
        self.assertLess(order.index('foot_l_ik_ctrl'), order.index('footBall_l_ik_ctrl'))

    def test_round_trip(self):
        for side in 'lr':
            for limb in ('arm', 'leg'):
                self.check_round_trip('global_ctrl.{}_{}'.format(side, limb))

    def test_keys(self):
        cmds.currentTime(10)
        cmds.setAttr('global_ctrl.l_arm', 1)
        ikfk_match.switch('hand_l_ik_ctrl')
        self.assertEqual(cmds.keyframe('global_ctrl.l_arm', query=True, timeChange=True), [9.0, 10.0])
        self.assertEqual(cmds.keyframe('global_ctrl.l_arm', query=True, valueChange=True), [1.0, 0.0])
        # new mode controls keyed on the frame, the previous mode ones the frame before, locked channels skipped
        self.assertEqual(cmds.keyframe('lowerarm_l_fk_ctrl.rx', query=True, timeChange=True), [10.0])
        self.assertEqual(cmds.keyframe('hand_l_ik_ctrl.tx', query=True, timeChange=True), [9.0])
        self.assertFalse(cmds.keyframe('lowerarm_l_fk_ctrl.tx', query=True))

    def test_undo(self):
        cmds.undoInfo(state=True)
        cmds.setAttr('global_ctrl.l_arm', 1)
        cmds.setAttr('hand_l_ik_ctrl.ty', 10)
        rest = cmds.getAttr('upperarm_l_fk_ctrl.r')[0]
        ikfk_match.switch('hand_l_ik_ctrl', key_controls=False)
        self.assertNotEqual(cmds.getAttr('upperarm_l_fk_ctrl.r')[0], rest)
        cmds.undo()
        self.assertEqual(cmds.getAttr('global_ctrl.l_arm'), 1)
        self.assertEqual(cmds.getAttr('upperarm_l_fk_ctrl.r')[0], rest)

    def test_referenced_rig(self):
        temp_dir = tempfile.mkdtemp()
        try:
            path = os.path.join(temp_dir, 'biped.ma')
            cmds.file(rename=path)
            cmds.file(save=True, type='mayaAscii')
            cmds.file(new=True, force=True)
            cmds.file(path, reference=True, namespace='rig')
            self.check_round_trip('global_ctrl.r_arm', ns='rig:')
        finally:
            cmds.file(new=True, force=True)
            shutil.rmtree(temp_dir, ignore_errors=True)


class TestQuadrupedSwitch(SwitchTestCase):
    """ QuadrupedFrontLimb (ZLimb: IK base and cannon controls) with a Hoof (off pivot IK control). """

    def setUp(self):
        super(TestQuadrupedSwitch, self).setUp()
        classes = module_classes()
        for cls_name in ('QuadrupedFrontLimb', 'Hoof'):
            root = builder.add_module(classes[cls_name], builder.module_defaults(classes[cls_name]))
            builder.mirror_module(root)
        builder.build()

    def test_entries(self):
        data = get_attribute_dict('hoofFront_l_ik_ctrl', 'switcher')['global_ctrl.l_legFront']['IK']
        # the IK base follows the FK root, the cannon control the FK fetlock, the hoof control away from its pivot
        self.assertEqual(data['humerus_l_ik_ctrl']['match'], 'legFront_01_l_fk_srt')
        self.assertEqual(data['cannon_l_ik_ctrl']['match'], 'legFront_04_l_fk_srt')
        self.assertEqual(data['hoofFront_l_ik_ctrl']['match'], 'hoofFront_01_l_fk_srt')
        self.assertEqual(data['legFront_l_pv_ik_ctrl']['pole'], ['legFront_01_l_fk_srt', 'legFront_02_l_fk_srt', 'legFront_03_l_fk_srt'])

    def test_round_trip(self):
        for side in 'lr':
            self.check_round_trip('global_ctrl.{}_legFront'.format(side))


class TestSwitchTool(MayaTestCase):

    def test_legacy_entries(self):
        """ [position, orient, (aim axes), (up axes)] entries of older rigs still match. """
        target = cmds.createNode('transform', name='target_srt')
        cmds.xform(target, translation=(1, 2, 3), rotation=(0, 0, 90), worldSpace=True)
        ctrl = cmds.createNode('transform', name='hand_ik_ctrl')
        cmds.addAttr('persp', longName='blend', min=0, max=1)
        set_attribute_dict(ctrl, 'switcher', {'persp.blend': {'IK': {ctrl: [target, target, ('+x', '+x'), ('+y', '+y')]},
                                                              'FK': {}}})
        self.assertEqual(ikfk_match.switch(ctrl, key_controls=False), 'IK')
        self.assertMatricesClose(world(ctrl), world(target))

    def test_no_data(self):
        self.assertIsNone(ikfk_match.switch(cmds.createNode('transform'), key_controls=False))

    def test_set_world_matrix_under_mirrored_scaled_parent(self):
        parent = cmds.createNode('transform')
        cmds.setAttr(parent + '.scale', 2, 2, -2)
        cmds.setAttr(parent + '.rotate', 10, 20, 30)
        ctrl = cmds.createNode('transform', parent=parent)
        cmds.setAttr(ctrl + '.rotateOrder', 3)
        cmds.setAttr(ctrl + '.rotatePivot', 1, 2, 3)
        for attr in 'sx', 'sy', 'sz':
            cmds.setAttr('{}.{}'.format(ctrl, attr), lock=True)
        source = cmds.createNode('transform', parent=parent)
        cmds.setAttr(source + '.translate', 3, -1, 2)
        cmds.setAttr(source + '.rotate', 40, -30, 70)
        ikfk_match.set_world_matrix(ctrl, world(source))
        self.assertMatricesClose(world(ctrl), world(source), tolerance=1e-3)
