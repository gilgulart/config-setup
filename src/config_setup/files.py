"""Prévia, aplicação atômica por arquivo e recuperação pelo manifesto local."""

import hashlib
import json
import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

_STORE = ".config-setup"


@dataclass(frozen=True)
class Change:
    path: str
    before: str | None
    content: bytes | None = field(repr=False)
    conflict: bool
    home: Path
    restore_state: tuple[bool, str | None] | None = None

    @property
    def changed(self):
        return self.before != _digest(self.content)


def _digest(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def _checked(home, relative, *, internal=False):
    path = Path(relative)
    if (
        not path.parts
        or path.anchor
        or ".." in path.parts
        or (not internal and path.parts[0].casefold() == _STORE)
        or any(":" in part or part.endswith((" ", ".")) for part in path.parts)
    ):
        raise ValueError(f"Caminho inválido: {relative}")
    current = home
    for part in path.parts:
        current /= part
        if current.is_symlink() or current.is_junction():
            raise ValueError(f"Link inesperado: {relative}")
    if current.exists() and not current.is_file():
        raise ValueError(f"Arquivo esperado: {relative}")
    return current


def _read(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def _state(home):
    data = _read(_checked(home, f"{_STORE}/state.json", internal=True))
    return json.loads(data) if data is not None else {}


def _merge(current, content, block):
    if not re.fullmatch(r"[\w.-]+", block):
        raise ValueError("Nome de bloco inválido")
    start = f"# >>> config-setup {block} >>>".encode()
    end = f"# <<< config-setup {block} <<<".encode()
    newline = b"\r\n" if b"\r\n" in current else b"\n"
    body = newline.join((start, content.rstrip(b"\r\n"), end))
    lines = current.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == start]
    ends = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == end]
    if not starts and not ends:
        separator = newline if current and not current.endswith(b"\n") else b""
        return current + separator + body + newline, False
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise ValueError(f"Bloco ambíguo: {block}")
    lines[starts[0] : ends[0] + 1] = [body + newline]
    return b"".join(lines), True


def preview(home: Path, path: str, content: bytes, block: str | None = None) -> Change:
    home = home.resolve(strict=True)
    target = _checked(home, path)
    path = target.relative_to(home).as_posix()
    current = _read(target)
    before = _digest(current)
    state = _state(home)
    conflict = state.get(path) != before
    if block is not None:
        content, exists = _merge(current or b"", content, block)
        if path not in state and not exists:
            conflict = False
    return Change(path, before, content, conflict and before != _digest(content), home)


def _atomic(path, data, check=None):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if check:
            check()
        os.replace(handle.name, path)
    finally:
        Path(handle.name).unlink(missing_ok=True)


def _verify(home, change):
    target = _checked(home, change.path)
    data = _read(target)
    if change.home != home or _digest(data) != change.before:
        raise ValueError(f"Destino alterado após a prévia: {change.path}")
    return data


def apply(home, changes, *, approved=(), backup_id=None):
    home = home.resolve(strict=True)
    changes = list(changes)
    if len({Path(c.path) for c in changes}) != len(changes):
        raise ValueError("Destino repetido")
    for change in changes:
        _verify(home, change)
        if change.conflict and change.path not in approved:
            raise ValueError(f"Conflito: {change.path}")
    pending = [c for c in changes if c.changed]
    if not pending:
        return None

    state = _state(home)
    root = home / _STORE
    root.mkdir(mode=0o700, exist_ok=True)
    if os.name == "posix" and root.stat().st_mode & 0o077:
        raise ValueError("Diretório de backups sem permissões privadas")
    if backup_id is None:
        backup_id = uuid4().hex
    elif not re.fullmatch("[a-f0-9]{32}", backup_id):
        raise ValueError("Identificador inválido")
    folder = root / backup_id
    folder.mkdir(mode=0o700)
    manifest = []
    for index, change in enumerate(pending):
        data = _verify(home, change)
        if data is not None:
            _atomic(folder / str(index), data)
        previous = (change.path in state, state.get(change.path))
        manifest.append([change.path, change.before, _digest(change.content), previous])
    _atomic(folder / "manifest.json", json.dumps(manifest).encode())

    try:
        for change in pending:
            target = home / change.path
            if change.content is None:
                _verify(home, change)
                target.unlink()
            else:
                _atomic(target, change.content, lambda: _verify(home, change))
            if _read(_checked(home, change.path)) != change.content:
                raise OSError(f"Falha ao verificar: {change.path}")
            if change.restore_state is None:
                state[change.path] = _digest(change.content)
            elif change.restore_state[0]:
                state[change.path] = change.restore_state[1]
            else:
                state.pop(change.path, None)
            _atomic(root / "state.json", json.dumps(state).encode())
    except (ValueError, OSError, KeyboardInterrupt) as exc:
        exc.add_note(f"Backup: {backup_id}")
        raise
    return backup_id


def preview_restore(home, backup_id):
    if not re.fullmatch("[a-f0-9]{32}", backup_id):
        raise ValueError("Identificador de backup inválido")
    home = home.resolve(strict=True)

    def read_backup(name):
        relative = f"{_STORE}/{backup_id}/{name}"
        return _checked(home, relative, internal=True).read_bytes()

    changes = []
    manifest = json.loads(read_backup("manifest.json"))
    for index, entry in enumerate(manifest):
        path, original, applied, *metadata = entry
        # Older backups cannot establish ownership. Default to unmanaged.
        previous = tuple(metadata[0]) if metadata else (False, None)
        data = None if original is None else read_backup(index)
        if _digest(data) != original:
            raise ValueError(f"Backup corrompido: {path}")
        before = _digest(_read(_checked(home, path)))
        conflict = before not in (original, applied)
        changes.append(Change(path, before, data, conflict, home, previous))
    return changes


def restore(home, backup_id, changes, *, approved=()):
    expected = preview_restore(home, backup_id)
    if list(changes) != expected:
        raise ValueError("Prévia de restauração desatualizada")
    return apply(home, expected, approved=approved)
