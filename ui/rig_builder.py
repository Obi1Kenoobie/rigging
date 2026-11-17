"""Modular rig builder UI: add module guides, edit their options and connections, mirror, save/load
and build the rig.

Launch:
    from rigging.ui import rig_builder
    rig_builder.show()

The module options forms are generated from the module constructor arguments, so new modules
with a guide_spec() show up in the library without UI changes.
"""
import functools
import inspect
import json
import logging
import os
import traceback

import maya.cmds as cmds
from maya.app.general.mayaMixin import MayaQWidgetDockableMixin

from rigging.builder import builder
from rigging.guides import guide
from rigging.ui.qt import QtCore, QtGui, QtWidgets, is_valid


logger = logging.getLogger(__name__)

WINDOW_TITLE = 'Rig Builder'
LAST_DIR_OPTION = 'rigBuilderLastDir'
RIG_TYPES = ['anim', 'cfx', 'skin', 'muscle']
# string options holding a driver node (validated like the inputs and spaces)
DRIVER_KEYS = ('parent', 'ikfk', 'ik_attr_obj')
SEVERITY_COLORS = {'error': '#e06060', 'warning': '#e0a040'}

# dark theme matching the MetaHuman exporter, buttons get colors from an 'accent' property (see accent())
STYLESHEET = """
QWidget { background-color: #252525; color: #dddddd; }
QLabel { color: #cccccc; background: transparent; }
QToolTip { background-color: #333333; color: #dddddd; border: 1px solid #555; }

QPushButton {
    background-color: #4a4a4a; color: #dddddd;
    border: 1px solid #666; border-radius: 6px; padding: 3px 8px; min-height: 20px;
}
QPushButton:hover { background-color: #5a5a5a; }
QPushButton:pressed { background-color: #2a2a2a; }
QPushButton:disabled { background-color: #333333; color: #777777; border-color: #444; }
QPushButton[accent="blue"] { background-color: #1a3a6a; }
QPushButton[accent="blue"]:hover { background-color: #24508f; }
QPushButton[accent="green"] { background-color: #1a5a1a; font-weight: bold; }
QPushButton[accent="green"]:hover { background-color: #237523; }
QPushButton[accent="blue"]:disabled, QPushButton[accent="green"]:disabled { background-color: #333333; color: #777777; }

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #333333; color: #dddddd;
    border: 1px solid #555; border-radius: 4px; padding: 3px 6px;
}
QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover, QComboBox:hover { border-color: #888; }
QToolButton {
    background-color: #4a4a4a; color: #dddddd; border: 1px solid #666; border-radius: 4px; padding: 0px 2px;
}
QToolButton:hover { background-color: #5a5a5a; }
QToolButton::menu-indicator { image: none; width: 0px; }
QMenu { background-color: #333333; color: #dddddd; border: 1px solid #555; }
QMenu::item { padding: 4px 18px 4px 12px; }
QMenu::item:selected { background-color: #1a3a6a; }
QMenu::item:disabled { color: #777777; }
QComboBox QAbstractItemView { background-color: #333333; color: #dddddd; selection-background-color: #1a3a6a; border: 1px solid #555; }
QCheckBox { color: #cccccc; background: transparent; spacing: 6px; }
QCheckBox::indicator {
    width: 13px; height: 13px; background-color: #333333; border: 1px solid #666; border-radius: 3px;
}
QCheckBox::indicator:hover { border-color: #888; }
QCheckBox::indicator:checked { background-color: #3d7fd6; border-color: #5a95e0; }

QGroupBox {
    border: 1px solid #444; border-radius: 5px; margin-top: 14px; padding: 8px 6px 6px 6px;
    color: #aaaaaa; font-weight: bold;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }

QTreeWidget, QTableWidget, QListWidget {
    background-color: #2e2e2e; alternate-background-color: #333333;
    border: 1px solid #444; border-radius: 4px;
}
QTreeWidget::item, QTableWidget::item { padding: 2px; }
QTableWidget QLineEdit { padding: 0px 4px; }
QTableWidget QPushButton { padding: 0px; }
QTreeWidget::item:selected, QTableWidget::item:selected { background-color: #1a3a6a; color: #ffffff; }
QTreeWidget::item:hover { background-color: #3a3a3a; }
QHeaderView::section {
    background-color: #2e2e2e; color: #aaaaaa; font-weight: bold;
    border: none; border-bottom: 1px solid #444; padding: 4px 6px;
}
QTableCornerButton::section { background-color: #2e2e2e; border: none; }

QScrollArea { border: none; }
QScrollBar:vertical, QScrollBar:horizontal { background: #2a2a2a; border: none; width: 10px; height: 10px; }
QScrollBar::handle { background: #4a4a4a; border-radius: 4px; min-height: 20px; min-width: 20px; }
QScrollBar::handle:hover { background: #5a5a5a; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QSplitter::handle { background-color: #252525; }
"""


def accent(button, color):
    """ Colors a button with the stylesheet accents: 'blue' (build/add actions) or 'green' (main action). """
    button.setProperty('accent', color)
    return button


def undo_chunk(func):
    """ Runs the decorated method in a single undo chunk. """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        cmds.undoInfo(openChunk=True, chunkName=func.__name__)
        try:
            return func(*args, **kwargs)
        finally:
            cmds.undoInfo(closeChunk=True)
    return wrapper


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


def nice_name(key):
    return key.replace('_', ' ').capitalize()


def last_dir():
    if cmds.optionVar(exists=LAST_DIR_OPTION):
        return cmds.optionVar(query=LAST_DIR_OPTION)
    return cmds.workspace(query=True, rootDirectory=True)


# ------------------------------------------------------------------ option fields

class DriverCatalog(QtCore.QObject):
    """ Drivers offered to the driver fields: the rig drivers and the guided modules outputs (see
    builder.driver_catalog()), used for the completion, the dropdown menus and the driver status.
    Refreshed with the guides list, changed is emitted after a refresh. """
    changed = QtCore.Signal()

    def __init__(self, parent=None):
        super(DriverCatalog, self).__init__(parent)
        self.entries = []
        self.providers = set(builder.RIG_NODES)
        self.model = QtCore.QStringListModel(self)

    def refresh(self):
        self.entries = builder.driver_catalog()
        self.providers = set(builder.RIG_NODES) | set(entry['node'] for entry in self.entries)
        self.model.setStringList(builder.driver_suggestions(self.entries))
        self.changed.emit()

    def groups(self):
        """ Returns [(module name, None for the rig drivers, [entries])] in catalog order. """
        groups = {}
        for entry in self.entries:
            groups.setdefault(entry['module'], []).append(entry)
        return list(groups.items())

    def status(self, value):
        """ See builder.driver_status(). """
        return builder.driver_status(value, self.providers)


# driver fields whose node nothing creates (see DriverField.update_status())
FLAGGED_STATUSES = ('missing', 'guide', 'empty')
FLAGGED_STYLE = 'QLineEdit { border-color: #d08a2a; color: #e0a040; }'

DRIVER_STATUS_TIPS = {
    'module': 'Created by {}.',
    'scene': 'Existing scene node, no module creates it.',
    'missing': 'No module creates this node: it stays a temporary input and the module won\'t follow anything.',
    'guide': 'Guide locator: drive the module with a rig node instead.',
    'empty': 'No driver.'}


