import os
import subprocess
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(os.name == "posix", "Instalador Bash")
class LauncherTests(unittest.TestCase):
    def test_optional_shortcut(self):
        for occupied in (True, False):
            with self.subTest(occupied=occupied), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp) / ".local/bin"
                folder.mkdir(parents=True)
                stub = folder / "uv"
                stub.write_text(
                    '#!/bin/bash\nset -eu\n'
                    'cp /bin/true "$(dirname "$4")/tothless"\n'
                )
                stub.chmod(0o700)
                shortcut = folder / "tl"
                if occupied:
                    shortcut.write_text("personal")
                env = dict(os.environ, HOME=tmp, PATH=f"{folder}:/usr/bin:/bin")
                script = Path(__file__).resolve().parents[1] / "install.sh"
                for _ in range(2):
                    subprocess.run(["bash", script], env=env, capture_output=True, check=True)
                self.assertTrue((folder / "tothless").is_file())
                self.assertFalse((folder / "setup").exists())
                if occupied:
                    self.assertEqual(shortcut.read_text(), "personal")
                else:
                    self.assertTrue(shortcut.samefile(folder / "tothless"))
