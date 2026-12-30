"""Gera os artefatos locais sem publicar ou alterar o índice Git."""
import hashlib
import os
from pathlib import Path
import tomllib
from zipfile import ZipFile, ZIP_DEFLATED

from setuptools.build_meta import build_wheel


def main():
    os.chdir(Path(__file__).resolve().parent)
    version = tomllib.loads(Path("pyproject.toml").read_text())["project"]["version"]
    dist = Path("dist")
    dist.mkdir(exist_ok=True)
    os.environ.setdefault("SOURCE_DATE_EPOCH", "1767225600")
    package = dist / build_wheel(str(dist))
    if package.name != f"tothless-{version}-py3-none-any.whl":
        raise ValueError("Versão ou plataforma inesperada.")
    with ZipFile(package) as z:
        if z.testzip() or "config_setup/CHANGELOG.md" not in z.namelist():
            raise ValueError("Wheel inválido.")
    manifest = package.with_suffix(".sha256")
    manifest.write_text(hashlib.sha256(package.read_bytes()).hexdigest() + "\n", encoding="ascii")
    names = [".gitignore", "README.md", "pyproject.toml", "install.sh", "install.ps1",
             "upgrade.py", "build_release.py"]
    sources = [Path(n) for n in names] + [package, manifest]
    for tree in ("docs", "src/config_setup", "tests"):
        sources.extend(p for p in Path(tree).rglob("*") if p.is_file() and not p.is_symlink()
                       and "__pycache__" not in p.parts and p.suffix not in (".pyc", ".log"))
    with ZipFile(dist / f"tothless-{version}.zip", "w", ZIP_DEFLATED) as archive:
        for path in sources:
            archive.write(path, "tothless/" + path.as_posix())


if __name__ == "__main__":
    main()
