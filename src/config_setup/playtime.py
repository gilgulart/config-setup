"""Animações horizontais de Tothless e Snow percorrendo toda a largura do terminal."""

import math
import os
import random
import shutil
import sys
import time
from contextlib import ExitStack

from . import cat_art, player, ui

HEIGHT = 26
GROUND = 24
SCENES = ("chase", "leapfrog", "spark", "stroll", "zoomies", "carry")
TITLES = {
    "chase": "Caça à cauda",
    "leapfrog": "Salto acrobático",
    "spark": "Caça à fagulha",
    "stroll": "Passeio em dupla",
    "zoomies": "Disparada espoleta",
    "carry": "Carona tranquila",
}


def _dust(canvas: list[list[str]], x: int, y: int) -> None:
    for dx, dy in ((0, 0), (-2, -1), (1, -1)):
        px, py = x + dx, y + dy
        if 0 <= px < len(canvas[0]) and 0 <= py < len(canvas):
            canvas[py][px] = "z"


def _spark(canvas: list[list[str]], x: int, y: int, tick: int) -> None:
    h, w = len(canvas), len(canvas[0])
    # Brilho central + rastro suave na cor de destaque do tema.
    trail = ((-3, 1, "z"), (-2, 0, "x"), (-1, 0, "x"), (0, 0, "y"))
    if tick % 2 == 0:
        trail += ((0, -1, "x"), (0, 1, "x"), (1, 0, "x"))
    for dx, dy, ch in trail:
        px, py = x + dx, y + dy
        if 0 <= px < w and 0 <= py < h:
            canvas[py][px] = ch


