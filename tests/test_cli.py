import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from config_setup import cli, files
from config_setup.system import System


class CliTests(unittest.TestCase):
    def setUp(self):
        self.player = self.enterContext(patch.object(cli, "player"))
        self.home = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(Path, "home", return_value=self.home))
        self.detect = self.enterContext(patch.object(cli, "detect"))
        self.detect.return_value = System("ubuntu", "x86_64")
        self.enterContext(patch.object(cli, "scan", return_value={"git": "/bin/git"}))
        self.tty = self.enterContext(patch.object(cli, "interactive", return_value=False))

    def invoke(self, *args):
        stream = io.StringIO()
        with redirect_stdout(stream), redirect_stderr(stream):
            code = cli.run(list(args))
        self.output = stream.getvalue()
        return code

    def scenes(self):
        return [call.args[0] for call in self.player.play.call_args_list]

    def test_mascot_demo(self):
        with patch.object(cli, "questionary", None):
            self.assertEqual(self.invoke("mascot"), 0)
            self.assertIn("Tothless", self.output)
            self.player.play.assert_not_called()
            self.tty.return_value = True
            self.assertEqual(self.invoke("mascot", "--no-color"), 0)
            self.player.play.assert_not_called()
            with patch("config_setup.ui.colors_enabled", return_value=True):
                self.assertEqual(self.invoke("mascot"), 0)
            self.assertEqual(self.scenes(), ["demo"])
            self.assertIn("TOTHLESS", self.player.play.call_args.kwargs["caption"])
            self.player.reset_mock()
            self.player.play.side_effect = KeyboardInterrupt
            with patch("config_setup.ui.colors_enabled", return_value=True):
                self.assertEqual(self.invoke("mascot"), 130)
            self.assertEqual(self.scenes(), ["demo"])
        self.detect.assert_not_called()
        self.assertEqual(list(self.home.iterdir()), [])

    def test_silent_commands(self):
        self.tty.return_value = True
        self.assertEqual(self.invoke("--version"), 0)
        self.assertEqual(self.output, cli.VERSION + "\n")
        for op in ("detect", "scan", "plan", "doctor"):
            self.invoke(op, "--module", "git")
        self.invoke("restore", "missing", "--yes")
        self.invoke("restore", "missing", "--no-color")
        self.player.play.assert_not_called()

    @patch("config_setup.modules.changes", return_value=[])
    @patch.object(cli, "questionary")
    def test_no_changes_and_failure(self, questions, changes):
        self.tty.return_value = True
        questions.confirm.return_value.ask.return_value = True
        self.assertEqual(self.invoke("install", "--module", "git"), 0)
        self.player.play.assert_not_called()
        changes.return_value = [files.preview(self.home, "example", b"managed")]
        with patch.object(files, "apply", side_effect=OSError("failure")):
            self.assertEqual(self.invoke("install", "--module", "git"), 1)
        self.assertEqual(self.scenes(), ["peek", "surprise"])
        self.assertIn("failure", self.output)

    def test_automation(self):
        self.assertNotEqual(self.invoke(), 0)
        self.assertEqual(self.invoke("scan", "--no-color"), 0)
        self.assertIn("/bin/git", self.output)
        self.assertNotIn("\033", self.output)
        self.assertNotEqual(self.invoke("install", "--module", "git"), 0)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_windows(self):
        self.detect.return_value = System("windows", "x86_64")
        self.assertNotEqual(self.invoke("scan"), 0)
        self.assertEqual(self.invoke("scan", "--target", "windows"), 0)

    @patch("config_setup.cli.wsl_command", return_value=["wsl.exe"])
    @patch("config_setup.cli.subprocess.run")
    def test_wsl_version(self, execute, command):
        self.detect.return_value = System("windows", "x86_64")
        execute.return_value.returncode = 0
        execute.return_value.stdout = "0.0.0"
        self.assertNotEqual(self.invoke("scan", "--target", "wsl", "--distro", "Ubuntu"), 0)
        execute.assert_called_once()
        execute.return_value.stdout = cli.VERSION
        execute.return_value.returncode = 0
        self.assertEqual(self.invoke("scan", "--target", "wsl", "--distro", "Ubuntu"), 0)
        self.assertEqual(execute.call_args.args[0][-1], "scan")

    @patch("config_setup.providers.install")
    @patch("config_setup.modules.changes", return_value=[])
    def test_elevation(self, changes, install):
        with patch.object(cli, "scan", return_value={}):
            self.assertEqual(self.invoke("plan", "--module", "git"), 0)
            install.assert_not_called()
            self.assertEqual(self.invoke("install", "--module", "git", "--yes"), 0)
            self.assertFalse(install.call_args.kwargs["elevate"])
            self.assertEqual(self.invoke("install", "--module", "git", "--yes", "--elevate"), 0)
            self.assertTrue(install.call_args.kwargs["elevate"])

    @patch("config_setup.modules.changes")
    def test_conflict_and_restore(self, changes):
        path = self.home / "example"
        path.write_bytes(b"secret")
        changes.return_value = [files.preview(self.home, "example", b"managed")]
        self.assertNotEqual(self.invoke("install", "--module", "git", "--yes"), 0)
        self.player.play.assert_not_called()
        self.assertNotIn("secret", self.output)
        self.assertEqual(path.read_bytes(), b"secret")
        self.tty.return_value = True
        ask = MagicMock()
        ask.checkbox.return_value.ask.return_value = ["git"]
        ask.confirm.return_value.ask.side_effect = [True, False]
        with patch.object(cli, "questionary", ask):
            self.assertNotEqual(self.invoke("setup"), 0)
            self.assertEqual(path.read_bytes(), b"secret")
            self.assertEqual(self.scenes(), ["welcome", "sleep"])
            self.player.reset_mock()
            ask.confirm.return_value.ask.side_effect = [True, True]
            self.assertEqual(self.invoke("setup"), 0)
        self.assertEqual(self.scenes(), ["welcome", "peek", "success"])
        self.player.reset_mock()
        self.assertEqual(path.read_bytes(), b"managed")
        backup = next((self.home / ".config-setup").glob("*/manifest.json")).parent.name
        self.assertEqual(self.invoke("restore", backup, "--yes"), 0)
        self.player.play.assert_not_called()
        self.assertEqual(path.read_bytes(), b"secret")

    def test_rules(self):
        with patch.object(cli, "scan", return_value=dict.fromkeys(
            ["node", "npm", "bash", "git", "codex"], "/bin/tool"
        )):
            self.assertEqual(self.invoke("install", "--module", "codex", "--rules", "--yes"), 0)
            self.assertTrue((self.home / ".codex/AGENTS.md").is_file())
            self.assertFalse((self.home / ".codex/auth.json").exists())

    @patch("config_setup.providers.install")
    @patch.object(cli, "questionary")
    def test_windows_skip_missing_herdr(self, questions, install):
        self.detect.return_value = System("windows", "x86_64")
        self.tty.return_value = True
        questions.checkbox.return_value.ask.return_value = [
            "git", "shell", "node", "neovim", "herdr", "codex"
        ]
        questions.confirm.return_value.ask.side_effect = [True, True, True]
        tools = dict.fromkeys(["git", "node", "npm", "winget"], "installed")
        with patch.object(cli, "scan", return_value=tools):
            self.assertEqual(self.invoke("--target", "windows"), 0)
        self.assertNotIn("AppData/Roaming/herdr-app", self.output)
        self.assertTrue((self.home / "AppData/Local/nvim/init.lua").exists())
        self.assertTrue(install.call_args.kwargs["elevate"])
        self.assertEqual([action.command for action in install.call_args.args[1]],
                         ["pwsh", "nvim", "rg", "pyright-langserver", "gcc", "codex"])
        self.assertEqual(questions.confirm.call_count, 3)

    @patch("config_setup.providers.install")
    @patch.object(cli, "questionary")
    def test_herdr_cancellation_and_automation(self, questions, install):
        self.tty.return_value = True
        questions.confirm.return_value.ask.return_value = False
        args = ["install", "--module", "git", "--module", "herdr"]
        self.assertNotEqual(self.invoke(*args), 0)
        self.assertEqual(self.scenes(), ["sleep"])
        self.assertNotEqual(self.invoke(*args, "--yes"), 0)
        self.assertNotEqual(self.invoke("plan", "--module", "herdr"), 0)
        self.assertNotIn("herdr-app/settings.json", self.output)
        questions.confirm.assert_called_once()
        install.assert_not_called()
        self.assertEqual(list(self.home.iterdir()), [])
