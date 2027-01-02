"""The black altarpiece: every frame, button, slot and sign of the interface, carved with relief.py and lit in Blender.

    python Tools/UI/altar.py draw frame slots ...     carve these scenes and light them: Tools/UI/forged/altar/<scene>.webp
    python Tools/UI/altar.py draft frame ...          the same with half the pixels, into Tools/UI/out: a quarter of the time
    python Tools/UI/altar.py look frame ...           only a quick look without Blender, into Tools/UI/out

Blender is heavy: it runs through Tools/Blender/quiet.ps1, which waits while somebody plays. docs/UI.md says what all of this is for, and
make_altar.py cuts the pictures into the sheet of the game. Everything is in units, four pixels each.
"""

import math
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import altar_tree  # noqa: E402
import relief as rl  # noqa: E402
from relief import BLOOD, BONE, CANDY, CLOTH, GLASS, GOLD, IRON, LEATHER, PARCHMENT, SILVER, WAX, WOOD, Relief, curve, pointed, polygon  # noqa: E402

HERE = Path(__file__).resolve().parent
FORGED, OUT = HERE / "forged" / "altar", HERE / "out"

# --- where things are in the frame. SRPGAltar.cpp has the same numbers ---------------------------------------------------

W, H = 960, 540
TOP, FOOT, SIDE = 50, 514, 24
TABS, TAB_STEP, TAB_HALF = ("Character", "Forge", "Tree", "Map", "Book"), 98, 46


PLAIN_HALF = 138


def tab_middle(i):
    return W / 2 + (i - (len(TABS) - 1) / 2) * TAB_STEP


# --- parts of the frame -------------------------------------------------------------------------------------------------

def board(r, x0, y0, x1, y1, z0=0.0, high=6.0, bevel=3.0, burn=0.7, grain=0, tone=0.4, corner=0.0):
    r.plate(lambda x, y: rl.box(x, y, x0, y0, x1, y1, corner), (x0, y0, x1, y1), z0, high, bevel, WOOD, burn=burn, grain=grain, tone=tone)


def moulding(r, a, b, thick, z, mat=WOOD, tone=0.5, burn=0.25, grain=None):
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 40))
    points = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z) for t in np.linspace(0, 1, n)]
    more = dict(burn=burn) if mat == WOOD else {}
    r.rod(points, [thick, thick], mat, tone=tone, grain=(1 if a[0] == b[0] else 0) if grain is None else grain, **more)


def roundel(r, x, y, size, z=6.0, glass=BLOOD):
    """A round window: a ring of silver, four leaves of tracery and a drop of glass."""
    r.plate(lambda u, v: np.hypot(u - x, v - y) - size, (x - size, y - size, x + size, y + size), z - 2, 4, 2, WOOD, burn=0.5, tone=0.45)
    s, u, v = r.area(x - size, y - size, x + size, y + size)
    leaves = np.minimum.reduce([np.hypot(u - x - dx * size * 0.36, v - y - dy * size * 0.36) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]) - size * 0.30
    r.cut(s, 3.4 * rl.smooth(0.3, -0.6, leaves))
    rim = np.abs(leaves) - 0.0
    r.lay(s, z + 1.6 + np.sqrt(np.clip(0.8 - rim * rim, 0, None)), rim < 0.85, SILVER, tone=0.45)
    r.ring(x, y, size * 0.92, size * 0.11, SILVER, z + 2.2, tone=0.5)
    r.ring(x, y, size * 0.76, size * 0.035, SILVER, z + 2.4, tone=0.7)
    for i in range(12):
        a = math.tau * (i + 0.5) / 12
        r.ball(x + math.cos(a) * size * 0.92, y + math.sin(a) * size * 0.92, size * 0.055, z=z + 3, mat=SILVER, tone=0.8)
    r.ball(x, y, size * 0.24, z=z + 1, rz=size * 0.2, mat=glass)
    r.ring(x, y, size * 0.25, size * 0.05, SILVER, z + 2, tone=0.7)


SIGNS = {}


def sign(name):
    def keep(paint):
        SIGNS[name] = paint
        return paint
    return keep


@sign("Character")
def sign_mask(r, x, y, n, z, mat, tone):
    """A hood with a face of shadow."""
    r.plate(lambda u, v: np.maximum(pointed(u, v, x - n * 0.72, x + n * 0.72, y + n * 0.95, y + n * 0.1, 1.05), v - y - n * 0.9 + np.abs(u - x) * 0.25), (x - n, y - n * 1.3, x + n, y + n), z, n * 0.5, n * 0.5, mat, tone=tone)
    r.dent(x, y + n * 0.18, n * 0.40, n * 0.56, n * 0.9)
    for s in (-1, 1):
        r.ball(x + s * n * 0.16, y + n * 0.10, n * 0.09, n * 0.06, z, n * 0.2, mat, tone=0.9)


@sign("Forge")
def sign_anvil(r, x, y, n, z, mat, tone):
    shape = [(x - n * 1.1, y - n * 0.55), (x + n * 0.85, y - n * 0.55), (x + n * 0.85, y - n * 0.15), (x + n * 0.35, y + n * 0.12), (x + n * 0.3, y + n * 0.45), (x + n * 0.7, y + n * 0.85), (x - n * 0.7, y + n * 0.85), (x - n * 0.3, y + n * 0.45), (x - n * 0.35, y + n * 0.1)]
    r.plate(lambda u, v: polygon(u, v, shape), (x - n * 1.1, y - n, x + n, y + n), z, n * 0.5, n * 0.25, mat, tone=tone)


@sign("Tree")
def sign_tree(r, x, y, n, z, mat, tone):
    r.rod([(x, y + n * 0.9, z), (x, y, z), (x, y - n * 0.7, z)], [n * 0.2, n * 0.13, n * 0.06], mat, tone=tone)
    for s in (-1, 1):
        r.rod(curve((x, y + n * 0.25), (x + s * n * 0.5, y - n * 0.05), (x + s * n * 0.72, y - n * 0.6), n=6), [n * 0.13, n * 0.05], mat, z=z, tone=tone)
        r.rod(curve((x, y - n * 0.15), (x + s * n * 0.28, y - n * 0.45), (x + s * n * 0.34, y - n * 0.9), n=6), [n * 0.1, n * 0.04], mat, z=z, tone=tone)
        r.rod(curve((x, y + n * 0.75), (x + s * n * 0.4, y + n * 0.9), (x + s * n * 0.8, y + n * 0.95), n=6), [n * 0.12, n * 0.04], mat, z=z, tone=tone)


@sign("Map")
def sign_star(r, x, y, n, z, mat, tone):
    for i in range(8):
        a, long = math.tau * i / 8, n * (1.0 if i % 2 == 0 else 0.5)
        r.rod([(x, y, z), (x + math.cos(a) * long, y + math.sin(a) * long, z - n * 0.1)], [n * 0.20, n * 0.03], mat, tone=tone)
    r.ring(x, y, n * 0.56, n * 0.07, mat, z, tone=tone)


@sign("Book")
def sign_book(r, x, y, n, z, mat, tone):
    for s in (-1, 1):
        page = [(x, y - n * 0.5), (x + s * n * 0.95, y - n * 0.72), (x + s * n * 0.95, y + n * 0.48), (x, y + n * 0.75)]
        r.plate(lambda u, v, p=page: polygon(u, v, p), (x - n, y - n, x + n, y + n), z, n * 0.34, n * 0.2, mat, tone=tone)
        for i in range(3):
            r.groove([(x + s * n * 0.2, y - n * 0.25 + i * n * 0.26), (x + s * n * 0.75, y - n * 0.37 + i * n * 0.26)], n * 0.06, n * 0.12)


def tab(r, i, lit=False):
    """A gable with its name in it. Lit: its wood has caught fire again, and two candles stand beside the name."""
    gable(r, tab_middle(i), TAB_HALF, TABS[i], lit)


def gable(r, x, h, name=None, lit=False):
    foot = TOP + 2
    roof = [(x - h, foot), (x - h, 23), (x, 1.5), (x + h, 23), (x + h, foot)]
    grow = 0 if not lit else 1.6
    r.plate(lambda u, v: polygon(u, v, roof) - grow, (x - h - 3, -2, x + h + 3, foot + 3), 7, 7.5, 2.2, WOOD, burn=0.75, tone=0.42, grain=0)
    field = [(x - h + 5, foot - 5), (x - h + 5, 26.5), (x, 9.5), (x + h - 5, 26.5), (x + h - 5, foot - 5)]
    s, u, v = r.area(x - h, 0, x + h, foot)
    d = polygon(u, v, field)
    r.cut(s, 5.5 * rl.smooth(0.4, -0.8, d))
    r.line(lambda a, b: polygon(a, b, field), (x - h, 4, x + h, foot), 0.8, SILVER, 13.6, tone=0.75 if lit else 0.35)
    # The ridge with its leaves, and the flower on top.
    for side in (-1, 1):
        r.rod([(x + side * (h + 1.5), 23.5, 13.5), (x, 2.2, 14.5)], [1.7, 1.7], WOOD, burn=0.3, tone=0.55)
        for t in (0.16, 0.36, 0.56, 0.76):
            a = (x + side * (h + 1.5) * (1 - t), 23.5 - 21.3 * t)
            r.rod([(a[0], a[1], 13.5), (a[0] + side * 1.4, a[1] - 2.0, 15), (a[0] + side * 0.2, a[1] - 3.5, 15)], [1.15, 1.25, 0.5], SILVER if lit else WOOD, **({} if lit else dict(burn=0.3)), tone=0.6)
    r.ball(x, 3.2, 2.6, 2.6, 14, 2.4, SILVER, tone=0.75 if lit else 0.45)
    if name:
        SIGNS[name](r, x, 18.0, 6.2, 9.5, SILVER, 0.8 if lit else 0.35)
    # Little pillars on both sides.
    for side in (-1, 1):
        px = x + side * (h + 0.6)
        r.rod([(px, foot + 1, 12), (px, 24, 12)], [1.7, 1.5], WOOD, burn=0.4, tone=0.5, grain=1)
        r.ball(px, 24, 2.3, 1.7, 12, 2.2, SILVER, tone=0.5)
        r.ball(px, foot, 2.6, 1.9, 12, 2.4, WOOD, burn=0.4, tone=0.5)
    r.burn[s] = np.where(d < 0, 0.25, r.burn[s])   # calm behind the name
    if lit:
        # The wood around the field burns again
        r.heat[s] = np.maximum(r.heat[s], rl.smooth(-0.5, 0.5, d) * (polygon(u, v, roof) < 1.6))
        r.burn[s] = np.where(d > 0, 1.0, r.burn[s])
        r.shine(x, foot - 4, 44, (1.0, 0.30, 0.06), 0.10)


