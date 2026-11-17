import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.utils import curve, transform, common, attribute
from rigging.utils.math import lerp
from rigging.utils.name import Name, create_chain_names
from rigging.utils.globals import AXIS_STR_TO_MVEC, AXIS_STR_TO_ATTR


class Spline(object):
    """  Class for the creation of a curve driven by given transforms.

        Args:
            name (str): base name.
            drivers (list[str]): list of transforms that will drive the curve.
            attr_objs (list[str]): list of objects that will hold the tangents attributes len(drivers) == len(attr_obj)!
            degree (int): curve degree.
            bezier (bool): if False it will create a simple spline curve.
            aim_axis (str): transforms aim axis (eg: +x)
            periodic (bool): if True it will create a closed and periodic curve.
            add_to_tags (list[str]|str): additional tags.
            suffix (str): curve suffix.
            length_attr (bool): if True will create a normalised length attribute on the attr_objs.

    """
    def __init__(self,
                 name,
                 drivers=[],
                 attr_objs=None,
                 degree=3,
                 bezier=True,
                 use_tangents=True,
                 aim_axis='+x',
                 periodic=False,
                 add_to_tags=None,
                 suffix='crv',
                 length_attr=False):
        self.namer = Name(name)
        self.drivers = drivers
        self.attr_objs = attr_objs
        self.degree = degree
        self.bezier = bezier
        self.use_tangets = use_tangents
        self.aim_axis = aim_axis
        self.periodic = periodic
        self.add_to_tags = add_to_tags
        self.suffix = suffix
        self.length_attr = length_attr
        if not attr_objs:
            self.attr_objs = self.drivers
        self.driver_nodes = None
        self.position_nodes = None
        self.positions = None
        self.curve = None
        self.curve_shape = None
        self.curve_info = None
        self.length_mult = None
        self.default_length = None
        self.spline = self

    def build_spline(self):
        """Creates the driver nodes and the curve, and connects the driver nodes to the curve cvs.

        The curve is rebuilt with a 0-1 parameter range. Stores driver_nodes, position_nodes, positions,
        curve, curve_shape and default_length. If length_attr is True also adds a header and the normalised
        length attribute on the attr_objs, storing curve_info and length_mult.
        """
        self.driver_nodes = self.create_driver_nodes()
        self.position_nodes = [node for node in self.driver_nodes if cmds.objectType(node, isType='decomposeMatrix')]
        self.positions = self.get_driver_positions()
        self.curve = curve.create(self.namer.name,
                                  self.positions,
                                  degree=self.degree,
                                  bezier=self.bezier,
                                  periodic=self.periodic,
                                  add_to_tags=self.add_to_tags,
                                  normalize=True,
                                  suffix=self.suffix)
        self.curve_shape = common.get_shape(self.curve)
        self.default_length = curve.get_length(self.curve_shape)

        self._connect_drivers(self.driver_nodes, self.curve_shape)

        if self.length_attr:
            for obj in self.attr_objs:
                attribute.add_header_attribute(obj, f'{self.namer.name}_ATTRIBUTES'.upper())
            nodes = add_length_attribute(self.curve, self.attr_objs)
            self.curve_info = nodes[0]
            self.length_mult = nodes[1]

    def create_driver_nodes(self):
        """Creates the nodes providing the curve cv positions, in cv order.

        Every driver gets a decomposeMatrix for its world position. With use_tangents, pointMatrixMult
        tangent points along the aim axis are added around it (in tangent, position, out tangent; the first
        driver has no in tangent, the last no out tangent) and their distance is driven by tangentIn and
        tangentOut attributes added under a TANGENTS header on the matching attr_obj.

        Returns:
            list[str]: Driver nodes, one per curve cv.
        """
        driver_nodes = []
        axis = self.aim_axis[-1]
        for i, driver in enumerate(self.drivers):
            if self.use_tangets:
                axes = ['{}{}'.format(sign, axis) for sign in '+-']
                if not cmds.attributeQuery('TANGENTS', node=self.attr_objs[i], exists=True):
                    attribute.add_header_attribute(self.attr_objs[i], 'TANGENTS')
                if i == 0:
                    nodes = transform.create_axis_nodes(driver, axes=[axes[0]])
                    self._add_connect_tangent(self.attr_objs[i], nodes[0], 'tangentOut', axis)
                    nodes.reverse()
                elif i == len(self.drivers) - 1:
                    nodes = transform.create_axis_nodes(driver, axes=[axes[1]])
                    self._add_connect_tangent(self.attr_objs[i], nodes[0], 'tangentIn', axis)
                else:
                    nodes = transform.create_axis_nodes(driver, axes=axes)
                    nodes = [nodes[0], nodes[-1], nodes[1]]
                    self._add_connect_tangent(self.attr_objs[i], nodes[0], 'tangentIn', axis)
                    self._add_connect_tangent(self.attr_objs[i], nodes[2], 'tangentOut', axis)
                driver_nodes.extend(nodes)
            else:
                decomp = common.create_node('decomposeMatrix', driver)
                cmds.connectAttr(driver + '.worldMatrix', decomp + '.inputMatrix')
                driver_nodes.append(decomp)
        return driver_nodes

    def get_driver_positions(self):
        """Gets the current positions output by the driver nodes, used to create the curve cvs.

        Returns:
            list[tuple[float, float, float]]: One position per driver node.
        """
        positions = []
        for node in self.driver_nodes:
            attr = '.output'
            if cmds.objectType(node, isType='decomposeMatrix'):
                attr = '.outputTranslate'
            positions.extend(cmds.getAttr(node + attr))
        return positions

    @staticmethod
    def _add_connect_tangent(attr_obj, node, attr_name, axis):
        """Adds a tangent attribute (if missing) and connects it to a tangent node inPoint axis.

        tangentIn values are negated through a multDoubleLinear before being connected.

        Args:
            attr_obj (str): Object holding the tangent attribute.
            node (str): pointMatrixMult tangent node.
            attr_name (str): 'tangentIn' or 'tangentOut'.
            axis (str): Axis letter, eg. 'x'.
        """
        attr = attr_name
        if not cmds.attributeQuery(attr, node=attr_obj, exists=True):
            attr = attribute.add_attribute(attr_obj, attr_name, min=0.0, dv=1.0)
        if attr_name == 'tangentIn':
            mult = common.create_node('multDoubleLinear', attr_obj, add_to_tags='tangent')
            cmds.setAttr(mult + '.input2', -1.0)
            cmds.connectAttr(attr_obj + '.{}'.format(attr), mult + '.input1')
            cmds.connectAttr(mult + '.output', node + '.inPoint{}'.format(axis.upper()))
        else:
            cmds.connectAttr(attr_obj + '.{}'.format(attr), node + '.inPoint{}'.format(axis.upper()))

    @staticmethod
    def _connect_drivers(driver_nodes, curve_shape):
        """Connects each driver node output to the curve control point with the same index.

        Args:
            driver_nodes (list[str]): decomposeMatrix / pointMatrixMult nodes in cv order.
            curve_shape (str): Curve shape.
        """
        for i in range(len(driver_nodes)):
            # tangent points are pointMatrixMult nodes (created as pointMatrixMultDL in Maya 2027+), positions
            # are decomposeMatrix nodes
            if cmds.objectType(driver_nodes[i], isType='decomposeMatrix'):
                cmds.connectAttr(driver_nodes[i] + '.outputTranslate', curve_shape + '.controlPoints[{}]'.format(i))
            else:
                cmds.connectAttr(driver_nodes[i] + '.output', curve_shape + '.controlPoints[{}]'.format(i))


