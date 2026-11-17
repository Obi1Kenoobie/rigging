"""Rig builder UI (offscreen Qt): option forms, add dialog, guide list, unsaved option edits, script jobs."""
import os
import tempfile
import unittest
from unittest import mock

import maya.cmds as cmds

from rigging.builder import builder
from rigging.guides import guide
from rigging.ui import rig_builder as rb
from rigging.ui.qt import QtCore, QtGui, QtWidgets, is_valid
from rigging.tests.helpers import MayaTestCase, module_classes

try:
    import shiboken6 as shiboken
except ImportError:
    import shiboken2 as shiboken

HAS_APP = isinstance(QtWidgets.QApplication.instance(), QtWidgets.QApplication)


@unittest.skipUnless(HAS_APP, 'needs a QApplication (run through run_tests.py)')
class UITestCase(MayaTestCase):

    def setUp(self):
        super(UITestCase, self).setUp()
        self.classes = module_classes()
        self.messages = []
        # modal message boxes can't be answered offscreen: recorded, answered by self.answer
        self.answer = QtWidgets.QMessageBox.Yes
        patches = [mock.patch.object(QtWidgets.QMessageBox, 'warning',
                                     side_effect=lambda *a, **k: self.messages.append(a[2]) or QtWidgets.QMessageBox.Ok),
                   mock.patch.object(QtWidgets.QMessageBox, 'question',
                                     side_effect=lambda *a, **k: self.messages.append(a[2]) or self.answer)]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def process_events(self):
        QtWidgets.QApplication.instance().processEvents()


class TestForms(UITestCase):

    def test_round_trips(self):
        form = rb.OptionsForm()
        for name in ('Limb', 'GenericChain', 'Tail', 'Generic'):
            defaults = builder.module_defaults(self.classes[name])
            form.set_kwargs(defaults)
            self.assertEqual(form.kwargs(), defaults, name)

    def test_shape_and_color_fields(self):
        form = rb.OptionsForm()
        form.set_kwargs(builder.module_defaults(self.classes['Generic']))
        fields = form.fields
        self.assertIsInstance(fields['shape_type'], rb.ChoiceField)
        self.assertGreaterEqual(fields['shape_type'].findData('cube'), 0)
        self.assertIsInstance(fields['color'], rb.ChoiceField)
        self.assertEqual(fields['color'].currentText(), '(side color)')
        self.assertIsInstance(fields['rgb_color'], rb.ColorField)
        with mock.patch.object(QtWidgets.QColorDialog, 'getColor', return_value=QtGui.QColor.fromRgbF(1.0, 0.25, 0.0)):
            fields['rgb_color'].pick()
        self.assertEqual(fields['rgb_color'].value(), [1.0, 0.25, 0.0])

    def test_bind_joints_field(self):
        form = rb.OptionsForm()
        bind_joints = {'bone 01': 'upperarm_l', 'bone 02': ['lowerarm_l', 'elbow_l']}
        form.set_kwargs(dict(builder.module_defaults(self.classes['Limb']), bind_joints=bind_joints))
        field = form.fields['bind_joints']
        self.assertIsInstance(field, rb.DictEditor)
        self.assertTrue(field.strip_namespace)
        self.assertEqual(form.kwargs()['bind_joints'], bind_joints)

    def test_dict_editor_name_column(self):
        """ The name column starts wide enough for the names and dropdown arrow, a user width is remembered. """
        rb.DictEditor._key_widths.clear()
        labels = {'bone 01': 'a', 'tangent end long label': 'b'}
        editor = rb.DictEditor({'bone 01': 'neck_01'}, headers=('Output', 'Joints'), key_choices=lambda: labels)
        header = editor.table.horizontalHeader()
        self.assertEqual(header.sectionResizeMode(0), QtWidgets.QHeaderView.Interactive)
        self.assertGreater(editor.table.columnWidth(0),
                           editor.table.fontMetrics().horizontalAdvance('tangent end long label'))
        header.resizeSection(0, 222)
        other = rb.DictEditor({}, headers=('Output', 'Joints'), key_choices=lambda: labels)
        self.assertEqual(other.table.columnWidth(0), 222)
        # other kinds of tables keep their own width
        self.assertNotEqual(rb.DictEditor({'body': 'body_ctrl'}).table.columnWidth(0), 222)
        rb.DictEditor._key_widths.clear()

    def test_edited_signal(self):
        form = rb.OptionsForm()
        form.set_kwargs(builder.module_defaults(self.classes['Generic']))
        edits = []
        form.edited.connect(lambda: edits.append(True))
        form.fields['size'].setValue(3.0)
        form.fields['shape_type'].setCurrentIndex(form.fields['shape_type'].findData('cube'))
        form.fields['inputs'].add_row('extra', 'global_ctrl')
        form.fields['rgb_color'].set_value([1, 0, 0])
        self.assertGreaterEqual(len(edits), 4)


