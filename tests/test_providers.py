import os
import tempfile
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from config_setup.planner import Action
from config_setup.providers import commands, install
from config_setup.system import System

UBUNTU = System("ubuntu", "x86_64")
WINDOWS = System("windows", "x86_64")
GIT = Action("git", "git")


@patch("config_setup.providers.subprocess.run")
@patch("config_setup.providers.shutil.which", return_value="/bin/tool")
class ProviderTests(unittest.TestCase):
    def test_preflight(self, which, run):
        for action in (
            Action("herdr", "herdr-app"),
            Action("git", "--bad"),
            Action("git", "git", "off"),
        ):
            with self.assertRaises(ValueError):
                install(UBUNTU, [GIT, action], elevate=True)
        for system in (UBUNTU, WINDOWS, System("ubuntu", "arm64")):
            with self.assertRaises(ValueError):
                install(system, [GIT])
        run.assert_not_called()

    def test_windows(self, which, run):
        install(WINDOWS, [Action("node", "node"), Action("node", "npm")], elevate=True)
        run.assert_called_once()
        args = run.call_args.args[0]
        self.assertEqual(args[0], "winget")
        self.assertIn("OpenJS.NodeJS.LTS", args)
        self.assertIn("--exact", args)

    def test_stop_on_failure(self, which, run):
        run.side_effect = subprocess.CalledProcessError(1, "apt-get")
        with self.assertRaises(ValueError):
            install(UBUNTU, [GIT, Action("shell", "bash")], elevate=True)
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0][:2], ["sudo", "apt-get"])

    def test_postcheck(self, which, run):
        which.side_effect = lambda name: None if name == "git" else name
        with self.assertRaisesRegex(ValueError, "git"):
            install(UBUNTU, [GIT], elevate=True)
        run.assert_called_once()

    def test_nvm(self, which, run):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, NVM_DIR=root):
            with self.assertRaisesRegex(ValueError, "NVM"):
                install(System("wsl", "x86_64"), [GIT, Action("node", "node")], elevate=True)
        run.assert_not_called()

    def test_nvm_checkout_failure(self, which, run):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / ".nvm"
            run.side_effect = [None, subprocess.CalledProcessError(1, "git")]
            with patch.dict(os.environ, NVM_DIR=str(root)), self.assertRaises(ValueError):
                install(UBUNTU, [Action("node", "node")])
            self.assertEqual(run.call_count, 2)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_nvm_existing(self, which, run):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, NVM_DIR=tmp):
            (Path(tmp) / "nvm.sh").touch()
            run.return_value.stdout = "v26.15.1"
            install(UBUNTU, [Action("node", "node"), Action("node", "npm")])
            self.assertEqual(run.call_args_list[0].args[0][0], "bash")
            self.assertTrue(os.environ["PATH"].startswith(tmp))

    def test_npm(self, which, run):
        action = Action("codex", "codex")
        self.assertIn("@openai/codex@0.180.0", commands(UBUNTU, action)[0])
        run.return_value.stdout = "codex-cli 0.180.0"
        install(UBUNTU, [action])
        self.assertEqual(run.call_args_list[0].args[0][0], "npm")

    @patch("config_setup.providers.install_neovim")
    def test_download(self, download, which, run):
        run.return_value.stdout = "NVIM v0.11.5"
        with patch.dict(os.environ):
            install(UBUNTU, [Action("neovim", "nvim")])
        download.assert_called_once()

    def test_wrong_version(self, which, run):
        run.return_value.stdout = "codex-cli 0.1.0"
        with self.assertRaisesRegex(ValueError, "versão"):
            install(UBUNTU, [Action("codex", "codex")])

    def test_windows_npm(self, which, run):
        which.side_effect = lambda name: "C:/Tools/" + name + ".cmd"
        run.return_value.stdout = "codex-cli 0.180.0"
        install(WINDOWS, [Action("codex", "codex")])
        self.assertEqual(run.call_args_list[0].args[0][0], "C:/Tools/npm.cmd")
        self.assertEqual(run.call_args.args[0][0], "C:/Tools/codex.cmd")
