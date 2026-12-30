"""Dependências opcionais do prompt e migração de linhas reconhecidas."""
import hashlib
import io
import json
import re
import shutil
import subprocess
import tarfile
import zipfile
from urllib.request import urlopen

from . import adapters, files, inventory, themes

PREFIX = b"# tothless: "
OTHER = re.compile(rb"(?im)^[^#\r\n]*(oh-my-posh|oh-my-bash|function\s+prompt\b|powerline)")
POSH = re.compile(
    rb'(?i)oh-my-posh(?:\.exe)?\s+init\s+(?:pwsh|powershell)'
    rb'(?:\s+--config\s+(?:"[^"]+"|\x27[^\x27]+\x27|[^\s;|&]+))?\s*\|\s*Invoke-Expression\s*'
)


def profiles(home, windows):
    return adapters.powershell_profiles(home) if windows else [".bashrc"]


def check(home, windows):
    found = []
    for path in profiles(home, windows):
        raw = adapters._read(home, path) or b""
        for line in raw.removeprefix(b"\xef\xbb\xbf").splitlines():
            if not OTHER.search(line):
                continue
            if not windows or not POSH.fullmatch(line.strip()):
                raise ValueError(f"Prompt personalizado em {path}. Inicialização preservada.")
            found.append(path)
    return found


def toggle(data, restore=False):
    bom = b"\xef\xbb\xbf" if data.startswith(b"\xef\xbb\xbf") else b""
    lines = data[len(bom):].splitlines(keepends=True)
    for i, line in enumerate(lines):
        if restore and line.startswith(PREFIX) and POSH.fullmatch(line[len(PREFIX):].strip()):
            lines[i] = line[len(PREFIX):]
        elif not restore and POSH.fullmatch(line.strip()):
            lines[i] = PREFIX + line
    return bom + b"".join(lines)


def asset(repo, name):
    with urlopen(f"https://api.github.com/repos/{repo}/releases/latest", timeout=20) as response:
        meta = json.load(response)
    item = next((a for a in meta.get("assets", []) if a.get("name") == name), {})
    url = item.get("browser_download_url", "")
    if not url.startswith(f"https://github.com/{repo}/releases/download/") or not item.get("digest"):
        raise ValueError(f"Release sem arquivo verificável para {name}.")
    with urlopen(url, timeout=60) as response:
        data = response.read(80 * 1024 * 1024)
    if "sha256:" + hashlib.sha256(data).hexdigest() != item["digest"]:
        raise ValueError(f"Falha na verificação de {name}.")
    return data


def _new(home, path, data, mode):
    dest = files._checked(home, path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as out:
        try:
            out.write(data)
            out.flush()
            dest.chmod(mode)
        except OSError:
            out.close()
            dest.unlink()
            raise
    return dest


def install_starship(home, windows):
    if windows:
        subprocess.run(["winget", "install", "--id", "Starship.Starship", "--exact",
                        "--source", "winget"], check=True)
        inventory.refresh_windows_path()
    else:
        raw = asset("starship/starship", "starship-x86_64-unknown-linux-musl.tar.gz")
        try:
            with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
                entry = next((m for m in archive if m.isfile() and m.name in ("starship", "./starship")), None)
                if not entry or entry.size > 100 * 1024 * 1024:
                    raise ValueError("Binário do Starship ausente ou inválido.")
                binary = archive.extractfile(entry).read()
        except tarfile.TarError as exc:
            raise ValueError("Pacote do Starship inválido.") from exc
        _new(home, ".local/bin/starship", binary, 0o755)
    if not shutil.which("starship") and windows:
        raise ValueError("Reabra o PowerShell e execute tl prompt on novamente.")


def install_font(home, windows):
    raw = asset("ryanoasis/nerd-fonts", "JetBrainsMono.zip")
    name = "JetBrainsMonoNerdFontMono-Regular.ttf"
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            if archive.getinfo(name).file_size > 20 * 1024 * 1024:
                raise ValueError("Fonte grande demais.")
            data = archive.read(name)
    except (KeyError, zipfile.BadZipFile) as exc:
        raise ValueError("Pacote de fontes inválido.") from exc
    folder = "AppData/Local/Microsoft/Windows/Fonts" if windows else ".local/share/fonts"
    dest = _new(home, f"{folder}/{name}", data, 0o644)
    if windows:
        import winreg
        try:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER,
                                  r"Software\Microsoft\Windows NT\CurrentVersion\Fonts") as key:
                label = themes.FONTS[0] + " (TrueType)"
                try:
                    winreg.QueryValueEx(key, label)
                except FileNotFoundError:
                    winreg.SetValueEx(key, label, 0, winreg.REG_SZ, str(dest))
                else:
                    raise ValueError("Fonte já registrada.")
        except (ValueError, OSError):
            dest.unlink()
            raise
    elif shutil.which("fc-cache"):
        subprocess.run(["fc-cache", str(dest.parent)], check=True)
