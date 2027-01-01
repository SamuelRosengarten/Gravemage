"""Sculpts the forged parts of the HUD in Blender, with the sculptor and the painter of the characters, and renders them from the front.

    blender --background --factory-startup --python Tools/UI/hud_forge.py -- [--only Mage,Flask] [--draft]

Writes Tools/UI/forged/<Name>.webp, six pixels per art pixel, and eyes.json with the places of the eyes. hud.py brings them to the three scales
of the interface. --draft writes smaller ones to Tools/UI/out. Uses the processor only: the graphics card belongs to the game.

World: +X comes towards the eye, +Y goes right and +Z up, like in front of a character. One unit is one art pixel. P(x, y, depth) is a place
in the picture. The frames are the heads of our own heroes in what each of them would have for a frame:
bones, old gold and wax, hacked iron and a wolf, gilded steel, leather and daggers.
"""

import argparse
import json
import math
import random
import sys
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(HERE.parent / "Blender")]
# paintwork.py saves pictures with Pillow, which Blender does not have. Only its rules are used here.
pil = types.ModuleType("PIL")
pil.Image = types.SimpleNamespace(Quantize=types.SimpleNamespace(MEDIANCUT=0))
sys.modules.setdefault("PIL", pil)

import bpy
import numpy as np
from mathutils import Vector

import heroes
import paintwork
import rpg_blender
import sculpt
from brood import put
from figures import sheet
from hud_layout import (BELL, BELL_SWINGS, BRAZIER, CLOCK, FLOURISH, FUSE, LOCK, BOSS_CAP, BOSS_CREST, BOSS_HIGH, BOSS_LONG, BOSS_TALL, BOSS_TOP, CHANNEL, CREST, FLASK, FLASK_BELLY, HEALTH, LEVEL, OATH, OATH_WAX,
                        RESOURCE, STEPS, STONE, STONE_RADIUS, BLOCK)
from oathbound import long_bone, rim, rivets
from rpg_mesh import ball, cone, gem
from sculpted import Sculpted
import pieces
import trophies
from pieces import P, sheet_of as plate

SCALE = 6


# --- pieces ---------------------------------------------------------------------------------------------------------

class Frame(pieces.Drawing):
    """A drawing with a banner behind it."""

    def banner(self, colors, seed, low, tails, tint=(0.5, 0.48, 0.52), second=None, depth=-8.0, folds=2.6, x0=70, x1=262):
        """Torn cloth that hangs behind the flasks, long at the head and short at the far end. Dark, because numbers stand on it.

        low: how far down it hangs at both ends. tails: where it was torn, as (x, how far up)."""
        chance, top, columns = random.Random(seed), LOW - 1, 44
        grid, hem = [], []
        for j in range(columns + 1):
            t = j / columns
            x = x0 + (x1 - x0) * t
            y = low[0] + (low[1] - low[0]) * t + chance.uniform(-1.6, 1.6)
            for at, up in tails:
                y -= up * max(0.0, 1 - abs(x - at) / (up * 0.42))
            hem.append((x, y))
        for share_ in (0, 0.25, 0.5, 0.75, 1.0):
            grid.append([(depth + folds * (0.45 + 0.75 * share_) * (math.sin(x * 0.42 + seed) + 0.5 * math.sin(x * 0.19 + 2 * seed)) - 5 * share_, x + 1.2 * share_ * math.sin(x * 0.3), -(top + (y - top) * share_)) for x, y in hem])
        xs, ys = [x for x, _ in hem], [y for _, y in hem]
        edge = lambda q: np.interp(q[:, 1], xs, ys) + q[:, 2]
        look = dict(pattern=lambda q: (edge(q) > 2.2) & (edge(q) < 4.6), second=second) if second else {}
        self.add(sheet(grid, 1.6), "robe", sub=2, colors=colors, tint=tint, **look)


STEEL, BRASS, IRON = dict(colors="STEELS", rust=0.25), dict(colors="BRASSES", rust=0.06), dict(colors="IRONS", rust=0.55)


def strip(x0, y0, x1, y1, seed=0, bite=0.0, step=7.0):
    """A long bar with edges that were hit now and then."""
    chance = random.Random(seed)
    top, low = [], []
    x = x0
    while x < x1 - 1:
        top.append((x, y0 + (chance.uniform(0.3, 1) * bite if chance.random() < 0.4 else chance.uniform(0, 0.25) * bite)))
        low.append((x, y1 - (chance.uniform(0.3, 1) * bite if chance.random() < 0.4 else chance.uniform(0, 0.25) * bite)))
        x += step * chance.uniform(0.6, 1.3)
    return [*top, (x1, y0), (x1, y1), *reversed(low)]


def socket(m, look, trim):
    """The setting of the stone, and the arm that carries it."""
    x, y = STONE
    m.hoop(x, y, STONE_RADIUS + 1.9, 2.1, 2.0, **look)
    m.hoop(x, y, STONE_RADIUS + 0.5, 0.8, 3.6, **trim)
    for a in (45, 135, 225, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.rod([(x + c * 11.5, y + s * 11.5, 0.5), (x + c * 8.6, y + s * 8.6, 4.8), (x + c * 5.2, y + s * 5.2, 4.0)], [1.7, 1.5, 0.35], count=8, **trim)


def tab(m, look, paint="metal"):
    """Behind the key of the attack, so that it can be read on any ground."""
    m.plate([(234, 41.5), (256, 41.5), (258, 45), (257, 55.5), (253, 59), (234, 59)], -4, -0.5, paint, **look)


def well(m, colors="SHROUDS"):
    """The dark behind the head."""
    x, y = CREST
    ring = [(x + 30.6 * math.cos(a), y + 30.6 * math.sin(a)) for a in (math.tau * i / 40 for i in range(40))]
    m.plate(ring, -20, -17, "leather", colors=colors, tint=(0.34, 0.30, 0.40), detail=0.5)


# --- the heads ------------------------------------------------------------------------------------------------------

HEADS = {
    # cm to units, turned to the right, tipped down, and the point of the figure that lies in the middle of the ring.
    "Mage": (1.56, 30, 4, (1.0, 0.0, 133.0)),
    "Warrior": (1.84, 32, 0, (1.0, 0.0, 124.8)),
    "Guardian": (1.84, 34, 2, (0.0, 0.0, 131.5)),
    "Assassin": (2.05, 32, 2, (0.0, 0.0, 128.5)),
}
# The brightest heads would shout louder than the blood beside them.
DIMMED = {"Guardian": 0.66, "Assassin": 0.84, "Warrior": 0.90}
OF_A_HEAD = ("head", "hat1", "hat2", "hood1", "braid1")


def head_of(name):
    """The parts of a hero that move with the head."""
    fig = Sculpted(name)
    getattr(heroes, name.lower())(fig)
    kept = []
    for index, part in enumerate(fig.parts):
        weights = fig.weigh(index, part["verts"])
        share = sum(w for pairs in weights for b, w in pairs if b in OF_A_HEAD) / len(weights)
        if share > 0.45:
            kept.append(part)
    fig.parts = kept
    return fig


def placed(name):
    size, yaw, pitch, middle = HEADS[name]
    a, b = math.radians(yaw), math.radians(pitch)
    turn = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]) @ np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    return lambda v: ((np.asarray(v, float) - middle) @ turn.T * size + np.array(P(*CREST, 2.0))).astype(np.float32)


# --- the four frames ------------------------------------------------------------------------------------------------