def grip(r, x, y, way, seed, spread=14.5, size=4.3, z=9.0):
    """Four fingers of bone that hold the wing open from behind. way 1 reaches to the right."""
    rng = np.random.default_rng(seed)
    for i in range(4):
        fy = y + (i - 1.5) * spread
        long = (29, 35, 33, 25)[i]
        droop = (-3.5, -1.0, 1.0, 4.5)[i] + rng.uniform(-0.6, 0.6)
        r.finger([(x - way * 9, fy - droop * 0.4), (x + way * long * 0.30, fy), (x + way * long * 0.74, fy + droop * 0.5), (x + way * long * 1.08, fy + droop * 1.1)], size * (0.96, 1.05, 1.0, 0.86)[i], (z - 1, z + 6.0, z + 5.0, z - 4.5), tone=0.22)
        # What the nail has torn out of the wood
        tx, ty = x + way * long * 1.02, fy + droop
        for k in range(2):
            r.groove([(tx - way * 2, ty - 2 + k * 2.4), (tx - way * 7, ty - 3.4 + k * 3.0)], 0.6, 0.8)


def candles(r, x, foot, way, seed, z=6.0):
    """A group of candles in the corner, in their own wax."""
    flames = []
    for i, (dx, high, thick) in enumerate(((23, 15, 3.0), (5, 40, 4.1), (14, 27, 3.6))):
        flames.append(r.candle(x + way * dx, foot + (i == 2) * 2, high, thick, z + (i == 2) * 4, seed + i))
    r.puddle(x + way * 13, foot + 1, 19, 4.6, z + 1, 4, seed, WAX, 7, 16)
    return flames


def cove(r, x0, y0, x1, y1, deep):
    """Hollows a board out along its length, as an old cornice."""
    s, x, y = r.area(x0, y0, x1, y1, 0)
    t_ = np.clip((y - y0) / (y1 - y0), 0, 1) if x1 - x0 > y1 - y0 else np.clip((x - x0) / (x1 - x0), 0, 1)
    r.cut(s, deep * np.clip(np.sin(np.pi * t_), 0, 1) ** 0.7)


def beads(r, a, b, step, size, z, mat=SILVER, tone=0.5):
    n = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
    for i in range(n + 1):
        r.ball(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, size, z=z, mat=mat, tone=tone)


def briar(r, x0, x1, y, high, seed, z, thick=1.9, step=23):
    """Two thorny vines that cross again and again, with a hip in each loop."""
    rng = np.random.default_rng(seed)
    n = max(2, round((x1 - x0) / step))
    xs = [x0 + (x1 - x0) * (i + (rng.uniform(-0.16, 0.16) if 0 < i < n else 0)) / n for i in range(n + 1)]
    for k, s in enumerate((-1, 1)):
        line = [(x0, y)]
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            way = s * (1 if i % 2 else -1)
            line += [((a + b) / 2, y + way * high * rng.uniform(0.82, 1.08)), (b, y + rng.uniform(-1, 1))]
        lift = [(p[0], p[1]) for p in line]
        r.thorns(lift, thick * (1.0 if k else 0.86), z + k * 1.6, seed + k, WOOD, 6.0, 5.2, False, burn=0.15, tone=0.72 if k else 0.5)
        # Shoots that curl into the corners
        for a, b in zip(line[1::2], line[2::2]):
            s2 = 1 if a[1] > y else -1
            c = (a[0] + rng.uniform(5, 8), a[1] - s2 * rng.uniform(-1.5, 0.5))
            r.rod(curve(a, c, (c[0] + 3.0, c[1] - s2 * 2.6), (c[0] + 1.0, c[1] - s2 * 4.4), (c[0] - 0.9, c[1] - s2 * 3.0), n=8), [thick * 0.6, thick * 0.42, thick * 0.2], WOOD, z=z + 0.6, burn=0.1, tone=0.6)
    for a, b in zip(xs, xs[1:]):
        if rng.random() < 0.25:
            continue
        m, size = (a + b) / 2, high * rng.uniform(0.24, 0.36)
        r.ball(m, y, size, size * 1.12, z + 0.5, size, BLOOD)
        for q in range(5):
            w = math.tau * q / 5 - math.pi / 2
            r.rod([(m + math.cos(w) * size * 0.35, y + math.sin(w) * size * 0.35, z + size * 1.1), (m + math.cos(w) * size * 0.92, y + math.sin(w) * size * 1.0, z + size * 0.5)], [size * 0.13, 0.06], SILVER, tone=0.5)


def frame(r, lit=None, plain=False):
    """What is around every menu. In the middle one sees through. plain: one broad gable instead of the five."""
    # Wings
    for side, x in ((1, 0), (-1, W)):
        a, b = sorted((x - side * 8, x + side * 18))
        board(r, a, 30, b, H + 8, 0, 9, 3.0, burn=1.0, grain=1, tone=0.42)
        moulding(r, (x + side * 13.2, 48), (x + side * 13.2, H), 1.1, 8.4, WOOD, 0.6, 0.1)
        moulding(r, (x + side * 16.0, 48), (x + side * 16.0, H), 0.8, 8.6, SILVER, 0.5)
        moulding(r, (x + side * 18.8, 48), (x + side * 18.8, H), 1.8, 5.0, WOOD, 0.55, 0.25)
        # A pillar of three bones
        px = x + side * 24.5
        ends = (57, 188, 350, 505)
        for i, (p, q) in enumerate(zip(ends, ends[1:])):
            r.long_bone((px, p + 6), (px, q - 6), 3.7, 3.0, 0.16, seed=i + (side > 0) * 5)
        for q in ends[1:-1]:
            r.rod([(px, q - 5, 3.4), (px, q + 5, 3.4)], [4.5, 4.5], SILVER, tone=0.35)
            r.wrap((px, q - 4.6), (px, q + 4.6), 4.7, 6, 0.62, 3.4, SILVER, 0.3)
    # Foot
    board(r, -8, FOOT, W + 8, H + 10, 1, 10, 3.0, burn=0.42, grain=0, tone=0.26)
    cove(r, -8, FOOT + 6, W + 8, H + 2, 3.0)
    moulding(r, (-4, FOOT - 0.5), (W + 4, FOOT - 0.5), 2.3, 8, WOOD, 0.6, 0.2)
    moulding(r, (-4, FOOT + 3.6), (W + 4, FOOT + 3.6), 0.8, 11, SILVER, 0.5)
    # Lintel
    board(r, -8, -8, W + 8, 43, 2, 10, 3.0, burn=1.0, grain=0, tone=0.42)
    cove(r, -8, 1, W + 8, 37, 5.5)
    moulding(r, (-4, 1.0), (W + 4, 1.0), 1.5, 11, WOOD, 0.55, 0.2)
    moulding(r, (-4, 37.6), (W + 4, 37.6), 0.85, 11.5, SILVER, 0.5)
    moulding(r, (-4, 41.6), (W + 4, 41.6), 2.6, 10.5, WOOD, 0.62, 0.15)
    moulding(r, (-4, 46.2), (W + 4, 46.2), 1.5, 6.5, WOOD, 0.5, 0.4)
    # Little hanging arches under it
    n, wide = 60, W / 60
    for i in range(n):
        a, b = i * wide, (i + 1) * wide
        s, x, y = r.area(a, 45, b, 58, 0)
        d = -pointed(x, y, a + 1.3, b - 1.3, 80, 56.5, 0.62)
        inside = (d < 0) & (y > 46) & (x >= a) & (x < b) & (y < 57)
        r.lay(s, 2.0 + 3.4 * np.sqrt(np.clip(1 - (1 - np.clip(-d / 1.3, 0, 1)) ** 2, 0, 1)), inside, WOOD, tone=0.62, burn=0.3, grain=1)
        r.ball(b, 57.6, 1.5, 1.9, 3, 1.7, SILVER, tone=0.55)
    for side, seed in ((1, 3), (-1, 8)):
        end = 334 if plain else 210
        a, b = sorted(((44, end) if side > 0 else (W - 44, W - end)))
        briar(r, a, b, 19.5, 12.0, seed, 9.0)
    if plain:
        gable(r, W / 2, PLAIN_HALF, None, True)
    for i in range(0 if plain else len(TABS)):
        tab(r, i, lit is all or i == lit)
    for side, x in ((1, 21.5), (-1, W - 21.5)):
        roundel(r, x, 21.5, 20.5, 11)
    # Cracks, and what holds them
    line = r.crack((5, 322), (10, 462), 4, 0.6, 5.5, 3.0)
    for i in (9, 21, 33):
        r.staple(*line[min(i, len(line) - 1)], 8 - i * 0.5, 9, 0.95, 9.2)
    line = r.crack((W - 4, 220), (W - 10, 80), 14, 0.6, 5.5, 3.0)
    for i in (8, 20, 32):
        r.staple(*line[min(i, len(line) - 1)], -8 + i * 0.3, 9, 0.95, 9.2)
    line = r.crack((700, 538), (868, 521), 24, 0.5, 4.5, 3.0)
    for i in (9, 25, 43):
        r.staple(*line[min(i, len(line) - 1)], 82, 8, 0.85, 10.0)
    line = r.crack((96, 522), (232, 537), 26, 0.5, 4.5, 3.0)
    for i in (12, 30):
        r.staple(*line[min(i, len(line) - 1)], 97, 8, 0.85, 10.0)
    # Who holds the wings open
    grip(r, -3, 250, 1, 2)
    grip(r, W + 3, 300, -1, 5)
    flames = candles(r, 0, FOOT + 12, 1, 31) + candles(r, W, FOOT + 12, -1, 47)
    for x, y, long, t_, seed in ((9, 284, 40, 1.4, 1), (16, 268, 22, 1.0, 2), (W - 10, 334, 46, 1.3, 3), (W - 15, 322, 26, 1.0, 4), (233, 43, 9, 1.1, 5), (812, 43, 8, 1.0, 6)):
        r.bleed(x, y, long, t_, seed)
    return flames


