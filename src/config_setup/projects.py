"""Cadastro local de pastas, em ordem de uso, sem descoberta automática."""

import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import files, ui

USAGE = (
    "tl projects [search TEXTO | add PASTA [NOME] | favorite NOME | remove NOME]"
    "  |  tl open NOME"
)


@dataclass
class Project:
    name: str
    path: str
    favorite: bool = False

    def __post_init__(self):
        if (not isinstance(self.name, str) or not self.name.strip() or not self.name.isprintable()
                or not isinstance(self.path, str) or not self.path.isprintable()
                or not Path(self.path).is_absolute() or not isinstance(self.favorite, bool)):
            raise ValueError("Nome ou caminho de projeto inválido.")


def _registry():
    return files._checked(Path.home(), ".config-setup/projects.json", internal=True)


def load() -> list[Project]:
    path = _registry()
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            raise ValueError
        return [Project(**row) for row in rows]
    except FileNotFoundError:
        return []
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Cadastro inválido. Revise {path}.") from exc


def _save(items):
    path = _registry()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with NamedTemporaryFile("w", dir=path.parent, delete_on_close=False, encoding="utf-8") as f:
        json.dump([asdict(item) for item in items], f, indent=2, ensure_ascii=False)
        f.close()
        Path(f.name).replace(path)


def search(items, query):
    return [item for item in items if query.casefold() in item.name.casefold()
            or query.casefold() in item.path.casefold()]


def branch(folder):
    head = Path(folder) / ".git" / "HEAD"
    try:
        if head.is_file() and not head.is_symlink():
            with head.open("rb") as stream:
                line = stream.readline(1024).decode().strip()
            if line.startswith("ref: refs/heads/") and line.isprintable():
                return line.removeprefix("ref: refs/heads/")
    except (OSError, UnicodeError):
        pass
    return ""


def _find(items, name):
    for item in items:
        if item.name.casefold() == name.casefold():
            return item
    raise ValueError("Projeto desconhecido. Consulte tl projects." + ui.suggest(name, [p.name for p in items]))


def _open(item):
    folder = Path(item.path)
    if not folder.is_dir():
        raise ValueError("Pasta indisponível. Confira o cadastro em tl projects.")
    try:
        result = subprocess.run(["nvim", "--", "."], cwd=folder)
    except FileNotFoundError as exc:
        raise ValueError("Neovim indisponível. Verifique nvim no PATH.") from exc
    if result.returncode == 0:
        # Uma sessão longa pode coincidir com outro cadastro.
        items = load()
        for current in items:
            if (current.name, current.path) == (item.name, item.path):
                items.remove(current)
                _save([current, *items])
                break
    return result.returncode


def run(args: list[str], screen) -> int:
    try:
        items = load()
        match args:
            case ["projects"] | ["projects", "search", _]:
                matches = search(items, args[2] if len(args) == 3 else "")
                if not matches:
                    screen.note("Nenhum projeto. Cadastre com tl projects add PASTA [NOME].")
                for item in matches:
                    label = ("* " if item.favorite else "") + item.name
                    ref = branch(item.path)
                    screen.field(label, item.path + (f"  [{ref}]" if ref else ""))
                return 0
            case ["open", name]:
                return _open(_find(items, name))
            case ["projects", "add", folder, *alias] if len(alias) <= 1:
                if not folder.strip():
                    raise ValueError("Informe uma pasta.")
                path = Path(folder).expanduser().resolve()
                if not path.is_dir():
                    raise ValueError("Escolha uma pasta existente.")
                item = Project(alias[0].strip() if alias else path.name, str(path))
                if any(p.name.casefold() == item.name.casefold() or Path(p.path) == path
                       for p in items):
                    raise ValueError("Nome ou pasta já cadastrado.")
                items.insert(0, item)
                message = "Projeto cadastrado"
            case ["projects", "favorite", name]:
                item = _find(items, name)
                item.favorite = not item.favorite
                message = "Favoritado" if item.favorite else "Removido dos favoritos"
            case ["projects", "remove", name]:
                item = _find(items, name)
                items.remove(item)
                message = "Cadastro removido"
            case _:
                screen.error(USAGE, usage=True)
                return 2
        _save(items)
        screen.field(message, item.name)
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        screen.error(str(exc))
        return 1
