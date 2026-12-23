import unittest
import applet


class SshTests(unittest.TestCase):
    def test_lifetime(self):
        unit = "ActiveState=active\nActiveEnterTimestampMonotonic=100000000\n"
        state = applet.summary(unit, 1800, 130, ["10.5.0.1:7777","10.5.0.1:8888"])
        self.assertTrue(state.active)
        self.assertEqual(state.remaining, 1770)
        self.assertEqual(len(state.connections), 2)
        self.assertEqual(applet.summary(unit, 1800, 2000, []).remaining, 0)
        self.assertIsNone(applet.summary(unit, None, 130, []).remaining)

    def test_inactive(self):
        state = applet.summary("ActiveState=inactive", 1800, 2000, ["10.5.0.1:7777"])
        self.assertFalse(state.active)
        self.assertFalse(state.connections)
        with self.assertRaises(ValueError):
            applet.summary("", 1800, 0, [])
