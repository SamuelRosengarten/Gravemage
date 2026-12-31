"""The bitmap font, drawn by hand on a 13 pixel cell: 3 rows for accents on capitals, 8 for capitals, 2 below the line.

Three cuts come out of the same drawing: Text (thin), Bold (stems of 2 pixels) and Title (twice the size with smoothed
steps and a metal shine). The outline is baked in, and letters are light, so that the game can tint them.
"""

import numpy as np

import pixel as px

CELL, TOP, CAPS = 13, 3, 8

# Rows of capitals and digits start at the top of the capitals. Lower case has the same rows plus two below the line.
GLYPHS = {
    "A": ".###./#...#/#...#/#...#/#####/#...#/#...#/#...#", "B": "####./#...#/#...#/####./#...#/#...#/#...#/####.",
    "C": ".###./#...#/#..../#..../#..../#..../#...#/.###.", "D": "####./#...#/#...#/#...#/#...#/#...#/#...#/####.",
    "E": "#####/#..../#..../####./#..../#..../#..../#####", "F": "#####/#..../#..../####./#..../#..../#..../#....",
    "G": ".###./#...#/#..../#..../#.###/#...#/#...#/.###.", "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#/#...#",
    "I": "###/.#./.#./.#./.#./.#./.#./###", "J": "..###/...#./...#./...#./...#./#..#./#..#./.##..",
    "K": "#...#/#..#./#.#../##.../##.../#.#../#..#./#...#", "L": "#..../#..../#..../#..../#..../#..../#..../#####",
    "M": "#.....#/##...##/#.#.#.#/#..#..#/#..#..#/#.....#/#.....#/#.....#", "N": "#....#/##...#/##...#/#.#..#/#..#.#/#...##/#...##/#....#",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/#...#/.###.", "P": "####./#...#/#...#/#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#...#/#...#/#.#.#/#..#./.##.#", "R": "####./#...#/#...#/#...#/####./#.#../#..#./#...#",
    "S": ".###./#...#/#..../.##../...#./....#/#...#/.###.", "T": "#####/..#../..#../..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/#...#/.###.", "V": "#...#/#...#/#...#/#...#/#...#/.#.#./.#.#./..#..",
    "W": "#.....#/#.....#/#.....#/#..#..#/#..#..#/#.#.#.#/##...##/#.....#", "X": "#...#/#...#/.#.#./..#../..#../.#.#./#...#/#...#",
    "Y": "#...#/#...#/#...#/.#.#./..#../..#../..#../..#..", "Z": "#####/....#/...#./..#../..#../.#.../#..../#####",
    "0": ".###./#...#/#...#/#...#/#...#/#...#/#...#/.###.", "1": "..#../.##../#.#../..#../..#../..#../..#../#####",
    "2": ".###./#...#/....#/....#/...#./..#../.#.../#####", "3": ".###./#...#/....#/..##./....#/....#/#...#/.###.",
    "4": "...#./..##./.#.#./#..#./#..#./#####/...#./...#.", "5": "#####/#..../#..../####./....#/....#/#...#/.###.",
    "6": "..##./.#.../#..../####./#...#/#...#/#...#/.###.", "7": "#####/....#/....#/...#./...#./..#../..#../..#..",
    "8": ".###./#...#/#...#/.###./#...#/#...#/#...#/.###.", "9": ".###./#...#/#...#/#...#/.####/....#/...#./.##..",
    "a": "...../...../.###./....#/.####/#...#/#...#/.####", "b": "#..../#..../####./#...#/#...#/#...#/#...#/####.",
    "c": "..../..../.###/#.../#.../#.../#.../.###", "d": "....#/....#/.####/#...#/#...#/#...#/#...#/.####",
    "e": "...../...../.###./#...#/#####/#..../#..../.####", "f": "..##/.#../####/.#../.#../.#../.#../.#..",
    "g": "...../...../.####/#...#/#...#/#...#/#...#/.####/....#/.###.", "h": "#..../#..../####./#...#/#...#/#...#/#...#/#...#",
    "i": "#/./#/#/#/#/#/#", "j": "..#/.../..#/..#/..#/..#/..#/..#/..#/##.", "k": "#..../#..../#..#./#.#../##.../#.#../#..#./#...#",
    "l": "#./#./#./#./#./#./#./.#", "m": "......./......./###.##./#..#..#/#..#..#/#..#..#/#..#..#/#..#..#",
    "n": "...../...../####./#...#/#...#/#...#/#...#/#...#", "o": "...../...../.###./#...#/#...#/#...#/#...#/.###.",
    "p": "...../...../####./#...#/#...#/#...#/#...#/####./#..../#....", "q": "...../...../.####/#...#/#...#/#...#/#...#/.####/....#/....#",
    "r": "..../..../#.##/##../#.../#.../#.../#...", "s": "...../...../.####/#..../.###./....#/....#/####.",
    "t": ".#../.#../####/.#../.#../.#../.#../..##", "u": "...../...../#...#/#...#/#...#/#...#/#...#/.####",
    "v": "...../...../#...#/#...#/#...#/.#.#./.#.#./..#..", "w": "......./......./#.....#/#..#..#/#..#..#/#..#..#/#.#.#.#/.#...#.",
    "x": "...../...../#...#/.#.#./..#../..#../.#.#./#...#", "y": "...../...../#...#/#...#/#...#/#...#/#...#/.####/....#/.###.",
    "z": "...../...../#####/...#./..#../.#.../#..../#####",
    ".": "./././././././#", ",": "../../../../../../.#/.#/#.", ":": "./././#/./././#", ";": "../../../.#/../../.#/.#/#.",
    "!": "#/#/#/#/#/././#", "?": ".###./#...#/....#/...#./..#../..#../...../..#..", "'": "#/#/#", '"': "#.#/#.#/#.#",
    "-": ".../.../.../.../###", "\u2013": "...../...../...../...../#####", "\u2014": "......./......./......./......./#######", "+": "...../...../..#../..#../#####/..#../..#..",
    "=": "..../..../..../####/..../####", "/": "....#/....#/...#./...#./..#../..#../.#.../.#...", "\\": "#..../#..../.#.../.#.../..#../..#../...#./...#.",
    "%": "##...#/##...#/...#../...#../..#.../..#.../#...##/#...##", "(": ".#/#./#./#./#./#./#./.#", ")": "#./.#/.#/.#/.#/.#/.#/#.",
    "[": "##/#./#./#./#./#./#./##", "]": "##/.#/.#/.#/.#/.#/.#/##", "<": ".../..#/.#./#../.#./..#", ">": ".../#../.#./..#/.#./#..",
    "&": ".##../#..#./#..#./.##../#.#.#/#..#./#..#./.##.#", "*": ".../#.#/.#./#.#", "#": ".#.#./.#.#./#####/.#.#./.#.#./#####/.#.#./.#.#.",
    "_": "...../...../...../...../...../...../...../...../#####", "|": "#/#/#/#/#/#/#/#", "\u2019": ".#/.#/#.", "\u2018": ".#/#./#.",
    "\u201c": ".#.#/#.#./#.#.", "\u201d": ".#.#/.#.#/#.#.", "\u2026": "...../...../...../...../...../...../...../#.#.#",
    "\u00ab": "...../...../..#.#/.#.#./#.#../.#.#./..#.#", "\u00bb": "...../...../#.#../.#.#./..#.#/.#.#./#.#..", "\u00b0": ".#./#.#/.#.",
    "\u00d7": "...../...../...../#...#/.#.#./..#../.#.#./#...#", "\u2022": ".../.../.../###/###/###",
    "\u0153": "......./......./.##.##./#..#..#/#..####/#..#.../#..#.../.##.###", "\u0152": ".######/#..#.../#..#.../#..###./#..#.../#..#.../#..#.../.######",
    "\u00e6": "......./......./.##.##./...#..#/.######/#..#.../#..#.../.##.###", "\u00c6": ".######/#..#.../#..#.../######./#..#.../#..#.../#..#.../#..####",
    "\ufffd": "#####/#...#/#...#/#...#/#...#/#...#/#...#/#####",
}
MARKS = {"grave": "#../.#.", "acute": "..#/.#.", "circumflex": ".#./#.#", "diaeresis": "#.#/...", "tilde": ".#.#/#.#."}
ACCENTED = {
    "a": {"grave": "\u00e0", "acute": "\u00e1", "circumflex": "\u00e2", "diaeresis": "\u00e4", "tilde": "\u00e3"},
    "e": {"grave": "\u00e8", "acute": "\u00e9", "circumflex": "\u00ea", "diaeresis": "\u00eb"},
    "i": {"grave": "\u00ec", "acute": "\u00ed", "circumflex": "\u00ee", "diaeresis": "\u00ef"},
    "o": {"grave": "\u00f2", "acute": "\u00f3", "circumflex": "\u00f4", "diaeresis": "\u00f6", "tilde": "\u00f5"},
    "u": {"grave": "\u00f9", "acute": "\u00fa", "circumflex": "\u00fb", "diaeresis": "\u00fc"},
    "y": {"diaeresis": "\u00ff"}, "n": {"tilde": "\u00f1"},
    "A": {"grave": "\u00c0", "acute": "\u00c1", "circumflex": "\u00c2", "diaeresis": "\u00c4"},
    "E": {"grave": "\u00c8", "acute": "\u00c9", "circumflex": "\u00ca", "diaeresis": "\u00cb"},
    "I": {"grave": "\u00cc", "acute": "\u00cd", "circumflex": "\u00ce", "diaeresis": "\u00cf"},
    "O": {"grave": "\u00d2", "acute": "\u00d3", "circumflex": "\u00d4", "diaeresis": "\u00d6"},
    "U": {"grave": "\u00d9", "acute": "\u00da", "circumflex": "\u00db", "diaeresis": "\u00dc"},
    "Y": {"diaeresis": "\u0178"}, "N": {"tilde": "\u00d1"},
}
# Blanks: ordinary, no-break, narrow no-break (French thousands separator), thin.
SPACES = {" ": 3, "\u00a0": 3, "\u202f": 2, "\u2009": 2}


