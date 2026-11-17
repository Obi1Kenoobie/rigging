"""Rig Baker window: bakes FBX skeleton animations onto rig builder rigs (see rigging.tools.rig_baker), with the
look of the cinematics rigBaker tool.

Each row bakes an FBX animation (FBX folder) onto a rig: a rig file (rigs folder) referenced in the row
namespace, or a rig already in the scene. Rows bake into the current scene (several rigs at once), or each in
a new scene saved in the output folder (<fbx name>.ma). Sessions (folders, options and rows) are saved and
loaded as JSON files.

    from rigging.ui import rig_baker
    rig_baker.show()
"""
import functools
import glob
import json
import logging
import os
import traceback

import maya.cmds as cmds
from maya.app.general.mayaMixin import MayaQWidgetDockableMixin

from rigging.tools import rig_baker
from rigging.ui.qt import QtCore, QtWidgets

logger = logging.getLogger(__name__)

WINDOW_TITLE = 'Rig Baker'
LAST_DIR_OPTION = 'rigBakerLastDir'
FOLDER_OPTION = 'rigBaker{}Folder'
# joints further than these from the animation are listed as errors in the report
POSITION_TOLERANCE = 0.1
ROTATION_TOLERANCE = 1.0
# rig combo entry: the rig of the scene in the row namespace
SCENE_RIG = '<scene>'

# look of the cinematics rigBaker tool
ROW_COLORS = ('#2e2e2e', '#333333')
HEADER_STYLE = 'color: #aaaaaa; font-weight: bold;'
STYLE_SHEET = """
QWidget { background-color: #252525; color: #dddddd; }
QLabel { color: #cccccc; background-color: transparent; }
QLineEdit, QPlainTextEdit {
  background-color: #333333; color: #dddddd; border: 1px solid #555; border-radius: 4px; padding: 3px 6px;
}
QLineEdit:hover { border-color: #888; }
QComboBox {
  background-color: #3a3a3a; color: #dddddd; border: 1px solid #555; border-radius: 4px; padding: 2px 6px;
}
QComboBox:hover { border-color: #888; }
QComboBox QAbstractItemView { background-color: #3a3a3a; color: #dddddd; selection-background-color: #5080c0; }
QMenuBar { background-color: #2a2a2a; color: #cccccc; }
QMenuBar::item:selected { background-color: #3a3a3a; }
QMenu { background-color: #2e2e2e; color: #cccccc; border: 1px solid #555; }
QMenu::item:selected { background-color: #4a70b0; }
QScrollArea { border: 1px solid #444; border-radius: 4px; }
QScrollBar:vertical { background: #2a2a2a; width: 10px; border-radius: 5px; }
QScrollBar::handle:vertical { background: #555; border-radius: 5px; min-height: 20px; }
QProgressBar { background-color: #333333; border: 1px solid #555; border-radius: 4px; text-align: center; }
QProgressBar::chunk { background-color: #1a5a1a; border-radius: 4px; }
"""


def report_errors(func):
    """ Shows errors raised by UI actions in a message box instead of losing them in the script editor. """
    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
        try:
            return func(self, *args, **kwargs)
        except Exception as error:
            logger.error(traceback.format_exc())
            QtWidgets.QMessageBox.warning(self, WINDOW_TITLE, str(error) or type(error).__name__)
    return wrapper


def last_dir():
    if cmds.optionVar(exists=LAST_DIR_OPTION):
        return cmds.optionVar(query=LAST_DIR_OPTION)
    return cmds.workspace(query=True, rootDirectory=True)


def set_last_dir(path):
    cmds.optionVar(stringValue=(LAST_DIR_OPTION, os.path.dirname(path) if os.path.isfile(path) else path))


def rig_file(namespace):
    """ str | None: File of a referenced rig (its namespace), None for a rig living in the scene. """
    global_ctrl = namespace + 'global_ctrl'
    if cmds.referenceQuery(global_ctrl, isNodeReferenced=True):
        return cmds.referenceQuery(global_ctrl, filename=True, withoutCopyNumber=True)
    return None


def scan_folder(folder, patterns):
    """ list[str]: Files of a folder and its sub folders matching the patterns (eg. ['*.fbx']), sorted. """
    if not folder or not os.path.isdir(folder):
        return []
    paths = set()
    for pattern in patterns:
        paths.update(os.path.normpath(path).replace('\\', '/')
                     for path in glob.glob(os.path.join(folder, '**', pattern), recursive=True))
    return sorted(paths, key=lambda path: path.lower())