class TestAddDialog(UITestCase):

    def _select_library(self, ui, name):
        iterator = QtWidgets.QTreeWidgetItemIterator(ui.library_tree)
        while iterator.value():
            item = iterator.value()
            if item.text(0) == name and item.data(0, QtCore.Qt.UserRole) is not None:
                ui.library_tree.setCurrentItem(item)
                return
            iterator += 1

    def test_side_flip_and_guide_options(self):
        dialog = rb.AddModuleDialog(self.classes['Limb'])
        dialog.side_combo.setCurrentText('r')
        kwargs, options = dialog.values()
        self.assertEqual(kwargs['name'], 'arm_r')
        self.assertEqual(kwargs['inputs']['input_fk'], 'clavicle_r_ctrl')
        # the default (arm) preset guide positions
        self.assertEqual(set(options), {'positions', 'up_fallback'})
        self.assertEqual(rb.AddModuleDialog(self.classes['GenericChain']).values()[1], {'count': 3})

    def test_presets(self):
        dialog = rb.AddModuleDialog(self.classes['Limb'])
        self.assertEqual([dialog.preset_combo.itemText(i) for i in range(dialog.preset_combo.count())], ['arm', 'leg'])
        dialog.side_combo.setCurrentText('r')
        dialog.preset_combo.setCurrentText('leg')
        kwargs = dialog.values()[0]
        self.assertEqual((kwargs['name'], kwargs['ikfk'], kwargs['isLeg']), ('leg_r', 'global_ctrl.r_leg', True))
        self.assertEqual(kwargs['inputs']['input_footroll'], 'foot_r_ik_ctrl')
        dialog.preset_combo.setCurrentText('arm')
        self.assertEqual(dialog.values()[0]['name'], 'arm_r')
        # modules without presets don't show the combo
        self.assertTrue(rb.AddModuleDialog(self.classes['Wing']).preset_combo.isHidden())

    def test_bind_joints_output_dropdown(self):
        """ The bind joints output dropdown follows the options being edited (preset, chain count). """
        dialog = rb.AddModuleDialog(self.classes['Limb'])
        dialog.preset_combo.setCurrentText('leg')
        editor = dialog.form.fields['bind_joints']
        # + picks the first unused output
        editor.add_row(editor._next_key(), 'thigh_l')
        editor.add_row(editor._next_key(), 'calf_l')
        key_field = editor.table.cellWidget(0, 0)
        self.assertIsInstance(key_field, rb.OutputChoice)
        key_field.refresh()
        labels = [key_field.itemText(i) for i in range(key_field.count())]
        self.assertIn('bone 01', labels)
        self.assertIn('footroll end', labels)
        self.assertEqual(list(dialog.form.kwargs()['bind_joints']), labels[:2])
        self.assertEqual(key_field.itemData(labels.index('fk thigh'), QtCore.Qt.ToolTipRole), 'thigh_l_fk_ctrl')
        # a label that isn't an output is flagged
        key_field.setEditText('bone 09')
        self.assertIn('Not an output', key_field.toolTip())
        key_field.setEditText('bone 01')
        self.assertEqual(key_field.toolTip(), 'leg_01_l_ikfk_srt')

        chain = rb.AddModuleDialog(self.classes['GenericChain'])
        chain.guide_form.fields['count'].setValue(5)
        self.assertIn('05', chain.form.module_outputs())
        self.assertNotIn('06', chain.form.module_outputs())

    def test_modeless_add(self):
        ui = rb.RigBuilderUI()
        self._select_library(ui, 'Limb')
        ui.add_module()
        dialog = ui._add_dialog
        self.assertTrue(dialog.isVisible())
        self.assertFalse(dialog.isModal())
        cmds.createNode('transform', name='chest_ctrl')
        cmds.select('chest_ctrl')
        dialog.form.fields['inputs'].table.cellWidget(0, 1).pick()
        self.assertEqual(dialog.form.kwargs()['inputs']['input_fk'], 'chest_ctrl')
        dialog.accept()
        self.assertIsNotNone(builder.find_module('arm_l'))
        # same name again: the dialog stays open
        self._select_library(ui, 'Limb')
        ui.add_module()
        ui._add_dialog.accept()
        self.assertIn('already exists', self.messages[-1])
        self.assertTrue(ui._add_dialog.isVisible())
        ui._add_dialog.reject()


