"""Início interativo com navegação por teclado em terminais locais."""

import os
import platform
import shutil
import sys
import textwrap
import time
from contextlib import ExitStack
from pathlib import Path

from . import player, projects, sprites


def read_key(timeout=None) -> str:
    """Lê um atalho e devolve o terminal ao modo original antes de despachar."""
    if not sys.stdin.isatty():
        char = sys.stdin.read(1) or "\x1b"
    elif os.name == "nt":
        import msvcrt

        if timeout is not None:
            deadline = time.monotonic() + timeout
            while not msvcrt.kbhit():
                if time.monotonic() >= deadline:
                    return ""
                time.sleep(.02)
        char = msvcrt.getwch()
        if char in ("\x00", "\xe0"):
            return {"H": "up", "P": "down", "K": "left", "M": "right"}.get(msvcrt.getwch(), "")
    else:
        import select
        import termios
        import tty

        fd = sys.stdin.fileno()
        original = tty.setcbreak(fd, termios.TCSANOW)
        try:
            if timeout is not None and not select.select([fd], [], [], timeout)[0]:
                return ""
            data = os.read(fd, 1)
            if not data:
                raise EOFError
            char = data.decode("ascii", "ignore")
            if char == "\x1b" and select.select([fd], [], [], 0.08)[0]:
                if os.read(fd, 1) in (b"[", b"O") and select.select([fd], [], [], 0.08)[0]:
                    return {b"A": "up", b"B": "down", b"C": "right", b"D": "left"}.get(
                        os.read(fd, 1), ""
                    )
        finally:
            termios.tcsetattr(fd, termios.TCSANOW, original)
    if char == "\x03":
        raise KeyboardInterrupt
    return {"\r": "enter", "\n": "enter", "\x1b": "esc"}.get(char, char.lower())


def _fit(value, width):
    if len(value) <= width:
        return value
    return value[:width - 3] + "..."


