import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.guides.guide import chain
from rigging.modules.limb.limb import Limb

from rigging.parts.base import Base
from rigging.parts.control import Control, ControlChain
from rigging.parts.ikfk import IKFK

from rigging.utils import math
from rigging.utils.attribute import add_switch, add_attribute
from rigging.utils.common import create_node
from rigging.utils.connect import matrix_constraint
from rigging.utils.name import Name, create_chain_names



class Wing(Limb):
    """IK/FK wing module: Limb arm (shoulder, elbow, wrist) plus hand segment and feather/finger rows.

    The arm uses the Limb setup. The hand segment (wrist to wing tip) gets an FK and an IK
    control blended on the same IKFK attribute; the IK hand control drives the arm IK handle.

    Rows group feathers (bird wing: primaries, secondaries, tertials) or digits (membrane wing:
    fingers, web). A row item is either a single matrix (feather: one tweak control) or a chain
    of matrices (finger: FK controls on all but the last matrix, which becomes the end node).
    Each item follows the closest wing bone of the blended chain. Every row has master controls
    (first, last and evenly spread in between); every item root blends the offsets of its two
    closest masters by its position in the row, then has its own controls on top.

    outputs() lists the feather/finger items too (eg. 'primaries 01', 'fingers 01 01', 'fingers 01 end'),
    so their joints can be bound.

    Outputs: self.output_joints (blended shoulder, elbow, wrist, tip),
    self.feather_outputs ({row: [[item transforms root to end]]}),
    self.feather_ctrls ({row: [item root controls]}) and self.feather_masters ({row: [controls]}).

    Args:
        name (str): Module name.
        fk_names (list[str]): Names of the 3 bones (shoulder, elbow, wrist/hand). The hand segment controls
            are named after the module and the hand name (eg. wingHand_l_fk_ctrl), never colliding with a Hand module.
        inputs (dict): 'input_fk' drives the FK chain and IK base, 'polevector' the pole vector
            control, 'ik' the IK hand control.
        spaces (dict): Space names and drivers for the IK hand and first FK control. The pole
            vector also gets a 'hand' space.
        matrices (dict): 'bone01' (shoulder), 'bone02' (elbow), 'bone03' (wrist), optional 'bone04'
            (hand segment end, defaults to a point along the wrist aim axis) and 'feathers':
            {row name: items ordered along the row}, items being a list (auto named) or a dict
            {item name: item}, each item a matrix or a list of matrices.
        parent (str): Module top group parent.
        ikfk (str): IKFK blend attribute (eg. 'global_ctrl.l_wing').
        pv_distance (float): Pole vector control distance from the wing.
        masters_per_row (int | dict{str:int}): Number of master controls per row, or per row name
            (minimum 2 for rows with more than one item).
        feather_size (float): Feather/finger controls size.
        master_size (float): Master controls size.
        hand_size (float): Hand controls size.
        row_blends (dict | None): {row: (driver_a, driver_b)}: the row item roots orientation blends
            between two items of other rows (their final orientation, masters and controls included),
            position still follows their bone. Drivers are (row, item name or index). Each item root
            control gets an 'orientBlend' attribute (0: driver_a, 1: driver_b) defaulting to its row
            position weight, first item closest to driver_a (a single item gets 0.5).
        stretch (bool): If True the IK arm stretches past full extension ('stretch', 'upperLength' and
            'lowerLength' attributes on the IK hand control) and the FK controls get a 'length' attribute.
        pv_aim_rows (list[str] | None): Rows whose master controls aim at the pole vector control in IK
            (eg. a membrane web), rest pose kept. Each master gets an 'aimPoleVector' attribute (0: off, 1: on),
            multiplied by the IKFK blend.
        **kwargs: Passed to Limb.
    """
    # Limb presets (arm/leg) don't apply to wings
    PRESETS = {}
    DEFAULT_PRESET = 'default'

    def __init__(self,
                 name='wing_l',
                 fk_names=['humerus', 'forearm', 'hand'],
                 inputs={'input_fk' : 'clavicle_l_ctrl',
                         'polevector' : 'main_space',
                         'ik' : 'body_ctrl'},
                 spaces={'body' : 'body_ctrl',
                         'global' : 'main_space'},
                 matrices={'bone01' : om.MMatrix(),
                           'bone02' : om.MMatrix(),
                           'bone03' : om.MMatrix(),
                           'bone04' : om.MMatrix(),
                           'feathers' : {}},
                 parent='rig_grp',
                 ikfk='global_ctrl.l_wing',
                 pv_distance=50.0,
                 masters_per_row=3,
                 feather_size=1.0,
                 master_size=2.0,
                 hand_size=6.0,
                 row_blends=None,
                 stretch=False,
                 pv_aim_rows=None,
                 **kwargs):

        self.masters_per_row = masters_per_row
        self.pv_aim_rows = list(pv_aim_rows or [])
        self.row_blends = dict(row_blends or {})
        self.feather_size = feather_size
        self.master_size = master_size
        self.hand_size = hand_size

        self.hand_fk_ctrl = None
        self.hand_ik_ctrl = None
        self.hand_ikfk = None
        self.feathers_group = None
        self.output_joints = []
        self.feather_ctrls = {}
        self.feather_masters = {}
        self.feather_outputs = {}
        self._row_item_names = {}

        super(Wing, self).__init__(name=name,
                                   fk_names=fk_names,
                                   inputs=inputs,
                                   spaces=spaces,
                                   matrices=matrices,
                                   parent=parent,
                                   ikfk=ikfk,
                                   isLeg=False,
                                   pv_distance=pv_distance,
                                   stretch=stretch,
                                   **kwargs)

    @staticmethod
    def _guide_row_layout(layout):
        """ Returns (item count, guides per item) from a guides feathers row layout. """
        if isinstance(layout, (list, tuple)):
            return int(layout[0]), max(1, int(layout[1]))
        return int(layout), 1

    @staticmethod
    def _guide_item_key(row, index):
        return 'feather_{}_{:02d}'.format(row, index)

    def guide_spec(self, feathers=None, **guide_options):
        """ Wing guides: shoulder, elbow, wrist and tip plus the feather/finger rows.

        Args:
            feathers (dict | None): {row name: item count} for single feathers, or
                {row name: [item count, guides per item]} for finger chains (the last guide is the end node).
                Items are spread from the shoulder to the tip, each parented to its closest bone guide.
        """
        specs = super(Wing, self).guide_spec()
        for spec, aim in zip(specs, ['bone02', 'bone03', 'bone04']):
            spec['aim'] = aim
        specs.append({'key': 'bone04', 'position': (85.0, 145.0, 0.0), 'parent': 'bone03',
                      'up': ['bone01', 'bone02', 'bone03'], 'up_fallback': '-z', 'size': 3.0})

        for row_index, (row, layout) in enumerate((feathers or {}).items()):
            count, joints = self._guide_row_layout(layout)
            length = max(8.0, 25.0 - row_index * 6.0)
            for i in range(count):
                x = 20.0 + 65.0 * (i + 0.5) / count
                root = (x, 145.0 - row_index * 0.5, -6.0 - row_index * 4.0)
                bone = 'bone01' if x < 44.0 else 'bone02' if x < 70.0 else 'bone03'
                key = self._guide_item_key(row, i)
                if joints == 1:
                    # single feather aims +x at a helper tip guide
                    specs.append({'key': key, 'position': root, 'parent': bone, 'up': '+y', 'size': 1.0})
                    specs.append({'key': key + '_tip', 'position': (root[0], root[1], root[2] - length),
                                  'parent': key, 'output': False, 'size': 0.5})
                else:
                    keys = ['{}_{:02d}'.format(key, j) for j in range(joints)]
                    positions = [(root[0], root[1], root[2] - length * j / (joints - 1)) for j in range(joints)]
                    specs.extend(chain(keys, positions, parent=bone, up='+y', size=1.0))
        return specs

    def set_matrices(self, matrices):
        # rebuilding the nested feathers matrices from the flat guide keys
        layout = self.guide_options.get('feathers') or {}
        if layout:
            matrices = dict(matrices)
            rows = {}
            for row, row_layout in layout.items():
                count, joints = self._guide_row_layout(row_layout)
                items = []
                for i in range(count):
                    key = self._guide_item_key(row, i)
                    if joints == 1:
                        items.append(matrices.pop(key))
                    else:
                        items.append([matrices.pop('{}_{:02d}'.format(key, j)) for j in range(joints)])
                rows[row] = items
            matrices['feathers'] = rows
        self.module_matrices = matrices

    def outputs(self):
        # the arm outputs plus the hand segment and the feather/finger items
        outputs = super(Wing, self).outputs()
        hand = self.fk_names[2]
        part = self.sub_part(hand)
        outputs['fk ' + hand] = self.node_name(part=part, tags='fk', suffix='ctrl')
        outputs['ik ' + hand] = self.node_name(part=part, tags='ik', suffix='ctrl')
        for i in (1, 2):
            outputs['{} bone {:02d}'.format(hand, i)] = self.node_name(part=part, index=i, tags='ikfk')
        outputs.update(self._feather_outputs())
        return outputs

    def _row_lengths(self):
        """ Returns {row: [(item name or None, matrix count)]}, from the guide options or the feathers matrices. """
        layout = self.guide_options.get('feathers')
        if layout:
            rows = {}
            for row, row_layout in layout.items():
                count, joints = self._guide_row_layout(row_layout)
                rows[row] = [(None, joints)] * count
            return rows
        rows = (self.module_matrices or {}).get('feathers') or {}
        return {row: [(name, len(chain)) for name, chain in self._row_items(items)] for row, items in rows.items()}

    def _feather_outputs(self):
        """ Feather/finger outputs: '<row> 01' (feather control), '<row> 01 01'... (finger controls) and
            '<row> 01 end' (finger end node). Named items use their name instead of the index.
        """
        outputs = {}
        for row, items in self._row_lengths().items():
            for i, (item_name, length) in enumerate(items):
                label = '{} {}'.format(row, item_name or '{:02d}'.format(i + 1))
                if length == 1:
                    outputs[label] = self.node_name(index=i + 1, tags=[row, 'feather'], suffix='ctrl')
                    continue
                item = Name(self._item_name(row, i, item_name))
                part = '{}{}'.format(item.part or '', item.partindex or '')
                for j in range(1, length):
                    outputs['{} {:02d}'.format(label, j)] = self.node_name(part=part, index=j, suffix='ctrl')
                outputs[label + ' end'] = self.node_name(part=part, index='end')
        return outputs

    def build(self, **kwargs):
        if 'bone04' not in self.module_matrices:
            self.module_matrices['bone04'] = self._default_tip()

        # IK hand control, built first as it drives the Limb IK handle
        # named after the module (eg. wingHand_l), so it never collides with a Hand module or another wing
        # behavior mirrored on the right side like the Hand module IK control: turned 180 degrees around z with
        # a -1 z scale its axes are the left ones mirrored, so translations mirror too (what it drives keeps its offset)
        hand_name = self.sub_name(self.fk_names[2])
        hand_ik_mtx = self.module_matrices['bone03']
        if self.side == 'r':
            hand_ik_mtx = math.create_matrix(rotation=[0.0, 0.0, 180.0]) * hand_ik_mtx
        self.hand_ik_ctrl = Control(hand_name,
                                    hand_ik_mtx,
                                    parent=self.hierarchy['ik'],
                                    add_to_tags='ik',
                                    lock_s='xyz',
                                    shape_type='cube',
                                    size=self.hand_size,
                                    line_width=3.0,
                                    space_names=list(self.spaces.keys()),
                                    space_drivers=list(self.spaces.values()),
                                    mirror_axis='z' if self.side == 'r' else None)

        matrix_constraint(self.inputs['ik'], self.hand_ik_ctrl.top, store=True)
        self.module_ctrls.append(self.hand_ik_ctrl.ctrl)

        # Limb expects the IK end driver as 'input_ik' and the hand as its last space (pole vector only)
        self.inputs['input_ik'] = self.hand_ik_ctrl.ctrl
        self.spaces['hand'] = self.hand_ik_ctrl.ctrl
        # IK stretch attributes (stretch=True) live on the IK hand control
        if self.ik_attr_obj is None:
            self.ik_attr_obj = self.hand_ik_ctrl.ctrl

        # arm: shoulder, elbow, wrist
        super(Wing, self).build(**kwargs)

        self._build_hand()
        self._build_feathers()

    def _build_hand(self):
        # named after the module (eg. wingHand_l), so it never collides with a Hand module or another wing
        hand_name = self.sub_name(self.fk_names[2])

        # FK hand control following the elbow FK control
        self.hand_fk_ctrl = Control(hand_name,
                                    self.module_matrices['bone03'],
                                    parent=self.hierarchy['fk'],
                                    add_to_tags='fk',
                                    lock_t='xyz',
                                    lock_s='xyz',
                                    shape_up='+x',
                                    shape_aim='+z',
                                    size=self.hand_size,
                                    line_width=3.0)

        matrix_constraint(self.fk_ctrls[1].ctrl, self.hand_fk_ctrl.top, store=True)
        self.module_ctrls.append(self.hand_fk_ctrl.ctrl)

        # IKFK hand chain (wrist, tip) blended on the same attribute as the arm
        self.hand_ikfk = IKFK(hand_name,
                              [self.module_matrices['bone03'],
                               self.module_matrices['bone04']],
                              attr_obj=self.ikfk.split('.')[0],
                              blend_attr=self.ikfk.split('.')[-1],
                              parent=self.hierarchy['ikfk'],
                              driverA_tags='fk_tmp',
                              driverB_tags='ik_tmp',
                              driven_tags='ikfk_tmp')

        # rotation from the hand controls, position from the blended arm so the hand
        # stays attached to the wrist while blending
        arm_wrist = self.limb_ikfk.driven.bottom
        matrix_constraint(self.hand_fk_ctrl.ctrl, self.hand_ikfk.driverA.top, attr='r')
        matrix_constraint(self.hand_ik_ctrl.bottom, self.hand_ikfk.driverB.top, attr='r')
        matrix_constraint(arm_wrist, self.hand_ikfk.driverA.top, attr='ts')
        matrix_constraint(arm_wrist, self.hand_ikfk.driverB.top, attr='ts')

        self.output_joints = self.limb_ikfk.driven.objs[:2] + self.hand_ikfk.driven.objs
        self.output = self.hand_ikfk.driven.bottom

    def _default_tip(self):
        """ Hand segment end when no 'bone04' is given: along the wrist X axis, 30% of the forearm length away. """
        wrist = self.module_matrices['bone03']
        forearm = math.get_vector_between(self.module_matrices['bone02'], wrist).length()
        aim = om.MVector(wrist[0], wrist[1], wrist[2]).normal()
        position = om.MVector(math.translation_from_matrix(wrist)) + aim * forearm * 0.3
        tip = om.MTransformationMatrix(wrist)
        tip.setTranslation(position, om.MSpace.kWorld)
        return tip.asMatrix()

    def _closest_bone(self, matrix):
        """ Returns the index of the wing segment (shoulder, elbow, wrist) closest to the matrix position.
            On ties the child segment wins (eg. a chain starting at the elbow follows the forearm).
        """
        points = [om.MVector(math.translation_from_matrix(self.module_matrices[key]))
                  for key in ('bone01', 'bone02', 'bone03', 'bone04')]
        position = om.MVector(math.translation_from_matrix(matrix))
        distances = []
        for start, end in zip(points[:-1], points[1:]):
            segment = end - start
            t = max(0.0, min(1.0, ((position - start) * segment) / (segment * segment)))
            distances.append((position - (start + segment * t)).length())
        closest = min(distances)
        return max(i for i, distance in enumerate(distances) if distance - closest < 1e-4)

    def _master_indices(self, row, count):
        if count == 1:
            return [0]
        masters = self.masters_per_row
        if isinstance(masters, dict):
            masters = masters.get(row, 3)
        masters = max(2, min(masters, count))
        return sorted(set(int(round(i * (count - 1) / float(masters - 1))) for i in range(masters)))

    @staticmethod
    def _row_items(items):
        """ Returns [(item name or None, [matrices])] from a row list/dict. """
        named = items.items() if isinstance(items, dict) else [(None, item) for item in items]
        return [(name, list(item) if isinstance(item, (list, tuple)) else [item]) for name, item in named]

    def _item_name(self, row, index, item_name):
        # chain items need their own part name, their controls get indexed along the chain
        if item_name:
            part = '{}{}{}'.format(self.namer.part, item_name[0].upper(), item_name[1:])
            return Name(self.name, part=part).create_name()
        # unnamed items get a part index (A, B...), a capital letter ending the part would be dropped as one
        part = '{}{}{}'.format(self.namer.part, row[0].upper(), row[1:])
        return Name(self.name, part=part, partindex=chr(65 + index)).create_name()

    def _build_feathers(self):
        rows = self.module_matrices.get('feathers') or {}
        if not rows:
            return

        self.feathers_group = create_node('transform', self.name, parent=self.top_group, suffix='feathers')
        add_switch(self.top_group, 'feathers', nn='FEATHERS')
        cmds.connectAttr('{}.feathers'.format(self.top_group), '{}.v'.format(self.feathers_group))

        # blended wing bones the items follow (shoulder, elbow, wrist segments)
        bones = self.output_joints[:3]
        blended_tops = []

        for row, row_items in rows.items():
            items = self._row_items(row_items)
            indices = self._master_indices(row, len(items))
            self._row_item_names[row] = [item_name for item_name, _ in items]

            # master controls, placed on their item root
            # masters: local matrix plugs (control, or offset + control when aiming at the pole vector)
            pv_aim = row in self.pv_aim_rows
            masters = []
            for name, index in zip(create_chain_names(len(indices), name=self.name), indices):
                root_matrix = items[index][1][0]
                master = Control(name,
                                 root_matrix,
                                 parent=self.feathers_group,
                                 add_to_tags=[row, 'master'],
                                 ofs=pv_aim,
                                 lock_s='xyz',
                                 shape_type='diamond',
                                 size=self.master_size,
                                 line_width=3.0,
                                 rgb_color=[1.0, 0.8, 0.1])
                matrix_constraint(bones[self._closest_bone(root_matrix)], master.top)
                masters.append(self._aim_at_pole_vector(master) if pv_aim else '{}.matrix'.format(master.ctrl))
                self.feather_masters.setdefault(row, []).append(master.ctrl)

            single_names = create_chain_names(len(items), name=self.name)
            root_ctrls = []
            outputs = []
            for i, (item_name, chain) in enumerate(items):
                if len(chain) == 1:
                    # feather: single tweak control
                    root = Control(single_names[i],
                                   chain[0],
                                   parent=self.feathers_group,
                                   add_to_tags=[row, 'feather'],
                                   ofs=True,
                                   lock_s='xyz',
                                   shape_type='circle',
                                   size=self.feather_size,
                                   line_width=2.0,
                                   rgb_color=[0.3, 0.9, 0.4])
                    top, root_ofs, root_ctrl = root.top, root.ofs, root.ctrl
                    item_ctrls, item_outputs = [root.ctrl], [root.ctrl]
                else:
                    # finger: FK chain, the last matrix is the end node
                    base_name = self._item_name(row, i, item_name)
                    fk_chain = ControlChain(base_name,
                                            chain[:-1],
                                            parent=self.feathers_group,
                                            ofs=True,
                                            lock_s='xyz',
                                            shape_type='circle',
                                            size=self.feather_size,
                                            line_width=2.0,
                                            rgb_color=[0.3, 0.9, 0.4])
                    end = Base(base_name, chain[-1], zero=False, parent=fk_chain.bottom, last=True)
                    top, root_ofs, root_ctrl = fk_chain.top, fk_chain.ofsts[0], fk_chain.ctrls[0]
                    item_ctrls, item_outputs = fk_chain.ctrls, fk_chain.ctrls + [end.obj]

                # blended rows only follow their bone position, orientation comes from the row blend
                attr = 'ts' if row in self.row_blends else 'srt'
                matrix_constraint(bones[self._closest_bone(chain[0])], top, attr=attr)
                if row in self.row_blends:
                    blended_tops.append((row, i, len(items), top, chain[0], root_ctrl))
                self._connect_masters(masters, indices, i, root_ofs, root_ctrl)

                root_ctrls.append(root_ctrl)
                outputs.append(item_outputs)
                self.module_ctrls.extend(item_ctrls)

            self.feather_ctrls[row] = root_ctrls
            self.feather_outputs[row] = outputs
            self.module_ctrls.extend(self.feather_masters[row])

        for row, index, count, top, rest_matrix, root_ctrl in blended_tops:
            driver_a, driver_b = [self._resolve_item(ref) for ref in self.row_blends[row]]
            self._blend_orientation(top, rest_matrix, driver_a, driver_b, (index + 1) / float(count + 1), root_ctrl)

    def _resolve_item(self, ref):
        """ (row, item name or index) -> item root control. """
        row, item = ref
        if not isinstance(item, int):
            item = self._row_item_names[row].index(item)
        return self.feather_ctrls[row][item]

    @staticmethod
    def _blend_orientation(top, rest_matrix, driver_a, driver_b, weight, attr_obj):
        """ Drives top rotation with the blend of the two drivers world matrices (rest offsets kept),
            weighted by an 'orientBlend' attribute on attr_obj (0: driver_a, 1: driver_b).
        """
        targets = []
        for driver in (driver_a, driver_b):
            offset = rest_matrix * math.get_matrix(driver).inverse()
            mult = create_node('multMatrix', top, add_to_tags=['blend', 'offset'])
            cmds.setAttr(mult + '.matrixIn[0]', offset, type='matrix')
            cmds.connectAttr(driver + '.worldMatrix[0]', mult + '.matrixIn[1]')
            targets.append(mult)

        blend = create_node('blendMatrix', top, add_to_tags='blend')
        cmds.connectAttr(targets[0] + '.matrixSum', blend + '.inputMatrix')
        cmds.connectAttr(targets[1] + '.matrixSum', blend + '.target[0].targetMatrix')
        add_attribute(attr_obj, 'orientBlend', min=0.0, max=1.0, dv=weight)
        cmds.setAttr('{}.orientBlend'.format(attr_obj), weight)
        cmds.connectAttr('{}.orientBlend'.format(attr_obj), blend + '.target[0].weight')

        local = create_node('multMatrix', top, add_to_tags=['blend', 'local'])
        cmds.connectAttr(blend + '.outputMatrix', local + '.matrixIn[0]')
        cmds.connectAttr(top + '.parentInverseMatrix[0]', local + '.matrixIn[1]')
        decomp = create_node('decomposeMatrix', top, add_to_tags='blend')
        cmds.connectAttr(local + '.matrixSum', decomp + '.inputMatrix')
        cmds.connectAttr(top + '.rotateOrder', decomp + '.inputRotateOrder')
        cmds.connectAttr(decomp + '.outputRotate', top + '.rotate')

    def _aim_at_pole_vector(self, master):
        """ Aims the master offset group at the pole vector control, blended by an 'aimPoleVector' attribute
            times the IKFK blend (IK only). The rest pose is kept: the aim axis is the rest direction to the
            pole vector.

        Returns:
            str: Master local matrix plug (control then offset), driving the row items.
        """
        rest = math.get_matrix(master.top)
        origin = om.MVector(math.translation_from_matrix(rest))
        target = om.MVector(math.translation_from_matrix(math.get_matrix(self.pv_ctrl.ctrl)))
        inverse = rest.inverse()
        aim_axis = ((target - origin) * inverse).normal()
        # up: the local axis furthest from the aim axis, made orthogonal, aligned with the master rest frame
        up_axis = min((om.MVector(1, 0, 0), om.MVector(0, 1, 0), om.MVector(0, 0, 1)), key=lambda axis: abs(axis * aim_axis))
        up_axis = (up_axis - aim_axis * (up_axis * aim_axis)).normal()

        aim = create_node('aimMatrix', master.ctrl, add_to_tags=['pv', 'aim'])
        cmds.connectAttr(master.top + '.worldMatrix[0]', aim + '.inputMatrix')
        cmds.connectAttr(self.pv_ctrl.ctrl + '.worldMatrix[0]', aim + '.primaryTargetMatrix')
        cmds.setAttr(aim + '.primaryInputAxis', *aim_axis, type='double3')
        cmds.connectAttr(master.top + '.worldMatrix[0]', aim + '.secondaryTargetMatrix')
        cmds.setAttr(aim + '.secondaryInputAxis', *up_axis, type='double3')
        cmds.setAttr(aim + '.secondaryTargetVector', *up_axis, type='double3')
        cmds.setAttr(aim + '.secondaryMode', 2)

        local = create_node('multMatrix', master.ctrl, add_to_tags=['pv', 'local'])
        cmds.connectAttr(aim + '.outputMatrix', local + '.matrixIn[0]')
        cmds.connectAttr(master.top + '.worldInverseMatrix[0]', local + '.matrixIn[1]')

        add_attribute(master.ctrl, 'aimPoleVector', min=0.0, max=1.0, dv=1.0)
        weight = create_node('multDoubleLinear', master.ctrl, add_to_tags=['pv', 'aim'])
        cmds.connectAttr(master.ctrl + '.aimPoleVector', weight + '.input1')
        cmds.connectAttr(self.ikfk, weight + '.input2')
        blend = create_node('blendMatrix', master.ctrl, add_to_tags=['pv', 'aim'])
        cmds.connectAttr(local + '.matrixSum', blend + '.target[0].targetMatrix')
        cmds.connectAttr(weight + '.output', blend + '.target[0].weight')
        cmds.connectAttr(blend + '.outputMatrix', master.ofs + '.offsetParentMatrix')

        combined = create_node('multMatrix', master.ctrl, add_to_tags=['pv', 'master'])
        cmds.connectAttr(master.ctrl + '.matrix', combined + '.matrixIn[0]')
        cmds.connectAttr(blend + '.outputMatrix', combined + '.matrixIn[1]')
        return combined + '.matrixSum'

    @staticmethod
    def _connect_masters(masters, indices, index, ofs, name):
        """ Drives the item root offset with the blend of its two closest masters (local matrix plugs). """
        m = max(k for k, master_index in enumerate(indices) if master_index <= index)
        if indices[m] == index or m == len(indices) - 1:
            cmds.connectAttr(masters[m], '{}.offsetParentMatrix'.format(ofs))
            return

        weight = (index - indices[m]) / float(indices[m + 1] - indices[m])
        blend = create_node('blendMatrix', name, add_to_tags='master')
        cmds.connectAttr(masters[m], '{}.inputMatrix'.format(blend))
        cmds.connectAttr(masters[m + 1], '{}.target[0].targetMatrix'.format(blend))
        cmds.setAttr('{}.target[0].weight'.format(blend), weight)
        cmds.connectAttr('{}.outputMatrix'.format(blend), '{}.offsetParentMatrix'.format(ofs))
