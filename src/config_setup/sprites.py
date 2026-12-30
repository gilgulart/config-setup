"""Quadros originais de Tothless. Cada ponto é transparente."""

PALETTE = {
    "A": (144, 165, 199),
    "B": (44, 150, 234),
    "C": (196, 221, 246),
    "K": (9, 10, 16),
    "S": (91, 108, 136),
    "D": (40, 43, 62),
    "G": (52, 251, 112),
    "L": (156, 255, 169),
    "W": (255, 255, 248),
    "M": (121, 40, 67),
    "P": (255, 126, 161),
}

# Metade esquerda do rosto, espelhada no eixo do focinho.
_HEAD = (
    "..SS........",
    ".SKKSS......",
    ".SKDKKSS...S",
    ".SKDDDKKSSSK",
    ".SKDDDKKKKKK",
    ".SKDDKKKKKKK",
    "..SKKKKKKKKK",
    ".SKKKKKKKKKK",
    "SKKKKKKKKKKK",
    ".SKKKKKKKKKK",
    "SKKKKKKKKKKK",
    "SKKKKKKKKKKK",
    ".SKKKKKKKKKS",
    "SSSSSKKKKKKK",
    "...SKKKKKKKK",
    "..SSSSKKKKKK",
    "......SSKKKK",
    "........SSSS",
)
_EYES = {
    "open": ("..GGG.", ".GGKWK", "GGKKKK", "GGKKKG", ".GGGGL", "..LLL."),
    "squint": ("......", "......", ".GGGGL", "GGKKKG", ".GGGGL", "......"),
    "happy": ("......", "..GG..", ".GGGG.", "GG..GG", "......", "......"),
    "shut": ("......", "......", "......", ".GGGG.", "......", "......"),
    "asleep": ("......", "......", "......", "G....G", ".GGGG.", "......"),
}
_BODY = (
    "......SKKDDKKDDKKS......",
    ".....SKKKDDKKDDKKKS.....",
    "....SKKKKKDDDDKKKKKS....",
    "....SKKKDKKDDKKDKKKS....",
    "....SKKKDKKDDKKDKKKS....",
    ".....SKSSSSKKSSSSKS.....",
    "......SSDSDSSDSDSS......",
)
_TAIL = ("...SSS", "..SKKKS", ".SKKKS", ".SKKS", ".SKKS", "SKKS", "KKS", "SS")
_STAR = (".G.", "GLG", ".G.")


def _frame(scene, pose):
    grid = [["."] * 32 for _ in range(24)]

    def draw(x, y, rows):
        for j, row in enumerate(rows, y):
            for i, color in enumerate(row, x):
                if color != "." and 0 <= i < 32 and 0 <= j < 24:
                    grid[j][i] = color

    def face(x, y, eyes):
        draw(x, y, [line + line[::-1] for line in _HEAD])
        eye = _EYES[eyes]
        draw(x + 4, y + 7, eye)
        draw(x + 14, y + 7, [line[::-1] for line in eye])
        draw(x + 11, y + 12, ("SS",))
        draw(x, y + 14, ("...SS..............SS...",))
        draw(x + 1, y + 15, ("SS..................SS",))

    if scene == "success":
        face(4, 3, "open" if pose == 0 else "happy")
        if pose == 1:
            draw(15, 17, ("PP",))
        if pose >= 2:
            draw(12, 16, ("MMMMMMMM", ".MMMMMM.", "..PPPP..", "...PP..."))
            draw(1, 4 if pose == 2 else 2, _STAR)
            draw(28, 7 if pose == 2 else 5, _STAR)
            if pose == 3:
                draw(5, 1, ("L",))
                draw(30, 10, ("G",))
    elif scene == "peek":
        face(4, 6 - pose, "open")
        for i in range(20, 24):
            grid[i] = ["."] * 32
        draw(0, 18, ("G", ".G", "G.GGGGGGGGGGGGGGGGGGGGGGGGGGGGGG"))
        for x in (6, 21):
            draw(x, 19, (".SSS.", "SKKKS", "KDKDK", ".SSS."))
    elif scene == "sleep":
        draw(12, 11, (".....SSSSSSS", "...SSKKKKKKKSS", "..SKKKKKKKKKKKS",
                      ".SKKKKKKKKKKKKKS", "SKKKKKKKKKKKKKKKS", "SKKKKKKKKKKKKKKKS",
                      "SKKKKKKKKKKKKKKKS", "SKKKKKKKKKKKKKKS"))
        face(0, 4 + min(pose, 2), ("open", "squint", "asleep", "asleep")[pose])
        draw(7, 18, (".................SKKKS", "..............SSSKKKKS",
                     "..SSSSSSSSSSSSKKKKKKS", ".SKKKKKKKKKKKKKKKKKS",
                     "..SSSSSSSSSSSSSSSSS"))
        if pose >= 2:
            draw(24, 5, ("GGG", ".G.", "GGG"))
        if pose == 3:
            draw(28, 0, ("GGGG", "..G.", ".G..", "GGGG"))
    else:
        draw(20 + int(pose == 1), 14, _TAIL)
        draw(2, 17, _BODY)
        face(2, 0, "shut" if scene == "welcome" and pose == 1 else "open")
        if scene == "surprise":
            draw(13, 14, ("PP", "PP"))
            draw(27, 4 - pose, ("G.G", "G.G", "...", "G.G"))
    return tuple("".join(row) for row in grid)


# Cada par indica a pose e o tempo em milissegundos antes do próximo quadro.
_SEQUENCES = {
    "welcome": ((0, 160), (1, 95), (0, 0)),
    "peek": ((0, 85), (1, 85), (2, 0)),
    "success": ((0, 120), (1, 160), (2, 160), (3, 340), (2, 120), (1, 90), (0, 0)),
    "surprise": ((0, 130), (1, 0)),
    "sleep": ((0, 120), (1, 120), (2, 180), (3, 0)),
}


def frames(scene):
    if scene == "demo":
        for name, hold in (("welcome", .65), ("peek", .65), ("surprise", .45),
                           ("success", .4), ("sleep", 0)):
            for image, delay in frames(name):
                yield image, delay or hold
        return
    for pose, milliseconds in _SEQUENCES[scene]:
        yield _frame(scene, pose), milliseconds / 1000
