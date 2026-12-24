import os
import time
from unittest.mock import patch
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


class EndTimeTests(unittest.TestCase):
    PROPS = "ActiveState=active\nRuntimeMaxUSec=12h\nActiveEnterTimestampMonotonic=1000000"

    def setUp(self):
        self._tz = os.environ.get("TZ")
        os.environ["TZ"] = "UTC"
        time.tzset()

    def tearDown(self):
        if self._tz is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = self._tz
        time.tzset()

    def test_unit_limit(self):
        for value, seconds in (("15min", 900), ("2h", 7200)):
            props = f"ActiveState=active\nRuntimeMaxUSec={value}\nActiveEnterTimestampMonotonic=1000000"
            self.assertEqual(applet.summary(props, None, 61, []).remaining, seconds - 60)
        self.assertIsNone(applet.summary("ActiveState=active\nRuntimeMaxUSec=infinity", None, 1, []).remaining)

    def test_end_timer(self):
        now = 1_800_000_000
        status = applet.summary(self.PROPS, None, 61, [], end=now + 5400, wall=now)
        self.assertEqual((status.remaining, status.until), (5400, "09:30"))
        self.assertEqual(applet.summary(self.PROPS, None, 61, [], end=now - 5, wall=now).remaining, 0)

    def test_missing_end_never_uses_ceiling(self):
        blind = applet.summary(self.PROPS, None, 61, [], end=None, wall=1, timed=True)
        self.assertEqual((blind.remaining, blind.until, blind.title), (None, None, "Actif, fin à vérifier"))

    def test_earliest_active_timer(self):
        out = ("ActiveState=active\nNextElapseUSecRealtime=@1800005400\n\n"
               "ActiveState=active\nNextElapseUSecRealtime=@1800003600\n\n"
               "ActiveState=inactive\nNextElapseUSecRealtime=@1800000060\n\n"
               "ActiveState=active\nNextElapseUSecRealtime=n/a\n")
        with patch.object(applet.subprocess, "check_output", return_value=out) as call:
            self.assertEqual(applet.end_time("fin-*.timer"), 1800003600)
        self.assertEqual(call.call_args.args[0][-2:], ["--", "fin-*.timer"])
        with patch.object(applet.subprocess, "check_output", return_value=""):
            self.assertIsNone(applet.end_time("fin-*.timer"))
