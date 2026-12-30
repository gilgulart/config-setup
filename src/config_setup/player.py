"""Exibe o mascote em terminais compatíveis com cores RGB e blocos Unicode."""

import os
import shutil
import sys
import textwrap
import time
from contextlib import ExitStack

from .sprites import PALETTE, frames


def _enable_vt(stack: ExitStack) -> bool:
    if os.name != "nt":
        return True

    import ctypes
    import msvcrt
    from ctypes.wintypes import DWORD, HANDLE

    try:
        handle = HANDLE(msvcrt.get_osfhandle(sys.stdout.fileno()))
        kernel = ctypes.windll.kernel32
        mode = DWORD()
        if not kernel.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        # ENABLE_PROCESSED_OUTPUT e ENABLE_VIRTUAL_TERMINAL_PROCESSING
        if not kernel.SetConsoleMode(handle, mode.value | 0x05):
            return False
        stack.callback(kernel.SetConsoleMode, handle, mode.value)
        return True
    except (OSError, ValueError):
        return False


def _cell(top: str, bottom: str) -> str:
    if top == bottom == ".":
        return " "
    if top == ".":
        top, bottom, glyph = bottom, ".", "▄"
    else:
        glyph = "▀"
    foreground = ";".join(map(str, PALETTE[top]))
    background = "49" if bottom == "." else "48;2;" + ";".join(map(str, PALETTE[bottom]))
    return f"\033[38;2;{foreground};{background}m{glyph}\033[0m"


def _render(frame: tuple[str, ...]) -> str:
    rows = iter(frame)
    return "".join(
        "".join(_cell(a, b) for a, b in zip(top, bottom)) + "\n"
        for top, bottom in zip(rows, rows)
    )


def _layout(art: str, caption: tuple[str, ...], columns: int) -> str:
    if not caption:
        return art
    inset = " " * min(2, columns - 33)
    rows = [inset + row for row in art.splitlines()]
    styles = ("\033[1;38;2;112;235;178m", "\033[1m")
    labels = [
        (styles[i] if i < len(styles) else "\033[2m") + part + "\033[0m"
        for i, label in enumerate(caption)
        for part in textwrap.wrap(label, width=columns - 3)
    ]
    if 38 + max(map(len, caption)) < columns and len(labels) <= len(rows):
        start = (len(rows) - len(labels)) // 2
        for i, label in enumerate(labels, start):
            rows[i] += "    " + label
    else:
        rows.append("")
        rows.extend("  " + label for label in labels)
    return "\n" + "\n".join(rows) + "\n\n"


def play(scene: str, *, no_color: bool = False, caption: tuple[str, ...] = (),
         static=False, wait=None) -> bool:
    """Mantém o último quadro na tela e preserva a saída de automações."""
    if no_color or "NO_COLOR" in os.environ or not sys.stdout.isatty():
        return False
    if os.getenv("TERM") == "dumb":
        return False
    columns, lines = shutil.get_terminal_size()
    if columns <= 32 or lines <= 12:
        return False
    try:
        ("▀▄" + "".join(caption)).encode(sys.stdout.encoding or "ascii")
    except (LookupError, UnicodeEncodeError):
        return False

    with ExitStack() as stack:
        if not _enable_vt(stack):
            return False
        sequence = list(frames(scene))
        if not sequence:
            return False

        def render(frame: tuple[str, ...]) -> str:
            return _layout(_render(frame), caption, columns)

        if static or os.getenv("TOTHLESS_MOTION") == "off" or len(sequence) == 1:
            index = 3 if scene == "success" and len(sequence) >= 4 else -1
            print(render(sequence[index][0]), end="", flush=True)
            return True
        first = render(sequence[0][0])
        height = first.count("\n")
        if height >= lines:
            print(first, end="", flush=True)
            return True
        try:
            prefix = "\033[?25l"
            for i, (frame, delay) in enumerate(sequence):
                if shutil.get_terminal_size() != (columns, lines):
                    break
                print(prefix + (render(frame) if i else first), end="", flush=True)
                prefix = f"\033[{height}A"
                if wait is None:
                    time.sleep(delay)
                elif wait(delay):
                    break
        finally:
            print("\033[0m\033[?25h", end="", flush=True)
    return True