class SplineSampler(Spline):
    """ Spline driven by the given transforms and sampled into matrices/driven transforms.

        Args (on top of Spline ones):
            driven (list[str] | None): transforms driven by the samples (None entries are skipped).
            sample_params (list[float] | None): samples position along the curve (0-1), evenly spread if None.
            sample_positions (list[list[float]] | None): world positions the samples start closest to (eg. the
                joints they drive), overrides sample_params. See closest_fractions().
            up_axis (str): samples up axis (eg: +y).
            offset_matrix (bool): if True drives the driven offsetParentMatrix, otherwise their srt.
            twist (bool): if True the up vector is interpolated from the drivers up axis along the curve.
            object_up (str | None): up object used when twist is False.
            stretch (bool): if True adds stretch/compress attributes to the drivers.
            aim_next (bool): if True every sample aims at the next sample instead of following the
                curve tangent (the last one aims away from the previous sample). The up vector
                (twist) is the same one the curve tangent mode uses.
    """
    def __init__(self,
                 name,
                 drivers=[],
                 driven=None,
                 attr_objs=None,
                 sample_params=None,
                 sample_positions=None,
                 degree=3,
                 bezier=True,
                 use_tangents=True,
                 aim_axis='+x',
                 up_axis='+y',
                 offset_matrix=True,
                 twist=True,
                 object_up=None,
                 scale=True,
                 periodic=False,
                 add_to_tags=None,
                 suffix='crv',
                 stretch=True,
                 length_attr=False,
                 aim_next=False
                 ):
                    
        if stretch and not length_attr:
            length_attr = True

        super(SplineSampler, self).__init__(name,
                                            drivers=drivers,
                                            attr_objs=attr_objs,
                                            degree=degree,
                                            bezier=bezier,
                                            use_tangents=use_tangents,
                                            aim_axis=aim_axis,
                                            periodic=periodic,
                                            add_to_tags=add_to_tags,
                                            suffix=suffix,
                                            length_attr=length_attr)
        self.driven = driven
        self.up_axis = up_axis
        self.object_up = object_up
        self.offset_matrix = offset_matrix
        self.sample_params = sample_params
        self.aim_next = aim_next

        if sample_positions:
            # computed once the curve exists
            self.sample_params = [0.0] * len(sample_positions)
        elif not self.sample_params and self.driven:
            self.sample_params = lerp(0.0001, 0.9999, num=len(driven))
        self.sample_base_names = create_chain_names(len(self.sample_params), name=self.namer.name, add_to_tags='sample')

        self.build_spline()
        if sample_positions:
            self.sample_params = closest_fractions(self.curve_shape, sample_positions)

        self.motion_paths, self.sample_matrices = self._create_samples()
        
        if stretch:
            self._stretch_setup()
        # up vector setup comes before the aim setup, which reads the motion paths up vectors
        if twist:
            self._twist_setup()
        if not twist:
            self._connect_up_vector()
        if aim_next:
            self._aim_setup()
        if driven:
            self._connect_driven()

    def _create_samples(self):
        """Creates a motionPath (fraction mode, vector world up) and composeMatrix per sample param.

        Each param is stored on the curve shape as a sampleNN attribute driving the motion path uValue.

        Returns:
            tuple[list[str], list[str]]: Motion path nodes, composeMatrix nodes (translate and rotate).
        """
        motion_paths = []
        sample_matrices = []
        for i, obj in enumerate(self.sample_params):
            # add sample param attribute to curve
            attribute.add_attribute(self.curve_shape, f'sample{i:02d}', dv=self.sample_params[i])
            mpath = common.create_node('motionPath', self.sample_base_names[i], add_to_tags='percent')
            cmds.setAttr(mpath + '.fractionMode', True)
            cmds.setAttr(mpath + '.worldUpVector', *AXIS_STR_TO_MVEC[self.up_axis])
            cmds.setAttr(mpath + '.frontAxis', AXIS_STR_TO_ATTR[self.aim_axis])
            cmds.setAttr(mpath + '.upAxis', AXIS_STR_TO_ATTR[self.up_axis])
            cmds.setAttr(mpath + '.worldUpType', 3)
            cmds.connectAttr(self.curve_shape + f'.sample{i:02d}', mpath + '.uValue')
            cmds.connectAttr(self.curve_shape + '.worldSpace[0]', mpath + '.geometryPath')
            comp_mtx = common.create_node('composeMatrix', self.sample_base_names[i])
            cmds.connectAttr(mpath + '.allCoordinates', comp_mtx + '.inputTranslate')
            cmds.connectAttr(mpath + '.rotate', comp_mtx + '.inputRotate')
            motion_paths.append(mpath)
            sample_matrices.append(comp_mtx)
        return motion_paths, sample_matrices

    def _connect_driven(self):
        """Connects the sample matrices to the driven transforms, skipping None entries.

        The matrix is made local to the driven parent (if any), then connected to offsetParentMatrix or,
        if offset_matrix is False, decomposed into translate, rotate and scale.
        """
        for i, obj in enumerate(self.driven):
            if obj:
                parent = common.get_parent(obj)
                if parent:
                    mult_matrix = common.create_node('multMatrix', self.sample_matrices[i], add_to_tags='offset')
                    cmds.connectAttr(self.sample_matrices[i] + '.outputMatrix', mult_matrix + '.matrixIn[0]')
                    cmds.connectAttr(parent + '.worldInverseMatrix[0]', mult_matrix + '.matrixIn[1]')
                    if self.offset_matrix:
                        cmds.connectAttr(mult_matrix + '.matrixSum', obj + '.offsetParentMatrix')
                    else:
                        decomp = common.create_node('decomposeMatrix', obj)
                        cmds.connectAttr(mult_matrix + '.matrixSum', decomp + '.inputMatrix')
                        cmds.connectAttr(decomp + '.outputTranslate', obj + '.translate')
                        cmds.connectAttr(decomp + '.outputRotate', obj + '.rotate')
                        cmds.connectAttr(decomp + '.outputScale', obj + '.scale')
                else:
                    if self.offset_matrix:
                        cmds.connectAttr(self.sample_matrices[i] + '.outputMatrix', obj + '.offsetParentMatrix')
                    else:
                        decomp = common.create_node('decomposeMatrix', obj)
                        cmds.connectAttr(self.sample_matrices[i] + '.outputMatrix', decomp + '.inputMatrix')
                        cmds.connectAttr(decomp + '.outputTranslate', obj + '.translate')
                        cmds.connectAttr(decomp + '.outputRotate', obj + '.rotate')
                        cmds.connectAttr(decomp + '.outputScale', obj + '.scale')

    def _aim_setup(self):
        """ Aims each sample at the next one, the last sample aims away from the previous one.
            The secondary axis is aligned to the sample motion path up vector, keeping the twist.
        """
        if len(self.sample_matrices) < 2:
            return

        aim_vec = list(AXIS_STR_TO_MVEC[self.aim_axis])
        up_vec = list(AXIS_STR_TO_MVEC[self.up_axis])
        # positions are read from the non aimed samples, aiming doesn't move them
        targets = list(self.sample_matrices)
        last = len(targets) - 1
        aim_nodes = []
        for i, mpath in enumerate(self.motion_paths):
            aim_node = common.create_node('aimMatrix', self.sample_base_names[i], add_to_tags='aim')
            if i < last:
                target = targets[i + 1]
                primary_axis = aim_vec
            else:
                target = targets[i - 1]
                primary_axis = [-v for v in aim_vec]

            cmds.connectAttr(targets[i] + '.outputMatrix', aim_node + '.inputMatrix')
            cmds.connectAttr(target + '.outputMatrix', aim_node + '.primaryTargetMatrix')
            cmds.setAttr(aim_node + '.primaryMode', 1)
            cmds.setAttr(aim_node + '.primaryInputAxis', *primary_axis, type='double3')

            # align mode: secondary axis follows the same world up vector the motion path uses
            cmds.setAttr(aim_node + '.secondaryMode', 2)
            cmds.setAttr(aim_node + '.secondaryInputAxis', *up_vec, type='double3')
            up_source = cmds.listConnections(mpath + '.worldUpVector', source=True, destination=False, plugs=True)
            if up_source:
                cmds.connectAttr(up_source[0], aim_node + '.secondaryTargetVector')
            else:
                cmds.setAttr(aim_node + '.secondaryTargetVector', *cmds.getAttr(mpath + '.worldUpVector')[0], type='double3')

            aim_nodes.append(aim_node)

        self.sample_matrices = aim_nodes

    def _connect_up_vector(self):
        """Drives every motion path world up vector with the object_up up_axis direction."""
        up_node = transform.create_axis_nodes(self.object_up, axes=[self.up_axis], position=False, local=True)[0]
        for mpath in self.motion_paths:
            cmds.connectAttr(up_node + '.output', mpath + '.worldUpVector')
    
    def _stretch_setup(self):
        """Adds stretch, compress, spline scale and spline offset proxy attributes on the drivers.

        Sample uValues become sample * spline_scale * length factor + spline_offset / arc length, where the
        length factor blends between 1 (follow the curve) and 1 / normalised length (keep the rest length)
        using the stretch or compress attribute depending on the curve being longer or shorter than at rest.
        Samples past the curve ends are extrapolated along the aim axis of the first or last driver.
        Replaces sample_matrices with the resulting blendMatrix nodes.
        """
        # add proxy attributes to drivers
        stretch_attr = f'{self.namer.name}_stretch'
        compress_attr = f'{self.namer.name}_compress'
        spline_scale_attr = f'{self.namer.name}_spline_scale'
        spline_offset_attr = f'{self.namer.name}_spline_offset'
        attribute.add_proxy_attribute(self.drivers, stretch_attr, min=0.0, max=1.0, dv=1.0)
        attribute.add_proxy_attribute(self.drivers, compress_attr, min=0.0, max=1.0, dv=1.0)
        attribute.add_proxy_attribute(self.drivers, spline_scale_attr, min=0.0, dv=1.0)
        attribute.add_proxy_attribute(self.drivers, spline_offset_attr, dv=0.0)
        
        # scaling spline offset based on arc length
        lengthdiv = common.create_node('multiplyDivide', self.namer.name, add_to_tags=['length', 'rec'])
        offset_mult = common.create_node('multDoubleLinear', self.namer.name, add_to_tags=['spline', 'offset'])
        
        cmds.setAttr(lengthdiv + '.operation', 2)
        cmds.setAttr(lengthdiv + '.input1X', 1.0)
        
        cmds.connectAttr(self.curve_info + '.arcLength', lengthdiv + '.input2X')
        
        cmds.connectAttr(self.drivers[0] + f'.{spline_offset_attr}', offset_mult + '.input1')
        cmds.connectAttr(lengthdiv + '.outputX', offset_mult + '.input2')
        
        # attribute blending setup
        multdiv = common.create_node('multiplyDivide', self.namer.name, add_to_tags=['length', 'factor'])
        compress_blend = common.create_node('blendTwoAttr', self.namer.name, add_to_tags=['compress', 'blend'])
        stretch_blend = common.create_node('blendTwoAttr', self.namer.name, add_to_tags=['stretch', 'blend'])
        length_cond = common.create_node('condition', self.namer.name, add_to_tags=['length', 'factor'])
        
        cmds.setAttr(multdiv + '.operation', 2)
        cmds.setAttr(multdiv + '.input1X', 1.0)
        
        cmds.setAttr(compress_blend + '.input[1]', 1.0)
        
        cmds.setAttr(stretch_blend + '.input[1]', 1.0)
        
        cmds.setAttr(length_cond + '.operation', 2)
        cmds.setAttr(length_cond + '.secondTerm', 1.0)
        
        cmds.connectAttr(self.length_mult + '.output', multdiv + '.input2X')
        cmds.connectAttr(multdiv + '.outputX', compress_blend + '.input[0]')
        cmds.connectAttr(multdiv + '.outputX', stretch_blend + '.input[0]')
        
        cmds.connectAttr(self.drivers[0] + f'.{compress_attr}', compress_blend + '.attributesBlender')
        cmds.connectAttr(self.drivers[0] + f'.{stretch_attr}', stretch_blend + '.attributesBlender')
        
        cmds.connectAttr(self.length_mult + '.output', length_cond + '.firstTerm')
        cmds.connectAttr(compress_blend + '.output', length_cond + '.colorIfFalseR')
        cmds.connectAttr(stretch_blend + '.output', length_cond + '.colorIfTrueR')
        
        sample_blends = []
        # setting up stretch compress for each sample
        for i, mpath in enumerate(self.motion_paths):
            base_name = self.sample_base_names[i]
            
            scale_mult = common.create_node('multDoubleLinear', base_name, add_to_tags=['spline', 'scale'])
            offset_add = common.create_node('addDoubleLinear', base_name, add_to_tags=['spline', 'offset'])
            offset_neg = common.create_node('addDoubleLinear', base_name, add_to_tags=['spline', 'offset', 'neg'])
            offset_comp = common.create_node('composeMatrix', base_name, add_to_tags=['spline', 'offset'])
            offset_mmtx = common.create_node('multMatrix', base_name, add_to_tags=['spline', 'offset'])
            offset_cond = common.create_node('condition', base_name, add_to_tags=['spline', 'offset'])
            factor_mult = common.create_node('multDoubleLinear', base_name, add_to_tags=['length', 'factor'])
            compress_cond = common.create_node('condition', base_name, add_to_tags=['compress'])
            compress_add = common.create_node('addDoubleLinear', base_name, add_to_tags=['compress'])
            compress_mult = common.create_node('multDoubleLinear', base_name, add_to_tags=['compress'])
            compress_comp = common.create_node('composeMatrix', base_name, add_to_tags=['compress'])
            compress_mmtx = common.create_node('multMatrix', base_name, add_to_tags=['compress'])
            compress_blmtx = common.create_node('blendMatrix', base_name, add_to_tags=['compress'])

            sample_blends.append(compress_blmtx)
            
            cmds.setAttr(compress_cond + '.operation', 2)
            cmds.setAttr(compress_cond + '.secondTerm', 1.0)
            cmds.setAttr(compress_cond + '.colorIfTrueR', 1.0)
            cmds.setAttr(compress_cond + '.colorIfFalseR', 0.0)
            
            cmds.setAttr(compress_add + '.input2', -1.0)
            
            cmds.setAttr(offset_cond + '.operation', 4)
            cmds.setAttr(offset_cond + '.colorIfTrueR', 1.0)
            cmds.setAttr(offset_cond + '.colorIfFalseR', 0.0)
            
            cmds.connectAttr(self.curve_shape + f'.sample{i:02d}', scale_mult + '.input1')
            cmds.connectAttr(self.drivers[0] + f'.{spline_scale_attr}', scale_mult + '.input2')
            
            cmds.connectAttr(factor_mult + '.output', offset_add + '.input1')
            cmds.connectAttr(offset_mult + '.output', offset_add + '.input2')

            cmds.connectAttr(offset_add + '.output', mpath + '.uValue', f=True)
            cmds.connectAttr(offset_add + '.output', compress_add + '.input1')
            cmds.connectAttr(offset_add + '.output', compress_cond + '.firstTerm')
            
            cmds.connectAttr(compress_mult + '.output', offset_neg + '.input1')
            cmds.connectAttr(self.curve_info + '.arcLength', offset_neg + '.input2')
            cmds.connectAttr(offset_neg + '.output', offset_comp + '.inputTranslate{}'.format(self.aim_axis[-1].upper()))
            
            cmds.connectAttr(offset_comp + '.outputMatrix', offset_mmtx + '.matrixIn[0]')
            cmds.connectAttr(self.drivers[0] + '.worldMatrix[0]', offset_mmtx + '.matrixIn[1]')
            cmds.connectAttr(offset_mmtx + '.matrixSum', compress_blmtx + '.target[1].targetMatrix')
            
            cmds.connectAttr(offset_add + '.output', offset_cond + '.firstTerm')
            cmds.connectAttr(offset_cond + '.outColorR', compress_blmtx + '.target[1].weight')
            
            cmds.connectAttr(scale_mult + '.output', factor_mult + '.input1')
            cmds.connectAttr(length_cond + '.outColorR', factor_mult + '.input2')
            
            cmds.connectAttr(compress_add + '.output', compress_mult + '.input1')
            cmds.connectAttr(self.curve_info + '.arcLength', compress_mult + '.input2')
            cmds.connectAttr(compress_mult + '.output', compress_comp + '.inputTranslate{}'.format(self.aim_axis[-1].upper()))
            
            cmds.connectAttr(compress_comp + '.outputMatrix', compress_mmtx + '.matrixIn[0]')
            cmds.connectAttr(self.drivers[-1] + '.worldMatrix[0]', compress_mmtx + '.matrixIn[1]')
            cmds.connectAttr(compress_mmtx + '.matrixSum', compress_blmtx + '.target[0].targetMatrix')
            
            cmds.connectAttr(compress_cond + '.outColorR', compress_blmtx + '.target[0].weight')
            
            cmds.connectAttr(self.sample_matrices[i] + '.outputMatrix', compress_blmtx + '.inputMatrix')
            
        self.sample_matrices = sample_blends
        
    def _twist_setup(self):
        """Drives each motion path world up vector by interpolating the drivers up_axis vectors along the curve.

        A ramp per sample holds the drivers world up vectors at their closest curve parameters and is
        sampled at the closest parameter of the sample position.
        """
        driver_nearest_nodes = []
        driver_point_mtxs = []
        rotate_axis = self.aim_axis[-1].upper()
        for i, driver in enumerate(self.drivers):
            nearest_node = common.create_node('nearestPointOnCurve', driver, add_to_tags='twist')
            point_mtx = common.create_node('pointMatrixMult', driver, add_to_tags='twist')
            cmds.setAttr(point_mtx + '.inPoint', *AXIS_STR_TO_MVEC[self.up_axis])
            cmds.setAttr(point_mtx + '.vectorMultiply', True)
            cmds.connectAttr(self.position_nodes[i] + '.outputTranslate', nearest_node + '.inPosition')
            cmds.connectAttr(self.curve_shape + '.worldSpace[0]', nearest_node + '.inputCurve')
            cmds.connectAttr(driver + '.worldMatrix[0]', point_mtx + '.inMatrix')
            driver_nearest_nodes.append(nearest_node)
            driver_point_mtxs.append(point_mtx)
        driven_nearest_nodes = []
        for mpath in self.motion_paths:
            remap = common.create_node('ramp', mpath, add_to_tags='twist')
            nearest_node = common.create_node('nearestPointOnCurve', mpath, add_to_tags='twist')
            cmds.connectAttr(remap + '.outColor',  mpath + '.worldUpVector')
            cmds.connectAttr(mpath + '.allCoordinates', nearest_node + '.inPosition')
            cmds.connectAttr(self.curve_shape + '.worldSpace[0]', nearest_node + '.inputCurve')
            cmds.connectAttr(nearest_node + '.parameter', remap + '.vCoord')
            for i, driver in enumerate(self.drivers):
                cmds.connectAttr(driver_point_mtxs[i] + '.output', remap + '.colorEntryList[{}].color'.format(i))
                cmds.connectAttr(driver_nearest_nodes[i] + '.parameter', remap + '.colorEntryList[{}].position'.format(i))
            driven_nearest_nodes.append(nearest_node)


