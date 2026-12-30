"""Arte pixel-perfect de Tothless e Snow em meios-blocos quadrados (1×2).

Cada pixel é renderizado em proporção 1:1 no terminal com cores RGB exatas,
sem artefatos de quantização e com fundo transparente opcional para temas
translúcidos ou acrílicos.
"""

from functools import lru_cache
from itertools import groupby

from .ui import rgb

DARK = {
    # Snow — angorá turco branco adulto
    "W": "#FFFEFA",
    "w": "#EFF4FC",
    "d": "#CFD9EC",
    "s": "#9FB0CF",
    "S": "#7B8FB2",
    "p": "#F0A8B2",
    "P": "#C97D8A",
    "B": "#4F95D8",
    "b": "#86C8FF",
    "i": "#101E38",
    "h": "#FFFFFF",
    # Tothless — filhote preto de 3 meses
    "k": "#151B2C",
    "a": "#0C101C",
    "m": "#26304A",
    "l": "#3E4E72",
    "r": "#5F749E",
    "e": "#8B5E72",
    "G": "#3ECF8E",
    "g": "#8CF7C5",
    "n": "#4D5C7A",
}

LIGHT = dict(
    DARK,
    W="#FFFFFF",
    w="#EBF0F8",
    d="#C7D2E5",
    s="#94A6C4",
    S="#617392",
    p="#E695A1",
    P="#BC6B79",
    B="#367CC2",
    b="#6DB1F2",
    i="#0E182B",
    k="#161C2B",
    a="#0C101A",
    m="#273147",
    l="#3D4B66",
    r="#566787",
    e="#9E6A7F",
    G="#24A670",
    g="#6CE3AC",
    n="#485570",
)


def _mix(a: str, b: str, t: float) -> str:
    colors = zip(bytes.fromhex(a[1:]), bytes.fromhex(b[1:]))
    return "#" + bytes(round(x * (1 - t) + y * t) for x, y in colors).hex()


def palette(theme: dict) -> dict[str, str]:
    """Paleta da dupla adaptada ao contraste e ao destaque do tema ativo."""
    base = dict(LIGHT if theme["light"] else DARK)
    accent = theme["accent"]
    base["x"] = accent
    base["y"] = _mix(accent, "#FFFFFF", 0.55 if not theme["light"] else 0.35)
    base["z"] = _mix(theme["muted"], theme["background"], 0.55)
    return base


