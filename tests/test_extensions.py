import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config_setup import extensions


class ExtensionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.root = self.home / ".agents/skills"

    @patch("config_setup.extensions.subprocess.run")
    def test_pinned_install_and_preservation(self, run):
        def checkout(args, **kwargs):
            if "checkout" in args:
                repo = Path(args[2])
                skill = repo / "skills/example"
                skill.mkdir(parents=True)
                (skill / "SKILL.md").write_text("skill")
                (repo / "hooks").touch()

        run.side_effect = checkout
        names = extensions.pending(self.home)
        self.assertEqual(names, ["superpowers", "ecc"])
        extensions.install(self.home, names)
        self.assertEqual(extensions.pending(self.home), [])
        for name, (_, revision) in extensions.SOURCES.items():
            self.assertTrue(any(revision in call.args[0] for call in run.call_args_list))
            self.assertEqual((self.root / name / "example/SKILL.md").read_text(), "skill")
            self.assertFalse((self.root / name / "hooks").exists())
        run.reset_mock()
        with self.assertRaises(ValueError):
            extensions.install(self.home, names)
        run.assert_not_called()

    @patch("config_setup.extensions.subprocess.run")
    def test_failure_and_unknown_name(self, run):
        with self.assertRaises(ValueError):
            extensions.install(self.home, ["ecc", "../bad"])
        run.assert_not_called()
        run.side_effect = subprocess.CalledProcessError(1, "git")
        with self.assertRaises(ValueError):
            extensions.install(self.home, ["ecc"])
        self.assertFalse((self.root / "ecc").exists())

    def test_links(self):
        try:
            (self.home / ".agents").symlink_to(self.home, target_is_directory=True)
        except OSError:
            self.skipTest("Sem suporte a links")
        with self.assertRaises(ValueError):
            extensions.pending(self.home)
        (self.home / ".agents").unlink()
        self.root.mkdir(parents=True)
        (self.root / "superpowers").symlink_to(self.home, target_is_directory=True)
        self.assertEqual(extensions.pending(self.home), ["ecc"])
        with self.assertRaises(ValueError):
            extensions.install(self.home, ["superpowers"])

        def checkout(args, **kwargs):
            if "checkout" in args:
                skill = Path(args[2]) / "skills/example"
                skill.mkdir(parents=True)
                (skill / "SKILL.md").touch()
                (skill / "link").symlink_to(self.home, target_is_directory=True)

        with patch("config_setup.extensions.subprocess.run", side_effect=checkout):
            with self.assertRaises(ValueError):
                extensions.install(self.home, ["ecc"])
        self.assertFalse((self.root / "ecc").exists())

    def test_existing_plugin(self):
        plugin = self.home / ".codex/plugins/cache/ecc/ecc/2.2.3/.codex-plugin/plugin.json"
        plugin.parent.mkdir(parents=True)
        plugin.touch()
        config = self.home / ".codex/config.toml"
        config.write_text('[plugins."ecc@ecc"]\nenabled = true\n')
        self.assertEqual(extensions.pending(self.home), ["superpowers"])