class TestMainWindow(UITestCase):

    def setUp(self):
        super(TestMainWindow, self).setUp()
        self.arm = builder.add_module(self.classes['Limb'], builder.module_defaults(self.classes['Limb']))
        self.clavicle = builder.add_module(self.classes['Clavicle'], builder.module_defaults(self.classes['Clavicle']))
        self.ui = rb.RigBuilderUI()

    def _select(self, root):
        self.ui.guides_tree.clearSelection()
        for i in range(self.ui.guides_tree.topLevelItemCount()):
            item = self.ui.guides_tree.topLevelItem(i)
            if cmds.ls(item.data(0, QtCore.Qt.UserRole), long=True) == cmds.ls(root, long=True):
                item.setSelected(True)

    def _shown_name(self):
        return self.ui.options_form.fields['name'].text()

    def test_apply_rename_mirror_build(self):
        self._select(self.arm)
        self.assertEqual(cmds.ls(sl=True, long=True), cmds.ls(self.arm, long=True))
        self.ui.options_form.fields['name'].setText('armB_l')
        self.ui.options_form.fields['stretch'].setChecked(True)
        self.ui.apply_options()
        root = builder.find_module('armB_l')
        self.assertTrue(guide.module_kwargs(root)['stretch'])
        self._select(root)
        self.ui.mirror_modules()
        self.assertIsNotNone(builder.find_module('armB_r'))
        cmds.select('armB_r_bone01_guide')
        self.ui.maya_selection_changed()
        self.assertEqual([item.text(0) for item in self.ui.guides_tree.selectedItems()], ['armB_r'])
        self.ui.build_rig()
        self.assertTrue(builder.is_built())
        # the progress bar reached the end and is hidden once built
        self.assertEqual(self.ui.build_progress.value(), self.ui.build_progress.maximum())
        self.assertFalse(self.ui.build_progress.isVisible())
        self.ui.unbuild_rig()
        self.assertFalse(builder.is_built())

    def test_unsaved_edits_are_flagged(self):
        self._select(self.arm)
        self.assertFalse(self.ui.options_dirty())
        self.ui.options_form.fields['pv_distance'].setValue(20.0)
        self.assertTrue(self.ui.options_dirty())
        self.assertIn('unsaved', self.ui.options_label.text())
        # refresh (eg. undo) keeps the edits
        self.ui.refresh_guides()
        self.assertEqual(self.ui.options_form.fields['pv_distance'].value(), 20.0)
        self.ui.show_options(force=True)
        self.assertFalse(self.ui.options_dirty())

    def test_viewport_selection_keeps_edits(self):
        self._select(self.arm)
        self.ui.options_form.fields['pv_distance'].setValue(20.0)
        cmds.select('clavicle_l_clavicle_guide')
        self.ui.maya_selection_changed()
        self.assertEqual(self._shown_name(), 'arm_l')
        self.assertIn('Apply or Revert', self.ui.status_label.text())

    def test_switching_guides_asks(self):
        self._select(self.arm)
        self.ui.options_form.fields['pv_distance'].setValue(20.0)
        # cancel: stays on the edited guide
        self.answer = QtWidgets.QMessageBox.Cancel
        self._select(self.clavicle)
        self.assertEqual(self._shown_name(), 'arm_l')
        self.assertEqual(self.ui.options_form.fields['pv_distance'].value(), 20.0)
        # discard: switches, nothing stored
        self.answer = QtWidgets.QMessageBox.Discard
        self._select(self.clavicle)
        self.assertEqual(self._shown_name(), 'clavicle_l')
        self.assertEqual(guide.module_kwargs(self.arm)['pv_distance'], 50.0)
        # apply: stored then switched
        self._select(self.arm)
        self.ui.options_form.fields['pv_distance'].setValue(25.0)
        self.answer = QtWidgets.QMessageBox.Apply
        self._select(self.clavicle)
        self.process_events()
        self.assertEqual(guide.module_kwargs(builder.find_module('arm_l'))['pv_distance'], 25.0)

    def test_guide_options_of_the_selected_guide(self):
        cls = self.classes['Tail']
        tail = builder.add_module(cls, dict(builder.module_defaults(cls), name='tail'), guide_options={'count': 4})
        self.ui.refresh_guides()
        self._select(tail)
        self.assertFalse(self.ui.guide_box.isHidden())
        self.assertEqual(self.ui.guide_form.fields['count'].value(), 4)
        self.ui.guide_form.fields['count'].setValue(7)
        self.assertTrue(self.ui.options_dirty())
        # the bind joints dropdown follows the edited count
        self.assertIn('06', self.ui.options_form.module_outputs())
        self.ui.apply_options()
        self.assertFalse(self.ui.options_dirty())
        tail = builder.find_module('tail')
        self.assertEqual(len(guide.get_guide_nodes(tail)), 7)
        self.assertEqual(self._shown_name(), 'tail')
        # modules without guide options hide the box
        self._select(self.clavicle)
        self.assertTrue(self.ui.guide_box.isHidden())

    def test_sample_guides_buttons(self):
        cls = self.classes['Tail']
        tail = builder.add_module(cls, dict(builder.module_defaults(cls), name='tail'), guide_options={'count': 4})
        self.ui.refresh_guides()
        self._select(tail)
        self.assertTrue(self.ui.samples_row.isHidden())
        self.ui.guide_form.fields['sample_guides'].setChecked(True)
        self.ui.apply_options()
        self.assertFalse(self.ui.samples_row.isHidden())
        # unapplied edits first
        self.ui.options_form.fields['size'].setValue(9.0)
        self.ui.snap_sample_guides()
        self.assertIn('Apply or Revert', self.ui.status_label.text())
        self.ui.show_options(force=True)
        self.ui.snap_sample_guides()
        self.assertIn('No bind joint', self.ui.status_label.text())
        self.ui.spread_sample_guides()
        self.assertIn('spread', self.ui.status_label.text())

    def test_bind_joints_outputs_of_the_selected_guide(self):
        self._select(self.arm)
        self.assertIn('bone 01', self.ui.options_form.module_outputs())
        # unapplied edits are taken into account
        fk_names = self.ui.options_form.fields['fk_names']
        fk_names.set_value(['shoulder', 'elbow', 'wrist'])
        self.assertIn('fk shoulder', self.ui.options_form.module_outputs())
        self._select(self.clavicle)
        self.assertEqual(list(self.ui.options_form.module_outputs()), ['control'])

    def test_guide_presets(self):
        shipped_path = builder.PRESETS_PATH
        builder.PRESETS_PATH = os.path.join(tempfile.mkdtemp(), '_presets')
        self.addCleanup(setattr, builder, 'PRESETS_PATH', shipped_path)
        menu = self.ui.presets_button.menu()
        self.ui._fill_presets_menu()
        self.assertEqual([action.text() for action in menu.actions() if action.text()], ['No guide presets', 'Save as Preset...'])

        self.ui.save_preset('arm_test')
        self.assertEqual(builder.guide_presets(), ['arm_test'])
        # replacing asks, Yes overwrites
        self.ui.save_preset('arm_test')
        self.assertIn('Replace the "arm_test" guide preset?', self.messages[-1])

        self.ui._fill_presets_menu()
        load_action = [action for action in menu.actions() if action.text() == 'Arm test'][0]
        # Yes replaces the scene guides
        load_action.trigger()
        self.assertEqual(sorted(module['name'] for module in builder.list_modules()), ['arm_l', 'clavicle_l'])
        # No adds them: the names already exist, reported
        self.answer = QtWidgets.QMessageBox.No
        load_action.trigger()
        self.assertIn('already exists', self.messages[-1])


