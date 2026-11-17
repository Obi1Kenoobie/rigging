import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.guides.guide import sample_specs
from rigging.modules.module import RigModule

from rigging.parts.control import Control
from rigging.parts.base import Base
from rigging.parts.spline import SplineSampler, closest_fractions

from rigging.utils.common import create_node
from rigging.utils.attribute import add_proxy_attribute, move_attributes
from rigging.utils.connect import matrix_constraint, aim_matrix_constraint
from rigging.utils.globals import AXIS_NORM, AXIS_NEG, AXIS_STR_TO_VEC
from rigging.utils.name import create_chain_names
from rigging.utils import math



class QuadrupedNeck(RigModule):
    """Quadruped neck module: spline neck with base/end and tangent controls, sampled into bones.

    Args:
        name (str): Module name.
        inputs (dict): 'neck_base' drives the neck base control, 'neck_end' the neck end.
        matrices (dict): 'neck_base', 'neck_end' matrices, optional 'base_tangent', 'end_tangent' positions of
            the tangent handles (the neck spline is the bezier base, base_tangent, end_tangent, end), placed
            tangents_offset along the base/end aim axis without them, and optional 'mid_01', 'mid_02'...
            positions of the middle controls (each control slides to the closest point of the neck spline),
            evenly spread along the spline without them.
        spaces (dict): 'body' and 'global' space drivers.
        parent (str): Module top group parent.
        shape_up (str): Controls shape up axis.
        shape_aim (str): Controls shape aim axis.
        bones_number (int): Number of bone samples along the neck spline.
        tangents_offset (float): Tangent controls distance from the base/end controls, used without the
            'base_tangent'/'end_tangent' matrices.

    The tangent controls zeros sit on the handles, aiming (shape_aim) along the neck spline tangent. Each one
    is parented to a pivot on the base control/neck end which auto aims (autoAim, aimEaseIn) toward the
    other end of the neck as the neck stretches.
        neck_controls (int): Number of middle neck controls driven along the base/end spline, they all
            shape the bones spline.
        ik_attr_obj (str | None): Node getting the neck attributes (eg. head_ctrl): the bones spline stretch,
            compress, spline scale and spline offset ('neck_stretch'...) and the tangents 'autoAim' and
            'aimEaseIn'. They're moved to it once every module is built (see attribute.move_attributes()), the
            neck controls ones are hidden. None keeps them on the neck controls.
    """
    def __init__(self, 
                 name='neck', 
                 inputs={'neck_base' : 'spineEnd_srt',
                         'neck_end' : 'head_ctrl'}, 
                 matrices={'neck_base' : om.MMatrix(),
                           'neck_end' : om.MMatrix()},
                 spaces={'body' : 'body_ctrl', 
                         'global' : 'main_space'},
                 parent='rig_grp',
                 shape_up='+y', 
                 shape_aim='+z',
                 bones_number=5,
                 tangents_offset = 1.0,
                 neck_controls=1,
                 ik_attr_obj=None,
                 **kwargs):

        self.ik_attr_obj = ik_attr_obj
        self.neck_base_ctrl = None
        self.neck_base_tangent_ctrl = None
        # first middle control (kept for single control setups) and all the middle controls
        self.neck_ctrl = None
        self.neck_ctrls = []
        self.neck_controls = max(1, neck_controls)
        self.neck_end_tangent_ctrl = None
        self.neck_end = None
        self.bones_samples = []
        self.bones_number = bones_number
        self.tangents_offset = tangents_offset
        self.bones_spline = None
        # tangent pivots (auto aim) and their rest matrix relative to their parent
        self.neck_base_tangent_pivot = None
        self.neck_end_tangent_pivot = None
        self._tangent_rest = {}

        super(QuadrupedNeck, self).__init__(name=name, 
                                             inputs=inputs, 
                                             matrices=matrices, 
                                             parent=parent,
                                             spaces=spaces,
                                             shape_up=shape_up, 
                                             shape_aim=shape_aim,  
                                             **kwargs)
    
    def _mid_keys(self):
        return ['mid_{:02d}'.format(i + 1) for i in range(self.neck_controls)]

    def outputs(self):
        outputs = {'base': self.node_name(tags='base', suffix='ctrl'),
                   'end': self.node_name(tags='end')}
        if self.neck_controls == 1:
            outputs['middle'] = self.node_name(suffix='ctrl')
        else:
            for i in range(1, self.neck_controls + 1):
                outputs['middle {:02d}'.format(i)] = self.node_name(index=i, suffix='ctrl')
        outputs['base tangent'] = self.node_name(tags=['base', 'tangent'], suffix='ctrl')
        outputs['end tangent'] = self.node_name(tags=['end', 'tangent'], suffix='ctrl')
        for i in range(1, self.bones_number + 1):
            outputs['bone {:02d}'.format(i)] = self.node_name(index=i, tags='bone')
        return outputs

    def _mid_params(self, curve_shape):
        """ Returns the middle controls spline length fractions from the 'mid_xx' matrices (closest point on
            the curve, sorted root to tip), None without the matrices. """
        keys = self._mid_keys()
        if not all(key in self.module_matrices for key in keys):
            return None
        return sorted(closest_fractions(curve_shape, [math.translation_from_matrix(self.module_matrices[key])
                                                       for key in keys]))

    def _drive_neck_ctrl(self):
        # build spline
        neck_spline = SplineSampler(self.name,
                                     drivers=[
                                        self.neck_base_ctrl.ctrl, 
                                        self.neck_base_tangent_ctrl.ctrl, 
                                        self.neck_end_tangent_ctrl.ctrl, 
                                        self.neck_end.obj],
                                     driven = [None] + [ctrl.top for ctrl in self.neck_ctrls] + [None],
                                     degree=3,
                                     bezier=False,
                                     use_tangents=False,
                                     aim_axis='+z',
                                     up_axis='+y',
                                     offset_matrix=False,
                                     twist=True,
                                     object_up=None,
                                     scale=True,
                                     periodic=False,
                                     add_to_tags=['driver'],
                                     suffix='crv',
                                     stretch=False,
                                     length_attr=False,
                                     aim_next=False)
        
        # middle controls placed from their matrices (guides), the end samples stay at the spline ends
        params = self._mid_params(neck_spline.curve_shape)
        for i, param in enumerate(params or []):
            cmds.setAttr(f'{neck_spline.curve_shape}.sample{i + 1:02d}', param)

        cmds.setAttr(f'{neck_spline.curve}.v', False)
        cmds.parent(neck_spline.curve, self.hierarchy['ik'])
    
    def _create_bone_samples(self):
        base_names = create_chain_names(self.bones_number, name=self.name, add_to_tags=['bone', 'sample'])
        for name in base_names:
            sample_srt = Base(name,om.MMatrix(), parent=self.hierarchy['ikfk'], zero=False)
            self.bones_samples.append(sample_srt.obj)
        
        self.bones_spline = SplineSampler(self.name,
                                         drivers=[
                                            self.neck_base_ctrl.ctrl, 
                                            self.neck_base_tangent_ctrl.ctrl] +
                                            [ctrl.ctrl for ctrl in self.neck_ctrls] + [
                                            self.neck_end_tangent_ctrl.ctrl,
                                            self.neck_end.obj],
                                         driven = self.bones_samples,
                                         sample_positions=self.sample_positions,
                                         attr_objs=[self.neck_base_ctrl.ctrl] + [ctrl.ctrl for ctrl in self.neck_ctrls],
                                         degree=3,
                                         bezier=False,
                                         use_tangents=False,
                                         aim_axis='+z',
                                         up_axis='+y',
                                         offset_matrix=True,
                                         twist=True,
                                         object_up=None,
                                         scale=True,
                                         periodic=False,
                                         add_to_tags=['bones'],
                                         suffix='crv',
                                         stretch=True,
                                         length_attr=True,
                                         aim_next=True)

        cmds.setAttr(f'{self.bones_spline.curve}.v', False)
        cmds.parent(self.bones_spline.curve, self.hierarchy['ik'])
    
    def _create_tangents_aim_setup(self):
        # add auto aim and ease-in attributes to controls
        aim_ctrls = [self.neck_base_ctrl.ctrl] + [ctrl.ctrl for ctrl in self.neck_ctrls] + [self.neck_base_tangent_ctrl.ctrl, self.neck_end_tangent_ctrl.ctrl]
        add_proxy_attribute(aim_ctrls, 'autoAim', min=0.0, max=1.0, dv=1.0)
        add_proxy_attribute(aim_ctrls, 'aimEaseIn', min=0.0, dv=2)
        
        # create setup nodes
        base_aim = create_node('aimMatrix', self.name, add_to_tags=['base', 'aim'])
        end_aim = create_node('aimMatrix', self.name, add_to_tags=['end', 'aim'])
        neck_vec=  create_node('plusMinusAverage', self.name, add_to_tags='vector')
        base_up = create_node('pointMatrixMult', self.name, add_to_tags=['base', 'up'])
        vec_mult = create_node('vectorProduct', self.name, add_to_tags='vector')
        vec_cond = create_node('condition', self.name, add_to_tags=['vector', 'weight'])
        neck_dist = create_node('distanceBetween', self.name, add_to_tags=['ends'])
        neck_diff = create_node('plusMinusAverage', self.name, add_to_tags=['length'])
        neck_result = create_node('plusMinusAverage', self.name, add_to_tags=['length', 'weight'])
        weight_range = create_node('setRange', self.name, add_to_tags=['length', 'weight'])
        weight_add = create_node('addDoubleLinear', self.name, add_to_tags='weight')
        weight_clamp = create_node('clamp', self.name, add_to_tags='weight')
        weight_env = create_node('multDoubleLinear', self.name, add_to_tags=['weight', 'envelope'])
        
        # setting attributes
        cmds.setAttr(base_aim + '.primaryInputAxis', *AXIS_STR_TO_VEC[self.shape_aim], type='double3')
        cmds.setAttr(end_aim + '.primaryInputAxis', *AXIS_STR_TO_VEC[AXIS_NEG[self.shape_aim]], type='double3')

        cmds.setAttr(f'{neck_vec}.operation', 2)
        
        cmds.setAttr(f'{base_up}.inPoint{self.shape_up[-1].upper()}', 1.0)
        cmds.setAttr(f'{base_up}.vectorMultiply', True)
        
        cmds.setAttr(f'{vec_mult}.operation', 1)
        cmds.setAttr(f'{vec_mult}.normalizeOutput', True)

        cmds.setAttr(f'{vec_cond}.operation', 4)
        cmds.setAttr(f'{vec_cond}.colorIfTrueR', 1.0)
        cmds.setAttr(f'{vec_cond}.colorIfFalseR', 0.0)
        
        cmds.setAttr(f'{neck_diff}.input1D[0]', cmds.getAttr(f'{self.bones_spline.curve_info}.arcLength'))
        cmds.setAttr(f'{neck_diff}.operation', 2)
        
        cmds.setAttr(f'{neck_result}.input1D[0]', 1.0)
        cmds.setAttr(f'{neck_result}.operation', 2)
        
        cmds.setAttr(f'{weight_range}.minX', 0.0)
        cmds.setAttr(f'{weight_range}.maxX', 1.0)
        cmds.setAttr(f'{weight_range}.oldMinX', cmds.getAttr(f'{neck_result}.output1D'))
        
        cmds.setAttr(f'{weight_clamp}.minR', 0.0)
        cmds.setAttr(f'{weight_clamp}.maxR', 1.0)
        
        # connections
        # base to end vector from the base control and neck end world positions
        base_pos = create_node('decomposeMatrix', self.name, add_to_tags=['base', 'vector'])
        end_pos = create_node('decomposeMatrix', self.name, add_to_tags=['end', 'vector'])
        cmds.connectAttr(f'{self.neck_base_ctrl.ctrl}.worldMatrix[0]', f'{base_pos}.inputMatrix')
        cmds.connectAttr(f'{self.neck_end.obj}.worldMatrix[0]', f'{end_pos}.inputMatrix')
        cmds.connectAttr(f'{end_pos}.outputTranslate', f'{neck_vec}.input3D[0]')
        cmds.connectAttr(f'{base_pos}.outputTranslate', f'{neck_vec}.input3D[1]')
        cmds.connectAttr(f'{neck_vec}.output3D', f'{vec_mult}.input2')
        
        cmds.connectAttr(f'{self.neck_base_ctrl.ctrl}.worldMatrix[0]', f'{base_up}.inMatrix')
        cmds.connectAttr(f'{base_up}.output', f'{vec_mult}.input1')
        cmds.connectAttr(f'{vec_mult}.outputX', f'{vec_cond}.firstTerm')
        
        cmds.connectAttr(f'{vec_cond}.outColorR', f'{weight_add}.input1')
        
        cmds.connectAttr(f'{self.neck_base_ctrl.ctrl}.worldMatrix[0]', f'{neck_dist}.inMatrix1')
        cmds.connectAttr(f'{self.neck_end.obj}.worldMatrix[0]', f'{neck_dist}.inMatrix2')
        cmds.connectAttr(f'{neck_dist}.distance', f'{neck_diff}.input1D[1]')
        
        cmds.connectAttr(f'{neck_diff}.output1D', f'{neck_result}.input1D[1]')
        cmds.connectAttr(f'{neck_result}.output1D', f'{weight_range}.valueX')
        cmds.connectAttr(f'{self.neck_base_ctrl.ctrl}.aimEaseIn', f'{weight_range}.oldMaxX')
        cmds.connectAttr(f'{weight_range}.outValueX', f'{weight_add}.input2')
        
        cmds.connectAttr(f'{weight_add}.output', f'{weight_env}.input1')
        cmds.connectAttr(f'{self.neck_base_ctrl.ctrl}.autoAim', f'{weight_env}.input2')
        cmds.connectAttr(f'{weight_env}.output', f'{weight_clamp}.inputR')
        
        cmds.connectAttr(f'{weight_clamp}.outputR', f'{base_aim}.envelope')
        cmds.connectAttr(f'{weight_clamp}.outputR', f'{end_aim}.envelope')

        # each pivot swings its tangent handle from its rest tangent toward the other end of the neck
        self._connect_tangent_aim(base_aim, 'base', self.neck_base_tangent_pivot, self.neck_base_ctrl.ctrl,
                                  self.neck_end.obj, self.shape_aim)
        self._connect_tangent_aim(end_aim, 'end', self.neck_end_tangent_pivot, self.neck_end.obj,
                                  self.neck_base_ctrl.ctrl, AXIS_NEG[self.shape_aim])

    def _connect_tangent_aim(self, aim_node, tag, pivot, parent, target, aim_axis):
        """ Drives a tangent pivot offsetParentMatrix with an aimMatrix: the input is the pivot rest matrix
            following its parent, the primary axis aims at the target, the up axis stays aligned to the rest up.
            The aimMatrix envelope (auto aim weight) blends from the rest tangent to the aimed one. """
        rest = create_node('multMatrix', self.name, add_to_tags=[tag, 'aim', 'rest'])
        cmds.setAttr(f'{rest}.matrixIn[0]', list(self._tangent_rest[tag]), type='matrix')
        cmds.connectAttr(f'{parent}.worldMatrix[0]', f'{rest}.matrixIn[1]')

        cmds.connectAttr(f'{rest}.matrixSum', f'{aim_node}.inputMatrix')
        cmds.connectAttr(f'{target}.worldMatrix[0]', f'{aim_node}.primaryTargetMatrix')
        cmds.setAttr(f'{aim_node}.primaryMode', 1)
        cmds.setAttr(f'{aim_node}.primaryInputAxis', *AXIS_STR_TO_VEC[aim_axis], type='double3')
        cmds.setAttr(f'{aim_node}.secondaryMode', 2)
        cmds.setAttr(f'{aim_node}.secondaryInputAxis', *AXIS_STR_TO_VEC[self.shape_up], type='double3')
        cmds.setAttr(f'{aim_node}.secondaryTargetVector', *AXIS_STR_TO_VEC[self.shape_up], type='double3')
        cmds.connectAttr(f'{rest}.matrixSum', f'{aim_node}.secondaryTargetMatrix')

        local = create_node('multMatrix', self.name, add_to_tags=[tag, 'aim', 'local'])
        cmds.connectAttr(f'{aim_node}.outputMatrix', f'{local}.matrixIn[0]')
        cmds.connectAttr(f'{parent}.worldInverseMatrix[0]', f'{local}.matrixIn[1]')
        cmds.connectAttr(f'{local}.matrixSum', f'{pivot}.offsetParentMatrix')

    def _tangent_frames(self):
        """ Returns {'base'/'end': (tangent rotation matrix, origin, handle)}: the handles come from the
            'base_tangent'/'end_tangent' matrices (tangents_offset along the base/end aim axis without them),
            the rotation aims shape_aim along the neck spline tangent (base to handle, handle to end) with
            shape_up from the base/end matrices. """
        frames = {}
        for tag, origin_key, handle_key, sign in (('base', 'neck_base', 'base_tangent', 1.0),
                                                  ('end', 'neck_end', 'end_tangent', -1.0)):
            origin_mtx = self.module_matrices[origin_key]
            origin = math.translation_from_matrix(origin_mtx)
            aim = math.get_axis_vector(origin_mtx, self.shape_aim)
            if handle_key in self.module_matrices:
                handle = math.translation_from_matrix(self.module_matrices[handle_key])
            else:
                handle = origin + aim * self.tangents_offset * sign
            direction = (handle - origin) * sign
            if direction.length() < 1e-6:
                direction = aim
            up = math.get_axis_vector(origin_mtx, self.shape_up)
            rotation = math.get_aim_matrix(om.MVector(), direction, up, aim_axis=self.shape_aim,
                                           up_axis=self.shape_up, relative=True)
            frames[tag] = (rotation, origin, handle)
        return frames

    @staticmethod
    def _at(matrix, position):
        """ Returns the matrix moved to a position. """
        matrix = om.MMatrix(matrix)
        matrix[12], matrix[13], matrix[14] = position.x, position.y, position.z
        return matrix

    def _create_tangent_pivot(self, tag, parent, world_matrix):
        """ Tangent pivot transform under parent, placed by its offsetParentMatrix (driven by the auto aim). """
        pivot = create_node('transform', self.name, parent=parent, add_to_tags=[tag, 'tangent', 'pivot'], suffix='srt')
        rest = world_matrix * math.get_matrix(parent).inverse()
        cmds.setAttr(f'{pivot}.offsetParentMatrix', list(rest), type='matrix')
        self._tangent_rest[tag] = rest
        return pivot
        
    # default S shaped neck: base, handle forward out of the chest, handle back from the head, end
    GUIDE_POINTS = [(0.0, 104.0, 45.0), (0.0, 104.3, 69.7), (0.0, 130.6, 54.7), (0.0, 129.7, 84.3)]

    def guide_spec(self, sample_guides=False, **guide_options):
        """ Neck spline bezier points (base, tangents, end) and the middle controls guides.

        Args:
            sample_guides (bool): Adds a guide per bone sample, each bone starts at the closest spline point
                to its guide (eg. snapped on the joint it drives).
        """
        # the four guides are the neck spline bezier points, base and end aim +z along the spline tangent, +y up.
        # middle controls guides only place the controls along the spline
        base, base_tangent, end_tangent, end = [om.MVector(point) for point in self.GUIDE_POINTS]
        specs = [{'key': 'neck_base', 'position': tuple(base), 'aim': 'base_tangent', 'aim_axis': '+z', 'up_axis': '+y',
                  'up': '+y', 'size': 4.0},
                 {'key': 'base_tangent', 'position': tuple(base_tangent), 'parent': 'neck_base', 'orient': 'parent', 'size': 2.5},
                 {'key': 'neck_end', 'position': tuple(end), 'parent': 'neck_base', 'aim': 'end_tangent', 'aim_axis': '-z',
                  'up_axis': '+y', 'up': '+y', 'line': False, 'size': 4.0},
                 {'key': 'end_tangent', 'position': tuple(end_tangent), 'parent': 'neck_end', 'orient': 'parent', 'size': 2.5}]
        for i, key in enumerate(self._mid_keys()):
            t = (i + 1.0) / (self.neck_controls + 1)
            # point on the default bezier
            position = (base * (1 - t) ** 3 + base_tangent * 3 * (1 - t) ** 2 * t +
                        end_tangent * 3 * (1 - t) * t ** 2 + end * t ** 3)
            specs.append({'key': key, 'position': tuple(position), 'parent': 'neck_base', 'orient': 'parent',
                          'line': False, 'size': 3.0})
        if sample_guides:
            specs.extend(sample_specs(self.bones_number, ['neck_base'] + self._mid_keys() + ['neck_end']))
        return specs

    def guide_curves(self, **guide_options):
        # preview of the neck spline
        return [{'name': 'spline', 'keys': ['neck_base', 'base_tangent', 'end_tangent', 'neck_end'], 'degree': 3}]

    def build(self, **kwargs):
        # Building controls and tangents drivers
        self.neck_base_ctrl = Control(
                                    self.name,
                                    self.module_matrices['neck_base'],
                                    lock_s='xyz',
                                    shape_type='cube',
                                    parent=self.hierarchy['ik'],
                                    space_names=['body', 'world'],
                                    space_drivers=[self.spaces['body'], self.spaces['global']],
                                    split_channels=True,
                                    shape_aim=self.shape_aim,
                                    shape_up=self.shape_up,
                                    add_to_tags = 'base',
                                    size=5,
                                    line_width=3.0)
        
        matrix_constraint(self.inputs['neck_base'], self.neck_base_ctrl.zero, store=True)

        # tangent controls: zeros on the handles aiming along the spline tangent, under auto aim pivots
        frames = self._tangent_frames()
        rotation, origin, handle = frames['base']
        self.neck_base_tangent_pivot = self._create_tangent_pivot('base', self.neck_base_ctrl.ctrl, self._at(rotation, origin))
        self.neck_base_tangent_ctrl = Control(
                                        self.name,
                                        self._at(rotation, handle),
                                        lock_s='xyz',
                                        ofs=True,
                                        shape_type='pin',
                                        parent=self.neck_base_tangent_pivot,
                                        space_names=['body', 'world'],
                                        split_channels=True,
                                        shape_aim=self.shape_aim,
                                        shape_up=self.shape_up,
                                        add_to_tags = ['base', 'tangent'],
                                        size=2,
                                        line_width=3.0)
        
        # middle controls, a single one keeps the module name
        names = [self.name] if self.neck_controls == 1 else create_chain_names(self.neck_controls, name=self.name)
        self.neck_ctrls = [Control(
                            name,
                            om.MMatrix(),
                            lock_s='xyz',
                            shape_type='square',
                            parent=self.hierarchy['ik'],
                            shape_aim=AXIS_NORM[self.shape_aim],
                            shape_up=AXIS_NORM[self.shape_up],
                            size=4,
                            line_width=3.0) for name in names]
        self.neck_ctrl = self.neck_ctrls[0]
        
        self.neck_end = Base(self.name, self.module_matrices['neck_end'], parent=self.hierarchy['ik'], add_to_tags='end')
        
        matrix_constraint(self.inputs['neck_end'], self.neck_end.zero, store=True)

        rotation, origin, handle = frames['end']
        self.neck_end_tangent_pivot = self._create_tangent_pivot('end', self.neck_end.obj, self._at(rotation, origin))
        self.neck_end_tangent_ctrl = Control(
                                        self.name,
                                        self._at(rotation, handle),
                                        lock_s='xyz',
                                        ofs=True,
                                        shape_type='pin',
                                        parent=self.neck_end_tangent_pivot,
                                        space_names=['body', 'world'],
                                        split_channels=True,
                                        shape_aim=self.shape_aim,
                                        shape_up=self.shape_up,
                                        add_to_tags = ['end', 'tangent'],
                                        size=2,
                                        line_width=3.0)
        
        # adding tengent controls visibility attribute to main controls
        add_proxy_attribute([self.neck_base_ctrl.ctrl] + [ctrl.ctrl for ctrl in self.neck_ctrls],  'tangentsVisibility', attr_type='bool', dv=False)
        cmds.connectAttr(f'{self.neck_base_ctrl.ctrl}.tangentsVisibility', f'{self.neck_base_tangent_ctrl.top}.v')
        cmds.connectAttr(f'{self.neck_base_ctrl.ctrl}.tangentsVisibility', f'{self.neck_end_tangent_ctrl.top}.v')
        
        # Driving neck control
        self._drive_neck_ctrl()
        
        self.module_ctrls.extend([self.neck_base_ctrl.ctrl, self.neck_base_tangent_ctrl.ctrl] +
                                 [ctrl.ctrl for ctrl in self.neck_ctrls] +
                                 [self.neck_end_tangent_ctrl.ctrl])

        # drive bone samples
        self._create_bone_samples()
        
        # create tangents auto aim setup
        self._create_tangents_aim_setup()

    def ik_attributes(self):
        """ list[str]: Neck animation attributes, held by the neck base control (proxies on the other neck
        controls): bones spline stretch, compress, spline scale and spline offset, tangents auto aim. """
        prefix = self.bones_spline.namer.name
        return ['{}_{}'.format(prefix, attr) for attr in ('stretch', 'compress', 'spline_scale', 'spline_offset')] + \
               ['autoAim', 'aimEaseIn']

    def finalize(self):
        # neck attributes on another control (eg. head_ctrl, built before or after the neck), their proxies on the
        # other neck controls are hidden too (the attributes they point to are driven)
        if not self.ik_attr_obj:
            return
        moved = move_attributes(self.neck_base_ctrl.ctrl, self.ik_attr_obj, self.ik_attributes())
        proxy_holders = [ctrl.ctrl for ctrl in self.neck_ctrls] + [self.neck_base_tangent_ctrl.ctrl,
                                                                   self.neck_end_tangent_ctrl.ctrl, self.neck_end.obj]
        for node in proxy_holders:
            for attr in moved:
                if cmds.attributeQuery(attr, node=node, exists=True):
                    cmds.setAttr('{}.{}'.format(node, attr), keyable=False, channelBox=False)
