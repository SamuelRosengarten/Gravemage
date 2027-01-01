"""Drawings for the bag and the merging table: flat dark surfaces, thin iron frames and one colour for each rarity.

The frames are those of the wand toolbar, see slot_frame in frames.py. Surfaces are smooth: colour is kept for things that mean
something, which are rarity, the selection, and what gets better or worse. make_panels.py packs the drawings.
"""

import numpy as np

import frames
import loot_icons
import pixel as px
from pixel import Art, box, circle, ellipse

EDGE, NIGHT, SLATE, RAISED, LINE = (8, 7, 12), (21, 20, 29), (28, 27, 38), (35, 34, 47), (52, 52, 68)
IRON, IRON_LIGHT, IRON_DARK = (72, 76, 92), (116, 122, 138), (44, 46, 58)
CREAM, GOLD = (255, 241, 208), (255, 205, 92)
RARITY = {"Common": (138, 135, 134), "Uncommon": (88, 176, 86), "Rare": (78, 136, 236), "Epic": (166, 88, 228), "Legendary": (240, 146, 46)}


def mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def plate(w, h, fill, alpha=255):
    out = px.blank(w, h)
    out[:] = (*fill, alpha)
    return out


def edge_of(w, h):
    y, x = np.mgrid[0:h, 0:w]
    return x, y, np.minimum.reduce([x, y, w - 1 - x, h - 1 - y])


def cut(out, *points):
    """Takes single corner pixels away, all four at once."""
    for y, x in points:
        for a, b in ((y, x), (y, -1 - x), (-1 - y, x), (-1 - y, -1 - x)):
            out[a, b] = 0
    return out


def framed(w, h, fill, rim, light=None, dark=None):
    """Outline, a rim of one pixel that catches the light above, and a flat middle."""
    x, y, e = edge_of(w, h)
    out = plate(w, h, fill)
    out[e == 1] = (*rim, 255)
    out[(e == 1) & (y == 1)] = (*(light or rim), 255)
    out[(e == 1) & (y == h - 2)] = (*(dark or rim), 255)
    out[e == 0] = (*EDGE, 255)
    return cut(out, (0, 0))


# --- window ---------------------------------------------------------------------------------------------------------

def window():
    """Nine-slice of 40 with borders of 16. The corners are small caps of iron, as on the toolbar."""
    n = 40
    x, y, e = edge_of(n, n)
    out = framed(n, n, NIGHT, IRON, IRON_LIGHT, IRON_DARK)
    out[e == 2] = (*IRON_DARK, 255)
    out[e == 3] = (*EDGE, 255)
    out[(e == 4)] = (*SLATE, 255)
    cap = np.zeros((10, 10))
    cap[:3, :10] = cap[:10, :3] = 3
    cap[:5, :5] = 4
    cap[2, 9] = cap[9, 2] = 0
    metal = px.relief(frames.corners(n, n, cap), "iron", 0.36, 0.07, 0.12)
    rivet = np.zeros((10, 10))
    rivet[2:4, 2:4] = 1
    metal[frames.corners(n, n, rivet) > 0] = (*IRON_LIGHT, 255)
    px.paste(out, px.add_outline(np.pad(metal, ((0, 0), (0, 0), (0, 0)))), 0, 0)
    return cut(out, (0, 0))


def tooltip():
    """Nine-slice of 24 with borders of 8, and a line in the colour of the rarity that lies on its upper edge."""
    out = framed(24, 24, (16, 15, 23), IRON, IRON_LIGHT, IRON_DARK)
    return {"tooltip": out}


# --- cells and slots ------------------------------------------------------------------------------------------------

def ground(n, colour, strength):
    """What a picture lies on: the colour of the rarity, deep at the rim and a little lighter in the middle, without steps."""
    y, x = np.mgrid[0:n, 0:n] - (n - 1) / 2
    k = strength * (0.5 + 0.55 * np.exp(-(np.hypot(x, y) / (n * 0.42)) ** 2))[..., None]
    out = plate(n, n, NIGHT)
    out[..., :3] = np.uint8(np.array((17, 16, 24)) * (1 - k) + np.array(colour) * k + 0.5)
    return out


def cell(kind):
    """36 square, the picture of 32 starts at 2."""
    n = 36
    if kind == "Empty":
        out = framed(n, n, (16, 15, 23), (40, 40, 53))
        out[2, 2:-2] = (*(11, 10, 16), 255)
        return out
    if kind == "Locked":
        return framed(n, n, (15, 14, 20), (34, 34, 44))
    colour = RARITY[kind]
    out = framed(n, n, NIGHT, colour, mix(colour, (255, 255, 255), 0.28), mix(colour, (0, 0, 0), 0.25))
    out[2:-2, 2:-2] = ground(n - 4, colour, 0.2 if kind == "Common" else 0.36)
    return out


