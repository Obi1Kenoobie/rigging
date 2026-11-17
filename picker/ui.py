"""Rig picker window: one tab per rig in the scene, each showing the picker of its asset (see data.py).

Launch:
    from rigging.picker import ui
    ui.show()

Animate mode
    click                    select the button controls (Shift toggle, Ctrl deselect, Ctrl+Shift add, as in Maya)
    drag on the canvas       rubber band selection of the buttons controls (same modifiers)
    right click              select mirror, mirror / flip / reset / key pose, IK/FK match, select all controls
    wheel / middle drag / F  zoom / pan / frame the canvas

Edit mode (Edit button)
    click / drag             select and move buttons, drag a corner handle to resize, rubber band to select
    right click              add buttons from the Maya selection, assign controls, colors, shapes, mirror, align
    Delete, Ctrl+D, arrows   delete, duplicate, nudge (Shift: x10), Ctrl+Z / Ctrl+Y undo / redo, Ctrl+S save
    toolbar                  backgrounds (image file or viewport capture), views, button placement from controls
"""
import copy
import functools
import json
import logging
import os
import shutil
import traceback

import maya.cmds as cmds
from maya.app.general.mayaMixin import MayaQWidgetDockableMixin

from rigging.picker import capture, data, pose
from rigging.ui.qt import QtCore, QtGui, QtWidgets, is_valid


logger = logging.getLogger(__name__)

WINDOW_TITLE = 'Rig Picker'
LAST_DIR_OPTION = 'rigPickerLastDir'
KEY_IKFK_OPTION = 'rigPickerKeyIkFk'
SNAP_OPTION = 'rigPickerSnap'
GRID = 4.0
HANDLE = 7.0           # resize handle size, screen pixels
DRAG_START = 4         # screen pixels before a press becomes a drag
UNDO_LIMIT = 100
CANVAS_MARGIN = 3000.0
PRESET_COLORS = [('Yellow', '#e0c040'), ('Red', '#d04545'), ('Blue', '#3f7fe0'), ('Green', '#50c050'),
                 ('Purple', '#9050d0'), ('Orange', '#e08a30'), ('Cyan', '#40c8d0'), ('Pink', '#e070b0'),
                 ('Grey', '#909090'), ('White', '#f0f0f0')]

STYLESHEET = """
QWidget { background-color: #252525; color: #dddddd; }
QLabel { color: #cccccc; background: transparent; }
QToolTip { background-color: #333333; color: #dddddd; border: 1px solid #555; }
QPushButton, QToolButton {
    background-color: #4a4a4a; color: #dddddd; border: 1px solid #666; border-radius: 4px; padding: 3px 8px;
}
QPushButton:hover, QToolButton:hover { background-color: #5a5a5a; }
QPushButton:pressed, QToolButton:pressed { background-color: #2a2a2a; }
QToolButton:checked { background-color: #1a3a6a; border-color: #5a95e0; }
QPushButton:disabled, QToolButton:disabled { background-color: #333333; color: #777777; border-color: #444; }
QPushButton[accent="blue"] { background-color: #1a3a6a; }
QPushButton[accent="blue"]:hover { background-color: #24508f; }
QToolButton::menu-indicator { image: none; width: 0px; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QPlainTextEdit {
    background-color: #333333; color: #dddddd; border: 1px solid #555; border-radius: 4px; padding: 2px 4px;
}
QComboBox QAbstractItemView { background-color: #333333; color: #dddddd; selection-background-color: #1a3a6a; }
QMenu { background-color: #333333; color: #dddddd; border: 1px solid #555; }
QMenu::item { padding: 4px 18px 4px 14px; }
QMenu::item:selected { background-color: #1a3a6a; }
QMenu::item:disabled { color: #777777; }
QMenu::separator { height: 1px; background: #555; margin: 3px 6px; }
QCheckBox { color: #cccccc; background: transparent; spacing: 6px; }
QListWidget { background-color: #2e2e2e; border: 1px solid #444; border-radius: 4px; }
QListWidget::item:selected { background-color: #1a3a6a; color: #ffffff; }
QTabWidget::pane { border: 1px solid #3a3a3a; top: -1px; }
QTabBar::tab {
    background: #2e2e2e; color: #aaaaaa; border: 1px solid #3a3a3a; padding: 4px 12px; margin-right: 2px;
    border-top-left-radius: 4px; border-top-right-radius: 4px;
}
QTabBar::tab:selected { background: #3d3d3d; color: #ffffff; }
QTabBar::tab:hover { background: #383838; }
QGroupBox {
    border: 1px solid #444; border-radius: 5px; margin-top: 14px; padding: 8px 6px 6px 6px; color: #aaaaaa;
    font-weight: bold;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
QSplitter::handle { background-color: #252525; }
QScrollArea { border: none; }
"""


def report_errors(func):
    """ Shows exceptions of UI callbacks in a message box (and the script editor) instead of losing them. """
    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
        try:
            return func(self, *args, **kwargs)
        except Exception as error:
            traceback.print_exc()
            QtWidgets.QMessageBox.warning(self, WINDOW_TITLE, '{}: {}'.format(type(error).__name__, error))
    return wrapper


def _global_pos(event):
    if hasattr(event, 'globalPosition'):
        return event.globalPosition().toPoint()
    return event.globalPos()


def _event_pos(event):
    if hasattr(event, 'position'):
        return event.position().toPoint()
    return event.pos()


def _exec(widget, *args):
    """ exec_ (PySide2) or exec (PySide6) of a dialog or menu. """
    return (widget.exec_ if hasattr(widget, 'exec_') else widget.exec)(*args)


def _submenu(menu, title):
    """ Sub menu parented to menu (PySide may delete the ones made by addMenu(title) with their wrapper). """
    sub = QtWidgets.QMenu(title, menu)
    menu.addMenu(sub)
    return sub


def _snap(value, enabled):
    return round(value / GRID) * GRID if enabled else value


def _option(name, default):
    return cmds.optionVar(query=name) if cmds.optionVar(exists=name) else default


def _maya_selection():
    """ Selected node names as picker scene names (short names, namespace kept). """
    return set(node.split('|')[-1] for node in cmds.ls(selection=True) or [])


def select_controls(controls, modifiers=None, replace_when_plain=True):
    """ Maya selection from controls with the Maya viewport modifiers: Shift toggle, Ctrl deselect, Ctrl+Shift
    add, none replaces (or clears when there are no controls). """
    modifiers = modifiers if modifiers is not None else QtCore.Qt.NoModifier
    shift = bool(modifiers & QtCore.Qt.ShiftModifier)
    ctrl = bool(modifiers & QtCore.Qt.ControlModifier)
    if shift and ctrl:
        cmds.select(controls, add=True)
    elif ctrl:
        cmds.select(controls, deselect=True)
    elif shift:
        cmds.select(controls, toggle=True)
    elif controls:
        cmds.select(controls, replace=True)
    elif replace_when_plain:
        cmds.select(clear=True)


# ------------------------------------------------------------------ canvas

class ButtonItem(QtWidgets.QGraphicsItem):
    """ A picker button drawn on the canvas, its geometry is read from (and written to) its button dict. """

    def __init__(self, button, view):
        super(ButtonItem, self).__init__()
        self.button = button
        self.view = view
        self.state = 0          # 0 none, 1 some, 2 all of its controls selected
        self.available = True   # some of its controls exist in the scene
        self.hover = False
        self.setAcceptHoverEvents(True)
        self.sync()

    @property
    def id(self):
        return self.button['id']

    def sync(self):
        self.prepareGeometryChange()
        self.setPos(self.button['x'], self.button['y'])
        tooltip = self.button.get('tooltip') or ''
        if not tooltip:
            if self.button['action'] == 'view':
                tooltip = 'Show {}'.format(self.button.get('target') or 'view')
            elif self.button['action'] == 'script':
                tooltip = self.button.get('label') or 'Script'
            else:
                tooltip = '\n'.join(self.button['controls'])
        self.setToolTip(tooltip)
        self.update()

    def rect(self):
        return QtCore.QRectF(0.0, 0.0, max(self.button['w'], 1.0), max(self.button['h'], 1.0))

    def boundingRect(self):
        margin = HANDLE / max(self.view.zoom(), 0.01) + 2.0
        return self.rect().adjusted(-margin, -margin, margin, margin)

    def scene_rect(self):
        return self.rect().translated(self.button['x'], self.button['y'])

    def path(self):
        rect = self.rect()
        path = QtGui.QPainterPath()
        shape = self.button['shape']
        if shape == 'ellipse':
            path.addEllipse(rect)
        elif shape == 'round':
            radius = min(rect.width(), rect.height()) * 0.3
            path.addRoundedRect(rect, radius, radius)
        elif shape == 'diamond':
            path.addPolygon(QtGui.QPolygonF([QtCore.QPointF(rect.center().x(), rect.top()),
                                             QtCore.QPointF(rect.right(), rect.center().y()),
                                             QtCore.QPointF(rect.center().x(), rect.bottom()),
                                             QtCore.QPointF(rect.left(), rect.center().y())]))
            path.closeSubpath()
        else:
            path.addRect(rect)
        return path

    def shape(self):
        path = QtGui.QPainterPath()
        path.addRect(self.rect())
        return path

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        edit = self.view.tab.edit_mode
        color = QtGui.QColor(self.button['color'])
        if not color.isValid():
            color = QtGui.QColor(data.BUTTON_DEFAULTS['color'])
        if self.state == 2:
            fill = color.lighter(160)
        elif self.hover and not edit:
            fill = color.lighter(125)
        else:
            fill = QtGui.QColor(color)
        if not self.available and not edit and self.button['action'] == 'select':
            fill.setAlpha(70)

        if self.button['shape'] != 'text':
            if self.state == 2:
                pen = QtGui.QPen(QtGui.QColor('#ffffff'), 2.0)
            elif self.state == 1:
                pen = QtGui.QPen(QtGui.QColor('#ffffff'), 1.5, QtCore.Qt.DashLine)
            else:
                pen = QtGui.QPen(color.darker(190), 1.0)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.setBrush(fill)
            painter.drawPath(self.path())

        label = self.button.get('label') or ''
        if label:
            rect = self.rect()
            font = painter.font()
            font.setPixelSize(max(6, int(min(rect.height() * 0.6, 14 if self.button['shape'] != 'text' else 48))))
            font.setBold(True)
            painter.setFont(font)
            text_color = QtGui.QColor(self.button.get('text_color') or '#ffffff')
            if self.button['shape'] == 'text' and self.state == 2:
                text_color = text_color.lighter(150)
            painter.setPen(text_color)
            painter.drawText(rect, QtCore.Qt.AlignCenter, label)

        if edit and self.id in self.view.edit_selected:
            pen = QtGui.QPen(QtGui.QColor('#40c8ff'), 1.0, QtCore.Qt.DashLine)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.setBrush(QtCore.Qt.NoBrush)
            painter.drawRect(self.rect())
            size = HANDLE / max(self.view.zoom(), 0.01)
            painter.setBrush(QtGui.QColor('#40c8ff'))
            for corner in self.corners():
                painter.drawRect(QtCore.QRectF(corner.x() - size * 0.5, corner.y() - size * 0.5, size, size))
        elif edit and self.button['shape'] == 'text':
            pen = QtGui.QPen(QtGui.QColor('#666666'), 1.0, QtCore.Qt.DotLine)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.setBrush(QtCore.Qt.NoBrush)
            painter.drawRect(self.rect())

    def corners(self):
        rect = self.rect()
        return [rect.topLeft(), rect.topRight(), rect.bottomRight(), rect.bottomLeft()]

    def hoverEnterEvent(self, event):
        self.hover = True
        self.update()

    def hoverLeaveEvent(self, event):
        self.hover = False
        self.update()


