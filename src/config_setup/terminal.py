"""Ativação independente das boas-vindas e do prompt do usuário."""
import os
import shutil
import sys
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

from . import adapters, appearance, dashboard, files, prompt_setup, themes

BASH = b'''if [[ $- == *i* && -t 0 && -t 1 && -z ${TOTHLESS_STARTED:-} && -z ${CI:-} ]]; then
    export TOTHLESS_STARTED=1
    if [[ -x "$HOME/.local/share/tothless/venv/bin/python" ]]; then
        "$HOME/.local/share/tothless/venv/bin/python" -I -m config_setup.welcome MODE 2>/dev/null || :
    fi
fi'''
POWERSHELL = br'''if ($Host.Name -eq 'ConsoleHost' -and !$env:TOTHLESS_STARTED -and !$env:CI -and
    ![Console]::IsInputRedirected -and ![Console]::IsOutputRedirected -and
    !([Environment]::GetCommandLineArgs() -match '^[-/](c|command|f|file|noninteractive|encodedcommand)$')) {
    $env:TOTHLESS_STARTED = '1'
    try {
        & "$env:LOCALAPPDATA\tothless\venv\Scripts\python.exe" -I -m config_setup.welcome MODE 2>$null
    } catch {}
}'''
MODES = {
    "startup": {"animated": "Animado", "static": "Estático", "off": "Desligado"},
    "prompt": {"on": "Ativar Starship", "restore": "Restaurar prompt"},
}


def _remove(home, path, block, current):
    blank, found = files._merge(current, b"", block)
    if not found:
        return []
    marker, _ = files._merge(b"", b"", block)
    if b"\r\n" in current:
        marker = marker.replace(b"\n", b"\r\n")
    return [files.preview(home, path, blank.replace(marker, b"", 1))]


def plan(home, windows, kind, mode, *, migrate=False):
    paths = (adapters.powershell_profiles(home, installed=mode not in ("off", "restore"))
             if windows else [".bashrc"])
    changes, notes = [], []
    if kind == "prompt" and mode == "on":
        conflicts = prompt_setup.check(home, windows)
        if conflicts and not migrate:
            raise ValueError("Oh My Posh ativo. Use tl prompt on em um terminal para migrar.")
        theme = themes.active(home) or themes.palette("mata-noturna")
        changes = adapters._shell(home, windows, theme, notes)
        if not changes:
            raise ValueError(" ".join(notes))
        for path in conflicts:
            change = next((c for c in changes if c.path == path), None)
            if not change:
                raise ValueError(f"Inicialização personalizada preservada em {path}.")
            changes[changes.index(change)] = replace(change, content=prompt_setup.toggle(change.content))
        return changes, notes
    if kind == "prompt":
        paths.append(".config/starship.toml")
    for path in paths:
        current = adapters._read(home, path) or b""
        if mode in ("off", "restore"):
            removed = _remove(home, path, "theme" if kind == "prompt" else kind, current)
            if removed and kind == "prompt" and path.endswith(".ps1"):
                change = removed[0]
                removed = [replace(change, content=prompt_setup.toggle(change.content, True))]
            changes.extend(removed)
            continue
        if b"\0" in current:
            raise ValueError(f"Perfil com codificação incompatível: {path}")
        hook = (POWERSHELL if windows else BASH).replace(b"MODE", mode.encode())
        changes.append(files.preview(home, path, hook, "startup"))
    return changes, notes


def run(args, screen, target):
    kind, *options = args
    choices = MODES[kind]
    tty = sys.stdin.isatty() and sys.stdout.isatty()
    if not target.supported:
        raise ValueError("Sistema sem suporte.")
    if kind == "startup" and options == ["demo"]:
        from . import welcome
        welcome.show("demo", color=screen.styled)
        return 0
    if kind == "prompt":
        print(appearance._sample(themes.active(Path.home()) or themes.palette("mata-noturna"), screen))
        screen.note("Starship usa diretório, Git, linguagem e estado do comando.")
    if not options:
        for i, (mode, label) in enumerate(choices.items(), 1):
            screen.field(str(i), f"{label}   tl {kind} {mode}")
        if not tty:
            return 0
        print("Escolha um número ou Esc para voltar.", flush=True)
        key = dashboard.read_key()
        if key not in ("1", "2", "3") or int(key) > len(choices):
            return 0
        options = [list(choices)[int(key) - 1]]
    if options[0] not in choices or options[1:] not in ([], ["--yes"], ["--preview"]):
        raise ValueError(f"Uso: tl {kind} {'|'.join(choices)} [--preview | --yes]")
    home = Path.home()
    windows = target.scenario == "windows"
    migrate = False
    if kind == "prompt" and options == ["on"] and tty:
        if prompt_setup.check(home, windows):
            print("Oh My Posh detectado.  1 Manter   2 Migrar para Starship   Esc Voltar", flush=True)
            if dashboard.read_key() != "2":
                return 0
            migrate = True
        if not shutil.which("starship") and (windows or not os.access(home / ".local/bin/starship", os.X_OK)):
            source = "WinGet (pode pedir elevação)" if windows else "GitHub em ~/.local/bin"
            if not appearance._confirm(f"Instalar Starship via {source}?"):
                return 0
            prompt_setup.install_starship(home, windows)
        if not themes.installed_fonts(home, target.scenario):
            if appearance._confirm("Instalar JetBrainsMono Nerd Font Mono do GitHub neste usuário?"):
                prompt_setup.install_font(home, windows)
                screen.note("Reabra o terminal e selecione a fonte em tl appearance.")
    changes, notes = plan(home, windows, kind, options[0], migrate=migrate)
    pending = themes.Plan(home, changes, notes, uuid4().hex)
    for note in notes:
        screen.field("Aviso", note)
    for change in pending.changed:
        screen.field("Conflito" if change.conflict else "Alterar", change.path)
    if not pending.changed:
        screen.note("Nenhuma alteração prevista.")
        return 0
    screen.field("Opção", choices[options[0]])
    if "--preview" in options:
        return 0
    approved = []
    for change in pending.changed:
        if change.conflict:
            if not tty or "--yes" in options:
                raise ValueError("Conflito exige confirmação individual.")
            if not appearance._confirm(f"Alterar {change.path}?"):
                return 0
            approved.append(change.path)
    if "--yes" not in options:
        if not tty:
            raise ValueError("Use --yes para confirmar.")
        if not appearance._confirm("Aplicar ao perfil local?"):
            return 0
    screen.field("Backup", themes.commit(pending, approved))
    screen.note("Abra uma nova aba para carregar o perfil.")
    return 0