def scene_frame():
    """All tabs cold."""
    r = Relief(W, H)
    frame(r)
    return r


def scene_lit():
    """The same lintel, and every gable burns. The game puts one of them over the cold one."""
    full = Relief(W, H)
    frame(full, all)
    return crop(full, 0, 0, W, 62)


def scene_plain():
    """The lintel of screens that are no wing: a fire, a choice."""
    full = Relief(W, H)
    frame(full, None, True)
    return crop(full, 0, 0, W, 62)


# Sprites of scenes that are added elsewhere: scene -> {name: (x, y, width, height)}
PARTS = {"plain": {"lintel_plain_left": (0, 0, 480, 60), "lintel_plain_right": (480, 0, 480, 60)}}


# --- the kit ----------------------------------------------------------------------------------------------------------------

RARITIES = {"Empty": (0, None), "Common": (0, (0.62, 0.60, 0.58)), "Uncommon": (1, (0.20, 0.62, 0.22)), "Rare": (2, (0.16, 0.36, 0.95)), "Epic": (3, (0.58, 0.18, 0.90)), "Legendary": (4, (1.0, 0.48, 0.08))}
SLOT, CELL, ROOM = 60, 46, 10


def slot(r, x, y, n, rarity):
    """A niche for a thing. The rarity is told by its light and by the stones in the lower rim: none, one, two, three, and four with a crest."""
    stones, colour = RARITIES[rarity]
    empty = rarity == "Empty"
    rim = n * 0.095
    inner = (x + rim, y + rim, x + n - rim, y + n - rim)
    r.plate(lambda u, v: rl.box(u, v, x, y, x + n, y + n, 3), (x, y, x + n, y + n), 0, 4.5, 2.0, WOOD, burn=0.5, tone=0.34 if empty else 0.5)
    s, u, v = r.area(x, y, x + n, y + n)
    d = rl.box(u, v, *inner, 2)
    floor = d < 0
    r.cut(s, np.where(floor, 3.4 * rl.smooth(0, -1.6, d), 0))
    r.mat[s] = np.where(d < -1.2, LEATHER, r.mat[s])
    r.tone[s] = np.where(d < -1.2, 0.20 if empty else 0.34, r.tone[s])
    mat, tone = (IRON, 0.25) if empty else (GOLD, 0.45) if rarity == "Legendary" else (SILVER, 0.55)
    r.line(lambda a, b: rl.box(a, b, *inner, 2), (x, y, x + n, y + n), n * (0.011 if empty else 0.021), mat, 3.9, tone=tone)
    if empty:
        return
    # Claws of the setting
    for cx, sx in ((inner[0], 1), (inner[2], -1)):
        for cy, sy in ((inner[1], 1), (inner[3], -1)):
            r.rod([(cx - sx * 2.0, cy - sy * 2.0, 3.6), (cx + sx * n * 0.045, cy + sy * n * 0.045, 5.2), (cx + sx * n * 0.13, cy + sy * n * 0.13, 2.4)], [n * 0.030, n * 0.034, 0.15], mat, tone=tone)
    if rarity != "Common":
        light = rl.smooth(n * 0.66, 0, np.hypot(u - x - n / 2, v - y - n * 0.98))
        r.glow[s] += (np.where(d < -0.8, 0.34 * light ** 1.5 + 0.012, 0))[..., None] * np.array(colour, np.float32)
    for i in range(stones):
        a = x + n / 2 + (i - (stones - 1) / 2) * n * 0.13
        q, b = n * 0.045, y + n - rim * 0.55
        r.ring(a, b, q * 1.1, q * 0.36, mat, 4.4, tone=0.7)
        r.ball(a, b, q, z=4.2, rz=q * 0.9, mat=GLASS, tone=0.5)
        r.shine(a, b, q * 1.15, colour, 1.5)
    if rarity == "Legendary":
        for w in (-1, 0, 1):
            r.rod([(x + n / 2 + w * n * 0.05, y + rim * 0.8, 4.8), (x + n / 2 + w * n * 0.13, y - n * 0.035 - (w == 0) * n * 0.03, 5.2)], [n * 0.034, 0.2], GOLD, tone=0.6)


def scene_slots():
    """Both sizes of slots in all rarities: SLOT and CELL wide, on a pitch of SLOT + ROOM."""
    r = Relief((SLOT + ROOM) * len(RARITIES), (SLOT + ROOM) * 2)
    for i, name in enumerate(RARITIES):
        slot(r, i * (SLOT + ROOM) + ROOM / 2, ROOM / 2, SLOT, name)
        slot(r, i * (SLOT + ROOM) + ROOM / 2, SLOT + ROOM * 1.5, CELL, name)
    return r


BUTTON = (120, 30)
BUTTONS = ("button", "button_hover", "button_press", "button_off")


def button(r, x, y, w, h, state):
    """A plank between two silver clasps. Under the hand it catches fire along its edge."""
    hot, off, down = state == "button_hover", state == "button_off", state == "button_press"
    high = 2.6 if down else 5.0
    r.plate(lambda u, v: rl.box(u, v, x + 3, y, x + w - 3, y + h, 1.5), (x, y, x + w, y + h), 0, high, 2.4, WOOD, burn=0.95 if hot or down else 0.35, tone=0.30 if off else 0.50, grain=0)
    s, u, v = r.area(x, y, x + w, y + h)
    d = rl.box(u, v, x + 9, y + 4, x + w - 9, y + h - 4, 1)
    r.cut(s, 1.5 * rl.smooth(0.4, -0.8, d))
    r.burn[s] = np.where(d < 1, 0.18, r.burn[s])
    r.tone[s] = np.where(d < 0, r.tone[s] * 0.62, r.tone[s])
    metal, tone = (IRON, 0.3) if off else (SILVER, 0.8 if hot else 0.5)
    r.line(lambda a, b: rl.box(a, b, x + 9, y + 4, x + w - 9, y + h - 4, 1), (x, y, x + w, y + h), 0.42, metal, high + 0.1, tone=tone)
    if hot or down:
        r.heat[s] = np.where((d > 0) & (rl.box(u, v, x + 3, y, x + w - 3, y + h, 1.5) < 0), 1.0 if hot else 0.7, r.heat[s])
        r.glow[s] += (np.where(d < 0, 0.085 * rl.smooth(-h * 0.45, 0, d), 0))[..., None] * np.array((1.0, 0.30, 0.06), np.float32)
    for side, cx in ((1, x + 3.5), (-1, x + w - 3.5)):
        m = y + h / 2
        r.rod([(cx, y - 0.8, high), (cx, y + h + 0.8, high)], [1.7, 1.7], metal, tone=tone)
        r.rod([(cx - side * 1.0, m, high + 1), (cx + side * 5.5, m, high + 0.8), (cx + side * 11, m, high - 0.4)], [3.0, 1.7, 0.15], metal, tone=tone)
        for q in (-1, 1):
            r.rod(curve((cx, m + q * 4, high + 0.3)[:2], (cx + side * 4.4, m + q * 5.8), (cx + side * 6.6, m + q * 9.0), n=8), [1.3, 0.9, 0.12], metal, z=high + 0.2, tone=tone)
            r.ball(cx, m + q * (h / 2 + 0.2), 2.3, z=high, rz=2.0, mat=metal, tone=tone)


def scene_buttons():
    r = Relief(BUTTON[0] + 12, (BUTTON[1] + 12) * 4)
    for i, name in enumerate(BUTTONS):
        button(r, 6, 6 + i * (BUTTON[1] + 12), *BUTTON, name)
    return r


def scene_boards():
    """What is behind words: old oak, planed smooth, nearly black, with a briar that was carved and worn away again."""
    r = Relief(W, H, 2)
    edges = [-10, 118, 243, 361, 482, 606, 722, 845, W + 10]
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        board(r, a + 0.25, -10, b - 0.25, H + 10, 0, 2.0, 1.1, burn=0.12, grain=1, tone=0.05 + 0.04 * ((i * 7) % 4) / 3)
    for a, seed in ((118, 2), (361, 3), (606, 4), (845, 5)):
        line = r.crack((a + 30, -5), (a + 24, 90 + 30 * seed), seed, 0.35, 1.6, 2.0)
    return r


