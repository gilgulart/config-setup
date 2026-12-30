import io
import os
import re
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from config_setup import cli, ui


class InterfaceTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"TERM": "xterm"}, clear=True))
        self.stream = self.enterContext(redirect_stdout(io.StringIO()))

    def test_narrow_inventory_keeps_entire_path(self):
        screen = ui.Screen(True, width=38)
        screen.inventory({"pyright-langserver": "/long/path/" + "a" * 60 + " (2.1)"})
        text = re.sub(r"\033\[[0-9;]*m", "", self.stream.getvalue())
        self.assertIn("pyright-langserver", text)
        self.assertIn("2.1", text)
        self.assertIn("/long/path/" + "a" * 60, "".join(text.split()))
        self.assertLess(max(map(len, text.splitlines())), 38)

    def test_plain_scan(self):
        ui.Screen(False).inventory({"git": "/bin/git (2.4)"})
        self.assertEqual(self.stream.getvalue(), "git: /bin/git (2.4)\n")

    def test_help(self):
        self.assertEqual(cli.run(["--help", "--no-color"]), 0)
        output = self.stream.getvalue()
        self.assertNotIn("\033", output)
        for name in (*cli.OPERATIONS, "--target", "--module", "--elevate", "--skills"):
            self.assertIn(name, output)