# Retratos principais: 34 × 22 pixels (34 colunas × 11 linhas no terminal).
# Snow tem 21 px de altura (y=1..21) e Tothless 12 px (y=10..21) -> ~57%.
PORTRAITS: dict[str, tuple[str, ...]] = {
    "companions": (
        "..................................",
        "..............dw......wd..........",
        "..............dwd....dwd..........",
        "..............dpwdwwdwpd..........",
        ".............swpWWWWWWpws.........",
        "............sWWWWWWWWWWWWs........",
        "...........sWWWhiWWWWWhiWWs.......",
        "............dWWbBWWWWWbBWWd.......",
        ".............dWWWWppWWWWds........",
        "..............sdWWWWWWdds....sww..",
        ".....rl...lr..sWWWWWWWWWWd..sWWWw.",
        "....rlelrmel.dWWWWWWWWWWWWd.dWWWwd",
        "....lmkkkkml.dWWWWWWWWWWWWds.dWWds",
        ".r..lmgGkgGkl.sWWWWwwWWWWWWdsdWWds",
        "lm..lmkknkkml.sWWWWdwWWWWWWdsdWWds",
        "lk...lmmkkml..sWWWdswWWWWWWdsdWWds",
        ".lk..lmkkmml..dWWWdswWWWWWds.dWWds",
        ".lm..lkkkmkm..dWWWdsdWWWWds..sWWds",
        "..lm.lkkkmkkl.dWWWdsdWWWWd..sdWWds",
        "...lmkkakmkkl.dWWdssdWWWds.sdWWds.",
        "....lmkkkmkkl.sWWdssdWWWds.sddWds.",
        ".....rmm.rmm..dWWd..dWWds..ssdds..",
    ),
    "groom": (
        "..................................",
        "..................................",
        "............dw......wd............",
        "............dwd....dwd............",
        "............dpwdwwdwpd............",
        "...........swpWWWWWWpws...........",
        "..........sWWWWWWWWWWWWs..........",
        ".........sWWWSSSWWWWSSSWs.........",
        "..........dWWWWWppWWWWWWds........",
        "...........sdWWWWWWWWWWds....sww..",
        "......rl...lr.sWWWWWWWWWWd..sWWWw.",
        ".....rlelrmel.dWWWWWWWWWWWd.dWWWwd",
        ".....lmkkkkml.dWWWWWWWWWWWds.dWWds",
        "..r..lmGGkGGkl.sWWWWwWWWWWWdsdWWds",
        ".lm..lmkknkkml.sWWWWdwWWWWWWddWWds",
        ".lk...lmmkkml..sWWWdswWWWWWWdsWWds",
        "..lk..lmkkmml..dWWWdswWWWWWdsdWWds",
        "..lm..lkkkmkm..dWWWdsdWWWWds.sWWds",
        "...lm.lkkkmkkl.dWWWdsdWWWWd.sdWWds",
        "....lmkkakmkkl.dWWdssdWWWds.sdWWds",
        ".....lmkkkmkkl.sWWdssdWWWds.sddds.",
        "......rmm.rmm..dWWd..dWWds..ssds..",
    ),
    "sleep": (
        "..................................",
        "..................................",
        "..................................",
        "..................................",
        "..................................",
        "..................................",
        "..................................",
        "..................................",
        "...........ssddddddddss...........",
        "........sdwwwwWWWWWWWWwwds........",
        "......sdwWWWWWWWWWWWWWWWWwds......",
        ".....dwWWWWWWWWWWWWWWWWWWWWwd.....",
        "....dwWWWWWWWWwwdd..dw...wdwwd....",
        "...dwWWWWWWWds.....dpwdwwdpwwds...",
        "..dwWWWWds..rl..lr.dWWWWWWWWwds...",
        "..dWWWWd...rlelmel.dWWSSWWSSWds...",
        ".sdWWWd...lmkkkkkml.dWWWppWWds....",
        ".sdWWWds..lmllkllkl..sdWWWWds.....",
        "..sdWWds..lmkkkkkml...sdddds......",
        "...sdWWwds.lmmkkmml.sdwwWWWWwds...",
        "....ssdWWwwddssssddwwWWWWWWWwds...",
        ".......ssssddddddwwwwwwwwddss.....",
    ),
    "limit": (
        "..................................",
        "..................................",
        "..................................",
        "...........dd........dd...........",
        "............dpwdwwdwpd............",
        "............sWWWWWWWWs............",
        "...........sWWSSWWWWSSWs..........",
        "............dWbBWWWWbBWd..........",
        ".............dWWWWppWWds..........",
        "..............sdWWWWWWds.....sww..",
        ".....rl...lr..sWWWWWWWWWWd..sWWWw.",
        "....rlelrmelsdWWWWWWWWWWWWd.dWWWwd",
        "....lmkkkkmlWWdWWWWWWWWWWWds.dWWds",
        ".r..lmgGkgGkl.sWWWWwwWWWWWWdsdWWds",
        "lm..lmkknkkml.sWWWWdwWWWWWWdsdWWds",
        "lk...lmmkkml..sWWWdswWWWWWWdsdWWds",
        ".lk..lmkkmml..dWWWdswWWWWWds.dWWds",
        ".lm..lkkkmkm..dWWWdsdWWWWds..sWWds",
        "..lm.lkkkmkkl.dWWWdsdWWWWd..sdWWds",
        "...lmkkakmkkl.dWWdssdWWWds.sdWWds.",
        "....lmkkkmkkl.sWWdssdWWWds.sddWds.",
        ".....rmm.rmm..dWWd..dWWds..ssdds..",
    ),
}

