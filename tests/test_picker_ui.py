"""Rig picker window (offscreen Qt): create a picker, place buttons, click selection, edit, mirror, undo, save."""
import os
import shutil
import tempfile
import unittest
from unittest import mock

import maya.cmds as cmds

from rigging.picker import capture, data, pose
from rigging.tests.helpers import MayaTestCase
from rigging.tests.test_picker import build_biped, mirrored, position
from rigging.ui.qt import QtCore, QtWidgets

try:
    from PySide6 import QtTest
except ImportError:
    from PySide2 import QtTest

HAS_APP = isinstance(QtWidgets.QApplication.instance(), QtWidgets.QApplication)


@unittest.skipUnless(HAS_APP, 'needs a QApplication (run through run_tests.py)')
class PickerUITest(MayaTestCase):

    def setUp(self):
        super(PickerUITest, self).setUp()
        from rigging.picker import ui
        self.ui = ui
        pose.clear_cache()
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.messages = []
        patches = [mock.patch.dict(os.environ, {data.PICKER_PATH_ENV: self.folder}),
                   mock.patch.object(QtWidgets.QMessageBox, 'warning',
                                     side_effect=lambda *a, **k: self.messages.append(a[2])),
                   mock.patch.object(QtWidgets.QMessageBox, 'question', return_value=QtWidgets.QMessageBox.Yes),
                   mock.patch.object(QtWidgets.QFileDialog, 'getSaveFileName',
                                     side_effect=lambda parent, title, default, *a: (default, ''))]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.top = build_biped()
        # the Maya dock mixin show / setVisible need the Maya main window
        patch = mock.patch.object(ui.PickerWindow, 'setVisible', QtWidgets.QWidget.setVisible)
        patch.start()
        self.addCleanup(patch.stop)
        self.window = ui.PickerWindow()
        self.window.resize(700, 900)
        # plain QWidget show: the Maya dock mixin needs the Maya main window
        QtWidgets.QWidget.show(self.window)
        self.addCleanup(self.close_window)
        self.process()

    def close_window(self):
        for tab in self.window.tabs:
            tab.dirty = False
        self.window.close()
        self.window.deleteLater()
        self.process()

    def process(self):
        QtWidgets.QApplication.instance().processEvents()

    def click(self, view, button, modifiers=QtCore.Qt.NoModifier):
        item = view.button_items[button['id']]
        pos = view.mapFromScene(item.scene_rect().center())
        QtTest.QTest.mouseClick(view.viewport(), QtCore.Qt.LeftButton, modifiers, pos)
        self.window.selection_changed()
        self.process()

    def button_for(self, view, ctrl):
        return next(button for button in view.data['buttons'] if button['controls'] == [ctrl])

    def make_picker(self):
        tab = self.window.current_tab()
        tab.create_picker()
        view = tab.current_view()
        view.data['size'] = [500, 700]
        view.data['camera'] = capture.camera_for(capture.bounding_box([self.top]), size=(500, 700))
        view.load_background()
        tab.place_from_camera(in_frame_only=True)
        return tab, view

    def test_no_picker_then_create(self):
        tab = self.window.current_tab()
        self.assertEqual(self.window.rig_tabs.count(), 1)
        self.assertIsNone(tab.picker)
        self.assertEqual(tab.stack.currentIndex(), 0)
        tab, view = self.make_picker()
        self.assertTrue(self.window.edit_mode)
        self.assertTrue(tab.dirty)
        self.assertEqual(len(view.data['buttons']), len(data.rig_controls(tab.rig)))
        # placed buttons don't overlap
        rects = [item.scene_rect() for item in view.button_items.values()]
        overlaps = sum(1 for i, a in enumerate(rects) for b in rects[i + 1:] if a.intersects(b))
        self.assertEqual(overlaps, 0)
        # the left hand button is on the image right (character facing the camera)
        left = self.button_for(view, 'hand_l_ik_ctrl')
        right = self.button_for(view, 'hand_r_ik_ctrl')
        self.assertGreater(left['x'], 250)
        self.assertLess(right['x'], 250)

    def test_click_selection_and_highlight(self):
        tab, view = self.make_picker()
        self.window.set_edit_mode(False)
        hand = self.button_for(view, 'hand_l_ik_ctrl')
        head = self.button_for(view, 'head_ctrl')
        self.click(view, hand)
        self.assertEqual(cmds.ls(selection=True), ['hand_l_ik_ctrl'])
        self.assertEqual(view.button_items[hand['id']].state, 2)
        self.click(view, head, QtCore.Qt.ShiftModifier)
        self.assertEqual(sorted(cmds.ls(selection=True)), ['hand_l_ik_ctrl', 'head_ctrl'])
        self.click(view, hand, QtCore.Qt.ControlModifier)
        self.assertEqual(cmds.ls(selection=True), ['head_ctrl'])
        self.assertEqual(view.button_items[hand['id']].state, 0)
        # a button of several controls is half highlighted when some are selected
        self.window.set_edit_mode(True)
        view.set_edit_selection([head['id']])
        cmds.select('head_ctrl', 'neck_01_ctrl')
        tab.assign_selection(replace=True)
        cmds.select('head_ctrl')
        tab.update_selection()
        self.assertEqual(view.button_items[head['id']].state, 1)
        # rubber band of buttons
        tab.select_items([view.button_items[hand['id']], view.button_items[head['id']]], QtCore.Qt.NoModifier)
        self.assertEqual(sorted(cmds.ls(selection=True)), ['hand_l_ik_ctrl', 'head_ctrl', 'neck_01_ctrl'])
        # empty click clears (animate mode)
        self.window.set_edit_mode(False)
        QtTest.QTest.mouseClick(view.viewport(), QtCore.Qt.LeftButton, QtCore.Qt.NoModifier,
                                view.mapFromScene(QtCore.QPointF(-200, -200)))
        self.assertEqual(cmds.ls(selection=True), [])

    def test_edit_mirror_undo_save_reload(self):
        tab, view = self.make_picker()
        left = [button for button in view.data['buttons'] if pose.side(button['controls'][0]) == 'l']
        right_before = {button['controls'][0]: (button['x'], button['y']) for button in view.data['buttons']
                        if pose.side(button['controls'][0]) == 'r'}
        count = len(view.data['buttons'])
        view.set_edit_selection([button['id'] for button in left])
        tab.mirror_buttons()
        self.assertEqual(len(view.data['buttons']), count)
        # mirrored buttons land where the right controls project (give or take the overlap relaxing)
        for button in view.data['buttons']:
            ctrl = button['controls'][0]
            if ctrl in right_before:
                self.assertAlmostEqual(button['x'], right_before[ctrl][0], delta=1e-3)
                self.assertAlmostEqual(button['y'], right_before[ctrl][1], delta=1e-3)
        tab.delete_buttons()
        self.assertEqual(len(view.data['buttons']), count - len(left))
        tab.undo()
        view = tab.current_view()
        self.assertEqual(len(view.data['buttons']), count)
        tab.redo()
        self.assertEqual(len(tab.current_view().data['buttons']), count - len(left))
        tab.undo()

        self.assertTrue(tab.save())
        path = data.default_path('asset')
        self.assertTrue(os.path.isfile(path))
        self.assertFalse(tab.dirty)
        other = self.ui.PickerWindow()
        try:
            other_tab = other.current_tab()
            self.assertEqual(os.path.normcase(other_tab.path), os.path.normcase(path))
            self.assertEqual(len(other_tab.current_view().data['buttons']), count)
        finally:
            other.close()
            other.deleteLater()

    def test_properties_and_resize(self):
        tab, view = self.make_picker()
        button = self.button_for(view, 'head_ctrl')
        view.set_edit_selection([button['id']])
        panel = tab.properties
        self.assertEqual(panel.buttons, [button])
        panel.label_edit.setText('Head')
        panel.label_edit.editingFinished.emit()
        panel.geometry_spins['w'].setValue(40)
        panel.shape_combo.setCurrentText('diamond')
        self.assertEqual((button['label'], button['w'], button['shape']), ('Head', 40, 'diamond'))
        item = view.button_items[button['id']]
        corner = view.mapFromScene(item.scene_rect().bottomRight())
        self.assertIs(view.handle_at(corner)[0], item)
        index = view.data['buttons'].index(button)
        tab.set_size(24, 24)
        self.assertEqual((button['w'], button['h']), (24.0, 24.0))
        tab.undo()
        self.assertEqual(tab.current_view().data['buttons'][index]['w'], 40)

    def test_context_menu_actions(self):
        tab, view = self.make_picker()
        self.window.set_edit_mode(False)
        hand = view.button_items[self.button_for(view, 'hand_l_ik_ctrl')['id']]
        menu = tab.animate_menu(hand)
        self.assertEqual(cmds.ls(selection=True), ['hand_l_ik_ctrl'])
        labels = [action.text() for action in menu.actions()]
        self.assertTrue(any('l_arm' in label and 'Switch to' in label for label in labels), labels)
        cmds.setAttr('hand_l_ik_ctrl.translate', 2, 3, 4)
        mirror_menu = next(action.menu() for action in menu.actions() if action.text() == 'Mirror Pose')
        next(action for action in mirror_menu.actions() if action.text().startswith('Selected')).trigger()
        self.assertVectorsClose(position('hand_r_ik_ctrl'), mirrored(position('hand_l_ik_ctrl')))
        next(action for action in menu.actions() if action.text() == 'Flip Pose').trigger()
        self.assertAlmostEqual(cmds.getAttr('hand_l_ik_ctrl.tx'), 2.0, places=4)
        edit = tab.edit_menu(view, hand, QtCore.QPointF(10, 10))
        self.assertIn('Mirror Buttons', [action.text() for action in edit.actions()])
        self.assertFalse(self.messages)

    def test_view_and_script_buttons(self):
        tab, view = self.make_picker()
        with mock.patch.object(QtWidgets.QInputDialog, 'getText', return_value=('Face', True)):
            tab.add_view()
        self.assertEqual([v['name'] for v in tab.picker['views']], ['Body', 'Face'])
        self.assertEqual(tab.view_tabs.currentIndex(), 1)
        tab.view_tabs.setCurrentIndex(0)
        view = tab.current_view()
        link = tab.add_button(QtCore.QPointF(20, 20), action='view')
        self.assertEqual(link['target'], 'Face')
        script = tab.add_button(QtCore.QPointF(20, 60), action='script')
        self.window.set_edit_mode(False)
        self.click(view, script)
        self.assertTrue(cmds.keyframe('head_ctrl.rx', query=True, keyframeCount=True))
        self.click(view, link)
        self.assertEqual(tab.view_tabs.currentIndex(), 1)
        self.assertFalse(self.messages)

    def test_screenshot(self):
        """ Saves the window to $PICKER_SCREENSHOT (visual check), skipped otherwise. """
        path = os.environ.get('PICKER_SCREENSHOT')
        if not path:
            self.skipTest('PICKER_SCREENSHOT not set')
        tab, view = self.make_picker()
        view.set_edit_selection([self.button_for(view, 'head_ctrl')['id']])
        cmds.select('hand_l_ik_ctrl', 'upperarm_r_fk_ctrl')
        tab.update_selection()
        self.process()
        view.frame_all()
        self.process()
        self.window.grab().save(path)
        self.window.set_edit_mode(False)
        self.process()
        view.frame_all()
        self.process()
        self.window.grab().save(path.replace('.png', '_animate.png'))
