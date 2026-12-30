"""Coordena uma prévia e aplicação local com o processo Tothless dentro do WSL."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from . import themes
from .system import detect, wsl_command


def summary(plan):
    # Só caminhos e resumos da prévia atravessam a fronteira da distribuição.
    items = [(c.path, c.before, hashlib.sha256(c.content).hexdigest()
              if c.content is not None else None, c.conflict) for c in plan.changes]
    return {
        "paths": [c.path for c in plan.changed],
        "conflicts": [c.path for c in plan.changed if c.conflict],
        "notes": plan.notes,
        "digest": hashlib.sha256(json.dumps(items).encode()).hexdigest(),
    }


def request(distro, payload):
    from .cli import VERSION
    command = wsl_command(distro, [
        "/bin/bash", "-c",
        'export PATH="$HOME/.local/bin:$PATH"; exec "$HOME/.local/share/tothless/venv/bin/python" -I -m config_setup.theme_bridge',
    ])
    result = subprocess.run(
        command, input=json.dumps(dict(payload, version=VERSION)), capture_output=True,
        encoding="utf-8", errors="replace",
    )
    if result.returncode:
        raise ValueError(f"Confira a instalação do Tothless {VERSION} em {distro}.")
    data = json.loads(result.stdout)
    if "error" in data:
        raise ValueError(data["error"])
    return data


def handle(payload, home):
    from .cli import VERSION
    if payload["version"] != VERSION or detect().scenario != "wsl" or not detect().supported:
        raise ValueError("Confira a distribuição e a versão do Tothless nos dois ambientes.")
    token = payload["token"]
    if payload.get("restore"):
        plan = themes.revert(home, expected=payload["restore"], token=token)
    else:
        theme = themes.palette(payload["name"], **payload["options"])
        if theme["font"] not in themes.installed_fonts(home, "wsl"):
            theme["font"] = None
        plan = themes.prepare(home, "wsl", theme, linked=True, token=token,
                              force=payload.get("force", False))
    data = summary(plan)
    if "confirmed" in payload:
        if data["digest"] != payload["confirmed"]:
            raise ValueError("O plano da distribuição mudou. Revise novamente.")
        themes.commit(plan, payload["approved"])
    return data


def commit_pair(plan, approved, distro, payload, remote):
    backup = themes.commit(plan, approved)
    if distro and remote["paths"]:
        try:
            request(distro, dict(payload, confirmed=remote["digest"], approved=remote["conflicts"]))
        except (OSError, ValueError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
            if backup:
                themes.rollback(plan.home, backup)
            raise ValueError(
                f"Falha no WSL. Confira os dois destinos antes de repetir. "
                f"Operação {plan.backup}. {exc}"
            ) from exc
    return backup


if __name__ == "__main__":
    from .inventory import windows_mount
    os.environ["PATH"] = os.pathsep.join(
        p for p in os.environ.get("PATH", "").split(os.pathsep)
        if os.path.isabs(p) and not windows_mount(p)
    )
    try:
        answer = handle(json.load(sys.stdin), Path.home())
    except (ValueError, KeyError, TypeError, OSError) as error:
        answer = {"error": str(error)}
    print(json.dumps(answer))