def normalize_namespace(namespace):
    """ str: '' or 'name:'. """
    namespace = namespace.strip().strip(':')
    return namespace + ':' if namespace else ''


def _error_lines(errors, mode):
    errors = [(name, distance, angle) for name, distance, angle in errors
              if distance > POSITION_TOLERANCE or angle > ROTATION_TOLERANCE]
    if not errors:
        return ['  {}: every joint matches the animation.'.format(mode)]
    lines = ['  {}: {} joints differ from the animation (max distance, max angle):'.format(mode, len(errors))]
    return lines + ['    {}: {:.2f}, {:.1f} deg'.format(name, distance, angle) for name, distance, angle in errors]


def report_text(fbx_path, result, rig=''):
    """ Readable bake report: frames, baked/skipped controls and the joints not matching the animation, in FK
    and IK. """
    start, end = result['frames']
    lines = ['{}{}: frames {:g}-{:g}, {} controls baked.'.format('{} <- '.format(rig) if rig else '',
                                                                  os.path.basename(fbx_path), start, end,
                                                                  len(result['baked']))]
    lines += _error_lines(result['errors'], 'FK')
    if result.get('ik_errors'):
        lines += _error_lines(result['ik_errors'], 'IK')
    if result['missing_joints']:
        lines.append('  Not in the animation: ' + ', '.join(result['missing_joints']))
    skipped = {ctrl: reason for ctrl, reason in result['skipped'].items() if 'moves no joint' not in reason}
    if skipped:
        lines.append('  Controls not baked:')
        lines += ['    {}: {}'.format(ctrl, reason) for ctrl, reason in sorted(skipped.items())]
    return '\n'.join(lines)


def round_button(label, color='#4a4a4a', min_width=28, min_height=28, tip='', bold_size=None):
    """ QPushButton: rounded colored button (rigBaker look). """
    button = QtWidgets.QPushButton(label)
    button.setMinimumSize(min_width, min_height)
    if tip:
        button.setToolTip(tip)
    button.setStyleSheet('QPushButton { background-color: %s; color: #dddddd; border: 1px solid #666;'
                         ' border-radius: 6px; padding: 2px 8px; }'
                         'QPushButton:hover { background-color: #5a5a5a; }'
                         'QPushButton:pressed { background-color: #2a2a2a; }'
                         'QPushButton:disabled { color: #777777; }' % color)
    if bold_size:
        font = button.font()
        font.setPointSize(bold_size)
        font.setBold(True)
        button.setFont(font)
    return button


def fill_combo(combo, items, value=None):
    """ Fills a combo with (label, data) items, selecting value (data, the current one by default). A value
    missing from the items (eg. a session file outside the folder) is added. """
    value = combo.currentData() if value is None else value
    combo.blockSignals(True)
    combo.clear()
    for label, data in items:
        combo.addItem(label, data)
    index = combo.findData(value) if value is not None else -1
    if index < 0 and value:
        combo.addItem(os.path.basename(value), value)
        combo.setItemData(combo.count() - 1, value, QtCore.Qt.ToolTipRole)
        index = combo.count() - 1
    combo.setCurrentIndex(max(index, 0))
    combo.blockSignals(False)


