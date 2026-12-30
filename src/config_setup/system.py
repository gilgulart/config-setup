import platform
import re
import sys
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class System:
    scenario: str
    arch: str

    @property
    def supported(self) -> bool:
        return self.scenario in {"ubuntu", "windows", "wsl"} and self.arch == "x86_64"


def _scenario() -> str:
    system = platform.system()
    if system == "Windows":
        if hasattr(sys, "getwindowsversion") and sys.getwindowsversion().product_type != 1:
            return "unsupported"
        parts = platform.version().split(".")
        if len(parts) >= 3 and parts[2].isdigit() and int(parts[2]) >= 22000:
            return "windows"
    if system == "Linux":
        try:
            info = platform.freedesktop_os_release()
        except OSError:
            return "unsupported"
        if info.get("ID") == "ubuntu" and info.get("VERSION_ID") == "24.04":
            kernel = platform.release().lower()
            if "wsl2" in kernel:
                return "wsl"
            if "microsoft" not in kernel:
                return "ubuntu"
    return "unsupported"


def detect() -> System:
    arch = platform.machine().lower()
    return System(_scenario(), "x86_64" if arch == "amd64" else arch)


def wsl_command(distro: str, args: list[str]) -> list[str]:
    if not re.fullmatch(r"[\w][\w.-]*", distro):
        raise ValueError("Nome de distribuição inválido.")
    try:
        data = subprocess.run(
            ["wsl.exe", "--list", "--quiet"],
            capture_output=True,
            check=True,
            timeout=10,
        ).stdout
        names = data.decode("utf-16-le" if b"\0" in data else "utf-8-sig")
    except (OSError, subprocess.SubprocessError, UnicodeError) as exc:
        raise ValueError("Verifique se o WSL2 e o Ubuntu estão instalados.") from exc
    if distro not in names.lstrip("\ufeff").splitlines():
        raise ValueError("Distribuição ausente. Consulte wsl.exe --list --verbose.")
    return ["wsl.exe", "--distribution", distro, "--exec", *args]