HX0, HX1 = HEALTH[0], HEALTH[0] + HEALTH[2]
TOP, MID, LOW = HEALTH[1] - 4.0, (HEALTH[1] + HEALTH[3] + RESOURCE[1]) / 2, RESOURCE[1] + RESOURCE[3] + 3.2
RX1 = RESOURCE[0] + RESOURCE[2]
CX, CY = CREST
INNER, OUTER = CHANNEL[0] - 1.5, CHANNEL[1] + 2.4


def around(r, degrees):
    a = math.radians(degrees)
    return CX + r * math.cos(a), CY + r * math.sin(a)


def crescent(a0, a1, wide, inner=None):
    """A sickle on the right side of the ring, from which the bars grow."""
    inner = inner or CHANNEL[1] + 0.3
    turns = np.linspace(a0, a1, 22)
    swell = np.sin(np.pi * (turns - a0) / (a1 - a0)) ** 0.7
    return [around(inner, a) for a in turns] + [around(inner + 2.5 + wide * k, a) for a, k in zip(turns[::-1], swell[::-1])]


def mage(m):
    well(m)
    gold = dict(colors="GILDED", rust=0.05, tint=(0.82, 0.76, 0.74))
    m.hoop(CX, CY, INNER, 1.5, 1.0, **gold)
    # The ring: bones of other people, end to end, in sleeves of old gold.
    for i in range(9):
        a, b = 40 * i + 6, 40 * i + 42
        m.bone((*around(OUTER + 0.6, a), 0.6), (*around(OUTER + 0.6, b), 0.6), 1.75, 0, tint=(1.04, 1.0, 0.94))
        mid = around(OUTER + 1.7, (a + b) / 2)
        m.rod([(*around(OUTER + 0.8, a - 5.5), 1.0), (*around(OUTER + 1.2, a - 1.5), 1.4), (*around(OUTER + 0.8, a + 2.5), 1.0)], [2.9, 3.3, 2.9], count=7, **gold)
    m.plate(crescent(-74, 42, 7.5), -3, 3.0, colors="SOOTS", rust=0.1)
    line = crescent(-74, 42, 7.5)[22:]
    m.rod([(x, y, 3.2) for x, y in line[::3]], [1.5] * 3, count=30, **gold)
    for a in (-56, -28, 0, 26):
        m.rod([(*around(CHANNEL[1] - 1, a), 4.5), (*around(OUTER + 2, a), 5.4), (*around(OUTER + 6.5, a), 2.5)], [0.7, 1.9, 1.5], "bone", count=9)
    # Rails: long bones above, a rod wound with wire in the middle, thin bones below.
    for a, b in ((70, 136), (136, 204), (204, 270)):
        m.bone((a, TOP - 0.2, 0), (b, TOP - 0.2, 0), 2.9, tint=(0.94, 0.90, 0.84), detail=0.5)
    for x in (136, 204):
        m.rod([(x - 4.5, TOP - 0.4, 0.4), (x, TOP - 0.4, 0.8), (x + 4.5, TOP - 0.4, 0.4)], [3.9, 4.5, 3.9], count=8, **gold)
    m.rod([(74, MID, 0), (272, MID, 0)], [3.8, 3.8], count=40, flat=0.9, tint=(0.66, 0.60, 0.62), colors="BRASSES", rust=0.1)
    m.rod([(80 + i * 0.95, MID + 3.9 * math.sin(i * 0.9), 3.9 * math.cos(i * 0.9)) for i in range(200)], [0.8] * 3, count=800, sides=6, sub=0, **gold)
    for a, b in ((80, 148), (148, 217)):
        m.bone((a, LOW + 0.2, 0), (b, LOW + 0.2, 0), 2.2, tint=(0.88, 0.84, 0.80), detail=0.5)
    m.rod([(144.5, LOW + 0.4, 0.3), (151.5, LOW + 0.4, 0.3)], [3.3, 3.3], count=6, **gold)
    # Finger bones hold the glass.
    for x in (128, 222):
        for s, y in ((1, TOP), (-1, MID - 1.5)):
            m.rod([(x, y - s * 2, 2), (x + 0.8, y + s * 2.5, 5.2), (x, y + s * 6.4, 3.4)], [1.7, 1.25, 0.3], "bone", count=8)
        m.hoop(x, TOP - 0.3, 2.2, 0.9, 3.4, **gold)
    # The end: the hand of bones from his staff, and the light it will not let go.
    ex, ey = HX1 + 9, (TOP + MID) / 2
    m.plate([(HX1 - 1, TOP - 3.4), (HX1 + 5, TOP - 1.5), (HX1 + 7.5, ey), (HX1 + 5, MID + 2), (HX1 - 1, MID + 3.4)], -3, 3, **gold)
    m.add(gem(5.4, 20, 6), "eye", P(ex - 5, ey, 1.5), (-90, 0, 0), sub=0, color=heroes.LILAC, glow=0.5)
    for s, d, r in ((-1, 3.5, 9.4), (1, 3.5, 9.4), (-0.25, 7.5, 6), (-0.9, -3, 8.0), (0.9, -3, 8.0)):
        m.rod([(HX1 + 2, ey + s * 5, d * 0.6), (ex, ey + s * r, d), (ex + 7, ey + s * r * 0.95, d + 0.4), (ex + 13, ey + s * r * 0.55, d * 0.8), (ex + 17.5, ey + s * r * 0.14, d * 0.5)], [1.7, 1.25, 1.75, 1.1, 0.25], "bone", count=14)
    socket(m, gold, gold)
    tab(m, dict(colors="SOOTS", rust=0.1))
    m.banner("VIOLETS", 4, (105, 93), ((112, 15), (171, 12), (226, 16), (264, 22)), (0.40, 0.34, 0.46), second="GILDED")
    # The level stands on a slab with candles beside it.
    lx, ly = LEVEL
    m.plate([(lx - 18, ly - 9), (lx + 18, ly - 9), (lx + 20, ly), (lx + 14, ly + 10), (lx - 14, ly + 10), (lx - 20, ly)], 5, 10, colors="SOOTS", rust=0.1)
    edge = [(lx - 18, ly - 9, 10), (lx + 18, ly - 9, 10), (lx + 20, ly, 10), (lx + 14, ly + 10, 10), (lx - 14, ly + 10, 10), (lx - 20, ly, 10), (lx - 18, ly - 9, 10)]
    for a, b in zip(edge, edge[1:]):
        m.rod([a, b], [1.3, 1.3], count=6, **gold)
    for i, (x, y, h, r) in enumerate(((15, 92, 15, 3.1), (22.5, 94, 9, 2.8), (8, 94, 8, 2.5))):
        heroes.candle(m, P(x, y, 9), h, r, None, i + 3)
    m.plate([(2, 93.5), (28, 93.5), (26, 97), (20, 99), (8, 99)], 3, 14, **gold)


