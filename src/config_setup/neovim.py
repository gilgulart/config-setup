"""Instala o pacote oficial do Neovim para Linux x86_64."""

import hashlib
import json
import os
import re
import shutil
import tarfile
import tempfile
from contextlib import ExitStack
from http.client import HTTPException
from pathlib import Path
from urllib.request import urlopen

_TAG = "v0.11.5"
_ROOT = "nvim-linux-x86_64"
_ASSET = f"{_ROOT}.tar.gz"
_RELEASE = f"https://api.github.com/repos/neovim/neovim/releases/tags/{_TAG}"
_DOWNLOAD = f"https://github.com/neovim/neovim/releases/download/{_TAG}/{_ASSET}"


def _digest() -> str:
    with urlopen(_RELEASE, timeout=30) as response:
        release = json.load(response)
    assets = release.get("assets") if isinstance(release, dict) else None
    if isinstance(assets, list):
        for asset in assets:
            if isinstance(asset, dict) and asset.get("name") == _ASSET:
                digest = asset.get("digest")
                if isinstance(digest, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
                    return digest.removeprefix("sha256:")
    raise ValueError("SHA-256 oficial do Neovim indisponível.")


def install_neovim() -> None:
    local = Path.home() / ".local"
    link = local / "bin/nvim"
    if link.exists() or link.is_symlink():
        raise ValueError(f"Destino do Neovim já existe: {link}")
    root = local / "share/config-setup"
    for parent in (local, local / "share", root, link.parent):
        if parent.is_symlink() or parent.is_junction():
            raise ValueError(f"Diretório simbólico recusado: {parent}")
    try:
        expected = _digest()
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        with ExitStack() as rollback:
            stage = Path(tempfile.mkdtemp(prefix=f"nvim-{_TAG}-", dir=root))
            rollback.callback(shutil.rmtree, stage)
            with tempfile.TemporaryFile(dir=stage) as package:
                with urlopen(_DOWNLOAD, timeout=60) as response:
                    shutil.copyfileobj(response, package)
                package.seek(0)
                if hashlib.file_digest(package, "sha256").hexdigest() != expected:
                    raise ValueError("SHA-256 do Neovim divergente.")
                package.seek(0)
                with tarfile.open(fileobj=package, mode="r:gz") as archive:
                    archive.extractall(stage, filter="data")
            binary = stage / _ROOT / "bin/nvim"
            if not binary.is_file() or not os.access(binary, os.X_OK):
                raise ValueError("Executável do Neovim ausente ou inválido.")
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(binary)
            rollback.pop_all()
    except (OSError, HTTPException, EOFError, tarfile.TarError, json.JSONDecodeError) as exc:
        raise ValueError(f"Falha ao instalar Neovim {_TAG}.") from exc
