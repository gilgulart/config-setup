"""Seleção por teclado e comandos diretos de aparência."""
import argparse
import shutil
import sys
from pathlib import Path
from uuid import uuid4

from . import dashboard, theme_bridge, themes, ui
from .system import detect


def _sample(theme, screen):
    if not screen.styled:
        return "  " + " ".join(theme[k] for k in ("background", "accent", "info", "git"))

    def color(key, plane):
        return f"\033[{plane};2;" + ui.rgb(theme[key]) + "m"

    bg = color("background", 48)
    w = min(46, max(28, screen.width - 4))
    prompt_plain = "  ~/dev  main  › git status"
    prompt = "".join(
        color(k, 38) + s
        for k, s in (
            ("info", "  ~/dev"),
            ("git", "  main"),
            ("accent", "  › "),
            ("text", "git status"),
        )
    ) + " " * max(0, w - len(prompt_plain))
    if screen.width < 38:
        return f"  {bg}{color('accent', 38)}  › {color('text', 38)}git status  \033[0m"
    rows = [prompt]
    for key, text in (
        ("muted", "  On branch main"),
        ("accent", "  +  src/app.py"),
        ("error", "  -  src/old.py"),
    ):
        rows.append(color(key, 38) + f"{text:<{w}}")
    return "\n".join(f"  {bg}{row}\033[0m" for row in rows)


def _choices(theme):
    return [
        ("Tema", theme["name"]), ("Fonte", theme["font"] or "Manter atual"),
        ("Tamanho", f"{theme['size']} pt"), ("Opacidade", f"{theme['opacity']}%"),
        ("Acrílico", "Sim" if theme["acrylic"] else "Não"),
        ("Ligaduras", "Sim" if theme["ligatures"] else "Não"),
    ]


def describe(theme, screen):
    for label, value in _choices(theme):
        screen.field(label, value)
    print(_sample(theme, screen))


def adjust(theme, row, fonts, delta):
    keys = list(themes.catalog())
    if row == 0:
        name = keys[(keys.index(theme["id"]) + delta) % len(keys)]
        theme = themes.palette(name, font=theme["font"], size=theme["size"])
    elif row == 1:
        theme["font"] = fonts[(fonts.index(theme["font"]) + delta) % len(fonts)]
    elif row == 2:
        theme["size"] = max(8, min(36, theme["size"] + delta))
    elif row == 3:
        theme["opacity"] = max(20, min(100, theme["opacity"] + 2 * delta))
    else:
        option = "ligatures" if row == 5 else "acrylic"
        theme[option] = not theme[option]
    return theme


def pick(screen, current, fonts, *, panel=False):
    keys = list(themes.catalog())
    fonts = [None, *fonts]
    theme = dict(current or themes.palette(keys[0], font=next(iter(fonts[1:]), None)))
    if theme["font"] not in fonts:
        theme["font"] = None
    row = 0
    size = None
    try:
        if screen.styled:
            print(("" if panel else "\033[?1049h") + "\033[?25l", end="")
        while True:
            current_size = shutil.get_terminal_size()
            width = current_size.columns
            if screen.styled:
                print("\033[H" + ("\033[2J" if current_size != size else ""), end="")
            size = current_size
            card_w = max(32, min(72, width - 4))
            print(
                "  "
                + screen.ink("◆ ", "accent", bold=True)
                + screen.ink("Tothless", "text", bold=True)
                + screen.ink("  ·  ", "border")
                + screen.ink("Aparência", "muted")
                + "\n"
            )
            if width >= 66 and current_size.lines >= 24 and screen.styled:
                pal_rows = []
                for name, choice in themes.catalog().items():
                    dots = " ".join(
                        screen.paint("●", "38;2;" + ui.rgb(choice[k]))
                        for k in ("accent", "info", "git", "warning")
                    )
                    selected = theme["id"] == name
                    marker = screen.ink("▸ ", "accent", "select" if selected else None, True) if selected else "  "
                    label = screen.ink(ui.fit(choice["name"], card_w - 15), "text", "select" if selected else None, selected)
                    pal_rows.append(marker + label + " " + dots)
                for line in screen.card("Paleta", pal_rows, card_w, row == 0):
                    print("  " + line + "\033[K")
                print()
            field_rows = []
            for i, (label, value) in enumerate(_choices(theme)):
                if i == 3:
                    blocks = theme["opacity"] // 10
                    value = "━" * blocks + "─" * (10 - blocks) + " " + value
                elif i > 3:
                    value = ("● Ativo" if value == "Sim" else "○ Inativo")
                line = f"{'▸ ' if row == i else '  '}{label:<12} {value}"
                if screen.styled and row == i:
                    line = screen.ink(ui.fit(line, card_w - 4), "text", "select", True)
                field_rows.append(line)
            if screen.styled:
                for line in screen.card("Ajustes", field_rows, card_w, row != 0):
                    print("  " + line + "\033[K")
            else:
                for line in field_rows:
                    print("  " + line)
            print("\n" + _sample(theme, screen))
            footer = screen.keys_bar(
                [("↑↓", "Campo"), ("←→", "Ajustar"), ("Enter", "Revisar"), ("Esc", "Voltar")],
                card_w,
            )
            print("\n  " + footer, flush=True)
            key = dashboard.read_key()
            if key in ("q", "esc"):
                return None
            if key == "enter":
                return theme
            if key in ("up", "down"):
                row = (row + (1 if key == "down" else -1)) % 6
            if key not in ("left", "right"):
                continue
            delta = 1 if key == "right" else -1
            theme = adjust(theme, row, fonts, delta)
    finally:
        if screen.styled:
            print("\033[0m\033[?25h" + ("" if panel else "\033[?1049l"), end="", flush=True)


