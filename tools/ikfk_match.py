from PySide2 import QtCore
from PySide2 import QtGui
from PySide2 import QtWidgets
from shiboken2 import wrapInstance

import maya.OpenMaya as om
import maya.api.OpenMaya as om2
import maya.OpenMayaUI as omui
import maya.cmds as cmds

from rigging.utils.math import get_matrix, set_matrix, get_align_matrix, get_polevector_position_vector, get_translation_matrix
from rigging.utils.attribute import set_attribute_dict, get_attribute_dict, add_string_attribute
from rigging.utils.name import get_namespace

from functools import wraps



def undo(func):
    """ Puts the wrapped `func` into a single Maya Undo action, then 
        undoes it when the function enters the finally: block """
    @wraps(func)
    def _undofunc(*args, **kwargs):
        try:
            # start an undo chunk
            cmds.undoInfo(ock=True)
            return func(*args, **kwargs)
        finally:
            # after calling the func, end the undo chunk and undo
            cmds.undoInfo(cck=True)

    return _undofunc


def maya_main_window():
    """
    Return the Maya main window widget as a Python object
    """
    main_window_ptr = omui.MQtUtil.mainWindow()
    if main_window_ptr is None:
        return None
    return wrapInstance(int(main_window_ptr), QtWidgets.QWidget)


class IKFKMatchUI(QtWidgets.QDialog):

    def __init__(self, parent=None):
        super(IKFKMatchUI, self).__init__(parent or maya_main_window())

        self.setWindowTitle("IK/FK Match Tool")
        self.setMinimumSize(270, 80)
        self.setWindowFlags(QtCore.Qt.WindowType.Window)
        
        self.key_controls = True
        
        self.create_widgets()
        self.create_layout()
        self.create_connections()

    def create_widgets(self):
        self.ikfkmatch_btn = QtWidgets.QPushButton()
        self.ikfkmatch_btn.setText('IK<>FK')
        self.ikfkmatch_btn.setIconSize(QtCore.QSize(50, 50))
        self.ikfkmatch_btn.setToolTip("Select A Control eg.: foot_ik_l_ctrl, lowerarm_l_fk_ctrl")
        
        self.key_controls_check = QtWidgets.QCheckBox("Key Controls")
        self.key_controls_check.setToolTip("If unchecked will simply match without keying controls")
        self.key_controls_check.setCheckState(QtCore.Qt.Checked)

    def create_layout(self):
        main_layout = QtWidgets.QHBoxLayout(self)
        main_layout.addWidget(self.ikfkmatch_btn)
        main_layout.addWidget(self.key_controls_check)
        main_layout.addStretch(1)

    def create_connections(self):
        self.ikfkmatch_btn.clicked.connect(self.ik_fk_match)
        self.key_controls_check.stateChanged.connect(self.set_key_controls)
    
    def set_key_controls(self):
        if self.key_controls_check.checkState() == QtCore.Qt.Checked:
            self.key_controls = True
        
        else:
            self.key_controls = False
    
    def ik_fk_match(self):
        selection = cmds.ls(selection=True)
        if not selection:
            cmds.warning('Select a control, eg.: foot_ik_l_ctrl, lowerarm_l_fk_ctrl')
            return
        switch(selection[0], key_controls=self.key_controls)
        cmds.select(clear=True)


def _transform_channels(ctrl):
    """ Keyable unlocked translate/rotate/scale channels of ctrl. """
    return [attr for attr in ('tx', 'ty', 'tz', 'rx', 'ry', 'rz', 'sx', 'sy', 'sz')
            if cmds.getAttr('{}.{}'.format(ctrl, attr), settable=True)
            and cmds.getAttr('{}.{}'.format(ctrl, attr), keyable=True)]


def _key(ctrl, time=None):
    """ Keys the unlocked translate/rotate/scale channels of ctrl (at the current time if time is None). """
    channels = _transform_channels(ctrl)
    if channels:
        if time is None:
            cmds.setKeyframe(ctrl, attribute=channels)
        else:
            cmds.setKeyframe(ctrl, attribute=channels, time=time)