def scene_page():
    """A sunken field with its own moulding, to be cut into nine."""
    n = 160
    r = Relief(n, n)
    board(r, 0, 0, n, n, 0, 7, 2.5, burn=0.7, tone=0.45)
    s, u, v = r.area(0, 0, n, n)
    d = rl.box(u, v, 11, 11, n - 11, n - 11, 0)
    r.cut(s, 6.0 * rl.smooth(0.5, -2.5, d))
    r.burn[s] = np.where(d < 0, 0.1, r.burn[s])
    r.tone[s] = np.where(d < 0, 0.03, r.tone[s])
    r.grain[s] = np.where((d >= 0) & (np.abs(u - n / 2) > np.abs(v - n / 2)), 1, r.grain[s])
    frame_ = lambda q: (lambda a, b: rl.box(a, b, q, q, n - q, n - q, 0))
    r.line(frame_(10.6), (0, 0, n, n), 0.75, SILVER, 5.0, tone=0.5)
    r.line(frame_(6.6), (0, 0, n, n), 1.9, WOOD, 5.6, tone=0.62, burn=0.15)
    r.line(frame_(2.2), (0, 0, n, n), 0.9, WOOD, 6.0, tone=0.5, burn=0.3)
    for cx, sx in ((8, 1), (n - 8, -1)):
        for cy, sy in ((8, 1), (n - 8, -1)):
            r.ball(cx, cy, 5.0, z=6, rz=2.5, mat=SILVER, tone=0.45)
            r.ball(cx, cy, 2.2, z=7.6, rz=1.8, mat=BLOOD)
            for ax, ay in ((1, 0), (0, 1)):
                r.rod([(cx, cy, 6.5), (cx + sx * ax * 8 + sx * ay * 1.6, cy + sy * ay * 8 + sy * ax * 1.6, 7.0), (cx + sx * ax * 19, cy + sy * ay * 19, 5.5)], [2.2, 1.5, 0.15], SILVER, tone=0.5)
    return r


def scene_card():
    """Leather, sewn onto silver corners: what is said about one thing. Cut into nine."""
    n = 120
    r = Relief(n, n)
    rng = np.random.default_rng(4)
    s, u, v = r.area(0, 0, n, n)
    d = rl.box(u, v, 3, 3, n - 3, n - 3, 4) + (rl.noise(u * 0.25, v * 0.25, 9, 3) - 0.5) * 1.6
    r.lay(s, 2.2 * np.sqrt(np.clip(1 - (1 - np.clip(-d / 2.4, 0, 1)) ** 2, 0, 1)), d < 0, LEATHER, tone=0.28)
    r.cut(s, 0.7 * rl.smooth(0.8, 0, np.abs(d + 5.5)))
    for k in range(0, 22):
        t = 9 + k * 5
        for a, b in (((t, 8.2), (t + 2.6, 8.8)), ((t, n - 8.2), (t + 2.6, n - 8.8)), ((8.2, t), (8.8, t + 2.6)), ((n - 8.2, t), (n - 8.8, t + 2.6))):
            if t < n - 11:
                r.rod([(*a, 1.8), (*b, 2.4)], [0.5, 0.5], BONE, tone=0.25)
    for cx, sx in ((3, 1), (n - 3, -1)):
        for cy, sy in ((3, 1), (n - 3, -1)):
            tri = [(cx - sx * 1.5, cy - sy * 1.5), (cx + sx * 15, cy - sy * 1.5), (cx + sx * 9, cy + sy * 3.5), (cx + sx * 5, cy + sy * 5), (cx + sx * 3.5, cy + sy * 9), (cx - sx * 1.5, cy + sy * 15)]
            r.plate(lambda a, b, p=tri: polygon(a, b, p), (min(p[0] for p in tri), min(p[1] for p in tri), max(p[0] for p in tri), max(p[1] for p in tri)), 2, 1.8, 0.9, SILVER, tone=0.42)
            r.ball(cx + sx * 2.6, cy + sy * 2.6, 1.5, z=3.6, rz=1.2, mat=SILVER, tone=0.75)
    return r


def scene_slip():
    """Old parchment with burnt edges, nailed up: what is said about one thing. 180 by 130, cut into nine."""
    w, h = 180, 130
    r = Relief(w, h, seed=12)
    s, u, v = r.area(0, 0, w, h)
    ragged = (rl.noise(u * 0.16, v * 0.16, 5, 4) - 0.5) * 5.5 + (rl.noise(u * 0.7, v * 0.7, 6, 2) - 0.5) * 1.2
    d = rl.box(u, v, 5, 5, w - 5, h - 5, 3) + ragged
    curl = 2.6 * rl.smooth(-9, 0, d) ** 2
    r.lay(s, 1.2 + curl, d < 0, PARCHMENT, tone=np.clip(0.62 - 0.85 * rl.smooth(-7, -0.3, d + ragged * 0.4), 0, 1))
    for x, y in ((13, 12), (w - 13, 12)):
        r.ball(x, y, 3.0, z=1.6, rz=2.2, mat=IRON, tone=0.5)
        r.ball(x - 0.4, y - 0.4, 1.5, z=3.0, rz=1.2, mat=IRON, tone=0.8)
        s2, a, b = r.area(x - 6, y - 6, x + 6, y + 6)
        r.cut(s2, 0.9 * rl.smooth(6, 3, np.hypot(a - x, b - y)) * (r.mat[s2] == PARCHMENT))
    r.bleed(w - 30, 8, 9, 1.6, 4)
    return r


def scene_seals():
    """Wax for each rarity, 40 wide: the more it is worth, the more points has the star that was pressed into it."""
    r = Relief(40 * 5, 40)
    colours = {"Common": (0.30, 0.28, 0.27), "Uncommon": (0.07, 0.26, 0.09), "Rare": (0.06, 0.13, 0.40), "Epic": (0.24, 0.06, 0.38), "Legendary": (0.62, 0.28, 0.04)}
    for i, name in enumerate(colours):
        x, y = 20 + i * 40, 20
        s, u, v = r.area(x - 19, y - 19, x + 19, y + 19, 0)
        a = np.arctan2(v - y, u - x)
        edge = 14.2 + 1.5 * np.sin(3 * a + i) + 1.1 * np.sin(5 * a + 2 * i) + 0.7 * np.sin(9 * a)
        q = np.hypot(u - x, v - y)
        d = q - edge
        z = 4.0 * np.sqrt(np.clip(1 - (1 - np.clip(-d / 4.0, 0, 1)) ** 2, 0, 1)) - 1.9 * rl.smooth(11.0, 9.8, q)
        r.lay(s, z, d < 0, CANDY)
        points = (3, 4, 5, 6, 8)[i]
        star = q - (3.4 + 4.6 * np.abs(np.cos(points * (a + math.pi / 2) / 2)) ** 5)
        r.cut(s, -1.3 * rl.smooth(0.5, -0.5, star))
        r.tint[s] = np.where((d < 0)[..., None], np.array(colours[name], np.float32), r.tint[s])
    return r


PARTS["slip"] = {"slip": (0, 0, 180, 130)}
PARTS["seals"] = {f"seal_{n}": (i * 40, 0, 40, 40) for i, n in enumerate(list(RARITIES)[1:])}

ARCH = (384, 464)


def scene_arch():
    """The niche of the hero: two slender pillars of bone, and a screen of carved wood between them, through which one looks."""
    w, h = ARCH
    r = Relief(w, h)
    x0, x1, spring = 14, w - 14, 200
    # The bow, in three mouldings
    bow = lambda q: (lambda x, y: pointed(x, y, x0 + q, x1 - q, h + 40, spring, 0.52))
    top = (0, 0, w, h)
    for q, thick, mat, z, tone in ((0, 3.6, WOOD, 3, 0.55), (5.5, 1.0, SILVER, 4.5, 0.5), (9.0, 2.2, WOOD, 2, 0.6)):
        r.line(bow(q), top, thick, mat, z, tone=tone, **(dict(burn=0.25) if mat == WOOD else {}))
    # Cusps that hang into it
    c0, r0 = x0 + (x1 - x0) * 0.52, (x1 - x0) * 0.52
    for side in (-1, 1):
        for k, a in enumerate((158, 138, 119, 103)):
            a = math.radians(a)
            px, py = c0 + math.cos(a) * (r0 - 10), spring - math.sin(a) * (r0 - 10)
            px = px if side < 0 else w - px
            m = np.array((w / 2, spring - 20)) - (px, py)
            m = m / np.hypot(*m)
            t = np.array((-m[1], m[0]))
            n = 17 - k * 1.5
            tip = np.array((px, py)) + m * n
            for s in (-1, 1):
                r.rod(curve(tuple(np.array((px, py)) + t * s * n * 1.05), tuple(np.array((px, py)) + t * s * n * 0.45 + m * n * 0.30), tuple(tip), n=10), [1.9, 1.5, 0.9], WOOD, z=2, tone=0.58, burn=0.2)
            r.ball(*tip, 2.5, z=3.4, rz=2.2, mat=SILVER, tone=0.6)
            r.ring(px + m[0] * 5, py + m[1] * 5, 3.3, 0.7, SILVER, 2.5, tone=0.4)
    # Over the bow: briars that fill the corners
    for side in (-1, 1):
        at = lambda x, y: (x if side < 0 else w - x, y)
        r.thorns([at(6, 192), at(20, 118), at(58, 60), at(118, 26), at(180, 9)], 2.3, 2, 5 + side, WOOD, 8, 7, True, burn=0.15, tone=0.66)
        r.thorns([at(8, 130), at(14, 72), at(38, 32), at(90, 7)], 1.9, 1, 9 + side, WOOD, 8, 6.5, True, burn=0.3, tone=0.5)
        r.thorns([at(6, 52), at(18, 20), at(44, 4)], 1.6, 1, 13 + side, WOOD, 7, 6, False, burn=0.3, tone=0.5)
        for a, b, n in ((36, 84, 3.0), (70, 46, 2.6), (14, 96, 2.4), (26, 46, 2.4), (106, 30, 2.2)):
            r.ball(*at(a, b), n, n * 1.15, 4, n, BLOOD)
    # Pillars
    for side in (-1, 1):
        x = x0 if side < 0 else x1
        r.long_bone((x, spring + 10), (x, h - 26), 4.2, 3, 0.36, seed=3 + side)
        r.rod([(x, spring - 3, 3), (x, spring + 7, 3)], [6.5, 4.6], SILVER, tone=0.4)
        r.wrap((x, spring - 2), (x, spring + 5), 5.6, 4, 0.7, 3, SILVER, 0.2)
        board(r, x - 9, h - 22, x + 9, h + 6, 0, 8, 2.5, burn=0.7, grain=1, tone=0.45)
        r.rod([(x - 9, h - 22, 6), (x + 9, h - 22, 6)], [2.2, 2.2], WOOD, tone=0.6, burn=0.2, grain=0)
        r.candle(x, h - 24, 13, 3.4, 7, 60 + side)
        r.puddle(x, h - 23, 7.5, 2.6, 8, 2.0, 61 + side, WAX, 4, 12)
    return r


