"""Auxiliar autônomo executado com Python isolado, sem importar o CLI em uso."""
import base64
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import sysconfig
import zipfile
from email.parser import BytesParser
from pathlib import Path

VERSION = r"(?:0|[1-9]\d{0,6})\.(?:0|[1-9]\d{0,6})\.(?:0|[1-9]\d{0,6})"
LIMIT = 16 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def info(version):
    require(re.fullmatch(VERSION, version), "Versão inválida.")
    return f"tothless-{version}.dist-info"


def wheel_code(data):
    with zipfile.ZipFile(io.BytesIO(data)) as wheel:
        rows = {n: digest(wheel.read(n)) for n in sorted(wheel.namelist())
                if n.startswith("config_setup/")}
    return digest(json.dumps(rows, sort_keys=True).encode())


def unpack(data, version, destination=None):
    prefix = info(version) + "/"
    required = {"config_setup/__main__.py", "config_setup/__init__.py", "config_setup/cli.py",
                prefix + "WHEEL", prefix + "METADATA", prefix + "RECORD", prefix + "entry_points.txt"}
    with zipfile.ZipFile(io.BytesIO(data)) as wheel:
        names = wheel.namelist()
        require(required <= set(names) and len(set(n.casefold() for n in names)) == len(names),
                "Wheel incompleto ou com nomes repetidos.")
        require(sum(item.file_size for item in wheel.infolist()) <= LIMIT, "Wheel muito grande.")
        for name in names:
            require(name.startswith(("config_setup/", prefix))
                    and all(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", part)
                            and not part.endswith(".") and not os.path.isabs(part)
                            for part in name.split("/"))
                    and "__pycache__" not in name and not name.endswith((".pyc", ".pth")),
                    "Caminho inválido no wheel.")
        metadata = BytesParser().parsebytes(wheel.read(prefix + "METADATA"))
        require(metadata["Name"] == "tothless" and metadata["Version"] == version
                and metadata["Requires-Python"] == ">=3.12" and sys.version_info >= (3, 12)
                and b"Tag: py3-none-any" in wheel.read(prefix + "WHEEL")
                and wheel.read(prefix + "entry_points.txt").splitlines() ==
                [b"[console_scripts]", b"tothless = config_setup.cli:main"],
                "Metadados ou lançador incompatíveis.")
        rows = csv.reader(io.StringIO(wheel.read(prefix + "RECORD").decode()))
        seen = set()
        for name, checksum, size in rows:
            require(name in names and name not in seen, "RECORD inválido.")
            seen.add(name)
            raw = wheel.read(name)
            if name != prefix + "RECORD":
                encoded = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).rstrip(b"=")
                require(checksum == "sha256=" + encoded.decode() and size == str(len(raw)),
                        "Conteúdo divergente do RECORD.")
            if destination:
                path = destination / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as out:
                    out.write(raw)
        require(seen == set(names), "RECORD incompleto.")
        notes = "config_setup/CHANGELOG.md"
        return wheel.read(notes).decode() if notes in names else ""


def fingerprint(folder, version, *, code_only=False):
    result = {}
    for name in (("config_setup",) if code_only else ("config_setup", info(version))):
        directory = folder / name
        require(directory.is_dir() and not directory.is_symlink() and not directory.is_junction(),
                "Instalação ausente ou com links.")
        for path in sorted(directory.rglob("*")):
            require(not path.is_symlink() and not path.is_junction(), "Link inesperado no pacote.")
            if path.is_file() and "__pycache__" not in path.parts:
                result[path.relative_to(folder).as_posix()] = digest(path.read_bytes())
    return digest(json.dumps(result, sort_keys=True).encode())


def verify(folder, version):
    for flag in ("--version", "--help"):
        code = ("import sys,runpy;sys.path.insert(0,sys.argv.pop(1));"
                "runpy.run_module('config_setup',run_name='__main__')")
        result = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(folder), flag],
                                capture_output=True, timeout=25)
        require(result.returncode == 0 and (flag != "--version" or
                result.stdout.strip() == version.encode()), f"Falha ao testar {version} {flag}.")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def write(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value), encoding="utf8")
    temp.replace(path)


def transaction(root, token):
    require(re.fullmatch("[a-f0-9]{32}", token), "Operação inválida.")
    folder = root / token
    require(not folder.is_symlink() and not folder.is_junction(), "Link em operação.")
    return folder


