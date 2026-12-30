import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from config_setup import dashboard, projects, ui


class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(Path, "home", return_value=self.home))
        self.out = self.enterContext(redirect_stdout(io.StringIO()))
        self.screen = ui.Screen(False, width=34)
        self.folder = self.home / "Olá mundo"
        self.folder.mkdir()

    def command(self, *args):
        return projects.run(list(args), self.screen)

    def test_empty_offers_registration_without_write(self):
        self.assertEqual(self.command("projects"), 0)
        self.assertIn("projects add", self.out.getvalue())
        self.assertFalse((self.home / ".config-setup").exists())

    def test_search_branch_and_favorite(self):
        git = self.folder / ".git"
        git.mkdir()
        head = git / "HEAD"
        head.write_text("ref: refs/heads/feature/x\n")
        self.assertEqual(self.command("projects", "add", str(self.folder)), 0)
        self.assertEqual(self.command("projects", "favorite", "olá mundo"), 0)
        self.out.truncate(0)
        self.out.seek(0)
        with patch("subprocess.run", side_effect=AssertionError):
            self.assertEqual(self.command("projects", "search", "MUNDO"), 0)
        self.assertIn("* Olá mundo", self.out.getvalue())
        self.assertIn("feature/x", self.out.getvalue())
        head.write_text("a" * 40)
        self.assertEqual(projects.branch(self.folder), "")
        self.assertEqual(self.command("projects", "remove", "Olá mundo"), 0)
        self.assertTrue(head.exists())
        self.assertEqual(projects.load(), [])

    def test_invalid_registration_and_corrupt_record(self):
        self.assertNotEqual(self.command("projects", "add", "missing"), 0)
        self.assertEqual(self.command("projects", "add", str(self.folder)), 0)
        self.assertNotEqual(self.command("projects", "add", str(self.folder)), 0)
        path = self.home / ".config-setup/projects.json"
        path.write_text("[{}]")
        self.assertNotEqual(self.command("projects", "add", str(self.home)), 0)
        self.assertEqual(path.read_text(), "[{}]")

    def test_open_and_recent(self):
        self.command("projects", "add", str(self.folder))
        self.command("projects", "add", str(self.home), "Home")
        with patch("subprocess.run") as run:
            run.return_value.returncode = 7
            self.assertEqual(self.command("open", "Olá mundo"), 7)
            self.assertEqual(projects.load()[0].name, "Home")
            run.return_value.returncode = 0
            self.assertEqual(self.command("open", "Olá mundo"), 0)
            self.assertEqual(run.call_args.kwargs["cwd"], self.folder)
            self.assertEqual(projects.load()[0].name, "Olá mundo")

    def test_dashboard_narrow_search(self):
        self.command("projects", "add", str(self.folder))
        self.command("projects", "add", str(self.home), "Home")
        dispatch = Mock(return_value=0)
        with patch.object(dashboard, "read_key", side_effect=["/", "enter", "q"]), \
             patch("builtins.input", return_value="Olá"):
            self.assertEqual(dashboard.run(self.screen, dispatch), 0)
        dispatch.assert_called_once_with(["open", "Olá mundo"])
        output = self.out.getvalue()
        self.assertIn("> Olá mundo", output)
        self.assertNotIn("\033", output)

    def test_dashboard_shortcuts_and_cancel(self):
        for key, cmd in [("t", "theme"), ("e", "setup"), ("d", "doctor"), ("esc", None)]:
            dispatch = Mock(return_value=0)
            with patch.object(dashboard, "read_key", side_effect=[key, "q"]):
                self.assertEqual(dashboard.run(ui.Screen(True, 95), dispatch), 0)
            if cmd:
                dispatch.assert_called_once_with([cmd])
            else:
                dispatch.assert_not_called()

    def test_dashboard_arrow_navigation(self):
        self.command("projects", "add", str(self.folder))
        self.command("projects", "add", str(self.home), "Home")
        dispatch = Mock(return_value=3)
        with patch.object(dashboard, "read_key", side_effect=["down", "enter", "q"]):
            self.assertEqual(dashboard.run(self.screen, dispatch), 0)
        dispatch.assert_called_once_with(["open", "Olá mundo"])

    def test_narrow_and_wide(self):
        import re

        with patch("shutil.get_terminal_size", return_value=dashboard.os.terminal_size((96, 24))):
            for width in (23, 38, 96):
                with redirect_stdout(io.StringIO()) as output:
                    dashboard._draw(ui.Screen(True, width), [], 0, "")
                text = re.sub(r"\033\[[0-9;]*[a-zA-Z]", "", output.getvalue())
                self.assertLess(max(map(len, text.splitlines())), width)
                if width == 96:
                    self.assertIn("Início", text)
                    self.assertEqual({row.index("│") for row in text.splitlines()}, {35})
                else:
                    self.assertNotIn("│", text)

    def test_continuous(self):
        def dispatch(args):
            return projects.run(args, self.screen)
        with patch.object(dashboard, "read_key", side_effect=["n", "f", "q"]), \
             patch("builtins.input", return_value=str(self.folder)):
            dashboard.run(ui.Screen(True), dispatch)
        self.assertTrue(projects.load()[0].favorite)
        self.assertIn("\033[?1049h", self.out.getvalue())
        self.assertIn("\033[?1049l", self.out.getvalue())