def _draw(screen, items, focus, query):
    height = shutil.get_terminal_size().lines
    sidebar = screen.styled and screen.width >= 84 and height >= 18
    width = screen.width - (38 if sidebar else 2)
    rule = screen.paint(("─" if screen.styled else "-") * width, "2")
    if screen.styled:
        print("\033[2J\033[H", end="")
    username = Path.home().name
    hello = f"Olá, {username}!" if username.isprintable() else "Olá!"
    system = "WSL2" if os.environ.get("WSL_DISTRO_NAME") else platform.system()
    lines = [screen.paint(_fit(f"TOTHLESS    {hello}    {system}", width)), rule]
    from .cli import VERSION
    from .updates import notice
    update = notice(VERSION)
    title = f"Busca · {query}" if query else "Projetos recentes"
    if update and not query:
        title = f"{title}    {update}" if width >= len(title) + len(update) + 4 else update
    lines.append(screen.paint(_fit(title, width), "1"))
    count = max(1, min(6, height - 12))
    start = focus // count * count
    for i, item in enumerate(items[start:start + count], start):
        marker = "> " if i == focus else "  "
        label = marker + ("* " if item.favorite else "") + item.name
        ref = projects.branch(item.path)
        if width >= 37 and ref:
            label = _fit(label, width - 18).ljust(width - 18) + "  " + _fit(ref, 16)
        label = _fit(label, width)
        lines.append(screen.paint(label.ljust(width), screen.accent + ";7") if i == focus else label)
    if items:
        lines.extend(["", screen.paint(_fit(items[focus].path, width))])
    else:
        lines.append(screen.paint(_fit("> Cadastrar pasta", width)))
    lines.extend([rule, screen.paint("Atalhos")])
    shortcuts = [
        "[N] Cadastrar", "[P] Projetos", "[F] Favorito",
        "[E] Ambiente", "[T] Aparência", "[D] Diagnóstico",
        "[B] Boas-vindas", "[R] Prompt",
    ]
    columns = min(3, max(1, width // 17))
    cell = width // columns
    for i in range(0, len(shortcuts), columns):
        lines.append("".join(_fit(s, cell).ljust(cell) for s in shortcuts[i:i + columns]))
    lines.append(rule)
    lines.extend(textwrap.wrap("Setas navegar   Enter abrir   / buscar   Q sair", width))
    if sidebar:
        art = player._render(next(sprites.frames("welcome"))[0]).splitlines()
        art.extend([" " * 32, screen.paint("Início".center(32))])
        lines.extend([""] * (len(art) - len(lines)))
        for i in range(len(lines)):
            left = art[i] if i < len(art) else " " * 32
            lines[i] = left + " │  " + lines[i]
    if height < len(lines) + 1:
        lines = lines[:max(1, height - 2)]
    screen("\n  ".join(lines) if screen.styled else "\n".join(lines))
    sys.stdout.flush()


def _wait(screen):
    size = shutil.get_terminal_size()
    animate = screen.styled and screen.width >= 84 and os.getenv("TOTHLESS_MOTION") != "off"
    blink = False
    deadline = time.monotonic() + 3.5
    while True:
        timeout = min(.4, max(0, deadline - time.monotonic())) if animate else .4
        key = read_key(timeout)
        if key or shutil.get_terminal_size() != size:
            return key
        if animate and time.monotonic() >= deadline:
            blink = not blink
            if size.lines >= 18:
                frame = list(sprites.frames("welcome"))[int(blink)][0]
                art = player._render(frame).splitlines()
                print("".join(f"\033[{i};3H{row}" for i, row in enumerate(art, 1)),
                      end="", flush=True)
            deadline = time.monotonic() + (.1 if blink else 3.5)


def _cursor(visible):
    print("\033[?25h" if visible else "\033[?25l", end="", flush=True)


def run(screen, dispatch) -> int:
    with ExitStack() as stack:
        if screen.styled and player._enable_vt(stack):
            print("\033[?1049h", end="")
            stack.callback(print, "\033[0m\033[?25h\033[?1049l", end="", flush=True)
        else:
            screen.styled = False
        try:
            return _loop(screen, dispatch)
        except EOFError:
            return 0


def _loop(screen, dispatch):
    query = ""
    focus = 0
    selected = None
    commands = {"e": "setup", "d": "doctor", "t": "theme", "b": "startup", "r": "prompt"}
    while True:
        screen.width = max(16, min(shutil.get_terminal_size().columns, 120) - 1)
        items = projects.search(projects.load(), query)
        items.sort(key=lambda item: not item.favorite)
        focus = next((i for i, item in enumerate(items) if item.name == selected),
                     min(focus, max(0, len(items) - 1)))
        selected = None
        if screen.styled:
            _cursor(False)
        _draw(screen, items, focus, query)
        key = _wait(screen)
        if screen.styled:
            _cursor(True)
        if key == "esc" and query:
            query, focus = "", 0
            continue
        if key in ("esc", "q"):
            return 0
        command = None
        if key in commands:
            command = [commands[key]]
        elif key in ("p", "/"):
            query = input("Buscar nome ou pasta (Enter lista tudo) > ").strip()
            if not query.isprintable():
                query = ""
            focus = 0
        elif key == "n" or (key == "enter" and not items):
            folder = input("Pasta existente (Enter cancela) > ").strip()
            if folder:
                command = ["projects", "add", folder]
        elif items:
            if key in ("up", "down"):
                focus = (focus + (1 if key == "down" else -1)) % len(items)
            elif key == "enter":
                command = ["open", items[focus].name]
            elif key == "f":
                command = ["projects", "favorite", items[focus].name]
        if not command:
            continue
        if items:
            selected = items[focus].name
        if screen.styled:
            print("\033[2J\033[H", end="", flush=True)
        editor = screen.styled and command[0] == "open"
        if editor:
            print("\033[?1049l", end="", flush=True)
        try:
            status = dispatch(command)
        finally:
            if editor:
                print("\033[?1049h", end="", flush=True)
        if not status and command[:2] == ["projects", "add"]:
            query = ""
            selected = Path(command[2]).expanduser().resolve().name
        if command == ["theme"]:
            from .ui import Screen
            screen = Screen(screen.styled)
        if status or key in ("d", "e"):
            print("Pressione uma tecla para voltar.", flush=True)
            if read_key() == "q":
                return 0