class BakeEntryWidget(QtWidgets.QWidget):
    """ One bake: [checkbox] [namespace] [rig] [FBX animation] [matcher] [X]. """
    remove_requested = QtCore.Signal(object)

    def __init__(self, rigs, animations, matchers, parent=None):
        super(BakeEntryWidget, self).__init__(parent)
        self.setObjectName('bakeEntry')
        self.setAttribute(QtCore.Qt.WA_StyledBackground, True)
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(6)

        self.check = QtWidgets.QCheckBox()
        self.check.setChecked(True)
        self.check.setFixedWidth(20)
        self.namespace_edit = QtWidgets.QLineEdit()
        self.namespace_edit.setPlaceholderText('namespace...')
        self.namespace_edit.setToolTip('Rig namespace: rig files are referenced in it (the file name when empty),\n'
                                       '"(in scene)" uses the scene rig in it (empty: no namespace).')
        self.namespace_edit.setMinimumWidth(80)
        self.rig_combo = QtWidgets.QComboBox()
        self.rig_combo.setMinimumWidth(130)
        self.fbx_combo = QtWidgets.QComboBox()
        self.fbx_combo.setMinimumWidth(150)
        self.matcher_combo = QtWidgets.QComboBox()
        self.matcher_combo.setMinimumWidth(110)
        self.refresh(rigs, animations, matchers)
        remove = round_button('X', color='#6a2a2a', min_width=26, min_height=26, tip='Remove entry')
        remove.setFixedWidth(28)
        remove.clicked.connect(lambda: self.remove_requested.emit(self))

        layout.addWidget(self.check)
        layout.addWidget(self.namespace_edit, 1)
        layout.addWidget(self.rig_combo, 2)
        layout.addWidget(self.fbx_combo, 3)
        layout.addWidget(self.matcher_combo, 2)
        layout.addWidget(remove)
        self.rig_combo.currentIndexChanged.connect(self.default_namespace)

    def refresh(self, rigs, animations, matchers):
        fill_combo(self.rig_combo, rigs)
        fill_combo(self.fbx_combo, animations)
        fill_combo(self.matcher_combo, matchers)

    def default_namespace(self):
        """ Rig files are referenced in a namespace named after the file unless another one is set. """
        rig = self.rig_combo.currentData()
        if rig and rig != SCENE_RIG and not self.namespace_edit.text().strip():
            self.namespace_edit.setText(os.path.splitext(os.path.basename(rig))[0])

    def set_color(self, color):
        self.setStyleSheet('QWidget#bakeEntry { background-color: %s; border-radius: 4px; }' % color)

    def is_checked(self):
        return self.check.isChecked()

    def data(self):
        """ dict: {'checked', 'namespace', 'rig' (file, SCENE_RIG or None), 'fbx', 'matcher' (None: automatic)}. """
        return {'checked': self.is_checked(), 'namespace': self.namespace_edit.text().strip(),
                'rig': self.rig_combo.currentData(), 'fbx': self.fbx_combo.currentData(),
                'matcher': self.matcher_combo.currentData()}

    def set_data(self, rigs, animations, matchers, data):
        self.check.setChecked(data.get('checked', True))
        fill_combo(self.rig_combo, rigs, data.get('rig'))
        fill_combo(self.fbx_combo, animations, data.get('fbx'))
        fill_combo(self.matcher_combo, matchers, data.get('matcher'))
        self.namespace_edit.setText(data.get('namespace', ''))


