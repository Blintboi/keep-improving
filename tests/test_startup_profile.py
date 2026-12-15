import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import main


class StartupProfileTests(unittest.TestCase):
    def test_direct_launch_keeps_the_profile_from_the_installer(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            program = path / "app"
            program.mkdir()
            receipt = program / "bundle-install.json"
            data = path / "Áthelyezett profil"
            exe = program / "GameTimeMonitor.exe"
            marker = dict(Marker="GameTimeMonitor.bundle.v1", InstallDir=str(program), DataDir=str(data))
            receipt.write_text(json.dumps(marker), encoding="utf-8-sig")
            self.assertEqual(main.installed_profile(exe), data)
            for change in (dict(InstallDir=str(path)), dict(DataDir=str(program / "data")),
                           dict(DataDir="relative"), dict(Marker="foreign")):
                receipt.write_text(json.dumps(marker | change))
                self.assertIsNone(main.installed_profile(exe))
            receipt.write_text("{")
            self.assertIsNone(main.installed_profile(exe))

    def test_failure_before_monitor_log_is_actionable(self):
        with tempfile.TemporaryDirectory() as root, patch.object(tempfile, "tempdir", root):
            message = main.startup_failure(PermissionError("profile unavailable"))
            log, = Path(root).glob("KeepImproving-startup-*.log")
            self.assertIn(str(log), message)
            self.assertIn("PermissionError: profile unavailable", log.read_text(encoding="utf-8"))
        with patch.object(tempfile, "NamedTemporaryFile", side_effect=OSError):
            self.assertIn("profile unavailable", main.startup_failure(PermissionError("profile unavailable")))
