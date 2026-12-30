"""Gera os artefatos locais sem publicar ou alterar o índice Git."""
import base64
import csv
import hashlib
import io
import os
import tomllib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def _canonical_dep(spec: str) -> str:
    try:
        from packaging.requirements import Requirement

        return str(Requirement(spec))
    except ModuleNotFoundError:
        return spec


def _build_wheel_fallback(dist: Path, project: dict, package_data: list[str]) -> str:
    """Constrói wheel PEP 427 puro-Python determinístico quando bdist_wheel não está disponível."""
    version = project["version"]
    name = project["name"]
    filename = f"{name}-{version}-py3-none-any.whl"
    prefix = f"{name}-{version}.dist-info/"
    src_root = Path("src")
    pkg_dir = src_root / "config_setup"

    files_to_pack: dict[str, bytes] = {}
    for py_file in sorted(pkg_dir.rglob("*.py")):
        if "__pycache__" not in py_file.parts:
            files_to_pack[py_file.relative_to(src_root).as_posix()] = py_file.read_bytes()
    for pattern in package_data:
        for asset in sorted(pkg_dir.glob(pattern)):
            if asset.is_file() and "__pycache__" not in asset.parts and not asset.suffix == ".pyc":
                files_to_pack[asset.relative_to(src_root).as_posix()] = asset.read_bytes()

    meta_lines = [
        "Metadata-Version: 2.4",
        f"Name: {name}",
        f"Version: {version}",
        f"Summary: {project['description']}",
        f"Requires-Python: {project['requires-python']}",
        *(f"Requires-Dist: {_canonical_dep(dep)}" for dep in project["dependencies"]),
        "",
    ]
    files_to_pack[prefix + "METADATA"] = "\n".join(meta_lines).encode("utf-8")
    files_to_pack[prefix + "WHEEL"] = (
        "Wheel-Version: 1.0\n"
        "Generator: tothless-release\n"
        "Root-Is-Purelib: true\n"
        "Tag: py3-none-any\n"
    ).encode("utf-8")
    scripts = project.get("scripts", {})
    ep_lines = ["[console_scripts]", *(f"{k} = {v}" for k, v in scripts.items()), ""]
    files_to_pack[prefix + "entry_points.txt"] = "\n".join(ep_lines).encode("utf-8")
    files_to_pack[prefix + "top_level.txt"] = b"config_setup\n"

    records = []
    timestamp = (2026, 1, 1, 0, 0, 0)
    with ZipFile(dist / filename, "w", ZIP_DEFLATED) as whl:
        for arcname in sorted(files_to_pack):
            data = files_to_pack[arcname]
            info = ZipInfo(arcname, date_time=timestamp)
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            whl.writestr(info, data)
            digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
            records.append((arcname, f"sha256={digest}", str(len(data))))

        rec_buf = io.StringIO()
        writer = csv.writer(rec_buf, lineterminator="\n")
        writer.writerows(records)
        writer.writerow((prefix + "RECORD", "", ""))
        rec_info = ZipInfo(prefix + "RECORD", date_time=timestamp)
        rec_info.compress_type = ZIP_DEFLATED
        rec_info.external_attr = 0o644 << 16
        whl.writestr(rec_info, rec_buf.getvalue().encode("utf-8"))
    return filename


def _build_wheel(dist: Path, config: dict) -> str:
    try:
        from setuptools.build_meta import build_wheel

        return build_wheel(str(dist))
    except (ModuleNotFoundError, SystemExit):
        pkg_data = config.get("tool", {}).get("setuptools", {}).get("package-data", {})
        return _build_wheel_fallback(dist, config["project"], pkg_data.get("config_setup", []))


def main():
    os.chdir(Path(__file__).resolve().parent)
    config = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    version = config["project"]["version"]
    dist = Path("dist")
    dist.mkdir(exist_ok=True)
    os.environ.setdefault("SOURCE_DATE_EPOCH", "1767225600")
    package = dist / _build_wheel(dist, config)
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