class RigBakerUI(MayaQWidgetDockableMixin, QtWidgets.QWidget):
    OBJECT_NAME = 'rigBakerUI'
    FOLDERS = (('fbx', 'FBX Source Folder:', 'Folder of the FBX animations (sub folders included).',
                'Path to folder containing FBX animations...'),
               ('rig', 'Rigs Source Folder:', 'Folder of the rig files (.ma / .mb, sub folders included).',
                'Path to folder containing rig files (.ma / .mb)...'),
               ('matcher', 'Matchers Folder:', 'Folder of the matcher JSON files (Controls Matcher format).',
                'Path to folder containing matcher .json files...'),
               ('output', 'Output Folder:', 'Empty: bakes into the current scene.\nSet: each entry is baked in a '
                                            'new scene referencing its rig file, saved here (<fbx name>.ma).',
                'Empty: bake into the current scene'))

    def __init__(self, parent=None):
        super(RigBakerUI, self).__init__(parent=parent)
        self.setObjectName(self.OBJECT_NAME)
        self.setWindowTitle(WINDOW_TITLE)
        # a plain QWidget only paints its style sheet background with this (the original is a QMainWindow)
        self.setAttribute(QtCore.Qt.WA_StyledBackground, True)
        self.setStyleSheet(STYLE_SHEET)
        self.setMinimumWidth(700)
        self.entries = []
        self.create_widgets()
        self.create_layout()
        self.create_connections()
        for key, _, _, _ in self.FOLDERS:
            option = FOLDER_OPTION.format(key.capitalize())
            if cmds.optionVar(exists=option):
                self.folder_edits[key].setText(cmds.optionVar(query=option))

    # -------------------------------------------------------------- setup

    def create_widgets(self):
        self.menu_bar = QtWidgets.QMenuBar()
        file_menu = self.menu_bar.addMenu('File')
        self.save_session_action = file_menu.addAction('Save Session...')
        self.load_session_action = file_menu.addAction('Load Session...')
        file_menu.addSeparator()
        self.add_all_action = file_menu.addAction('Add Entries For Every FBX')
        self.add_all_action.setToolTip('One entry per FBX of the folder, with the rig and matcher of the last entry.')
        self.save_matcher_action = file_menu.addAction('Save Automatic Matcher...')
        self.save_matcher_action.setToolTip('Writes the automatic control/joint matches of the first checked entry rig\n'
                                            'to a JSON file to edit with the Controls Matcher tool.')

        self.folder_edits, self.folder_buttons = {}, {}
        for key, _, tip, placeholder in self.FOLDERS:
            edit = QtWidgets.QLineEdit()
            edit.setToolTip(tip)
            edit.setPlaceholderText(placeholder)
            self.folder_edits[key] = edit
            self.folder_buttons[key] = round_button('...', min_width=32, tip='Browse')

        self.select_all_check = QtWidgets.QCheckBox('Select All')
        self.select_all_check.setChecked(True)
        self.select_all_check.setToolTip('Checks / unchecks every entry, only the checked ones are baked.')
        self.select_all_check.setStyleSheet(HEADER_STYLE)
        self.entry_widget = QtWidgets.QWidget()
        self.entry_layout = QtWidgets.QVBoxLayout(self.entry_widget)
        self.entry_layout.setSpacing(2)
        self.entry_layout.setContentsMargins(2, 2, 2, 2)
        self.entry_layout.addStretch()
        self.entry_scroll = QtWidgets.QScrollArea()
        self.entry_scroll.setWidgetResizable(True)
        self.entry_scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.entry_scroll.setWidget(self.entry_widget)
        self.clear_button = round_button('Clear', color='#5a3a1a', tip='Removes every entry.')
        self.add_button = round_button('+', color='#1a3a6a', min_width=34, min_height=30, tip='Add new entry',
                                       bold_size=14)

        self.frame_rate_check = QtWidgets.QCheckBox('Use the FBX frame rate and range')
        self.frame_rate_check.setChecked(True)
        self.keep_source_check = QtWidgets.QCheckBox('Keep the imported animation')
        self.keep_source_check.setToolTip('Keeps the FBX skeleton (bakeSource namespace) to compare with the rig,\n'
                                          'baking in the current scene only (the last entry one).')
        self.ik_check = QtWidgets.QCheckBox('Bake IK controls')
        self.ik_check.setChecked(True)
        self.ik_check.setToolTip('IK controls follow the joints they drive in IK, pole vectors the limb bend:\n'
                                 'the animation plays in FK and in IK.')
        self.ik_mode_check = QtWidgets.QCheckBox('Leave the rig in IK')
        self.ik_mode_check.setToolTip('Switches the IKFK blends to IK once baked, otherwise FK.')

        self.bake_button = round_button('BAKE', color='#1a5a1a', min_height=36, tip='Bakes the checked entries',
                                        bold_size=11)
        self.progress = QtWidgets.QProgressBar()
        self.progress.setVisible(False)
        self.report_edit = QtWidgets.QPlainTextEdit()
        self.report_edit.setReadOnly(True)
        self.report_edit.setPlaceholderText('Bake report')

    def create_layout(self):
        def separator():
            line = QtWidgets.QFrame()
            line.setFrameShape(QtWidgets.QFrame.HLine)
            line.setFrameShadow(QtWidgets.QFrame.Sunken)
            return line

        folders = QtWidgets.QGridLayout()
        folders.setColumnStretch(1, 1)
        for row, (key, label, _, _) in enumerate(self.FOLDERS):
            folders.addWidget(QtWidgets.QLabel(label), row, 0)
            folders.addWidget(self.folder_edits[key], row, 1)
            folders.addWidget(self.folder_buttons[key], row, 2)

        header = QtWidgets.QHBoxLayout()
        header.setContentsMargins(6, 2, 6, 2)
        header.setSpacing(6)
        header.addWidget(self.select_all_check)
        for label, stretch in (('Namespace', 1), ('Rig', 2), ('FBX Animation', 3), ('Rig Matcher', 2)):
            header_label = QtWidgets.QLabel(label)
            header_label.setStyleSheet(HEADER_STYLE)
            header.addWidget(header_label, stretch)
        header.addSpacing(34)

        entry_buttons = QtWidgets.QHBoxLayout()
        entry_buttons.addWidget(self.clear_button)
        entry_buttons.addStretch()
        entry_buttons.addWidget(self.add_button)

        checks = QtWidgets.QGridLayout()
        checks.addWidget(self.frame_rate_check, 0, 0)
        checks.addWidget(self.keep_source_check, 1, 0)
        checks.addWidget(self.ik_check, 0, 1)
        checks.addWidget(self.ik_mode_check, 1, 1)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(6)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setMenuBar(self.menu_bar)
        layout.addLayout(folders)
        layout.addWidget(separator())
        layout.addLayout(header)
        layout.addWidget(self.entry_scroll, 2)
        layout.addLayout(entry_buttons)
        layout.addWidget(separator())
        layout.addLayout(checks)
        layout.addWidget(self.bake_button)
        layout.addWidget(self.progress)
        layout.addWidget(self.report_edit, 1)

    def create_connections(self):
        self.save_session_action.triggered.connect(self.save_session)
        self.load_session_action.triggered.connect(self.load_session)
        self.add_all_action.triggered.connect(self.add_all_animations)
        self.save_matcher_action.triggered.connect(self.save_matcher)
        for key, edit in self.folder_edits.items():
            edit.editingFinished.connect(self.refresh_entries)
            self.folder_buttons[key].clicked.connect(functools.partial(self.browse_folder, key))
        self.select_all_check.toggled.connect(self.check_all)
        self.clear_button.clicked.connect(self.clear_entries)
        self.add_button.clicked.connect(lambda: self.add_entry())
        self.bake_button.clicked.connect(self.bake)
        self.ik_check.toggled.connect(self.ik_mode_check.setEnabled)

    # -------------------------------------------------------------- folders and combo items

    def folder(self, key):
        return self.folder_edits[key].text().strip()

    def set_folder(self, key, path):
        self.folder_edits[key].setText(path)
        cmds.optionVar(stringValue=(FOLDER_OPTION.format(key.capitalize()), path))

    def browse_folder(self, key):
        path = QtWidgets.QFileDialog.getExistingDirectory(self, 'Select Folder', self.folder(key) or last_dir())
        if path:
            self.set_folder(key, path)
            self.refresh_entries()

    def _items(self, key, patterns):
        folder = self.folder(key)
        return [(os.path.relpath(path, folder).replace('\\', '/'), path) for path in scan_folder(folder, patterns)]

    def rig_items(self):
        return [('-- Rig --', None), ('(in scene)', SCENE_RIG)] + self._items('rig', ['*.ma', '*.mb'])

    def animation_items(self):
        return [('-- FBX --', None)] + self._items('fbx', ['*.fbx'])

    def matcher_items(self):
        return [('Automatic', None)] + self._items('matcher', ['*.json'])

    def all_items(self):
        return self.rig_items(), self.animation_items(), self.matcher_items()

    def refresh_entries(self):
        for key, _, _, _ in self.FOLDERS:
            cmds.optionVar(stringValue=(FOLDER_OPTION.format(key.capitalize()), self.folder(key)))
        items = self.all_items()
        for entry in self.entries:
            entry.refresh(*items)

    # -------------------------------------------------------------- entries

    def add_entry(self, data=None, items=None):
        """ BakeEntryWidget: New entry (data: see BakeEntryWidget.data()), with the rig, namespace and matcher
        of the last entry by default. """
        items = items or self.all_items()
        entry = BakeEntryWidget(*items, parent=self.entry_widget)
        if data is None and self.entries:
            data = dict(self.entries[-1].data(), fbx=None, checked=True)
        if data:
            entry.set_data(*items, data=data)
        entry.remove_requested.connect(self.remove_entry)
        # before the stretch at the end
        self.entry_layout.insertWidget(self.entry_layout.count() - 1, entry)
        self.entries.append(entry)
        self.recolor_rows()
        return entry

    def add_all_animations(self):
        """ One entry per FBX of the folder not in an entry yet, with the last entry rig and matcher. """
        items = self.all_items()
        template = self.entries[-1].data() if self.entries else {}
        used = {entry.data()['fbx'] for entry in self.entries}
        if self.entries and not template.get('fbx'):
            # the last entry has no animation yet, it takes the first one
            self.remove_entry(self.entries[-1])
        for _, path in items[1][1:]:
            if path not in used:
                self.add_entry(dict(template, fbx=path, checked=True), items)

    def remove_entry(self, entry):
        if entry in self.entries:
            self.entries.remove(entry)
            self.entry_layout.removeWidget(entry)
            entry.setParent(None)
            entry.deleteLater()
            self.recolor_rows()

    def clear_entries(self, confirm=True):
        if not self.entries:
            return
        if confirm:
            answer = QtWidgets.QMessageBox.question(self, WINDOW_TITLE, 'Remove every entry?',
                                                    QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
            if answer != QtWidgets.QMessageBox.Yes:
                return
        for entry in list(self.entries):
            self.remove_entry(entry)

    def check_all(self, state):
        for entry in self.entries:
            entry.check.setChecked(state)

    def recolor_rows(self):
        for index, entry in enumerate(self.entries):
            entry.set_color(ROW_COLORS[index % 2])

    # -------------------------------------------------------------- session

    def session(self):
        """ dict: Folders, options and entries (see BakeEntryWidget.data()). """
        return {'folders': {key: self.folder(key) for key, _, _, _ in self.FOLDERS},
                'options': {'use_frame_rate': self.frame_rate_check.isChecked(),
                            'keep_source': self.keep_source_check.isChecked(),
                            'ik': self.ik_check.isChecked(), 'ik_mode': self.ik_mode_check.isChecked()},
                'entries': [entry.data() for entry in self.entries]}

    def set_session(self, session):
        for key, path in session.get('folders', {}).items():
            if key in self.folder_edits:
                self.set_folder(key, path)
        options = session.get('options', {})
        self.frame_rate_check.setChecked(options.get('use_frame_rate', True))
        self.keep_source_check.setChecked(options.get('keep_source', False))
        self.ik_check.setChecked(options.get('ik', True))
        self.ik_mode_check.setChecked(options.get('ik_mode', False))
        self.clear_entries(confirm=False)
        items = self.all_items()
        for data in session.get('entries', []):
            self.add_entry(data, items)

    @report_errors
    def save_session(self):
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, 'Save Session', last_dir(), 'JSON Files (*.json)')
        if not path:
            return
        set_last_dir(path)
        with open(path, 'w') as handle:
            json.dump(self.session(), handle, indent=2)
        self.report_edit.setPlainText('Session saved to {}'.format(path))

    @report_errors
    def load_session(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, 'Load Session', last_dir(), 'JSON Files (*.json)')
        if not path:
            return
        set_last_dir(path)
        with open(path) as handle:
            self.set_session(json.load(handle))
        self.report_edit.setPlainText('Session loaded from {}'.format(path))

    # -------------------------------------------------------------- baking

    def checked_entries(self):
        """ list[dict]: Data of the checked entries, checked (rig and animation set, unique namespaces when
        baking into the current scene). """
        entries = [entry.data() for entry in self.entries if entry.is_checked()]
        if not entries:
            raise RuntimeError('Add (+) and check the entries to bake.')
        for index, data in enumerate(entries):
            if not data['rig'] or not data['fbx']:
                raise RuntimeError('Entry {}: pick its rig and FBX animation.'.format(index + 1))
            if not os.path.isfile(data['fbx']):
                raise RuntimeError('FBX file not found: {}'.format(data['fbx']))
            if data['rig'] != SCENE_RIG and not os.path.isfile(data['rig']):
                raise RuntimeError('Rig file not found: {}'.format(data['rig']))
        output = self.folder('output')
        if output:
            if not os.path.isdir(output):
                raise RuntimeError('Output folder not found: {}'.format(output))
            if any(data['rig'] == SCENE_RIG for data in entries):
                raise RuntimeError('Baking to the output folder opens new scenes: pick rig files, not "(in scene)".')
        else:
            namespaces = [self.entry_namespace(data) for data in entries]
            duplicates = sorted(set(ns.rstrip(':') or '(no namespace)' for ns in namespaces if namespaces.count(ns) > 1))
            if duplicates:
                raise RuntimeError('Several entries bake onto the same rig ({}) in the current scene: set an output '
                                   'folder or different namespaces.'.format(', '.join(duplicates)))
        return entries

    @staticmethod
    def entry_namespace(data):
        if data['rig'] == SCENE_RIG or data['namespace']:
            return normalize_namespace(data['namespace'])
        return normalize_namespace(os.path.splitext(os.path.basename(data['rig']))[0])

    def entry_rig(self, data):
        """ str: Namespace of the entry rig, referenced unless it's in the scene already. """
        namespace = self.entry_namespace(data)
        if data['rig'] == SCENE_RIG or cmds.objExists(namespace + 'global_ctrl'):
            rig_baker.rig_group(namespace)
            return namespace
        return rig_baker.reference_rig(data['rig'], namespace.rstrip(':') or None)

    @report_errors
    def save_matcher(self):
        entries = [entry.data() for entry in self.entries if entry.is_checked() and entry.data()['rig']]
        if not entries:
            raise RuntimeError('Check an entry with a rig: its rig controls are matched.')
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, 'Save Matcher', self.folder('matcher') or last_dir(),
                                                        'JSON Files (*.json)')
        if not path:
            return
        set_last_dir(path)
        namespace = self.entry_rig(entries[0])
        mapping, skipped = rig_baker.control_joint_map(namespace, ik=self.ik_check.isChecked())
        joints = rig_baker.bound_joints(rig_baker.rig_group(namespace))
        rig_baker.save_matcher(path, mapping, rig_baker.skeleton_root(list(joints.values())))
        self.refresh_entries()
        self.report_edit.setPlainText('Saved {} control matches to {}\n\nNot matched:\n{}'.format(
            len(mapping), path, '\n'.join('  {}: {}'.format(ctrl, reason) for ctrl, reason in sorted(skipped.items()))))

    @report_errors
    def bake(self):
        entries = self.checked_entries()
        output = self.folder('output')
        if output and cmds.file(query=True, modified=True):
            answer = QtWidgets.QMessageBox.question(
                self, WINDOW_TITLE, 'Baking to the output folder opens new scenes, the current one has unsaved '
                                    'changes.\n\nContinue?', QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
            if answer != QtWidgets.QMessageBox.Yes:
                return
        fbx_names = [os.path.splitext(os.path.basename(data['fbx']))[0] for data in entries]

        reports = []
        self.progress.setVisible(True)
        try:
            for index, data in enumerate(entries):
                fbx_path = data['fbx']

                def progress(step, total, message, index=index):
                    self.progress.setMaximum(total * len(entries))
                    self.progress.setValue(index * total + step)
                    self.progress.setFormat('{} - {}'.format(os.path.basename(fbx_path), message))
                    QtWidgets.QApplication.processEvents(QtCore.QEventLoop.ExcludeUserInputEvents)

                if output:
                    cmds.file(new=True, force=True)
                cmds.undoInfo(openChunk=True, chunkName='rigBake')
                try:
                    namespace = self.entry_rig(data)
                    result = rig_baker.bake_animation(fbx_path, namespace, matcher=data['matcher'],
                                                      use_frame_rate=self.frame_rate_check.isChecked(),
                                                      keep_source=(self.keep_source_check.isChecked() and not output
                                                                   and index == len(entries) - 1),
                                                      progress=progress, ik=self.ik_check.isChecked(),
                                                      ik_mode=self.ik_check.isChecked() and self.ik_mode_check.isChecked())
                finally:
                    cmds.undoInfo(closeChunk=True)
                text = report_text(fbx_path, result, namespace.rstrip(':') or '(no namespace)')
                if output:
                    name = fbx_names[index]
                    if fbx_names.count(name) > 1:
                        name = '{}_{}'.format(namespace.rstrip(':'), name)
                    scene = os.path.join(output, name + '.ma').replace('\\', '/')
                    cmds.file(rename=scene)
                    cmds.file(save=True, type='mayaAscii', force=True)
                    text += '\n  Saved ' + scene
                reports.append(text)
                self.report_edit.setPlainText('\n\n'.join(reports))
        finally:
            self.progress.setVisible(False)


def show():
    """ Shows the rig baker (one instance, dockable). """
    workspace_control = RigBakerUI.OBJECT_NAME + 'WorkspaceControl'
    if cmds.workspaceControl(workspace_control, query=True, exists=True):
        cmds.deleteUI(workspace_control)
    ui = RigBakerUI()
    ui.show(dockable=True, floating=True, width=820, height=700, retain=False)
    return ui