def _confirm(message):
    return ui.confirm(message)


def _review(data, label, screen):
    if screen.styled:
        screen.section(label)
    else:
        print(label)
    for note in data["notes"]:
        screen.field("Aviso", note)
    for path in data["paths"]:
        screen.field("Conflito" if path in data["conflicts"] else "Alterar", path)


def run(args, screen, *, panel=False):
    parser = argparse.ArgumentParser(prog="tl theme", allow_abbrev=False)
    parser.add_argument("action", nargs="?", choices=["list", "preview", "apply", "restore"])
    parser.add_argument("name", nargs="?")
    parser.add_argument("--target", choices=["windows", "ubuntu", "wsl"])
    parser.add_argument("--distro")
    parser.add_argument("--yes", action="store_true")
    try:
        opts = parser.parse_args(args)
    except SystemExit as exc:
        return exc.code
    if bool(opts.name) != (opts.action in ("apply", "preview")):
        raise ValueError("Uso: tl theme list | preview NOME | apply NOME | restore")
    home = Path.home()
    system = detect()
    distro = opts.distro
    hybrid = system.scenario == "windows" and opts.target == "wsl"
    if hybrid != bool(distro) or (opts.target and not hybrid and opts.target != system.scenario):
        raise ValueError("Confira o destino. No Windows híbrido use --target wsl --distro NOME.")
    if not system.supported:
        raise ValueError("Sistema ou arquitetura sem suporte.")
    state = themes._state(home, themes.state_path(distro))
    current = state["theme"] if state else None
    tty = sys.stdin.isatty() and sys.stdout.isatty()
    if opts.action == "list" or (not opts.action and not tty):
        screen.field("Atual", current["name"] if current else "Aparência original")
        for key, theme in themes.catalog().items():
            screen.field(key, theme["name"])
        return 0
    if opts.yes and (not opts.action or (system.scenario == "windows" and not opts.target)):
        raise ValueError("Automação requer ação e destino explícito no Windows.")
    token = uuid4().hex
    payload = {"token": token}
    remote = None
    if opts.action == "restore":
        plan = themes.revert(home, distro=distro, token=token)
        if distro:
            payload["restore"] = state["backup"]
            remote = theme_bridge.request(distro, payload)
    else:
        fonts = themes.installed_fonts(home, system.scenario)
        if opts.action:
            theme = themes.palette(opts.name, font=next(iter(fonts), None))
        else:
            theme = (ui.panel.get().theme if ui.panel.get() else pick(screen, current, fonts, panel=panel))
            if not theme:
                return 0
        describe(theme, screen)
        plan = themes.prepare(home, system.scenario, theme, distro=distro, token=token, linked=hybrid)
        if distro:
            payload.update(name=theme["id"], options=themes.options(theme), force=bool(plan.changed))
            remote = theme_bridge.request(distro, payload)
            if remote["paths"] and not plan.changed:
                plan = themes.prepare(home, "windows", theme, distro=distro, token=token,
                                      linked=True, force=True)
    local = theme_bridge.summary(plan)
    label = "Windows Terminal" if distro else {
        "ubuntu": "Ubuntu", "windows": "Windows", "wsl": "Ubuntu · WSL2"
    }[system.scenario]
    _review(local, label, screen)
    groups = [(label, local)]
    if remote:
        _review(remote, distro, screen)
        groups.append((distro, remote))
    if not plan.changed:
        screen.note("Nenhuma alteração prevista.")
        return 0
    if opts.action == "preview":
        return 0
    for target, group in groups:
        for path in group["conflicts"]:
            if opts.yes or not tty:
                raise ValueError("Conflitos exigem confirmação individual no terminal.")
            if not _confirm(f"Autorizar alteração de {path} em {target}?"):
                return 1
    if not opts.yes:
        if not tty:
            raise ValueError("Use --yes para confirmar em automação.")
        if not _confirm("Restaurar aparência?" if opts.action == "restore" else "Aplicar o tema?"):
            return 1
    backup = theme_bridge.commit_pair(plan, local["conflicts"], distro, payload, remote)
    screen.field("Backup", backup)
    screen.note("Aparência atualizada. Reabra os aplicativos afetados.")
    return 0
