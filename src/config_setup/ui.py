"""Apresentação do terminal, sem dependências de instalação ou inventário."""

import os
import re
import shutil
import sys
import textwrap
import unicodedata
from contextvars import ContextVar
from difflib import get_close_matches
from pathlib import Path

from . import system, themes

TITLES = {
    "detect": "Ambiente",
    "scan": "Inventário",
    "doctor": "Diagnóstico",
    "plan": "Prévia das alterações",
    "install": "Instalação",
    "restore": "Restauração",
}
CAPTIONS = {
    "welcome": ("Ambiente de desenvolvimento", "Escolha os módulos para configurar."),
    "peek": ("Aplicando alterações", "Acompanhe a execução abaixo."),
    "success": ("Alterações aplicadas", "Alterações aplicadas com sucesso."),
    "surprise": ("Algo deu errado", "Confira a mensagem abaixo."),
    "sleep": ("Operação cancelada", "Operação interrompida."),
    "demo": ("Conheça o Tothless", "Tothless e Snow"),
}
COMMANDS = {
    "update": "Atualizar, consultar (--check) ou reverter (--rollback)",
    "changelog": "Novidades da versão instalada",
    "startup": "Boas-vindas (animated, compact, static, off, demo)",
    "prompt": "Starship (on, restore)",
    "appearance": "Mesmo seletor de tl theme",
    "setup": "Selecionar módulos do ambiente",
    "theme": "Aparência — list, preview, apply, restore",
    "projects": "Projetos — add, search, favorite, remove",
    "open NOME": "Abrir projeto no Neovim",
    "detect": "Identificar sistema e arquitetura",
    "scan": "Listar ferramentas, versões e caminhos",
    "doctor": "Verificar os requisitos do perfil",
    "plan": "Revisar as mudanças sem aplicá-las",
    "install": "Aplicar o plano após confirmação",
    "restore ID": "Recuperar arquivos de um backup",
    "mascot": "Ver as animações do Tothless",
}
OPTIONS = {
    "--target": "Destino: windows, ubuntu ou wsl",
    "--distro": "Distribuição para o destino WSL",
    "--profile": "Perfil de configuração (default)",
    "--local": "Arquivo YAML com ajustes locais",
    "--module": "Módulo desejado. Pode ser repetido",
    "--skills": "Incluir Superpowers e ECC",
    "--rules": "Incluir regras globais do Codex",
    "--abnt2": "Preparar o teclado ABNT2 no WSLg",
    "--elevate": "Autorizar operações com elevação",
    "--yes": "Confirmar em automação, exceto conflitos",
    "--no-color": "Desativar cores e mascote",
    "--version": "Mostrar versão",
    "--help": "Mostrar esta ajuda",
}


def colors_enabled(disabled=False):
    if disabled or not sys.stdout.isatty() or "NO_COLOR" in os.environ:
        return False
    try:
        "✓─".encode(sys.stdout.encoding or "ascii")
    except (LookupError, UnicodeEncodeError):
        return False
    return os.getenv("TERM") != "dumb"


panel = ContextVar("panel", default=None)
TABS = ("Início", "Aparência", "Ambiente", "Terminal", "Atualização")
ANSI = re.compile(r"\033\[[0-9;]*m")
USAGE = {
    "theme": "list | preview NOME | apply NOME | restore [--target DESTINO] [--distro NOME] [--yes]",
    "startup": "animated | compact | static | off | demo [--preview | --yes]",
    "prompt": "on | restore [--preview | --yes]",
    "projects": "add PASTA [NOME] | search TEXTO | favorite NOME | remove NOME",
    "open": "NOME",
    "update": "[--check | --rollback] [--all] [--distro NOME] [--offline] [--dist PASTA] [--repo DONO/REPO] [--save-source]",
}


def suggest(value, names):
    matches = get_close_matches(value, names, n=1)
    return f" Você quis dizer {matches[0]}?" if matches else ""


def environment():
    return {"wsl": "Ubuntu · WSL2", "windows": "Windows", "ubuntu": "Ubuntu"}.get(
        system.detect().scenario, "Sistema sem suporte"
    )


def layout(cols, rows):
    if cols < 60 or rows < 20:
        return "small"
    return "wide" if cols >= 105 and rows >= 24 else "compact"


def width(text):
    return sum(
        0 if unicodedata.combining(ch) else 2 if unicodedata.east_asian_width(ch) in "WF" else 1
        for ch in ANSI.sub("", text)
    )


def fit(text, size):
    if size < 1:
        return ""
    used = width(text)
    if used <= size:
        return text + " " * (size - used)
    out = ""
    for char in ANSI.sub("", text):
        if width(out + char) >= size:
            break
        out += char
    return out + "…" + " " * (size - width(out) - 1)


def table(values, widths):
    return " ".join(fit(text, size) for text, size in zip(values, widths, strict=True))


def rgb(value):
    return ";".join(map(str, bytes.fromhex(value[1:])))