def warrior(m):
    well(m, "SOOTS")
    rust, red = dict(colors="IRONS", rust=0.62), dict(colors="RUSTS", rust=0.5)
    m.hoop(CX, CY, INNER, 1.6, 1.0, **red)
    # The ring: hacked plates, riveted over each other, with spikes on the side where the blows come from.
    for i in range(7):
        a = 51.4 * i - 8
        arc = [around(CHANNEL[1] + 0.2, a + t) for t in np.linspace(0, 54, 8)] + [around(CHANNEL[1] + (5.6 if i % 2 else 6.6), a + t) for t in np.linspace(54, 0, 8)]
        m.plate(arc, -2 + (i % 2), 3.2 + (i % 2), **(rust if i % 3 else IRON))
        m.studs([(*around(OUTER + 0.6, a + 5), 4.0 + i % 2), (*around(OUTER + 0.6, a + 49), 4.0 + i % 2)], 1.25, colors="IRONS", rust=0.2)
    for a, long in ((128, 9), (157, 12), (186, 14), (215, 12), (244, 9)):
        m.spike(*around(OUTER + 2, a), a, long, 3.0, 1.0, colors="STEELS", rust=0.4)
    # Rails: bars that were swords once. Below hangs a chain.
    m.plate(crescent(-78, 46, 10), -3, 3.6, **rust)
    m.plate(crescent(-66, 34, 5.5, OUTER - 1), 3, 5.4, colors="STEELS", rust=0.45)
    m.studs([(*around(OUTER + 3.2, a), 6.0) for a in (-50, -25, 0, 22)], 1.9, colors="RUSTS", rust=0.3)
    m.plate(strip(66, TOP - 5.4, HX1 + 4, TOP + 3.4, 5, 3.0), -3, 3, **rust)
    m.plate(strip(82, TOP - 1.2, HX1 + 2, TOP + 3.0, 6, 0.8), 2, 4.4, colors="STEELS", rust=0.35)
    m.plate(strip(80, MID - 4.9, HX1 + 2, MID + 4.9, 7, 1.0), -3, 3.4, **rust)
    m.studs([(x, MID, 4.0) for x in range(92, 262, 28)], 1.9, colors="RUSTS", rust=0.3)
    m.chain([(78, LOW, 1), (150, LOW + 1.5, 1), (218, LOW, 1)], 5.2, 1.5, colors="IRONS", rust=0.4)
    # Leather straps and nails hold the vessel.
    for x in (126, 220):
        for s, y in ((1, TOP - 2), (-1, MID + 1)):
            m.plate([(x - 3.6, y - s * 2.4), (x + 3.6, y - s * 2.4), (x + 2.6, y + s * 5.4), (x, y + s * 8.6), (x - 2.6, y + s * 5.4)], 1, 5.0, colors="IRONS", rust=0.5)
            m.studs([(x, y + s * 1.5, 5.6)], 1.5, colors="RUSTS", rust=0.2)
    # The end: the broken point of a greatsword.
    ey = (TOP + MID) / 2
    m.plate([(HX1 - 1, TOP - 7), (HX1 + 6, TOP - 5), (HX1 + 6, MID + 6), (HX1 - 1, MID + 7.5)], -3, 4.6, **rust)
    m.plate([(HX1 + 4, ey - 9), (HX1 + 13, ey - 8.4), (HX1 + 15, ey - 5.8), (HX1 + 17.5, ey - 7.4), (HX1 + 30, ey + 3), (HX1 + 17, ey + 7.6), (HX1 + 14.5, ey + 5.5), (HX1 + 12, ey + 8.6), (HX1 + 4, ey + 9)], -1.6, 2.2, colors="STEELS", rust=0.25)
    m.plate([(HX1 + 4, ey - 2), (HX1 + 17, ey - 1.2), (HX1 + 17, ey + 1.2), (HX1 + 4, ey + 2)], 2, 3.2, colors="IRONS", rust=0.5)
    m.studs([(HX1 + 2.6, TOP - 2, 5), (HX1 + 2.6, MID + 2, 5)], 1.8, colors="RUSTS", rust=0.3)
    socket(m, rust, dict(colors="RUSTS", rust=0.35))
    tab(m, dict(colors="SOOTS", rust=0.4))
    # The wolf, and a red rag under it.
    m.banner("CRIMSONS", 9, (107, 92), ((96, 14), (136, 20), (178, 11), (232, 17), (264, 24)), (0.40, 0.36, 0.42))
    chance = random.Random(3)
    for row, (y, long, d) in enumerate(((LOW + 1, 17, -5), (LOW - 1, 12, -3.4))):
        for i in range(38):
            x = 74 + i * 5.0 + chance.uniform(-1.5, 1.5)
            if x > 258:
                continue
            l = long * chance.uniform(0.75, 1.2)
            m.rod([(x, y, d), (x + chance.uniform(-1, 1), y + l * 0.5, d + 1.2), (x + chance.uniform(-2.5, 2.5), y + l, d - 0.4)], [2.9, 3.1, 0.2], "fur", count=7, sides=7, flat=0.6, colors="PELTS", tint=(0.52, 0.50, 0.58))
    lx, ly = LEVEL
    m.plate([(lx - 19, ly - 10), (lx - 6, ly - 8.6), (lx + 7, ly - 10.4), (lx + 19, ly - 9), (lx + 17, ly + 8), (lx + 3, ly + 11), (lx - 12, ly + 9), (lx - 20, ly + 5)], 5, 10, colors="SOOTS", rust=0.35)
    for a, b in (((lx - 18, ly - 8.6), (lx + 18, ly - 8)), ((lx - 17, ly + 7), (lx + 15, ly + 7.6))):
        m.plate([(a[0], a[1] - 1.6), (b[0], b[1] - 1.6), (b[0], b[1] + 1.6), (a[0], a[1] + 1.6)], 9, 11.6, **rust)
    m.studs([(lx + sx * 15.5, ly + sy, 12) for sx in (-1, 1) for sy in (-8.3, 7.2)], 1.7, colors="RUSTS", rust=0.2)
    m.blood(P(HX1 + 26, ey + 3, 3), 10, 0.8)
    m.blood(P(66, 88, 6), 12, 0.8)
    m.blood(P(172, TOP - 4, 4), 11, 0.7)


