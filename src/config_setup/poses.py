"""Quadros indexados em pixels quadrados. O índice zero representa o fundo."""

from functools import lru_cache
from importlib.resources import files
from zlib import decompress

WIDTH, HEIGHT = 128, 96
SIZE = WIDTH * HEIGHT
SHORT = (
    0,
    12,
    16,
    18,
    20,
    22,
    24,
    26,
    28,
    30,
    32,
    34,
    36,
    38,
    40,
    42,
    44,
    46,
    48,
    50,
    54,
    58,
    62,
    64,
    79,
)


def palette(theme):
    colors = [
        theme["background"],
        "#E0E6F6",
        "#EEADB0",
        "#FFFAF2",
        "#10142A",
        "#0A1024",
        "#ACBADB",
        "#FFFFFF",
        "#4F95D8",
        "#E79A99",
        "#798ABA",
        "#454E70",
        "#A67086",
        "#525C81",
        "#2A304B",
        "#3ECF8E",
        "#131324",
        "#131629",
        theme["background"],
        theme["accent"],
    ]
    if theme["light"]:
        colors[1], colors[3], colors[6] = "#B8C2D1", "#DDE5F2", "#8799B8"
        colors[11], colors[13], colors[14] = "#202538", "#394055", "#121525"
    return colors


@lru_cache(maxsize=2)
def _strip(scene):
    data = files(__package__).joinpath("assets", "duo", scene + ".z").read_bytes()
    return decompress(data)


def frame(scene: str, elapsed_ms: int, *, short: bool) -> bytes:
    """Escolhe pela posição no relógio, sem acumular atrasos do emulador."""
    strip = _strip(scene)
    elapsed_ms = max(0, elapsed_ms)
    if short and scene != "companions":
        index = min(elapsed_ms // 25, 79)
    elif short:
        index = SHORT[min(elapsed_ms // 80, len(SHORT) - 1)]
    else:
        index = min(elapsed_ms * 16 // 1000, 79)
    return strip[index * SIZE : (index + 1) * SIZE]