class DriverField(QtWidgets.QWidget):
    """ Line edit for node names with completion, a dropdown of the module outputs and a button picking
    the selected node.

    Args:
        catalog (DriverCatalog | None): Completion and dropdown drivers.
        validate (bool): Flags drivers nothing creates (needs a catalog).
        strip_namespace (bool): Picks the selected node name without its namespace.
    """
    def __init__(self, value='', catalog=None, validate=False, strip_namespace=False, parent=None):
        super(DriverField, self).__init__(parent)
        self.catalog = catalog
        self.validate = validate and catalog is not None
        self.strip_namespace = strip_namespace
        self.line_edit = QtWidgets.QLineEdit(value or '')
        self.menu_button = None
        if catalog is not None:
            completer = QtWidgets.QCompleter(catalog.model, self)
            completer.setCaseSensitivity(QtCore.Qt.CaseInsensitive)
            completer.setFilterMode(QtCore.Qt.MatchContains)
            self.line_edit.setCompleter(completer)
            self.menu_button = QtWidgets.QToolButton()
            self.menu_button.setText('▾')
            self.menu_button.setFixedWidth(24)
            self.menu_button.setToolTip('Module outputs and rig drivers')
            self.menu_button.setPopupMode(QtWidgets.QToolButton.InstantPopup)
            menu = QtWidgets.QMenu(self.menu_button)
            menu.aboutToShow.connect(self._fill_menu)
            self.menu_button.setMenu(menu)
        pick_button = QtWidgets.QPushButton('<~')
        pick_button.setFixedWidth(32)
        pick_button.setToolTip('Use the selected node')
        pick_button.clicked.connect(self.pick)

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addWidget(self.line_edit)
        if self.menu_button:
            layout.addWidget(self.menu_button)
        layout.addWidget(pick_button)

        if self.validate:
            self.line_edit.textChanged.connect(self.update_status)
            catalog.changed.connect(self.update_status)
            self.update_status()

    def _fill_menu(self):
        menu = self.menu_button.menu()
        menu.clear()
        for submenu in menu.findChildren(QtWidgets.QMenu):
            submenu.deleteLater()
        for module, entries in self.catalog.groups():
            # parented explicitly, PySide2 garbage collects the menus addMenu(title) returns
            submenu = QtWidgets.QMenu(module or 'Rig', menu)
            menu.addMenu(submenu)
            for entry in entries:
                text = entry['node'] if module is None else '{}    {}'.format(entry['label'], entry['node'])
                action = submenu.addAction(text)
                action.triggered.connect(lambda checked=False, node=entry['node']: self.choose(node))
        if not menu.actions():
            menu.addAction('No module outputs').setEnabled(False)

    def choose(self, node):
        """ Sets the driver node, keeping the attribute of attribute paths (eg. global_ctrl.l_arm). """
        attribute = self.value().partition('.')[2]
        self.set_value('{}.{}'.format(node, attribute) if attribute else node)

    def status(self):
        return self.catalog.status(self.value()) if self.catalog is not None else None

    def update_status(self):
        if not is_valid(self):
            return
        status = self.status()
        node = self.value().split('.')[0]
        owners = [entry['module'] or 'the rig' for entry in self.catalog.entries if entry['node'] == node]
        self.line_edit.setToolTip(DRIVER_STATUS_TIPS.get(status, '').format(', '.join(owners) or 'the rig'))
        if self.line_edit.property('status') != status:
            self.line_edit.setProperty('status', status)
            # styled through the field's own stylesheet: re-polishing with style() would hand PySide a wrapper
            # of Maya's shared QProxyStyle, which gets deleted with the wrapper
            self.line_edit.setStyleSheet(FLAGGED_STYLE if status in FLAGGED_STATUSES else '')

    def pick(self):
        selection = cmds.ls(selection=True)
        if selection:
            self.line_edit.setText(selection[0].rpartition(':')[2] if self.strip_namespace else selection[0])

    def value(self):
        return self.line_edit.text().strip()

    def set_value(self, value):
        self.line_edit.setText(value or '')


class ChoiceField(QtWidgets.QComboBox):
    """ Dropdown of names (control shapes, colors). The first item is None when none_label is given, a value
    missing from the names is kept as an extra item so nothing gets lost. """
    def __init__(self, names, value=None, none_label=None, parent=None):
        super(ChoiceField, self).__init__(parent)
        self.none_label = none_label
        if none_label:
            self.addItem(none_label, None)
        for name in names:
            self.addItem(name, name)
        self.set_value(value)

    def value(self):
        return self.currentData()

    def set_value(self, value):
        index = self.findData(value)
        if index < 0 and value is not None:
            self.addItem(value, value)
            index = self.count() - 1
        self.setCurrentIndex(max(index, 0))


class ColorField(QtWidgets.QWidget):
    """ RGB color (0-1 floats) shown as a swatch, clicking it opens a color picker, 'x' clears it (None). """
    edited = QtCore.Signal()

    def __init__(self, value=None, parent=None):
        super(ColorField, self).__init__(parent)
        self._value = None
        self.swatch = QtWidgets.QPushButton()
        self.swatch.setToolTip('Pick a color')
        self.swatch.clicked.connect(self.pick)
        clear_button = QtWidgets.QPushButton('x')
        clear_button.setFixedWidth(32)
        clear_button.setToolTip('No RGB color')
        clear_button.clicked.connect(lambda: self.set_value(None))

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addWidget(self.swatch)
        layout.addWidget(clear_button)
        self.set_value(value)

    def pick(self):
        initial = QtGui.QColor.fromRgbF(*self._value) if self._value else QtGui.QColor(255, 255, 255)
        color = QtWidgets.QColorDialog.getColor(initial, self, 'Control Color')
        if color.isValid():
            self.set_value([color.redF(), color.greenF(), color.blueF()])

    def value(self):
        return list(self._value) if self._value else None

    def set_value(self, value):
        self._value = [round(float(channel), 3) for channel in value] if value else None
        if self._value:
            rgb = ', '.join(str(int(round(channel * 255))) for channel in self._value)
            self.swatch.setText('{:.3f}  {:.3f}  {:.3f}'.format(*self._value))
            self.swatch.setStyleSheet('QPushButton {{ background-color: rgb({}); color: {}; }}'.format(
                rgb, 'black' if sum(self._value) > 1.5 else 'white'))
        else:
            self.swatch.setText('None')
            self.swatch.setStyleSheet('')
        self.edited.emit()


class JsonField(QtWidgets.QLineEdit):
    """ Line edit for any json value (lists, None...). Text that isn't json is used as a string,
    empty text as None. """
    def __init__(self, value=None, parent=None):
        super(JsonField, self).__init__(parent)
        self.set_value(value)
        self.setToolTip('Json value, eg. [1.0, 0.0, 0.0], null, "text"')

    def value(self):
        text = self.text().strip()
        if not text:
            return None
        try:
            return json.loads(text)
        except ValueError:
            return text

    def set_value(self, value):
        self.setText('' if value is None else json.dumps(value))


class OutputChoice(QtWidgets.QComboBox):
    """ Editable dropdown of module output labels, refreshed from choices() each time it opens (the outputs
    follow the module options being edited). A label that isn't an output is flagged.

    Args:
        choices (callable): Returns {output label: node name}.
    """
    def __init__(self, value='', choices=None, parent=None):
        super(OutputChoice, self).__init__(parent)
        self.choices = choices
        self.setEditable(True)
        self.setInsertPolicy(QtWidgets.QComboBox.NoInsert)
        self._outputs = {}
        self.refresh()
        self.setEditText(value or '')
        self.lineEdit().textChanged.connect(self.update_status)
        self.update_status()

    def refresh(self):
        """ Reloads the output labels, keeping the text. """
        text = self.currentText()
        try:
            self._outputs = dict(self.choices() if self.choices else {})
        except Exception:
            logger.exception('Rig builder: could not read the module outputs')
            self._outputs = {}
        self.blockSignals(True)
        self.clear()
        for label, node in self._outputs.items():
            self.addItem(label)
            self.setItemData(self.count() - 1, node, QtCore.Qt.ToolTipRole)
        self.setEditText(text)
        self.blockSignals(False)

    def showPopup(self):
        self.refresh()
        super(OutputChoice, self).showPopup()

    def update_status(self):
        text = self.currentText().strip()
        flagged = bool(text) and bool(self._outputs) and text not in self._outputs
        self.lineEdit().setStyleSheet(FLAGGED_STYLE if flagged else '')
        self.setToolTip('Not an output of the module.' if flagged else self._outputs.get(text, ''))

    def value(self):
        return self.currentText().strip()


