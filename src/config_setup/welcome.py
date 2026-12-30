"""Saudação local sem inventário, rede ou execução de programas dos projetos."""

import os
import shutil
import sys
import time
from contextlib import contextmanager

from . import cat_art, playtime, projects, ui


@contextmanager
def interruptible():
    # Consultar a fila sem retirar a primeira tecla que pertence ao shell.
    if os.name == "nt":
        import msvcrt

        def wait(delay):
            end = time.monotonic() + delay
            while time.monotonic() < end:
                if msvcrt.kbhit():
                    return True
                time.sleep(0.01)
            return False

        yield wait
    else:
        import select
        import termios
        import tty

        fd = sys.stdin.fileno()
        original = tty.setcbreak(fd, termios.TCSANOW)
        try:
            yield lambda delay: bool(select.select([fd], [], [], delay)[0])
        finally:
            termios.tcsetattr(fd, termios.TCSANOW, original)


def show(mode, *, color=True):
    if (
        not sys.stdin.isatty()
        or not sys.stdout.isatty()
        or os.getenv("CI")
        or mode not in ("animated", "compact", "static", "demo")
    ):
        return
    from .cli import VERSION
    from .updates import notice

    names = [p.name[:25] for p in projects.load()[:3]]
    cols, rows = shutil.get_terminal_size()
    styled = bool(color and ui.colors_enabled())
    screen = ui.Screen(styled, width=cols)
    if styled and mode != "compact":
        with interruptible() as wait:
            if (
                cols >= 40
                and rows >= 15
                and (mode == "static" or not playtime.play(wait, demo=mode == "demo"))
            ):
                portrait = cat_art.render_portrait(screen.theme, compact=True, bg=None)
                print()
                print("\n".join("  " + row for row in portrait))

    update_msg = notice(VERSION)
    env = ui.environment()
    if styled:
        sep = screen.ink("  ·  ", "border")
        line1 = (
            "  "
            + screen.ink("◆ ", "accent", bold=True)
            + screen.ink("Tothless", "text", bold=True)
            + sep
            + screen.ink(env, "muted")
        )
        if update_msg:
            line2 = "  " + screen.ink("● ", "warning", bold=True) + screen.ink(update_msg, "text")
        else:
            line2 = (
                "  "
                + screen.ink("tl", "accent", bold=True)
                + "  "
                + screen.ink("Abrir painel", "muted")
            )
        if names:
            line3 = "  " + sep.join(screen.ink(name, "text") for name in names)
        else:
            line3 = "  " + screen.ink("tl projects add PASTA", "muted")
        for line in (line1, line2, line3):
            print(ui.fit(line, cols - 1).rstrip())
    else:
        for label in (
            "Tothless   " + env,
            update_msg or "tl   Abrir painel",
            "  ·  ".join(names) or "tl projects add PASTA",
        ):
            print(ui.fit(label, cols - 1).rstrip())


if __name__ == "__main__":
    try:
        show(sys.argv[1])
    except (OSError, ValueError, KeyboardInterrupt):
        pass