# Retrato compacto: 24 × 14 pixels (24 colunas × 7 linhas).
MINI_PORTRAIT: tuple[str, ...] = (
    "..........dw....wd......",
    "..........dpwddwpd......",
    ".........sWWWWWWWWs.....",
    "........sWWhiWWhiWWs....",
    ".........dWbBWWbBWWd....",
    "...r..r...dWWppWWds..sw.",
    "...lelmel.sWWWWWWWd.sWWw",
    ".r.lmkkml.dWWWWWWWdsdWWd",
    "lm.lGkkGkl.sWWwwWWWdsdWs",
    ".l.lmkkml..sWWdwWWWdsdWs",
    ".l.lkkmml..dWWdsWWds.sWs",
    "..lmkkmkl..dWWdsWWd.sdWs",
    "...lmkmkl..sWWdsWWdsdWds",
    "....rm.rm..dWd..dWdsdds.",
)

# === Sprites horizontais de perfil (voltados para a direita) ===
# Snow trotando (27 × 16) — 4 fases naturais de passada
SNOW_WALK: tuple[tuple[str, ...], ...] = (
    (
        "..swwS.....................",
        ".sWWWWd...........dw..wd...",
        "sWWWWWWd..........dpwdwpd..",
        "dWWWWWWds........sWWWWWWWs.",
        ".dWWWWWWds.......sWWWWhiWW.",
        "..sWWWWWWds......sWWWWbBWWp",
        "...sdWWWWWds......sdWWWWWd.",
        ".....sWWWWWWddddssWWWWWWd..",
        ".....dWWWWWWWWWWWWWWWWWWd..",
        ".....dWWWWWWWWWWWWWWWWWWs..",
        "......dWWWWWWWWWWWWWWWWd...",
        "......sWWdsssddddssWWWWd...",
        ".....sWWd.sWd.....sWdWWd...",
        "....sWWd...sWd....sW.sWWd..",
        "...sWWd.....sWd..sWd..sWWd.",
        "..sWWd......sWd..sWd...dWWd",
    ),
    (
        "...swwS....................",
        "..sWWWWd...........dw..wd..",
        ".sWWWWWWd..........dpwdwpd.",
        ".dWWWWWWds........sWWWWWWWs",
        "..dWWWWWWds.......sWWWWhiWW",
        "...sWWWWWWds......sWWWWbBWWp",
        "....sdWWWWWds......sdWWWWWd",
        ".....sWWWWWWddddssWWWWWWd..",
        ".....dWWWWWWWWWWWWWWWWWWd..",
        ".....dWWWWWWWWWWWWWWWWWWs..",
        "......dWWWWWWWWWWWWWWWWd...",
        "......sWWdsssddddssWWWWd...",
        "......sWWdsWd.....sWdWWd...",
        ".......sWWdWd.....sWdWWd...",
        ".......sWWd.......sWdWWd...",
        ".......dWWd........dWWd....",
    ),
    (
        "....swwS...................",
        "...sWWWWd..........dw..wd..",
        "..sWWWWWWd.........dpwdwpd.",
        "..dWWWWWWds.......sWWWWWWWs",
        "...dWWWWWWds......sWWWWhiWW",
        "....sWWWWWWds.....sWWWWbBWWp",
        ".....sdWWWWWds.....sdWWWWWd",
        ".....sWWWWWWddddssWWWWWWd..",
        ".....dWWWWWWWWWWWWWWWWWWd..",
        ".....dWWWWWWWWWWWWWWWWWWs..",
        "......dWWWWWWWWWWWWWWWWd...",
        "......dWWssssddddssWdsWd...",
        ".....sWdWWd.......sWWdsWd..",
        "....sWd..sWd.....sWWd..sWd.",
        "...sWd....sWd...sWWd....sWd",
        "..sWd.....dWd...dWWd....sWd",
    ),
    (
        "...swwS....................",
        "..sWWWWd...........dw..wd..",
        ".sWWWWWWd..........dpwdwpd.",
        ".dWWWWWWds........sWWWWWWWs",
        "..dWWWWWWds.......sWWWWhiWW",
        "...sWWWWWWds......sWWWWbBWWp",
        "....sdWWWWWds......sdWWWWWd",
        ".....sWWWWWWddddssWWWWWWd..",
        ".....dWWWWWWWWWWWWWWWWWWd..",
        ".....dWWWWWWWWWWWWWWWWWWs..",
        "......dWWWWWWWWWWWWWWWWd...",
        "......sWWdsssddddssWWWWd...",
        ".....sWWd.sWd.....sWdWWd...",
        ".....sWWd..sWd....sWdWWd...",
        ".....sWd...sWd....sW.sWWd..",
        ".....dWd...sWd....dW..dWWd.",
    ),
)

