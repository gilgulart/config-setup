import json
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from config_setup import adapters, files


COLORS = "background surface text muted accent info git warning error".split()
THEME = dict.fromkeys(COLORS, "#abcdef")
THEME.update(light=False, size=15, ligatures=True, font=None, opacity=78, acrylic=True)


class AdapterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.which = patch("config_setup.adapters.shutil.which", return_value=None).start()
        self.addCleanup(patch.stopall)

    def put(self, name, data):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_missing(self):
        changes, notes = adapters.changes(self.home, "ubuntu", THEME)
        self.assertFalse(changes)
        for name in ("Herdr", "Neovim", "Starship"):
            self.assertIn(name, " ".join(notes))

    def test_installed(self):
        self.which.side_effect = lambda name: name
        profile = self.put(".bashrc", b"# local\n")
        settings = self.put(".config/herdr-app/settings.json", b'{"zoom": 2,"font":"Mine"}')
        changes, _ = adapters.changes(self.home, "wsl", THEME)
        self.assertEqual(profile.read_bytes(), b"# local\n")
        files.apply(self.home, changes, approved=[c.path for c in changes])
        self.assertTrue(adapters.herdr_active(self.home, ".config/herdr-app"))
        from config_setup import modules
        from config_setup.system import System
        pending = modules.changes(self.home, System("wsl", "x86_64"), ["herdr"])
        self.assertNotIn(".config/herdr-app/settings.json", [item.path for item in pending])
        self.assertEqual(json.loads(settings.read_bytes())["zoom"], 2)
        self.assertEqual(json.loads(settings.read_bytes())["font"], "Mine")
        palette = json.loads((settings.parent / "themes/tothless.json").read_bytes())
        self.assertEqual(len(palette["ansi"]), 16)
        self.assertIn("#abcdef", (self.home / ".config/nvim/after/plugin/tothless.lua").read_text())
        self.assertIn("# local", profile.read_text())
        config = tomllib.loads((self.home / ".config/starship.toml").read_text())
        self.assertIn("#abcdef", config["directory"]["style"])
        again, _ = adapters.changes(self.home, "wsl", THEME)
        self.assertFalse(any(c.changed for c in again))

    def test_windows(self):
        self.which.side_effect = lambda name: name
        changes, _ = adapters.changes(self.home, "windows", THEME)
        paths = [c.path for c in changes]
        self.assertIn("AppData/Local/nvim/after/plugin/tothless.lua", paths)
        self.assertIn("AppData/Roaming/herdr-app/settings.json", paths)
        self.assertIn("Documents/PowerShell/Microsoft.PowerShell_profile.ps1", paths)
        self.assertNotIn(".bashrc", paths)

    def test_custom_prompt(self):
        self.which.side_effect = lambda name: name
        self.put(".bashrc", b'eval "$(starship init bash)"\n')
        custom = b'# keep\n[directory]\nstyle = "green"\n'
        self.put(".config/starship.toml", custom)
        changes, _ = adapters.changes(self.home, "ubuntu", THEME)
        by_name = {c.path: c.content for c in changes}
        self.assertNotIn(".bashrc", by_name)
        self.assertTrue(by_name[".config/starship.toml"].startswith(custom))

    def test_custom_config(self):
        self.which.side_effect = lambda name: name if name in ("bash", "starship") else None
        self.put(".bashrc", b'export STARSHIP_CONFIG="$HOME/custom.toml"\n')
        changes, notes = adapters.changes(self.home, "ubuntu", THEME)
        self.assertFalse(changes)
        self.assertIn("STARSHIP_CONFIG", " ".join(notes))

    def test_symlink(self):
        self.which.side_effect = lambda name: name
        (self.home / ".config").symlink_to(self.home)
        with self.assertRaises(ValueError):
            adapters.changes(self.home, "ubuntu", THEME)
