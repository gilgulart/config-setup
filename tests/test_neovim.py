import hashlib
import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config_setup.neovim import install_neovim


class NeovimTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(Path, "home", return_value=self.home))
        self.request = self.enterContext(patch("config_setup.neovim.urlopen"))
        self.link = self.home / ".local/bin/nvim"

    def release(self, path="nvim-linux-x86_64/bin/nvim", *, corrupt=False):
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w:gz") as archive:
            entry = tarfile.TarInfo(path)
            entry.size = 4
            entry.mode = 0o755
            archive.addfile(entry, io.BytesIO(b"nvim"))
        data = stream.getvalue()
        asset = {
            "name": "nvim-linux-x86_64.tar.gz",
            "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
        }
        metadata = json.dumps({"assets": [asset]}).encode()
        payload = data + b"x" if corrupt else data
        self.request.side_effect = [io.BytesIO(metadata), io.BytesIO(payload)]

    def test_install(self):
        self.release()
        install_neovim()
        self.assertTrue(self.link.is_symlink())
        self.assertEqual(self.link.read_bytes(), b"nvim")
        self.assertTrue(self.link.resolve().is_relative_to(self.home / ".local/share/config-setup"))
        self.assertEqual(
            [call.args[0] for call in self.request.call_args_list],
            [
                "https://api.github.com/repos/neovim/neovim/releases/tags/v0.11.5",
                "https://github.com/neovim/neovim/releases/download/v0.11.5/"
                "nvim-linux-x86_64.tar.gz",
            ],
        )

    def test_missing_digest(self):
        self.request.return_value = io.BytesIO(b'{"assets":[{"name":"nvim-linux-x86_64.tar.gz"}]}')
        with self.assertRaises(ValueError):
            install_neovim()
        self.request.assert_called_once()

    def test_bad_digest(self):
        self.release(corrupt=True)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            install_neovim()
        self.assertFalse(self.link.is_symlink())

    def test_escape(self):
        self.release("../escaped")
        with self.assertRaises(ValueError):
            install_neovim()
        self.assertEqual(list((self.home / ".local/share/config-setup").iterdir()), [])

    def test_existing_link(self):
        self.link.parent.mkdir(parents=True)
        self.link.symlink_to("old")
        with self.assertRaises(ValueError):
            install_neovim()
        self.assertEqual(self.link.readlink(), Path("old"))
        self.request.assert_not_called()
