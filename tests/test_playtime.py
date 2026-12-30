import io
import os
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout

from config_setup import playtime, sprites


class PlaytimeTests(unittest.TestCase):
    def test_traversal(self):
        for scene in playtime.SCENES:
            edges = set()
            for i in range(50):
                rows = playtime.frame(scene, i, 50, 100)
                self.assertEqual(len(rows), 26)
                self.assertTrue(all(len(r) == 100 for r in rows))
                colors = set("".join(rows))
                self.assertFalse(colors - set(sprites.PALETTE) - {"."})
                if i == 24:
                    self.assertTrue({"G", "W", "B", "K"} <= colors)
                for row in rows:
                    edges.update(j for j, c in enumerate(row) if c != ".")
            self.assertEqual(edges, set(range(100)))

    def test_interrupt(self):
        with redirect_stdout(io.StringIO()) as stream, patch.dict(os.environ, {}, clear=True), \
             patch.object(stream, "isatty", return_value=True), \
             patch("shutil.get_terminal_size", return_value=os.terminal_size((100, 32))), \
             patch("config_setup.player._enable_vt", return_value=True):
            self.assertTrue(playtime.play(lambda delay: True))
            self.assertTrue(stream.getvalue().endswith("\033[?25h\033[?1049l"))
            os.environ["TOTHLESS_MOTION"] = "off"
            self.assertFalse(playtime.play(lambda delay: False))