class DictEditor(QtWidgets.QWidget):
    """ Ordered {name: driver} editor used for inputs and spaces. Row order is kept (eg. Limb uses the
    last space for the pole vector only).

    Args:
        key_choices (callable | None): Returns {label: node}, the name column is then a dropdown of these
            labels (see OutputChoice), eg. the module outputs for bind joints.
    """
    edited = QtCore.Signal()
    # name column widths set by the user (dragging the header), by headers, kept for the session
    _key_widths = {}

    def __init__(self, value=None, catalog=None, validate=False, headers=('Name', 'Driver'), strip_namespace=False,
                 key_choices=None, parent=None):
        super(DictEditor, self).__init__(parent)
        self.catalog = catalog
        self.validate = validate
        self.strip_namespace = strip_namespace
        self.key_choices = key_choices
        self.headers = tuple(headers)
        self._fitting = False
        self.table = QtWidgets.QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(list(headers))
        # the name column is resized by dragging the header divider, it starts wide enough for its names
        self.table.horizontalHeader().setSectionResizeMode(0, QtWidgets.QHeaderView.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().sectionResized.connect(self._key_column_resized)
        self.table.verticalHeader().setVisible(False)
        # rows tall enough for the styled driver fields
        self.table.verticalHeader().setDefaultSectionSize(32)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.itemChanged.connect(lambda *args: self.edited.emit())

        add_button = QtWidgets.QPushButton('+')
        remove_button = QtWidgets.QPushButton('-')
        up_button = QtWidgets.QPushButton('Up')
        down_button = QtWidgets.QPushButton('Down')
        for button in (add_button, remove_button, up_button, down_button):
            button.setFixedWidth(52)
        add_button.clicked.connect(lambda: self.add_row(self._next_key(), ''))
        remove_button.clicked.connect(self.remove_row)
        up_button.clicked.connect(lambda: self.move_row(-1))
        down_button.clicked.connect(lambda: self.move_row(1))

        buttons = QtWidgets.QHBoxLayout()
        for button in (add_button, remove_button, up_button, down_button):
            buttons.addWidget(button)
        buttons.addStretch()

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.table)
        layout.addLayout(buttons)
        self.set_value(value or {})

    def _next_key(self):
        """ The first choice not used by a row yet ('' without choices). """
        if self.key_choices is None:
            return ''
        try:
            labels = list(self.key_choices())
        except Exception:
            return ''
        used = {key for key, _ in self._rows()}
        return next((label for label in labels if label not in used), '')

    def add_row(self, key, driver):
        row = self.table.rowCount()
        self.table.insertRow(row)
        if self.key_choices is not None:
            key_field = OutputChoice(key, self.key_choices)
            key_field.lineEdit().textChanged.connect(lambda *args: self.edited.emit())
            self.table.setCellWidget(row, 0, key_field)
        else:
            self.table.setItem(row, 0, QtWidgets.QTableWidgetItem(key))
        field = DriverField(driver, self.catalog, validate=self.validate, strip_namespace=self.strip_namespace)
        field.line_edit.textChanged.connect(lambda *args: self.edited.emit())
        self.table.setCellWidget(row, 1, field)
        self._fit_height()
        self.edited.emit()

    def remove_row(self):
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)
            self._fit_height()
            self.edited.emit()

    def move_row(self, offset):
        row = self.table.currentRow()
        rows = self._rows()
        target = row + offset
        if row < 0 or not 0 <= target < len(rows):
            return
        rows[row], rows[target] = rows[target], rows[row]
        self._set_rows(rows)
        self.table.setCurrentCell(target, 0)

    def _key_column_resized(self, column, old_size, new_size):
        if column == 0 and not self._fitting:
            DictEditor._key_widths[self.headers] = new_size

    def _fit_key_column(self):
        """ Sizes the name column to its longest name (dropdown arrow included), unless the user resized it. """
        width = DictEditor._key_widths.get(self.headers)
        if width is None:
            metrics = self.table.fontMetrics()
            texts = [self.headers[0]] + [key for key, _ in self._rows()]
            if self.key_choices is not None:
                try:
                    texts += list(self.key_choices())
                except Exception:
                    pass
            width = max(metrics.horizontalAdvance(text) for text in texts) + (48 if self.key_choices is not None else 24)
        self._fitting = True
        self.table.setColumnWidth(0, width)
        self._fitting = False

    def _fit_height(self):
        height = self.table.horizontalHeader().height() + 4
        for row in range(self.table.rowCount()):
            height += self.table.rowHeight(row)
        self.table.setFixedHeight(min(max(height, 60), 260))

    def _rows(self):
        rows = []
        for row in range(self.table.rowCount()):
            key_field = self.table.cellWidget(row, 0)
            item = self.table.item(row, 0)
            key = key_field.value() if key_field is not None else (item.text().strip() if item else '')
            rows.append((key, self.table.cellWidget(row, 1).value()))
        return rows

    def _set_rows(self, rows):
        self.table.setRowCount(0)
        for key, driver in rows:
            self.add_row(key, driver)
        self._fit_height()
        self._fit_key_column()

    def value(self):
        return {key: driver for key, driver in self._rows() if key}

    def set_value(self, value):
        self._set_rows(list(value.items()))


def _split_joints(text):
    """ Comma separated joint names: one name as a string, several as a list. """
    joints = [joint.strip() for joint in text.split(',') if joint.strip()]
    return joints[0] if len(joints) == 1 else joints


class OptionsForm(QtWidgets.QWidget):
    """ Form generated from module constructor arguments, the field type follows the value type.
    edited is emitted on any user change.

    outputs_provider (callable | None), set by the form owner: returns the {label: node} outputs of the module
    for the form values (kwargs), offered by the bind joints dropdowns.
    """
    edited = QtCore.Signal()

    def __init__(self, catalog=None, require_name=True, parent=None):
        super(OptionsForm, self).__init__(parent)
        self.catalog = catalog
        self.require_name = require_name
        self.outputs_provider = None
        self.fields = {}
        self.form = QtWidgets.QFormLayout(self)
        self.form.setFieldGrowthPolicy(QtWidgets.QFormLayout.AllNonFixedFieldsGrow)

    def clear(self):
        self.fields = {}
        while self.form.rowCount():
            self.form.removeRow(0)

    def set_kwargs(self, kwargs):
        self.clear()
        # name first, then simple values, connections last
        keys = sorted(kwargs, key=lambda key: (key != 'name', isinstance(kwargs[key], dict)))
        for key in keys:
            field = self._create_field(key, kwargs[key])
            self.fields[key] = field
            self.form.addRow(nice_name(key), field)
            self._watch(field)

    def _watch(self, field):
        """ Connects a field change signal to edited. """
        emit = lambda *args: self.edited.emit()
        if isinstance(field, QtWidgets.QCheckBox):
            field.toggled.connect(emit)
        elif isinstance(field, (QtWidgets.QSpinBox, QtWidgets.QDoubleSpinBox)):
            field.valueChanged.connect(emit)
        elif isinstance(field, QtWidgets.QComboBox):
            field.currentIndexChanged.connect(emit)
        elif isinstance(field, QtWidgets.QLineEdit):
            field.textChanged.connect(emit)
        elif isinstance(field, DriverField):
            field.line_edit.textChanged.connect(emit)
        elif isinstance(field, (ColorField, DictEditor)):
            field.edited.connect(emit)

    def _create_field(self, key, value):
        if key == 'name':
            return QtWidgets.QLineEdit(value or '')
        # control appearance options (eg. shape_type, ik_shape_type, color, rgb_color, ik_rgb_color)
        if key.endswith('shape_type') and (value is None or isinstance(value, str)):
            return ChoiceField(builder.shape_types(), value)
        if key.endswith('rgb_color') and (value is None or isinstance(value, (list, tuple))):
            return ColorField(value)
        if (key == 'color' or key.endswith('_color')) and (value is None or isinstance(value, str)):
            return ChoiceField(builder.color_names(), value, none_label='(side color)')
        if isinstance(value, bool):
            field = QtWidgets.QCheckBox()
            field.setChecked(value)
            return field
        if isinstance(value, int):
            field = QtWidgets.QSpinBox()
            field.setRange(-1000000, 1000000)
            field.setValue(value)
            return field
        if isinstance(value, float):
            field = QtWidgets.QDoubleSpinBox()
            field.setRange(-1000000.0, 1000000.0)
            field.setDecimals(3)
            field.setValue(value)
            return field
        if isinstance(value, str):
            return DriverField(value, self.catalog, validate=key in DRIVER_KEYS)
        # skeleton joints are not rig drivers, no catalog. Several joints are shown comma separated
        if key == 'bind_joints' and isinstance(value, dict):
            value = {label: joints if isinstance(joints, str) else ', '.join(joints) for label, joints in value.items()}
            return DictEditor(value, headers=('Output', 'Joints'), strip_namespace=True, key_choices=self.module_outputs)
        if isinstance(value, dict) and all(isinstance(item, str) for item in value.values()):
            return DictEditor(value, self.catalog, validate=key in builder.CONNECTION_KINDS)
        return JsonField(value)

    def module_outputs(self):
        """ dict{str:str}: The module outputs for the current form values (outputs_provider), {} if there is
        no provider or the values don't make a valid module. """
        if self.outputs_provider is None:
            return {}
        try:
            return self.outputs_provider(self._values())
        except Exception:
            logger.debug('Rig builder: no outputs for the form values', exc_info=True)
            return {}

    def kwargs(self):
        values = self._values()
        if self.require_name and not values.get('name'):
            raise ValueError('The module needs a name.')
        return values

    def _values(self):
        values = {}
        for key, field in self.fields.items():
            if isinstance(field, QtWidgets.QCheckBox):
                values[key] = field.isChecked()
            elif isinstance(field, (QtWidgets.QSpinBox, QtWidgets.QDoubleSpinBox)):
                values[key] = field.value()
            elif isinstance(field, QtWidgets.QLineEdit) and not isinstance(field, JsonField):
                values[key] = field.text().strip()
            else:
                values[key] = field.value()
        if isinstance(values.get('bind_joints'), dict):
            values['bind_joints'] = {label: _split_joints(joints) for label, joints in values['bind_joints'].items()}
        return values


