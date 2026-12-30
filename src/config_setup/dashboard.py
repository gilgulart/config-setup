"""Início interativo com navegação por teclado em terminais locais."""

import codecs
import getpass
import io
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
from collections import deque
from contextlib import redirect_stderr, redirect_stdout, ExitStack
from functools import lru_cache
from pathlib import Path

from . import cat_art, player, poses, projects, stage, system, themes, ui

_pending = deque()


def read_key(timeout=None) -> str:
    """Lê um atalho e devolve o terminal ao modo original antes de despachar."""
    if not sys.stdin.isatty():
        char = sys.stdin.read(1) or "q"
    elif os.name == "nt":
        import msvcrt

        if timeout is not None:
            deadline = time.monotonic() + timeout
            while not msvcrt.kbhit():
                if time.monotonic() >= deadline:
                    return ""
                time.sleep(0.02)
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
            if not _pending and timeout is not None and not select.select([fd], [], [], timeout)[0]:
                return ""
            data = _pending.popleft() if _pending else os.read(fd, 1)
            if not data:
                raise EOFError
            decoder = codecs.getincrementaldecoder(sys.stdin.encoding or "utf8")("replace")
            char = decoder.decode(data)
            while not char:
                part = os.read(fd, 1)
                char = decoder.decode(part, final=not part)
            if char == "\x1b" and select.select([fd], [], [], 0.06)[0]:
                prefix = os.read(fd, 1)
                if prefix not in (b"[", b"O"):
                    if prefix:
                        _pending.append(prefix)
                    return "esc"
                while select.select([fd], [], [], 0.06)[0]:
                    end = os.read(fd, 1)
                    if b"@" <= end <= b"~":
                        return {b"A": "up", b"B": "down", b"C": "right", b"D": "left"}.get(end, "")
                return ""
        finally:
            termios.tcsetattr(fd, termios.TCSANOW, original)
    if char == "\x03":
        raise KeyboardInterrupt
    return {"\r": "enter", "\n": "enter", "\x1b": "esc"}.get(char, char)


@lru_cache(maxsize=1)
def username():
    try:
        name = subprocess.run(
            ["git", "config", "user.name"], capture_output=True, timeout=1, text=True, check=True
        ).stdout.strip()
        if name and name.isprintable():
            return name.split()[0].capitalize()
    except (OSError, UnicodeError, subprocess.SubprocessError):
        pass
    return getpass.getuser().capitalize()


def language(path):
    for marker, label in (
        ("pyproject.toml", "Python"),
        ("requirements.txt", "Python"),
        ("tsconfig.json", "TypeScript"),
        ("package.json", "JavaScript"),
        ("Cargo.toml", "Rust"),
        ("go.mod", "Go"),
        ("init.lua", "Lua"),
        ("pom.xml", "Java"),
        ("build.gradle.kts", "Kotlin"),
    ):
        if (Path(path) / marker).is_file():
            return label
    return "—"


MODULES = ("git", "shell", "node", "neovim", "herdr", "codex")
MODES = (
    ("startup", "animated"),
    ("startup", "compact"),
    ("startup", "static"),
    ("startup", "off"),
    ("prompt", "on"),
    ("prompt", "restore"),
)
STARTUP_DESC = {
    "animated": "Animação horizontal na abertura",
    "compact": "Assinatura enxuta de 3 linhas",
    "static": "Mascotes estáticos na abertura",
    "off": "Sem mensagem de abertura",
}
PROMPT_DESC = {
    "on": "Diretório, Git e linguagem",
    "restore": "Voltar ao prompt original",
}


class Transcript(io.StringIO):
    """Preserva confirmações interativas enquanto o painel organiza a saída."""

    encoding = "utf-8"

    def isatty(self):
        return True


def _short_path(path: str) -> str:
    home = str(Path.home()) + os.sep
    return ("~" + os.sep + path[len(home) :]) if path.startswith(home) else path


