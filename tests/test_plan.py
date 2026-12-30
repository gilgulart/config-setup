import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from config_setup.planner import plan
from config_setup.profile import load_profile


class ProfileTests(unittest.TestCase):
    def load_local(self, content):
        with tempfile.TemporaryDirectory() as directory:
            local = Path(directory) / "local.yaml"
            local.write_text(content, encoding="utf-8")
            return load_profile("ubuntu", local=local)

    def test_defaults(self):
        for scenario in ("ubuntu", "wsl", "windows"):
            self.assertEqual(load_profile(scenario), [
                "git", "shell", "node", "neovim", "herdr", "codex"
            ])

    def test_invalid_profile(self):
        with self.assertRaises(ValueError):
            load_profile("ubuntu", "unknown")
        with self.assertRaises(ValueError):
            load_profile("unknown")
        for content in (
            "version: 2",
            "modules: {unknown: {enabled: true}}",
            "modules: {git: {command: invalid}}",
            "modules: {git: {enabled: 1}}",
            "modules: {git: {requires: [unknown]}}",
            "modules: {node: {enabled: false}}",
            "modules: [",
        ):
            with self.subTest(content=content), self.assertRaises(ValueError):
                self.load_local(content)

    def test_selection_includes_dependencies(self):
        self.assertEqual(load_profile("ubuntu", selected=["codex"]), ["git", "shell", "node", "codex"])
        self.assertEqual(load_profile("windows", selected=["codex"]), ["node", "codex"])

    def test_cycle(self):
        with self.assertRaisesRegex(ValueError, "circular"):
            self.load_local("modules: {node: {requires: [neovim]}}")

    def test_local_override(self):
        self.assertEqual(self.load_local("modules: {herdr: {enabled: false}}"),
                         ["git", "shell", "node", "neovim", "codex"])


class PlannerTests(unittest.TestCase):
    target = SimpleNamespace(scenario="ubuntu", supported=True)

    def test_unsupported(self):
        with self.assertRaises(ValueError):
            plan(SimpleNamespace(scenario="ubuntu", supported=False), ["git"], {})

    def test_windows_shell(self):
        target = SimpleNamespace(scenario="windows", supported=True)
        self.assertEqual(plan(target, ["shell"], {})[0].command, "pwsh")

    def test_configured_machine(self):
        commands = [
            "git", "bash", "node", "npm", "nvim", "rg", "pyright-langserver", "gcc", "herdr-app", "codex"
        ]
        inventory = dict.fromkeys(commands, "/bin/tool")
        inventory["nvim"] = "/bin/nvim (0.13.0)"
        self.assertEqual(plan(self.target, load_profile("ubuntu"), inventory), [])

    def test_missing_tools(self):
        actions = plan(self.target, load_profile("ubuntu"), {"git": "2", "bash": "5"})
        self.assertEqual(
            [a.command for a in actions],
            ["node", "npm", "nvim", "rg", "pyright-langserver", "gcc", "herdr-app", "codex"],
        )
        self.assertTrue(actions[6].blocked)

    def test_old_neovim(self):
        inventory = {"nvim": "/usr/bin/nvim (0.9.5)"}
        self.assertTrue(plan(self.target, ["neovim"], inventory)[0].blocked)

    def test_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "local.yaml"
            path.write_text("modules: {codex: {requires: []}}")
            self.assertIn("node", load_profile("ubuntu", local=path, selected=["codex"]))
