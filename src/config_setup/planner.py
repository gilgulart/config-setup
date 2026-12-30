"""Read-only planning from a target and its executable inventory."""

import re
from dataclasses import dataclass

from .inventory import COMPILERS


@dataclass(frozen=True)
class Action:
    module: str
    command: str
    blocked: str | None = None


def plan(target, modules: list[str], inventory: dict[str, str]) -> list[Action]:
    if not target.supported or target.scenario not in ("ubuntu", "windows", "wsl"):
        raise ValueError("Destino sem suporte.")
    commands = {
        "git": ["git"],
        "shell": ["pwsh" if target.scenario == "windows" else "bash"],
        "node": ["node", "npm"],
        "neovim": ["nvim", "rg", "pyright-langserver"],
        "herdr": ["herdr-app"],
        "codex": ["codex"],
    }
    if not any(inventory.get(name) for name in ("CC", *COMPILERS)):
        commands["neovim"].append("gcc")
    actions = []
    for module in dict.fromkeys(modules):
        if module not in commands:
            raise ValueError("Módulo desconhecido.")
        blocked = None
        if module == "herdr":
            blocked = "Herdr sem instalador verificado para este destino."
        for command in commands[module]:
            if command == "nvim" and inventory.get(command):
                version = re.search(r"\((\d+)\.(\d+)\.(\d+)\)$", inventory[command])
                if not version or tuple(map(int, version.groups())) < (0, 11, 3):
                    actions.append(Action(module, command, "Confirme Neovim >= 0.11.3 no PATH."))
            elif not inventory.get(command):
                actions.append(Action(module, command, blocked))
    return actions