def scene_signs():
    """Small things on a pitch of 48: the signs of the tabs, lit; a divider; marks for what is chosen and for where something goes."""
    r = Relief(48 * 6, 48 * 3)
    for i, name in enumerate(TABS):
        SIGNS[name](r, 24 + i * 48, 24, 13, 2, SILVER, 0.75)
    # The divider, two fields wide and more: 200 by 14 at (4, 65)
    for side in (-1, 1):
        x = 104
        r.rod([(x, 72, 1), (x + side * 96, 72, 0.4)], [0.9, 0.18], SILVER, tone=0.6)
        r.rod(curve((x + side * 5, 72), (x + side * 16, 68.5), (x + side * 30, 72), (x + side * 44, 74.6), (x + side * 58, 72.3), n=10), [1.1, 0.9, 0.2], WOOD, z=1.6, tone=0.8)
        for t, s in ((13, -1), (24, 1), (37, 1), (48, -1)):
            r.rod([(x + side * t, 72 + s * -0.5, 1.6), (x + side * (t + 2.5), 72 + s * 4.6, 1.5)], [0.7, 0.05], WOOD, tone=0.8)
    r.ball(104, 72, 3.8, 4.2, 2, 3.4, BLOOD)
    for q in range(5):
        w_ = math.tau * q / 5 - math.pi / 2
        r.rod([(104 + math.cos(w_) * 1.6, 72 + math.sin(w_) * 1.6, 5.6), (104 + math.cos(w_) * 6.3, 72 + math.sin(w_) * 6.6, 2.4)], [0.9, 0.08], SILVER, tone=0.7)
    # A frame of four golden claws: this is yours to take. 40 by 40 at (4, 100) and a silver one at (52, 100)
    for i, (mat, tone) in enumerate(((GOLD, 0.8), (SILVER, 0.9))):
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = 24 + i * 48 + sx * 18, 120 + sy * 18
                r.rod([(cx - sx * 13, cy + sy * 0.6, 1), (cx - sx * 4, cy, 1.8), (cx, cy, 2.2)], [0.10, 0.9, 1.7], mat, tone=tone)
                r.rod([(cx + sx * 0.6, cy - sy * 13, 1), (cx, cy - sy * 4, 1.8), (cx, cy, 2.2)], [0.10, 0.9, 1.7], mat, tone=tone)
                r.rod([(cx, cy, 2.4), (cx - sx * 4.5, cy - sy * 4.5, 1.6)], [1.5, 0.1], mat, tone=tone)
    return r


# --- map ----------------------------------------------------------------------------------------------------------------------

def chained(r, x, y, n):
    for s_ in (-1, 1):
        for i in range(9):
            t_ = (i - 4) / 4
            cx, cy = x + t_ * n * 0.84, y + s_ * t_ * n * 0.62 + n * 0.12 * (1 - t_ * t_)
            turn = math.degrees(math.atan2(s_ * 0.62, 0.84))
            if i % 2:
                r.ball(cx, cy, n * 0.13, n * 0.05, 5, n * 0.05, IRON, turn, tone=0.7)
            else:
                r.ball(cx, cy, n * 0.15, n * 0.10, 4.2, n * 0.06, IRON, turn, tone=0.7)
                r.dent(cx, cy, n * 0.08, n * 0.04, 3, turn)
    r.plate(lambda a, b: rl.box(a, b, x - n * 0.2, y - n * 0.02, x + n * 0.2, y + n * 0.36, n * 0.05), (x - n, y - n, x + n, y + n), 5, n * 0.12, n * 0.06, IRON, tone=0.75)
    r.dent(x, y + n * 0.14, n * 0.05, n * 0.07, 3)


def medal(r, x, y, n, kind):
    """A round frame for a face, n is its radius. open: thorns of silver. locked: chains. freed: broken. big: a crown of thorns in gold."""
    mat, tone = (GOLD, 0.45) if kind == "big" else (IRON, 0.4) if kind == "freed" else (SILVER, 0.5)
    s, u, v = r.area(x - n, y - n, x + n, y + n)
    q = np.hypot(u - x, v - y)
    r.lay(s, 1.0 - 0.06 * q * q / n, q < n * 0.90, LEATHER, tone=0.10)
    r.ring(x, y, n * 0.90, n * 0.105, mat, 2, tone=tone)
    r.ring(x, y, n * 0.77, n * 0.035, mat, 2, tone=0.75)
    beads_ = 20
    for i in range(beads_):
        a = math.tau * i / beads_
        r.ball(x + math.cos(a) * n * 0.90, y + math.sin(a) * n * 0.90, n * 0.045, z=2 + n * 0.09, rz=n * 0.04, mat=mat, tone=0.8)
    count, long = (16, 0.34) if kind == "big" else (8, 0.24)
    if kind != "freed":
        for i in range(count):
            a = math.tau * (i + 0.5) / count
            m = long * (1 if kind != "big" or i % 2 else 0.6)
            r.rod([(x + math.cos(a) * n * 0.93, y + math.sin(a) * n * 0.93, 2), (x + math.cos(a + 0.05) * n * (0.95 + m), y + math.sin(a + 0.05) * n * (0.95 + m), 1.5)], [n * 0.07, 0.1], mat, tone=tone)
    if kind == "locked":
        chained(r, x, y, n)
    if kind == "freed":
        r.crack((x - n * 0.9, y - n * 0.5), (x + n * 0.75, y + n * 0.6), 3, 0.5, 6, n * 0.1)


def scene_over():
    """What lies over a face: chains with a lock, and two crossed bones for the dead. 56 wide each."""
    r = Relief(112, 56)
    chained(r, 28, 28, 20)
    for s in (-1, 1):
        r.long_bone((84 - 17, 28 - s * 12), (84 + 17, 28 + s * 12), 2.6, 3 + (s > 0) * 3, 0.45, 1.7, 3 + s)
    return r


PARTS["over"] = {"over_locked": (0, 0, 56, 56), "over_freed": (56, 0, 56, 56)}


def scene_marks():
    """Round frames for faces (48 wide), and what else lies on a map (24 wide)."""
    r = Relief(56 * 4, 56 + 32)
    for i, kind in enumerate(("open", "locked", "freed", "big")):
        medal(r, 28 + i * 56, 28, 20, kind)
    y = 56 + 16
    at = lambda i: 16 + i * 32
    # You: an arrow of bone in a ring, which the game turns
    x = at(0)
    tip = [(x, y - 11), (x + 7.5, y + 8), (x, y + 3.5), (x - 7.5, y + 8)]
    r.plate(lambda a, b: polygon(a, b, tip), (x - 8, y - 12, x + 8, y + 9), 1, 3.4, 3.2, BONE, tone=0.95)
    r.groove([(x, y - 9), (x, y + 3)], 0.7, 0.8)
    # A watchfire, burning and cold: a bowl on three legs
    for i, lit in ((1, True), (2, False)):
        x = at(i)
        for s in (-1, 0, 1):
            r.rod([(x, y + 2, 2), (x + s * 5.5, y + 10, 1)], [1.3, 0.8], IRON, tone=0.5)
        r.ball(x, y + 1.5, 7.5, 4.2, 2, 4, IRON, tone=0.6)
        r.ball(x, y - 0.4, 6.4, 2.2, 5, 1.0, IRON, tone=0.05)
        if lit:
            r.shine(x, y - 0.5, 7, (1.0, 0.35, 0.06), 1.1)
            for dx, h, w in ((-3, 7, 2.0), (0.4, 11.5, 2.7), (3.4, 7.5, 1.9)):
                s2, u, v = r.area(x + dx - 4, y - 13, x + dx + 4, y + 1)
                up = np.clip((y - v) / h, 0, 1)
                m = (np.abs(u - x - dx - np.sin(up * 4) * 0.7) < w * np.sqrt(np.clip(up * 5, 0, 1)) * (1 - up) ** 0.8 + 0.05) & (v < y) & (v > y - h)
                r.lay(s2, 7 + 0 * u, m, CANDY)
                r.glow[s2] += m[..., None] * (np.array((1.0, 0.42, 0.07)) + (1 - up)[..., None] * np.array((0.5, 0.45, 0.2))).astype(np.float32) * 0.95
    # A grave, where blood was lost
    x = at(3)
    r.skull(x, y - 1, 7.2, 1, 0, 0.8, False)
    # What happens tonight: a bell
    x = at(4)
    bell = [(x - 2.2, y - 9), (x + 2.2, y - 9), (x + 4.6, y - 2), (x + 5.4, y + 4), (x + 8, y + 7), (x - 8, y + 7), (x - 5.4, y + 4), (x - 4.6, y - 2)]
    r.plate(lambda a, b: polygon(a, b, bell), (x - 8, y - 10, x + 8, y + 8), 1, 5, 5, GOLD, tone=0.6)
    r.ball(x, y + 8, 2.2, z=1, mat=GOLD, tone=0.4), r.ring(x, y - 10.5, 2.2, 0.8, GOLD, 2)
    # Where you want to go: a nail with a red thread
    x = at(5)
    r.rod([(x, y + 11, 1), (x, y - 4, 4)], [0.35, 1.3], SILVER, tone=0.8), r.ball(x, y - 6, 4.6, z=4, rz=3.4, mat=BLOOD)
    r.ring(x, y - 6, 4.7, 0.8, GOLD, 4, tone=0.7)
    # North
    x = at(6)
    for i in range(4):
        a = math.tau * i / 4 - math.pi / 2
        r.rod([(x, y + 2, 2.5), (x + math.cos(a) * (13 if i == 0 else 6), y + 2 + math.sin(a) * (13 if i == 0 else 6), 1)], [2.3, 0.1], SILVER, tone=0.8)
    r.ball(x, y + 2, 2.2, z=3, mat=BLOOD)
    return r


