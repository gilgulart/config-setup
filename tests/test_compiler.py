import os
import unittest
from unittest.mock import patch

from config_setup.inventory import scan
from config_setup.planner import plan
from config_setup.providers import commands
from config_setup.system import System


class CompilerTests(unittest.TestCase):
    tools = {"nvim": "nvim (0.13.0)", "rg": "rg", "pyright-langserver": "pyright"}

    def test_missing_compiler_is_only_pending_action(self):
        for scenario in ("windows", "ubuntu", "wsl"):
            target = System(scenario, "x86_64")
            actions = plan(target, ["neovim"], self.tools)
            self.assertEqual([a.command for a in actions], ["gcc"])
            command = commands(target, actions[0])[0]
            package = "BrechtSanders.WinLibs.POSIX.UCRT" if scenario == "windows" else "build-essential"
            self.assertIn(package, command)
            self.assertEqual(plan(target, ["git"], {"git": "git"}), [])

    def test_existing_compilers_avoid_installation(self):
        target = System("windows", "x86_64")
        for name in ("cc", "gcc", "clang", "cl", "zig", "CC"):
            with self.subTest(name=name):
                self.assertEqual(plan(target, ["neovim"], {**self.tools, name: "compiler"}), [])

    def test_scan_configured_compiler(self):
        with patch.dict(os.environ, CC="custom-cc"), patch("shutil.which") as which:
            which.side_effect = {"custom-cc": "/opt/custom-cc"}.get
            self.assertEqual(scan("windows" if os.name == "nt" else "ubuntu")["CC"], "/opt/custom-cc")
