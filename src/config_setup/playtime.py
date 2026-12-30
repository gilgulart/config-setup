"""Tothless e Snow em pixel art. Coordenadas em meios de célula na vertical."""
import math
import os
import random
import shutil
import sys
import time
from contextlib import ExitStack

from . import player

SCENES = ("chase", "roll", "carry")
FACE = (
    ".SS.......SS.",
    ".SKS.....SKS.",
    ".SDKSSSSSKDS.",
    ".SDKKKKKKKDS.",
    ".SKKKKKKKKKS.",
    "SKKGGKKKKGGKS",
    "SKGKWGKKGKWGS",
    "SKGKKGKKGKKGS",
    ".SKLLKKKKLLS.",
    "SSKKKKKPKKKSS",
    "..SSKKKKKSS..",
    "....SSSSS....",
)
WHITE = str.maketrans("KSDGL", "WAPBC")
KITTEN = (
    "S.......S", "SKSSSSSKS", "SKKKKKKKS", "SGWKKKGWS", "SGKKKKGKS",
    ".SLKPKLS.", "..SKKKS..", ".SKKDKKS.", ".SSSKSSS.", "...SSS...",
)


def _cat(white, tick, carry=False, curl=False):
    pixels = {}
    fur, edge, shade = ("W", "A", "C") if white else ("K", "S", "D")

    def oval(cx, cy, rx, ry, color):
        for y in range(-ry, ry + 1):
            r = round(rx * math.sqrt(1 - (y / ry) ** 2))
            for x in range(-r, r + 1):
                pixels[cx + x, cy + y] = color

    def stamp(x, y, rows):
        for j, row in enumerate(rows):
            for i, color in enumerate(row):
                if color != ".":
                    pixels[x + i, y + j] = color

    phase = tick * math.pi / 5
    if curl:
        oval(0, 0, 8, 8, edge)
        oval(0, 0, 7, 7, fur)
        stamp(-5, -8, FACE)
        for i in range(10):
            oval(-5 + i, 4 + round(math.sin(i / 3)), 1, 1, shade)
        return pixels

    # A cauda do angorá tem uma silhueta mais volumosa.
    for i in range(12):
        x = -6 - i
        y = -5 - round(3 * math.sin(i / 4 + phase / 3) + i / 3)
        oval(x, y, 2 if white else 1, 2 if white else 1, edge)
        oval(x, y, 1, 1, fur)
    for side in (-1, 1):
        for pair in (-1, 1):
            angle = phase + (pair + 1) * 1.3 + side * .5
            dx = round(4 * math.cos(angle)) * side
            dy = round(2 * max(0, math.sin(angle)))
            for i in range(5):
                oval(side * 5 + round(dx * i / 4), -5 + i - round(dy * i / 4),
                     1, 1, shade if pair == -1 else fur)
    oval(0, -7, 9, 5, edge)
    oval(0, -7, 8, 4, fur)
    if white:
        for i in range(4):
            oval(3 + i, -5 + i % 2, 2, 2, fur)
    head = [row.translate(WHITE) for row in FACE] if white else FACE
    if white:
        head[6] = "AWBKWBWWBKWBA"
        head[7] = "AWBKKBWWBKKBA"
    stamp(2, -16 if carry else -14, head)
    if carry:
        stamp(7 + round(math.sin(phase)), -5, KITTEN)
    return pixels


def frame(scene, index, count, width):
    grid = [["."] * width for _ in range(26)]
    t = index / (count - 1)
    carry = scene == "carry"
    center = round(-13 + (width + (31 if carry else 65)) * t)
    for white in ([True] if carry else [False, True]):
        tick = index + (4 if white else 0)
        roll = scene == "roll" and not white and .24 <= t <= .72
        x = center - (35 if white and not carry else 0)
        lift = round(2 * max(0, math.sin(tick * math.pi / 5)))
        if white and scene == "chase":
            lift += round(6 * max(0, 1 - ((t - .6) / .17) ** 2))
        y = (18 if carry else 24) - lift
        pixels = _cat(white, tick, carry, roll)
        if roll:
            angle = (t - .24) / .48 * math.tau
            c, s = math.cos(angle), math.sin(angle)
            pixels = {(u, v): pixels.get((round(c*u+s*v), round(c*v-s*u)), ".")
                      for u in range(-10, 11) for v in range(-10, 11)}
            y = 16 - round(3 * math.sin(angle / 2))
        for (u, v), color in pixels.items():
            col, row = x + u, y + v
            if scene == "roll":
                col = width - 1 - col
            if 0 <= col < width and 0 <= row < 26 and color != ".":
                grid[row][col] = color
    return tuple("".join(row) for row in grid)


def play(wait, *, demo=False):
    size = shutil.get_terminal_size()
    if (size.columns < 40 or size.lines < 15 or os.getenv("TOTHLESS_MOTION") == "off"
            or not sys.stdout.isatty() or "NO_COLOR" in os.environ):
        return False
    width = size.columns - 1
    with ExitStack() as stack:
        if not player._enable_vt(stack):
            return False
        print("\033[?1049h\033[?25l", end="")
        stack.callback(print, "\033[0m\033[?25h\033[?1049l", end="", flush=True)
        for scene in SCENES if demo else (random.choice(SCENES),):
            start = time.monotonic()
            for i in range(50):
                if shutil.get_terminal_size() != size:
                    return True
                art = player._render(frame(scene, i, 50, width)).rstrip("\n")
                print(f"\033[{(size.lines-13)//2+1};1H{art}", end="", flush=True)
                if wait(max(0, start + (i + 1) * .04 - time.monotonic())):
                    return True
    return True