def guardian(m):
    well(m, "SOOTS")
    plain = dict(colors="STEELS", rust=0.16)
    gold = dict(colors="GILDED", rust=0.04, tint=(0.92, 0.86, 0.80))
    m.hoop(CX, CY, INNER, 1.6, 1.0, **gold)
    # The ring: a fluted wheel with the sun of his helm behind it.
    m.hoop(CX, CY, OUTER + 0.6, 3.3, 0.4, flat=0.8, **plain)
    m.hoop(CX, CY, OUTER + 0.6, 0.9, 3.8, **gold)
    for i in range(20):
        a = 18 * i + 9
        if -62 < (a + 180) % 360 - 180 < 62:
            continue
        m.spike(*around(OUTER + 2, a), a, 9.5 if i % 2 else 6, 2.3, -1.0, **gold)
    for a in (0, 72, 144, 216, 288):
        m.hoop(*around(OUTER + 0.6, a + 20), 3.2, 1.2, 3.4, **gold)
        m.studs([(*around(OUTER + 0.6, a + 20), 3.6)], 2.0, **plain)
    m.plate(crescent(-76, 44, 9), -3, 3.0, **plain)
    m.rod([(x, y, 3.0) for x, y in crescent(-76, 44, 9)[22:][::3]], [1.6] * 3, count=30, **gold)
    m.rod([(x, y, 3.6) for x, y in crescent(-52, 22, 2.4, OUTER + 0.5)[22:][::3]], [0.9] * 3, count=24, **gold)
    # Rails of plates that overlap like the lames of an arm.
    for i in range(10):
        x = 80 + i * 19
        for y, h in ((TOP - 0.9, 4.7), (MID, 4.9)):
            m.plate([(x, y - h), (x + 19.5, y - h), (x + 22.5, y), (x + 19.5, y + h), (x, y + h)], -3 + 0.0 * i, 2.6, **plain)
            m.rod([(x + 19.0, y - h + 0.4, 3.0), (x + 21.6, y, 3.8), (x + 19.0, y + h - 0.4, 3.0)], [1.2] * 3, count=8, sides=7, sub=0, **gold)
            m.rod([(x + 4, y, 3.0), (x + 16, y, 3.0)], [1.0, 1.0], count=5, sides=6, sub=0, **plain)
    m.rod([(78, LOW, 0), (218, LOW, 0)], [3.1, 3.1], count=30, **plain)
    for i in range(7):
        m.rod([(86 + i * 21 - 1.6, LOW, 0.5), (86 + i * 21 + 1.6, LOW, 0.5)], [4.1, 4.1], count=5, **gold)
    for x in (126, 222):
        for s, y in ((1, TOP - 1), (-1, MID)):
            m.plate([(x - 5, y - s * 3), (x + 5, y - s * 3), (x + 5, y + s * 2), (x + 1.6, y + s * 5), (x, y + s * 9), (x - 1.6, y + s * 5), (x - 5, y + s * 2)], 2, 5.4, **gold)
            m.studs([(x, y, 5.6)], 1.6, **plain)
    # The end: the head of a lance.
    ey = (TOP + MID) / 2
    m.plate([(HX1 - 1, TOP - 5), (HX1 + 6, TOP - 3.6), (HX1 + 6, MID + 3.8), (HX1 - 1, MID + 5)], -3, 4.0, **plain)
    m.rod([(HX1 + 6, TOP - 4, 1), (HX1 + 7.4, ey, 5), (HX1 + 6, MID + 4, 1)], [1.9, 2.3, 1.9], count=12, **gold)
    for s in (-1, 1):
        m.plate([(HX1 + 6, ey), (HX1 + 6, ey + s * 8), (HX1 + 12, ey + s * 9.6), (HX1 + 30, ey)], -1.5, 2.4, fuse="lance", **plain)
    m.rod([(HX1 + 7, ey, 2.4), (HX1 + 18, ey, 3.4), (HX1 + 29, ey, 0.6)], [1.5, 1.2, 0.3], count=10, **gold)
    socket(m, plain, gold)
    tab(m, dict(colors="SOOTS", rust=0.05))
    m.banner("OCHRES", 12, (106, 92), ((126, 17), (186, 14), (264, 20)), (0.32, 0.28, 0.33), second="SHROUDS")
    # The level stands on a shield.
    lx, ly = LEVEL
    shield = [(lx - 19, ly - 10.5), (lx, ly - 12), (lx + 19, ly - 10.5), (lx + 18, ly + 1), (lx + 10, ly + 9.5), (lx, ly + 14), (lx - 10, ly + 9.5), (lx - 18, ly + 1)]
    m.plate(shield, 5, 9.6, colors="SOOTS", rust=0.05)
    for (a, b), (c, d) in zip(shield, shield[1:] + shield[:1]):
        m.rod([(a, b, 9.8), (c, d, 9.8)], [1.7, 1.7], count=6, **gold)
    m.studs([(x, y, 11) for x, y in shield[::2]], 1.9, **plain)


def assassin(m):
    well(m, "MOSSES")
    hide = dict(colors="LEATHERS", tint=(0.74, 0.72, 0.74))
    green = dict(colors="VERDIGRIS", tint=(0.60, 0.66, 0.62))
    blade = dict(colors="STEELS", rust=0.1)
    m.hoop(CX, CY, INNER, 1.5, 1.0, paint="leather", colors="STRAPS")
    # The ring: a hoop wound in leather and in strips of his scarf, with needles stuck through it.
    m.hoop(CX, CY, OUTER + 0.5, 2.8, 0.4, paint="leather", **hide)
    for i in range(60):
        a = 6 * i
        wound = 96 < a < 150 or 222 < a < 262 or 318 < a < 342
        look = dict(paint="cloth", **green) if wound else dict(paint="leather", colors="STRAPS", tint=(0.8, 0.78, 0.8))
        x0, y0 = around(OUTER - 2.6, a)
        x1, y1 = around(OUTER + 0.5, a + 2)
        x2, y2 = around(OUTER + 3.8, a + 4)
        m.rod([(x0, y0, 1.0), (x1, y1, 3.9), (x2, y2, 0.8)], [1.5, 1.7, 1.5] if wound else [1.1, 1.25, 1.1], look.pop("paint"), count=7, sides=7, sub=0, **look)
    for a, t in ((168, -24), (196, 18), (283, 160)):
        x, y = around(OUTER + 1, a)
        c, s = math.cos(math.radians(a + t)), math.sin(math.radians(a + t))
        m.rod([(x - c * 9, y - s * 9, 5), (x + c * 10, y + s * 10, 4.4)], [0.25, 0.95], count=8, **blade)
        m.hoop(x + c * 11.5, y + s * 11.5, 1.6, 0.6, 4.4, **blade)
    m.plate(crescent(-76, 44, 7), -3, 2.6, "leather", **hide)
    for k, a in enumerate(range(-68, 40, 9)):
        m.rod([(*around(OUTER + 1.5, a), 3.2), (*around(OUTER + 4.5, a + (3 if k % 2 else -3)), 4.2), (*around(OUTER + 8.0, a), 2.0)], [0.8] * 3, "rope", count=8, sides=6, sub=0, thick=0.8)
    # Rails: wood wound in leather, and one long needle below.
    for y, r in ((TOP - 0.3, 3.3), (MID, 3.6)):
        m.rod([(80, y, 0), (270, y, 0)], [r, r], "leather", count=50, **hide)
        for i in range(38):
            x = 84 + i * 4.9
            bound = False
            m.rod([(x - 0.8, y - r - 0.5, 0.4), (x, y, r + 0.7), (x + 0.8, y + r + 0.5, 0.4)], [1.7] * 3 if bound else [1.45] * 3, "cloth" if bound else "leather", count=7, sides=6, sub=0, **(green if bound else dict(colors="STRAPS", tint=(0.8, 0.78, 0.8))))
    for a, b in ((104, 120), (168, 196), (244, 254)):
        y = TOP - 0.3
        m.rod([(a, y, 1.2), (a + 3, y, 1.6), (b - 3, y, 1.6), (b, y, 1.2)], [4.3, 5.0, 4.9, 4.2], "cloth", count=14, sides=14, detail=0.7, **green)
        m.rod([((a + b) / 2, y + 3, 5), ((a + b) / 2 + 2, y + 7, 5.4), ((a + b) / 2 + 1, y + 11, 4.4)], [1.6, 1.9, 0.3], "cloth", count=8, flat=0.4, **green)
    m.rod([(76, LOW, 0), (150, LOW, 0.3), (219, LOW, 0)], [2.3, 2.4, 1.9], count=30, **blade)
    for x in (92, 150, 208):
        for k in (-2, 0, 2):
            m.rod([(x + k - 0.8, MID + 2.5, 1), (x + k, LOW - 1, 3.0), (x + k + 0.6, LOW + 2.4, 0.5)][1:], [1.1, 1.1], "leather", count=6, sides=6, sub=0, colors="STRAPS")
    # Teeth of bone hold the vessel.
    for x in (126, 222):
        for s, y in ((1, TOP - 1), (-1, MID + 1)):
            m.rod([(x - 3, y, 2), (x + 3, y, 2)], [2.9, 2.9], "leather", count=6, colors="STRAPS")
            m.rod([(x, y - s * 1, 4), (x + 0.5, y + s * 3.5, 5.6), (x, y + s * 8, 3.6)], [2.0, 1.5, 0.25], "bone", count=8)
    # The end: a curved dagger.
    ey = (TOP + MID) / 2
    m.plate([(HX1 - 1, TOP - 3), (HX1 + 4, TOP - 1.6), (HX1 + 4, MID + 2), (HX1 - 1, MID + 3.6)], -3, 3.4, "leather", **hide)
    m.rod([(HX1 + 4, ey - 12, 1), (HX1 + 6, ey - 5, 2.6), (HX1 + 5.4, ey, 3.2), (HX1 + 6, ey + 5, 2.6), (HX1 + 4, ey + 12, 1)], [2.1, 1.7, 2.3, 1.7, 2.1], count=18, colors="BRASSES", rust=0.12, tint=(0.8, 0.84, 0.76))
    m.plate([(HX1 + 6, ey - 5.6), (HX1 + 16, ey - 6.4), (HX1 + 25, ey - 4.4), (HX1 + 31, ey + 3), (HX1 + 21, ey + 2.8), (HX1 + 13, ey + 4.4), (HX1 + 6, ey + 5.0)], -1.2, 1.8, **blade)
    m.studs([(HX1 + 5.4, ey, 4.4)], 2.4, colors="BRASSES", rust=0.1)
    socket(m, dict(colors="BRASSES", rust=0.15, tint=(0.66, 0.72, 0.64)), blade)
    tab(m, dict(colors="LEATHERS", tint=(0.5, 0.46, 0.5)), "leather")
    m.banner("MOSSES", 21, (107, 92), ((104, 22), (134, 12), (181, 15), (236, 18), (264, 24)), (0.50, 0.54, 0.56))
    m.banner("VERDIGRIS", 5, (84, 82), ((90, 10), (122, 12), (168, 11), (206, 12), (240, 12)), (0.34, 0.40, 0.37), depth=-4.5, folds=1.6)
    # The level stands on a tag of leather with stitches.
    lx, ly = LEVEL
    tag = [(lx - 20, ly - 7), (lx - 15, ly - 10), (lx + 15, ly - 10), (lx + 20, ly - 7), (lx + 19, ly + 7), (lx + 13, ly + 10.5), (lx - 13, ly + 10.5), (lx - 19, ly + 7)]
    m.plate(tag, 5, 9.5, "leather", colors="LEATHERS", tint=(0.5, 0.46, 0.5))
    for i in range(20):
        t = i / 20 * 8
        k = int(t)
        a, b = np.array(tag[k]), np.array(tag[(k + 1) % 8])
        p = a + (b - a) * (t - k)
        out = (p - (lx, ly)) / np.linalg.norm(p - (lx, ly))
        m.rod([(*(p + out * 1.2), 7), (*(p - out * 0.6), 10.4), (*(p - out * 2.8), 9.4)], [0.8] * 3, "rope", count=7, sides=6, sub=0, thick=0.8)
    m.blood(P(HX1 + 27, ey, 2), 8, 0.8)
    m.blood(P(70, 78, 4), 12, 0.7)