# Snow olhando para cima enquanto Tothless salta por cima dele
SNOW_LOOKUP: tuple[tuple[str, ...], ...] = tuple(
    (
        frame[0],
        frame[1],
        frame[2],
        frame[3].replace("sWWWWWWWs", "sWWWWhiWs"),
        frame[4].replace("sWWWWhiWW", "sWWWWbBWW"),
        frame[5].replace("sWWWWbBWWp", "sWWWWWWWWp"),
        *frame[6:],
    )
    for frame in SNOW_WALK
)

# Snow levando Tothless no colo/carona com a cabeça erguida (30 × 17)
SNOW_CARRY_HEAD = (
    "..swwS.............dw..wd.....",
    ".sWWWWd............dpwdwpd....",
    "sWWWWWWd..........sWWWWWWWs...",
    "dWWWWWWds.........sWWWWhiWW...",
    ".dWWWWWWds........sWWWWbBWWp..",
    "..sWWWWWWds........sdWWWWWdrlr",
    "...sdWWWWWds......sWWWWWWdmekm",
    ".....sWWWWWWddddsdWWWWWWdmkkGk",
    ".....dWWWWWWWWWWWWWWWWWWdmkkl.",
    ".....dWWWWWWWWWWWWWWWWWWdmkm..",
    "......dWWWWWWWWWWWWWWWWds.l...",
    "......sdWWWWWWWWWWWWWWWd......",
)
SNOW_CARRY_LEGS = (
    (
        "......sWWdsssddddssWWWWd......",
        ".....sWWd.sWd.....sWdWWd......",
        "....sWWd...sWd....sW.sWWd.....",
        "...sWWd.....sWd..sWd..sWWd....",
        "..sWWd......sWd..sWd...dWWd...",
    ),
    (
        "......sWWdsssddddssWWWWd......",
        "......sWWdsWd.....sWdWWd......",
        ".......sWWdWd.....sWdWWd......",
        ".......sWWd.......sWdWWd......",
        ".......dWWd........dWWd.......",
    ),
    (
        "......dWWssssddddssWdsWd......",
        ".....sWdWWd.......sWWdsWd.....",
        "....sWd..sWd.....sWWd..sWd....",
        "...sWd....sWd...sWWd....sWd...",
        "..sWd.....dWd...dWWd....sWd...",
    ),
    (
        "......sWWdsssddddssWWWWd......",
        ".....sWWd.sWd.....sWdWWd......",
        ".....sWWd..sWd....sWdWWd......",
        ".....sWd...sWd....sW.sWWd.....",
        ".....dWd...sWd....dW..dWWd....",
    ),
)
SNOW_CARRY: tuple[tuple[str, ...], ...] = tuple(
    (*SNOW_CARRY_HEAD, *legs) for legs in SNOW_CARRY_LEGS
)

# Tothless correndo / saltitando (16 × 10) — 4 fases ágeis
TOTH_RUN: tuple[tuple[str, ...], ...] = (
    (
        "rl..............",
        ".lm.......rl..r.",
        "..lm......lemlr.",
        "...lm....lmkkkml",
        "...lmm..rmkkkgGk",
        "....lmkkkkkkkmml",
        "....lmkkkkkkkkm.",
        "...lmk.a....akml",
        "..lmk.........lm",
        ".lk............l",
    ),
    (
        ".rl.............",
        "..lm......rl..r.",
        "...lm.....lemlr.",
        "...lm....lmkkkml",
        "....lm..rmkkkgGk",
        "....lmkkkkkkkmml",
        ".....mkkkkkkkkm.",
        ".....lmk..akml..",
        "......lk..lmk...",
        ".......l..lk....",
    ),
    (
        "..rl............",
        "...lm.....rl..r.",
        "...lm.....lemlr.",
        "....lm...lmkkkml",
        "....lm..rmkkkgGk",
        "....lmkkkkkkkmml",
        ".....mkkkkkkkkm.",
        "....lmk....akml.",
        "...lmk......lmk.",
        "..lk.........lk.",
    ),
    (
        ".rl.............",
        "..lm......rl..r.",
        "..lm......lemlr.",
        "...lm....lmkkkml",
        "....lm..rmkkkgGk",
        "....lmkkkkkkkmml",
        "....lmkkkkkkkkm.",
        ".....lmk...akml.",
        ".....lk.....lmk.",
        ".....l.......lk.",
    ),
)