class PickerView(QtWidgets.QGraphicsView):
    """ Canvas of one picker view: background image and buttons, animate and edit interactions. """

    def __init__(self, tab, view_data, parent=None):
        super(PickerView, self).__init__(parent)
        self.tab = tab
        self.data = view_data
        self.button_items = {}
        self.edit_selected = []
        self._drag = None
        self._framed = False

        self.setScene(QtWidgets.QGraphicsScene(self))
        self.setRenderHints(QtGui.QPainter.Antialiasing | QtGui.QPainter.SmoothPixmapTransform)
        self.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.setTransformationAnchor(QtWidgets.QGraphicsView.AnchorUnderMouse)
        self.setViewportUpdateMode(QtWidgets.QGraphicsView.FullViewportUpdate)
        self.setDragMode(QtWidgets.QGraphicsView.NoDrag)
        self.setMouseTracking(True)
        self.setFocusPolicy(QtCore.Qt.StrongFocus)
        self.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.setMinimumSize(120, 120)
        self.band = QtWidgets.QRubberBand(QtWidgets.QRubberBand.Rectangle, self.viewport())
        self.background_item = self.scene().addPixmap(QtGui.QPixmap())
        self.background_item.setZValue(-100)
        self.background_item.setTransformationMode(QtCore.Qt.SmoothTransformation)
        self.rebuild()

    # -------------------------------------------------------------- content

    def zoom(self):
        return self.transform().m11()

    def canvas_rect(self):
        width, height = self.data['size']
        return QtCore.QRectF(0.0, 0.0, float(width), float(height))

    def rebuild(self):
        """ Recreates the items from the view data (after undo, loading, deleting...). """
        for item in self.button_items.values():
            self.scene().removeItem(item)
        self.button_items = {}
        for index, button in enumerate(self.data['buttons']):
            item = ButtonItem(button, self)
            item.setZValue(index)
            self.scene().addItem(item)
            self.button_items[button['id']] = item
        self.edit_selected = [item_id for item_id in self.edit_selected if item_id in self.button_items]
        self.load_background()
        self.update_states()

    def load_background(self):
        path = data.background_path(self.data, self.tab.path)
        pixmap = QtGui.QPixmap(path) if path and os.path.isfile(path) else QtGui.QPixmap()
        self.background_item.setPixmap(pixmap)
        if not pixmap.isNull():
            # the image is drawn over the canvas size (eg. a capture saved at another resolution)
            width, height = self.data['size']
            self.background_item.setTransform(QtGui.QTransform.fromScale(
                float(width) / pixmap.width(), float(height) / pixmap.height()))
        self.update_scene_rect()

    def update_scene_rect(self):
        self.setSceneRect(self.canvas_rect().adjusted(-CANVAS_MARGIN, -CANVAS_MARGIN, CANVAS_MARGIN, CANVAS_MARGIN))
        self.viewport().update()

    def add_item(self, button):
        self.data['buttons'].append(button)
        item = ButtonItem(button, self)
        item.setZValue(len(self.data['buttons']))
        self.scene().addItem(item)
        self.button_items[button['id']] = item
        return item

    def selected_buttons(self):
        return [self.button_items[item_id].button for item_id in self.edit_selected if item_id in self.button_items]

    def set_edit_selection(self, ids):
        self.edit_selected = [item_id for item_id in ids if item_id in self.button_items]
        for item in self.button_items.values():
            item.update()
        self.tab.edit_selection_changed()

    def update_states(self, selection=None):
        """ Highlights the buttons whose controls are selected in Maya. """
        selection = _maya_selection() if selection is None else selection
        namespace = self.tab.rig['namespace']
        for item in self.button_items.values():
            controls = [namespace + ctrl for ctrl in item.button['controls']]
            existing = [ctrl for ctrl in controls if cmds.objExists(ctrl)]
            item.available = bool(existing)
            selected = sum(1 for ctrl in existing if ctrl in selection)
            state = 2 if existing and selected == len(existing) else (1 if selected else 0)
            if state != item.state:
                item.state = state
            item.update()

    def frame_all(self):
        rect = self.canvas_rect()
        if self.button_items:
            for item in self.button_items.values():
                rect = rect.united(item.scene_rect())
        self.fitInView(rect.adjusted(-10, -10, 10, 10), QtCore.Qt.KeepAspectRatio)

    def showEvent(self, event):
        super(PickerView, self).showEvent(event)
        if not self._framed:
            self._framed = True
            QtCore.QTimer.singleShot(0, self.frame_all)

    def drawBackground(self, painter, rect):
        painter.fillRect(rect, QtGui.QColor('#1c1c1c'))
        canvas = self.canvas_rect()
        painter.fillRect(canvas, QtGui.QColor('#2f2f2f'))
        if self.tab.edit_mode:
            pen = QtGui.QPen(QtGui.QColor('#555555'), 1.0, QtCore.Qt.DashLine)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.drawRect(canvas)

    # -------------------------------------------------------------- hit tests

    def item_at(self, view_pos):
        scene_pos = self.mapToScene(view_pos)
        for item in self.scene().items(scene_pos):
            if isinstance(item, ButtonItem) and item.scene_rect().contains(scene_pos):
                return item
        return None

    def handle_at(self, view_pos):
        """ (item, corner index) of the selected button resize handle under view_pos, (None, None) if none. """
        scene_pos = self.mapToScene(view_pos)
        size = HANDLE / max(self.zoom(), 0.01)
        for item_id in reversed(self.edit_selected):
            item = self.button_items.get(item_id)
            if item is None:
                continue
            for index, corner in enumerate(item.corners()):
                corner = corner + item.pos()
                if abs(corner.x() - scene_pos.x()) <= size and abs(corner.y() - scene_pos.y()) <= size:
                    return item, index
        return None, None

    # -------------------------------------------------------------- mouse

    def mousePressEvent(self, event):
        pos = _event_pos(event)
        button = event.button()
        modifiers = event.modifiers()
        self.setFocus()
        if button == QtCore.Qt.MiddleButton or (button == QtCore.Qt.LeftButton and modifiers & QtCore.Qt.AltModifier):
            self._drag = {'mode': 'pan', 'last': pos}
            self.viewport().setCursor(QtCore.Qt.ClosedHandCursor)
            return
        if button == QtCore.Qt.RightButton:
            self._drag = None
            self.tab.context_menu(self, _global_pos(event), self.item_at(pos), self.mapToScene(pos))
            return
        if button != QtCore.Qt.LeftButton:
            return super(PickerView, self).mousePressEvent(event)

        item = self.item_at(pos)
        if self.tab.edit_mode:
            handle_item, corner = self.handle_at(pos)
            if handle_item is not None:
                self._drag = {'mode': 'resize', 'item': handle_item, 'corner': corner, 'origin': pos,
                              'rect': handle_item.scene_rect(), 'started': False}
                return
            if item is not None:
                if modifiers & (QtCore.Qt.ShiftModifier | QtCore.Qt.ControlModifier):
                    ids = list(self.edit_selected)
                    if item.id in ids:
                        ids.remove(item.id)
                    else:
                        ids.append(item.id)
                    self.set_edit_selection(ids)
                elif item.id not in self.edit_selected:
                    self.set_edit_selection([item.id])
                if item.id in self.edit_selected:
                    self._drag = {'mode': 'move', 'origin': pos, 'start': self.mapToScene(pos), 'started': False,
                                  'positions': {i: (self.button_items[i].button['x'], self.button_items[i].button['y'])
                                                for i in self.edit_selected}}
                return
            self._drag = {'mode': 'band', 'origin': pos, 'modifiers': modifiers}
            return

        if item is not None:
            self._drag = {'mode': 'click', 'origin': pos, 'item': item, 'modifiers': modifiers}
        else:
            self._drag = {'mode': 'band', 'origin': pos, 'modifiers': modifiers}

    def mouseMoveEvent(self, event):
        pos = _event_pos(event)
        drag = self._drag
        if drag is None:
            self._update_cursor(pos)
            return super(PickerView, self).mouseMoveEvent(event)
        mode = drag['mode']
        if mode == 'pan':
            delta = pos - drag['last']
            drag['last'] = pos
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            return
        moved = (pos - drag['origin']).manhattanLength() >= DRAG_START
        if mode == 'click' and moved:
            drag['mode'] = mode = 'band'
        if mode == 'band':
            if moved:
                self.band.setGeometry(QtCore.QRect(drag['origin'], pos).normalized())
                self.band.show()
            return
        if mode == 'move' and (moved or drag['started']):
            if not drag['started']:
                drag['started'] = True
                self.tab.push_undo()
            delta = self.mapToScene(pos) - drag['start']
            snap = self.tab.picker_window.snap_enabled()
            for item_id, (x, y) in drag['positions'].items():
                item = self.button_items[item_id]
                item.button['x'] = _snap(x + delta.x(), snap)
                item.button['y'] = _snap(y + delta.y(), snap)
                item.sync()
            return
        if mode == 'resize' and (moved or drag['started']):
            if not drag['started']:
                drag['started'] = True
                self.tab.push_undo()
            self._resize(drag, self.mapToScene(pos), event.modifiers())

    def _resize(self, drag, scene_pos, modifiers):
        rect = drag['rect']
        corners = [rect.topLeft(), rect.topRight(), rect.bottomRight(), rect.bottomLeft()]
        anchor = corners[(drag['corner'] + 2) % 4]
        snap = self.tab.picker_window.snap_enabled()
        x = _snap(scene_pos.x(), snap)
        y = _snap(scene_pos.y(), snap)
        left, right = sorted((anchor.x(), x))
        top, bottom = sorted((anchor.y(), y))
        width, height = max(right - left, 2.0), max(bottom - top, 2.0)
        if modifiers & QtCore.Qt.ShiftModifier:
            width = height = max(width, height)
            left = anchor.x() - width if x < anchor.x() else anchor.x()
            top = anchor.y() - height if y < anchor.y() else anchor.y()
        button = drag['item'].button
        button.update({'x': left, 'y': top, 'w': width, 'h': height})
        drag['item'].sync()

    def mouseReleaseEvent(self, event):
        drag, self._drag = self._drag, None
        self.viewport().unsetCursor()
        if drag is None:
            return super(PickerView, self).mouseReleaseEvent(event)
        mode = drag['mode']
        if mode == 'band':
            rect = self.band.geometry() if self.band.isVisible() else QtCore.QRect()
            self.band.hide()
            scene_rect = self.mapToScene(rect).boundingRect() if not rect.isNull() else QtCore.QRectF()
            items = [item for item in self.button_items.values()
                     if not scene_rect.isNull() and scene_rect.intersects(item.scene_rect())]
            if self.tab.edit_mode:
                ids = [item.id for item in sorted(items, key=lambda i: i.zValue())]
                if drag['modifiers'] & (QtCore.Qt.ShiftModifier | QtCore.Qt.ControlModifier):
                    ids = list(self.edit_selected) + [i for i in ids if i not in self.edit_selected]
                self.set_edit_selection(ids)
            else:
                self.tab.select_items(items, drag['modifiers'])
        elif mode == 'click':
            self.tab.button_clicked(self, drag['item'], drag['modifiers'])
        elif mode in ('move', 'resize') and drag['started']:
            self.tab.picker_changed()

    def mouseDoubleClickEvent(self, event):
        item = self.item_at(_event_pos(event))
        if item is not None and self.tab.edit_mode:
            self.tab.properties.focus_label()
            return
        if item is not None and event.button() == QtCore.Qt.LeftButton:
            # double click: the button and its mirror
            self.tab.button_clicked(self, item, event.modifiers(), with_mirror=True)
            return
        super(PickerView, self).mouseDoubleClickEvent(event)

    def _update_cursor(self, pos):
        if self.tab.edit_mode:
            item, corner = self.handle_at(pos)
            if item is not None:
                shape = QtCore.Qt.SizeFDiagCursor if corner in (0, 2) else QtCore.Qt.SizeBDiagCursor
                self.viewport().setCursor(shape)
                return
        self.viewport().unsetCursor()

    def wheelEvent(self, event):
        factor = 1.15 if event.angleDelta().y() > 0 else 1.0 / 1.15
        zoom = self.zoom() * factor
        if 0.05 < zoom < 40.0:
            self.scale(factor, factor)

    def keyPressEvent(self, event):
        key = event.key()
        modifiers = event.modifiers()
        control = bool(modifiers & QtCore.Qt.ControlModifier)
        if key == QtCore.Qt.Key_F:
            self.frame_all()
        elif control and key == QtCore.Qt.Key_S:
            self.tab.save()
        elif self.tab.edit_mode and key in (QtCore.Qt.Key_Delete, QtCore.Qt.Key_Backspace):
            self.tab.delete_buttons()
        elif self.tab.edit_mode and control and key == QtCore.Qt.Key_D:
            self.tab.duplicate_buttons()
        elif self.tab.edit_mode and control and key == QtCore.Qt.Key_Z:
            self.tab.undo()
        elif self.tab.edit_mode and control and key == QtCore.Qt.Key_Y:
            self.tab.redo()
        elif self.tab.edit_mode and control and key == QtCore.Qt.Key_A:
            self.set_edit_selection(list(self.button_items))
        elif self.tab.edit_mode and key in (QtCore.Qt.Key_Left, QtCore.Qt.Key_Right, QtCore.Qt.Key_Up,
                                             QtCore.Qt.Key_Down) and self.edit_selected:
            step = 10.0 if modifiers & QtCore.Qt.ShiftModifier else 1.0
            dx = {QtCore.Qt.Key_Left: -step, QtCore.Qt.Key_Right: step}.get(key, 0.0)
            dy = {QtCore.Qt.Key_Up: -step, QtCore.Qt.Key_Down: step}.get(key, 0.0)
            self.tab.move_buttons(dx, dy)
        else:
            super(PickerView, self).keyPressEvent(event)