# --- the rest -------------------------------------------------------------------------------------------------------

def flask(m):
    """What holds the glass: a strap over the rail, a neck with its cork, and a cage of wire around the belly."""
    x, y, r = FLASK_BELLY
    m.hoop(x, 2.6, 3.2, 1.2, 2, paint="leather", colors="STRAPS")
    m.rod([(x, 4.4, 1), (x, 9.0, 1)], [3.5, 2.9], "wood", count=6, colors="TIMBER")
    m.rod([(x - 0.01, 8.8, 1), (x, 11.0, 1)], [4.6, 4.6], count=5, sides=14, **BRASS)
    m.rod([(x, 11.0, 1), (x, 14.4, 1)], [3.9, 5.4], count=5, sides=14, colors="BRASSES", rust=0.15, tint=(0.7, 0.7, 0.72))
    for a in (-52, 232):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.rod([(x + 4.0 * (1 if c > 0 else -1), 12.8, 3.5), (x + c * (r + 0.6), y + s * (r + 0.6) + 1, 3), (x + (r + 1.1) * (1 if c > 0 else -1), y + 1.5, 2), (x + (r - 2.4) * (1 if c > 0 else -1), y + 7.6, 3), (x, y + r + 1.0, 3.4)], [1.2, 1.0, 1.0, 1.0, 1.3], count=18, **BRASS)
    m.studs([(x, y + r + 1.0, 4.4)], 2.0, **BRASS)
    m.studs([(x - r - 1, y + 1.5, 3.0), (x + r + 1, y + 1.5, 3.0)], 1.5, **BRASS)


def oath(m):
    """A setting for the wax on a chain, with three places for the embers of fervour."""
    x, y = OATH_WAX
    m.chain([(x, 0, 0), (x, y - 15, 0.5)], 3.3, 1.0, colors="IRONS", rust=0.3)
    m.hoop(x, y, 12.4, 2.0, 0.0, colors="IRONS", rust=0.35)
    m.hoop(x, y, 12.4, 0.8, 2.0, **BRASS)
    m.plate([(x + 12 * math.cos(a), y + 12 * math.sin(a)) for a in (math.tau * i / 28 for i in range(28))], -4, -2, colors="SOOTS", rust=0.2)
    m.rod([(x - 4, y - 13, 1), (x, y - 15.6, 2.4), (x + 4, y - 13, 1)], [1.6, 2.2, 1.6], count=10, **BRASS)
    for dx, dy in STEPS:
        m.hoop(x + dx, y + dy, 3.5, 1.15, 3.0, **BRASS)
        m.plate([(x + dx + 3.3 * math.cos(a), y + dy + 3.3 * math.sin(a)) for a in (math.tau * i / 14 for i in range(14))], 0.4, 1.6, colors="SOOTS", rust=0.0, tint=(0.5, 0.5, 0.5))
        long = math.hypot(dx, dy)
        m.spike(x + dx * (1 + 3.5 / long), y + dy * (1 + 3.5 / long), math.degrees(math.atan2(dy, dx)), 3.6, 1.5, 2.4, **BRASS)


def boss_rail(m):
    """The long part of the bar of a boss. The hollow is BOSS_HIGH high and begins at BOSS_TOP."""
    long = BOSS_LONG + 2 * BOSS_CAP
    a, b = BOSS_CAP - 4, long - BOSS_CAP + 4
    up, low = BOSS_TOP - 3.0, BOSS_TOP + BOSS_HIGH + 3.0
    for y, seed in ((up, 3), (low, 4)):
        m.plate(strip(a, y - 3.8, b, y + 3.6, seed, 1.4), -2, 2, colors="IRONS", rust=0.5)
        m.rod([(a, y, 2.2), (b, y, 2.2)], [1.2, 1.2], count=60, sides=7, sub=0, colors="BRASSES", rust=0.25, tint=(0.8, 0.74, 0.74))
    for i in range(13):
        x = BOSS_CAP + BOSS_LONG * (i + 0.5) / 13
        for s, y in ((1, up), (-1, low)):
            m.rod([(x, y - s * 4.0, 1), (x, y, 4.2), (x, y + s * 5.6, 2.8)], [2.3, 2.0, 0.3], count=8, colors="IRONS", rust=0.35)