def _parent_space(ctrl):
    """ offsetParentMatrix * parentMatrix of ctrl: its world matrix is its local matrix times this one. """
    offset = om2.MMatrix(cmds.getAttr(ctrl + '.offsetParentMatrix'))
    return offset * om2.MMatrix(cmds.getAttr(ctrl + '.parentMatrix[0]'))


def set_world_matrix(ctrl, matrix):
    """ Moves ctrl to a world matrix through its unlocked translate/rotate channels only.

    Works under mirrored (negatively scaled) parents and scaled rigs, keeps the euler rotation closest to the
    current one and ignores the matrix scale.

    Args:
        ctrl (str): Control.
        matrix (om2.MMatrix): World matrix.
    """
    parent = _parent_space(ctrl)
    rotate = ['r' + axis for axis in 'xyz' if cmds.getAttr('{}.r{}'.format(ctrl, axis), settable=True)]
    if rotate:
        order = cmds.getAttr(ctrl + '.rotateOrder')
        current = om2.MEulerRotation([om2.MAngle(value, om2.MAngle.kDegrees).asRadians()
                                      for value in cmds.getAttr(ctrl + '.rotate')[0]], order)
        euler = om2.MTransformationMatrix(matrix * parent.inverse()).rotation(asQuaternion=True).asEulerRotation()
        euler = euler.reorder(order).closestSolution(current)
        for attr, value in zip(('rx', 'ry', 'rz'), (euler.x, euler.y, euler.z)):
            if attr in rotate:
                cmds.setAttr('{}.{}'.format(ctrl, attr), om2.MAngle(value).asDegrees())

    # translate from the remaining world offset (exact with rotate pivots)
    world = om2.MMatrix(cmds.getAttr(ctrl + '.worldMatrix[0]'))
    delta = (om2.MVector(matrix[12], matrix[13], matrix[14]) - om2.MVector(world[12], world[13], world[14])) * parent.inverse()
    for axis, value in zip('xyz', (delta.x, delta.y, delta.z)):
        plug = '{}.t{}'.format(ctrl, axis)
        if cmds.getAttr(plug, settable=True):
            cmds.setAttr(plug, cmds.getAttr(plug) + value)


def reset(ctrl):
    """ Sets the unlocked translate/rotate channels of ctrl to 0. """
    for attr in _transform_channels(ctrl):
        if attr[0] in 'tr':
            cmds.setAttr('{}.{}'.format(ctrl, attr), 0.0)


def _entry_matrix(ctrl, entry, ns):
    """ World matrix a rig builder entry (see rigging.utils.ikfk_switch) gives ctrl, None to reset it. """
    if entry.get('reset'):
        return None
    if 'pole' in entry:
        positions = [om2.MVector(cmds.xform(ns + node, query=True, translation=True, worldSpace=True)) for node in entry['pole']]
        line = positions[2] - positions[0]
        bend = positions[1] - positions[0]
        if line.length() > 1e-6:
            bend -= line.normal() * (bend * line.normal())
        if bend.length() > 1e-3 * max(line.length(), 1.0):
            position = positions[1] + bend.normal() * entry['distance']
            matrix = om2.MMatrix(cmds.getAttr(ctrl + '.worldMatrix[0]'))
            matrix[12], matrix[13], matrix[14] = position.x, position.y, position.z
            return matrix
    # (straight limb pole vector: keeps its rest offset from the middle node)
    return om2.MMatrix(entry['offset']) * om2.MMatrix(cmds.getAttr(ns + entry['match'] + '.worldMatrix[0]'))