def tokens(theme):
    def mix(a, b, t):
        colors = zip(bytes.fromhex(theme[a][1:]), bytes.fromhex(theme[b][1:]))
        return "#" + bytes(round(x * (1 - t) + y * t) for x, y in colors).hex()

    light = theme["light"]
    return dict(
        theme,
        border=mix("muted", "background", 0.54 if light else 0.56),
        border_focus=mix("accent", "background", 0.34 if light else 0.42),
        select=mix("surface", "accent", 0.16 if light else 0.20),
        pill=mix("surface", "background", 0.35),
        subtle=mix("surface", "background", 0.65),
    )


def confirm(message):
    if panel.get():
        return panel.get().question(message) == "s"
    if not sys.stdin.isatty():
        return input(message + " [s/N] ").strip().casefold() in ("s", "sim")
    from .dashboard import read_key

    print(message, " S Autorizar · N Cancelar · Esc Voltar", flush=True)
    return read_key().lower() == "s"


def choose(title, options):
    if panel.get():
        return panel.get().question(title, options)
    from .dashboard import read_key

    pos = 0
    while True:
        print(
            title,
            "  ".join(
                ("▸ " if i == pos else "") + str(i + 1) + " " + label
                for i, label in enumerate(options)
            ),
            flush=True,
        )
        key = read_key()
        if key == "esc":
            return ""
        if key == "enter":
            return str(pos + 1)
        if key in ("up", "down"):
            pos = (pos + (1 if key == "down" else -1)) % len(options)
        elif key in "123456789" and key and int(key) <= len(options):
            return key