class Panel:
    def __init__(self, screen, dispatch):
        from .cli import VERSION

        self.version = VERSION
        self.screen, self.dispatch = screen, dispatch
        self.output = sys.stdout
        self.previous = {}
        self.geometry = None
        self.canvas = None
        self.tab = self.focus = 0
        self.edit = self.query = self.folder = self.status = ""
        self.modules = set()
        self.theme = screen.theme.copy()
        self.fonts = [None]
        self.saved = active_theme()
        if self.saved and not screen.styled:
            self.theme = themes.active(Path.home()) or self.theme
        self.target = system.detect().scenario
        self.active = self.startup()
        self.reaction = None
        self.cancelled = False
        self.refresh()

    def refresh(self):
        from .updates import notice

        self.notice = notice(self.version)
        self.items = sorted(
            projects.search(projects.load(), self.query), key=lambda p: not p.favorite
        )
        self.focus = min(self.focus, max(0, len(self.items) - 1))
        self.details = {}

    def resize(self):
        cols, rows = shutil.get_terminal_size()
        self.w = max(12, cols - 1)
        self.h = max(6, rows - 1)
        self.layout = ui.layout(cols, rows)
        self.pad = 1 if self.screen.styled and self.w >= 64 else 0
        self.inner_w = max(12, self.w - 2 * self.pad)
        self.side = self.screen.styled and self.layout == "wide"
        self.side_w = 36
        self.gap = 2
        self.main = self.inner_w - (self.side_w + self.gap if self.side else 0)
        # 2 linhas de cabeçalho + 2 linhas de rodapé (ou 1+1 em janelas muito baixas)
        self.top_h = 2 if self.h >= 12 else 1
        self.bot_h = 2 if self.h >= 10 else 1
        self.body_h = max(4, self.h - self.top_h - self.bot_h)

    def switch(self, tab):
        self.tab, self.focus, self.edit, self.status = tab, 0, "", ""
        if tab == 1:
            self.fonts = [None, *themes.installed_fonts(Path.home(), self.target)]
            if self.theme["font"] not in self.fonts:
                self.theme["font"] = None
        if tab == 3:
            self.active = self.startup()
        if tab == 4:
            from . import updates

            try:
                self.source = updates.setting(updates.CONFIG)
                self.cache = updates.setting(updates.CACHE)
            except (OSError, ValueError) as exc:
                self.source, self.cache, self.status = {}, {}, str(exc)

    def startup(self):
        from . import adapters, terminal

        try:
            windows = self.target == "windows"
            paths = (
                adapters.powershell_profiles(Path.home(), installed=False)
                if windows
                else [".bashrc"]
            )
            for path in paths:
                data = adapters._read(Path.home(), path) or b""
                for mode in terminal.MODES["startup"]:
                    hook = terminal.POWERSHELL if windows else terminal.BASH
                    if hook.replace(b"MODE", mode.encode()) in data.replace(b"\r\n", b"\n"):
                        return mode
        except (OSError, ValueError):
            return ""
        return "off"

    def row(self, label, selected, size):
        marker = ("▸ " if self.screen.styled else "> ") if selected else "  "
        if not self.screen.styled:
            return ui.fit(marker + label, size)
        if selected:
            return self.screen.ink(marker, "accent", "select", True) + self.screen.ink(
                ui.fit(label, max(0, size - 2)), "text", "select", True
            )
        return "  " + ui.fit(label, max(0, size - 2))

    def _pad_card(self, rows, target_inner):
        if len(rows) < target_inner:
            rows.extend([""] * (target_inner - len(rows)))
        return rows[:target_inner]

    def home(self):
        s = self.screen
        size = max(8, self.main - 4)
        inner_h = max(3, self.body_h - 2)
        overhead = 2 if size >= 52 and self.items else 0
        if self.edit == "n":
            overhead += 3
        if self.edit == "/" or self.query:
            overhead += 2
        if self.notice:
            overhead += 2
        count = max(1, min(10, inner_h - overhead))
        start = self.focus // count * count
        end = min(start + count, len(self.items))
        meta = f"{start + 1}–{end} de {len(self.items)}" if self.items else ""
        rows = []

        if self.edit == "n":
            valid = False
            try:
                valid = Path(self.folder or ".").expanduser().is_dir()
            except (RuntimeError, OSError):
                pass
            val = (self.folder or ".")[-max(1, size - 12) :]
            rows.append(
                s.ink("Pasta  ", "accent", bold=True) + s.ink(val + "▏", "text")
                if s.styled
                else "Pasta   " + val + "▏"
            )
            status_msg = "Pasta existente" if valid else "Pasta indisponível"
            rows.append(
                s.ink("       " + status_msg, "accent" if valid else "warning")
                if s.styled
                else status_msg
            )
            rows.append(s.rule(size) if s.styled else "")

        if self.edit == "/" or self.query:
            val = self.query[-max(1, size - 12) :]
            rows.append(
                s.ink("Busca  ", "accent", bold=True) + s.ink(val + "▏", "text")
                if s.styled
                else "Busca   " + val + "▏"
            )
            rows.append(s.rule(size) if s.styled else "")

        if not self.items:
            if self.query:
                rows.append(s.ink("  Nenhum resultado para esta busca.", "muted"))
            else:
                rows += [
                    "",
                    s.ink("  Nenhum projeto cadastrado ainda.", "text", bold=True),
                    "",
                    "  " + s.ink("Enter", "accent", bold=True) + s.ink("  Cadastrar diretório atual", "muted"),
                    "  " + s.ink("N    ", "accent", bold=True) + s.ink("  Escolher outra pasta", "muted"),
                    "  " + s.ink("tl projects add ~/dev/meu-projeto", "muted"),
                ]

        wide = size >= 52
        page = self.items[start:end]
        n = min(max(14, size // 3), max([14] + [ui.width(p.name) for p in page]))
        path_w = max(8, size - n - 29)

        def columns(name, lang, ref, path):
            if not wide:
                return name
            return ui.table([name, lang, ref, path], [n, 11, 11, path_w])

        if wide and self.items:
            rows.append(s.ink("    " + columns("Projeto", "Linguagem", "Branch", "Caminho"), "muted"))
            rows.append(s.rule(size) if s.styled else "-" * size)

        for i, item in enumerate(page, start):
            if item.path not in self.details:
                self.details[item.path] = language(item.path), projects.branch(item.path) or "—"
            lang, ref = self.details[item.path]
            path = _short_path(item.path)
            sel = i == self.focus
            if not s.styled:
                star = "* " if item.favorite else ""
                rows.append(self.row(star + columns(item.name, lang, ref, path), sel, size))
                continue

            bg = "select" if sel else None
            marker = s.ink("▸ " if sel else "  ", "accent", bg, True)
            star = s.ink("★ " if item.favorite else "  ", "warning" if item.favorite else "muted", bg)
            if self.query:
                raw_text = ui.fit(columns(item.name, lang, ref, path), max(0, size - 4))
                highlighted = re.sub(
                    re.escape(self.query),
                    lambda m: s.ink(m[0], "accent", "select", True),
                    raw_text,
                    flags=re.IGNORECASE,
                )
                rows.append(marker + star + highlighted)
            elif wide:
                rows.append(
                    marker
                    + star
                    + s.ink(ui.fit(item.name, n) + " ", "text", bg, sel)
                    + s.ink(ui.fit(lang, 11) + " ", "info" if lang != "—" else "muted", bg)
                    + s.ink(ui.fit(ref, 11) + " ", "git" if ref != "—" else "muted", bg)
                    + s.ink(ui.fit(path, path_w), "muted", bg)
                )
            else:
                rows.append(marker + star + s.ink(ui.fit(item.name, max(0, size - 4)), "text", bg, sel))

        if not wide and self.items:
            rows.append("")
            rows.append(s.ink("  " + _short_path(self.items[self.focus].path), "muted"))

        if self.notice:
            pad_lines = max(0, inner_h - len(rows) - 2)
            rows.extend([""] * pad_lines)
            rows.append(s.rule(size) if s.styled else "")
            rows.append(
                s.ink("  ● ", "warning", bold=True) + s.ink(self.notice, "text")
                if s.styled
                else self.notice
            )

        return s.card("Projetos", self._pad_card(rows, inner_h), self.main, True, meta=meta)

    def appearance(self):
        from .appearance import _choices

        w = self.main
        s = self.screen
        split = w >= 72
        a = min(38, w // 2) if split else w
        b = w - a - 1 if split else w

        palette_rows = []
        for key, choice in themes.catalog().items():
            sel = key == self.theme["id"]
            is_saved = self.saved == key
            if s.styled:
                bg = "select" if sel else None
                bg_code = ";48;2;" + ui.rgb(s.colors[bg]) if bg else ""
                marker = s.ink("▸ " if sel else "  ", "accent", bg, True)
                spacer = s.ink(" ", "text", bg) if bg else " "
                dots = spacer.join(
                    s.paint("●", "38;2;" + ui.rgb(choice[k]) + bg_code)
                    for k in ("accent", "info", "git", "warning")
                )
                badge = " ✓" if is_saved else ""
                name_w = max(8, a - 14)
                label = ui.fit(choice["name"] + badge, name_w)
                palette_rows.append(
                    marker
                    + s.ink(label, "accent" if (sel and is_saved) else "text", bg, sel)
                    + spacer
                    + dots
                )
            else:
                name = choice["name"] + (" ✓ ativo" if is_saved else "")
                palette_rows.append(self.row(name, sel, a - 4))

        fields = []
        for i, (label, value) in enumerate(_choices(self.theme)[1:], 1):
            sel = i == self.focus
            if s.styled:
                bg = "select" if sel else None
                marker = s.ink("▸ " if sel else "  ", "accent", bg, True)
                lbl = s.ink(f"{label:<10} ", "muted", bg)
                val_w = max(6, b - 17)
                if i == 3:
                    blocks = self.theme["opacity"] // 10
                    bar = s.ink("━" * blocks, "accent", bg) + s.ink("─" * (10 - blocks), "border", bg)
                    val = bar + s.ink(ui.fit(" " + value, max(0, val_w - 10)), "text", bg, sel)
                elif i > 3:
                    active = value == "Sim"
                    dot = s.ink("● ", "accent" if active else "border", bg)
                    txt = s.ink(
                        ui.fit("Ativo" if active else "Inativo", max(0, val_w - 2)),
                        "text" if active else "muted",
                        bg,
                        sel,
                    )
                    val = dot + txt
                else:
                    val = s.ink(ui.fit(value, val_w), "text", bg, sel)
                fields.append(marker + lbl + val)
            else:
                if i == 3:
                    blocks = self.theme["opacity"] // 10
                    value = "━" * blocks + "─" * (10 - blocks) + " " + value
                if i > 3:
                    value = "● Ativo" if value == "Sim" else "○ Inativo"
                fields.append(self.row(f"{label:<10} {value}", sel, b - 4))

        left = s.card("Paleta", palette_rows, a, self.focus == 0)
        right = s.card("Tipografia e janela", fields, b, self.focus != 0)
        rows = [x + " " + y for x, y in zip(left, right)] if split else left + right

        room = self.body_h - len(rows) - 3
        if room < 3:
            if self.layout == "small":
                return left if self.focus == 0 else right
            return rows

        preview = ui.Screen(s.styled, theme=self.theme)
        inner_w = max(10, w - 4)
        p_bg = "background"
        prompt_lines = [
            preview.ink("  ~/dev", "info", p_bg)
            + preview.ink("  main", "git", p_bg)
            + preview.ink("  › ", "accent", p_bg, True)
            + preview.ink("git status", "text", p_bg),
            preview.ink("  On branch main", "muted", p_bg),
            preview.ink("  +  src/app.py", "accent", p_bg),
            preview.ink("  -  src/old.py", "error", p_bg),
        ]
        show_cats = s.styled and self.layout != "small" and inner_w >= 58 and room >= 7
        preview_h = max(4, room)
        if show_cats:
            cats = cat_art.render_portrait(
                self.theme, compact=True, cols=24, bg=self.theme["background"]
            )
            left_w = inner_w - 28
            lines = []
            top_pad = max(0, (preview_h - len(prompt_lines)) // 2)
            cat_pad = max(0, (preview_h - len(cats)) // 2)
            for idx in range(preview_h):
                p_idx = idx - top_pad
                c_idx = idx - cat_pad
                left_txt = prompt_lines[p_idx] if 0 <= p_idx < len(prompt_lines) else ""
                pad_l = max(0, left_w - ui.width(left_txt))
                left_cell = left_txt + preview.ink(" " * pad_l, "text", p_bg)
                cat_cell = (
                    cats[c_idx]
                    if 0 <= c_idx < len(cats)
                    else preview.ink(" " * 24, "text", p_bg)
                )
                lines.append(
                    left_cell
                    + preview.ink("  ", "text", p_bg)
                    + cat_cell
                    + preview.ink("  ", "text", p_bg)
                )
        else:
            lines = []
            top_pad = max(0, (preview_h - len(prompt_lines)) // 2)
            for idx in range(preview_h):
                p_idx = idx - top_pad
                line = prompt_lines[p_idx] if 0 <= p_idx < len(prompt_lines) else ""
                pad_r = max(0, inner_w - ui.width(line))
                lines.append(line + preview.ink(" " * pad_r, "text", p_bg))

        gap_row = [""] if len(rows) + len(lines) + 3 <= self.body_h else []
        return rows + gap_row + s.card("Prévia ao vivo", lines, w, meta=self.theme["name"])

    def content(self):
        if not self.tab:
            return self.home()
        if self.tab == 1:
            return self.appearance()

        s = self.screen
        size = max(8, self.main - 4)
        inner_h = max(3, self.body_h - 2)

        if self.tab == 2:
            tools = (
                "git",
                "pwsh" if self.target == "windows" else "bash",
                "node",
                "nvim",
                "herdr-app",
                "codex",
            )
            found = [shutil.which(tool) for tool in tools]
            installed = sum(bool(p) for p in found)
            rows = []
            if s.styled and size >= 40:
                rows.append(s.ink(f"    {'Módulo':<11} {'Estado':<11} Caminho", "muted"))
                rows.append(s.rule(size))
            for i, (mod, path) in enumerate(zip(MODULES, found)):
                sel = i == self.focus
                marked = mod in self.modules
                if s.styled:
                    bg = "select" if sel else None
                    marker = s.ink("▸ " if sel else "  ", "accent", bg, True)
                    box = s.ink("● " if marked else "○ ", "accent" if marked else "border", bg)
                    name = s.ink(f"{mod:<10} ", "text", bg, sel)
                    st = s.ink(
                        f"{'✓ pronto' if path else '· ausente':<11} ",
                        "accent" if path else "muted",
                        bg,
                    )
                    loc = s.ink(
                        ui.fit(_short_path(path) if path else "Não encontrado no PATH", max(0, size - 27)),
                        "muted",
                        bg,
                    )
                    rows.append(marker + box + name + st + loc)
                else:
                    label = ("● " if marked else "○ ") + f"{mod:<10} " + (path or "Não encontrado no PATH")
                    rows.append(self.row(label, sel, size))
            return s.card(
                "Ambiente",
                self._pad_card(rows, inner_h),
                self.main,
                True,
                meta=f"{installed}/{len(MODULES)} instalados",
            )

        if self.tab == 3:
            rows = []
            if s.styled:
                rows.append(s.rule(size, "Boas-vindas · tl startup"))
            for i, (kind, mode) in enumerate(MODES):
                if i == 4:
                    rows.append("")
                    if s.styled:
                        rows.append(s.rule(size, "Prompt · Starship"))
                sel = i == self.focus
                if kind == "startup":
                    active = mode == self.active
                    if s.styled:
                        bg = "select" if sel else None
                        marker = s.ink("▸ " if sel else "  ", "accent", bg, True)
                        name = s.ink(f"{mode:<11}", "accent" if active else "text", bg, sel or active)
                        desc = STARTUP_DESC[mode]
                        badge = "  ✓ ativo" if active else ""
                        rest_w = max(0, size - 13)
                        if ui.width(desc) + ui.width(badge) <= rest_w:
                            pad_mid = " " * max(1, rest_w - ui.width(desc) - ui.width(badge))
                            tail = (
                                s.ink(desc, "muted", bg)
                                + s.ink(pad_mid, "text", bg)
                                + (s.ink(badge, "accent", bg, True) if active else "")
                            )
                        else:
                            tail = s.ink(ui.fit(desc + badge, rest_w), "muted", bg)
                        rows.append(marker + name + tail)
                    else:
                        rows.append(
                            self.row(
                                "Boas-vindas   " + mode + ("   ✓ ativo" if active else ""),
                                sel,
                                size,
                            )
                        )
                else:
                    title = "Ativar Starship" if mode == "on" else "Restaurar"
                    if s.styled:
                        bg = "select" if sel else None
                        marker = s.ink("▸ " if sel else "  ", "accent", bg, True)
                        name = s.ink(f"{title:<17}", "text", bg, sel)
                        tail = s.ink(ui.fit(PROMPT_DESC[mode], max(0, size - 19)), "muted", bg)
                        rows.append(marker + name + tail)
                    else:
                        rows.append(self.row("Prompt        " + title, sel, size))
            return s.card("Terminal", self._pad_card(rows, inner_h), self.main, True)

        from .updates import REPO

        actions = (
            ("C", "Consultar", "Verificar se há nova versão disponível"),
            ("U", "Atualizar", "Baixar e aplicar a versão mais recente"),
            ("R", "Reverter", "Restaurar a versão anterior do backup"),
        )
        rows = []
        for i, (key, title, desc) in enumerate(actions):
            sel = i == self.focus
            if s.styled:
                bg = "select" if sel else None
                marker = s.ink("▸ " if sel else "  ", "accent", bg, True)
                k = s.ink(f"{key}  ", "accent", bg, True)
                t = s.ink(f"{title:<12}", "text", bg, sel)
                d = s.ink(ui.fit(desc, max(0, size - 17)), "muted", bg)
                rows.append(marker + k + t + d)
            else:
                rows.append(self.row(f"{key}  {title}", sel, size))
        rows.append(s.rule(size, "Detalhes") if s.styled else "")
        check_info = (
            str(self.cache.get("date", "—"))
            + ("  ·  " + str(self.cache["version"]) if self.cache.get("version") else "")
        )
        for lbl, val in (
            ("Versão", self.version),
            ("Consulta", check_info),
            ("Origem", str(self.source.get("repo", REPO))),
            ("Pasta", str(self.source.get("dist") or "—")),
        ):
            if s.styled:
                rows.append("  " + s.ink(f"{lbl:<11}", "muted") + s.ink(ui.fit(val, max(0, size - 13)), "text"))
            else:
                rows.append(f"  {lbl:<10}{val}")
        rows.append(s.rule(size, "Novidades") if s.styled else "Novidades")
        notes = (
            Path(__file__)
            .with_name("CHANGELOG.md")
            .read_text("utf8")
            .split("\n## ")[0]
            .splitlines()[1:]
        )
        for item in notes:
            clean = item.lstrip("- ").strip()
            if not clean:
                continue
            if s.styled:
                rows.append("  " + s.ink("· ", "accent") + s.ink(ui.fit(clean, max(0, size - 4)), "muted"))
            else:
                rows.append("  - " + clean)
        return s.card("Atualização", self._pad_card(rows, inner_h), self.main, True, meta="v" + self.version)

    def _top_chrome(self):
        s = self.screen
        env = ui.environment()
        brand = (
            s.ink("◆ ", "accent", bold=True)
            + s.ink("Tothless", "text", bold=True)
            + s.ink(" " + self.version, "muted")
            if s.styled
            else f"Tothless {self.version}"
        )
        env_badge = (
            s.ink("● ", "accent") + s.ink(env, "muted")
            if s.styled
            else env
        )
        brand_w = ui.width(brand)
        env_w = ui.width(env_badge)
        if self.inner_w >= brand_w + env_w + 26:
            tabs_room = self.inner_w - brand_w - env_w - 6
            tabs = s.tabs_bar(self.tab, tabs_room)
            left = brand + "   " + tabs
            gap = max(2, self.inner_w - ui.width(left) - env_w)
            top_row = left + " " * gap + env_badge
        else:
            tabs = s.tabs_bar(self.tab, max(12, self.inner_w - env_w - 2))
            gap = max(1, self.inner_w - ui.width(tabs) - env_w)
            top_row = tabs + " " * gap + env_badge

        lines = [ui.fit(top_row, self.inner_w)]
        if self.top_h >= 2:
            lines.append(s.rule(self.inner_w) if s.styled else "-" * self.inner_w)
        return lines

    def _sidebar(self, scene, ms):
        s = self.screen
        hello = "Boa tarde" if 12 <= time.localtime().tm_hour < 18 else "Olá"
        greeting = " " + s.ink(f"{hello}, {username()}", "text", bold=True)
        portrait_h = 11

        starship = bool(shutil.which("starship"))
        state_rows = [
            s.ink("Tema     ", "muted") + s.ink("● ", "accent") + s.ink(s.theme["name"], "text"),
            s.ink("Editor   ", "muted") + s.ink("Neovim", "text"),
            s.ink("Prompt   ", "muted")
            + (
                s.ink("● ", "accent") + s.ink("Starship", "text")
                if starship
                else s.ink("○ ", "border") + s.ink("—", "muted")
            ),
        ]
        if self.body_h >= 20:
            mode_label = self.active or "off"
            state_rows.append(
                s.ink("Startup  ", "muted")
                + s.ink(
                    "● " if mode_label != "off" else "○ ",
                    "accent" if mode_label != "off" else "border",
                )
                + s.ink(mode_label, "text" if mode_label != "off" else "muted")
            )
        state_card = s.card("Estado", state_rows, self.side_w)
        free = max(0, self.body_h - 1 - portrait_h - len(state_card))
        top_gap = free // 2
        bot_gap = free - top_gap

        if self.geometry != (self.w, self.h, self.side):
            cat_top = self.top_h + 2 + top_gap
            self.canvas = stage.Stage(34, portrait_h, cat_top, 1 + self.pad + 1, stage.cell_size())

        side = [greeting] + [""] * top_gap
        if self.canvas and self.canvas.scale:
            side.extend([""] * portrait_h)
        else:
            art = cat_art.render_portrait(s.theme, scene, cols=34, bg=None)
            side.extend(" " + line for line in art)

        side += [""] * bot_gap + state_card
        return side

    def draw(self, review=None, keys=None):
        self.resize()
        s = self.screen
        chrome_top = self._top_chrome()
        body = review if review is not None else self.content()

        scene, ms = "companions", 0
        if self.side and self.reaction:
            name, start = self.reaction
            elapsed = time.monotonic() - start
            if elapsed >= 2:
                self.reaction = None
            else:
                scene, ms = name, int(elapsed * 2500)

        side = self._sidebar(scene, ms) if self.side else []

        actions = (
            "Enter Abrir|/ Buscar|N Cadastrar|F Favorito",
            "←→ Ajustar|Enter Revisar|R Restaurar",
            "Espaço Marcar|Enter Revisar|D Diagnóstico",
            "Enter Revisar",
            "C Consultar|U Atualizar|R Reverter",
        )
        if keys is None:
            keys = (
                "↑↓ Navegar|"
                + actions[self.tab]
                + ("|Esc Voltar" if self.tab or self.query else "|Q Sair")
            )
            if self.edit:
                keys = "Esc Voltar|Enter " + ("Cadastrar" if self.edit == "n" else "Abrir")
        footer = s.keys_bar([item.split(" ", 1) for item in keys.split("|")], self.inner_w)

        if self.status:
            status_line = (
                s.ink(self.status, "accent" if self.status.startswith("✓") else "info")
                if s.styled
                else self.status
            )
        else:
            status_line = s.rule(self.inner_w) if s.styled else ""

        if not s.styled:
            plain_lines = [*chrome_top, *body[: self.body_h]]
            if self.bot_h >= 2:
                plain_lines.append(status_line)
            plain_lines.append(footer)
            print(
                "\n".join(ui.fit(line, self.w).rstrip() for line in plain_lines),
                file=self.output,
                flush=True,
            )
            return

        # A arte lateral e o conteúdo principal ocupam regiões independentes para atualização parcial.
        margin = " " * self.pad
        frame = {}
        for idx, line in enumerate(chrome_top):
            frame[idx + 1, 1] = margin + ui.fit(line, self.inner_w) + margin

        left_col = 1 + self.pad
        main_col = left_col + (self.side_w + self.gap if self.side else 0)
        for idx in range(self.body_h):
            r = self.top_h + 1 + idx
            if self.side:
                frame[r, 1] = margin + ui.fit(side[idx] if idx < len(side) else "", self.side_w) + " " * self.gap
                frame[r, main_col] = ui.fit(body[idx] if idx < len(body) else "", self.main) + margin
            else:
                frame[r, 1] = margin + ui.fit(body[idx] if idx < len(body) else "", self.inner_w) + margin

        if self.bot_h >= 2:
            frame[self.h - 1, 1] = margin + ui.fit(status_line, self.inner_w) + margin
        frame[self.h, 1] = margin + ui.fit(footer, self.inner_w) + margin

        geometry = self.w, self.h, self.side
        if self.geometry != geometry:
            full_rows = []
            for row in range(1, self.h + 1):
                line = frame.get((row, 1), "")
                if self.side and (row, main_col) in frame:
                    line += frame[row, main_col]
                full_rows.append(line + "\033[K")
            output = ("\033[H\033[2J" if self.geometry is None else "\033[H") + "\n".join(full_rows)
            self.geometry = geometry
        else:
            output = "".join(
                f"\033[{row};{col}H{text}"
                for (row, col), text in frame.items()
                if self.previous.get((row, col)) != text
            )
        if self.side and self.canvas and self.canvas.scale:
            output += self.canvas.paint(poses.frame(scene, ms, short=False), s.theme)
        self.previous = frame
        if output:
            print(output, end="", file=self.output, flush=True)

    def react(self, scene):
        if self.side and os.getenv("TOTHLESS_MOTION") != "off":
            self.reaction = scene, time.monotonic()

    def wait_key(self):
        size = shutil.get_terminal_size()
        while True:
            key = read_key(0.06 if self.reaction else 0.4)
            if key or size != shutil.get_terminal_size():
                self.reaction = None
                return key
            if self.reaction:
                return ""

    def question(self, message, options=None, field=False, result=False):
        pos = offset = 0
        value = ""
        while True:
            self.resize()
            s = self.screen
            size = max(8, self.main - 4)
            inner_h = max(3, self.body_h - 2)
            lines = [
                part
                for line in self.log.getvalue().splitlines()
                for part in textwrap.wrap(line, size)
            ]
            prompt = [s.ink(part, "text", bold=True) for part in textwrap.wrap(message, size)]
            if not result and not options and not field and self.backup:
                prompt.append(s.ink("Backup local automático dos arquivos alterados.", "muted"))
            keys = "↑↓ Rolar|S Autorizar|N Cancelar|Esc Voltar"
            if result:
                keys = "↑↓ Rolar|Esc Voltar"
            elif options:
                keys = "↑↓ Escolher|Enter Confirmar|Esc Voltar"
                prompt += [self.row(label, i == pos, size) for i, label in enumerate(options)]
            elif field:
                prompt.append(s.ink(value + "▏", "accent", bold=True))
                keys = "Enter Confirmar|Esc Voltar"
            room = max(1, inner_h - len(prompt) - 1)
            maximum = max(0, len(lines) - room)
            offset = min(maximum, max(0, offset))
            body_lines = lines[maximum - offset : maximum - offset + room]
            divider = [s.rule(size) if s.styled else ""] if body_lines and prompt else []
            rows = body_lines + divider + prompt
            self.draw(
                s.card(
                    "Revisão" if not result else "Resultado",
                    self._pad_card(rows, inner_h),
                    self.main,
                    True,
                ),
                keys,
            )
            key = self.wait_key()
            if not key:
                continue
            if key == "esc" or result and key == "enter":
                self.cancelled = not result
                return ""
            if key in ("up", "down"):
                delta = 1 if key == "down" else -1
                if options:
                    pos = (pos + delta) % len(options)
                else:
                    offset -= delta
            elif field:
                if key == "enter":
                    return value.strip()
                value = edit(value, key)
            elif options and key == "enter":
                return str(pos + 1)
            elif not options and not result and key.lower() in ("s", "n"):
                self.cancelled = key.lower() == "n"
                return key.lower()

    def progress(self, message):
        print(message)
        done = "verificado" in message
        self.status = ("✓ " if done else "◐ ") + message
        self.resize()
        lines = self.log.getvalue().splitlines()[-6:]
        self.draw(
            self.screen.card("Atualização", self._pad_card(lines, max(3, self.body_h - 2)), self.main, True),
            "· Acompanhe as etapas",
        )

    def perform(self, command):
        if command[0] == "open":
            if self.screen.styled:
                print("\033[?25h\033[?1049l", end="", flush=True)
            try:
                status = self.dispatch(command)
            finally:
                if self.screen.styled:
                    self.geometry = None
                    print("\033[?1049h\033[?25l", end="", flush=True)
            if status:
                self.status = "Não foi possível abrir o editor. Confira a pasta e o Neovim."
        else:
            self.log = Transcript()
            self.cancelled = False
            self.backup = command[0] in ("theme", "startup", "install")
            token = ui.panel.set(self)
            try:
                self.status = "◐  " + command[0]
                self.draw()
                with redirect_stdout(self.log), redirect_stderr(self.log):
                    status = self.dispatch(command)
                self.status = ""
                if command[0] in ("install", "restore", "update") and "--check" not in command:
                    self.react("sleep" if self.cancelled else "limit" if status else "groom")
                if self.cancelled:
                    self.status = "Operação cancelada"
                elif (
                    status or command[0] in ("doctor", "update", "install") and self.log.getvalue()
                ):
                    self.question("Falha na operação" if status else "", result=True)
                else:
                    self.status = (self.log.getvalue().strip().splitlines() or [""])[-1]
            finally:
                ui.panel.reset(token)
        if command[0] == "theme":
            self.screen = ui.Screen(self.screen.styled)
            self.saved = active_theme()
            if not status and not self.cancelled:
                self.theme = themes.active(Path.home()) or self.screen.theme.copy()
        if command[0] == "startup":
            self.active = self.startup()
        if self.tab:
            status_text = self.status
            self.switch(self.tab)
            self.status = self.status or status_text
        else:
            if not status and command[:2] == ["projects", "add"]:
                self.query = ""
            self.refresh()

    def handle(self, key):
        if self.edit and key not in ("enter", "esc", "up", "down", "left", "right"):
            if self.edit == "n":
                self.folder = edit(self.folder, key)
            else:
                self.query = edit(self.query, key)
                self.focus = 0
                self.refresh()
            return
        key = key.lower()
        if key == "esc":
            if self.edit or self.query:
                self.edit = self.query = self.folder = ""
                self.refresh()
            elif self.tab:
                self.switch(0)
            return
        if self.edit == "n":
            if key == "enter":
                self.edit = ""
                self.perform(["projects", "add", self.folder or "."])
                self.folder = ""
            return
        shortcuts = {"t": 1, "e": 2, "b": 3, "r": 3} if self.tab == 0 else {}
        if key in ("1", "2", "3", "4", "5") or key in shortcuts:
            if self.query:
                self.query = ""
                self.refresh()
            self.switch(shortcuts[key] if key in shortcuts else int(key) - 1)
            if key == "r":
                self.focus = 4
        elif key in ("up", "down"):
            count = (len(self.items), 6, 6, 6, 3)[self.tab]
            self.focus = (self.focus + (1 if key == "down" else -1)) % max(1, count)
        elif key == "d" and self.tab in (0, 2):
            self.perform(["doctor"])
        elif self.tab == 0:
            if key in ("/", "p", "n"):
                self.edit = "n" if key == "n" else "/"
            elif key == "enter" and not self.items and not self.query:
                self.perform(["projects", "add", "."])
            elif self.items and key in ("enter", "f"):
                item = self.items[self.focus]
                self.edit = ""
                self.perform(
                    (["open"] if key == "enter" else ["projects", "favorite"]) + [item.name]
                )
                self.focus = next((i for i, p in enumerate(self.items) if p.name == item.name), 0)
        elif self.tab == 1:
            if key in ("left", "right"):
                from .appearance import adjust

                self.theme = adjust(self.theme, self.focus, self.fonts, 1 if key == "right" else -1)
            if key in ("enter", "r"):
                self.perform(["theme"] if key == "enter" else ["theme", "restore"])
        elif self.tab == 2:
            name = MODULES[self.focus]
            if key == " ":
                self.modules.symmetric_difference_update({name})
            if key == "enter":
                selected = self.modules or {name}
                self.perform(
                    ["install"] + [v for m in MODULES if m in selected for v in ("--module", m)]
                )
        elif self.tab == 3 and key == "enter":
            self.perform(list(MODES[self.focus]))
        elif self.tab == 4 and key in ("c", "u", "r", "enter"):
            action = "cur"[self.focus] if key == "enter" else key
            self.perform(["update"] + {"c": ["--check"], "u": [], "r": ["--rollback"]}[action])

    def loop(self):
        while True:
            self.draw()
            key = self.wait_key()
            if not key:
                continue
            if key.lower() == "q" and not self.edit and not self.query and self.tab == 0:
                return 0
            self.status = ""
            self.handle(key)


def active_theme():
    try:
        return (themes.active(Path.home()) or {}).get("id")
    except (OSError, ValueError):
        return None


def edit(text, key):
    if key in ("\x08", "\x7f"):
        return text[:-1]
    return text + key if len(key) == 1 and key.isprintable() else text


def run(screen, dispatch):
    with ExitStack() as stack:
        if screen.styled and player._enable_vt(stack):
            stack.callback(print, "\033[0m\033[?25h\033[?1049l", end="", flush=True)
            print("\033[?1049h\033[?25l", end="")
        else:
            screen.styled = False
        try:
            return Panel(screen, dispatch).loop()
        except EOFError:
            return 0
