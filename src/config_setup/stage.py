"""Palco reservado da dupla. Nunca consulta o terminal pela entrada do shell."""

import os
import re
from itertools import groupby

from . import duo, poses


def mode(sixel, pixels, passthrough):
    if sixel and pixels and passthrough and pixels[0] >= 128 and pixels[1] >= 96:
        return "sixel"
    return "unicode"


def cell_size():
    """Suporte confirmado pelo usuário. A geometria é medida em pixels por célula."""
    if (
        os.getenv("TMUX")
        or os.getenv("STY")
        or os.getenv("ZELLIJ")
        or os.getenv("TERM", "").startswith(("screen", "tmux"))
    ):
        return None
    value = os.getenv("TOTHLESS_SIXEL", "")
    match = re.fullmatch(r"([1-9]\d?)x([1-9]\d?)", value)
    if match:
        return tuple(map(int, match.groups()))
    if value == "1" and os.name == "posix":
        import fcntl
        import struct
        import termios

        try:
            rows, cols, w, h = struct.unpack("HHHH", fcntl.ioctl(1, termios.TIOCGWINSZ, bytes(8)))
            if rows and cols and w and h and not (w % cols or h % rows):
                return w // cols, h // rows
        except OSError:
            pass
    return None


def _runs(data, scale):
    for code, group in groupby(data):
        n = sum(1 for _ in group) * scale
        char = chr(63 + code)
        yield f"!{n}{char}" if n > 3 else char * n


def sixel(frame, colors, scale):
    """Faixas de seis linhas, com o fundo explícito para cobrir a pose anterior."""
    width, height = poses.WIDTH, poses.HEIGHT
    parts = [f'\033P0;0;0q"1;1;{width * scale};{height * scale}']
    for i, color in enumerate(colors):
        r, g, b = (round(v * 100 / 255) for v in bytes.fromhex(color[1:]))
        parts.append(f"#{i};2;{r};{g};{b}")
    bands = []
    for y in range(0, height * scale, 6):
        planes = {}
        for bit in range(6):
            start = (y + bit) // scale * width
            for x, color in enumerate(frame[start : start + width]):
                if color not in planes:
                    planes[color] = bytearray(width)
                planes[color][x] |= 1 << bit
        bands.append(
            "$".join(
                f"#{index}" + "".join(_runs(data.rstrip(b"\0"), scale))
                for index, data in planes.items()
            )
        )
    return "".join(parts) + "-".join(bands) + "\033\\"


class Stage:
    def __init__(self, cols, rows, top, left, cell=None):
        self.cols, self.rows = cols, rows
        self.top, self.left = top, left
        self.previous = []
        self.last = None
        self.scale = 0
        if cell:
            w, h = cell
            pixels = cols * w, rows * h
            if mode(True, pixels, True) == "sixel":
                self.scale = min(pixels[0] // 128, pixels[1] // 96, 6)
                self.left += (pixels[0] - 128 * self.scale) // (2 * w)
                self.top += (pixels[1] - 96 * self.scale) // (2 * h)

    def paint(self, frame, theme):
        colors = poses.palette(theme)
        if (frame, colors) == self.last:
            return ""
        self.last = frame, colors
        if self.scale:
            image = sixel(frame, colors, self.scale)
            return f"\0337\033[{self.top};{self.left}H{image}\0338"
        lines = duo.lines_for(grid(frame, colors, self.cols, self.rows), self.cols)
        output = duo.repaint(lines, self.previous, self.top, self.left)
        self.previous = lines
        return output


def grid(frame, colors, cols, rows):
    """Redução sem interpolação. Preserve o par de olhos mesmo em palcos pequenos."""
    width, height = min(cols * 2, rows * 6), rows * 2
    left = cols - width // 2
    blank = [colors[0]] * left
    xs = [(2 * x + 1) * 128 // (2 * width) for x in range(width)]
    result = []
    for y in range(height):
        offset = (8 + (2 * y + 1) * 78 // (2 * height)) * 128
        result.append(blank + [colors[frame[offset + x]] for x in xs] + blank)
    for eye in (8, 15):
        pts = [
            (x, y)
            for y in range(8, 86)
            for x in range(128)
            if frame[y * 128 + x] == eye
        ]
        if not pts:
            continue
        pts.sort()
        clusters = [[pts[0]]]
        for pt in pts[1:]:
            if pt[0] - clusters[-1][-1][0] >= 4:
                clusters.append([pt])
            else:
                clusters[-1].append(pt)
        fur = colors[11 if eye == 15 else 3]
        for group in clusters[:2]:
            cx = sum(p[0] for p in group) / len(group)
            cy = sum(p[1] for p in group) / len(group)
            row = min(height - 1, max(0, round((cy - 8) * height / 78)))
            col = min(cols * 2 - 2, max(0, (left + int(cx * width / 128)) // 2 * 2))
            result[row][col : col + 2] = [colors[eye]] * 2
            if rows <= 7:
                result[row ^ 1][col : col + 2] = [fur] * 2
    return result