def boss_caps(m):
    """Both ends, as if the bar were 0 long: wings of iron and a spear."""
    y = BOSS_TOP + BOSS_HIGH / 2
    for s in (-1, 1):
        x = BOSS_CAP + 8 + s * 8
        X = lambda v: x + s * v
        m.plate([(X(-1), y - 9), (X(6), y - 8), (X(6), y + 8), (X(-1), y + 9)], -2, 3, colors="IRONS", rust=0.45)
        for t in (-1, 1):
            for long, lift, base in ((30, 12.5, 5), (24, 9.0, 3.4), (17, 5.4, 1.8)):
                m.rod([(X(1), y + t * base, 1), (X(long * 0.5), y + t * (lift + 1.5), 2.2), (X(long), y + t * lift * 0.72, 0.6)], [2.6, 2.3, 0.2], count=10, flat=0.55, colors="IRONS", rust=0.35)
        m.rod([(X(2), y, 3), (X(18), y, 3), (X(42), y, 1)], [3.6, 2.5, 0.2], count=12, colors="STEELS", rust=0.2)
        m.hoop(X(5), y, 4.4, 1.3, 5, colors="BRASSES", rust=0.15)
        m.add(ball(2.6, 3.6, 3.6, 12, 8), "eye", P(X(5), y, 5), color=(0.75, 0.03, 0.03), glow=0.22)
        m.blood(P(X(22), y + 5, 2), 11, 0.9)


def boss_crest(m):
    """A horned skull over crossed bones."""
    w, h = BOSS_CREST
    x, y = w / 2, 22
    for s in (-1, 1):
        m.bone((x - s * 27, y + 20, -5), (x + s * 27, y + 3, -5), 1.9, 2 * s)
        m.rod([(x + s * 9, y - 7, 0), (x + s * 21, y - 6, 1), (x + s * 30, y - 11, 2), (x + s * 31, y - 20, 3)], [4.6, 3.9, 2.6, 0.2], "horn", count=22, sides=12, colors="HORNS", tint=(0.74, 0.66, 0.66))
        m.rod([(x + s * 12, y - 7.2, 0.4), (x + s * 14.5, y - 7.0, 0.5)], [5.1, 4.8], count=5, **BRASS)
        m.plate([(x + s * 8, y + 4), (x + s * 26, y + 1), (x + s * 45, y + 6), (x + s * 33, y + 8.5), (x + s * 39, y + 12), (x + s * 24, y + 12), (x + s * 27, y + 17), (x + s * 10, y + 15)], -5, -2.4, colors="IRONS", rust=0.5)
    heroes.little_skull(m, P(x, y, 2), (1, 0, -0.1), (0.1, 0, 1), 12.0, None, "skull")
    for s in (-1, 1):
        m.add(ball(1.6, 1.9, 1.9, 9, 7), "eye", P(x + s * 4.9, y + 1.5, 15.2), color=(1.0, 0.16, 0.03), glow=0.8)
    for i in range(7):
        m.rod([(x - 4.5 + i * 1.5, y + 10.5, 15.5), (x - 4.5 + i * 1.5, y + 14.2, 15.2)], [0.85, 0.7], "bone", count=5, sides=7)
    m.blood(P(x + 3, y + 12, 12), 9, 0.95)


def bell(m):
    """A cracked church bell with a skull for a clapper, once for each picture of its swing."""
    w, h = BELL
    old = dict(colors="BRASSES", rust=0.42, tint=(0.58, 0.58, 0.58))
    for index, swing in enumerate(BELL_SWINGS):
        x, y = w * (index + 0.5), 11.0
        a, b = math.radians(swing), math.radians(swing * 1.5)
        at = lambda u, v, d=0.0, t=a: (x + u * math.cos(t) - v * math.sin(t), y + u * math.sin(t) + v * math.cos(t), d)
        # The beam does not move.
        m.rod([(x - 19, y - 4, 0), (x + 19, y - 4, 0)], [3.2, 3.2], "wood", count=10, colors="TIMBER", tint=(0.7, 0.66, 0.7))
        for s in (-1, 1):
            m.rod([(x + s * 16, y - 8, 1), (x + s * 16, y, 1)], [2.0, 2.0], count=5, colors="IRONS", rust=0.5)
        m.rod([at(0, -4.5, 1), at(0, 2, 1)], [4.2, 4.2], count=6, colors="IRONS", rust=0.5)
        # Shoulder, waist and lip, turned around its own axis.
        profile = ((0, 1.0), (4, 7.4), (8, 10.2), (15, 11.6), (23, 13.4), (29, 16.4), (33, 19.6), (35, 20.4), (36.4, 19.4))
        rings = [[(radius * math.cos(c), v, radius * math.sin(c)) for c in (math.tau * i / 30 for i in range(30))] for v, radius in profile]
        verts = [P(*at(u, v, d)) for ring in rings for u, v, d in ring]
        faces = [(j * 30 + i, j * 30 + (i + 1) % 30, (j + 1) * 30 + (i + 1) % 30, (j + 1) * 30 + i) for j in range(len(rings) - 1) for i in range(30)]
        m.add((verts, faces + [tuple(range(29, -1, -1)), tuple(range((len(rings) - 1) * 30, len(rings) * 30))]), "metal", sub=1, **old)
        for v, radius, thick in ((9.0, 10.9, 0.8), (22.0, 13.5, 0.9), (24.6, 14.4, 0.6)):
            m.rod([at(radius * math.cos(c), v, radius * math.sin(c)) for c in (math.pi * i / 16 for i in range(17))], [thick] * 3, count=34, sides=6, sub=0, colors="BRASSES", rust=0.1)
        m.rod([at(6.0, 35.6, 17.5), at(4.6, 29, 14.8), at(6.4, 25.5, 12.9), at(4.2, 20, 12.0)], [1.1, 0.8, 0.7, 0.2], "leather", count=12, sides=6, sub=0, colors="SOOTS", tint=(0.2, 0.2, 0.2))
        heroes.little_skull(m, P(*at(0, 40, 4, b)), (1, 0, -0.05), (0.05, math.sin(b), math.cos(b)), 4.9, None, f"clapper{index}")


def clock(m):
    """A rod on two chains that holds the fuse, with a small bell in the middle."""
    w, h = CLOCK
    x, y, long, tall = FUSE
    for at in (x - 2, x + long + 2):
        m.chain([(at, -4, 0), (at, y - 5, 0.5)], 3.4, 1.05, colors="IRONS", rust=0.4)
    for at, seed in ((y - 2.6, 3), (y + tall + 2.6, 4)):
        m.plate(strip(x - 6, at - 2.8, x + long + 6, at + 2.6, seed, 1.0), -2, 2, colors="IRONS", rust=0.5)
        m.rod([(x - 4, at, 2.2), (x + long + 4, at, 2.2)], [0.9, 0.9], count=40, sides=7, sub=0, colors="BRASSES", rust=0.2)
    for s, at in ((-1, x - 3), (1, x + long + 3)):
        m.plate([(at - s * 1, y - 7.5), (at + s * 6, y - 7), (at + s * 8, y + tall / 2), (at + s * 6, y + tall + 7), (at - s * 1, y + tall + 7.5)], -2, 3.6, colors="IRONS", rust=0.45)
        m.spike(at + s * 7, y + tall / 2, 0 if s > 0 else 180, 15, 2.5, 1.0, colors="STEELS", rust=0.3)
        m.studs([(at + s * 3, y + tall / 2, 4.2)], 2.6, colors="BRASSES", rust=0.1)
    c = w / 2
    m.rod([(c, 0, 2), (c, 8, 3)], [1.6, 1.6], count=5, colors="IRONS", rust=0.5)
    m.rod([(c, 5.0, 4), (c, 7.5, 4), (c, 13.5, 4), (c, 18.5, 4), (c, 21.0, 4)], [2.0, 5.4, 6.4, 8.2, 10.2], count=16, sides=20, colors="BRASSES", rust=0.35, tint=(0.62, 0.62, 0.62))
    m.studs([(c, 23.0, 7)], 2.4, colors="IRONS", rust=0.3)


