import tempfile
import unittest
from pathlib import Path

from config_setup import files, modules
from config_setup.system import System


class ModuleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.target = System("wsl", "x86_64")

    def test_profiles(self):
        names = ["neovim", "herdr", "shell", "node"]
        changes = modules.changes(self.home, self.target, names)
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertIn(".config/nvim/init.lua", [c.path for c in changes])
        files.apply(self.home, changes)
        self.assertFalse(any(c.changed for c in modules.changes(self.home, self.target, names)))

    def test_windows(self):
        windows = System("windows", "x86_64")
        changes = modules.changes(self.home, windows, ["neovim"])
        self.assertEqual(changes[0].path, "AppData/Local/nvim/init.lua")
        with self.assertRaises(ValueError):
            modules.changes(self.home, windows, ["herdr"], abnt2=True)

    def test_abnt2(self):
        result = modules.changes(self.home, self.target, ["herdr"], abnt2=True)
        self.assertIn(".bashrc", [c.path for c in result])
        self.assertNotIn(b"herdr-br", result[-1].content)

    def test_preserve_abnt2_when_installing_node(self):
        first = modules.changes(self.home, self.target, ["herdr"], abnt2=True)
        files.apply(self.home, first)
        files.apply(self.home, modules.changes(self.home, self.target, ["node"]))
        self.assertIn("LD_PRELOAD", (self.home / ".bashrc").read_text())

    def test_treesitter_windows_cmd_paths(self):
        windows = System("windows", "x86_64")
        init, lock = modules.changes(self.home, windows, ["neovim"])
        self.assertIn(b"vim.opt.shellslash = true", init.content.split(b"local lazypath")[0])
        for scenario in ["ubuntu", "wsl"]:
            other = modules.changes(self.home, System(scenario, "x86_64"), ["neovim"])
            self.assertNotIn(b"vim.opt.shellslash", other[0].content)
            self.assertEqual(lock.content, other[1].content)
