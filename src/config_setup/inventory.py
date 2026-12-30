import ntpath
import os
import re
import shutil
import subprocess
from pathlib import Path

COMPILERS = ("cc", "gcc", "clang", "cl", "zig")
_COMMON = (
    *COMPILERS,
    "git",
    "node",
    "nvim",
    "herdr-app",
    "codex",
    "rg",
    "pyright-langserver",
    "npm",
)
_VERSIONED = {"git", "node", "nvim", "rg", "bash", "apt-get"}


def _describe(command: str, path: str) -> str:
    # Outros aplicativos podem iniciar sessões ou criar logs mesmo com --version.
    if command in _VERSIONED:
        try:
            result = subprocess.run(
                [path, "--version"],
                capture_output=True,
                text=True,
                errors="replace",
                check=True,
                timeout=3,
                env={**os.environ, "NVIM_LOG_FILE": os.devnull, "NODE_OPTIONS": ""},
            )
        except (OSError, subprocess.SubprocessError):
            return path
        version = re.search(r"\d+(?:\.\d+)+", result.stdout.partition("\n")[0])
        if version:
            return f"{path} ({version.group()})"
    return path


def windows_mount(path):
    return bool(re.match(r"^/mnt/[a-zA-Z](/|$)", str(Path(path).resolve())))


def local_command(command, scenario):
    path = shutil.which(command)
    if path and scenario == "wsl" and windows_mount(path):
        return None
    return path


def _windows_paths():
    if os.name != "nt":
        return
    import winreg

    for hive, key in (
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
        (winreg.HKEY_CURRENT_USER, "Environment"),
    ):
        try:
            with winreg.OpenKey(hive, key) as handle:
                value, kind = winreg.QueryValueEx(handle, "Path")
            if kind in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
                yield from winreg.ExpandEnvironmentStrings(value).split(";")
        except OSError:
            continue


def refresh_windows_path():
    """Acrescenta os novos diretórios ao processo sem alterar a ordem da sessão."""
    current = os.environ.get("PATH", "")
    paths = current.split(os.pathsep) if current else []
    seen = {ntpath.normcase(ntpath.normpath(p)) for p in paths}
    for entry in _windows_paths():
        entry = entry.strip().strip('"')
        drive, _ = ntpath.splitdrive(entry)
        if not drive or not ntpath.isabs(entry) or "%" in entry:
            continue
        key = ntpath.normcase(ntpath.normpath(entry))
        if key not in seen:
            paths.append(entry)
            seen.add(key)
    updated = os.pathsep.join(paths)
    if updated != current:
        os.environ["PATH"] = updated


def scan(target: str) -> dict[str, str]:
    """Consulta apenas o PATH local do destino selecionado."""
    if (target == "windows") != (os.name == "nt"):
        raise ValueError("O inventário deve executar dentro do sistema escolhido.")
    if target == "windows":
        refresh_windows_path()
    commands = ("pwsh", "winget") if target == "windows" else ("bash", "apt-get")
    result = {
        name: _describe(name, path)
        for name in (*_COMMON, *commands)
        if (path := local_command(name, target))
    }
    configured = os.getenv("CC")
    if configured and (path := local_command(configured, target)):
        result["CC"] = path
    return result