def lock(m):
    """An iron ring on a chain. hud.py lays the seal into it."""
    c = LOCK[0] / 2
    for s in (-1, 1):
        m.chain([(c + s * 20, c, -1), (c + s * 33, c, -1)], 4.4, 1.5, colors="IRONS", rust=0.45)
    m.plate([(c + 19 * math.cos(a), c + 19 * math.sin(a)) for a in (math.tau * i / 32 for i in range(32))], -6, -3, colors="SOOTS", rust=0.3)
    m.hoop(c, c, 20, 3.2, 0, colors="IRONS", rust=0.45)
    m.hoop(c, c, 16.6, 0.9, 2.4, colors="BRASSES", rust=0.15)
    for a in range(45, 360, 90):
        q = math.radians(a)
        m.rod([(c + 25.5 * math.cos(q), c + 25.5 * math.sin(q), 0.5), (c + 20 * math.cos(q), c + 20 * math.sin(q), 4.6), (c + 12.5 * math.cos(q), c + 12.5 * math.sin(q), 4.6)], [3.2, 2.8, 0.3], count=10, colors="IRONS", rust=0.35)
        m.studs([(c + 20 * math.cos(q), c + 20 * math.sin(q), 7.2)], 1.5, **BRASS)


def brazier(m):
    """The basket of a watchfire, on three legs, with bones among the coals."""
    c, y = BRAZIER[0] / 2, 23
    for v, radius, thick in ((0, 14.5, 2.0), (6, 12.6, 1.3), (11.5, 8.6, 1.5)):
        m.rod([(c + radius * math.cos(a), y + v + 1.6 * math.sin(a), radius * 0.5 * math.sin(a)) for a in (math.tau * i / 24 for i in range(25))], [thick] * 3, count=50, sides=8, sub=0, colors="IRONS", rust=0.5)
    for i in range(9):
        a = math.pi * (i + 0.5) / 9
        k = math.cos(a)
        m.rod([(c + 15.2 * k, y - 3.5, 7 * math.sin(a)), (c + 13.2 * k, y + 6, 6.5 * math.sin(a)), (c + 8.2 * k, y + 12, 4 * math.sin(a))], [0.5, 1.5, 1.1], count=8, sides=7, colors="IRONS", rust=0.45)
    for s in (-1, 0, 1):
        m.rod([(c + s * 7, y + 11, 1), (c + s * 9, y + 16, 2), (c + s * 13, y + 22, 1)], [1.7, 1.5, 1.2], count=8, colors="IRONS", rust=0.5)
    for i, (x, v) in enumerate(((-7, 1), (-2, -1), (4, 0), (8, 2), (-4, 5), (2, 5), (6, 6))):
        m.add(ball(3.4, 3.8, 3.0, 8, 6), "stone", P(c + x, y + v, 1), (20 * i, 10 * i, 0), colors="SOOTS", tint=(0.5, 0.42, 0.46))
    m.bone((c - 12, y - 4, 3), (c + 6, y + 1, 4), 1.3)


def flourish(m):
    """What lies under the name of a place: two thorned branches of iron that grow out of a small skull."""
    w, h = FLOURISH
    c, y = w / 2, h / 2
    for s in (-1, 1):
        line = [(c + s * 8, y + 1, 0), (c + s * 34, y - 4.0, 1), (c + s * 64, y + 2.4, 0.5), (c + s * 92, y - 1.0, 0.5), (c + s * 116, y + 1.0, 0)]
        m.rod(line, [2.9, 2.3, 1.7, 1.1, 0.15], count=44, colors="IRONS", rust=0.4)
        m.rod([(c + s * 10, y + 3, 1), (c + s * 30, y + 5.4, 1.6), (c + s * 46, y + 2.0, 2.2), (c + s * 58, y - 5.0, 1)], [1.9, 1.5, 1.1, 0.15], count=26, colors="BRASSES", rust=0.2)
        for x, v, a, long in ((20, -2, -62, 7), (31, -4, -112, 6), (44, -1, 62, 6), (55, 1.4, -70, 6.5), (68, 2, 66, 5.5), (80, 0.4, -66, 5), (95, -1, 60, 4)):
            m.spike(c + s * x, y + v, a if s > 0 else 180 - a, long, 1.25, 0.8, colors="IRONS", rust=0.3)
    heroes.little_skull(m, P(c, y - 1, 3), (1, 0, -0.1), (0.1, 0, 1), 7.2, None, "skull")


def wall_of(builders):
    """The drawings of pieces.py side by side."""
    def scene(m):
        for index, builder in enumerate(builders):
            builder(m, pieces.CELL * (index + 0.5), pieces.CELL * 0.5, pieces.tools_with(heroes.little_skull))
    return scene


def trophy_wall(m):
    def skull(m, at, forward, up, size, bone, fuse, eye):
        heroes.little_skull(m, at, forward, up, size, bone, fuse)
        color, glow = eye
        for side in (-1, 1):
            m.add(ball(size * 0.17, size * 0.17, size * 0.17, 8, 6), "eye", (at[0] + size * 0.86, at[1] + side * size * 0.34, at[2] - size * 0.04), sub=0, color=color, glow=glow)
    trophies.scene(m, types.SimpleNamespace(P=P, gem=gem, skull=skull))


SCENES = {"Trophies": (trophy_wall, trophies.CELL * len(trophies.ORDER), trophies.CELL), "Bell": (bell, BELL[0] * len(BELL_SWINGS), BELL[1]), "Clock": (clock, *CLOCK), "Lock": (lock, *LOCK), "Brazier": (brazier, *BRAZIER), "Flourish": (flourish, *FLOURISH), "Mage": (mage, *BLOCK), "Warrior": (warrior, *BLOCK), "Guardian": (guardian, *BLOCK), "Assassin": (assassin, *BLOCK),
          "Flask": (flask, *FLASK), "Oath": (oath, *OATH), "BossRail": (boss_rail, BOSS_LONG + 2 * BOSS_CAP, BOSS_TALL), "BossCaps": (boss_caps, 2 * BOSS_CAP + 16, BOSS_TALL),
          "BossCrest": (boss_crest, *BOSS_CREST)}
# For pictures of 128 px: three pixels of the render for each, so these have a scale of their own
LARGE = {name: (wall_of(list(drawings.values())), pieces.CELL * len(drawings), pieces.CELL) for name, (_, drawings) in pieces.SCENES.items()}
LARGE_SCALE = 384 / pieces.CELL


# --- paint and light ------------------------------------------------------------------------------------------------

def linear(c):
    c = np.clip(c, 0, 1)
    return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def material():
    look = bpy.data.materials.new("Painted")
    look.use_nodes = True
    nodes, links = look.node_tree.nodes, look.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    colour, surface, split = nodes.new("ShaderNodeVertexColor"), nodes.new("ShaderNodeVertexColor"), nodes.new("ShaderNodeSeparateColor")
    colour.layer_name, surface.layer_name = "Paint", "Surface"
    links.new(surface.outputs["Color"], split.inputs["Color"])
    links.new(colour.outputs["Color"], shader.inputs["Base Color"])
    links.new(split.outputs["Red"], shader.inputs["Roughness"])
    links.new(split.outputs["Green"], shader.inputs["Metallic"])
    links.new(colour.outputs["Color"], shader.inputs["Emission Color"])
    bright = nodes.new("ShaderNodeMath")
    bright.operation = "MULTIPLY"
    bright.inputs[1].default_value = 3.2
    links.new(split.outputs["Blue"], bright.inputs[0])
    links.new(bright.outputs[0], shader.inputs["Emission Strength"])
    return look


