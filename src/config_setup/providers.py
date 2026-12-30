"""Instalações locais com argumentos definidos pelo aplicativo."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .inventory import local_command, refresh_windows_path
from .neovim import install_neovim
from .planner import Action
from .system import System

_APT = {"gcc": "build-essential", "git": "git", "bash": "bash", "rg": "ripgrep"}
_WINGET = {
    "gcc": "BrechtSanders.WinLibs.POSIX.UCRT",
    "git": "Git.Git",
    "pwsh": "Microsoft.PowerShell",
    "node": "OpenJS.NodeJS.LTS",
    "npm": "OpenJS.NodeJS.LTS",
    "nvim": "Neovim.Neovim",
    "rg": "BurntSushi.ripgrep.MSVC",
}
_NPM = {"codex": "@openai/codex@0.180.0", "pyright-langserver": "pyright@1.1.414"}
_NODE = "26.15.1"
_NVM = "2c3c81460220c3164d991cfcd68f130dc85e25e2"


def _nvm_dir() -> Path:
    return Path(os.environ.get("NVM_DIR") or Path.home() / ".nvm")


def _checkout(repo: str) -> list[list[str]]:
    return [
        ["git", "clone", "--no-checkout", "https://github.com/nvm-sh/nvm.git", repo],
        ["git", "-C", repo, "checkout", "--detach", _NVM],
    ]


def commands(target: System, action: Action) -> list[list[str]]:
    if not target.supported or action.blocked:
        raise ValueError(action.blocked or "Destino sem suporte.")
    name = action.command
    if name in _NPM:
        return [["npm", "install", "--global", "--ignore-scripts", _NPM[name]]]
    if target.scenario == "windows":
        if name in _WINGET:
            return [["winget", "install", "--id", _WINGET[name], "--exact", "--source", "winget"]]
    elif name in _APT:
        return [["sudo", "apt-get", "install", "-y", _APT[name]]]
    elif name in ("node", "npm"):
        root = _nvm_dir()
        if not root.is_absolute() or (
            (root.exists() or root.is_symlink()) and not (root / "nvm.sh").is_file()
        ):
            raise ValueError("Verifique o diretório existente do NVM antes de prosseguir.")
        script = 'export NVM_DIR="$1" && source "$NVM_DIR/nvm.sh" --no-use && nvm install -b "$2"'
        setup = [] if (root / "nvm.sh").is_file() else _checkout("<temporário>/nvm")
        return setup + [["bash", "-c", script, "setup", str(root), _NODE]]
    elif name == "nvim":
        return [["Neovim", "v0.11.5", "(GitHub, SHA-256, ~/.local/bin/nvim)"]]
    raise ValueError(f"Sem instalador para {name}.")


def _bootstrap_nvm(root: Path) -> None:
    if (root / "nvm.sh").is_file():
        return
    with tempfile.TemporaryDirectory(dir=root.parent) as staging:
        repo = Path(staging) / "nvm"
        for args in _checkout(str(repo)):
            subprocess.run(args, check=True)
        if root.exists() or root.is_symlink():
            raise ValueError("O diretório do NVM surgiu durante a instalação.")
        repo.rename(root)


def install(target: System, actions: list[Action], *, elevate: bool = False) -> None:
    jobs = {}
    provided = set()
    for action in actions:
        for args in commands(target, action):
            tool = args[0]
            required = [] if tool == "Neovim" else [tool]
            if tool in ("sudo", "winget") and not elevate:
                raise ValueError(f"Autorize a elevação para {tool}.")
            if tool == "sudo":
                required.append("apt-get")
            for name in required:
                if name not in provided and not local_command(name, target.scenario):
                    raise ValueError(f"Pré-requisito ausente no PATH: {name}.")
            if tool == "git":  # O bootstrap substitui o caminho temporário da prévia.
                continue
            jobs.setdefault(tuple(args), []).append(action.command)
            provided.add(action.command)

    done = []
    for args, names in jobs.items():
        try:
            if args[0] == "Neovim":
                install_neovim()
                _prepend(Path.home() / ".local/bin")
            else:
                if args[0] == "bash":
                    root = Path(args[-2])
                    _bootstrap_nvm(root)
                command = list(args)
                if args[0] == "npm":
                    if not local_command("npm", target.scenario):
                        raise ValueError("npm local ausente")
                    if target.scenario == "windows":
                        command[0] = shutil.which("npm")
                subprocess.run(command, check=True)
                if target.scenario == "windows":
                    refresh_windows_path()
                if args[0] == "bash":
                    _prepend(root / "versions" / "node" / f"v{_NODE}" / "bin")
            for name in names:
                _verify(name, target.scenario)
                done.append(name)
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            completed = ", ".join(done) or "nenhum"
            raise ValueError(
                f"Falha em {names[0]} ({exc}). Já verificados: {completed}. "
                "Execute scan antes de tentar novamente."
            ) from exc


def _prepend(folder):
    os.environ["PATH"] = os.pathsep.join((str(folder), os.environ.get("PATH", "")))


def _verify(name, scenario):
    if not local_command(name, scenario):
        raise ValueError(f"{name} ausente no PATH. Reabra o terminal e execute novamente.")
    expected = {key: package.rsplit("@", 1)[1] for key, package in _NPM.items()}
    if scenario != "windows":
        expected.update(node=_NODE, nvim="0.11.5")
    if name in expected:
        command = "pyright" if name == "pyright-langserver" else name
        if scenario == "windows":
            command = shutil.which(command)
            if not command:
                raise ValueError(f"Não foi possível verificar {name}.")
        output = subprocess.run(
            [command, "--version"], check=True, capture_output=True, text=True, timeout=15
        ).stdout
        tokens = output.splitlines()[0].split() if output.strip() else []
        if expected[name] not in {token.lstrip("v") for token in tokens}:
            raise ValueError(f"{name} com versão diferente de {expected[name]}")