MINI = 130


def scene_window():
    """The small map: a round window of silver in a wreath of briar, held by a bone hand from above. 130 wide, its light is 47.5 in radius."""
    r = Relief(MINI, MINI + 10, seed=3)
    x = y = MINI / 2
    R = 47.5
    # the wreath behind the silver
    for k, (phase, thick, tone) in enumerate(((0.0, 2.0, 0.60), (math.pi, 1.7, 0.45))):
        line = [(x + math.cos(a) * (R + 7.2 + 2.6 * math.sin(a * 9 + phase)), y + math.sin(a) * (R + 7.2 + 2.6 * math.sin(a * 9 + phase))) for a in np.linspace(0.2, math.tau + 0.2, 40)]
        r.thorns(line, thick, 1 + k, 20 + k, WOOD, 8, 5.5, False, burn=0.2, tone=tone)
    r.ring(x, y, R + 2.6, 3.0, SILVER, 3, tone=0.42)
    r.ring(x, y, R + 5.0, 0.9, SILVER, 4, tone=0.6)
    r.ring(x, y, R + 0.6, 0.8, SILVER, 5, tone=0.8)
    for i in range(48):
        a = math.tau * i / 48
        big = i % 12 == 0
        r.ball(x + math.cos(a) * (R + 2.8), y + math.sin(a) * (R + 2.8), 0.75, z=5.6, rz=0.7, mat=SILVER, tone=0.85)
        if big and i != 36:
            r.rod([(x + math.cos(a) * (R + 6), y + math.sin(a) * (R + 6), 5), (x + math.cos(a) * (R - 4.5), y + math.sin(a) * (R - 4.5), 4)], [2.0, 0.15], SILVER, tone=0.7)
    for a, n in ((0.55, 2.4), (1.2, 2.0), (2.25, 2.5), (2.9, 2.0), (3.6, 2.2), (5.75, 2.1)):
        r.ball(x + math.cos(a) * (R + 9), y + math.sin(a) * (R + 9), n, z=4, mat=BLOOD)
    # North: a spike with a drop of blood, over everything
    r.rod([(x, y - R - 3, 8), (x, y - R - 12.5, 6)], [3.0, 0.15], SILVER, tone=0.8), r.rod([(x, y - R - 3, 8), (x, y - R + 6.5, 6)], [3.0, 0.15], SILVER, tone=0.8)
    for s in (-1, 1):
        r.rod(curve((x + s * 1, y - R - 2.5), (x + s * 6, y - R - 5.5), (x + s * 10.5, y - R - 2.0), n=8), [1.8, 1.3, 0.15], SILVER, z=7, tone=0.7)
    r.ball(x, y - R - 2.5, 2.9, z=9, mat=BLOOD)
    # Below: a slab for nothing but the weight of it, wax and a tooth
    r.puddle(x - 21, y + R + 3.0, 7, 2.6, 5, 2.0, 5, WAX, 4, 9)
    r.candle(x - 23, y + R + 2.5, 11, 2.9, 7, 8)
    r.candle(x - 16.5, y + R + 3.5, 6.5, 2.3, 8, 9)
    r.bleed(x + 31, y + R - 13, 13, 1.2, 3)
    s, u, v = r.area(0, 0, MINI, MINI)
    r.hole(s, np.hypot(u - x, v - y) < R - 0.2 - 99 * (r.z[s] > 3.9))
    return r


PARTS["marks"] = {**{f"medal_{n}": (i * 56, 0, 56, 56) for i, n in enumerate(("open", "locked", "freed", "big"))},
                  **{f"mark_{n}": (i * 32, 56, 32, 32) for i, n in enumerate(("here", "fire", "ash", "grave", "event", "goal", "north"))}}
PARTS["window"] = {"window": (0, 0, MINI, MINI + 10)}


def scene_tree():
    return altar_tree.carve(False)


def scene_blood():
    """The same tree with every channel full. make_altar.py keeps only the blood."""
    return altar_tree.carve(True)


def scene_nodes():
    return altar_tree.nodes()


def scene_boughs():
    return altar_tree.signs()


PARTS["nodes"] = {f"node_{kind}_{state}": (i * altar_tree.PITCH, j * altar_tree.PITCH, altar_tree.PITCH, altar_tree.PITCH) for j, kind in enumerate(altar_tree.SIZES) for i, state in enumerate(altar_tree.STATES)}
PARTS["boughs"] = {f"bough_{n}": (i * 64, 0, 64, 64) for i, n in enumerate(("Life", "Damage", "Speed", "Class"))}


# --- the display in the fight ---------------------------------------------------------------------------------------------------

HUD = (264, 92)
# What fills up, as x, y, width, height. RPGHudPaint.cpp has the same numbers
HUD_HEALTH, HUD_POOL, HUD_BREATH = (66, 12, 184, 18), (66, 36.5, 126, 9), (66, 50.5, 118, 5)
HUD_SEAL, HUD_SEAL_R, HUD_STONE, HUD_LEVEL = (34, 36), 20.5, (204, 41), (34, 70)
# Where the charge of the art lies on the ring, in degrees, clockwise from the right
HUD_PIPS = (150, 184, 218, 252, 286)


def trough(r, x, y, w, h, z, thick, tone=0.5, corner=2.0):
    """A hole through which one sees what is behind, with a silver lip."""
    edge = lambda a, b: rl.box(a, b, x, y, x + w, y + h, corner)
    r.line(edge, (x, y, x + w, y + h), thick, SILVER, z, tone=tone)
    s, u, v = r.area(x - 2, y - 2, x + w + 2, y + h + 2)
    r.hole(s, edge(u, v) < 0.15)


def scene_hud():
    """One silhouette for all classes: a vessel of blood on burnt wood, and the seal of the art at its left end."""
    w, h = HUD
    r = Relief(w, h, seed=21)
    x, y = HUD_SEAL
    body = lambda a, b: np.minimum(np.hypot(a - x, b - y) - 30.5, np.maximum(rl.box(a, b, 40, 5.5, 254, 59.5, 5), (b - 62) + np.maximum(a - 150, 0) * 0.26))
    r.plate(body, (0, 0, w, 72), 0, 4.5, 2.6, WOOD, burn=0.9, tone=0.42)
    r.plate(lambda a, b: np.maximum(np.maximum(np.hypot(a - x, b - y) - 30.5, 12.5 - np.hypot(a - x, b - y)), -1e3 * 0 - 99), (0, 0, 70, 70), 3, 3.0, 2.0, WOOD, burn=0.8, tone=0.5)
    # The vessel: a long bone above it, a briar below
    trough(r, *HUD_HEALTH, 5, 1.7, 0.55, 3)
    r.long_bone((57, 7.5), (254, 7.0), 3.0, 5.0, 0.28, 1.5, 4)
    for a in (98, 158, 218):
        r.rod([(a - 4, 7.3, 5.6), (a + 4, 7.3, 5.6)], [3.5, 3.5], SILVER, tone=0.4), r.wrap((a - 3.6, 7.3), (a + 3.6, 7.3), 3.6, 5, 0.5, 5.6, SILVER, 0.3)
        r.rod([(a, 10, 7), (a + 0.4, 14, 7.5), (a + 0.2, 17.5, 5.5)], [1.5, 1.0, 0.1], BONE, tone=0.4)
    r.thorns([(60, 33), (92, 31.8), (126, 34), (160, 32), (196, 34), (228, 32), (250, 33.5)], 1.15, 5.5, 5, WOOD, 7, 3.6, True, burn=0.2, tone=0.7)
    trough(r, *HUD_POOL, 4.8, 1.0, 0.45, 2)
    trough(r, *HUD_BREATH, 4.6, 0.8, 0.40, 1.5)
    # The end: three thorns of bone that close like a claw
    for a, b, c in ((8, 3.5, -3), (20, 14, 0), (32, 7, 3)):
        r.rod(curve((250, a + 1), (256, a * 0.9 + 2 + c * 0.2), (255 + b * 0.5, 20 + (a - 20) * 0.35), n=8), [3.2, 2.3, 0.2], BONE, z=5, tone=0.34)
    r.ball(252.5, 21, 3.4, z=7, mat=BLOOD), r.ring(252.5, 21, 3.5, 0.8, SILVER, 7, tone=0.7)
    # The socket of the weapon's own attack
    sx, sy = HUD_STONE
    r.ring(sx, sy, 8.4, 1.9, SILVER, 5, tone=0.5)
    for a in range(45, 360, 90):
        c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
        r.rod([(sx + c * 10.5, sy + n * 10.5, 5), (sx + c * 8.2, sy + n * 8.2, 8), (sx + c * 5.4, sy + n * 5.4, 7.5)], [1.5, 1.3, 0.15], SILVER, tone=0.65)
    s, u, v = r.area(sx - 8, sy - 8, sx + 8, sy + 8)
    r.hole(s, (np.hypot(u - sx, v - sy) < 6.7) & (r.z[s] < 7))
    # The seal
    R = HUD_SEAL_R
    r.ring(x, y, R + 2.6, 2.9, SILVER, 6, tone=0.5), r.ring(x, y, R + 0.4, 0.7, SILVER, 8, tone=0.8)
    for i in range(36):
        a = math.tau * i / 36
        r.ball(x + math.cos(a) * (R + 2.8), y + math.sin(a) * (R + 2.8), 0.62, z=8.6, rz=0.6, mat=SILVER, tone=0.9)
    for a in HUD_PIPS:   # Beds for the charge of the art
        c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
        r.ball(x + c * (R + 5.5), y + n * (R + 5.5), 5.6, z=5, rz=3.6, mat=SILVER, tone=0.45), r.dent(x + c * (R + 5.5), y + n * (R + 5.5), 4.0, 4.0, 3.5)
    s, u, v = r.area(x - R, y - R, x + R, y + R)
    r.hole(s, np.hypot(u - x, v - y) < R - 0.1)
    # The level, on a little shield
    lx, ly = HUD_LEVEL
    shield = [(lx - 13, ly - 9), (lx + 13, ly - 9), (lx + 12, ly + 3), (lx, ly + 12), (lx - 12, ly + 3)]
    r.plate(lambda a, b: polygon(a, b, shield), (lx - 13, ly - 9, lx + 13, ly + 12), 7, 3, 1.8, SILVER, tone=0.35)
    s, u, v = r.area(lx - 13, ly - 9, lx + 13, ly + 12)
    d = polygon(u, v, shield)
    r.cut(s, 1.8 * rl.smooth(-1.8, -2.8, d)), np.copyto(r.mat[s], LEATHER, where=d < -2.6), np.copyto(r.tone[s], 0.06, where=d < -2.6)
    r.bleed(91, 60, 9, 0.9, 3), r.bleed(226, 28, 12, 1.0, 5)
    return r


