import unittest
from pathlib import Path
from unittest.mock import patch

from config_setup import cli


class WindowsLauncherTests(unittest.TestCase):
    def test_public_command_does_not_claim_setup(self):
        script = (Path(__file__).resolve().parents[1] / "install.ps1").read_text("utf-8-sig")
        self.assertIn("Join-Path $bin 'tothless.cmd'", script)
        self.assertIn("Get-Command tothless ", script)
        self.assertIn("Get-Command tl ", script)
        self.assertIn("Join-Path $bin 'tl.cmd'", script)
        self.assertNotIn("Get-Command setup ", script)
        self.assertNotIn("Join-Path $bin 'setup.cmd'", script)

    @patch.object(cli, "PROGRAM", "tothless")
    def test_windows_help(self):
        with self.assertRaisesRegex(ValueError, "tothless --help"):
            with patch.object(cli, "interactive", return_value=False):
                cli.execute_local(cli.parse([]), print, cli.detect())