# Tothless agachado em espreita (16 × 8)
TOTH_STALK: tuple[tuple[str, ...], ...] = (
    (
        "................",
        "rl..............",
        ".lm.......rl..r.",
        "..lm.....rlemlr.",
        "...lmm..lmkkkkml",
        "....lmkkkkkkgGkl",
        "...lmkkkkkkkkkml",
        "..lmml......lmml",
    ),
    (
        ".rl.............",
        "..lm............",
        "..lm......rl..r.",
        "...lm....rlemlr.",
        "...lmm..lmkkkkml",
        "....lmkkkkkkgGkl",
        "...lmkkkkkkkkkml",
        "..lmml......lmml",
    ),
)

# Tothless dando bote / patada no ar (16 × 10)
TOTH_POUNCE: tuple[tuple[str, ...], ...] = (
    (
        "..........rl..r.",
        "..........lemlr.",
        "rl.......lmkkkml",
        ".lm.....rmkkkgGk",
        "..lm...lmkkkkmml",
        "...lm.lmkkkkkkml",
        "....lmkkkkkklml.",
        "...lmk.a.....lmk",
        "..lk..........lk",
        "................",
    ),
    (
        ".........rl..r..",
        ".........lemlr..",
        ".rl.....lmkkkml.",
        "..lm...rmkkkgGk.",
        "...lm.lmkkkkmmll",
        "....lmmkkkkkkml.",
        "....lmkkkkkkl...",
        "...lmk......lmk.",
        "..lk.........lk.",
        "................",
    ),
)

# Tothless em salto acrobático sobre o Snow (16 × 10) — silhueta felina clara!
TOTH_VAULT: tuple[tuple[str, ...], ...] = (
    # 0: impulso diagonal para cima
    (
        "..........rl..r.",
        "..........lemlr.",
        ".........lmkkkml",
        "........rmkkkgGk",
        "......rlmkkkkmml",
        ".....lmkkkkkkml.",
        "..rllmkkkkkkl...",
        ".lm..lmk...lk...",
        "lk...lk.........",
        "................",
    ),
    # 1: arco invertido no auge do salto (orelhas, patas e cauda visíveis!)
    (
        "....l....lk.....",
        "...lmk..lmk.....",
        "....lmkkkmml....",
        "rl..lmkkkkkm....",
        ".lm.lmkkkkkmml..",
        "..lmmkkkkkkgGk..",
        "....lmkkkkkkml..",
        ".....rlm..lemlr.",
        "..........rl..r.",
        "................",
    ),
    # 2: mergulho ágil para frente
    (
        "rl..............",
        ".lm.............",
        "..lmk...........",
        "...lmkkmml......",
        "....lmkkkkml....",
        ".....lmkkkkmml..",
        "......rmkkkkgGk.",
        ".......lmkkkkml.",
        ".......lk.lemlr.",
        "..........rl..r.",
    ),
    # 3: aterrissagem leve
    (
        ".rl.............",
        "..lm......rl..r.",
        "...lm.....lemlr.",
        "...lm....lmkkkml",
        "....lm..rmkkkgGk",
        "....lmkkkkkkkmml",
        "....lmkkkkkkkkm.",
        ".....lmk....akml",
        "......lk.....lmk",
        "..............lk",
    ),
)

