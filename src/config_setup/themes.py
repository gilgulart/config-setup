"""Perfis de aparência, planos locais e recuperação de alterações."""
import json
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from uuid import uuid4

import yaml

from . import files

COLORS = ("background", "surface", "text", "muted", "accent", "info", "git", "warning", "error")
FONTS = ("JetBrainsMono Nerd Font Mono", "FiraCode Nerd Font")
STATE = ".config/tothless/theme.json"


@lru_cache
def catalog():
    data = yaml.safe_load((Path(__file__).parent / "profiles/themes.yaml").read_text("utf-8"))
    result = {}
    for key, value in data.items():
        colors = value["colors"]
        if (not re.fullmatch("[a-z-]+", key) or type(value["light"]) is not bool
                or not all(re.fullmatch("#[0-9a-fA-F]{6}", c) for c in colors)):
            raise ValueError("Paleta inválida")
        result[key] = dict(zip(COLORS, colors, strict=True), id=key, name=value["name"],
                           light=value["light"])
    return result


def palette(name, *, opacity=None, size=15, font=None, acrylic=None, ligatures=True):
    if name not in catalog():
        from .ui import suggest
        raise ValueError("Tema desconhecido. Consulte tl theme list." + suggest(name, catalog()))
    minimal = name.startswith("minimalista-")
    if opacity is None:
        opacity = 100 if minimal else 78
    if acrylic is None:
        acrylic = not minimal
    if (type(size) is not int or not 8 <= size <= 36 or type(opacity) is not int
            or not 20 <= opacity <= 100 or font not in (*FONTS, None)
            or type(acrylic) is not bool or type(ligatures) is not bool):
        raise ValueError("Ajustes de tema inválidos.")
    return dict(catalog()[name], opacity=opacity, size=size, font=font,
                acrylic=acrylic, ligatures=ligatures)


def options(theme):
    return {k: theme[k] for k in ("font", "size", "opacity", "acrylic", "ligatures")}


def installed_fonts(home, scenario):
    if scenario == "windows":
        dirs = [home / "AppData/Local/Microsoft/Windows/Fonts",
                Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"]
    else:
        dirs = [home / ".local/share/fonts", home / ".fonts", Path("/usr/share/fonts"),
                Path("/usr/local/share/fonts")]
    stems = {p.stem.lower().split("-")[0] for folder in dirs if folder.is_dir()
             for p in folder.rglob("*") if p.suffix.lower() in (".otf", ".ttf")}
    return [font for font in FONTS if font.lower().replace(" ", "") in stems]


def _state(home, path=STATE):
    raw = files._read(files._checked(home, path))
    if raw is None:
        return None
    try:
        state = json.loads(raw)
        if not re.fullmatch("[a-f0-9]{32}", state["backup"]):
            raise ValueError("Backup de tema inválido")
        state["theme"] = palette(state["theme"]["id"], **options(state["theme"]))
        return state
    except (KeyError, TypeError, ValueError):
        raise ValueError("Estado de aparência inválido. Revise o backup.") from None


def active(home):
    state = _state(home)
    return state["theme"] if state else None


def integrations(home, scenario, theme, distro=None):
    from . import adapters, windows_terminal
    changes, notes = ([], []) if distro else adapters.changes(home, scenario, theme, sync_only=True)
    if scenario == "windows":
        terminal, messages = windows_terminal.changes(home, theme, distro)
        changes.extend(terminal)
        notes.extend(messages)
    return changes, notes


@dataclass
class Plan:
    home: Path
    changes: list
    notes: list
    backup: str

    @property
    def changed(self):
        return [c for c in self.changes if c.changed]


def state_path(distro):
    if not distro:
        return STATE
    if not re.fullmatch(r"[\w][\w.-]*", distro):
        raise ValueError("Distribuição inválida")
    return f".config/tothless/wsl-{distro}.json"


def prepare(home, scenario, theme, *, distro=None, token=None, linked=False, force=False):
    path = state_path(distro)
    state = _state(home, path)
    changes, notes = map(list, integrations(home, scenario, theme, distro))
    if scenario != "windows":
        notes.append("O emulador Linux mantém o fundo e a opacidade atuais.")
    if not theme["font"]:
        notes.append("Fonte atual preservada. Nenhuma Nerd Font selecionada.")
    backup = token or uuid4().hex
    marker = {"theme": theme, "backup": backup, "linked": linked}
    if (not force and state and state["theme"] == theme and state.get("linked") == linked
            and not any(c.changed for c in changes)):
        return Plan(home, [], notes, backup)
    changes.append(files.preview(home, path, json.dumps(marker, sort_keys=True).encode()))
    return Plan(home, changes, notes, backup)


def revert(home, *, distro=None, expected=None, token=None):
    state = _state(home, state_path(distro))
    if not state:
        raise ValueError("Nenhuma aplicação de tema para restaurar.")
    if expected and state["backup"] != expected:
        raise ValueError("O histórico do WSL mudou. Revise o tema local antes de restaurar.")
    if state.get("linked") and not (distro or expected):
        raise ValueError("Restaure este tema pelo Windows com --target wsl e --distro.")
    changes = files.preview_restore(home, state["backup"])
    return Plan(home, changes, [], token or uuid4().hex)


def rollback(home, backup):
    changes = files.preview_restore(home, backup)
    # Arquivos não alcançados por uma aplicação parcial ficam intactos.
    safe = [c for c in changes if c.changed and not c.conflict]
    files.apply(home, safe)
    if any(c.conflict for c in changes):
        raise ValueError(f"Recuperação manual necessária para o backup {backup}.")


def commit(plan, approved=()):
    if not plan.changed:
        return None
    try:
        return files.apply(plan.home, plan.changes, approved=approved, backup_id=plan.backup)
    except (ValueError, OSError, KeyboardInterrupt) as error:
        if f"Backup: {plan.backup}" in getattr(error, "__notes__", ()):
            try:
                rollback(plan.home, plan.backup)
            except (ValueError, OSError) as undo:
                raise ValueError(f"Recuperação pendente do backup {plan.backup}: {undo}") from error
        raise