def bitmap(rows, top=TOP):
    rows = rows.split("/")
    out = np.zeros((CELL, max(map(len, rows))), bool)
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            out[top + y, x] = c == "#"
    return out


def drawings():
    """Character to a 13 row bitmap."""
    out = {c: bitmap(rows) for c, rows in GLYPHS.items()}
    for base, marks in ACCENTED.items():
        for mark, char in marks.items():
            body = out[base].copy()
            if base == "i":
                body[TOP:TOP + 2] = False
            sign = bitmap(MARKS[mark], 0 if base.isupper() else 2)
            w = max(body.shape[1], sign.shape[1])
            cell = np.zeros((CELL, w), bool)
            left = (w - body.shape[1]) // 2
            cell[:, left:left + body.shape[1]] |= body
            left = (w - sign.shape[1]) // 2
            cell[:, left:left + sign.shape[1]] |= sign
            out[char] = cell
    for base, char, x in (("c", "\u00e7", 2), ("C", "\u00c7", 2)):
        cell = out[base].copy()
        cell[TOP + 8, x] = cell[TOP + 9, x - 1] = True
        out[char] = cell
    return out


def embolden(cell):
    out = np.zeros((cell.shape[0], cell.shape[1] + 1), bool)
    out[:, :-1] |= cell
    out[:, 1:] |= cell
    return out


