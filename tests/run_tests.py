"""Runs the rigging tests in Maya batch mode (mayapy), UI tests included (offscreen Qt).

Usage:
    mayapy rigging/tests/run_tests.py                  # every test
    mayapy rigging/tests/run_tests.py test_guides      # one test file
    mayapy rigging/tests/run_tests.py test_ui -k dirty # unittest -k filter

    "C:/Program Files/Autodesk/Maya2023/bin/mayapy.exe" rigging/tests/run_tests.py
"""
import logging
import os
import sys
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPTS_DIR = os.path.dirname(os.path.dirname(TESTS_DIR))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')

# the QApplication has to exist before maya.standalone, which would create a QGuiApplication (no widgets)
try:
    from PySide6 import QtWidgets
except ImportError:
    from PySide2 import QtWidgets
APP = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv[:1])

import maya.standalone
maya.standalone.initialize()


def main(argv):
    # the package sets its logger level on import, quieted afterwards (build messages)
    import rigging
    logging.getLogger('rigging').setLevel(logging.ERROR)
    pattern = 'test_*.py'
    filters = []
    args = list(argv)
    if '-k' in args:
        index = args.index('-k')
        filters = [args[index + 1]]
        del args[index:index + 2]
    if args:
        pattern = args[0] if args[0].endswith('.py') else args[0] + '.py'

    loader = unittest.TestLoader()
    if filters:
        loader.testNamePatterns = ['*{}*'.format(name) for name in filters]
    suite = loader.discover(TESTS_DIR, pattern=pattern, top_level_dir=SCRIPTS_DIR)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return result.wasSuccessful()


if __name__ == '__main__':
    success = main(sys.argv[1:])
    maya.standalone.uninitialize()
    sys.exit(0 if success else 1)
