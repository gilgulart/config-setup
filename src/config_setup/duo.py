"""Silhuetas da dupla em uma grade de subpixels do terminal."""

import sys
from functools import lru_cache
from itertools import groupby

from . import poses
from .ui import rgb

GLYPHS = " ▘▝▀▖▌▞▛▗▚▐▜▄▙▟█"
SCENES = ("companions", "pounce", "chase", "flip", "tumble", "limit", "groom", "sleep")


@lru_cache(maxsize=4096)
def cell(colors):
    if len(set(colors)) == 1:
        return f"\033[48;2;{rgb(colors[0])}m "
    pixels = [bytes.fromhex(c[1:]) for c in colors]

    # A partição complementar produz o mesmo erro. Fixe o quarto ponto no fundo.
    def cluster(mask):
        points = [v for i, v in enumerate(pixels) if mask & (1 << i)]
        center = bytes(round(sum(ch) / len(points)) for ch in zip(*points))
        return sum((a - b) ** 2 for p in points for a, b in zip(p, center)), center.hex()

    def candidate(mask):
        a, fg = cluster(mask)
        b, bg = cluster(15 - mask)
        return a + b, mask, rgb("#" + fg), rgb("#" + bg)

    _, mask, fg, bg = min(map(candidate, range(1, 8)))
    return f"\033[38;2;{fg};48;2;{bg}m{GLYPHS[mask]}"


def pixels(theme, scene, t, cols, rows, *, short=False):
    from .stage import grid

    return grid(
        poses.frame(scene, round(t * (1960 if short else 5000)), short=short),
        poses.palette(theme),
        cols,
        rows,
    )


def render(theme, scene="companions", t=0, cols=33, rows=13, *, short=False):
    return lines_for(pixels(theme, scene, t, cols, rows, short=short), cols)


def lines_for(grid, cols):
    try:
        GLYPHS.encode(sys.stdout.encoding or "utf8")
        step = 1
    except (LookupError, UnicodeError):
        step = 0
    lines = []
    for a, b in zip(grid[::2], grid[1::2]):
        # Agrupe células contíguas para não emitir um código RGB por espaço.
        cells = (cell((a[i], a[i + step], b[i], b[i + step])) for i in range(0, 2 * cols, 2))
        line = []
        for token, group in groupby(cells):
            length = sum(1 for _ in group)
            line.append(token[:-1] + token[-1] * length)
        lines.append("".join(line) + "\033[0m")
    return lines


def repaint(lines, previous, top=None, left=1):
    """Atualiza o palco absoluto ou, no CLI, o bloco acima do cursor."""
    changes = []
    for i, line in enumerate(lines):
        if previous and line == previous[i]:
            continue
        if top is None:
            changes.append(f"\0337\033[{len(lines) + 1 - i}A\r{line}\0338")
        else:
            changes.append(f"\033[{top + i};{left}H{line}")
    return "".join(changes)
