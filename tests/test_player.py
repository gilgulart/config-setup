import io
import os
import re
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from config_setup import player


class Terminal(io.StringIO):
    encoding = "utf-8"

    def isatty(self):
        return True


class PlayerTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"TERM": "xterm-256color"}, clear=True))
        self.output = self.enterContext(redirect_stdout(Terminal()))
        self.size = self.enterContext(patch("shutil.get_terminal_size"))
        self.size.return_value = os.terminal_size((80, 24))
        self.sleep = self.enterContext(patch("time.sleep"))
        self.enterContext(patch.object(player, "_enable_vt", return_value=True))
        self.enterContext(patch.object(player, "PALETTE", {"x": (1, 2, 3), "y": (4, 5, 6)}))
        frame = ("x.x.".ljust(32, "."), ".yy.".ljust(32, ".")) + ("." * 32,) * 22
        self.frames = self.enterContext(patch.object(player, "frames"))
        self.frames.return_value = iter([(frame, 0.1), (frame, 0.2)])

    def test_unsupported_output_is_silent(self):
        with redirect_stdout(io.StringIO()) as pipe:
            player.play("peek")
            self.assertEqual(pipe.getvalue(), "")
        player.play("peek", no_color=True)
        for env in ({"TERM": "dumb"}, {"NO_COLOR": "1"}):
            with patch.dict(os.environ, env):
                player.play("peek")
        with patch.object(Terminal, "encoding", "ascii"):
            player.play("peek")
        for size in ((31, 24), (80, 10)):
            self.size.return_value = os.terminal_size(size)
            player.play("peek")
        self.frames.assert_not_called()
        self.assertEqual(self.output.getvalue(), "")

    def test_static_preserves_transparency_and_dimensions(self):
        os.environ["TOTHLESS_MOTION"] = "off"
        player.play("success")
        output = self.output.getvalue()
        self.assertIn("38;2;1;2;3", output)
        self.assertIn("48;2;4;5;6", output)
        rows = re.sub(r"\033\[[0-9;]*m", "", output).splitlines()
        self.assertEqual(rows, ["▀▄▀".ljust(32)] + [" " * 32] * 11)
        self.sleep.assert_not_called()

    def test_static_caption_beside_mascot(self):
        os.environ["TOTHLESS_MOTION"] = "off"
        player.play("welcome", caption=("TOTHLESS", "Bem-vindo", "Escolha os módulos"))
        output = self.output.getvalue()
        rows = re.sub(r"\033\[[0-9;]*m", "", output).splitlines()
        self.assertEqual(len(rows), 14)
        self.assertEqual((rows[0], rows[-1]), ("", ""))
        self.assertTrue(rows[1].startswith("  ▀▄▀"))
        self.assertEqual(rows[5], " " * 38 + "TOTHLESS")
        self.assertIn("\033[1mBem-vindo", output)
        self.sleep.assert_not_called()

    def test_narrow_caption_stacks_and_tracks_cursor(self):
        self.size.return_value = (33, 24)
        player.play("welcome", caption=("TOTHLESS", "Menu", "Escolha os módulos para instalar agora"))
        output = self.output.getvalue()
        first, second = output.split("\033[19A")
        rows = re.sub(r"\033\[[?0-9;]*[mh]", "", first).splitlines()
        self.assertTrue(all(len(row) < 33 for row in rows))
        self.assertEqual(rows[14:16], ["  TOTHLESS", "  Menu"])
        self.assertIn("TOTHLESS", second)
        self.assertTrue(second.endswith("\033[?25h"))

    def test_short_terminal_avoids_cursor_rewind(self):
        self.size.return_value = (80, 13)
        player.play("welcome", caption=("TOTHLESS",))
        self.assertEqual(self.output.getvalue().count("TOTHLESS"), 1)
        self.sleep.assert_not_called()

    def test_static_success_shows_smile(self):
        from config_setup.sprites import frames

        os.environ["TOTHLESS_MOTION"] = "off"
        sequence = list(frames("success"))
        self.frames.return_value = iter(sequence)
        with patch.object(player, "_render", return_value="") as render:
            player.play("success")
        render.assert_called_once_with(sequence[3][0])

    def test_animation_overwrites_previous_frame(self):
        player.play("welcome")
        output = self.output.getvalue()
        self.assertEqual(output.count("\033[12A"), 1)
        self.assertEqual(output.count("▄"), 2)
        self.assertIn("\033[?25h", output)
        self.sleep.assert_any_call(0.1)

    def test_resize_stops_before_repositioning(self):
        self.sleep.side_effect = lambda _: setattr(self.size, "return_value", (22, 9))
        player.play("welcome")
        self.assertNotIn("\033[12A", self.output.getvalue())
        self.assertTrue(self.output.getvalue().endswith("\033[?25h"))

    def test_interrupt_restores_cursor(self):
        self.sleep.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            player.play("sleep")
        self.assertTrue(self.output.getvalue().endswith("\033[0m\033[?25h"))


class WindowsTests(unittest.TestCase):
    def test_console_mode_restored(self):
        import ctypes
        from contextlib import ExitStack
        from unittest.mock import MagicMock

        kernel = MagicMock()
        console = MagicMock()
        console.get_osfhandle.return_value = 1
        with (
            patch.dict("sys.modules", msvcrt=console),
            patch.object(ctypes, "windll", create=True, kernel32=kernel),
            patch("sys.stdout", MagicMock()),
            patch.object(os, "name", "nt"),
        ):
            with ExitStack() as stack:
                self.assertTrue(player._enable_vt(stack))
                self.assertEqual(kernel.SetConsoleMode.call_args.args[1], 5)
            self.assertEqual(kernel.SetConsoleMode.call_args.args[1], 0)
            kernel.GetConsoleMode.return_value = False
            with ExitStack() as stack:
                self.assertFalse(player._enable_vt(stack))
