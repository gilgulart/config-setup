"""Saudação local sem inventário, rede ou execução de programas dos projetos."""
import os
import platform
import sys
import time
from contextlib import contextmanager

from . import player, playtime, projects, ui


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
                time.sleep(.01)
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
    if (not sys.stdin.isatty() or not sys.stdout.isatty() or os.getenv("CI")
            or mode not in ("animated", "static", "demo")):
        return
    system = "Ubuntu · WSL2" if os.getenv("WSL_DISTRO_NAME") else platform.system()
    names = [p.name[:25] for p in projects.load()[:3]]
    title = "Tothless e Snow" if mode == "demo" else "TOTHLESS"
    caption = (title, system, "  ·  ".join(names) or "tl   Abrir painel")
    if color and ui.colors_enabled():
        with interruptible() as wait:
            if mode != "static" and playtime.play(wait, demo=mode == "demo"):
                print("  ".join(caption))
                return
            if player.play("welcome", caption=caption, static=True):
                return
    print("  ".join(caption))


if __name__ == "__main__":
    try:
        show(sys.argv[1])
    except (OSError, ValueError, KeyboardInterrupt):
        pass
