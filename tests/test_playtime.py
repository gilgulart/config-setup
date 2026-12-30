import io
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from config_setup import cat_art, playtime, themes


class PlaytimeTests(unittest.TestCase):
    def test_traversal(self):
        valid = set(cat_art.palette(themes.palette("mata-noturna"))) | {"."}
        self.assertGreaterEqual(len(playtime.SCENES), 6)
        for scene in playtime.SCENES:
            edges = set()
            seen_colors = set()
            for i in range(60):
                rows = playtime.frame(scene, i, 60, 100)
                self.assertEqual(len(rows), playtime.HEIGHT)
                self.assertTrue(all(len(r) == 100 for r in rows))
                colors = set("".join(rows))
                self.assertFalse(colors - valid, f"{scene}: {colors - valid}")
                seen_colors |= colors
                for row in rows:
                    edges.update(j for j, c in enumerate(row) if c != ".")
            self.assertEqual(edges, set(range(100)), scene)
            self.assertTrue({"W", "B", "k", "G"} <= seen_colors, scene)

    def test_interrupt(self):
        with (
            redirect_stdout(io.StringIO()) as stream,
            patch.dict(os.environ, {}, clear=True),
            patch.object(stream, "isatty", return_value=True),
            patch("shutil.get_terminal_size", return_value=os.terminal_size((100, 32))),
            patch("config_setup.player._enable_vt", return_value=True),
        ):
            self.assertTrue(playtime.play(lambda delay: True))
            self.assertTrue(stream.getvalue().endswith("\033[?25h\033[?1049l"))
            os.environ["TOTHLESS_MOTION"] = "off"
            self.assertFalse(playtime.play(lambda delay: False))


def test_horizontal_player(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("TOTHLESS_MOTION", raising=False)
    monkeypatch.setattr("shutil.get_terminal_size", lambda: os.terminal_size((90, 28)))
    stream = io.StringIO()
    calls = []
    real_frame = playtime.frame

    def record(scene, index, count, width):
        calls.append((scene, index, count, width))
        return real_frame(scene, index, count, width)

    monkeypatch.setattr(playtime, "frame", record)
    monkeypatch.setattr(stream, "isatty", lambda: True)
    monkeypatch.setattr("config_setup.player._enable_vt", lambda stack: True)
    with redirect_stdout(stream):
        assert playtime.play(lambda delay: False, scene="leapfrog")
    assert len(calls) == 60
    assert calls[0] == ("leapfrog", 0, 60, 89)
    assert calls[-1] == ("leapfrog", 59, 60, 89)
    out = stream.getvalue()
    assert out.count("\033[?1049h") == 1
    assert out.endswith("\033[?25h\033[?1049l")


def test_demo_plays_all_horizontal_scenes(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("TOTHLESS_MOTION", raising=False)
    monkeypatch.setattr("shutil.get_terminal_size", lambda: os.terminal_size((90, 28)))
    stream = io.StringIO()
    seen = []
    real_frame = playtime.frame

    def record(scene, index, count, width):
        if index == 0:
            seen.append(scene)
        return real_frame(scene, index, count, width)

    monkeypatch.setattr(playtime, "frame", record)
    monkeypatch.setattr(stream, "isatty", lambda: True)
    monkeypatch.setattr("config_setup.player._enable_vt", lambda stack: True)
    with redirect_stdout(stream):
        assert playtime.play(lambda delay: False, demo=True)
    assert tuple(seen) == playtime.SCENES


def test_preserve_key(monkeypatch):
    import pytest

    if os.name == "nt":
        pytest.skip("PTY POSIX")
    import pty

    from config_setup import welcome

    master, slave = pty.openpty()
    try:
        with os.fdopen(slave, "r") as stream:
            monkeypatch.setattr("sys.stdin", stream)
            with welcome.interruptible() as wait:
                os.write(master, b"g")
                assert wait(1)
                assert os.read(slave, 1) == b"g"
    finally:
        os.close(master)


def test_write_failure(monkeypatch):
    import pytest

    class Output(io.StringIO):
        failed = False

        def write(self, text):
            if len(text) > 100 and not self.failed:
                self.failed = True
                raise OSError("interrupted")
            return super().write(text)

    out = Output()
    monkeypatch.setattr(out, "isatty", lambda: True)
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("TOTHLESS_MOTION", raising=False)
    monkeypatch.setattr("config_setup.player._enable_vt", lambda stack: True)
    with redirect_stdout(out), pytest.raises(OSError):
        playtime.play(lambda delay: False)
    assert out.getvalue().endswith("\033[?25h\033[?1049l")