# ------------------------------------------------------------------ properties

class ColorButton(QtWidgets.QPushButton):
    """ Color swatch, clicking it opens a color dialog. """
    color_changed = QtCore.Signal(str)

    def __init__(self, parent=None):
        super(ColorButton, self).__init__(parent)
        self._color = '#ffffff'
        self.setFixedWidth(46)
        self.clicked.connect(self.pick)

    def color(self):
        return self._color

    def set_color(self, color):
        self._color = color or '#ffffff'
        self.setStyleSheet('QPushButton {{ background-color: {}; border: 1px solid #888; }}'.format(self._color))

    def pick(self):
        color = QtWidgets.QColorDialog.getColor(QtGui.QColor(self._color), self, 'Button Color')
        if color.isValid():
            self.set_color(color.name())
            self.color_changed.emit(color.name())


class PropertiesPanel(QtWidgets.QScrollArea):
    """ Edits the selected buttons of the current view (shared values shown from the first one). """

    def __init__(self, tab, parent=None):
        super(PropertiesPanel, self).__init__(parent)
        self.tab = tab
        self.buttons = []
        self._updating = False
        self.setWidgetResizable(True)
        self.setMinimumWidth(230)

        widget = QtWidgets.QWidget()
        self.setWidget(widget)
        layout = QtWidgets.QVBoxLayout(widget)
        layout.setContentsMargins(4, 4, 4, 4)
        self.title = QtWidgets.QLabel('No button selected')
        self.title.setStyleSheet('font-weight: bold;')
        layout.addWidget(self.title)

        form = QtWidgets.QFormLayout()
        form.setLabelAlignment(QtCore.Qt.AlignRight)
        self.label_edit = QtWidgets.QLineEdit()
        self.tooltip_edit = QtWidgets.QLineEdit()
        self.tooltip_edit.setPlaceholderText('controls list')
        self.shape_combo = QtWidgets.QComboBox()
        self.shape_combo.addItems(data.SHAPES)
        colors = QtWidgets.QHBoxLayout()
        self.color_button = ColorButton()
        self.text_color_button = ColorButton()
        colors.addWidget(self.color_button)
        colors.addWidget(QtWidgets.QLabel('text'))
        colors.addWidget(self.text_color_button)
        colors.addStretch(1)
        geometry = QtWidgets.QGridLayout()
        self.geometry_spins = {}
        for index, key in enumerate(('x', 'y', 'w', 'h')):
            spin = QtWidgets.QDoubleSpinBox()
            spin.setRange(-100000.0 if key in 'xy' else 1.0, 100000.0)
            spin.setDecimals(1)
            spin.setKeyboardTracking(False)
            self.geometry_spins[key] = spin
            geometry.addWidget(QtWidgets.QLabel(key.upper()), index // 2, (index % 2) * 2)
            geometry.addWidget(spin, index // 2, (index % 2) * 2 + 1)
        self.action_combo = QtWidgets.QComboBox()
        self.action_combo.addItems(data.ACTIONS)
        self.target_combo = QtWidgets.QComboBox()
        form.addRow('Label', self.label_edit)
        form.addRow('Tooltip', self.tooltip_edit)
        form.addRow('Shape', self.shape_combo)
        form.addRow('Color', colors)
        form.addRow(geometry)
        form.addRow('Action', self.action_combo)
        self.target_label = QtWidgets.QLabel('View')
        form.addRow(self.target_label, self.target_combo)
        layout.addLayout(form)

        self.controls_group = QtWidgets.QGroupBox('Controls')
        controls_layout = QtWidgets.QVBoxLayout(self.controls_group)
        self.controls_list = QtWidgets.QListWidget()
        self.controls_list.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.controls_list.setMinimumHeight(90)
        controls_layout.addWidget(self.controls_list)
        row = QtWidgets.QGridLayout()
        self.set_button = QtWidgets.QPushButton('Set')
        self.set_button.setToolTip('Replace the controls with the Maya selection')
        self.add_button = QtWidgets.QPushButton('Add')
        self.add_button.setToolTip('Add the Maya selection')
        self.remove_button = QtWidgets.QPushButton('Remove')
        self.remove_button.setToolTip('Remove the controls selected in the list')
        self.select_button = QtWidgets.QPushButton('Select')
        self.select_button.setToolTip('Select the controls in Maya')
        row.addWidget(self.set_button, 0, 0)
        row.addWidget(self.add_button, 0, 1)
        row.addWidget(self.remove_button, 1, 0)
        row.addWidget(self.select_button, 1, 1)
        controls_layout.addLayout(row)
        layout.addWidget(self.controls_group)

        self.script_group = QtWidgets.QGroupBox('Script')
        script_layout = QtWidgets.QVBoxLayout(self.script_group)
        self.script_edit = QtWidgets.QPlainTextEdit()
        self.script_edit.setPlaceholderText('Python, with cmds, pose, namespace, controls (the button controls),\n'
                                            'rig_controls (every rig control), select(controls)')
        font = QtGui.QFont('Consolas')
        font.setStyleHint(QtGui.QFont.Monospace)
        self.script_edit.setFont(font)
        self.script_edit.setMinimumHeight(110)
        self.script_apply = QtWidgets.QPushButton('Apply Script')
        script_layout.addWidget(self.script_edit)
        script_layout.addWidget(self.script_apply)
        layout.addWidget(self.script_group)
        layout.addStretch(1)

        self.label_edit.editingFinished.connect(lambda: self.apply('label', self.label_edit.text()))
        self.tooltip_edit.editingFinished.connect(lambda: self.apply('tooltip', self.tooltip_edit.text()))
        self.shape_combo.currentTextChanged.connect(lambda value: self.apply('shape', value))
        self.color_button.color_changed.connect(lambda value: self.apply('color', value))
        self.text_color_button.color_changed.connect(lambda value: self.apply('text_color', value))
        for key, spin in self.geometry_spins.items():
            spin.valueChanged.connect(functools.partial(self.apply_geometry, key))
        self.action_combo.currentTextChanged.connect(self.action_changed)
        self.target_combo.currentTextChanged.connect(lambda value: self.apply('target', value))
        self.set_button.clicked.connect(lambda: self.tab.assign_selection(replace=True))
        self.add_button.clicked.connect(lambda: self.tab.assign_selection(replace=False))
        self.remove_button.clicked.connect(self.remove_controls)
        self.select_button.clicked.connect(self.select_controls)
        self.script_apply.clicked.connect(lambda: self.apply('script', self.script_edit.toPlainText()))
        self.set_buttons([])

    def set_buttons(self, buttons):
        self.buttons = buttons
        self._updating = True
        try:
            enabled = bool(buttons)
            self.widget().setEnabled(True)
            for widget in (self.label_edit, self.tooltip_edit, self.shape_combo, self.color_button,
                           self.text_color_button, self.action_combo, self.target_combo, self.controls_group,
                           self.script_group) + tuple(self.geometry_spins.values()):
                widget.setEnabled(enabled)
            if not buttons:
                self.title.setText('No button selected')
                self.controls_list.clear()
                return
            first = buttons[0]
            self.title.setText('{} button{} selected'.format(len(buttons), 's' if len(buttons) > 1 else ''))
            self.label_edit.setText(first['label'])
            self.tooltip_edit.setText(first.get('tooltip', ''))
            self.shape_combo.setCurrentText(first['shape'])
            self.color_button.set_color(first['color'])
            self.text_color_button.set_color(first.get('text_color', '#ffffff'))
            for key, spin in self.geometry_spins.items():
                spin.setValue(first[key])
                spin.setEnabled(len(buttons) == 1 or key in 'wh')
            self.action_combo.setCurrentText(first['action'])
            self.target_combo.clear()
            self.target_combo.addItems([''] + [view['name'] for view in self.tab.picker['views']])
            self.target_combo.setCurrentText(first.get('target', ''))
            self.script_edit.setPlainText(first.get('script', ''))
            self.refresh_controls()
            self._show_action_widgets(first['action'])
        finally:
            self._updating = False

    def _show_action_widgets(self, action):
        self.target_label.setVisible(action == 'view')
        self.target_combo.setVisible(action == 'view')
        self.script_group.setVisible(action == 'script')

    def refresh_controls(self):
        self.controls_list.clear()
        if not self.buttons:
            return
        namespace = self.tab.rig['namespace']
        controls = []
        for button in self.buttons:
            controls.extend(ctrl for ctrl in button['controls'] if ctrl not in controls)
        for ctrl in controls:
            item = QtWidgets.QListWidgetItem(ctrl)
            if not cmds.objExists(namespace + ctrl):
                item.setForeground(QtGui.QColor('#e06060'))
                item.setToolTip('Not found in the scene')
            self.controls_list.addItem(item)
        self.controls_group.setTitle('Controls ({})'.format(len(controls)))

    def focus_label(self):
        self.label_edit.setFocus()
        self.label_edit.selectAll()

    def apply(self, key, value):
        if self._updating or not self.buttons:
            return
        if all(button.get(key) == value for button in self.buttons):
            return
        self.tab.push_undo()
        for button in self.buttons:
            button[key] = value
        self.tab.buttons_edited()

    def apply_geometry(self, key, value):
        if self._updating or not self.buttons:
            return
        targets = self.buttons if key in 'wh' else self.buttons[:1]
        if all(abs(button[key] - value) < 1e-6 for button in targets):
            return
        self.tab.push_undo()
        for button in targets:
            button[key] = value
        self.tab.buttons_edited()

    def action_changed(self, action):
        self._show_action_widgets(action)
        self.apply('action', action)

    def remove_controls(self):
        names = {item.text() for item in self.controls_list.selectedItems()}
        if not names or not self.buttons:
            return
        self.tab.push_undo()
        for button in self.buttons:
            button['controls'] = [ctrl for ctrl in button['controls'] if ctrl not in names]
        self.tab.buttons_edited()

    def select_controls(self):
        controls = []
        for button in self.buttons:
            controls.extend(data.resolve(button['controls'], self.tab.rig['namespace']))
        select_controls(controls)


# ------------------------------------------------------------------ dialogs

class CaptureDialog(QtWidgets.QDialog):
    """ Options of a viewport capture background. """

    def __init__(self, parent=None, size=(600, 800)):
        super(CaptureDialog, self).__init__(parent)
        self.setWindowTitle('Capture Background')
        layout = QtWidgets.QFormLayout(self)
        self.view_combo = QtWidgets.QComboBox()
        self.view_combo.addItems(list(capture.VIEWS))
        self.frame_combo = QtWidgets.QComboBox()
        self.frame_combo.addItems(['Selected objects', 'Whole rig', 'Visible meshes'])
        self.frame_combo.setToolTip('What the camera frames, select the character meshes (or the head for a face '
                                    'view) before capturing')
        self.width_spin = QtWidgets.QSpinBox()
        self.height_spin = QtWidgets.QSpinBox()
        for spin, value in ((self.width_spin, size[0]), (self.height_spin, size[1])):
            spin.setRange(64, 4096)
            spin.setValue(value)
        self.padding_spin = QtWidgets.QDoubleSpinBox()
        self.padding_spin.setRange(0.0, 1.0)
        self.padding_spin.setSingleStep(0.02)
        self.padding_spin.setValue(0.06)
        self.controls_check = QtWidgets.QCheckBox('Show control curves')
        self.place_check = QtWidgets.QCheckBox('Place buttons for the rig controls in the frame')
        self.place_check.setChecked(True)
        layout.addRow('View', self.view_combo)
        layout.addRow('Frame', self.frame_combo)
        layout.addRow('Width', self.width_spin)
        layout.addRow('Height', self.height_spin)
        layout.addRow('Padding', self.padding_spin)
        layout.addRow(self.controls_check)
        layout.addRow(self.place_check)
        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        if not cmds.ls(selection=True):
            self.frame_combo.setCurrentIndex(2)

    def values(self):
        return {'view': self.view_combo.currentText(), 'frame': self.frame_combo.currentIndex(),
                'size': (self.width_spin.value(), self.height_spin.value()), 'padding': self.padding_spin.value(),
                'show_controls': self.controls_check.isChecked(), 'place': self.place_check.isChecked()}


# ------------------------------------------------------------------ rig tab

class RigTab(QtWidgets.QWidget):
    """ Picker of one scene rig: its views as sub tabs, the edit properties panel. """

    def __init__(self, window, rig, parent=None):
        super(RigTab, self).__init__(parent)
        self.picker_window = window
        self.rig = rig
        self.picker = None
        self.path = ''
        self.dirty = False
        self.undo_stack = []
        self.redo_stack = []
        self.views = []

        self.stack = QtWidgets.QStackedLayout(self)
        # no picker page
        empty = QtWidgets.QWidget()
        empty_layout = QtWidgets.QVBoxLayout(empty)
        empty_layout.addStretch(1)
        self.empty_label = QtWidgets.QLabel()
        self.empty_label.setAlignment(QtCore.Qt.AlignCenter)
        self.empty_label.setWordWrap(True)
        empty_layout.addWidget(self.empty_label)
        row = QtWidgets.QHBoxLayout()
        row.addStretch(1)
        self.create_button = QtWidgets.QPushButton('Create Picker')
        self.create_button.setProperty('accent', 'blue')
        self.load_button = QtWidgets.QPushButton('Load Picker...')
        row.addWidget(self.create_button)
        row.addWidget(self.load_button)
        row.addStretch(1)
        empty_layout.addLayout(row)
        empty_layout.addStretch(2)
        self.stack.addWidget(empty)

        # picker page
        page = QtWidgets.QWidget()
        page_layout = QtWidgets.QHBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        self.splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        self.view_tabs = QtWidgets.QTabWidget()
        self.view_tabs.setDocumentMode(True)
        self.view_tabs.tabBar().tabBarDoubleClicked.connect(self.rename_view)
        self.view_tabs.currentChanged.connect(lambda _: self.edit_selection_changed())
        self.properties = PropertiesPanel(self)
        self.splitter.addWidget(self.view_tabs)
        self.splitter.addWidget(self.properties)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        page_layout.addWidget(self.splitter)
        self.stack.addWidget(page)

        self.create_button.clicked.connect(self.create_picker)
        self.load_button.clicked.connect(self.load_picker_dialog)
        self.load_from_library()

    @property
    def edit_mode(self):
        return self.picker_window.edit_mode

    # -------------------------------------------------------------- picker files

    def load_from_library(self):
        path = data.find_picker(self.rig)
        if path:
            try:
                self.set_picker(data.load(path), path)
                return
            except (IOError, OSError, ValueError) as error:
                logger.warning('Could not load picker %s: %s', path, error)
        self.set_picker(None, '')

    def set_picker(self, picker, path):
        self.picker = picker
        self.path = path or ''
        self.dirty = False
        self.undo_stack = []
        self.redo_stack = []
        if picker is None:
            self.empty_label.setText('No picker found for <b>{}</b> (asset "{}").<br>Create one or load a picker '
                                     'file.'.format(data.rig_label(self.rig), self.rig['asset']))
            self.stack.setCurrentIndex(0)
        else:
            self.stack.setCurrentIndex(1)
            self.rebuild_views()
        self.update_edit_mode()
        self.picker_window.update_tab_title(self)

    def rebuild_views(self, index=None):
        index = self.view_tabs.currentIndex() if index is None else index
        self.view_tabs.blockSignals(True)
        try:
            self.view_tabs.clear()
            for view in self.views:
                view.deleteLater()
            self.views = []
            for view_data in self.picker['views']:
                view = PickerView(self, view_data)
                self.views.append(view)
                self.view_tabs.addTab(view, view_data['name'])
            self.view_tabs.setCurrentIndex(max(0, min(index, len(self.views) - 1)))
        finally:
            self.view_tabs.blockSignals(False)
        self.edit_selection_changed()

    def current_view(self):
        return self.view_tabs.currentWidget() if self.picker is not None else None

    @report_errors
    def create_picker(self):
        self.set_picker(data.new_picker(self.rig['asset']), '')
        self.dirty = True
        self.picker_window.update_tab_title(self)
        self.picker_window.set_edit_mode(True)

    @report_errors
    def load_picker_dialog(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, 'Load Picker', _option(LAST_DIR_OPTION, data.library_paths()[0]),
                                                        'Picker (*.json)')
        if not path:
            return
        cmds.optionVar(stringValue=(LAST_DIR_OPTION, os.path.dirname(path)))
        self.set_picker(data.load(path), path)
        data.assign_picker(self.rig['top'], path)

    @report_errors
    def save(self, save_as=False):
        if self.picker is None:
            return False
        path = self.path
        if save_as or not path:
            default = path or data.default_path(self.rig['asset'])
            path, _ = QtWidgets.QFileDialog.getSaveFileName(self, 'Save Picker', default, 'Picker (*.json)')
            if not path:
                return False
        old_folder = os.path.dirname(self.path) if self.path else ''
        self._move_backgrounds(old_folder, os.path.dirname(path))
        data.save(self.picker, path)
        found = data.find_picker(self.rig)
        if not found or os.path.normcase(os.path.abspath(found)) != os.path.normcase(os.path.abspath(path)):
            # not where the library lookup finds it: the scene remembers it for this rig
            data.assign_picker(self.rig['top'], path)
        self.path = path
        self.dirty = False
        self.picker_window.update_tab_title(self)
        self.picker_window.set_status('Saved {}'.format(path))
        return True

    def _move_backgrounds(self, old_folder, new_folder):
        """ Copies the backgrounds next to the picker file (relative paths) when it's saved to a new folder. """
        for view in self.picker['views']:
            background = view.get('background')
            if not background:
                continue
            source = background if os.path.isabs(background) else os.path.join(old_folder, background)
            if not os.path.isfile(source):
                continue
            target = os.path.join(new_folder, os.path.basename(source))
            if os.path.normcase(os.path.abspath(source)) != os.path.normcase(os.path.abspath(target)):
                if not os.path.isdir(new_folder):
                    os.makedirs(new_folder)
                shutil.copy2(source, target)
            view['background'] = os.path.basename(target)

    def ensure_path(self):
        """ The picker file path, asking where to save it first if it was never saved. """
        if self.path:
            return self.path
        if QtWidgets.QMessageBox.question(
                self, WINDOW_TITLE, 'The picker has to be saved first (images are stored next to it). Save it?') \
                != QtWidgets.QMessageBox.Yes:
            return ''
        return self.path if self.save() else ''

    def maybe_save(self):
        """ Asks to save unsaved changes, False if the user cancelled. """
        if not self.dirty or self.picker is None:
            return True
        answer = QtWidgets.QMessageBox.question(
            self, WINDOW_TITLE, 'Save the changes of the {} picker?'.format(data.rig_label(self.rig)),
            QtWidgets.QMessageBox.Save | QtWidgets.QMessageBox.Discard | QtWidgets.QMessageBox.Cancel)
        if answer == QtWidgets.QMessageBox.Save:
            return bool(self.save())
        return answer == QtWidgets.QMessageBox.Discard

    # -------------------------------------------------------------- undo

    def push_undo(self):
        self.undo_stack.append(json.dumps(self.picker))
        del self.undo_stack[:-UNDO_LIMIT]
        self.redo_stack = []

    def _restore(self, state):
        view = self.current_view()
        selected = list(view.edit_selected) if view else []
        self.picker = json.loads(state)
        self.rebuild_views()
        view = self.current_view()
        if view:
            view.set_edit_selection(selected)
        self.picker_changed()

    def undo(self):
        if self.undo_stack:
            self.redo_stack.append(json.dumps(self.picker))
            self._restore(self.undo_stack.pop())

    def redo(self):
        if self.redo_stack:
            self.undo_stack.append(json.dumps(self.picker))
            self._restore(self.redo_stack.pop())

    def picker_changed(self):
        self.dirty = True
        self.picker_window.update_tab_title(self)
        self.properties.set_buttons(self.current_view().selected_buttons() if self.current_view() else [])

    def buttons_edited(self):
        """ Properties panel edits: redraws the buttons. """
        view = self.current_view()
        for button in self.properties.buttons:
            item = view.button_items.get(button['id']) if view else None
            if item:
                item.sync()
        if view:
            view.update_states()
        self.picker_changed()

    # -------------------------------------------------------------- modes and selection

    def update_edit_mode(self):
        self.properties.setVisible(self.edit_mode and self.picker is not None)
        for view in self.views:
            view.viewport().update()
            for item in view.button_items.values():
                item.update()

    def edit_selection_changed(self):
        view = self.current_view()
        self.properties.set_buttons(view.selected_buttons() if view else [])

    def update_selection(self, selection=None):
        selection = _maya_selection() if selection is None else selection
        for view in self.views:
            view.update_states(selection)

    def resolve(self, controls):
        return data.resolve(controls, self.rig['namespace'])

    def all_controls(self):
        return data.resolve(data.rig_controls(self.rig), self.rig['namespace'])

    def selected_controls(self):
        """ Maya selection limited to this rig, picker names (namespace removed). """
        namespace = self.rig['namespace']
        nodes = [node for node in cmds.ls(selection=True, type='transform') or []
                 if node.split('|')[-1].startswith(namespace)]
        return data.strip_namespace(nodes, namespace)

    @report_errors
    def button_clicked(self, view, item, modifiers, with_mirror=False):
        button = item.button
        if button['action'] == 'view':
            for index, view_data in enumerate(self.picker['views']):
                if view_data['name'] == button.get('target'):
                    self.view_tabs.setCurrentIndex(index)
                    return
            self.picker_window.set_status('View "{}" not found'.format(button.get('target')))
            return
        if button['action'] == 'script':
            self.run_script(button)
            return
        controls = self.resolve(button['controls'])
        if with_mirror:
            controls += [ctrl for ctrl in pose.mirror_controls(controls) if ctrl not in controls]
        select_controls(controls, modifiers)

    @report_errors
    def select_items(self, items, modifiers):
        controls = []
        for item in items:
            if item.button['action'] == 'select':
                controls.extend(ctrl for ctrl in self.resolve(item.button['controls']) if ctrl not in controls)
        select_controls(controls, modifiers)

    def run_script(self, button):
        namespace = self.rig['namespace']
        scope = {'cmds': cmds, 'pose': pose, 'namespace': namespace, 'rig': self.rig,
                 'controls': self.resolve(button['controls']), 'rig_controls': self.all_controls(),
                 'select': lambda nodes: select_controls(list(nodes))}
        cmds.undoInfo(openChunk=True, chunkName='rigPickerScript')
        try:
            exec(compile(button.get('script') or '', 'picker:{}'.format(button.get('label') or 'script'), 'exec'),
                 scope)
        finally:
            cmds.undoInfo(closeChunk=True)

    # -------------------------------------------------------------- pose commands

    def _controls_for(self, item):
        """ Controls a context menu acts on: the Maya selection, after selecting the clicked button controls
        when they aren't selected. """
        if item is not None and item.button['action'] == 'select':
            controls = self.resolve(item.button['controls'])
            selection = _maya_selection()
            if controls and not all(ctrl in selection for ctrl in controls):
                select_controls(controls)
        return [node.split('|')[-1] for node in cmds.ls(selection=True, type='transform') or []]

    @report_errors
    def run_pose(self, command, *args, **kwargs):
        controls = [node.split('|')[-1] for node in cmds.ls(selection=True, type='transform') or []]
        if not controls:
            self.picker_window.set_status('Select controls first')
            return
        changed = command(controls, *args, **kwargs)
        self.picker_window.set_status('{}: {} control{}'.format(command.__name__.replace('_', ' ').capitalize(),
                                                         len(changed or []), '' if len(changed or []) == 1 else 's'))

    @report_errors
    def ikfk(self, controls):
        modes = pose.ikfk_match(controls, key=self.picker_window.key_ikfk())
        self.picker_window.set_status('Switched to {}'.format(', '.join(mode for mode in modes if mode)))
        self.update_selection()

    # -------------------------------------------------------------- context menus

    def context_menu(self, view, global_pos, item, scene_pos):
        if self.picker is None:
            return
        if self.edit_mode:
            menu = self.edit_menu(view, item, scene_pos)
        else:
            menu = self.animate_menu(item)
        _exec(menu, global_pos)

    def animate_menu(self, item):
        menu = QtWidgets.QMenu(self)
        controls = self._controls_for(item)
        has = bool(controls)
        menu.addAction('Select Mirror', lambda: pose.select_mirror(controls)).setEnabled(has)
        menu.addAction('Add Mirror to Selection', lambda: pose.select_mirror(controls, add=True)).setEnabled(has)
        menu.addSeparator()
        mirror_menu = _submenu(menu, 'Mirror Pose')
        mirror_menu.setEnabled(has)
        mirror_menu.addAction('Selected -> Opposite', lambda: self.run_pose(pose.mirror_pose, direction='auto'))
        mirror_menu.addAction('Left -> Right', lambda: self.run_pose(pose.mirror_pose, direction='l>r'))
        mirror_menu.addAction('Right -> Left', lambda: self.run_pose(pose.mirror_pose, direction='r>l'))
        menu.addAction('Flip Pose', lambda: self.run_pose(pose.flip_pose)).setEnabled(has)
        reset_menu = _submenu(menu, 'Reset')
        reset_menu.setEnabled(has)
        reset_menu.addAction('Transforms', lambda: self.run_pose(pose.reset_pose, transforms_only=True))
        reset_menu.addAction('All Keyable Attributes', lambda: self.run_pose(pose.reset_pose))
        menu.addAction('Key', lambda: self.run_pose(pose.key_pose)).setEnabled(has)

        switches = pose.ikfk_switches(controls) if has else []
        menu.addSeparator()
        if switches:
            for ctrl, attr, mode in switches:
                target = 'FK' if mode == 'IK' else 'IK'
                label = '{}: Match && Switch to {}'.format(attr.split('.')[-1], target)
                menu.addAction(label, functools.partial(self.ikfk, [ctrl]))
            if len(switches) > 1:
                menu.addAction('Match && Switch All', functools.partial(self.ikfk, [ctrl for ctrl, _, _ in switches]))
        else:
            menu.addAction('IK/FK Match (no switch in selection)').setEnabled(False)
        key_action = menu.addAction('Key IK/FK Match')
        key_action.setCheckable(True)
        key_action.setChecked(self.picker_window.key_ikfk())
        key_action.toggled.connect(self.picker_window.set_key_ikfk)

        menu.addSeparator()
        menu.addAction('Select All Controls', lambda: select_controls(self.all_controls()))
        menu.addAction('Key All Controls', lambda: pose.key_pose(self.all_controls()))
        menu.addAction('Reset All Controls', lambda: pose.reset_pose(self.all_controls(), transforms_only=True))
        menu.addSeparator()
        menu.addAction('Edit Picker', lambda: self.picker_window.set_edit_mode(True))
        return menu

    def edit_menu(self, view, item, scene_pos):
        if item is not None and item.id not in view.edit_selected:
            view.set_edit_selection([item.id])
        menu = QtWidgets.QMenu(self)
        selected = bool(view.edit_selected)
        has_maya = bool(self.selected_controls())
        menu.addAction('Add Button (Maya Selection)', lambda: self.add_button(scene_pos)).setEnabled(True)
        menu.addAction('Add Button per Selected Control', lambda: self.add_buttons_per_control(scene_pos)) \
            .setEnabled(has_maya)
        menu.addAction('Add Label', lambda: self.add_button(scene_pos, label=True))
        menu.addAction('Add View Button', lambda: self.add_button(scene_pos, action='view'))
        menu.addAction('Add Script Button', lambda: self.add_button(scene_pos, action='script'))
        menu.addSeparator()
        menu.addAction('Assign Maya Selection', lambda: self.assign_selection(replace=True)) \
            .setEnabled(selected and has_maya)
        menu.addAction('Add Maya Selection', lambda: self.assign_selection(replace=False)) \
            .setEnabled(selected and has_maya)
        menu.addSeparator()
        colors = _submenu(menu, 'Color')
        colors.setEnabled(selected)
        colors.addAction('From Control', self.color_from_controls)
        colors.addAction('Pick...', self.pick_color)
        colors.addSeparator()
        for name, color in PRESET_COLORS:
            pixmap = QtGui.QPixmap(12, 12)
            pixmap.fill(QtGui.QColor(color))
            colors.addAction(QtGui.QIcon(pixmap), name, functools.partial(self.set_buttons_value, 'color', color))
        shapes = _submenu(menu, 'Shape')
        shapes.setEnabled(selected)
        for shape in data.SHAPES:
            shapes.addAction(shape.capitalize(), functools.partial(self.set_buttons_value, 'shape', shape))
        sizes = _submenu(menu, 'Size')
        sizes.setEnabled(selected)
        for size in (8, 12, 16, 20, 24, 32, 48):
            sizes.addAction('{0} x {0}'.format(size), functools.partial(self.set_size, size, size))
        sizes.addSeparator()
        sizes.addAction('Same Size as First', self.same_size)
        align = _submenu(menu, 'Align')
        align.setEnabled(len(view.edit_selected) > 1)
        for label, mode in (('Left', 'left'), ('Horizontal Centers', 'hcenter'), ('Right', 'right'),
                            ('Top', 'top'), ('Vertical Centers', 'vcenter'), ('Bottom', 'bottom'),
                            ('Distribute Horizontally', 'hdistribute'), ('Distribute Vertically', 'vdistribute')):
            align.addAction(label, functools.partial(self.align, mode))
        order = _submenu(menu, 'Order')
        order.setEnabled(selected)
        order.addAction('Bring to Front', functools.partial(self.reorder, True))
        order.addAction('Send to Back', functools.partial(self.reorder, False))
        menu.addSeparator()
        menu.addAction('Mirror Buttons', self.mirror_buttons).setEnabled(selected)
        menu.addAction('Duplicate', self.duplicate_buttons).setEnabled(selected)
        menu.addAction('Delete', self.delete_buttons).setEnabled(selected)
        menu.addSeparator()
        menu.addAction('Select Controls in Maya', self.properties.select_controls).setEnabled(selected)
        menu.addAction('Done Editing', lambda: self.picker_window.set_edit_mode(False))
        return menu

    # -------------------------------------------------------------- edit commands

    def _new_position(self, view, scene_pos):
        if scene_pos is not None:
            return scene_pos.x(), scene_pos.y()
        center = view.mapToScene(view.viewport().rect().center())
        return center.x(), center.y()

    @report_errors
    def add_button(self, scene_pos=None, label=False, action='select'):
        view = self.current_view()
        x, y = self._new_position(view, scene_pos)
        controls = [] if label or action != 'select' else self.selected_controls()
        values = {'controls': controls, 'action': action}
        if label:
            values.update({'shape': 'text', 'label': 'Label', 'w': 60.0, 'h': 24.0})
        elif action == 'view':
            other = [v['name'] for v in self.picker['views'] if v is not view.data]
            values.update({'shape': 'rect', 'label': (other[0] if other else 'View') + ' >', 'w': 70.0, 'h': 20.0,
                           'color': '#3f6fb0', 'target': other[0] if other else ''})
        elif action == 'script':
            values.update({'shape': 'rect', 'label': 'Key All', 'w': 70.0, 'h': 20.0, 'color': '#606060',
                           'script': 'pose.key_pose(rig_controls)'})
        elif controls:
            color = data.control_color(self.rig['namespace'] + controls[0])
            if color:
                values['color'] = color
            if len(controls) > 1:
                values.update({'w': 40.0, 'h': 16.0, 'shape': 'rect'})
        snap = self.picker_window.snap_enabled()
        values.update({'x': _snap(x - data.BUTTON_DEFAULTS['w'] * 0.5, snap),
                       'y': _snap(y - data.BUTTON_DEFAULTS['h'] * 0.5, snap)})
        self.push_undo()
        button = data.new_button(**values)
        view.add_item(button)
        view.set_edit_selection([button['id']])
        self.picker_changed()
        view.update_states()
        return button

    @report_errors
    def add_buttons_per_control(self, scene_pos=None, controls=None, size=16.0):
        """ One button per control: placed on the control when the view has a capture camera, else in a row. """
        view = self.current_view()
        controls = self.selected_controls() if controls is None else controls
        if not controls:
            self.picker_window.set_status('Select controls first')
            return []
        existing = {ctrl for button in view.data['buttons'] for ctrl in button['controls']}
        controls = [ctrl for ctrl in controls if ctrl not in existing] or controls
        namespace = self.rig['namespace']
        camera = view.data.get('camera')
        if camera:
            positions = capture.place_controls(camera, [namespace + ctrl for ctrl in controls], button_size=size,
                                               mirror_name=pose.mirror_name)
            positions = {ctrl[len(namespace):]: value for ctrl, value in positions.items()}
        else:
            x, y = self._new_position(view, scene_pos)
            positions = {ctrl: (x + index * (size + 4.0), y) for index, ctrl in enumerate(controls)}
        self.push_undo()
        ids = []
        for ctrl in controls:
            x, y = positions[ctrl]
            button = data.new_button(x=x, y=y, w=size, h=size, controls=[ctrl], shape='round',
                                     color=data.control_color(namespace + ctrl) or data.BUTTON_DEFAULTS['color'])
            view.add_item(button)
            ids.append(button['id'])
        view.set_edit_selection(ids)
        view.update_states()
        self.picker_changed()
        self.picker_window.set_status('Added {} button{}'.format(len(ids), '' if len(ids) == 1 else 's'))
        return ids

    @report_errors
    def assign_selection(self, replace=True):
        view = self.current_view()
        buttons = view.selected_buttons() if view else []
        controls = self.selected_controls()
        if not buttons:
            return
        self.push_undo()
        for button in buttons:
            if replace:
                button['controls'] = list(controls)
            else:
                button['controls'] += [ctrl for ctrl in controls if ctrl not in button['controls']]
        self.buttons_edited()
        self.properties.refresh_controls()

    def set_buttons_value(self, key, value):
        view = self.current_view()
        buttons = view.selected_buttons() if view else []
        if not buttons:
            return
        self.push_undo()
        for button in buttons:
            button[key] = value
        self.properties.buttons = buttons
        self.buttons_edited()

    def set_size(self, width, height):
        view = self.current_view()
        buttons = view.selected_buttons()
        if not buttons:
            return
        self.push_undo()
        for button in buttons:
            # resized around their center
            button['x'] += (button['w'] - width) * 0.5
            button['y'] += (button['h'] - height) * 0.5
            button['w'], button['h'] = float(width), float(height)
        self.properties.buttons = buttons
        self.buttons_edited()

    def same_size(self):
        buttons = self.current_view().selected_buttons()
        if len(buttons) > 1:
            self.set_size(buttons[0]['w'], buttons[0]['h'])

    def pick_color(self):
        buttons = self.current_view().selected_buttons()
        if not buttons:
            return
        color = QtWidgets.QColorDialog.getColor(QtGui.QColor(buttons[0]['color']), self, 'Button Color')
        if color.isValid():
            self.set_buttons_value('color', color.name())

    def color_from_controls(self):
        buttons = self.current_view().selected_buttons()
        self.push_undo()
        for button in buttons:
            for ctrl in self.resolve(button['controls']):
                color = data.control_color(ctrl)
                if color:
                    button['color'] = color
                    break
        self.properties.buttons = buttons
        self.buttons_edited()

    def move_buttons(self, dx, dy):
        view = self.current_view()
        self.push_undo()
        for button in view.selected_buttons():
            button['x'] += dx
            button['y'] += dy
            view.button_items[button['id']].sync()
        self.picker_changed()

    @report_errors
    def delete_buttons(self):
        view = self.current_view()
        ids = set(view.edit_selected)
        if not ids:
            return
        self.push_undo()
        view.data['buttons'][:] = [button for button in view.data['buttons'] if button['id'] not in ids]
        view.edit_selected = []
        view.rebuild()
        self.edit_selection_changed()
        self.picker_changed()

    @report_errors
    def duplicate_buttons(self, offset=12.0):
        view = self.current_view()
        buttons = view.selected_buttons()
        if not buttons:
            return
        self.push_undo()
        ids = []
        for button in buttons:
            copy_button = data.new_button(**{key: value for key, value in button.items() if key != 'id'})
            copy_button['x'] += offset
            copy_button['y'] += offset
            view.add_item(copy_button)
            ids.append(copy_button['id'])
        view.set_edit_selection(ids)
        view.update_states()
        self.picker_changed()

    def mirror_axis(self, view):
        """ Canvas x of the character middle: the global control projected by the capture camera, else the
        canvas middle. """
        camera = view.data.get('camera')
        global_ctrl = self.rig['global']
        if camera and cmds.objExists(global_ctrl):
            return capture.project(camera, capture.control_position(global_ctrl))[0]
        return view.data['size'][0] * 0.5

    @report_errors
    def mirror_buttons(self):
        """ Mirrored copies of the selected buttons (controls renamed to the other side), centers skipped. """
        view = self.current_view()
        buttons = [button for button in view.selected_buttons()
                   if [pose.mirror_name(ctrl) for ctrl in button['controls']] != button['controls']]
        if not buttons:
            self.picker_window.set_status('Nothing to mirror (center buttons)')
            return
        mirrored = data.mirror_buttons(buttons, self.mirror_axis(view), pose.mirror_name)
        self.push_undo()
        # a mirrored button replaces a button already there with the same controls
        targets = {tuple(sorted(button['controls'])) for button in mirrored}
        view.data['buttons'][:] = [button for button in view.data['buttons']
                                   if tuple(sorted(button['controls'])) not in targets]
        namespace = self.rig['namespace']
        for button, source in zip(mirrored, buttons):
            if button['controls'] and source['color'] == data.control_color(namespace + source['controls'][0]):
                button['color'] = data.control_color(namespace + button['controls'][0]) or button['color']
            view.data['buttons'].append(button)
        view.rebuild()
        view.set_edit_selection([button['id'] for button in mirrored])
        self.picker_changed()

    def align(self, mode):
        view = self.current_view()
        buttons = view.selected_buttons()
        if len(buttons) < 2:
            return
        self.push_undo()
        if mode == 'left':
            value = min(b['x'] for b in buttons)
            for b in buttons:
                b['x'] = value
        elif mode == 'right':
            value = max(b['x'] + b['w'] for b in buttons)
            for b in buttons:
                b['x'] = value - b['w']
        elif mode == 'top':
            value = min(b['y'] for b in buttons)
            for b in buttons:
                b['y'] = value
        elif mode == 'bottom':
            value = max(b['y'] + b['h'] for b in buttons)
            for b in buttons:
                b['y'] = value - b['h']
        elif mode == 'hcenter':
            value = sum(b['x'] + b['w'] * 0.5 for b in buttons) / len(buttons)
            for b in buttons:
                b['x'] = value - b['w'] * 0.5
        elif mode == 'vcenter':
            value = sum(b['y'] + b['h'] * 0.5 for b in buttons) / len(buttons)
            for b in buttons:
                b['y'] = value - b['h'] * 0.5
        elif mode in ('hdistribute', 'vdistribute'):
            key, size = ('x', 'w') if mode == 'hdistribute' else ('y', 'h')
            ordered = sorted(buttons, key=lambda b: b[key] + b[size] * 0.5)
            start = ordered[0][key] + ordered[0][size] * 0.5
            end = ordered[-1][key] + ordered[-1][size] * 0.5
            for index, b in enumerate(ordered):
                b[key] = start + (end - start) * index / (len(ordered) - 1) - b[size] * 0.5
        for button in buttons:
            view.button_items[button['id']].sync()
        self.picker_changed()

    def reorder(self, front):
        view = self.current_view()
        ids = set(view.edit_selected)
        self.push_undo()
        moved = [button for button in view.data['buttons'] if button['id'] in ids]
        others = [button for button in view.data['buttons'] if button['id'] not in ids]
        view.data['buttons'][:] = others + moved if front else moved + others
        view.rebuild()
        self.picker_changed()

    # -------------------------------------------------------------- views and backgrounds

    @report_errors
    def add_view(self):
        name, ok = QtWidgets.QInputDialog.getText(self, 'Add View', 'View name:',
                                                  text=data.unique_view_name(self.picker, 'Face'))
        if not ok or not name.strip():
            return
        self.push_undo()
        self.picker['views'].append(data.new_view(data.unique_view_name(self.picker, name.strip())))
        self.rebuild_views(len(self.picker['views']) - 1)
        self.picker_changed()

    @report_errors
    def rename_view(self, index=None):
        if not self.edit_mode or self.picker is None:
            return
        index = self.view_tabs.currentIndex() if index is None or index < 0 else index
        view = self.picker['views'][index]
        name, ok = QtWidgets.QInputDialog.getText(self, 'Rename View', 'View name:', text=view['name'])
        if not ok or not name.strip() or name.strip() == view['name']:
            return
        name = data.unique_view_name(self.picker, name.strip())
        self.push_undo()
        for other in self.picker['views']:
            for button in other['buttons']:
                if button.get('target') == view['name']:
                    button['target'] = name
        view['name'] = name
        self.view_tabs.setTabText(index, name)
        self.picker_changed()

    @report_errors
    def delete_view(self):
        if len(self.picker['views']) < 2:
            self.picker_window.set_status('A picker needs one view')
            return
        index = self.view_tabs.currentIndex()
        name = self.picker['views'][index]['name']
        if QtWidgets.QMessageBox.question(self, WINDOW_TITLE, 'Delete the view "{}"?'.format(name)) \
                != QtWidgets.QMessageBox.Yes:
            return
        self.push_undo()
        del self.picker['views'][index]
        self.rebuild_views(max(0, index - 1))
        self.picker_changed()

    @report_errors
    def load_background(self):
        view = self.current_view()
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, 'Background Image', _option(LAST_DIR_OPTION, data.library_paths()[0]),
            'Images (*.png *.jpg *.jpeg *.bmp *.tga *.tif *.tiff)')
        if not path:
            return
        cmds.optionVar(stringValue=(LAST_DIR_OPTION, os.path.dirname(path)))
        picker_path = self.ensure_path()
        if picker_path:
            # stored next to the picker so the picker folder is all that has to be shared
            target = os.path.join(os.path.dirname(picker_path), os.path.basename(path))
            if os.path.normcase(os.path.abspath(path)) != os.path.normcase(os.path.abspath(target)):
                shutil.copy2(path, target)
            path = target
        self.set_background(view, path, camera=None)

    def set_background(self, view, path, camera=None, fit=True):
        """ Sets the view background image, the canvas takes the image size when fit is True. """
        self.push_undo()
        image = QtGui.QImage(path)
        if image.isNull():
            raise RuntimeError('Could not read the image {}'.format(path))
        view.data['background'] = data.relative_background(path, self.path)
        view.data['camera'] = camera
        if fit:
            view.data['size'] = [image.width(), image.height()]
        view.load_background()
        view.frame_all()
        self.picker_changed()

    @report_errors
    def clear_background(self):
        view = self.current_view()
        self.push_undo()
        view.data['background'] = ''
        view.data['camera'] = None
        view.load_background()
        self.picker_changed()

    @report_errors
    def set_canvas_size(self):
        view = self.current_view()
        width, ok = QtWidgets.QInputDialog.getInt(self, 'Canvas Size', 'Width:', view.data['size'][0], 50, 8192)
        if not ok:
            return
        height, ok = QtWidgets.QInputDialog.getInt(self, 'Canvas Size', 'Height:', view.data['size'][1], 50, 8192)
        if not ok:
            return
        self.push_undo()
        view.data['size'] = [width, height]
        view.load_background()
        view.frame_all()
        self.picker_changed()

    @report_errors
    def capture_background(self):
        view = self.current_view()
        dialog = CaptureDialog(self, size=view.data['size'])
        if not _exec(dialog):
            return
        options = dialog.values()
        picker_path = self.ensure_path()
        if not picker_path:
            return
        if options['frame'] == 0:
            nodes = cmds.ls(selection=True, long=True)
            if not nodes:
                raise RuntimeError('Select what to frame (eg. the character meshes) first.')
        elif options['frame'] == 1:
            nodes = [self.rig['top']]
        else:
            nodes = [cmds.listRelatives(mesh, parent=True, fullPath=True)[0]
                     for mesh in cmds.ls(type='mesh', long=True, noIntermediate=True) or []
                     if cmds.getAttr(mesh + '.visibility')]
        name = '{}_{}.png'.format(view.data['name'].replace(' ', '_').lower(), options['view'])
        path = os.path.join(os.path.dirname(picker_path), name)
        selection = cmds.ls(selection=True)
        cmds.select(clear=True)
        try:
            camera = capture.capture(path, nodes, view=options['view'], size=options['size'],
                                     padding=options['padding'], show_controls=options['show_controls'])
        finally:
            if selection:
                cmds.select(selection, replace=True)
        # the image may be cached by Qt under the same name
        QtGui.QPixmapCache.clear()
        self.set_background(view, path, camera=camera)
        if options['place']:
            self.place_from_camera(in_frame_only=True)

    @report_errors
    def place_from_camera(self, in_frame_only=False, selected_only=False):
        """ Buttons for the rig controls (or the selected ones) at their projected positions. """
        view = self.current_view()
        camera = view.data.get('camera')
        if not camera:
            raise RuntimeError('This view has no capture camera, capture a background from the viewport first.')
        controls = self.selected_controls() if selected_only else data.rig_controls(self.rig)
        namespace = self.rig['namespace']
        if in_frame_only:
            width, height = camera['size']
            inside = []
            for ctrl in controls:
                x, y = capture.project(camera, capture.control_position(namespace + ctrl))
                if 0 <= x <= width and 0 <= y <= height:
                    inside.append(ctrl)
            controls = inside
        size = max(8.0, round(camera['size'][0] / 40.0))
        return self.add_buttons_per_control(controls=controls, size=size)


# ------------------------------------------------------------------ window

class PickerWindow(MayaQWidgetDockableMixin, QtWidgets.QWidget):
    OBJECT_NAME = 'rigPickerUI'

    def __init__(self, parent=None):
        super(PickerWindow, self).__init__(parent=parent)
        self.setObjectName(self.OBJECT_NAME)
        self.setWindowTitle(WINDOW_TITLE)
        self.setStyleSheet(STYLESHEET)
        self.edit_mode = False
        self.script_jobs = []
        self.tabs = []
        self._selection_pending = False

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        top = QtWidgets.QHBoxLayout()
        self.refresh_button = QtWidgets.QToolButton()
        self.refresh_button.setText('Refresh')
        self.refresh_button.setToolTip('Find the rigs of the scene again')
        self.edit_button = QtWidgets.QToolButton()
        self.edit_button.setText('Edit')
        self.edit_button.setCheckable(True)
        self.edit_button.setToolTip('Edit the picker: add, move and resize buttons, backgrounds, views')
        self.file_button = QtWidgets.QToolButton()
        self.file_button.setText('File')
        self.file_button.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        file_menu = QtWidgets.QMenu(self.file_button)
        file_menu.addAction('Save', lambda: self._tab_call('save'))
        file_menu.addAction('Save As...', lambda: self._tab_call('save', True))
        file_menu.addAction('Load Picker...', lambda: self._tab_call('load_picker_dialog'))
        file_menu.addAction('Reload From Disk', lambda: self._tab_call('load_from_library'))
        file_menu.addSeparator()
        file_menu.addAction('Open Picker Folder', self.open_folder)
        self.file_button.setMenu(file_menu)
        self.search_edit = QtWidgets.QLineEdit()
        self.search_edit.setPlaceholderText('Highlight controls...')
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setMaximumWidth(180)
        top.addWidget(self.refresh_button)
        top.addWidget(self.file_button)
        top.addWidget(self.edit_button)
        top.addStretch(1)
        top.addWidget(self.search_edit)
        layout.addLayout(top)

        # edit toolbar
        self.edit_bar = QtWidgets.QWidget()
        bar = QtWidgets.QHBoxLayout(self.edit_bar)
        bar.setContentsMargins(0, 0, 0, 0)
        self.add_tool = self._menu_tool('Add', [
            ('Button (Maya Selection)', lambda: self._tab_call('add_button')),
            ('Button per Selected Control', lambda: self._tab_call('add_buttons_per_control')),
            ('Buttons from Capture: Selected Controls', lambda: self._tab_call('place_from_camera', False, True)),
            ('Buttons from Capture: All Controls in Frame', lambda: self._tab_call('place_from_camera', True)),
            None,
            ('Label', lambda: self._tab_call('add_button', None, True)),
            ('View Button', lambda: self._tab_call('add_button', None, False, 'view')),
            ('Script Button', lambda: self._tab_call('add_button', None, False, 'script'))])
        self.background_tool = self._menu_tool('Background', [
            ('Capture Viewport...', lambda: self._tab_call('capture_background')),
            ('Load Image...', lambda: self._tab_call('load_background')),
            ('Clear', lambda: self._tab_call('clear_background')),
            None,
            ('Canvas Size...', lambda: self._tab_call('set_canvas_size'))])
        self.view_tool = self._menu_tool('View', [
            ('Add View...', lambda: self._tab_call('add_view')),
            ('Rename View...', lambda: self._tab_call('rename_view')),
            ('Delete View', lambda: self._tab_call('delete_view'))])
        self.mirror_tool = QtWidgets.QToolButton()
        self.mirror_tool.setText('Mirror')
        self.mirror_tool.setToolTip('Mirrored copies of the selected buttons, controls renamed to the other side')
        self.mirror_tool.clicked.connect(lambda: self._tab_call('mirror_buttons'))
        self.undo_tool = QtWidgets.QToolButton()
        self.undo_tool.setText('Undo')
        self.undo_tool.clicked.connect(lambda: self._tab_call('undo'))
        self.redo_tool = QtWidgets.QToolButton()
        self.redo_tool.setText('Redo')
        self.redo_tool.clicked.connect(lambda: self._tab_call('redo'))
        self.snap_check = QtWidgets.QCheckBox('Snap')
        self.snap_check.setChecked(bool(_option(SNAP_OPTION, 1)))
        self.snap_check.toggled.connect(lambda value: cmds.optionVar(intValue=(SNAP_OPTION, int(value))))
        for widget in (self.add_tool, self.background_tool, self.view_tool, self.mirror_tool, self.undo_tool,
                       self.redo_tool, self.snap_check):
            bar.addWidget(widget)
        bar.addStretch(1)
        layout.addWidget(self.edit_bar)

        self.rig_tabs = QtWidgets.QTabWidget()
        self.rig_tabs.currentChanged.connect(lambda _: self.update_selection())
        layout.addWidget(self.rig_tabs, 1)

        self.no_rig_label = QtWidgets.QLabel('No rig in the scene (rigs are found from their global_ctrl).')
        self.no_rig_label.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(self.no_rig_label, 1)

        self.status_label = QtWidgets.QLabel()
        self.status_label.setStyleSheet('color: #888888;')
        layout.addWidget(self.status_label)

        self.refresh_button.clicked.connect(self.refresh)
        self.edit_button.toggled.connect(self.set_edit_mode)
        self.search_edit.textChanged.connect(self.search)
        self.set_edit_mode(False)
        self.refresh()

    def _menu_tool(self, text, actions):
        tool = QtWidgets.QToolButton()
        tool.setText(text + ' ')
        tool.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        menu = QtWidgets.QMenu(tool)
        for entry in actions:
            if entry is None:
                menu.addSeparator()
            else:
                menu.addAction(entry[0], entry[1])
        tool.setMenu(menu)
        return tool

    def _tab_call(self, method, *args):
        tab = self.current_tab()
        if tab is None:
            return None
        if tab.picker is None and method not in ('load_picker_dialog', 'load_from_library'):
            self.set_status('Create or load a picker first')
            return None
        return getattr(tab, method)(*args)

    # -------------------------------------------------------------- state

    def current_tab(self):
        return self.rig_tabs.currentWidget()

    def snap_enabled(self):
        return self.snap_check.isChecked()

    def key_ikfk(self):
        return bool(_option(KEY_IKFK_OPTION, 1))

    def set_key_ikfk(self, value):
        cmds.optionVar(intValue=(KEY_IKFK_OPTION, int(value)))

    def set_status(self, text):
        self.status_label.setText(text)

    def set_edit_mode(self, enabled):
        self.edit_mode = bool(enabled)
        self.edit_button.blockSignals(True)
        self.edit_button.setChecked(self.edit_mode)
        self.edit_button.blockSignals(False)
        self.edit_bar.setVisible(self.edit_mode)
        for tab in self.tabs:
            tab.update_edit_mode()
        self.set_status('Edit mode: right click for button commands, drag corners to resize'
                        if self.edit_mode else '')

    def update_tab_title(self, tab):
        index = self.rig_tabs.indexOf(tab)
        if index >= 0:
            self.rig_tabs.setTabText(index, data.rig_label(tab.rig) + (' *' if tab.dirty else ''))
            self.rig_tabs.setTabToolTip(index, '{}\n{}'.format(tab.rig['top'], tab.path or 'unsaved picker'))

    # -------------------------------------------------------------- rigs

    def refresh(self):
        """ Tabs for the scene rigs: kept for rigs still there (unsaved edits too), added, removed. """
        pose.clear_cache()
        rigs = data.find_rigs()
        keys = [rig['top'] for rig in rigs]
        current = self.current_tab()
        current_key = current.rig['top'] if current is not None else None
        for tab in list(self.tabs):
            if tab.rig['top'] not in keys or not cmds.objExists(tab.rig['global']):
                tab.maybe_save()
                self.rig_tabs.removeTab(self.rig_tabs.indexOf(tab))
                self.tabs.remove(tab)
                tab.deleteLater()
        existing = {tab.rig['top']: tab for tab in self.tabs}
        for rig in rigs:
            if rig['top'] in existing:
                existing[rig['top']].rig = rig
                continue
            tab = RigTab(self, rig)
            self.tabs.append(tab)
            self.rig_tabs.addTab(tab, data.rig_label(rig))
            self.update_tab_title(tab)
        # tabs in scene order
        for index, rig in enumerate(rigs):
            tab = next(tab for tab in self.tabs if tab.rig['top'] == rig['top'])
            self.rig_tabs.tabBar().moveTab(self.rig_tabs.indexOf(tab), index)
        if current_key in keys:
            self.rig_tabs.setCurrentWidget(next(tab for tab in self.tabs if tab.rig['top'] == current_key))
        self.rig_tabs.setVisible(bool(rigs))
        self.no_rig_label.setVisible(not rigs)
        self.update_selection()

    def update_selection(self):
        tab = self.current_tab()
        if tab is not None:
            tab.update_selection()

    def selection_changed(self):
        # several selection events in a row (eg. select then add) update once
        if not self._selection_pending:
            self._selection_pending = True
            QtCore.QTimer.singleShot(0, self._apply_selection)

    def _apply_selection(self):
        self._selection_pending = False
        if is_valid(self):
            self.update_selection()

    def search(self, text):
        """ Highlights (edit selects) the buttons whose controls contain text. """
        tab = self.current_tab()
        view = tab.current_view() if tab else None
        if view is None:
            return
        text = text.strip().lower()
        ids = [item.id for item in view.button_items.values()
               if text and any(text in ctrl.lower() for ctrl in item.button['controls'])] if text else []
        for item in view.button_items.values():
            item.setOpacity(1.0 if not text or item.id in ids else 0.25)

    def open_folder(self):
        tab = self.current_tab()
        folder = os.path.dirname(tab.path) if tab is not None and tab.path else data.library_paths()[0]
        if not os.path.isdir(folder):
            os.makedirs(folder)
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(folder))

    # -------------------------------------------------------------- script jobs

    def create_script_jobs(self, parent=None):
        self.kill_script_jobs()
        flags = {'parent': parent} if parent else {}
        self.script_jobs = [
            cmds.scriptJob(event=['SelectionChanged', self._job(self.selection_changed)], **flags),
            cmds.scriptJob(event=['SceneOpened', self._job(self.refresh)], **flags),
            cmds.scriptJob(event=['NewSceneOpened', self._job(self.refresh)], **flags),
            cmds.scriptJob(event=['Undo', self._job(self.selection_changed)], **flags),
            cmds.scriptJob(event=['Redo', self._job(self.selection_changed)], **flags),
        ]

    def _job(self, method):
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
        for tab in self.tabs:
            tab.maybe_save()
        self.kill_script_jobs()

    def closeEvent(self, event):
        for tab in self.tabs:
            if not tab.maybe_save():
                event.ignore()
                return
        self.kill_script_jobs()
        super(PickerWindow, self).closeEvent(event)


def kill_stray_script_jobs():
    for job in cmds.scriptJob(listJobs=True) or []:
        if 'PickerWindow' in job:
            try:
                cmds.scriptJob(kill=int(job.split(':', 1)[0]), force=True)
            except (ValueError, RuntimeError):
                pass


def show():
    """ Shows the rig picker (one instance, dockable). """
    workspace_control = PickerWindow.OBJECT_NAME + 'WorkspaceControl'
    if cmds.workspaceControl(workspace_control, query=True, exists=True):
        cmds.deleteUI(workspace_control)
    kill_stray_script_jobs()
    window = PickerWindow()
    window.show(dockable=True, floating=True, width=520, height=720, retain=False)
    window.create_script_jobs(parent=workspace_control)
    return window
