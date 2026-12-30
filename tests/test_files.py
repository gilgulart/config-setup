import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config_setup.files import apply, preview, preview_restore, restore


class FilesTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.file = self.home / "rc"

    def recover(self, backup, approved=()):
        changes = preview_restore(self.home, backup)
        return restore(self.home, backup, changes, approved=approved)

    def test_unmanaged_conflict_prevents_batch(self):
        self.file.write_bytes(b"private")
        first = preview(self.home, "first", b"x")
        second = preview(self.home, "rc", b"y")
        self.assertTrue(second.conflict)
        self.assertNotIn("private", repr(second))
        with self.assertRaises(ValueError):
            apply(self.home, [first, second])
        self.assertEqual(list(self.home.iterdir()), [self.file])

    def test_blocks_roundtrip_and_noop(self):
        original = b"local\xff\r\n"
        self.file.write_bytes(original)
        change = preview(self.home, "rc", b"foo", "shell")
        backup = apply(self.home, [change])
        self.assertTrue(self.file.read_bytes().startswith(original))
        again = preview(self.home, "rc", b"foo", "shell")
        self.assertIsNone(apply(self.home, [again]))
        self.recover(backup)
        self.assertEqual(self.file.read_bytes(), original)
        self.assertIsNone(self.recover(backup))

    def test_stale_preview(self):
        change = preview(self.home, "rc", b"foo")
        self.file.write_bytes(b"local")
        with self.assertRaises(ValueError):
            apply(self.home, [change], approved=["rc"])
        self.assertEqual(self.file.read_bytes(), b"local")

    def test_link_or_escape(self):
        (self.home / "dir").mkdir()
        (self.home / "link").symlink_to(self.home / "dir", target_is_directory=True)
        for path in ["link/a", "../a", "/tmp/a", ".config-setup/a"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                preview(self.home, path, b"")

    def test_recover_authorized_edit_and_absent(self):
        backup = apply(self.home, [preview(self.home, "rc", b"foo")])
        self.file.write_bytes(b"local")
        with self.assertRaises(ValueError):
            self.recover(backup)
        undo = self.recover(backup, ["rc"])
        self.assertFalse(self.file.exists())
        self.recover(undo)
        self.assertEqual(self.file.read_bytes(), b"local")

    def test_interrupted_install(self):
        replace = os.replace

        def fail_second(src, dst):
            if Path(dst) == self.home / "second":
                raise OSError("interrompido")
            replace(src, dst)

        changes = [preview(self.home, name, b"x") for name in ("rc", "second")]
        with patch("os.replace", fail_second), self.assertRaises(OSError):
            apply(self.home, changes)
        self.assertTrue(self.file.exists())
        manifest = next(self.home.rglob("manifest.json"))
        self.recover(manifest.parent.name)
        self.assertFalse(self.file.exists())

    def test_backup_integrity_and_privacy(self):
        self.file.write_bytes(b"original")
        change = preview(self.home, "rc", b"updated")
        backup = apply(self.home, [change], approved=["rc"])
        folder = self.home / ".config-setup" / backup
        copy = folder / "0"
        self.assertEqual(copy.read_bytes(), b"original")
        if os.name == "posix":
            for path in (folder, copy, folder / "manifest.json"):
                self.assertEqual(path.stat().st_mode & 0o077, 0)
        copy.write_bytes(b"tampered")
        with self.assertRaises(ValueError):
            preview_restore(self.home, backup)
        self.assertEqual(self.file.read_bytes(), b"updated")

    def test_stale_restore(self):
        backup = apply(self.home, [preview(self.home, "rc", b"foo")])
        changes = preview_restore(self.home, backup)
        self.file.write_bytes(b"local")
        with self.assertRaises(ValueError):
            restore(self.home, backup, changes, approved=["rc"])
        self.assertEqual(self.file.read_bytes(), b"local")

    def test_block_preserves_external_changes_after_approval(self):
        apply(self.home, [preview(self.home, "rc", b"foo", "git")])
        self.file.write_bytes(self.file.read_bytes() + b"external\n")
        change = preview(self.home, "rc", b"new", "git")
        self.assertTrue(change.conflict)
        apply(self.home, [change], approved=["rc"])
        data = self.file.read_bytes()
        self.assertTrue(data.endswith(b"external\n"))
        self.assertNotIn(b"foo", data)
        self.assertEqual(data.count(b"new"), 1)

    def test_symlink_inserted_after_preview(self):
        change = preview(self.home, "dir/rc", b"foo")
        (self.home / "dir").symlink_to(self.home, target_is_directory=True)
        with self.assertRaises(ValueError):
            apply(self.home, [change])
        self.assertFalse(self.file.exists())

    def test_restore_personal_file_requires_new_approval(self):
        self.file.write_bytes(b"personal")
        change = preview(self.home, "rc", b"managed")
        backup = apply(self.home, [change], approved=["rc"])
        undo = self.recover(backup)
        with self.assertRaises(ValueError):
            apply(self.home, [preview(self.home, "rc", b"new")])
        self.recover(undo)
        self.assertFalse(preview(self.home, "rc", b"new").conflict)

    def test_restore_local_edit_preserves_last_managed_hash(self):
        apply(self.home, [preview(self.home, "rc", b"managed")])
        self.file.write_bytes(b"local")
        change = preview(self.home, "rc", b"updated")
        backup = apply(self.home, [change], approved=["rc"])
        self.recover(backup)
        self.assertTrue(preview(self.home, "rc", b"new").conflict)
        self.file.write_bytes(b"managed")
        self.assertFalse(preview(self.home, "rc", b"new").conflict)