# ------------------------------------------------------------------ add module dialog

class AddModuleDialog(QtWidgets.QDialog):
    """ Name, side, preset and options of a new module. Switching side flips l/r in every option, switching
    preset (eg. Limb arm/leg) resets the options to the preset ones.

    Args:
        on_accept (callable | None): Called with (module kwargs, guide options) on OK, the dialog only closes
            if it succeeds so a failed add (eg. existing name) keeps the inputs.
    """
    def __init__(self, cls, catalog=None, parent=None, on_accept=None):
        super(AddModuleDialog, self).__init__(parent)
        self.cls = cls
        self.on_accept = on_accept
        self.setModal(False)
        self.setStyleSheet(STYLESHEET)
        self.setWindowTitle('Add {}'.format(cls.__name__))
        self.setMinimumWidth(460)

        defaults = builder.module_defaults(cls)
        self.guide_form = None
        self.form = OptionsForm(catalog)
        self.form.outputs_provider = self._module_outputs
        self.form.set_kwargs(defaults)

        side_match = guide.SIDE_TOKEN.search(defaults.get('name') or '')
        self._side = side_match.group(1) if side_match else None
        self.side_combo = QtWidgets.QComboBox()
        self.side_combo.addItems(['l', 'r'])
        self.side_combo.setCurrentText(self._side or 'l')
        self.side_combo.currentTextChanged.connect(self._side_changed)

        self.preset_combo = QtWidgets.QComboBox()
        self.preset_combo.addItems(builder.module_presets(cls))
        self.preset_combo.setCurrentText(cls.DEFAULT_PRESET)
        self.preset_combo.currentTextChanged.connect(self._preset_changed)

        top = QtWidgets.QFormLayout()
        if cls.PRESETS:
            top.addRow('Preset', self.preset_combo)
        if self._side:
            top.addRow('Side', self.side_combo)

        # guide spec options (eg. chain count, wing feathers), documented in the guide_spec docstring
        self.guide_form = OptionsForm(catalog, require_name=False)
        self.guide_form.set_kwargs(builder.guide_option_defaults(cls))
        guide_box = QtWidgets.QGroupBox('Guide Options')
        guide_box.setToolTip(inspect.cleandoc(cls.guide_spec.__doc__ or ''))
        QtWidgets.QVBoxLayout(guide_box).addWidget(self.guide_form)
        guide_box.setVisible(bool(self.guide_form.fields))

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.form)

        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        accent(buttons.button(QtWidgets.QDialogButtonBox.Ok), 'blue')
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        description = QtWidgets.QLabel((cls.__doc__ or '').strip().split('\n')[0])
        description.setWordWrap(True)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(description)
        layout.addLayout(top)
        layout.addWidget(guide_box)
        layout.addWidget(scroll)
        layout.addWidget(buttons)
        self.resize(480, 560)

    def _module_outputs(self, kwargs):
        """ Outputs of the module being added, for the options and guide options (eg. chain count) shown. """
        guide_options = {}
        if self.guide_form is not None:
            guide_options = {key: value for key, value in self.guide_form._values().items() if value is not None}
        return builder.module_outputs(data={'module': builder.class_path(self.cls), 'kwargs': kwargs,
                                            'guide_options': guide_options})

    def _side_changed(self, side):
        if side == self._side:
            return
        try:
            kwargs = self.form.kwargs()
        except ValueError:
            return
        self.form.set_kwargs(guide.flip_side(kwargs))
        self._side = side

    def _preset_changed(self, preset):
        kwargs = builder.module_defaults(self.cls, preset)
        # presets are left side, flipped to the chosen side
        side_match = guide.SIDE_TOKEN.search(kwargs.get('name') or '')
        if side_match and side_match.group(1) != self.side_combo.currentText():
            kwargs = guide.flip_side(kwargs)
        self.form.set_kwargs(kwargs)

    def values(self):
        """ Returns (module kwargs, guide options), the guide options include the preset guide positions and
        up fallback. """
        options = builder.preset_guide_options(self.cls, self.preset_combo.currentText())
        options.update(self.guide_form.kwargs())
        return self.form.kwargs(), options

    def accept(self):
        if self.on_accept:
            try:
                self.on_accept(*self.values())
            except Exception as error:
                logger.error(traceback.format_exc())
                QtWidgets.QMessageBox.warning(self, WINDOW_TITLE, str(error) or type(error).__name__)
                return
        super(AddModuleDialog, self).accept()


# ------------------------------------------------------------------ connection check

class CheckDialog(QtWidgets.QDialog):
    """ Connection check results (see builder.check()), re-run when the guides change while it's open.
    Double clicking an issue shows the module options.

    Args:
        on_activate (callable | None): Called with the issue dict of a double clicked row.
    """
    def __init__(self, parent=None, on_activate=None):
        super(CheckDialog, self).__init__(parent)
        self.on_activate = on_activate
        self.setModal(False)
        self.setStyleSheet(STYLESHEET)
        self.setWindowTitle('Connection Check')

        self.summary_label = QtWidgets.QLabel()
        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(['Module', 'Option', 'Problem'])
        self.tree.setRootIsDecorated(False)
        self.tree.setWordWrap(True)
        self.tree.itemDoubleClicked.connect(self._activate)
        check_button = accent(QtWidgets.QPushButton('Check Again'), 'blue')
        check_button.clicked.connect(self.run)
        close_button = QtWidgets.QPushButton('Close')
        close_button.clicked.connect(self.close)

        buttons = QtWidgets.QHBoxLayout()
        buttons.addWidget(QtWidgets.QLabel('Double click a problem to edit the module.'))
        buttons.addStretch()
        buttons.addWidget(check_button)
        buttons.addWidget(close_button)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.summary_label)
        layout.addWidget(self.tree)
        layout.addLayout(buttons)
        self.resize(720, 360)

    def run(self):
        """ Runs the check and lists the issues.

        Returns:
            list[dict]: Issues.
        """
        issues = builder.check()
        self.tree.clear()
        for issue in issues:
            option = issue['field'] or ''
            if issue['key'] and issue['field'] in builder.CONNECTION_KINDS:
                option = '{}: {}'.format(issue['field'], issue['key'])
            item = QtWidgets.QTreeWidgetItem([issue['module'], option, issue['message']])
            item.setForeground(0, QtGui.QBrush(QtGui.QColor(SEVERITY_COLORS[issue['severity']])))
            item.setToolTip(2, issue['message'])
            item.setData(0, QtCore.Qt.UserRole, issue)
            self.tree.addTopLevelItem(item)
        for column in (0, 1):
            self.tree.resizeColumnToContents(column)
        self.summary_label.setText(summary(issues) if issues else 'No connection problems.')
        return issues

    def _activate(self, item, column=0):
        if self.on_activate:
            self.on_activate(item.data(0, QtCore.Qt.UserRole))


def summary(issues):
    """ Returns eg. '2 errors, 1 warning'. """
    counts = []
    for severity in ('error', 'warning'):
        count = len([issue for issue in issues if issue['severity'] == severity])
        if count:
            counts.append('{} {}{}'.format(count, severity, 's' if count > 1 else ''))
    return ', '.join(counts)


# ------------------------------------------------------------------ main window

