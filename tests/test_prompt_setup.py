import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config_setup import files, prompt_setup, terminal


class PromptSetupTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch("shutil.which", side_effect=lambda name: name))
        self.path = self.home / "Documents/WindowsPowerShell/Microsoft.PowerShell_profile.ps1"
        self.path.parent.mkdir(parents=True)

    def test_migrate_restore(self):
        original = b'\xef\xbb\xbfoh-my-posh init pwsh --config "C:/A B" | Invoke-Expression\r\n# mine\r\n'
        self.path.write_bytes(original)
        changes, _ = terminal.plan(self.home, True, "prompt", "on", migrate=True)
        files.apply(self.home, changes, approved=[c.path for c in changes])
        self.assertIn(b"# tothless: oh-my-posh", self.path.read_bytes())
        self.assertIn(b"starship init", self.path.read_bytes())
        changes, _ = terminal.plan(self.home, True, "prompt", "on")
        self.assertFalse(any(c.changed for c in changes))
        changes, _ = terminal.plan(self.home, True, "prompt", "restore")
        files.apply(self.home, changes)
        self.assertEqual(self.path.read_bytes(), original)

    def test_custom(self):
        self.path.write_bytes(b'function prompt { "custom" }\n')
        with self.assertRaises(ValueError):
            terminal.plan(self.home, True, "prompt", "on", migrate=True)

    def test_digest(self):
        repo = "starship/starship"
        url = f"https://github.com/{repo}/releases/download/v1/test"
        meta = {"assets": [{"name": "test", "browser_download_url": url,
                            "digest": "sha256:" + hashlib.sha256(b"data").hexdigest()}]}
        for data in [b"data", b"bad"]:
            with patch.object(prompt_setup, "urlopen", side_effect=[
                    io.BytesIO(json.dumps(meta).encode()), io.BytesIO(data)]):
                if data == b"bad":
                    with self.assertRaises(ValueError):
                        prompt_setup.asset(repo, "test")
                else:
                    self.assertEqual(prompt_setup.asset(repo, "test"), data)

    def test_install_user_files(self):
        import tarfile
        import zipfile
        binary = io.BytesIO()
        with tarfile.open(fileobj=binary, mode="w:gz") as archive:
            item = tarfile.TarInfo("starship")
            item.size = 3
            archive.addfile(item, io.BytesIO(b"bin"))
        font = io.BytesIO()
        with zipfile.ZipFile(font, "w") as archive:
            archive.writestr("JetBrainsMonoNerdFontMono-Regular.ttf", b"test")
        with patch.object(prompt_setup, "asset", side_effect=[
                binary.getvalue(), font.getvalue(), binary.getvalue()]), \
                patch("shutil.which", return_value=None):
            prompt_setup.install_starship(self.home, False)
            prompt_setup.install_font(self.home, False)
            with self.assertRaises(FileExistsError):
                prompt_setup.install_starship(self.home, False)
        self.assertEqual((self.home / ".local/bin/starship").read_bytes(), b"bin")
        self.assertTrue(list((self.home / ".local/share/fonts").glob("*.ttf")))

    def test_keep_without_install(self):
        from config_setup.system import System
        from config_setup.ui import Screen
        self.path.write_bytes(b"oh-my-posh init pwsh | Invoke-Expression\n")
        with patch.object(Path, "home", return_value=self.home), \
             patch("sys.stdin.isatty", return_value=True), \
             patch("sys.stdout.isatty", return_value=True), \
             patch("config_setup.dashboard.read_key", return_value="1"), \
             patch.object(prompt_setup, "install_starship") as install:
            self.assertEqual(terminal.run(["prompt", "on"], Screen(False),
                                          System("windows", "x86_64")), 0)
        install.assert_not_called()
        self.assertFalse((self.home / ".config-setup").exists())
