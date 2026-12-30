"""Descoberta, confirmação e coordenação do atualizador do Tothless."""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import uuid
import zipfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.request import urlopen

from . import files, update_worker as worker
from .system import detect, wsl_command

REPO = "gilgulart/config-setup"
CONFIG = ".config/tothless/update.json"
CACHE = ".config/tothless/check.json"


def version(value):
    worker.info(value)
    return tuple(map(int, value.split(".")))


def filename(value):
    return f"tothless-{value}-py3-none-any.whl"


@dataclass(frozen=True)
class Release:
    version: str
    sha: str
    path: Path | None = None
    url: str = ""


def local(folder):
    if not folder:
        return
    for path in folder.glob("tothless-*-py3-none-any.whl"):
        value = path.name.split("-")[1]
        if not re.fullmatch(worker.VERSION, value) or path.name != filename(value):
            continue
        manifest = path.with_suffix(".sha256")
        if not manifest.exists():
            continue
        sha = manifest.read_text(encoding="ascii").strip()
        worker.require(re.fullmatch("[0-9a-f]{64}", sha), f"Manifesto inválido em {manifest}")
        yield Release(value, sha, path)


def remote(repo):
    worker.require(re.fullmatch(r"[\w-]+/[\w.-]+", repo), "Repositório inválido.")
    with urlopen(f"https://api.github.com/repos/{repo}/releases?per_page=100", timeout=8) as response:
        releases = json.load(response)
    choices = []
    for item in releases:
        value = item["tag_name"].removeprefix("v")
        if item["draft"] or item["prerelease"] or not re.fullmatch(worker.VERSION, value):
            continue
        for asset in item["assets"]:
            if asset["name"] != filename(value):
                continue
            url = f"https://github.com/{repo}/releases/download/{item['tag_name']}/{filename(value)}"
            sha = asset.get("digest") or ""
            worker.require(asset["browser_download_url"] == url and
                           re.fullmatch("sha256:[a-f0-9]{64}", sha), "Release sem SHA-256 válido.")
            choices.append(Release(value, sha[7:], url=url))
    return max(choices, key=lambda c: version(c.version), default=None)


def discover(folder, repo):
    choices = {item.version: item for item in local(folder)}
    warning = ""
    if repo:
        try:
            release = remote(repo)
        except OSError as exc:
            release = None
            warning = f"GitHub indisponível ({exc}). Consulta limitada à origem local."
        except (TypeError, KeyError) as exc:
            raise ValueError("Resposta inválida do GitHub.") from exc
        if release:
            local_copy = choices.get(release.version)
            if local_copy and local_copy.sha != release.sha:
                raise ValueError(f"Pacotes divergentes para {release.version}. Confira as origens.")
            choices.setdefault(release.version, release)
    return max(choices.values(), key=lambda c: version(c.version), default=None), warning


def fetch(choice):
    with (choice.path.open("rb") if choice.path else urlopen(choice.url, timeout=25)) as source:
        data = source.read(worker.LIMIT + 1)
    worker.require(len(data) <= worker.LIMIT and worker.digest(data) == choice.sha,
                   "Tamanho ou SHA-256 inválido.")
    try:
        notes = worker.unpack(data, choice.version)
    except (zipfile.BadZipFile, KeyError, RuntimeError) as error:
        raise ValueError("Wheel inválido.") from error
    return data, notes


def request(distro, action, **kwargs):
    # O código do auxiliar já instalado é lido antes da primeira troca.
    code = WORKER
    command = [sys.executable, "-I", "-c", code]
    if distro:
        command = wsl_command(distro, [
            "/bin/bash", "-c",
            'exec "$HOME/.local/share/tothless/venv/bin/python" -I -c "$1"', "tothless", code])
    job = dict(action=action, wsl=bool(distro), **kwargs)
    result = subprocess.run(command, input=json.dumps(job).encode(), capture_output=True,
                            timeout=100)
    worker.require(not result.returncode, f"Auxiliar indisponível em {distro or 'ambiente local'}.")
    reply = json.loads(result.stdout)
    if "error" in reply:
        raise ValueError(f"{distro or 'Local'} · {reply['error']}")
    return reply


WORKER = Path(worker.__file__).read_text(encoding="utf8")


def apply(targets, value, data, progress=print):
    token = uuid.uuid4().hex
    started = []
    payload = dict(token=token, version=value)
    if data:
        payload.update(data=base64.b64encode(data).decode(), digest=worker.digest(data))
    progress(f"Operação {token}")
    try:
        for target, current in targets.items():
            progress(f"Preparando {target or 'ambiente local'}…")
            started.append(target)
            request(target, "prepare", current=current, **payload)
        for target in started:
            progress(f"Aplicando em {target or 'ambiente local'}…")
            request(target, "commit", token=token)
    except (Exception, KeyboardInterrupt) as error:
        pending = []
        for target in reversed(started):
            try:
                request(target, "abort", token=token)
                progress(f"{target or 'Local'} preservado.")
            except Exception as exc:
                pending.append(str(exc))
        if pending:
            raise ValueError(f"Recuperação pendente {token}. {' '.join(pending)}") from error
        raise
    pending = []
    for target in started:
        try:
            request(target, "finish", token=token)
            progress(f"{target or 'Local'} verificado · {value}")
        except Exception as exc:
            pending.append(str(exc))
    if pending:
        raise ValueError(f"Versão aplicada. Finalização pendente {token}. {' '.join(pending)}")


def setting(path):
    raw = files._read(files._checked(Path.home(), path))
    data = json.loads(raw) if raw else {}
    worker.require(isinstance(data, dict), "Configuração de atualização inválida.")
    return data


def save(path, data):
    files._atomic(files._checked(Path.home(), path), json.dumps(data).encode())