def frame(scene: str, index: int, count: int, width: int) -> tuple[str, ...]:
    """Compõe um quadro (HEIGHT × width) de travessia horizontal completa."""
    canvas = [["."] * width for _ in range(HEIGHT)]
    t = index / max(1, count - 1)
    gait_snow = (index // 2) % 4
    gait_toth = index % 4

    if scene == "chase":
        snow_x = round(-27 + (width + 54) * t)
        snow_bob = 1 if gait_snow in (1, 3) else 0
        cat_art.stamp(canvas, snow_x, GROUND - 16 - snow_bob, cat_art.SNOW_WALK[gait_snow])

        pounce_phase = (t * 2.6) % 1.0
        leaping = 0.45 <= pounce_phase <= 0.78
        leap_u = (pounce_phase - 0.45) / 0.33 if leaping else 0.0
        lift = round(4 * math.sin(leap_u * math.pi)) if leaping else (gait_toth in (0, 3))
        toth_x = snow_x - 20 + round(3 * math.sin(t * math.tau * 2))
        sprite = cat_art.TOTH_POUNCE[index % 2] if leaping else cat_art.TOTH_RUN[gait_toth]
        cat_art.stamp(canvas, toth_x, GROUND - 10 - lift, sprite)
        if leaping and leap_u < 0.25:
            _dust(canvas, toth_x + 2, GROUND - 1)

    elif scene == "leapfrog":
        snow_x = round(-27 + (width + 32) * t)
        snow_bob = 1 if gait_snow in (1, 3) else 0
        vault_start, vault_end = 0.28, 0.68
        vaulting = vault_start <= t <= vault_end
        snow_bank = cat_art.SNOW_LOOKUP if vaulting else cat_art.SNOW_WALK
        cat_art.stamp(canvas, snow_x, GROUND - 16 - snow_bob, snow_bank[gait_snow])

        # Tothless vem atrás, acelera, salta em arco por cima do Snow e dispara à frente.
        if t < vault_start:
            u = t / vault_start
            toth_x = round(snow_x - 24 + 14 * u)
            lift = 1 if gait_toth in (0, 3) else 0
            sprite = cat_art.TOTH_RUN[gait_toth]
        elif vaulting:
            u = (t - vault_start) / (vault_end - vault_start)
            toth_x = round(snow_x - 10 + 36 * u)
            lift = round(14 * math.sin(u * math.pi))
            stage = min(3, int(u * 4))
            sprite = cat_art.TOTH_VAULT[stage]
            if u < 0.15:
                _dust(canvas, snow_x - 6, GROUND - 1)
        else:
            u = (t - vault_end) / (1.0 - vault_end)
            toth_x = round(snow_x + 26 + 22 * u)
            lift = 1 if gait_toth in (0, 3) else 0
            sprite = cat_art.TOTH_RUN[gait_toth]
            if u < 0.15:
                _dust(canvas, toth_x + 2, GROUND - 1)
        cat_art.stamp(canvas, toth_x, GROUND - 10 - lift, sprite)

    elif scene == "spark":
        spark_x = round(-4 + (width + 58) * t)
        spark_y = round(14 - 4 * math.sin(t * math.tau * 2.2))
        _spark(canvas, spark_x, spark_y, index)

        toth_x = spark_x - 19 + round(2 * math.sin(t * math.tau * 3))
        high = spark_y <= 12
        low = spark_y >= 16
        if high:
            sprite = cat_art.TOTH_POUNCE[index % 2]
            toth_y = GROUND - 12 - (index % 2)
        elif low:
            sprite = cat_art.TOTH_STALK[(index // 2) % 2]
            toth_y = GROUND - 8
        else:
            sprite = cat_art.TOTH_RUN[gait_toth]
            toth_y = GROUND - 10 - (1 if gait_toth in (0, 3) else 0)
        cat_art.stamp(canvas, toth_x, toth_y, sprite)

        snow_x = toth_x - 32
        snow_bob = 1 if gait_snow in (1, 3) else 0
        cat_art.stamp(canvas, snow_x, GROUND - 16 - snow_bob, cat_art.SNOW_WALK[gait_snow])

    elif scene == "stroll":
        # Travessia direita → esquerda, variando a direção na tela.
        snow_x = round(width + 4 - (width + 52) * t)
        snow_bob = 1 if gait_snow in (1, 3) else 0
        cat_art.stamp(
            canvas, snow_x, GROUND - 16 - snow_bob, cat_art.SNOW_WALK[gait_snow], flip_x=True
        )

        hop_wave = max(0.0, math.sin(t * math.tau * 2.5))
        lift = round(3 * (hop_wave**2))
        toth_x = snow_x - 20 + round(2 * math.cos(t * math.tau * 2))
        sprite = cat_art.TOTH_POUNCE[0] if lift >= 2 else cat_art.TOTH_RUN[gait_toth]
        cat_art.stamp(canvas, toth_x, GROUND - 10 - lift, sprite, flip_x=True)

    elif scene == "zoomies":
        # Encontro cruzado: Snow caminha tranquilo → enquanto Tothless dispara ← saltando sobre ele!
        snow_x = round(-27 + (width + 30) * t)
        snow_bob = 1 if gait_snow in (1, 3) else 0
        cat_art.stamp(canvas, snow_x, GROUND - 16 - snow_bob, cat_art.SNOW_WALK[gait_snow])

        toth_x = round(width + 6 - (width + 24) * t)
        # Eleva em arco suave quando passa acima do Snow no centro
        dist = abs((toth_x + 8) - (snow_x + 13))
        if dist < 20:
            lift = round(13 * math.cos((dist / 20) * (math.pi / 2)))
            sprite = cat_art.TOTH_VAULT[1 if dist < 8 else 0]
            y_off = GROUND - 10 - lift
        else:
            lift = 1 if index % 2 == 0 else 0
            sprite = cat_art.TOTH_ZOOM[index % 2]
            y_off = GROUND - 9 - lift
            if index % 2 == 0:
                _dust(canvas, toth_x + 16, GROUND - 1)
        cat_art.stamp(canvas, toth_x, y_off, sprite, flip_x=True)

    elif scene == "carry":
        snow_x = round(-30 + (width + 34) * t)
        snow_bob = 1 if gait_snow in (1, 3) else 0
        sprite = cat_art.SNOW_CARRY[gait_snow]
        # Piscada suave do filhote no meio da travessia.
        if 0.44 <= t <= 0.52:
            sprite = tuple(row.replace("Gk", "kk") for row in sprite)
        cat_art.stamp(canvas, snow_x, GROUND - 17 - snow_bob, sprite)

    else:
        raise ValueError(f"Cena horizontal desconhecida: {scene}")

    return tuple("".join(row) for row in canvas)


def _repaint_rows(lines: list[str], previous: list[str], top: int) -> str:
    changes = []
    for i, line in enumerate(lines):
        if previous and line == previous[i]:
            continue
        changes.append(f"\033[{top + i};1H{line}\033[K")
    return "".join(changes)


def play(wait, *, demo: bool = False, scene: str | None = None) -> bool:
    """Reproduz a animação horizontal de abertura na tela alternativa."""
    size = shutil.get_terminal_size()
    if (
        size.columns < 40
        or size.lines < 15
        or os.getenv("TOTHLESS_MOTION") == "off"
        or not sys.stdout.isatty()
        or "NO_COLOR" in os.environ
    ):
        return False

    width = max(40, size.columns - 1)
    art_rows = HEIGHT // 2  # 13 linhas no terminal
    top = max(1, (size.lines - art_rows) // 2 + 1)

    with ExitStack() as stack:
        if not player._enable_vt(stack):
            return False
        stack.callback(print, "\033[0m\033[?25h\033[?1049l", end="", flush=True)
        print("\033[?1049h\033[?25l\033[2J", end="", flush=True)

        screen = ui.Screen(True)
        colors = cat_art.palette(screen.theme)
        sequence = (
            SCENES
            if demo
            else ((scene,) if scene in SCENES else (random.choice(SCENES),))
        )
        steps = 60
        interval = 0.038

        for idx, name in enumerate(sequence, 1):
            previous: list[str] = []
            if demo:
                caption = (
                    screen.ink(f"{idx}/{len(sequence)}", "accent", bold=True)
                    + screen.ink("  ·  ", "border")
                    + screen.ink(TITLES[name], "text")
                    + screen.ink("   ·   Qualquer tecla para sair", "muted")
                )
                pad = max(0, (width - ui.width(caption)) // 2)
                cap_row = min(size.lines, top + art_rows + 1)
                print(f"\033[{cap_row};1H{' ' * pad}{caption}\033[K", end="", flush=True)

            start = time.monotonic()
            for i in range(steps):
                if shutil.get_terminal_size() != size:
                    return True
                grid = frame(name, i, steps, width)
                lines = cat_art.render_halfblocks(grid, colors, bg=None)
                output = _repaint_rows(lines, previous, top)
                if output:
                    print(output, end="", flush=True)
                previous = lines
                if wait(max(0.0, start + (i + 1) * interval - time.monotonic())):
                    return True
            if demo and idx < len(sequence):
                if wait(0.18):
                    return True
    return True