def closest_fractions(curve_shape, positions):
    """ Returns the curve length fractions (motion path fraction mode uValues) of the closest curve points to
    world positions, kept in (0.0001, 0.9999) like the evenly spread samples.

    Args:
        curve_shape (str): Nurbs curve shape.
        positions (list[list[float] | om.MVector | om.MPoint]): World positions.

    Returns:
        list[float]: One fraction per position, in the positions order.
    """
    curve_fn = om.MFnNurbsCurve(om.MSelectionList().add(curve_shape).getDagPath(0))
    length = curve_fn.length()
    fractions = []
    for position in positions:
        _, param = curve_fn.closestPoint(om.MPoint(*list(position)[:3]), space=om.MSpace.kWorld)
        fractions.append(min(max(curve_fn.findLengthFromParam(param) / length, 0.0001), 0.9999))
    return fractions


def add_length_attribute(crv, attr_objs):
    """Adds a normalised curve length attribute (current arc length / rest length) on the given objects.

    The attribute is named '<curve basename>_length' and is not keyable.

    Args:
        crv (str): Curve transform.
        attr_objs (list[str]): Objects receiving the length attribute.

    Returns:
        list[str]: curveInfo node, multDoubleLinear node outputting the normalised length.
    """
    base_name = Name(crv).get_basename(namespace=False)
    curve_shape = common.get_shape(crv)
    curve_info = common.create_node('curveInfo', crv, add_to_tags='length')
    mult = common.create_node('multDoubleLinear', crv, add_to_tags='length')

    cmds.connectAttr(curve_shape + '.worldSpace[0]', curve_info + '.inputCurve')
    cmds.connectAttr(curve_info + '.arcLength', mult + '.input1')
    cmds.setAttr(mult + '.input2', 1/curve.get_length(curve_shape))
    attr = f'{base_name}_length'
    for obj in attr_objs:
        if not cmds.attributeQuery(attr, node=obj, exists=True):
            attribute.add_attribute(obj, attr, keyable=False)
        cmds.connectAttr(mult + '.output', '{}.{}'.format(obj, attr))
        
    return [curve_info, mult]
