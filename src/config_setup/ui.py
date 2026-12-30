"""Apresentação do terminal, sem dependências de instalação ou inventário."""

import os
import re
import shutil
import sys
import textwrap
from pathlib import Path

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
    "success": ("Tudo pronto!", "Alterações aplicadas com sucesso."),
    "surprise": ("Algo deu errado", "Confira a mensagem abaixo."),
    "sleep": ("Até logo!", "Operação interrompida."),
    "demo": ("Conheça o Tothless", "Cinco expressões em pixel art"),
}
COMMANDS = {
    "update": "Atualizar, consultar (--check) ou reverter (--rollback)",
    "changelog": "Novidades da versão instalada",
    "startup": "Boas-vindas (animated, static, off, demo)",
    "prompt": "Starship (on, restore)",
    "appearance": "Mesmo seletor de tl theme",
    "setup": "Selecionar módulos do ambiente",
    "theme": "Aparência - list, preview, apply, restore",
    "projects": "Projetos - add, search, favorite, remove",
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


class Screen:
    def __init__(self, styled, width=None):
        self.styled = styled
        self.width = max(16, min(width or shutil.get_terminal_size().columns, 100) - 1)
        light = os.getenv("COLORFGBG", "").split(";")[-1] in {"7", "15"}
        self.green = "#007450" if light else "#4ade96"
        self.accent = "1;38;2;0;116;80" if light else "1;38;2;74;222;150"

        if styled:
            from . import themes
            try:
                theme = themes.active(Path.home())
            except (ValueError, OSError):
                theme = None
            if theme:
                self.green = theme["accent"]
                self.accent = "1;38;2;" + ";".join(map(str, bytes.fromhex(self.green[1:])))

    def __call__(self, text):
        print(("  " if self.styled else "") + text)

    def paint(self, text, code=None):
        return f"\033[{code or self.accent}m{text}\033[0m" if self.styled else text

    def heading(self, title, version):
        if not self.styled:
            print(f"Tothless {version}   {title}")
            return
        print()
        self.row("TOTHLESS", title + "   v" + version, 10)
        print("  " + self.paint("─" * (self.width - 2), "2"))

    def row(self, label, value, size=12, code=None):
        indent = size + 4
        stacked = self.width < indent + 19 or len(label) > size
        if stacked:
            for part in textwrap.wrap(label, self.width - 2):
                print("  " + self.paint(part, code))
            indent = 4
        lines = textwrap.wrap(str(value), self.width - indent, break_on_hyphens=False,
                              replace_whitespace=False) or [""]
        for i, line in enumerate(lines):
            prefix = " " * indent
            if not stacked and not i:
                prefix = "  " + self.paint(label.ljust(size), code) + "  "
            print(prefix + line)

    def field(self, label, value, *, code="1"):
        if self.styled:
            self.row(label, value, 12, code)
        else:
            print(f"{label}: {value}")

    def section(self, title):
        if self.styled:
            print("\n  " + self.paint(title, "1"))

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
            print(self.paint(f"  {'Comando':<19}  {'Versão':<10}  Caminho", "2"))
        for name, value in available.items():
            match = re.fullmatch(r"(.+) \(([\d.]+)\)", value)
            path, version = match.groups() if match else (value, "—")
            if path.startswith(home):
                path = "~" + os.sep + path[len(home):]
            if self.width >= 65:
                indent = 35
                prefix = f"  {self.paint(name.ljust(19))}  {version:<10}  "
                for line in textwrap.wrap(path, self.width - indent, break_on_hyphens=False):
                    print(prefix + line)
                    prefix = " " * indent
            else:
                self.row(f"{name}  {version}", path, 19)

    def help(self, version):
        self.heading("Ajuda", version)
        print("\n  tothless [comando] [opções]")
        print("  Sem comando, abre o menu interativo.")
        for title, entries in (("Comandos", COMMANDS), ("Opções", OPTIONS)):
            print("\n  " + self.paint(title, "1"))
            for name, description in entries.items():
                self.row(name, description, 12)
        print()
