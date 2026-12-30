"""Instala apenas as skills das revisões selecionadas, sem executar instaladores."""

import os
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

SOURCES = {
    "superpowers": ("obra/superpowers", "522986dabe61efd8bee711a6ffe30df679cf6195"),
    "ecc": ("affaan-m/ECC", "b5aa19e15c8fd370319ea22f8d1104d42aa0af34"),
}


def _link(path):
    return path.is_symlink() or path.is_junction()


def pending(home: Path) -> list[str]:
    root = home / ".agents/skills"
    for parent in (home, root.parent, root):
        if _link(parent) or (parent.exists() and not parent.is_dir()):
            raise ValueError(f"Diretório de skills inválido: {parent}")
    names = [name for name in SOURCES if not _link(root / name) and not (root / name).exists()]
    config = home / ".codex/config.toml"
    cache = home / ".codex/plugins/cache/ecc/ecc"
    if "ecc" in names and config.is_file() and any(cache.glob("*/.codex-plugin/plugin.json")):
        try:
            with config.open("rb") as stream:
                plugins = tomllib.load(stream).get("plugins", {})
            if plugins.get("ecc@ecc", {}).get("enabled") is True:
                names.remove("ecc")
        except (AttributeError, ValueError):
            raise ValueError("Confira a configuração de plugins do Codex.") from None
    return names


def _validate(path):
    if _link(path):
        raise ValueError(f"Link inesperado nas skills: {path.name}")
    if path.is_dir():
        for child in path.iterdir():
            _validate(child)
    elif not path.is_file():
        raise ValueError(f"Arquivo inválido nas skills: {path.name}")


def _stage(temp, name):
    project, revision = SOURCES[name]
    repo = temp / "repo"
    repo.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    for command in (
        ["init", "--quiet"],
        ["fetch", "--depth=1", f"https://github.com/{project}.git", revision],
        ["checkout", "--quiet", "--detach", revision],
    ):
        subprocess.run(
            ["git", "-C", str(repo), *command], check=True, capture_output=True, env=env
        )

    skills = repo / "skills"
    _validate(skills)
    entries = list(skills.iterdir())
    if not entries or any(not (entry / "SKILL.md").is_file() for entry in entries):
        raise ValueError(f"Estrutura de skills inválida em {name}")
    return shutil.copytree(skills, temp / name, symlinks=True)


def install(home: Path, names: list[str]) -> None:
    root = home / ".agents/skills"
    if len(set(names)) != len(names) or not set(names).issubset(pending(home)):
        raise ValueError("Seleção de skills inválida ou destino já existente")
    for name in names:
        try:
            root.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=root) as temp:
                staged = _stage(Path(temp), name)
                if name not in pending(home):
                    raise ValueError(f"Destino de skills alterado: {name}")
                staged.rename(root / name)
        except (OSError, subprocess.SubprocessError) as error:
            raise ValueError(f"Falha ao instalar skills de {name}: {error}") from error
