import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config_setup import themes, files


class ThemeTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch("config_setup.themes.integrations", return_value=([], [])))

    def plan(self, name):
        return themes.prepare(self.home, "ubuntu", themes.palette(name))

    def test_minimal(self):
        self.assertEqual(len(themes.catalog()), 5)
        for name, light in [("minimalista-claro", True), ("minimalista-escuro", False)]:
            item = themes.palette(name)
            self.assertEqual(item["light"], light)
            self.assertFalse(item["acrylic"])
            self.assertEqual(item["opacity"], 100)
            self.plan(name)
        self.assertFalse(list(self.home.iterdir()))

    def test_history(self):
        first = self.plan("cafe")
        themes.commit(first)
        self.assertFalse(self.plan("cafe").changed)
        themes.commit(self.plan("minimalista-claro"))
        themes.commit(themes.revert(self.home))
        self.assertEqual(themes.active(self.home)["id"], "cafe")
        themes.commit(themes.revert(self.home))
        self.assertIsNone(themes.active(self.home))

    def test_modified_file(self):
        change = files.preview(self.home, "sample", b"original")
        with patch.object(themes, "integrations", return_value=([change], [])):
            themes.commit(self.plan("cafe"))
        (self.home / "sample").write_text("manual")
        with self.assertRaises(ValueError):
            themes.commit(themes.revert(self.home))
        self.assertEqual((self.home / "sample").read_text(), "manual")

    def test_wsl_history(self):
        linked = themes.prepare(self.home, "wsl", themes.palette("cafe"), linked=True)
        themes.commit(linked)
        with self.assertRaisesRegex(ValueError, "Windows"):
            themes.revert(self.home)
        themes.commit(self.plan("minimalista-claro"))
        with self.assertRaisesRegex(ValueError, "histórico"):
            themes.revert(self.home, expected=linked.backup)
        self.assertEqual(themes.active(self.home)["id"], "minimalista-claro")

    def test_failed_remote_undoes_host(self):
        from config_setup import theme_bridge
        plan = themes.prepare(self.home, "windows", themes.palette("cafe"),
                              distro="Ubuntu", linked=True)
        remote = {"paths": ["example"], "digest": "dummy", "conflicts": []}
        with patch.object(theme_bridge, "request", side_effect=OSError("falha")):
            with self.assertRaisesRegex(ValueError, "WSL"):
                theme_bridge.commit_pair(plan, [], "Ubuntu", {}, remote)
        self.assertFalse((self.home / themes.state_path("Ubuntu")).exists())

    def test_failed_write_keeps_previous_theme(self):
        themes.commit(self.plan("cafe"))
        change = files.preview(self.home, "example", b"new")
        with patch.object(themes, "integrations", return_value=([change], [])):
            plan = self.plan("minimalista-claro")
        atomic = files._atomic

        def fail_marker(path, *args):
            if path == self.home / themes.STATE:
                raise OSError("falha")
            atomic(path, *args)

        with patch.object(files, "_atomic", fail_marker), self.assertRaises(OSError):
            themes.commit(plan)
        self.assertFalse((self.home / "example").exists())
        self.assertEqual(themes.active(self.home)["id"], "cafe")

    def test_cli_preview_and_apply(self):
        from config_setup import cli, ui
        from config_setup.system import System
        self.enterContext(patch.object(Path, "home", return_value=self.home))
        self.enterContext(patch("config_setup.appearance.detect", return_value=System("ubuntu", "x86_64")))
        self.enterContext(patch("builtins.print"))
        self.assertEqual(cli.run(["theme", "preview", "minimalista-claro"]), 0)
        self.assertFalse(list(self.home.iterdir()))
        self.assertEqual(cli.run(["theme", "apply", "minimalista-claro", "--yes"]), 0)
        self.assertEqual(ui.Screen(True).green, "#20594B")
        self.assertEqual(cli.run(["theme", "restore", "--yes"]), 0)
        self.assertIsNone(themes.active(self.home))

    def test_picker_cancel_and_switch(self):
        from config_setup import appearance, ui
        self.enterContext(patch("builtins.print"))
        with patch("config_setup.dashboard.read_key", side_effect=["left", "esc"]):
            self.assertIsNone(appearance.pick(ui.Screen(False), None, []))
        with patch("config_setup.dashboard.read_key", side_effect=["left", "enter"]):
            choice = appearance.pick(ui.Screen(False), None, [])
            self.assertEqual(choice["id"], "minimalista-claro")
        self.assertFalse(list(self.home.iterdir()))