class Screen:
    def __init__(self, styled, width=None, theme=None):
        self.styled = styled
        self.width = max(16, min(width or shutil.get_terminal_size().columns, 100) - 1)
        if not theme and styled:
            try:
                theme = themes.active(Path.home())
            except (ValueError, OSError):
                pass
        light = os.getenv("COLORFGBG", "").split(";")[-1] in {"7", "15"}
        self.theme = theme or themes.palette("minimalista-claro" if light else "mata-noturna")
        self.colors = tokens(self.theme)
        self.green = self.colors["accent"]
        self.accent = "1;38;2;" + rgb(self.green)

    def ink(self, text, token="text", bg=None, bold=False):
        code = ("1;" if bold else "") + "38;2;" + rgb(self.colors[token])
        if bg:
            code += ";48;2;" + rgb(self.colors[bg])
        return self.paint(text, code)

    def rule(self, size, label="", token="border"):
        if size < 1:
            return ""
        if not label:
            return self.ink("─" * size, token)
        tag = fit(label, max(1, size - 4)).rstrip()
        fill = max(0, size - width(tag) - 3)
        return self.ink("─ ", token) + self.ink(tag, "muted") + self.ink(" " + "─" * fill, token)

    def card(self, title, rows, size, focus=False, *, meta="", pad=1):
        inner = max(0, size - 2)
        edge = "border_focus" if focus else "border"
        title_token = "accent" if focus else "text"

        if not title:
            top = self.ink("╭" + "─" * inner + "╮", edge)
        else:
            meta_text = f" {meta} " if meta and inner >= width(title) + width(meta) + 7 else ""
            room = max(0, inner - 3 - width(meta_text))
            label = fit(title, room).rstrip() if room else ""
            if label:
                head = "─ " + label + " "
                dash_count = max(0, inner - width(head) - width(meta_text) - (1 if meta_text else 0))
                top = (
                    self.ink("╭─ ", edge)
                    + self.ink(label, title_token, bold=focus)
                    + self.ink(" " + "─" * dash_count, edge)
                    + (self.ink(meta_text, "muted") + self.ink("─", edge) if meta_text else "")
                    + self.ink("╮", edge)
                )
            else:
                top = self.ink("╭" + "─" * inner + "╮", edge)

        bar = self.ink("│", edge)
        margin = " " * pad if inner >= 2 * pad + 1 else ""
        content_w = max(0, inner - 2 * len(margin))
        result = [top]
        for row in rows:
            body = margin + fit(row, content_w) + margin
            result.append(bar + body + bar)
        result.append(self.ink("╰" + "─" * inner + "╯", edge))
        return result

    def tabs_bar(self, active, size):
        full = [
            f" {i + 1} {label} " if i == active else f"{i + 1} {label}"
            for i, label in enumerate(TABS)
        ]
        compact_mode = sum(map(width, full)) + 2 * (len(full) - 1) > size
        parts = []
        for i, label in enumerate(TABS):
            if i == active:
                parts.append(self.ink(f" {i + 1} {label} ", "accent", "select", True))
            elif compact_mode:
                parts.append(self.ink(str(i + 1), "muted"))
            else:
                parts.append(self.ink(f"{i + 1} ", "border") + self.ink(label, "muted"))
        rendered = "  ".join(parts)
        return rendered if width(rendered) <= size else fit(rendered, size)

    def keys_bar(self, keys, size):
        items = list(keys)
        sep_plain = "  ·  "
        sep_w = width(sep_plain)
        while len(items) > 1 and (
            sum(width(k) + width(v) + 1 for k, v in items) + sep_w * (len(items) - 1) > size
        ):
            items.pop(-2)
        sep = self.ink(sep_plain, "border")
        body = sep.join(
            self.ink(k, "accent", bold=True) + " " + self.ink(v, "muted") for k, v in items
        )
        return fit(body, size)

    def error(self, message, usage=False):
        self.row(
            "Uso" if usage else "Erro",
            message,
            4,
            "1;38;2;" + rgb(self.colors["warning" if usage else "error"]),
        )

    def __call__(self, text):
        print(("  " if self.styled else "") + text)

    def paint(self, text, code=None):
        if code == "2":
            code = "38;2;" + rgb(self.colors["muted"])
        return f"\033[{code or self.accent}m{text}\033[0m" if self.styled else text

    def heading(self, title, version):
        if not self.styled:
            print(f"Tothless {version}   {title}")
            return
        print()
        left = (
            self.ink("◆ ", "accent", bold=True)
            + self.ink("Tothless", "text", bold=True)
            + self.ink("  ·  ", "border")
            + self.ink(title, "text")
        )
        right = self.ink("v" + version, "muted")
        gap = max(2, self.width - 2 - width(left) - width(right))
        print("  " + left + " " * gap + right)
        print("  " + self.rule(self.width - 2))

    def row(self, label, value, size=12, code=None):
        indent = size + 4
        stacked = self.width < indent + 19 or len(label) > size
        if stacked:
            for part in textwrap.wrap(label, self.width - 2):
                print("  " + self.paint(part, code))
            indent = 4
        lines = textwrap.wrap(
            str(value),
            self.width - indent,
            break_on_hyphens=False,
            break_long_words=size != 4,
            replace_whitespace=False,
        ) or [""]
        for i, line in enumerate(lines):
            prefix = " " * indent
            if not stacked and not i:
                prefix = "  " + self.paint(label.ljust(size), code) + "  "
            print(prefix + line)

    def field(self, label, value, *, code="2"):
        if self.styled:
            self.row(label, value, 12, code)
        else:
            print(f"{label}: {value}")

    def section(self, title):
        if self.styled:
            print("\n  " + self.ink(title, "accent", bold=True))

    def note(self, text):
        if not self.styled:
            print(text)
            return
        print()
        self.row("✓", text, 1)

    def inventory(self, available):
        if not self.styled:
            for name, value in available.items():
                self.field(name, value)
            return
        self.section(f"Ferramentas encontradas ({len(available)})")
        home = os.path.expanduser("~") + os.sep
        if self.width >= 65:
            print(self.ink(f"  {'Comando':<19}  {'Versão':<10}  Caminho", "muted"))
            print("  " + self.rule(self.width - 2))
        for name, value in available.items():
            match = re.fullmatch(r"(.+) \(([\d.]+)\)", value)
            path, version = match.groups() if match else (value, "—")
            if path.startswith(home):
                path = "~" + os.sep + path[len(home) :]
            if self.width >= 65:
                indent = 35
                ver_col = self.ink(f"{version:<10}", "muted" if version == "—" else "text")
                prefix = f"  {self.ink(name.ljust(19), 'accent', bold=True)}  {ver_col}  "
                for line in textwrap.wrap(path, self.width - indent, break_on_hyphens=False):
                    print(prefix + self.ink(line, "muted"))
                    prefix = " " * indent
            else:
                self.row(f"{name}  {version}", path, 19)

    def help(self, version, command=None):
        self.heading("Ajuda", version)
        if command in USAGE:
            self.row("Uso", "tl " + command + " " + USAGE[command], 4)
            print(("  " if self.styled else "") + COMMANDS.get(command, COMMANDS["open NOME"]))
            return
        print("  " + self.ink("tl [comando] [opções]", "text", bold=True) + self.ink("   ·   ", "border") + self.ink("tl <comando> --help", "muted"))
        print("  " + self.ink("Sem comando, abre o painel interativo.", "muted"))
        for title, names in (
            ("Dia a dia", "open projects theme appearance startup prompt update"),
            ("Ambiente", "setup detect scan doctor plan install restore"),
            ("Extras", "changelog mascot"),
        ):
            print("\n  " + self.ink(title, "accent", bold=True))
            for name in names.split():
                label = {"open": "open NOME", "restore": "restore ID"}.get(name, name)
                self.row(label, self.ink(COMMANDS[label], "muted") if self.styled else COMMANDS[label])
        print("\n  " + self.ink("Opções", "accent", bold=True))
        self.row("Gerais", "--help  --version  --no-color", 12, "2")
        self.row("Ambiente", "--target  --module  --elevate  --skills", 12, "2")
        if self.styled:
            print()