BOSS = (384, 62)
BOSS_BAR = (48, 27, 288, 12)


def scene_boss():
    """The life of a boss: a vessel between two hands, and its face in a wreath above the middle (that is medal_big)."""
    w, h = BOSS
    r = Relief(w, h, seed=9)
    x, y, bw, bh = BOSS_BAR
    r.plate(lambda a, b: rl.box(a, b, x - 8, y - 6, x + bw + 8, y + bh + 6, 3), (x - 8, y - 6, x + bw + 8, y + bh + 6), 0, 4.5, 2.5, WOOD, burn=0.9, tone=0.42)
    trough(r, x, y, bw, bh, 5, 1.6, 0.5, 2)
    for side in (-1, 1):
        a = (w / 2 + side * 30, y - 5)
        b = (w / 2 + side * 152, y - 5)
        r.long_bone(a, b, 2.7, 4.5, 0.28, 1.5, 3 + side)
        r.thorns([(w / 2 + side * 6, y + bh + 5), (w / 2 + side * 50, y + bh + 4), (w / 2 + side * 95, y + bh + 6), (w / 2 + side * 140, y + bh + 4.5)], 1.2, 5, 4 + side, WOOD, 8, 4, True, burn=0.2, tone=0.7)
        # A hand that holds it
        hx = w / 2 + side * (bw / 2 + 24)
        cy = y + bh / 2
        r.ball(hx, cy, 13, 10, 2, 6, BONE, soft=1.5, tone=0.30)
        for i in range(4):
            fy = cy + (i - 1.5) * 6.4
            r.finger([(hx - side * 1, cy + (i - 1.5) * 4.4), (hx - side * 11, fy - 0.5), (hx - side * 23, fy + (i - 1.5) * 0.4), (hx - side * (33 - abs(i - 1.5) * 3), fy + (1.5 - i) * 0.8)], 3.0, (5, 10, 10, 5), tone=0.30)
        r.finger([(hx + side * 2, cy + 7), (hx - side * 5, cy + 14), (hx - side * 15, cy + 15)], 2.9, (4, 8, 7), tone=0.30)
        r.rod([(hx + side * 9, cy, 2), (hx + side * 21, cy + 1, 1)], [7.0, 5.0], BONE, soft=1.5, tone=0.26)
        r.rod([(hx + side * 13, cy, 3), (hx + side * 19, cy, 2.6)], [8.0, 7.4], SILVER, tone=0.4), r.wrap((hx + side * 12, cy), (hx + side * 20, cy), 8, 5, 0.7, 3, SILVER, 0.2)
    return r


PARTS["hud"] = {"hud": (0, 0, *HUD)}
PARTS["boss"] = {"boss": (0, 0, *BOSS)}


DOOR = (116, 160)


def door(r, x, y, state):
    """A door of the shrine at a watchfire: cold, burning under the hand, or shut with bars."""
    w, h = 104, 146
    lit, shut = state == "lit", state == "shut"
    arch = lambda q: (lambda a, b: pointed(a, b, x + q, x + w - q, y + h - q * 0.6, y + 62, 0.62))
    top = (x - 2, y - 4, x + w + 2, y + h + 2)
    r.plate(arch(0), top, 0, 8, 3, WOOD, burn=0.95 if lit else 0.6, tone=0.34 if shut else 0.48, grain=1)
    s, u, v = r.area(*top)
    d = arch(13)(u, v)
    r.cut(s, 6.5 * rl.smooth(0.5, -3, d))
    r.burn[s] = np.where(d < 0, 0.12, r.burn[s])
    r.tone[s] = np.where(d < 0, 0.05, r.tone[s])
    metal, tone = (IRON, 0.35) if shut else (SILVER, 0.75 if lit else 0.5)
    r.line(arch(13), top, 1.0, metal, 5.2, tone=tone), r.line(arch(8.5), top, 2.0, WOOD, 6.5, tone=0.62, burn=0.15), r.line(arch(3), top, 1.1, WOOD, 7.0, tone=0.5, burn=0.3)
    peak = rl.crown(x + 0, x + w, y + 62, 0.62)
    r.ball(x + w / 2, peak + 2, 4.0, z=8, mat=metal, tone=tone), r.ball(x + w / 2, peak + 2, 1.9, z=11, mat=BLOOD)
    for side in (-1, 1):
        px = x + w / 2 + side * (w / 2 - 3)
        r.ball(px, y + 64, 3.4, 2.4, 8, 2.6, metal, tone=tone), r.ball(px, y + h - 2, 4.2, 3.0, 7, 2.8, WOOD, tone=0.5, burn=0.3)
    if lit:
        r.heat[s] = np.where(d > 0, 1.0, r.heat[s])
        r.glow[s] += (np.where(d < 0, 0.16 * rl.smooth(y + 20, y + h, v), 0))[..., None] * np.array((1.0, 0.32, 0.07), np.float32)
    if shut:
        for i in range(4):
            bx = x + 25 + i * 18
            r.rod([(bx, y + 34 - 12 * (i in (1, 2)), 5), (bx, y + h - 9, 5)], [1.7, 1.7], IRON, tone=0.45)
        for by in (y + 66, y + 110):
            r.rod([(x + 14, by, 6), (x + w - 14, by, 6)], [1.5, 1.5], IRON, tone=0.5)


def scene_doors():
    r = Relief(DOOR[0] * 3, DOOR[1])
    for i, state in enumerate(("cold", "lit", "shut")):
        door(r, 6 + i * DOOR[0], 10, state)
    return r


PARTS["doors"] = {f"door_{n}": (i * DOOR[0], 0, *DOOR) for i, n in enumerate(("cold", "lit", "shut"))}


# --- the work at the anvil: the heat in its trough, the rings of a strike ---------------------------------------------------

HEAT = (320, 44)
HEAT_IN = (20, 16, 300, 30)   # the coals lie here; the share 1.1 is the right end


def scene_heat():
    r = Relief(HEAT[0], HEAT[1] * 2)
    x0, y0, x1, y1 = HEAT_IN
    board(r, 8, 8, 312, 38, 0, 6, 3, 0.8, 0, 0.35, 5)
    r.line(lambda x, y: np.abs(rl.box(x, y, x0 - 2.5, y0 - 2.5, x1 + 2.5, y1 + 2.5, 4)) - 0.2, (x0 - 6, y0 - 6, x1 + 6, y1 + 6), 1.5, SILVER, 5.5, tone=0.5)
    s, x, y = r.area(x0 - 2, y0 - 2, x1 + 2, y1 + 2)
    r.cut(s, 5.5 * rl.smooth(0.8, -1.2, rl.box(x, y, x0, y0, x1, y1, 3)))
    for at in (4, 316):
        r.ball(at + (4 if at < 9 else -4), 23, 6, 9, 4, 5, IRON, tone=0.4)
        r.ball(at + (4 if at < 9 else -4), 23, 2.2, 2.2, 8, 2, SILVER, tone=0.6)
    for share, way in ((0.70, 1), (0.90, -1)):
        # Two golden claws hold the right heat between them
        x = x0 + (x1 - x0) * share / 1.1
        r.rod([(x - way * 7, 4, 7), (x - way * 5, 10, 11), (x - way * 1, 17, 11), (x + way * 0.8, 24, 7)], [3.0, 2.8, 1.9, 0.3], GOLD, tone=0.6)
        r.rod([(x - way * 7, 42, 7), (x - way * 5, 36, 11), (x - way * 1, 31, 11), (x + way * 0.8, 25, 7)], [2.6, 2.4, 1.6, 0.3], GOLD, tone=0.6)
        for y in (6, 40):
            r.ball(x - way * 7, y, 3.6, 3.6, 7, 3, GOLD, tone=0.5)
    # The coals of a full trough, cut off where the heat ends
    top = HEAT[1] + 8
    rng = np.random.default_rng(5)
    for i in range(620):
        x, y, n = rng.uniform(x0, x1), rng.uniform(top, top + 14), rng.uniform(1.6, 3.4)
        r.ball(x, y, n, n * rng.uniform(0.7, 1), rng.uniform(0, 2), n, WOOD, turn=rng.uniform(0, 3), tone=0.4, burn=1.0)
    s, x, y = r.area(x0, top, x1, top + 14, 0)
    hot = rl.smooth(3.2, 1.6, r.z[s]) * (0.5 + 0.9 * rl.noise(x * 0.25, y * 0.25, 8))
    share = np.clip((x - x0) / (x1 - x0), 0, 1)
    fire = np.stack([0.5 + 1.1 * share, 0.06 + 0.75 * share ** 1.6, 0.01 + 0.45 * share ** 4], -1)
    r.glow[s] += fire * (0.35 + 1.5 * hot)[..., None]
    return r