class RigBuilderUI(MayaQWidgetDockableMixin, QtWidgets.QWidget):
    OBJECT_NAME = 'rigBuilderUI'

    def __init__(self, parent=None):
        super(RigBuilderUI, self).__init__(parent=parent)
        self.setObjectName(self.OBJECT_NAME)
        self.setWindowTitle(WINDOW_TITLE)
        self.setStyleSheet(STYLESHEET)
        self.script_jobs = []
        self.catalog = DriverCatalog(self)
        self._current_root = None
        self._options_label_text = ''
        self._add_dialog = None
        self._check_dialog = None

        self.create_widgets()
        self.create_layout()
        self.create_connections()
        self.refresh()

    # -------------------------------------------------------------- setup

    def create_widgets(self):
        self.asset_edit = QtWidgets.QLineEdit()
        self.asset_edit.setToolTip('Asset name, the rig top group is <asset><Type>Rig')
        self.type_combo = QtWidgets.QComboBox()
        self.type_combo.setEditable(True)
        self.type_combo.addItems(RIG_TYPES)
        self.scale_spin = QtWidgets.QDoubleSpinBox()
        self.scale_spin.setRange(0.01, 1000.0)
        self.scale_spin.setDecimals(2)
        self.scale_spin.setSingleStep(0.25)
        self.scale_spin.setKeyboardTracking(False)
        self.scale_spin.setToolTip('Control shapes scale (eg. 3 for a big creature), applied on build.\n'
                                   'Changing it rescales the controls of a built rig.')

        # module library
        self.library_tree = QtWidgets.QTreeWidget()
        self.library_tree.setHeaderHidden(True)
        self.add_button = accent(QtWidgets.QPushButton('Add Module'), 'blue')
        self.reload_code_button = QtWidgets.QPushButton('Reload Code')
        self.reload_code_button.setToolTip('Reload the rigging python code (modules, parts, guides, builder, UI)\n'
                                           'and reopen this window, the scene is left untouched')

        # scene guides
        self.guides_tree = QtWidgets.QTreeWidget()
        self.guides_tree.setHeaderLabels(['Module', 'Type'])
        self.guides_tree.setRootIsDecorated(False)
        self.guides_tree.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.mirror_button = QtWidgets.QPushButton('Mirror')
        self.mirror_button.setToolTip('Create the opposite side guide (l <> r)')
        self.delete_button = QtWidgets.QPushButton('Delete')
        self.refresh_button = QtWidgets.QPushButton('Refresh')

        # selected module options
        self.options_label = QtWidgets.QLabel('Select a module guide')
        self.options_form = OptionsForm(self.catalog)
        self.options_form.outputs_provider = self._current_module_outputs
        # guide spec options (eg. chain count), applying a change recreates the guide
        self.guide_form = OptionsForm(self.catalog, require_name=False)
        self.guide_box = QtWidgets.QGroupBox('Guide Options')
        self.snap_samples_button = QtWidgets.QPushButton('Snap Samples to Joints')
        self.snap_samples_button.setToolTip('Move each sample guide onto the joint bound to its output\n'
                                            '(Bind Joints, eg. bone 01 for sample_01)')
        self.spread_samples_button = QtWidgets.QPushButton('Spread Samples')
        self.spread_samples_button.setToolTip('Spread the sample guides evenly along the guides again')
        self.samples_row = QtWidgets.QWidget()
        samples_layout = QtWidgets.QHBoxLayout(self.samples_row)
        samples_layout.setContentsMargins(0, 0, 0, 0)
        samples_layout.addWidget(self.snap_samples_button)
        samples_layout.addWidget(self.spread_samples_button)
        guide_box_layout = QtWidgets.QVBoxLayout(self.guide_box)
        guide_box_layout.addWidget(self.guide_form)
        guide_box_layout.addWidget(self.samples_row)
        self.guide_box.setVisible(False)
        options_widget = QtWidgets.QWidget()
        options_widget_layout = QtWidgets.QVBoxLayout(options_widget)
        options_widget_layout.setContentsMargins(0, 0, 0, 0)
        options_widget_layout.addWidget(self.guide_box)
        options_widget_layout.addWidget(self.options_form)
        options_widget_layout.addStretch()
        self.options_scroll = QtWidgets.QScrollArea()
        self.options_scroll.setWidgetResizable(True)
        self.options_scroll.setWidget(options_widget)
        self.apply_button = accent(QtWidgets.QPushButton('Apply'), 'blue')
        self.revert_button = QtWidgets.QPushButton('Revert')

        # build
        self.show_guides_check = QtWidgets.QCheckBox('Show Guides')
        self.save_button = QtWidgets.QPushButton('Save Guides...')
        self.load_button = QtWidgets.QPushButton('Load Guides...')
        self.save_button.setToolTip('Save the guides, rig settings and control shapes (captured from the rig if built)')
        self.presets_button = QtWidgets.QToolButton()
        self.presets_button.setText('Presets ▾')
        self.presets_button.setToolTip('Load a guide preset (eg. biped, quadruped) or save the scene guides as one.\n'
                                       'Presets hold the guides and control shapes, not the asset name and type.')
        self.presets_button.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        self.presets_button.setMenu(QtWidgets.QMenu(self.presets_button))
        self.reset_shapes_button = QtWidgets.QPushButton('Reset Shapes')
        self.reset_shapes_button.setToolTip('Forget the stored control shapes: the next build uses the default shapes.\n'
                                            'Shapes are stored when unbuilding and saving the guides.')
        self.check_button = QtWidgets.QPushButton('Check')
        self.check_button.setToolTip('Check the modules connections: drivers nothing creates, nodes created\n'
                                     'by two modules, missing inputs... (also run before building)')
        self.build_button = accent(QtWidgets.QPushButton('Build Rig'), 'green')
        self.unbuild_button = QtWidgets.QPushButton('Unbuild')
        self.build_button.setMinimumHeight(36)
        self.unbuild_button.setMinimumHeight(36)
        self.check_button.setMinimumHeight(36)
        self.build_button.setMinimumWidth(140)
        self.status_label = QtWidgets.QLabel()
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet('color: #999999;')
        # shown while building
        self.build_progress = QtWidgets.QProgressBar()
        self.build_progress.setMinimumWidth(260)
        self.build_progress.setVisible(False)

    def create_layout(self):
        settings = QtWidgets.QHBoxLayout()
        settings.addWidget(QtWidgets.QLabel('Asset'))
        settings.addWidget(self.asset_edit, 2)
        settings.addWidget(QtWidgets.QLabel('Type'))
        settings.addWidget(self.type_combo, 1)
        settings.addWidget(QtWidgets.QLabel('Control Scale'))
        settings.addWidget(self.scale_spin)

        library_box = QtWidgets.QGroupBox('Modules')
        library_layout = QtWidgets.QVBoxLayout(library_box)
        library_layout.addWidget(self.library_tree)
        library_buttons = QtWidgets.QHBoxLayout()
        library_buttons.addWidget(self.add_button)
        library_buttons.addWidget(self.reload_code_button)
        library_layout.addLayout(library_buttons)

        guides_box = QtWidgets.QGroupBox('Guides')
        guides_layout = QtWidgets.QVBoxLayout(guides_box)
        guides_layout.addWidget(self.guides_tree)
        guides_buttons = QtWidgets.QHBoxLayout()
        guides_buttons.addWidget(self.mirror_button)
        guides_buttons.addWidget(self.delete_button)
        guides_buttons.addWidget(self.refresh_button)
        guides_layout.addLayout(guides_buttons)

        options_box = QtWidgets.QGroupBox('Options')
        options_layout = QtWidgets.QVBoxLayout(options_box)
        options_layout.addWidget(self.options_label)
        options_layout.addWidget(self.options_scroll)
        options_buttons = QtWidgets.QHBoxLayout()
        options_buttons.addStretch()
        options_buttons.addWidget(self.revert_button)
        options_buttons.addWidget(self.apply_button)
        options_layout.addLayout(options_buttons)

        splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        splitter.addWidget(library_box)
        splitter.addWidget(guides_box)
        splitter.addWidget(options_box)
        splitter.setSizes([180, 220, 400])

        build_row = QtWidgets.QHBoxLayout()
        build_row.addWidget(self.show_guides_check)
        build_row.addWidget(self.save_button)
        build_row.addWidget(self.load_button)
        build_row.addWidget(self.presets_button)
        build_row.addWidget(self.reset_shapes_button)
        build_row.addStretch()
        build_row.addWidget(self.check_button)
        build_row.addWidget(self.unbuild_button)
        build_row.addWidget(self.build_button)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addLayout(settings)
        layout.addWidget(splitter, 1)
        layout.addLayout(build_row)
        status_row = QtWidgets.QHBoxLayout()
        status_row.addWidget(self.status_label, 1)
        status_row.addWidget(self.build_progress)
        layout.addLayout(status_row)

    def create_connections(self):
        self.asset_edit.editingFinished.connect(self.save_settings)
        self.type_combo.currentTextChanged.connect(self.save_settings)
        self.scale_spin.valueChanged.connect(self.save_control_scale)
        self.library_tree.itemDoubleClicked.connect(lambda *args: self.add_module())
        self.add_button.clicked.connect(self.add_module)
        self.reload_code_button.clicked.connect(self.reload_code)
        self.guides_tree.itemSelectionChanged.connect(self.guide_selection_changed)
        self.mirror_button.clicked.connect(self.mirror_modules)
        self.delete_button.clicked.connect(self.delete_modules)
        self.refresh_button.clicked.connect(self.refresh)
        self.apply_button.clicked.connect(self.apply_options)
        self.revert_button.clicked.connect(lambda: self.show_options(force=True))
        self.options_form.edited.connect(self._update_options_label)
        self.guide_form.edited.connect(self._update_options_label)
        self.snap_samples_button.clicked.connect(self.snap_sample_guides)
        self.spread_samples_button.clicked.connect(self.spread_sample_guides)
        self.show_guides_check.toggled.connect(self.toggle_guides)
        self.save_button.clicked.connect(self.save_guides)
        self.load_button.clicked.connect(self.load_guides)
        self.presets_button.menu().aboutToShow.connect(self._fill_presets_menu)
        self.reset_shapes_button.clicked.connect(self.reset_shapes)
        self.check_button.clicked.connect(self.show_check)
        self.build_button.clicked.connect(self.build_rig)
        self.unbuild_button.clicked.connect(self.unbuild_rig)

    def create_script_jobs(self, parent=None):
        """ Creates the Maya event callbacks.

        Args:
            parent (str | None): Maya UI (the window workspace control) the jobs die with, so they never
                outlive the window even when it's deleted without a close event (deleteUI, reload).
        """
        self.kill_script_jobs()
        flags = {'parent': parent} if parent else {}
        self.script_jobs = [
            cmds.scriptJob(event=['SelectionChanged', self._job_callback(self.maya_selection_changed)], **flags),
            cmds.scriptJob(event=['SceneOpened', self._job_callback(self.refresh)], **flags),
            cmds.scriptJob(event=['NewSceneOpened', self._job_callback(self.refresh)], **flags),
            cmds.scriptJob(event=['Undo', self._job_callback(self.refresh_guides)], **flags),
            cmds.scriptJob(event=['Redo', self._job_callback(self.refresh_guides)], **flags),
        ]

    def _job_callback(self, method):
        """ Wraps a script job callback: if the window was deleted the jobs are killed instead of erroring. """
        def run():
            if not is_valid(self):
                self.kill_script_jobs()
                return
            method()
        return run

    def kill_script_jobs(self):
        for job in self.script_jobs:
            if job is not None and cmds.scriptJob(exists=job):
                cmds.scriptJob(kill=job, force=True)
        self.script_jobs = []

    def dockCloseEventTriggered(self):
        self.kill_script_jobs()

    def closeEvent(self, event):
        self.kill_script_jobs()
        super(RigBuilderUI, self).closeEvent(event)

    # -------------------------------------------------------------- refresh

    def refresh(self):
        self.populate_library()
        settings = builder.rig_settings()
        for widget in (self.asset_edit, self.type_combo, self.scale_spin):
            widget.blockSignals(True)
        self.asset_edit.setText(settings['asset_name'])
        self.type_combo.setCurrentText(settings['rig_type'])
        self.scale_spin.setValue(settings['control_scale'])
        for widget in (self.asset_edit, self.type_combo, self.scale_spin):
            widget.blockSignals(False)
        self.refresh_guides()

    @report_errors
    def reload_code(self):
        # local import, the reload helper reloads itself too
        from rigging.utils import reload
        reloaded = reload.reload_package()
        self.status_label.setText('Reloaded {} modules.'.format(len(reloaded)))
        # reopening once this slot is done, the window gets rebuilt from the reloaded UI code
        cmds.evalDeferred('from rigging.ui import rig_builder; rig_builder.show()')

    def populate_library(self):
        self.library_tree.clear()
        for category, classes in builder.module_library().items():
            category_item = QtWidgets.QTreeWidgetItem([nice_name(category)])
            category_item.setFlags(QtCore.Qt.ItemIsEnabled)
            self.library_tree.addTopLevelItem(category_item)
            for cls in classes:
                item = QtWidgets.QTreeWidgetItem([cls.__name__])
                item.setData(0, QtCore.Qt.UserRole, cls)
                doc = (cls.__doc__ or '').strip().split('\n')[0]
                if builder.has_guide_spec(cls):
                    item.setToolTip(0, doc)
                else:
                    item.setDisabled(True)
                    item.setToolTip(0, 'No guide spec yet. ' + doc)
                category_item.addChild(item)
            category_item.setExpanded(True)

    def refresh_guides(self, select_roots=None):
        selected = select_roots if select_roots is not None else self.selected_roots()
        self.guides_tree.blockSignals(True)
        self.guides_tree.clear()
        selected_long = set(cmds.ls(selected, long=True) or [])
        issues = {}
        for issue in self.check_issues():
            issues.setdefault(issue['root'], []).append(issue)
        for module in builder.list_modules():
            item = QtWidgets.QTreeWidgetItem([module['name'], module['class'].rsplit('.', 1)[-1]])
            item.setData(0, QtCore.Qt.UserRole, module['root'])
            module_issues = issues.get(module['root'], [])
            item.setToolTip(0, '\n'.join([module['root']] + [issue['message'] for issue in module_issues]))
            if module_issues:
                item.setForeground(0, QtGui.QBrush(QtGui.QColor(SEVERITY_COLORS[module_issues[0]['severity']])))
            self.guides_tree.addTopLevelItem(item)
            if module['root'] in selected_long:
                item.setSelected(True)
        self.guides_tree.resizeColumnToContents(0)
        self.guides_tree.blockSignals(False)

        self.catalog.refresh()
        self.show_options()
        self.update_state()
        if self._check_dialog is not None and is_valid(self._check_dialog) and self._check_dialog.isVisible():
            self._check_dialog.run()

    def check_issues(self):
        """ Connection check of the guides (builder.check()), a failing check never breaks the UI refresh. """
        try:
            return builder.check()
        except Exception:
            logger.exception('Rig builder: connection check failed')
            return []

    def update_state(self):
        built = builder.is_built()
        has_guides = self.guides_tree.topLevelItemCount() > 0
        self.build_button.setEnabled(has_guides and not built)
        self.check_button.setEnabled(has_guides)
        self.reset_shapes_button.setEnabled(bool(builder.control_shapes()))
        self.unbuild_button.setEnabled(built)
        self.show_guides_check.blockSignals(True)
        self.show_guides_check.setChecked(builder.guides_visible())
        self.show_guides_check.blockSignals(False)
        if built:
            self.status_label.setText('Rig built. Unbuild to edit the guides and rebuild.')
        else:
            self.status_label.setText('{} module guides.'.format(self.guides_tree.topLevelItemCount()))

    # -------------------------------------------------------------- selection

    def selected_roots(self):
        return [item.data(0, QtCore.Qt.UserRole) for item in self.guides_tree.selectedItems()]

    def _select_tree_roots(self, roots):
        """ Selects guides in the list without triggering the selection callbacks. """
        roots = set(cmds.ls(roots, long=True) or [])
        self.guides_tree.blockSignals(True)
        for i in range(self.guides_tree.topLevelItemCount()):
            item = self.guides_tree.topLevelItem(i)
            item.setSelected(item.data(0, QtCore.Qt.UserRole) in roots)
        self.guides_tree.blockSignals(False)

    def _is_current(self, roots):
        """ True if roots is only the guide shown in the options panel. """
        return (len(roots) == 1 and bool(self._current_root) and
                cmds.ls(roots[0], long=True) == cmds.ls(self._current_root, long=True))

    def guide_selection_changed(self):
        roots = [root for root in self.selected_roots() if cmds.objExists(root)]
        if not self._is_current(roots) and self.options_dirty() and not self._resolve_unsaved(allow_cancel=True):
            # cancelled: back to the edited guide
            self._select_tree_roots([self._current_root])
            return
        self.show_options()
        if roots:
            cmds.select(roots)

    def maya_selection_changed(self):
        """ Selects in the list the guides of the selected Maya nodes. """
        roots = set()
        for node in cmds.ls(selection=True, long=True, type='transform') or []:
            path = node
            while path:
                if cmds.attributeQuery(guide.GUIDE_DATA_ATTR, node=path, exists=True):
                    roots.add(path)
                    break
                path = path.rsplit('|', 1)[0]
        if not roots:
            return
        if not self._is_current(list(roots)) and self.options_dirty():
            # viewport picks never drop unapplied edits (no dialog from a selection callback)
            self.status_label.setText('Apply or Revert the {} options first.'.format(self._current_name()))
            return
        self._select_tree_roots(roots)
        self.show_options()

    # -------------------------------------------------------------- options

    def _current_name(self):
        return guide.get_guide_data(self._current_root)['kwargs']['name']

    def options_dirty(self):
        """ True if the options panel has edits not applied to its guide. """
        if not self._current_root or not cmds.objExists(self._current_root) or not self.options_form.fields:
            return False
        try:
            values = self.options_form.kwargs()
        except ValueError:
            # eg. an emptied name
            return True
        def differs(edited, stored):
            return any(json.dumps(value, sort_keys=True) != json.dumps(stored.get(key), sort_keys=True)
                       for key, value in edited.items())
        return (differs(values, guide.module_kwargs(self._current_root)) or
                differs(self.guide_form.kwargs(), builder.shown_guide_options(self._current_root)))

    def _guide_options(self):
        """ The guide options being edited, None if the module has none. """
        return self.guide_form.kwargs() if self.guide_form.fields else None

    def _update_options_label(self):
        text = self._options_label_text
        if self.options_dirty():
            text += '   <span style="color:#e0a040;">&#9679; unsaved changes</span>'
        self.options_label.setText(text)

    def _resolve_unsaved(self, allow_cancel=True):
        """ Asks what to do with unapplied option edits before the panel shows another guide.

        Args:
            allow_cancel (bool): Offers Cancel (keep editing), only for user selection changes.

        Returns:
            bool: False if cancelled (or the apply failed with cancel allowed).
        """
        buttons = QtWidgets.QMessageBox.Apply | QtWidgets.QMessageBox.Discard
        if allow_cancel:
            buttons |= QtWidgets.QMessageBox.Cancel
        answer = QtWidgets.QMessageBox.question(
            self, WINDOW_TITLE, 'The {} options have unapplied changes.'.format(self._current_name()), buttons)
        if answer == QtWidgets.QMessageBox.Cancel:
            return False
        if answer == QtWidgets.QMessageBox.Apply:
            cmds.undoInfo(openChunk=True, chunkName='apply_options')
            try:
                builder.update_module(self._current_root, self.options_form.kwargs(), self._guide_options())
            except Exception as error:
                logger.error(traceback.format_exc())
                QtWidgets.QMessageBox.warning(self, WINDOW_TITLE, str(error) or type(error).__name__)
                if allow_cancel:
                    return False
            finally:
                cmds.undoInfo(closeChunk=True)
            # the list may hold the guide old name (rename), refreshed once this switch is done
            QtCore.QTimer.singleShot(0, self.refresh_guides)
        self._current_root = None
        return True

    def _current_module_outputs(self, kwargs):
        """ Outputs of the selected guide module with the options being edited (applied or not). """
        if not self._current_root or not cmds.objExists(self._current_root):
            return {}
        data = guide.get_guide_data(self._current_root)
        guide_options = dict(data.get('guide_options', {}))
        guide_options.update({key: value for key, value in (self._guide_options() or {}).items() if value is not None})
        return builder.module_outputs(data=dict(data, kwargs=kwargs, guide_options=guide_options))

    def show_options(self, force=False):
        """ Shows the selected guide options.

        Args:
            force (bool): Reloads the options even if they have unapplied edits (Revert).
        """
        roots = [root for root in self.selected_roots() if cmds.objExists(root)]
        enabled = len(roots) == 1
        self.apply_button.setEnabled(enabled)
        self.revert_button.setEnabled(enabled)
        self.mirror_button.setEnabled(bool(roots))
        self.delete_button.setEnabled(bool(roots))
        if not force and self.options_dirty():
            if self._is_current(roots):
                # same guide (eg. refresh after undo): the unapplied edits stay
                return
            # switching away from code (add, mirror, load...): never drop the edits silently
            self._resolve_unsaved(allow_cancel=False)
        if not enabled:
            self._current_root = None
            self.options_form.clear()
            self.guide_form.clear()
            self.guide_box.setVisible(False)
            self.options_label.setText('Select a module guide' if not roots else '{} modules selected'.format(len(roots)))
            return
        data = guide.get_guide_data(roots[0])
        self._current_root = roots[0]
        self._options_label_text = data['module'].rsplit('.', 1)[-1]
        # guide form first, the options form bind joints dropdown reads it
        self.guide_form.set_kwargs(builder.shown_guide_options(data=data))
        self.guide_box.setVisible(bool(self.guide_form.fields))
        self.samples_row.setVisible(builder.has_sample_guides(self._current_root))
        self.guide_box.setToolTip(inspect.cleandoc(guide._import_class(data['module']).guide_spec.__doc__ or '') +
                                  '\n\nApplying a change recreates the guide, the guides kept keep their placement.')
        self.options_form.set_kwargs(guide.module_kwargs(data=data))
        self._update_options_label()

    @report_errors
    @undo_chunk
    def apply_options(self):
        if not self._current_root:
            return
        root = builder.update_module(self._current_root, self.options_form.kwargs(), self._guide_options())
        self.refresh_guides(select_roots=[root])
        self.status_label.setText('Options applied to {}.'.format(guide.get_guide_data(root)['kwargs']['name']))

    @report_errors
    @undo_chunk
    def snap_sample_guides(self):
        if not self._current_root:
            return
        if self.options_dirty():
            self.status_label.setText('Apply or Revert the {} options first.'.format(self._current_name()))
            return
        snapped, missing = builder.snap_sample_guides(self._current_root)
        message = 'Snapped {} sample guides.'.format(len(snapped))
        if missing:
            message += ' No bind joint for: {}.'.format(', '.join(missing))
        self.status_label.setText(message)

    @report_errors
    @undo_chunk
    def spread_sample_guides(self):
        if self._current_root:
            builder.spread_sample_guides(self._current_root)
            self.status_label.setText('Sample guides spread along {}.'.format(self._current_name()))

    # -------------------------------------------------------------- actions

    def save_settings(self):
        builder.set_rig_settings(asset_name=self.asset_edit.text().strip() or builder.DEFAULT_SETTINGS['asset_name'],
                                 rig_type=self.type_combo.currentText().strip() or builder.DEFAULT_SETTINGS['rig_type'])

    @report_errors
    @undo_chunk
    def save_control_scale(self, value):
        builder.set_rig_settings(control_scale=value)
        self.status_label.setText('Control scale set to {:g}.'.format(value))

    @report_errors
    def add_module(self):
        item = self.library_tree.currentItem()
        cls = item.data(0, QtCore.Qt.UserRole) if item else None
        if cls is None or not builder.has_guide_spec(cls):
            self.status_label.setText('Select a module with a guide spec in the library.')
            return
        self.catalog.refresh()
        # modeless so the viewport stays usable (eg. picking drivers with the '<' buttons)
        if self._add_dialog is not None and is_valid(self._add_dialog):
            self._add_dialog.close()
        dialog = AddModuleDialog(cls, self.catalog, self, on_accept=functools.partial(self._create_module, cls))
        dialog.setAttribute(QtCore.Qt.WA_DeleteOnClose)
        dialog.show()
        self._add_dialog = dialog

    @undo_chunk
    def _create_module(self, cls, kwargs, guide_options):
        """ Creates the guide of a module accepted in the add dialog (errors keep the dialog open). """
        self.save_settings()
        root = builder.add_module(cls, kwargs, guide_options=guide_options)
        self.refresh_guides(select_roots=[root])
        self.status_label.setText('Added {}.'.format(kwargs['name']))

    @report_errors
    @undo_chunk
    def mirror_modules(self):
        roots = [root for root in self.selected_roots() if cmds.objExists(root)]
        existing = [builder.mirrored_name(root) for root in roots if builder.find_module(builder.mirrored_name(root))]
        replace = False
        if existing:
            answer = QtWidgets.QMessageBox.question(
                self, WINDOW_TITLE, 'Replace the existing guides?\n\n' + '\n'.join(existing),
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.Cancel)
            if answer != QtWidgets.QMessageBox.Yes:
                return
            replace = True
        mirrored = [builder.mirror_module(root, replace=replace) for root in roots]
        self.refresh_guides(select_roots=mirrored)
        self.status_label.setText('Mirrored {} guides.'.format(len(mirrored)))

    @report_errors
    @undo_chunk
    def delete_modules(self):
        roots = self.selected_roots()
        names = [item.text(0) for item in self.guides_tree.selectedItems()]
        answer = QtWidgets.QMessageBox.question(
            self, WINDOW_TITLE, 'Delete these guides?\n\n' + '\n'.join(names),
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.Cancel)
        if answer == QtWidgets.QMessageBox.Yes:
            builder.delete_modules(roots)
            self.refresh_guides(select_roots=[])

    def toggle_guides(self, visible):
        builder.set_guides_visible(visible)

    @report_errors
    def save_guides(self):
        file_path, _ = QtWidgets.QFileDialog.getSaveFileName(self, 'Save Guides', last_dir(), 'Guides (*.json)')
        if not file_path:
            return
        self.save_settings()
        builder.save(file_path)
        cmds.optionVar(stringValue=(LAST_DIR_OPTION, os.path.dirname(file_path)))
        self.status_label.setText('Saved guides and {} control shapes to {}'.format(len(builder.control_shapes()), file_path))
        self.update_state()

    @report_errors
    def reset_shapes(self):
        answer = QtWidgets.QMessageBox.question(
            self, WINDOW_TITLE, 'Forget the {} stored control shapes?\n\nThe next build uses the default shapes.'.format(
                len(builder.control_shapes())), QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.Cancel)
        if answer == QtWidgets.QMessageBox.Yes:
            builder.clear_control_shapes()
            self.update_state()
            self.status_label.setText('Control shapes reset.')

    @report_errors
    @undo_chunk
    def load_guides(self):
        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(self, 'Load Guides', last_dir(), 'Guides (*.json)')
        if not file_path:
            return
        clear = self._ask_clear()
        if clear is None:
            return
        roots = builder.load(file_path, clear=clear)
        cmds.optionVar(stringValue=(LAST_DIR_OPTION, os.path.dirname(file_path)))
        self.refresh()
        self.status_label.setText('Loaded {} guides from {}'.format(len(roots), file_path))

    def _ask_clear(self):
        """ Asks whether loaded guides replace the scene ones.

        Returns:
            bool | None: True to replace, False to add, None if cancelled.
        """
        if not builder.list_modules():
            return True
        answer = QtWidgets.QMessageBox.question(
            self, WINDOW_TITLE, 'Replace the guides in the scene?\n\nNo adds the loaded guides to them.',
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No | QtWidgets.QMessageBox.Cancel)
        if answer == QtWidgets.QMessageBox.Cancel:
            return None
        return answer == QtWidgets.QMessageBox.Yes

    def _fill_presets_menu(self):
        menu = self.presets_button.menu()
        menu.clear()
        names = builder.guide_presets()
        for name in names:
            action = menu.addAction(nice_name(name))
            action.setToolTip(builder.preset_path(name))
            action.triggered.connect(lambda checked=False, name=name: self.load_preset(name))
        if not names:
            menu.addAction('No guide presets').setEnabled(False)
        menu.addSeparator()
        menu.addAction('Save as Preset...').triggered.connect(lambda checked=False: self.save_preset())

    @report_errors
    @undo_chunk
    def load_preset(self, name):
        clear = self._ask_clear()
        if clear is None:
            return
        roots = builder.load_preset(name, clear=clear)
        self.refresh()
        self.status_label.setText('Loaded {} guides from the {} preset.'.format(len(roots), name))

    @report_errors
    def save_preset(self, name=None):
        if name is None:
            name, ok = QtWidgets.QInputDialog.getText(self, WINDOW_TITLE, 'Guide preset name (eg. biped, quadruped):')
            if not ok:
                return
        name = name.strip()
        overwrite = False
        if name in builder.guide_presets():
            answer = QtWidgets.QMessageBox.question(
                self, WINDOW_TITLE, 'Replace the "{}" guide preset?'.format(name),
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.Cancel)
            if answer != QtWidgets.QMessageBox.Yes:
                return
            overwrite = True
        file_path = builder.save_preset(name, overwrite=overwrite)
        self.status_label.setText('Saved the {} guide preset to {}'.format(name, file_path))
        self.update_state()

    @report_errors
    @undo_chunk
    def build_rig(self):
        self.save_settings()
        issues = builder.check()
        if issues:
            lines = ['{}: {}'.format(issue['module'], issue['message']) for issue in issues[:8]]
            if len(issues) > len(lines):
                lines.append('...')
            answer = QtWidgets.QMessageBox.question(
                self, WINDOW_TITLE,
                'The connection check found {}:\n\n{}\n\nBuild anyway?'.format(summary(issues), '\n'.join(lines)),
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
            if answer != QtWidgets.QMessageBox.Yes:
                self.show_check()
                return
        self.build_progress.setValue(0)
        self.build_progress.setVisible(True)
        try:
            result = builder.build(progress=self._show_build_progress)
        finally:
            self.build_progress.setVisible(False)
        self.refresh_guides()
        message = 'Built {} with {} modules.'.format(result['rig'], len(result['modules']))
        if result['control_shapes']:
            message += ' {} stored control shapes applied.'.format(len(result['control_shapes']))
        if result['outdated_shapes']:
            message += ' {} stored control shapes replaced by their new default shape (shape options changed).'.format(
                len(result['outdated_shapes']))
        self.status_label.setText(message)
        warnings = []
        if result['missing_inputs']:
            warnings.append('These drivers don\'t exist, their temporary inputs were kept:\n\n' +
                            '\n'.join(name.replace('_tmpinp', '') for name in result['missing_inputs']))
        if result['missing_joints']:
            warnings.append('These bind joints don\'t exist, they are not driven:\n\n' +
                            '\n'.join(result['missing_joints']))
        if warnings:
            QtWidgets.QMessageBox.warning(self, WINDOW_TITLE, '\n\n'.join([message] + warnings))

    def _show_build_progress(self, step, total, message):
        self.build_progress.setMaximum(total)
        self.build_progress.setValue(step)
        self.build_progress.setFormat('{} (%v/%m)'.format(message))
        self.status_label.setText(message + '...')
        # repaint only: user input waits for the build to finish
        QtWidgets.QApplication.processEvents(QtCore.QEventLoop.ExcludeUserInputEvents)

    @report_errors
    def show_check(self):
        """ Opens the connection check results (modeless, one instance). """
        if self._check_dialog is None or not is_valid(self._check_dialog):
            self._check_dialog = CheckDialog(self, on_activate=self.show_issue)
        issues = self._check_dialog.run()
        self._check_dialog.show()
        self._check_dialog.raise_()
        self.status_label.setText('Connection check: {}.'.format(summary(issues) if issues else 'no problems'))
        return issues

    def show_issue(self, issue):
        """ Selects the module of a check issue and scrolls its options to the option at fault. """
        for i in range(self.guides_tree.topLevelItemCount()):
            item = self.guides_tree.topLevelItem(i)
            if item.data(0, QtCore.Qt.UserRole) == issue['root']:
                # one selection change, unapplied edits are resolved by guide_selection_changed
                self.guides_tree.setCurrentItem(item, 0, QtCore.QItemSelectionModel.ClearAndSelect)
                break
        if not self._is_current([issue['root']]):
            return
        field = self.options_form.fields.get(issue['field'])
        if field is None:
            return
        self.options_scroll.ensureWidgetVisible(field)
        if isinstance(field, DictEditor):
            for row, (key, _) in enumerate(field._rows()):
                if key == issue['key']:
                    field.table.selectRow(row)
                    field.table.cellWidget(row, 1).line_edit.setFocus()
        elif isinstance(field, DriverField):
            field.line_edit.setFocus()

    @report_errors
    @undo_chunk
    def unbuild_rig(self):
        builder.unbuild()
        self.refresh_guides()
        self.status_label.setText('Rig deleted, guides kept.')


def kill_stray_script_jobs():
    """ Kills script jobs left by previous rig builder windows (eg. windows deleted before jobs were
        parented to them, or a reload). """
    for job in cmds.scriptJob(listJobs=True) or []:
        if 'RigBuilderUI' in job:
            try:
                cmds.scriptJob(kill=int(job.split(':', 1)[0]), force=True)
            except (ValueError, RuntimeError):
                pass


def show():
    """ Shows the rig builder (one instance, dockable). """
    workspace_control = RigBuilderUI.OBJECT_NAME + 'WorkspaceControl'
    if cmds.workspaceControl(workspace_control, query=True, exists=True):
        cmds.deleteUI(workspace_control)
    kill_stray_script_jobs()
    ui = RigBuilderUI()
    ui.show(dockable=True, floating=True, width=900, height=620, retain=False)
    # jobs parented to the workspace control are killed by Maya when the window is deleted
    ui.create_script_jobs(parent=workspace_control)
    return ui