class TestScriptJobs(UITestCase):

    def test_deleted_window_callback(self):
        ui = rb.RigBuilderUI()
        callback = ui._job_callback(ui.maya_selection_changed)
        callback()
        killed = []
        ui.kill_script_jobs = lambda: killed.append(True)
        shiboken.delete(ui)
        self.assertFalse(is_valid(ui))
        callback()
        self.assertEqual(killed, [True])

    def test_stray_jobs(self):
        jobs = ["12: event=['SelectionChanged', <function RigBuilderUI._job_callback.<locals>.run at 0x1>]",
                "13: event=['idle', <function other at 0x2>]"]
        killed = []

        def script_job(*args, **kwargs):
            if kwargs.get('listJobs'):
                return jobs
            killed.append(kwargs.get('kill'))

        with mock.patch.object(rb.cmds, 'scriptJob', side_effect=script_job):
            rb.kill_stray_script_jobs()
        self.assertEqual(killed, [12])


class TestConnections(UITestCase):
    """ Driver dropdowns, driver status and the connection check. """

    def setUp(self):
        super(TestConnections, self).setUp()
        builder.add_module(self.classes['Clavicle'], builder.module_defaults(self.classes['Clavicle']))
        self.arm = builder.add_module(self.classes['Limb'], builder.module_defaults(self.classes['Limb']))
        self.ui = rb.RigBuilderUI()

    def _select(self, root):
        self.ui.guides_tree.clearSelection()
        for i in range(self.ui.guides_tree.topLevelItemCount()):
            item = self.ui.guides_tree.topLevelItem(i)
            item.setSelected(cmds.ls(item.data(0, QtCore.Qt.UserRole), long=True) == cmds.ls(root, long=True))

    def _input_field(self, key):
        editor = self.ui.options_form.fields['inputs']
        for row, (name, _) in enumerate(editor._rows()):
            if name == key:
                return editor.table.cellWidget(row, 1)

    def test_dropdown(self):
        self._select(self.arm)
        field = self._input_field('input_fk')
        menu = field.menu_button.menu()
        menu.aboutToShow.emit()
        groups = {action.text(): action.menu() for action in menu.actions()}
        self.assertEqual(list(groups)[0], 'Rig')
        self.assertIn('clavicle_l', groups)
        self.assertIn('arm_l', groups)
        action = [a for a in groups['clavicle_l'].actions() if a.text().endswith('clavicle_l_ctrl')][0]
        field.set_value('global_ctrl')
        action.trigger()
        self.assertEqual(field.value(), 'clavicle_l_ctrl')
        # attribute paths keep their attribute
        ikfk = self.ui.options_form.fields['ikfk']
        ikfk.choose('settings_ctrl')
        self.assertEqual(ikfk.value(), 'settings_ctrl.l_arm')

    def test_driver_status(self):
        self._select(self.arm)
        field = self._input_field('input_fk')
        self.assertEqual(field.line_edit.property('status'), 'module')
        self.assertIn('clavicle_l', field.line_edit.toolTip())
        # hand_l_ik_ctrl: no Hand module
        self.assertEqual(self._input_field('input_ik').line_edit.property('status'), 'missing')
        field.set_value('nothing_ctrl')
        self.assertEqual(field.line_edit.property('status'), 'missing')
        self.assertEqual(self.ui.options_form.fields['parent'].line_edit.property('status'), 'module')
        # other string options aren't validated
        self.assertIsNone(self.ui.options_form.fields['name'].property('status'))

    def test_guides_list_shows_issues(self):
        items = {self.ui.guides_tree.topLevelItem(i).text(0): self.ui.guides_tree.topLevelItem(i)
                 for i in range(self.ui.guides_tree.topLevelItemCount())}
        self.assertIn('hand_l_ik_ctrl', items['arm_l'].toolTip(0))
        self.assertEqual(items['arm_l'].foreground(0).color().name(), rb.SEVERITY_COLORS['warning'])

    def test_check_dialog(self):
        issues = self.ui.show_check()
        dialog = self.ui._check_dialog
        self.assertTrue(dialog.isVisible())
        self.assertEqual(dialog.tree.topLevelItemCount(), len(issues))
        self.assertIn('warning', dialog.summary_label.text())
        # double click: selects the module and focuses the input at fault
        item = [dialog.tree.topLevelItem(i) for i in range(dialog.tree.topLevelItemCount())
                if dialog.tree.topLevelItem(i).data(0, QtCore.Qt.UserRole)['key'] == 'input_ik'][0]
        dialog.tree.itemDoubleClicked.emit(item, 0)
        self.assertEqual(self.ui.options_form.fields['name'].text(), 'arm_l')
        # fixing the driver updates the open dialog on refresh
        builder.add_module(self.classes['Hand'], builder.module_defaults(self.classes['Hand']))
        self.ui.refresh_guides()
        messages = [dialog.tree.topLevelItem(i).text(2) for i in range(dialog.tree.topLevelItemCount())]
        self.assertFalse([message for message in messages if 'hand_l_ik_ctrl' in message])
        dialog.close()

    def test_build_asks_on_issues(self):
        self.answer = QtWidgets.QMessageBox.No
        self.ui.build_rig()
        self.assertFalse(builder.is_built())
        self.assertIn('Build anyway?', self.messages[-1])
        self.assertTrue(self.ui._check_dialog.isVisible())
        self.answer = QtWidgets.QMessageBox.Yes
        self.ui.build_rig()
        self.assertTrue(builder.is_built())

    def test_fields_never_touch_the_style(self):
        """ In Maya style() wraps the shared QProxyStyle, PySide can delete it with the wrapper (the add dialog
        then failed on every driver field). """
        with mock.patch.object(QtWidgets.QWidget, 'style', side_effect=AssertionError('style() used')):
            dialog = rb.AddModuleDialog(self.classes['Limb'], self.ui.catalog)
            field = dialog.form.fields['inputs'].table.cellWidget(0, 1)
            field.set_value('nothing_ctrl')
            self.assertEqual(field.line_edit.property('status'), 'missing')
            self.assertEqual(field.line_edit.styleSheet(), rb.FLAGGED_STYLE)
            field.set_value('global_ctrl')
            self.assertEqual(field.line_edit.styleSheet(), '')
            dialog.close()