def _legacy_entry(ctrl, ctrl_list, ns):
    """ Applies a [position node, orient node, (aim axes), (up axes)] or a pole vector [start, middle, end] entry. """
    # if pv control set its position
    if len(ctrl_list) == 3:
        pv_pos = get_polevector_position_vector(
                                            [
                                        get_matrix(ns + ctrl_list[0]),
                                        get_matrix(ns + ctrl_list[1]),
                                        get_matrix(ns + ctrl_list[2])
                                    ],

                                    pv_distance=40.0
        )

        pos_mtx = get_translation_matrix([pv_pos.x, pv_pos.y, pv_pos.z])
        set_matrix(ctrl, pos_mtx)

    else:
        # first setting position then aligning control to target
        pos_obj = ns + ctrl_list[0]
        ori_obj = ns + ctrl_list[1]
        source_aim = ctrl_list[2][0]
        target_aim = ctrl_list[2][1]
        source_up = ctrl_list[3][0]
        target_up = ctrl_list[3][1]

        set_matrix(ctrl, get_matrix(pos_obj))

        rot_mtx = get_align_matrix(
                            get_matrix(ori_obj),
                            get_matrix(ctrl),
                            source_aim=source_aim,
                            source_up=source_up,
                            target_aim=target_aim,
                            target_up=target_up)

        set_matrix(ctrl, rot_mtx)


@undo
def switch(selected_ctrl, key_controls=True):
    """ Switches the IK/FK mode of the limb of selected_ctrl, matching the controls of the new mode to the
    current pose.

    The controls carry a 'switcher' attribute: {switch attribute: {'IK': {control: entry}, 'FK': {...}}}. Entries
    are lists ([position node, orient node, (aim axes), (up axes)] or a pole vector [start, middle, end] chain)
    or rig builder dictionaries (see rigging.utils.ikfk_switch).

    Args:
        selected_ctrl (str): Control with the 'switcher' attribute, namespace included.
        key_controls (bool): Keys the switch and the controls, the previous mode ones a frame before.

    Returns:
        str | None: The new mode ('IK' or 'FK'), None if selected_ctrl has no 'switcher' attribute.
    """
    ns, base_name = get_namespace(selected_ctrl)

    # check if selected control has switcher
    if not cmds.attributeQuery('switcher', node=selected_ctrl, exists=True):
        cmds.warning('{} has no IK/FK switch data.'.format(selected_ctrl))
        return None

    # get dictionary describing matching
    switcher_dict = get_attribute_dict(selected_ctrl, 'switcher')

    # calculating switch setting
    switch_attr = next(iter(switcher_dict))
    switch_status = cmds.getAttr(ns + switch_attr)
    switch_set = not switch_status

    # if switch is set to False we need to match IK if is set to True we need to match FK
    mode = 'IK'
    not_mode = 'FK'
    if switch_status:
        mode = 'FK'
        not_mode = 'IK'

    # get current frame
    cf = cmds.currentTime(query=True)

    # rig builder entries targets read from the current pose, some drivers follow the switch (eg. a hand placed
    # at the blended limb end)
    entries = switcher_dict[switch_attr][mode]
    targets = {ctrl: _entry_matrix(ns + ctrl, entry, ns) for ctrl, entry in entries.items() if isinstance(entry, dict)}

    # switching mode
    if key_controls:
        cmds.setKeyframe(ns + switch_attr, t=cf - 1)
    cmds.setAttr(ns + switch_attr, switch_set)

    if key_controls:
        cmds.setKeyframe(ns + switch_attr)

    # setting matching positions and orientations
    for ctrl, entry in entries.items():
        if ctrl in targets:
            if targets[ctrl] is None:
                reset(ns + ctrl)
            else:
                set_world_matrix(ns + ctrl, targets[ctrl])
        else:
            _legacy_entry(ns + ctrl, entry, ns)
        ctrl = ns + ctrl

        # key current active mode controls
        if key_controls:
            _key(ctrl)

    # setting a key on previous mode controls 1 frame before current one
    if key_controls:
        for ctrl in switcher_dict[switch_attr][not_mode]:
            _key(ns + ctrl, time=cf - 1)

    return mode


ikfkmatch_ui = None


def run():
    global ikfkmatch_ui
    if ikfkmatch_ui is not None:
        try:
            ikfkmatch_ui.close()
            ikfkmatch_ui.deleteLater()
        except RuntimeError:
            # Qt object already deleted (eg. window closed by the user)
            pass

    ikfkmatch_ui = IKFKMatchUI()
    ikfkmatch_ui.show()
    
    return ikfkmatch_ui