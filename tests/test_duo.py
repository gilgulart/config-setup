"""Verifica proporção, legibilidade e movimento das poses no terminal."""

import io
import os

import pytest

from config_setup import duo, player, themes, ui


@pytest.mark.parametrize("key", themes.catalog())
def test_portrait(key):
    theme = themes.palette(key)
    grid = duo.pixels(theme, "companions", 0, 33, 16)

    def bounds(left, right):
        ys = [
            y
            for y, row in enumerate(grid)
            if any(c != theme["background"] for c in row[left:right])
        ]
        return min(ys), max(ys)

    small, base = bounds(0, 25)
    large, ground = bounds(25, 66)
    assert ground - large >= 28
    assert abs(base - ground) <= 1
    assert 0.52 <= (base - small + 1) / (ground - large + 1) <= 0.58


@pytest.mark.parametrize("key", themes.catalog())
def test_eyes_survive_quantization(key):
    for rows in (4, 5, 7, 11, 13, 15, 16):
        art = "".join(duo.render(themes.palette(key), rows=rows))
        for eye in ("#3ECF8E", "#4F95D8"):
            assert ";2;" + ui.rgb(eye) in art


def test_small_screen_and_motion():
    theme = themes.palette("minimalista-claro")
    for scene in duo.SCENES:
        poses = set()
        for i in range(36):
            lines = duo.render(theme, scene, i / 35, 32, 11)
            assert len(lines) == 11
            assert all(ui.width(line) == 32 and line.endswith("\033[0m") for line in lines)
            poses.add(tuple(lines))
        assert len(poses) > 1, scene


def test_half_blocks(monkeypatch):
    class LegacyStream(io.StringIO):
        encoding = "cp437"

    monkeypatch.setattr("sys.stdout", LegacyStream())
    lines = duo.render(themes.palette("mata-noturna"))
    assert set(ui.ANSI.sub("", "".join(lines))) == {" ", "▀"}


def test_demo_interrupt(monkeypatch):
    class Terminal(io.StringIO):
        encoding = "utf8"

        def isatty(self):
            return True

    output = Terminal()
    monkeypatch.setattr("sys.stdout", output)
    monkeypatch.setattr("sys.stdin", Terminal())
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("TOTHLESS_MOTION", raising=False)
    monkeypatch.setenv("TERM", "xterm")
    monkeypatch.setattr(player, "_enable_vt", lambda stack: True)
    monkeypatch.setattr("shutil.get_terminal_size", lambda: os.terminal_size((80, 24)))
    assert player.play("demo", pair=True, wait=lambda delay: True)
    text = output.getvalue()
    assert text.count("\n") == 17
    assert text.endswith("\033[0m\033[?25h")
