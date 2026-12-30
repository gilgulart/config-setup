import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config_setup.inventory import scan
from config_setup.system import detect, wsl_command


class DetectionTests(unittest.TestCase):
    @patch("platform.system", return_value="Linux")
    @patch(
        "platform.freedesktop_os_release",
        return_value={"ID": "ubuntu", "VERSION_ID": "24.04"},
    )
    def test_linux(self, release, system):
        with patch("platform.machine", return_value="x86_64"):
            for kernel, expected in [
                ("6.8-generic", "ubuntu"),
                ("6.6-microsoft-standard-WSL2", "wsl"),
                ("4.4-Microsoft", "unsupported"),
            ]:
                with patch("platform.release", return_value=kernel):
                    self.assertEqual(detect().scenario, expected)
            release.return_value["VERSION_ID"] = "22.04"
            self.assertFalse(detect().supported)

    @patch("platform.system", return_value="Windows")
    @patch("platform.version", return_value="10.0.22631")
    @patch("platform.machine", return_value="AMD64")
    def test_native_windows(self, machine, version, system):
        with patch.dict(os.environ, WSL_DISTRO_NAME="Ubuntu"):
            self.assertEqual(detect().scenario, "windows")
            self.assertEqual(detect().arch, "x86_64")
            self.assertTrue(detect().supported)
            machine.return_value = "ARM64"
            self.assertFalse(detect().supported)

    @patch("subprocess.run")
    def test_distro(self, run):
        run.return_value.stdout = "Ubuntu-24.04\r\n".encode("utf-16-le")
        args = ["setup", "plan", "a b"]
        self.assertEqual(
            wsl_command("Ubuntu-24.04", args),
            ["wsl.exe", "--distribution", "Ubuntu-24.04", "--exec", *args],
        )
        for invalid in ["Ubuntu", "--help", ""]:
            with self.assertRaises(ValueError):
                wsl_command(invalid, args)

    @patch("config_setup.inventory.os.name", "posix")
    def test_inventory_does_not_start_apps(self):
        with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
            config = Path(home, ".bashrc")
            config.write_text("private")
            with patch("subprocess.run") as run, patch("shutil.which") as which:
                which.side_effect = {"codex": "/bin/codex"}.get
                self.assertEqual(scan("ubuntu"), {"codex": "/bin/codex"})
                run.assert_not_called()
            self.assertEqual(config.read_text(), "private")
            self.assertEqual(list(Path(home).iterdir()), [config])

    @patch("shutil.which", side_effect={"git": "/usr/bin/git"}.get)
    @patch("subprocess.run")
    @patch("config_setup.inventory.os.name", "posix")
    def test_version(self, run, which):
        run.return_value.stdout = "git version 2.43.0\n"
        self.assertEqual(scan("ubuntu"), {"git": "/usr/bin/git (2.43.0)"})

    @patch("shutil.which", side_effect={"npm": "/mnt/c/Program Files/nodejs/npm"}.get)
    def test_host_npm_is_not_local(self, which):
        with patch("os.name", "posix"):
            self.assertNotIn("npm", scan("wsl"))
