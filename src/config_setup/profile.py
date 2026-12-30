"""Load and validate a versioned profile without executing user commands."""

from pathlib import Path
from typing import NotRequired, TypedDict

import yaml

try:
    from pydantic import TypeAdapter
except ModuleNotFoundError:
    TypeAdapter = None


class Module(TypedDict):
    enabled: NotRequired[bool]
    requires: NotRequired[list[str]]


DEFAULT = Path(__file__).with_name("profiles") / "default.yaml"
MODULES = ("git", "shell", "node", "neovim", "herdr", "codex")


def _read(path: Path) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError):
        raise ValueError("Falha ao ler o perfil YAML.") from None
    if not isinstance(data, dict):
        raise ValueError("O perfil deve ser um mapa YAML.")
    return data


def _merge(result, layer):
    if not isinstance(layer, dict) or layer.keys() - {"modules"}:
        raise ValueError("Chave de perfil inválida.")
    modules = layer.get("modules", {})
    if not isinstance(modules, dict) or modules.keys() - set(MODULES):
        raise ValueError("Módulo desconhecido.")
    for name, options in modules.items():
        if not isinstance(options, dict) or options.keys() - {"enabled", "requires"}:
            raise ValueError(f"Opção inválida em {name}.")
        if not isinstance(options.get("enabled", True), bool):
            raise ValueError(f"enabled inválido em {name}.")
        deps = options.get("requires", [])
        if not isinstance(deps, list) or any(d not in MODULES for d in deps):
            raise ValueError(f"Dependências inválidas em {name}.")
        required = result[name].get("requires", [])
        result[name].update(options)
        result[name]["requires"] = list(dict.fromkeys([*required, *deps]))


def load_profile(
    scenario: str,
    profile: str = "default",
    local: Path | None = None,
    selected: list[str] | None = None,
) -> list[str]:
    data = _read(DEFAULT)
    if set(data) != {"version", "base", "scenarios", "profiles"}:
        raise ValueError("Estrutura de perfil inválida.")
    if type(data["version"]) is not int or data["version"] != 1:
        raise ValueError("Versão de perfil incompatível.")
    if scenario not in data["scenarios"] or profile not in data["profiles"]:
        raise ValueError("Cenário ou perfil desconhecido.")
    modules = {name: {} for name in MODULES}
    for layer in (data["base"], data["scenarios"][scenario], data["profiles"][profile]):
        _merge(modules, layer)
    if local is not None:
        _merge(modules, _read(local))
    if TypeAdapter is not None:
        TypeAdapter(dict[str, Module]).validate_python(modules, strict=True)

    ordered = []
    visiting = set()

    def visit(name):
        if name not in modules or not modules[name].get("enabled", False):
            raise ValueError("Módulo solicitado ou dependência indisponível.")
        if name in visiting:
            raise ValueError(f"Dependência circular em {name}.")
        if name in ordered:
            return
        visiting.add(name)
        for dependency in modules[name].get("requires", []):
            visit(dependency)
        visiting.remove(name)
        ordered.append(name)

    if selected is None:
        selected = [name for name in modules if modules[name].get("enabled")]
    for name in selected:
        visit(name)
    return ordered