def ring_mark(n, colour, glow):
    """A bright frame around something of n pixels, two pixels thick, with a soft edge outside. 2 pixels larger on each side."""
    x, y, e = edge_of(n + 4, n + 4)
    out = px.blank(n + 4, n + 4)
    out[e == 0] = (*colour, glow // 2)
    out[e == 1] = (*colour, glow)
    out[(e == 2) | (e == 3)] = (*colour, 255)
    return cut(out, (0, 0), (0, 1), (1, 0))


def slot(n, kind):
    """Slot of the toolbar in another size: the well for a picture of n - 10, and the frame with its corners."""
    ramp = "rarity" + kind if kind in RARITY else "iron"
    out = px.blank(n, n)
    well = ground(n - 6, RARITY[kind], 0.2 if kind == "Common" else 0.34) if kind in RARITY else plate(n - 6, n - 6, (17, 16, 24))
    px.paste(out, well, 3, 3)
    frame = frames.slot_frame(ramp, 1, None, n)
    if kind not in RARITY:  # nothing to see here yet, so it steps back
        frame[..., :3] = frame[..., :3] * (0.62 if kind == "Empty" else 0.42)
    return px.paste(out, frame, 0, 0)


def hooks(n, outset):
    """Corners that say: drop it here. White, for tinting. Around something of n pixels, larger by outset on each side."""
    arm = np.zeros((9, 9))
    arm[0:2, :9] = 1
    m = frames.corners(n + outset * 2, n + outset * 2, arm)
    out = px.blank(*m.shape[::-1])
    out[m > 0] = (255, 255, 255, 255)
    return px.add_outline(out)


def check():
    """In use: a gold disc with a tick, 13 square."""
    y, x = np.mgrid[0:11, 0:11] - 5.0
    out = px.blank(11, 11)
    r = np.hypot(x, y)
    out[r < 5.2] = (*GOLD, 255)
    out[(r < 5.2) & (r > 4.1) & (y > 1)] = (*mix(GOLD, (120, 60, 20), 0.4), 255)
    for a, b in ((5, 3), (6, 4), (7, 4), (6, 5), (5, 6), (4, 7), (6, 3), (7, 5), (6, 6), (5, 7)):
        out[a, b] = (*EDGE, 255)
    return px.add_outline(np.pad(out, ((1, 1), (1, 1), (0, 0))), EDGE, diagonal=True)


def padlock():
    """13 by 15."""
    a = Art(13, 15)
    a.put(np.maximum(np.abs(ellipse(a.X, a.Y, 6.5, 5.6, 3.1, 3.6)) - 0.95, a.Y - 7.5), "iron", 0.72)
    a.solid(box(a.X, a.Y, 1.6, 6.6, 11.4, 13.6, 1.0), "iron", 1.4, 0.62, 0.6)
    a.put(np.minimum(circle(a.X, a.Y, 6.5, 9.2, 1.1), box(a.X, a.Y, 6, 9.4, 7, 12)), "iron", 0.0)
    return px.add_outline(a.resolve(0))


# --- buttons, tabs, scroll bar --------------------------------------------------------------------------------------

def button(fill, rim, light, pressed=False):
    """Nine-slice of 24 by 24 with borders of 8. Lit from above; a pressed one is dark above."""
    n = 24
    out = framed(n, n, fill, rim, light, mix(rim, (0, 0, 0), 0.25))
    top, foot = mix(fill, (255, 255, 255), 0.13), mix(fill, (0, 0, 0), 0.28)
    out[2, 2:-2] = (*(foot if pressed else top), 255)
    if not pressed:
        out[-4:-2, 2:-2] = (*foot, 255)
    return cut(out, (1, 1))


def buttons():
    return {"button": button((104, 22, 30), (168, 62, 58), (206, 102, 88)), "button_hover": button((146, 32, 38), CREAM, (255, 255, 240)),
            "button_press": button((82, 16, 24), CREAM, (214, 196, 160), True), "button_off": button((33, 32, 43), (52, 52, 66), (60, 60, 76))}


def tabs():
    out = {}
    for name, fill, rim in (("tab_on", RAISED, GOLD), ("tab_hover", RAISED, IRON_LIGHT), ("tab_off", SLATE, IRON_DARK)):
        s = framed(24, 24, fill, IRON_DARK)
        s[1:3, 1:-1] = (*rim, 255)
        s[8:] = s[8:9]
        out[name] = s
    return out


def scroll_parts():
    """6 wide. Track and thumb are nine-slices with borders of 2."""
    return {"scroll_track": cut(plate(6, 6, (13, 12, 19)), (0, 0)), "scroll_thumb": framed(6, 6, IRON_LIGHT, IRON_LIGHT, (160, 166, 180), IRON)}


# --- signs ----------------------------------------------------------------------------------------------------------

def sign(text, colour, dark=None):
    rows = text.split("/")
    out = px.blank(len(rows[0]), len(rows))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != ".":
                out[y, x] = (*(colour if c == "#" else dark or colour), 255)
    return px.add_outline(np.pad(out, ((1, 1), (1, 1), (0, 0))))


def signs():
    white = (255, 255, 255)
    return {"up": sign("...#.../..###../.#####./#######", white), "down": sign("#######/.#####./..###../...#...", white),
            "plus": sign("....##..../....##..../....##..../....##..../##########/##########/....##..../....##..../....##..../....##....", white),
            "becomes": sign("....##....../.....##...../......##..../.......##.../........##../############/############/........##../.......##.../......##..../.....##...../....##......", white)}


PIPS = {
    "Arcane": ("arcane", "....#..../....#..../...###.../..##o##../##ooooo##/..##o##../...###.../....#..../....#...."),
    "Fire": ("fire", "...#...../...##..../..###.#../.####.##./.##o####./##ooo##o#/##oooooo#/.##oooo#./..#####.."),
    "Frost": ("frost", "....#..../.#.###.#./..##o##../.##.o.##./#oooooooo/.##.o.##./..##o##../.#.###.#./....#...."),
    "Lightning": ("lightning", ".....###./....###../...###.../..#oo####/.#######./...###.../..###..../..##...../.#......."),
    "Nature": ("nature", "......###/...#####o/..###o##./.###o###./.##o####./##o####../#o####.../o.##...../#........"),
    "Void": ("void", "..#####../.##...##./##.....#./#...oo.##/#..o..o.#/#..o....#/##..oooo#/.##...##./..#####.."),
    "Physical": ("steel", ".......##/......#o#/.....#o#./....#o#../#..#o#.../##oo#..../.###...../####...../##.##...."),
}


def element_pip(element):
    """Nine pixels square with its outline around it, for lists."""
    ramp, rows = PIPS[element]
    rows = rows.split("/")
    out = px.blank(11, 11)
    colours = px.RAMPS[ramp]
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != ".":
                out[y + 1, x + 1] = (*colours[-2 if c == "o" else (-3 if x + y < 9 else -4)], 255)
    return px.add_outline(out)


def silhouette(sprite, colour=(44, 43, 58)):
    """Flat shape of a picture, for a place that is still empty."""
    out = px.blank(sprite.shape[1], sprite.shape[0])
    solid = np.pad(sprite[..., 3] > 0, 1)
    inner = solid[1:-1, 1:-1] & solid[:-2, 1:-1] & solid[2:, 1:-1] & solid[1:-1, :-2] & solid[1:-1, 2:]
    out[inner] = (*colour, 255)
    return out


def wand_silhouette():
    """40 square, at the angle of the painted wands."""
    a = Art(40, units=32)
    along, across = (a.X - 16) * 0.707 - (a.Y - 16) * 0.707, (a.X - 16) * 0.707 + (a.Y - 16) * 0.707
    d = np.minimum(px.segment(across, along, (0, -15), (0, 6), 1.8), ellipse(across, along, 0, 9.6, 3.9, 5.0))
    a.put(d, "dark", 0.99)
    out = a.resolve(0)
    out[out[..., 3] > 0, :3] = (44, 43, 58)
    return out


def sprites():
    """Everything by name."""
    kinds = (*RARITY, "Empty", "Locked")
    out = {"window": window(), **tooltip(), **buttons(), **tabs(), **scroll_parts(), **signs()}
    for kind in kinds:
        out["cell_" + kind], out["slot_" + kind], out["large_" + kind] = cell(kind), slot(50, kind), slot(90, kind)
    for n in (36, 50):
        out[f"hover_{n}"], out[f"selected_{n}"], out[f"target_{n}"] = ring_mark(n, CREAM, 90), ring_mark(n, GOLD, 70), hooks(n, 1 if n == 36 else 4)
    out.update({"check": check(), "padlock": padlock(), "ghost_Wand": wand_silhouette()})
    out.update({"pip_" + e: element_pip(e) for e in PIPS})
    out.update({"loot_" + name: loot_icons.icon(name) for name in loot_icons.ITEMS})
    for name, source in (("Hat", "HatFelt"), ("Robe", "RobeExecutioner")):
        out["ghost_" + name] = silhouette(loot_icons.icon(source))
    out["ghost_Ring"] = silhouette(loot_icons.empty_ring())
    out["white"] = plate(4, 4, (255, 255, 255))
    import hud  # here, because it is slow to load
    import forge_pictures
    import trophies
    for index, name in enumerate(trophies.ORDER):
        picture = np.asarray(hud.sculpted(1, "Trophies", False, index * trophies.CELL, (index + 1) * trophies.CELL))
        out["trophy_" + name] = picture if picture.dtype == np.uint8 else np.uint8(np.clip(picture, 0, 1) * 255 + 0.5)
    out.update(forge_pictures.sprites())
    return out