PARTS["heat"] = {"heat_trough": (0, 0, *HEAT), "heat_coals": (HEAT_IN[0], HEAT[1] + 8, HEAT_IN[2] - HEAT_IN[0], 14)}


def scene_rings():
    r = Relief(200, 100)
    # Where a blow is right: a golden band between two rows of teeth
    r.ring(36, 50, 26, 2.2, GOLD, 4, tone=0.6)
    r.ring(36, 50, 31, 0.9, SILVER, 2, tone=0.5)
    r.ring(36, 50, 21, 0.9, SILVER, 2, tone=0.5)
    for i in range(12):
        a = i * math.tau / 12
        c, n = math.cos(a), math.sin(a)
        r.rod([(36 + c * 29, 50 + n * 29, 3), (36 + c * 35, 50 + n * 35, 3)], [1.7, 0.2], BONE, tone=0.5)
    for i in range(4):
        a = (i + 0.5) * math.tau / 4
        r.ball(36 + math.cos(a) * 26, 50 + math.sin(a) * 26, 3.4, 3.4, 5, 3, CANDY, tone=0.5)
        s, x, y = r.area(36 + math.cos(a) * 26 - 4, 50 + math.sin(a) * 26 - 4, 36 + math.cos(a) * 26 + 4, 50 + math.sin(a) * 26 + 4)
        r.tint[s] = np.where((np.hypot(x - 36 - math.cos(a) * 26, y - 50 - math.sin(a) * 26) < 3.6)[..., None], (0.55, 0.01, 0.02), r.tint[s])
    # The ring that closes: a wire of hot iron
    r.ring(140, 50, 44, 1.5, IRON, 2, tone=0.5)
    s, x, y = r.area(90, 0, 190, 100, 0)
    d = np.abs(np.hypot(x - 140, y - 50) - 44)
    flick = 0.7 + 0.6 * rl.noise(np.arctan2(y - 50, x - 140) * 7 + 30, d * 0.2, 4)
    r.glow[s] += np.array((1.5, 0.50, 0.12)) * (rl.smooth(1.7, 0.3, d) * flick)[..., None]
    return r


PARTS["rings"] = {"ring_goal": (0, 14, 72, 72), "ring_hot": (92, 2, 96, 96)}


# --- the name of the game ---------------------------------------------------------------------------------------------------

LOGO = (500, 150)


def distance(there, most):
    """From each point that is there to the next that is not, in pixels, up to most."""
    down = np.full(there.shape, most, np.float32)
    for rows in (range(there.shape[0]), range(there.shape[0] - 1, -1, -1)):
        run = np.full(there.shape[1], most, np.float32)
        for row in rows:
            run = np.where(there[row], np.minimum(run + 1, most), 0)
            down[row] = np.minimum(down[row], run)
    best, square = down ** 2, np.pad(down ** 2, ((0, 0), (most, most)), constant_values=most ** 2)
    for step in range(-most, most + 1):
        best = np.minimum(best, square[:, most + step:most + step + there.shape[1]] + step * step)
    return np.sqrt(best)


def letter_field(text, size, w, h, k, x, base):
    """How deep each point lies inside of letters of the title cut, in units; less than nothing outside."""
    from PIL import ImageDraw, ImageFont
    font = ImageFont.truetype(str(HERE.parents[1] / "Content" / "UI" / "Fonts" / "PirataOne-Regular.ttf"), round(size * k))
    picture = Image.new("L", (w * k, h * k))
    wide = font.getlength(text)
    ImageDraw.Draw(picture).text((x * k - wide / 2, base * k), text, 255, font, anchor="ls")
    there = np.asarray(picture) > 127
    return (distance(there, 9 * k) - distance(~there, 9 * k)) / k


def scene_logo():
    w, h = LOGO
    r = Relief(w, h)
    inside = letter_field("Gravetoll", 122, w, h, r.k, w / 2, 102)
    s, x, y = r.area(0, 0, w, h, 0)
    inside = inside[s]
    # Burnt wood behind, silver around, and letters cut like a blade: two faces that meet in a ridge
    worn = rl.noise(x * 0.10, y * 0.10, 3)
    r.lay(s, 3.0 * np.sqrt(np.clip((inside + 4.6) / 3, 0, 1)), inside > -4.6 + worn * 1.2, WOOD, tone=0.35, burn=0.9, grain=0)
    r.lay(s, 3.0 + 1.3 * np.sqrt(np.clip(1 - ((inside + 0.6) / 1.3) ** 2, 0, 1)), np.abs(inside + 0.6) < 1.3, GOLD, tone=0.5)
    r.lay(s, 3.2 + np.minimum(inside, 7) * 0.95 - 0.5 * rl.noise(x * 0.3, y * 0.05, 9), inside > 0.3, BONE, tone=0.62)
    r.thorns([(28, 120), (100, 108), (160, 124), (246, 116)], 1.5, 5, 2, every=8, long=4.5, burn=0.3, tone=0.6)
    r.thorns([(472, 120), (400, 108), (340, 124), (254, 116)], 1.5, 5, 3, every=8, long=4.5, burn=0.3, tone=0.6)
    r.skull(250, 118, 15, 8, 0, 0.55)
    rng = np.random.default_rng(12)
    for at in (74, 122, 176, 214, 268, 322, 356, 408):
        column = np.nonzero(inside[:, int(at * r.k)] > 1.5)[0]
        if len(column):
            r.bleed(at, column[-1] / r.k - 3, rng.uniform(9, 24), rng.uniform(0.9, 1.5), int(at))
    return r


PARTS["logo"] = {"logo": (0, 0, *LOGO)}


def crop(r, x0, y0, x1, y1):
    k = r.k
    s = (slice(int(y0 * k), int(y1 * k)), slice(int(x0 * k), int(x1 * k)))
    for name in ("z", "mat", "tone", "burn", "heat", "grain", "glow", "spill"):
        setattr(r, name, getattr(r, name)[s])
    r.w, r.h = x1 - x0, y1 - y0
    r.lights = [(a - x0, b - y0, *rest) for a, b, *rest in r.lights]
    return r


SCENES = {n[6:]: f for n, f in list(globals().items()) if n.startswith("scene_")}


# --- light ----------------------------------------------------------------------------------------------------------------

def look(name, data):
    """A quick light without Blender."""
    z = data["height"]
    there = z > rl.NOTHING / 2
    h = np.where(there, z, 0)
    gy, gx = np.gradient(h * data["detail"])
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    key = np.array((-0.55, -0.62, 0.62))
    lit = np.clip((n * key).sum(-1), 0, 1)
    hi = np.clip((n * (np.array((-0.3, -0.35, 0.9)))).sum(-1), 0, 1) ** (4 + 40 * (1 - data["rough"])) * (1 - data["rough"])
    hole = np.clip(1 + 0.10 * (h - rl.blur(h, 12)), 0.3, 1.2)
    c = (data["colour"] ** 2.2) * ((0.25 + 2.2 * lit) * hole)[..., None] + (hi * 1.6)[..., None] * np.where(data["metal"][..., None] > 0.5, data["colour"], 0.25) + data["glow"]
    c = np.clip(c, 0, 1) ** (1 / 2.2)
    out = np.dstack([c, there.astype(np.float32)])
    OUT.mkdir(exist_ok=True)
    Image.fromarray(np.uint8(out * 255)).save(OUT / f"{name}_look.png")


def carve(job):
    """One scene, in a process of its own."""
    name, what = job
    begun = time.time()
    rl.DETAIL = 4 if what == "draw" else 2
    data = SCENES[name]().paint()
    if what == "look":
        look(name, data)
    else:
        np.savez(OUT / f"{name}.npz", **data)
    return f"{name}: carved in {time.time() - begun:.0f} s"


def forge(what, names, samples):
    OUT.mkdir(exist_ok=True)
    FORGED.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(3) as pool:
        for line in pool.map(carve, [(n, what) for n in names]):
            print(line, flush=True)
    if what == "look":
        return
    script = HERE.parent / "Blender" / "quiet.ps1"
    for name in names:
        done = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), "ui_relief.py", str(OUT), name, "--samples", str(samples)], capture_output=True, text=True)
        print(done.stdout[-1500:].strip(), done.stderr[-500:], flush=True)
        (OUT / f"{name}.npz").unlink()
        if what == "draw":
            Image.open(OUT / f"{name}.png").save(FORGED / f"{name}.webp", quality=95, method=3, exact=True)


if __name__ == "__main__":
    forge(sys.argv[1], [a for a in sys.argv[2:] if not a.startswith("--")], int(next((a[10:] for a in sys.argv if a.startswith("--samples=")), 32)))