def painted(fig, owner, v, f, height, voxel, look, place=None):
    """One mesh of the scene, coloured by paintwork.py."""
    n, curve = sculpt.normals(v, f), sculpt.curvature(v, f, voxel)
    colour, surface = np.ones((len(v), 4), np.float32), np.ones((len(v), 4), np.float32)
    for index in np.unique(owner):
        part, here = fig.parts[index], owner == index
        s = paintwork.Spot(fig, part, v[here].astype(np.float32), n[here], np.clip(0.66 + 0.2 * n[here][:, 2], 0, 1), curve[here], height[here])
        paintwork.PAINTS[part["paint"]](s)
        s.color = s.color * np.array(part["tint"], np.float32)
        if part["paint"] != "eye":
            paintwork.stains(fig, s)
        colour[here, :3] = linear(s.color)
        surface[here, 0], surface[here, 1], surface[here, 2] = np.clip(s.rough, 0.08, 1), np.clip(s.metal, 0, 1), np.clip(s.glow, 0, 1)
    item = sculpt.make("Painted", place(v) if place else v, f)
    for name, values in (("Paint", colour), ("Surface", surface)):
        item.data.color_attributes.new(name, "FLOAT_COLOR", "POINT").data.foreach_set("color", values.ravel())
    item.data.polygons.foreach_set("use_smooth", np.ones(len(item.data.polygons), bool))
    item.data.materials.append(look)


def raise_figure(fig, voxel, look, place=None):
    for index, v, f, owner, height in [*sculpt.skins(fig, voxel), *sculpt.pieces(fig, voxel)]:
        painted(fig, owner, v, f, height, voxel, look, place)


def stage(w, h, scale, samples):
    """A warm key from the upper left, a cold sky, the magenta of the courtyard from the lower right."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", samples, True
    scene.render.threads_mode, scene.render.threads = "FIXED", 4
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = round(w * scale), round(h * scale), 100
    camera = bpy.data.cameras.new("Eye")
    camera.type, camera.ortho_scale, camera.clip_end = "ORTHO", max(w, h), 1000
    eye = bpy.data.objects.new("Eye", camera)
    eye.location, eye.rotation_euler = P(w / 2, h / 2, 300), (math.pi / 2, 0, math.pi / 2)
    bpy.context.collection.objects.link(eye)
    scene.camera = eye
    sun = bpy.data.lights.new("Key", "SUN")
    sun.energy, sun.color, sun.angle = 5.6, (1.0, 0.86, 0.68), 0.12
    key = bpy.data.objects.new("Key", sun)
    key.rotation_euler = (-Vector(P(-0.62, -0.95, 0.80))).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(key)
    back = bpy.data.lights.new("Rim", "SUN")
    back.energy, back.color, back.angle = 2.6, (0.85, 0.22, 0.75), 0.3
    low = bpy.data.objects.new("Rim", back)
    low.rotation_euler = (-Vector(P(0.95, 0.75, 0.12))).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(low)
    front = bpy.data.lights.new("Front", "SUN")
    front.energy, front.color, front.angle = 0.9, (0.75, 0.82, 1.0), 1.0
    near = bpy.data.objects.new("Front", front)
    near.rotation_euler = (-Vector(P(0.5, -0.1, 1.0))).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(near)
    # What the metal mirrors: dark in front, a bright band above, violet below.
    world = bpy.data.worlds.new("Night")
    scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    ground = next(n for n in nodes if n.type == "BACKGROUND")
    where, parts, band = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    links.new(where.outputs["Generated"], parts.inputs["Vector"])
    shift = nodes.new("ShaderNodeMapRange")
    shift.inputs["From Min"].default_value, shift.inputs["From Max"].default_value = -1, 1
    links.new(parts.outputs["Z"], shift.inputs["Value"])
    links.new(shift.outputs["Result"], band.inputs["Fac"])
    stops = ((0.0, (0.10, 0.03, 0.12)), (0.30, (0.20, 0.06, 0.22)), (0.48, (0.04, 0.04, 0.07)), (0.60, (0.14, 0.14, 0.20)), (0.72, (1.5, 1.2, 0.9)), (0.84, (0.9, 0.85, 0.85)), (1.0, (0.25, 0.32, 0.55)))
    ramp = band.color_ramp
    while len(ramp.elements) < len(stops):
        ramp.elements.new(0.5)
    for element, (at, colour) in zip(ramp.elements, stops):
        element.position, element.color = at, (*colour, 1)
    links.new(band.outputs["Color"], ground.inputs["Color"])
    ground.inputs["Strength"].default_value = 0.62


def render(name, draft):
    started = time.time()
    rpg_blender.reset_scene()
    large = name in LARGE
    builder, w, h = (LARGE if large else SCENES)[name]
    if large:
        # The paints and surfaces of the weapons
        import armoury
        import armoury_paint
        armoury_paint.ready()
        armoury_paint.LAMP = 0.16
        paintwork.Spot = armoury_paint.Spot
        armoury.set_up_sculpture(sculpt)
    fig = Frame(name)
    builder(fig)
    if large:
        for part in fig.parts:
            if part["paint"] == "eye":
                # Seen this large, light has to keep its colour
                part["rules"] = {**part["rules"], "glow": part["rules"].get("glow", 0.55) * 0.25}
    look = material()
    raise_figure(fig, 0.5 if draft else 0.40 if large else 0.34, look)
    eyes = None
    if name in HEADS:
        head, place = head_of(name), placed(name)
        eyes = []
        for part in head.parts:
            part["tint"] = tuple(c * DIMMED.get(name, 1.0) for c in part["tint"])
            if part["paint"] == "eye":
                spot = place(part["verts"])
                x, y = float(spot[:, 1].mean()), float(-spot[:, 2].mean())
                size = np.ptp(spot[:, 1]), np.ptp(spot[:, 2])
                eyes.append([round(x, 2), round(y, 2), round(float(size[0]) / 2, 2), round(float(size[1]) / 2, 2)])
                # Lit by the game, so dim here
                part["rules"] = {**part["rules"], "glow": 0.05, "color": tuple(c * 0.35 for c in part["rules"]["color"])}
        raise_figure(head, 0.36 if draft else 0.24, look, place)
    stage(w, h, (LARGE_SCALE if large else SCALE) / (2 if draft else 1), 24 if draft else 40)
    bpy.context.scene.view_settings.exposure = -0.5 if large else 0.0
    settings = bpy.context.scene.render.image_settings
    settings.file_format, settings.color_mode, settings.quality = "WEBP", "RGBA", 96
    folder = HERE / ("out" if draft else "forged")
    folder.mkdir(exist_ok=True)
    bpy.context.scene.render.filepath = str(folder / f"{name}.webp")
    bpy.ops.render.render(write_still=True)
    if eyes:
        places = HERE / "forged" / "eyes.json"
        places.parent.mkdir(exist_ok=True)
        known = json.loads(places.read_text()) if places.exists() else {}
        places.write_text(json.dumps({**known, name: eyes}, sort_keys=True) + "\n", encoding="ascii", newline="\n")
    print(f"FORGED {name}: {len(fig.parts)} parts, {time.time() - started:.0f} s")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    for name in args.only.split(",") if args.only else SCENES:
        render(name, args.draft)


if __name__ == "__main__":
    main()
