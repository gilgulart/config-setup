import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config_setup import files, terminal, themes


class TerminalTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch("shutil.which", side_effect=lambda exe: exe))
        self.profile = self.home / ".bashrc"
        self.profile.write_bytes(b"# personal\n")

    def apply(self, *args):
        changes, notes = terminal.plan(self.home, *args)
        files.apply(self.home, changes)
        return changes

    def test_independent(self):
        self.apply(False, "startup", "animated")
        self.assertFalse(any(c.changed for c in self.apply(False, "startup", "animated")))
        self.apply(False, "prompt", "on")
        self.apply(False, "startup", "off")
        self.assertIn("starship init", self.profile.read_text())
        self.apply(False, "prompt", "restore")
        self.assertEqual(self.profile.read_bytes(), b"# personal\n")

    def test_windows(self):
        changes = self.apply(True, "startup", "static")
        self.assertEqual(len(changes), 2)
        for c in changes:
            self.assertIn(b"IsInputRedirected", c.content)
            self.assertIn(b"static", c.content)

    def test_other_prompt(self):
        self.profile.write_text("eval \"$(oh-my-posh init bash)\"\n")
        with self.assertRaises(ValueError):
            terminal.plan(self.home, False, "prompt", "on")

    def test_theme(self):
        self.apply(False, "prompt", "on")
        config = self.home / ".config/starship.toml"
        for name in themes.catalog():
            palette = themes.palette(name)
            themes.commit(themes.prepare(self.home, "wsl", palette))
            self.assertIn(palette["accent"], config.read_text())

    def test_preview_and_alias(self):
        from config_setup import cli
        from config_setup.system import System
        self.enterContext(patch.object(Path, "home", return_value=self.home))
        self.enterContext(patch.object(cli, "detect", return_value=System("ubuntu", "x86_64")))
        self.enterContext(patch("builtins.print"))
        self.assertEqual(cli.run(["startup", "animated", "--preview"]), 0)
        self.assertEqual(self.profile.read_bytes(), b"# personal\n")
        self.assertEqual(cli.run(["appearance", "list"]), 0)
        self.assertFalse((self.home / ".config-setup").exists())

    def test_no_implicit_prompt(self):
        themes.commit(themes.prepare(self.home, "ubuntu", themes.palette("nebulosa")))
        self.assertFalse((self.home / ".config/starship.toml").exists())
        self.assertEqual(self.profile.read_bytes(), b"# personal\n")

    def test_skip_automation(self):
        from config_setup import welcome
        with patch.object(welcome.sys.stdin, "isatty", return_value=False), \
             patch.object(welcome.projects, "load") as load:
            welcome.show("animated")
            load.assert_not_called()

    def test_keep_custom_starship(self):
        path = self.home / ".config/starship.toml"
        path.parent.mkdir()
        custom = b'[directory]\r\nstyle = "red"\r\n'
        path.write_bytes(custom)
        self.apply(False, "prompt", "on")
        self.assertTrue(path.read_bytes().startswith(custom))
        self.apply(False, "prompt", "restore")
        self.assertEqual(path.read_bytes(), custom)