# Tothless em disparada turbo (zoomies) com orelhas inclinadas (16 × 9)
TOTH_ZOOM: tuple[tuple[str, ...], ...] = (
    (
        "........rl.rl...",
        "........lmlml...",
        "rrllm..lmkkkkml.",
        "....lmrmkkkkgGkl",
        "....lmkkkkkkkkml",
        "...lmkkkkkkkkml.",
        "..lmk........lmk",
        ".lk...........lk",
        "................",
    ),
    (
        "........rl.rl...",
        "........lmlml...",
        ".rrllm.lmkkkkml.",
        "....lmrmkkkkgGkl",
        "....lmkkkkkkkkml",
        "....lmkkkkkkkml.",
        "....lmk....lmk..",
        ".....lk....lk...",
        "................",
    ),
)


def mirror(sprite: tuple[str, ...]) -> tuple[str, ...]:
    """Espelha horizontalmente um sprite para movimento direita → esquerda."""
    return tuple(row[::-1] for row in sprite)


def stamp(
    canvas: list[list[str]],
    x0: int,
    y0: int,
    sprite: tuple[str, ...],
    *,
    flip_x: bool = False,
) -> None:
    """Desenha um sprite na grade respeitando transparência ('.')."""
    height = len(canvas)
    width = len(canvas[0]) if height else 0
    rows = mirror(sprite) if flip_x else sprite
    for j, row in enumerate(rows):
        y = y0 + j
        if not 0 <= y < height:
            continue
        line = canvas[y]
        for i, ch in enumerate(row):
            if ch != ".":
                x = x0 + i
                if 0 <= x < width:
                    line[x] = ch


@lru_cache(maxsize=4096)
def _pair_cell(top: str | None, bottom: str | None, bg: str | None) -> tuple[str, str]:
    """Retorna (prefixo_ansi, glifo) para um par vertical de pixels."""
    if top is None and bottom is None:
        if bg is None:
            return "\033[0m", " "
        return f"\033[48;2;{rgb(bg)}m", " "
    if top is None:
        fg = rgb(bottom)
        if bg is None:
            return f"\033[38;2;{fg};49m", "▄"
        return f"\033[38;2;{fg};48;2;{rgb(bg)}m", "▄"
    if bottom is None:
        fg = rgb(top)
        if bg is None:
            return f"\033[38;2;{fg};49m", "▀"
        return f"\033[38;2;{fg};48;2;{rgb(bg)}m", "▀"
    if top == bottom:
        fg = rgb(top)
        return f"\033[38;2;{fg};49m", "█"
    return f"\033[38;2;{rgb(top)};48;2;{rgb(bottom)}m", "▀"


def render_halfblocks(
    grid: list[str] | tuple[str, ...],
    colors: dict[str, str],
    *,
    bg: str | None = None,
) -> list[str]:
    """Converte uma grade de pixels (altura par) em linhas ANSI de meios-blocos."""
    rows = list(grid)
    if len(rows) % 2:
        rows.append("." * len(rows[0]))
    lines = []
    for top_row, bot_row in zip(rows[::2], rows[1::2]):
        cells = (
            _pair_cell(colors.get(a), colors.get(b), bg)
            for a, b in zip(top_row, bot_row)
        )
        parts = []
        for (prefix, glyph), group in groupby(cells):
            count = sum(1 for _ in group)
            parts.append(prefix + glyph * count)
        lines.append("".join(parts) + "\033[0m")
    return lines


def render_portrait(
    theme: dict,
    scene: str = "companions",
    *,
    cols: int | None = None,
    compact: bool = False,
    bg: str | None = None,
) -> list[str]:
    """Renderiza o retrato quadrado e nítido de Tothless e Snow."""
    sprite = MINI_PORTRAIT if compact else PORTRAITS.get(scene, PORTRAITS["companions"])
    w = len(sprite[0])
    target = w if cols is None else cols
    if target > w:
        left = (target - w) // 2
        right = target - w - left
        sprite = tuple("." * left + row + "." * right for row in sprite)
    elif target < w:
        trim = (w - target) // 2
        sprite = tuple(row[trim : trim + target] for row in sprite)
    return render_halfblocks(sprite, palette(theme), bg=bg)
