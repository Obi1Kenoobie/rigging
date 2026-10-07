"""Utilities: colors table, data_io import, python source health."""
import importlib
import os
import unittest
import warnings

import maya.cmds as cmds

from rigging.utils import common
from rigging.utils import globals as rig_globals
from rigging.tests.helpers import MayaTestCase

RIGGING_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestColors(MayaTestCase):

    def test_every_color_name_has_an_index(self):
        self.assertEqual(len(rig_globals.COLOR_INDEX), len(rig_globals.COLOR_STR))
        self.assertEqual(set(rig_globals.COLOR_STR), set(rig_globals.COLOR_STR_TO_INDEX))
        self.assertEqual(rig_globals.COLOR_STR_TO_INDEX['black'], 1)
        self.assertEqual(rig_globals.COLOR_STR_TO_INDEX['dark grey'], 2)

    def test_index_to_name(self):
        self.assertEqual(rig_globals.COLOR_INDEX_TO_STR[13], 'red')
        self.assertEqual(rig_globals.COLOR_INDEX_TO_STR[17], 'yellow')
        self.assertEqual(rig_globals.COLOR_INDEX_TO_STR[3], 'grey')

    def test_override_color_round_trip(self):
        node = cmds.createNode('transform')
        for name in rig_globals.COLOR_STR:
            common.set_override_color(node, color=name)
            expected = rig_globals.COLOR_INDEX_TO_STR[rig_globals.COLOR_STR_TO_INDEX[name]]
            self.assertEqual(common.get_override_color(node, asString=True), expected, name)


class TestImports(unittest.TestCase):

    def test_data_io_imports_without_user(self):
        from rigging.utils import data_io
        user = os.environ.pop('USER', None)
        try:
            importlib.reload(data_io)
            self.assertIn('Documents', data_io.DEFAULT_PATH)
        finally:
            if user is not None:
                os.environ['USER'] = user
            importlib.reload(data_io)

    def test_no_invalid_escape_sequences(self):
        """ Invalid escapes warn on python 3.12+ (Maya 2027) and will become errors. """
        problems = []
        for folder, _, files in os.walk(RIGGING_DIR):
            if '__pycache__' in folder:
                continue
            for file_name in files:
                if not file_name.endswith('.py'):
                    continue
                path = os.path.join(folder, file_name)
                with open(path, encoding='utf-8') as source_file:
                    source = source_file.read()
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter('always')
                    compile(source, path, 'exec')
                problems += ['{}:{} {}'.format(path, w.lineno, w.message) for w in caught]
        self.assertEqual(problems, [])
