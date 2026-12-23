from pathlib import Path
import os
import subprocess
import tempfile
import unittest


class Installation(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as work:
            data = Path(work)
            env = dict(os.environ, XDG_DATA_HOME=work)
            subprocess.run(["sh", "install.sh"], env=env, check=True)
            entry, = (data / "applications").glob("*.desktop")
            self.assertIn("X-CosmicApplet=true", entry.read_text())
            self.assertIn("X-HostWaylandDisplay=true", entry.read_text())
            target = data / entry.stem
            for name in ("applet.py", "panel.py"):
                code = (target / name).read_text()
                self.assertEqual(code, Path(name).read_text())
                compile(code, name, "exec")
            subprocess.run(["sh", "install.sh", "remove"], env=env, check=True)
            self.assertFalse(target.exists() or entry.exists())
