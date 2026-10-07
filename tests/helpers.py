"""Shared test helpers, the tests run in mayapy through run_tests.py."""
import unittest

import maya.cmds as cmds
import maya.api.OpenMaya as om

from rigging.builder import builder
from rigging.utils import math


def module_classes():
    """ Returns {class name: class} of every rig module (looked up at call time, reload safe). """
    return {cls.__name__: cls for classes in builder.module_library().values() for cls in classes}


def position(node):
    return om.MVector(cmds.xform(node, query=True, translation=True, worldSpace=True))


def axis(matrix, name):
    """ Matrix axis vector, eg. '+x', '-z'. """
    return math.get_axis_vector(matrix, name)


def is_orthonormal(matrix, tolerance=1e-4):
    x, y, z = [om.MVector(matrix[i], matrix[i + 1], matrix[i + 2]) for i in (0, 4, 8)]
    return (all(abs(v.length() - 1.0) < tolerance for v in (x, y, z)) and
            abs(x * y) < tolerance and abs(y * z) < tolerance and (x ^ y) * z > 0.999)


def create_drivers(*names):
    """ Stand-in driver transforms (eg. 'spineEnd_srt', 'head_ctrl') for module inputs. """
    return [cmds.createNode('transform', name=name) for name in names]


class MayaTestCase(unittest.TestCase):
    """ Every test starts in a new scene. """

    def setUp(self):
        cmds.file(new=True, force=True)

    def assertVectorsClose(self, a, b, tolerance=1e-3, msg=None):
        distance = (om.MVector(a) - om.MVector(b)).length()
        self.assertLess(distance, tolerance, msg or '{} != {} ({})'.format(list(a), list(b), distance))

    def assertMatricesClose(self, a, b, tolerance=1e-4, msg=None):
        for i, (x, y) in enumerate(zip(list(a), list(b))):
            self.assertAlmostEqual(x, y, delta=tolerance, msg=msg or 'matrix element {} differs'.format(i))