def smooth_double(cell):
    """Scale2x: doubles a bitmap and rounds its steps."""
    p = np.pad(cell, 1)
    c, up, down, left, right = p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    out = np.zeros((cell.shape[0] * 2, cell.shape[1] * 2), bool)
    free = (up != down) & (left != right)
    out[::2, ::2] = np.where(free & (left == up), left, c)
    out[::2, 1::2] = np.where(free & (up == right), right, c)
    out[1::2, ::2] = np.where(free & (left == down), left, c)
    out[1::2, 1::2] = np.where(free & (down == right), right, c)
    return out


def glyph(cell, cut):
    """Light letter with its dark outline. One pixel wider than the letter on every side."""
    if cut != "Text":
        cell = embolden(cell)
    if cut == "Title":
        cell = smooth_double(cell)
    h, w = cell.shape
    out = px.blank(w + 2, h + 2)
    light = np.full((h, w), 255.0)
    if cut == "Title":
        y = np.arange(h)[:, None]
        light = np.broadcast_to(np.select([y < 8, y < 12, y < 14, y < 18], [255, 238, 214, 190], 160), (h, w)).astype(float)
        above = np.pad(cell, ((1, 0), (0, 0)))[:-1]
        light = np.where(cell & ~above, 255, light)
    elif cut == "Bold":
        light = np.broadcast_to(np.where(np.arange(h)[:, None] >= TOP + 5, 226.0, 255.0), (h, w))
    inner = out[1:-1, 1:-1]
    inner[cell] = np.stack([light, light, light, np.full_like(light, 255)], -1)[cell].astype(np.uint8)
    out = px.add_outline(out, (12, 8, 14), diagonal=True)
    if cut == "Title":
        # A second, heavier step below for weight.
        solid = out[..., 3] > 0
        drop = np.zeros_like(solid)
        drop[1:] = solid[:-1]
        out[drop & ~solid] = (12, 8, 14, 255)
    return out


CUTS = ("Text", "Bold", "Title")


def build():
    """For each cut: {character: (sprite or None, advance)}."""
    cells = drawings()
    fonts = {}
    for cut in CUTS:
        k = 2 if cut == "Title" else 1
        table = {c: (glyph(cell, cut), (cell.shape[1] + (cut != "Text") + 1) * k) for c, cell in cells.items()}
        table.update({c: (None, w * k) for c, w in SPACES.items()})
        fonts[cut] = table
    return fonts


# A sprite starts one pixel left of and above the pen. The pen is at the top of the capitals.
def metrics(cut):
    if cut == "Gothic":  # see gothic.py
        return {"Rise": 8, "Left": 4, "CapHeight": 46, "LineHeight": 62}
    k = 2 if cut == "Title" else 1
    return {"Rise": TOP * k + 1, "Left": 1, "CapHeight": CAPS * k, "LineHeight": (CELL + 1) * k}


def measure(fonts, cut, text):
    table = fonts[cut]
    return max(0, sum(table.get(c, table["\ufffd"])[1] for c in text) - (1 if cut in ("Text", "Bold") else 2))


def write(target, fonts, cut, text, x, y, colour=(255, 255, 255), align="left", alpha=1.0):
    x -= {"left": 0, "centre": measure(fonts, cut, text) // 2, "right": measure(fonts, cut, text)}[align]
    table = fonts[cut]
    for c in text:
        sprite, advance = table.get(c, table["\ufffd"])
        if sprite is not None:
            px.paste(target, px.tint(sprite, colour, alpha), x - metrics(cut)["Left"], y - metrics(cut)["Rise"])
        x += advance
    return x
