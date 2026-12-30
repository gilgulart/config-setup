import os
import unittest
from unittest.mock import patch

from config_setup import inventory, providers
from config_setup.planner import Action
from config_setup.system import System


class WindowsPathTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"PATH": r"C:\Session"}))
        self.enterContext(patch("os.pathsep", ";"))
        self.paths = self.enterContext(patch.object(inventory, "_windows_paths"))
        self.paths.return_value = [r"c:\SESSION", "", ".", r"C:\New Tool", r"C:\New Tool"]

    def test_merge_is_idempotent(self):
        inventory.refresh_windows_path()
        inventory.refresh_windows_path()
        self.assertEqual(os.environ["PATH"], r"C:\Session;C:\New Tool")

    def test_retry_recognizes_existing_rg(self):
        with patch.object(inventory.os, "name", "nt"), patch("shutil.which") as which:
            which.side_effect = lambda name: "rg.exe" if name == "rg" and "New Tool" in os.environ["PATH"] else None
            with patch.object(inventory, "_describe", return_value="rg.exe"):
                self.assertIn("rg", inventory.scan("windows"))

    def test_winget_refresh_continues_to_npm(self):
        def locate(name):
            if name == "rg" and "New Tool" not in os.environ["PATH"]:
                return None
            return name
        with patch("shutil.which", side_effect=locate), patch("subprocess.run") as run:
            run.return_value.stdout = "pyright 1.1.414"
            providers.install(System("windows", "x86_64"), [
                Action("neovim", "rg"), Action("neovim", "pyright-langserver")
            ], elevate=True)
            self.assertEqual([call.args[0][0] for call in run.call_args_list],
                             ["winget", "npm", "pyright"])

    def test_missing_executable_still_stops(self):
        with patch("shutil.which", side_effect=lambda n: n if n != "rg" else None), \
             patch("subprocess.run") as run, self.assertRaisesRegex(ValueError, "rg ausente"):
            try:
                providers.install(System("windows", "x86_64"), [Action("neovim", "rg")], elevate=True)
            finally:
                run.assert_called_once()


class RegistryTests(unittest.TestCase):
    def test_expansion_and_user_entries(self):
        from unittest.mock import MagicMock

        registry = MagicMock()
        registry.QueryValueEx.side_effect = [
            (r"%ProgramFiles%\Tools;C:\Common", registry.REG_EXPAND_SZ),
            (r"C:\User\WinGet\Links", registry.REG_SZ),
        ]
        registry.ExpandEnvironmentStrings.side_effect = lambda s: s.replace(
            "%ProgramFiles%", r"C:\Program Files"
        )
        with patch.dict("sys.modules", winreg=registry), patch.object(os, "name", "nt"):
            self.assertEqual(list(inventory._windows_paths()), [
                r"C:\Program Files\Tools", r"C:\Common", r"C:\User\WinGet\Links",
            ])
        registry.SetValueEx.assert_not_called()
