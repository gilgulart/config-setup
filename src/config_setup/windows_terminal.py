"""Prévia de esquemas e perfis do Windows Terminal."""

import json
import re
from pathlib import Path, PureWindowsPath

from . import files
from .jsonc import Document

_SETTINGS = (
    "AppData/Local/Packages/Microsoft.WindowsTerminal_8wekyb3d8bbwe/LocalState/settings.json",
    "AppData/Local/Microsoft/Windows Terminal/settings.json",
    "AppData/Local/Packages/"
    "Microsoft.WindowsTerminalPreview_8wekyb3d8bbwe/LocalState/settings.json",
)


def _matches(row, distro):
    command = row.get("commandline") or ""
    source = row.get("source") or ""
    name = row.get("name") or ""
    if not all(isinstance(value, str) for value in (command, source, name)):
        raise ValueError("Perfil inválido no Windows Terminal")
    executable = re.match(r'\s*(?:"([^"]+)"|(\S+))', command)
    program = ""
    if executable:
        filename = PureWindowsPath(executable[1] or executable[2]).name
        program = filename.casefold().removesuffix(".exe")
    if distro is None:
        if program:
            return program in ("powershell", "pwsh")
        return source.casefold() == "windows.terminal.powershellcore" or (
            not source and name.casefold() in ("powershell", "windows powershell", "pwsh")
        )
    if program:
        if program != "wsl":
            return False
        flag = re.match(r'\s+(?:-d|--distribution)(?:\s+|=)(?:"([^"]+)"|(\S+))',
                        command[executable.end():])
        if flag:
            return (flag[1] or flag[2]).casefold() == distro.casefold()
    return source.casefold() in ("microsoft.wsl", "windows.terminal.wsl") and (
        name.casefold() == distro.casefold()
    )


def _scheme(theme):
    palette = dict(black="background", red="error", green="accent", yellow="warning",
                   blue="info", purple="git", cyan="info", white="text")
    if theme["light"]:
        palette.update(black="text", white="background")
    scheme = dict(name="Tothless · " + theme["name"], foreground=theme["text"],
                  background=theme["background"], selectionBackground=theme["surface"],
                  cursorColor=theme["accent"])
    for color, token in palette.items():
        scheme[color] = theme[token]
        scheme["bright" + color.title()] = theme[token]
    scheme["brightBlack"] = theme["muted"]
    return scheme


def _rows(value):
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("Lista inválida no Windows Terminal")
    return value


def changes(
    home: Path, theme: dict, distro: str | None = None
) -> tuple[list[files.Change], list[str]]:
    home = home.resolve(strict=True)
    target = distro or "PowerShell"
    notes = []
    result = []
    for path in _SETTINGS:
        data = files._read(files._checked(home, path))
        if data is None:
            continue
        doc = Document(data)
        profiles = doc.root.get("profiles", [])
        base = ("profiles",)
        if isinstance(profiles, dict):
            base += ("list",)
            profiles = profiles.get("list", [])
        matches = [i for i, row in enumerate(_rows(profiles)) if _matches(row, distro)]
        if not matches:
            notes.append(f"Windows Terminal sem perfil de {target} em {path}")
            continue
        scheme = _scheme(theme)
        schemes = _rows(doc.root.get("schemes", []))
        existing = [item for item in schemes if item.get("name") == scheme["name"]]
        if existing and existing != [scheme]:
            raise ValueError(f"Esquema em conflito no Windows Terminal: {scheme['name']}")
        if "schemes" not in doc.root:
            doc.update((), doc.root, {"schemes": [scheme]})
        elif not existing:
            doc.insert(("schemes",), json.dumps(scheme, ensure_ascii=False), bool(schemes))

        ligatures = int(theme["ligatures"])
        font = dict(size=theme["size"], features=dict(liga=ligatures, calt=ligatures))
        if theme["font"]:
            font["face"] = theme["font"]
        values = dict(colorScheme=scheme["name"], font=font, opacity=theme["opacity"],
                      useAcrylic=theme["acrylic"])
        for index in matches:
            row = profiles[index]
            overrides = {k: scheme[k] for k in ("background", "foreground", "cursorColor",
                                                "selectionBackground") if k in row}
            if isinstance(row.get("colorScheme"), dict):
                overrides["colorScheme"] = dict(light=scheme["name"], dark=scheme["name"])
            doc.update((*base, index), row, {**values, **overrides})
        change = files.preview(home, path, doc.render())
        if change.before != files._digest(data):
            raise ValueError(f"Configuração alterada durante a prévia: {path}")
        result.append(change)
        count = "1 perfil" if len(matches) == 1 else f"{len(matches)} perfis"
        notes.append(f"Windows Terminal · {target} · {count}. Abra uma nova aba.")
    return result, notes or ["Windows Terminal sem settings.json disponível."]
