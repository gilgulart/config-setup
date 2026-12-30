"""Preferências portáveis revisadas, separadas de dados privados."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import adapters, files

ASSETS = Path(__file__).with_name("assets")
NVM = b'''export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
[ ! -s "$NVM_DIR/nvm.sh" ] || . "$NVM_DIR/nvm.sh"'''
ABNT = b'''function herdr-app {
    if [[ -n "${WAYLAND_DISPLAY:-}" && -r "$HOME/.local/share/config-setup/abnt2.so" ]]; then
        XCOMPOSEFILE="${XCOMPOSEFILE:-/usr/share/X11/locale/pt_BR.UTF-8/Compose}" \\
        LD_PRELOAD="$HOME/.local/share/config-setup/abnt2.so${LD_PRELOAD:+:$LD_PRELOAD}" command herdr-app "$@"
    else
        command herdr-app "$@"
    fi
}'''


def changes(home, target, modules, *, abnt2=False):
    windows = target.scenario == "windows"
    result = []

    def include(source, destination):
        result.append(files.preview(home, destination, (ASSETS / source).read_bytes()))

    if "neovim" in modules:
        base = "AppData/Local/nvim" if windows else ".config/nvim"
        init = (ASSETS / "nvim/init.lua").read_bytes()
        if windows:
            # O cmdpath do nvim-treesitter só converte / para barra invertida
            # quando shellslash está ativo. Configure antes de carregar o lazy.
            init = b"vim.opt.shellslash = true\n\n" + init
        result.append(files.preview(home, f"{base}/init.lua", init))
        include("nvim/lazy-lock.json", f"{base}/lazy-lock.json")
    if "herdr" in modules:
        base = "AppData/Roaming/herdr-app" if windows else ".config/herdr-app"
        for name in ("settings.json", "keys.json", "layouts/main.json",
                     "layouts/terminals.json", "layouts/win98.json"):
            if name == "settings.json" and adapters.herdr_active(home, base):
                continue
            include(f"herdr/{name}", f"{base}/{name}")
    if abnt2 and (target.scenario != "wsl" or "herdr" not in modules):
        raise ValueError("ABNT2 requer Herdr no WSLg.")
    if not windows and ("node" in modules or abnt2):
        check = files.preview(home, ".bashrc", b"")
        current = (home / ".bashrc").read_bytes() if check.before is not None else b""
        current = current.replace(b"\r\n", b"\n")
        managed = current.partition(b"# >>> config-setup shell >>>")[2].partition(
            b"# <<< config-setup shell <<<"
        )[0]
        blocks = []
        if NVM in managed or ("node" in modules and b"nvm.sh" not in current):
            blocks.append(NVM)
        if abnt2 or ABNT in managed:
            blocks.append(ABNT)
        if blocks:
            result.append(files.preview(home, ".bashrc", b"\n".join(blocks), "shell"))
    return result


def check_abnt2(home):
    if not os.getenv("WAYLAND_DISPLAY") or not Path("/mnt/wslg").is_dir():
        raise ValueError("A correção ABNT2 requer WSLg ativo.")
    if not shutil.which("cc"):
        raise ValueError("Instale um compilador C antes de configurar ABNT2.")
    return files.preview(home, ".local/share/config-setup/abnt2.so", b"")


def compile_abnt2(home, expected):
    src = ASSETS / "abnt2"
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / "abnt2.so"
        subprocess.run(["cc", "-fPIC", "-shared", str(src / "xkb_abnt2_shim.c"),
                        f"-Wl,--version-script={src / 'xkb_abnt2_shim.map'}",
                        "-ldl", "-o", str(binary)], check=True)
        result = files.preview(home, expected.path, binary.read_bytes())
        if result.before != expected.before or (result.conflict and not expected.conflict):
            raise ValueError("Destino ABNT2 alterado. Revise o plano.")
        return result
