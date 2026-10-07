"""Code reload (runs last: reloading replaces every rigging class)."""
import sys
import unittest

from rigging.utils import reload


class TestReload(unittest.TestCase):

    def test_order(self):
        order = reload.reload_order()
        index = order.index
        self.assertLess(index('rigging.utils.globals'), index('rigging.utils.math'))
        self.assertLess(index('rigging.utils.math'), index('rigging.parts.base'))
        self.assertLess(index('rigging.modules.module'), index('rigging.modules.limb.limb'))
        self.assertLess(index('rigging.modules.limb.limb'), index('rigging.modules.limb.wing'))
        self.assertLess(index('rigging.guides.guide'), index('rigging.modules.limb.limb'))
        self.assertLess(index('rigging.builder.builder'), index('rigging.ui.rig_builder'))

    def test_reload_package(self):
        import rigging.modules.limb.limb as limb
        import rigging.modules.limb.wing as wing
        old_limb = limb.Limb
        # tests aren't reloaded, they'd lose their running test case classes
        reload.reload_package(exclude=['rigging.tests'])
        self.assertIsNot(limb.Limb, old_limb)
        self.assertIs(wing.Limb, limb.Limb)
        self.assertIs(limb.Limb.__mro__[1], sys.modules['rigging.modules.module'].RigModule)