def execute(job):
    site = Path(sysconfig.get_path("purelib"))
    venv = Path(sys.prefix)
    require(sys.prefix != sys.base_prefix and (venv / ".tothless").is_file()
            and site.resolve().is_relative_to(venv.resolve()), "Ambiente não gerenciado.")
    if job.get("wsl"):
        import platform
        require("wsl2" in platform.release().lower() and platform.machine() == "x86_64"
                and platform.freedesktop_os_release().get("VERSION_ID") == "24.04"
                and platform.freedesktop_os_release().get("ID") == "ubuntu", "WSL incompatível.")
    root = venv.parent / "updates"
    require(not root.is_symlink() and not root.is_junction(), "Pasta de atualização inválida.")
    lock = root / "active"
    previous = root / "previous"
    action = job["action"]
    if action == "pending":
        return {"token": read(lock) if lock.exists() else None}
    if action in ("status", "prepare"):
        installed = list(site.glob("tothless-*.dist-info"))
        require(len(installed) == 1, "Instalação ambígua.")
        current = installed[0].name[9:-10]
        info(current)
        prior = read(previous) if previous.exists() else None
        if lock.exists():
            raise ValueError(f"Operação pendente {read(lock)}. Confira {root}.")
        if action == "status":
            return {"current": current, "previous": prior,
                    "code": fingerprint(site, current, code_only=True)}
    token = job["token"]
    folder = transaction(root, token)
    stage, saved = folder / "stage", folder / "saved"
    if action == "prepare":
        require(current == job["current"], "A versão instalada mudou.")
        new = job["version"]
        info(new)
        require(current != new and not (site / info(new)).exists(),
                "Versão já instalada ou metadados duplicados.")
        root.mkdir(mode=0o700, exist_ok=True)
        with lock.open("x") as handle:
            json.dump(token, handle)
        try:
            folder.mkdir(mode=0o700)
            stage.mkdir()
            saved.mkdir()
            before = fingerprint(site, current)
            verify(site, current)
            if job.get("data"):
                data = base64.b64decode(job["data"], validate=True)
                require(digest(data) == job["digest"], "Falha na transferência.")
                unpack(data, new, stage)
                def dependencies(base, value):
                    raw = (base / info(value) / "METADATA").read_bytes()
                    return sorted(BytesParser().parsebytes(raw).get_all("Requires-Dist", []))

                require(dependencies(site, current) == dependencies(stage, new),
                        "Dependências mudaram. Revise o novo instalador antes de atualizar.")
            else:
                require(prior and prior["version"] == new, "Sem versão anterior.")
                source = transaction(root, prior["token"]) / "saved"
                require(fingerprint(source, new) == prior["hash"], "Backup alterado.")
                for name in ("config_setup", info(new)):
                    shutil.copytree(source / name, stage / name,
                                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            verify(stage, new)
            write(folder / "plan", dict(old=current, new=new, prior=prior, before=before,
                                        after=fingerprint(stage, new)))
        except BaseException:
            lock.unlink()
            raise
        return {}
    if action == "abort" and not lock.exists():
        return {}
    require(read(lock) == token, "Operação concorrente.")
    if action == "abort" and not (folder / "plan").exists():
        require(not saved.exists() or not any(saved.iterdir()), "Plano de recuperação ausente.")
        lock.unlink()
        return {}
    plan = read(folder / "plan")
    old, new = plan["old"], plan["new"]
    if action == "commit":
        require(fingerprint(stage, new) == plan["after"] and
                fingerprint(site, old) == plan["before"], "Instalação alterada desde a prévia.")
        for name in ("config_setup", info(old)):
            (site / name).rename(saved / name)
        for name in ("config_setup", info(new)):
            (stage / name).rename(site / name)
        verify(site, new)
        write(previous, dict(version=old, token=token, hash=plan["before"],
                             code=fingerprint(saved, old, code_only=True)))
        return {}
    if action == "abort":
        if not (stage / "config_setup").exists() and not (saved / "config_setup").exists():
            raise ValueError("Cópia anterior indisponível. Confira a operação.")
        for name in ("config_setup", info(new)):
            if not (stage / name).exists() and (site / name).exists():
                (site / name).rename(stage / name)
        for name in ("config_setup", info(old)):
            if (saved / name).exists():
                (saved / name).rename(site / name)
        require(fingerprint(site, old) == plan["before"], "Recuperação incompleta.")
        verify(site, old)
        write(previous, plan["prior"])
    elif action == "finish":
        require(fingerprint(site, new) == plan["after"], "Verificação final falhou.")
    else:
        raise ValueError("Operação inválida.")
    lock.unlink()
    return {}


if __name__ == "__main__":
    try:
        print(json.dumps(execute(json.load(sys.stdin))))
    except Exception as error:
        print(json.dumps({"error": str(error) or type(error).__name__}))
