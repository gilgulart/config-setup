"""Prévia das integrações locais de aparência sem gravar nos perfis."""

import json
import os
import re
import shutil
import tomllib
from pathlib import Path

from . import files
from .jsonc import Document, update_jsonc


def _read(home, path):
    return files._read(files._checked(home, path))


def herdr_active(home, base):
    if _read(home, f"{base}/themes/tothless.json") is None:
        return False
    settings = _read(home, f"{base}/settings.json")
    return settings is not None and Document(settings).root.get("theme") == "tothless"


def _herdr(home, base, theme):
    path = f"{base}/settings.json"
    current = _read(home, path)
    settings = {
        "theme": "tothless",
        "appearance": "light" if theme["light"] else "dark",
        "font_size": round(theme["size"] * 96 / 72),
        "font_ligatures": theme["ligatures"],
    }
    if theme["font"]:
        settings["font"] = theme["font"]
    colors = [theme[key] for key in ("error", "accent", "warning", "info", "git", "info")]
    palette = {
        "background": theme["background"],
        "foreground": theme["text"],
        "cursor": theme["accent"],
        "selection": theme["surface"],
        "ansi": [theme["surface"], *colors, theme["text"], theme["muted"], *colors, theme["text"]],
        "colors": {key: theme[key] for key in ("surface", "accent", "muted")},
    }
    data = (json.dumps(palette, indent=2) + "\n").encode()
    updated = update_jsonc(current if current is not None else b"{}", settings)
    return [
        files.preview(home, f"{base}/themes/tothless.json", data),
        files.preview(home, path, updated),
    ]


def _nvim(theme):
    groups = {
        "Normal": ("text", "background"),
        "NormalFloat": ("text", "surface"),
        "StatusLine": ("accent", "surface"),
        "Visual": ("background", "accent"),
        "Comment": ("muted", None),
        "LineNr": ("muted", None),
        "Function": ("info", None),
        "Keyword": ("git", None),
        "String": ("accent", None),
        "DiagnosticWarn": ("warning", None),
        "DiagnosticError": ("error", None),
    }
    mode = "light" if theme["light"] else "dark"
    lines = ["vim.opt.termguicolors = true", f'vim.opt.background = "{mode}"']
    for group, (fg, bg) in groups.items():
        attrs = f'fg = "{theme[fg]}"'
        if bg:
            attrs += f', bg = "{theme[bg]}"'
        lines.append(f'vim.api.nvim_set_hl(0, "{group}", {{ {attrs} }})')
    return ("\n".join(lines) + "\n").encode()


def _starship(home, theme, notes):
    path = ".config/starship.toml"
    current = _read(home, path) or b""
    # Remova apenas o conteúdo gerenciado em memória antes de consultar as tabelas.
    external, _ = files._merge(current, b"", "theme")
    config = tomllib.loads(external.decode("utf-8-sig"))
    sections = {
        "directory": f'style = "bold {theme["info"]}"',
        "git_branch": f'style = "bold {theme["git"]}"\nsymbol = "git:"',
        "git_status": f'style = "{theme["warning"]}"',
        "status": f'disabled = false\nstyle = "{theme["error"]}"\nsymbol = "!"',
        **{lang: f'symbol = "{lang} "\nstyle = "{theme["info"]}"'
           for lang in ("python", "nodejs", "rust", "golang")},
        "character": (
            f'success_symbol = "[>](bold {theme["accent"]})"\n'
            f'error_symbol = "[>](bold {theme["error"]})"'
        ),
    }
    parts = []
    for section, body in sections.items():
        if section in config:
            notes.append(f"Starship mantém a personalização de [{section}].")
        else:
            parts.append(f"[{section}]\n{body}")
    change = files.preview(home, path, "\n\n".join(parts).encode(), "theme")
    tomllib.loads(change.content.decode("utf-8-sig"))
    return change


def powershell_profiles(home, *, installed=True):
    documents = "Documents"
    if os.name == "nt" and home == Path.home():
        import winreg

        key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as folders:
            personal = os.path.expandvars(winreg.QueryValueEx(folders, "Personal")[0])
        if not Path(personal).is_relative_to(home):
            raise ValueError("Pasta Documentos fora do perfil. Confira $PROFILE no PowerShell.")
        documents = Path(personal).relative_to(home).as_posix()
    return [
        f"{documents}/{folder}/Microsoft.PowerShell_profile.ps1"
        for exe, folder in (("pwsh", "PowerShell"), ("powershell", "WindowsPowerShell"))
        if not installed or shutil.which(exe)
    ]


def _shell(home, windows, theme, notes):
    local = not windows and os.access(home / ".local/bin/starship", os.X_OK)
    if not local and not shutil.which("starship"):
        notes.append("Starship ausente. Instale-o separadamente para personalizar o prompt.")
        return []
    if windows:
        profiles = powershell_profiles(home)
        init = (b"if (Get-Command starship -CommandType Application -ErrorAction SilentlyContinue) {\n"
                b"    Invoke-Expression (&starship init powershell)\n}")
    else:
        profiles = [".bashrc"] if shutil.which("bash") else []
        init = (b'if [[ $- == *i* ]] && command -v starship >/dev/null; then\n'
                b'    eval "$(starship init bash)"\nfi')
        if local:
            init = (b'if [[ $- == *i* && -x "$HOME/.local/bin/starship" ]]; then\n'
                    b'    eval "$("$HOME/.local/bin/starship" init bash)"\nfi')
    result = []
    if not profiles:
        notes.append("Shell do destino ausente. Starship sem alterações.")
        return result
    uses_default = False
    for path in profiles:
        current = _read(home, path) or b""
        if b"\0" in current:
            raise ValueError(f"Perfil com codificação incompatível: {path}")
        external, _ = files._merge(current, b"", "theme")
        if re.search(rb"(?im)^[^#\r\n]*\bSTARSHIP_CONFIG\b", external):
            notes.append(f"{path} usa STARSHIP_CONFIG próprio. Configuração preservada.")
            continue
        uses_default = True
        if not re.search(rb"(?im)^[^#\r\n]*\bstarship(?:\.exe)?\s+init\b", external):
            result.append(files.preview(home, path, init, "theme"))
    if uses_default:
        result.insert(0, _starship(home, theme, notes))
        notes.append("Abra uma nova sessão do shell para carregar o Starship.")
    return result


def changes(home: Path, scenario: str, theme: dict, *, sync_only=False) -> tuple[list[files.Change], list[str]]:
    windows = scenario == "windows"
    result, notes = [], []
    if shutil.which("nvim"):
        base = "AppData/Local/nvim" if windows else ".config/nvim"
        result.append(files.preview(home, f"{base}/after/plugin/tothless.lua", _nvim(theme)))
        notes.append("Reabra o Neovim. Plugins podem sobrescrever as cores.")
    else:
        notes.append("Neovim ausente no PATH.")
    if shutil.which("herdr-app"):
        base = "AppData/Roaming/herdr-app" if windows else ".config/herdr-app"
        result.extend(_herdr(home, base, theme))
        notes.append("Herdr prioriza cores e fontes próprias do layout. Acrílico não configurado.")
    else:
        notes.append("Herdr ausente no PATH.")
    if not sync_only:
        result.extend(_shell(home, windows, theme, notes))
    elif b"# >>> config-setup theme >>>" in (_read(home, ".config/starship.toml") or b""):
        result.append(_starship(home, theme, notes))
    else:
        notes.append("Use tl prompt para ativar o Starship.")
    return result, notes
