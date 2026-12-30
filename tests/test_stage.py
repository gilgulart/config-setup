import re

import pytest

from config_setup import poses, stage, themes, ui


@pytest.mark.parametrize(
    "support,size,direct,expected",
    [
        (False, (320, 200), True, "unicode"),
        (True, None, True, "unicode"),
        (True, (128, 95), True, "unicode"),
        (True, (127, 96), True, "unicode"),
        (True, (128, 96), False, "unicode"),
        (True, (256, 192), True, "sixel"),
    ],
)
def test_mode(support, size, direct, expected):
    assert stage.mode(support, size, direct) == expected


@pytest.mark.parametrize("key", themes.catalog())
@pytest.mark.parametrize("cell", [None, (8, 16)])
def test_paint(key, cell):
    theme = themes.palette(key)
    canvas = stage.Stage(33, 16, 2, 3, cell)
    rest = poses.frame("companions", 0, short=False)
    first = canvas.paint(rest, theme)
    assert first and not canvas.paint(rest, theme)
    assert "\033[2J" not in first and "\n" not in first
    if cell:
        assert '\033P0;0;0q"1;1;256;192' in first and first.endswith("\033\\\0338")
    else:
        assert "\033P" not in first
        assert ui.width(re.sub(r"\x1b\[\d+;\d+H", "", first)) == 33 * 16
    update = canvas.paint(poses.frame("companions", 2000, short=False), theme)
    assert update and "\033[2J" not in update
    assert cell or len(update) < len(first)


def test_unknown_capability(monkeypatch):
    monkeypatch.delenv("TOTHLESS_SIXEL", raising=False)
    assert stage.cell_size() is None
    monkeypatch.setenv("TOTHLESS_SIXEL", "8x16")
    assert stage.cell_size() == (8, 16)
    monkeypatch.setenv("TMUX", "test")
    assert stage.cell_size() is None


def test_zellij(monkeypatch):
    monkeypatch.setenv("TOTHLESS_SIXEL", "8x16")
    monkeypatch.setenv("ZELLIJ", "1")
    assert stage.cell_size() is None