def notice(current):
    try:
        cached = setting(CACHE)
        if version(cached["version"]) > version(current):
            return f"tl update · {cached['version']} ({date.fromisoformat(cached['date'])})"
    except (OSError, KeyError, TypeError, ValueError):
        pass
    return ""


def select(opts, windows, tty):
    if not windows:
        worker.require(not (opts.all or opts.distro), "Use --all ou --distro no Windows.")
        return [None]
    both = opts.all
    if not both and not opts.distro:
        if opts.check or not tty:
            return [None]
        answer = input("1 Windows   2 WSL   3 Ambos   Enter cancelar > ").strip()
        if answer == "1":
            return [None]
        if answer not in ("2", "3"):
            return []
        both = answer == "3"
    distro = opts.distro
    if not distro and tty:
        distro = input("Distribuição Ubuntu (consulte wsl.exe --list --quiet) > ").strip()
    worker.require(bool(distro), "Informe --distro NOME.")
    return [None, distro] if both else [distro]


def run(args, screen, *, bootstrap=False):
    if args[:1] == ["changelog"]:
        worker.require(len(args) == 1, "Uso: tl changelog")
        print(Path(__file__).with_name("CHANGELOG.md").read_text(encoding="utf8"))
        return 0
    parser = argparse.ArgumentParser(prog="tl update", allow_abbrev=False)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true")
    group.add_argument("--rollback", action="store_true")
    parser.add_argument("--all", action="store_true", help="Windows e uma distribuição WSL")
    parser.add_argument("--distro")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--dist", type=Path, help="Caminho absoluto da pasta de wheels")
    parser.add_argument("--repo", help="Origem GitHub no formato proprietário/repositório")
    parser.add_argument("--save-source", action="store_true", help="Registrar origens após confirmar")
    try:
        opts = parser.parse_args(args[1:])
    except SystemExit as error:
        return error.code
    if opts.rollback and (opts.repo or opts.dist or opts.save_source):
        raise ValueError("A restauração usa exclusivamente o backup local.")
    system = detect()
    worker.require(system.supported, "Sistema incompatível.")
    tty = sys.stdin.isatty() and sys.stdout.isatty()
    targets = [None] if bootstrap else select(opts, system.scenario == "windows", tty)
    if not targets:
        return 0
    statuses = {t: request(t, "status") for t in targets}
    if opts.rollback:
        versions = {(s["previous"] or {}).get("version") for s in statuses.values()}
        worker.require(None not in versions and len(versions) == 1,
                       "Backup ausente ou versões diferentes. Revise cada destino.")
        worker.require(len({s["previous"]["code"] for s in statuses.values()}) == 1,
                       "Os backups têm conteúdos diferentes. Revise cada destino.")
        value = versions.pop()
        data = None
        screen.field("Origem", "Backup local")
    else:
        config = setting(CONFIG)
        worker.require(isinstance(config.get("dist"), (str, type(None))), "Pasta de atualização inválida.")
        folder = opts.dist or (Path(config["dist"]) if config.get("dist") else None)
        if folder:
            worker.require(folder.is_absolute(), "Use um caminho absoluto para --dist.")
            if not folder.is_dir():
                screen.field("Aviso", f"Pasta local indisponível em {folder}")
        repo = opts.repo or config.get("repo", REPO)
        worker.require(isinstance(repo, str) and re.fullmatch(r"[\w-]+/[\w.-]+", repo),
                       "Use --repo proprietário/repositório.")
        if opts.save_source:
            worker.require(not opts.check and tty, "Salve a origem em uma sessão interativa.")
            if folder and not folder.is_dir():
                raise ValueError("Pasta de pacotes ausente.")
            if input(f"Confiar em {folder or 'sem pasta local'} e {repo}? [s/N] ").lower() != "s":
                return 0
            save(CONFIG, dict(dist=str(folder) if folder else None, repo=repo))
        choice, warning = discover(folder, None if opts.offline else repo)
        if warning:
            screen.field("Aviso", warning)
        if not choice:
            if warning:
                raise ValueError("Consulta incompleta e nenhum pacote local disponível.")
            screen.note("Nenhuma versão publicada nas origens consultadas.")
            return 0
        data, notes = fetch(choice)
        value = choice.version
        screen.field("Origem", choice.path or choice.url)
        if None in targets:
            save(CACHE, dict(version=value, date=date.today().isoformat()))
        if len(targets) > 1:
            for status in statuses.values():
                if status["current"] == value:
                    worker.require(status["code"] == worker.wheel_code(data),
                                   "Mesmo número de versão com conteúdo diferente.")
        if notes:
            print("".join(c for c in notes[:1800] if c.isprintable() or c == "\n"))
    changes = {}
    for target, status in statuses.items():
        current = status["current"]
        change = opts.rollback or version(current) < version(value)
        screen.field(target or system.scenario, f"{current} → {value}" if change else f"{current} (manter)")
        if change:
            changes[target] = current
    if not changes or opts.check:
        return 0
    if len(targets) > 1 and any(version(s["current"]) > version(value) for s in statuses.values()) and not opts.rollback:
        raise ValueError("Um destino já usa uma versão superior. Revise separadamente.")
    worker.require(tty, "Confirme em um terminal interativo.")
    if input("Aplicar as mudanças acima? [s/N] ").strip().lower() != "s":
        return 0
    if screen.styled and os.getenv("TOTHLESS_MOTION") != "off":
        from . import playtime, welcome
        with welcome.interruptible() as wait:
            playtime.play(wait)
    apply(changes, value, data)
    return 0


def register(folder):
    """Registra a pasta do instalador somente se ainda não houver preferência."""
    if not setting(CONFIG):
        save(CONFIG, {"dist": str(Path(folder).resolve()), "repo": REPO})
