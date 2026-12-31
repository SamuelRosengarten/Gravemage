"""Paints the title screen in three layers for its parallax, and the end of the demo, to Content/UI.

    python Tools/UI/backdrop.py [title] [end]

Coordinates are those of a screen of 960 by 540. The layers of the title are larger by MARGIN on every side, so that they can
slide. SRPGMenuScreens.cpp animates flames, lights, water, fog and bats at the same coordinates.
"""

import sys
from pathlib import Path

import numpy as np

import pixel as px
from pixel import Art, box, circle, curve, ellipse, noise, polygon, polyline, segment

OUT = Path(__file__).resolve().parents[2] / "Content" / "UI"
W, H = 960, 540
MARGIN = (12, 6)
for name, colours in {
    "night": "04050d 080c1b 0f1830 182746 243a5e 35537a 4f7395 7598ae",
    "moon": "38101c 64192a 963038 c25248 e2805f f4ae80 ffdcaa fff4d6",
    "halo": "0a0a18 180e22 2c132e 4a1c38 702a40 9a4348 c06a58",
    "stone": "06070e 0e111d 191e2f 272f44 38445b 4f5f75 6d8092 97a9b0",
    "warm": "0c0910 1e1420 382334 58384a 7d5458 a57a68 cda882 f0d6a8",
    "dawn": "10122a 23234a 41345e 6e4668 a2606a d28870 f2b888 ffe4b6",
    "pine": "04060b 080d14 0e1820 16262d 21383b",
}.items():
    px.RAMPS[name] = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in colours.split()], np.uint8)
    if name not in px.NAMES:
        px.NAMES.append(name)


def begin(margin=(0, 0)):
    px.SS = 1  # painted at its own size: every sample is a pixel
    a = Art(W + 2 * margin[0], H + 2 * margin[1])
    a.X -= margin[0]
    a.Y -= margin[1]
    return a


def pattern(a):
    h, w = a.X.shape
    return np.tile(px.BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w] + 0.47


def darken_rim(a):
    edge = np.minimum(np.minimum(a.X, W - a.X) / 130, np.minimum(a.Y, H - a.Y) / 80)
    a.add(-0.14 * np.clip(1 - edge, 0, 1.1))


def fog(a, amount, ramp, value):
    """Dithered veil. Amount is 0 to 1."""
    a.put(amount > pattern(a) + 0.02, ramp, value)


def ridge(X, seed, scale, low, high):
    return low + (high - low) * noise(X, X * 0 + 3, seed, scale, 4)


def rock(a, mask, seed, ramp="stone", base=0.34, size=26, gain=0.5):
    h = np.abs(noise(a.X * 0.8 + a.Y * 0.2, a.Y * 0.55, seed, size, 4) - 0.5) * size * 0.9
    a.put(mask, ramp, a.lit_height(h, base, gain))


def bricks(a, mask, seed, x0, x1, base=0.4, w=11, h=6, ramp="stone", light=0.0):
    """Coursed stones on a round tower: darker toward both sides, some stones lighter, joints dark."""
    row = np.floor(a.Y / h)
    column = (a.X + (row % 2) * w / 2) / w
    stone = noise(np.floor(column) * 7.3, row * 5.1, seed, 1.0, 1)
    joint = ((a.Y % h) < 1) | ((column % 1) * w < 1)
    turn = (a.X - x0) / max(x1 - x0, 1)
    round_ = 0.16 * (1 - turn) - 0.2 * turn
    dirt = 0.14 * (noise(a.X, a.Y, seed + 1, 24, 3) - 0.5)
    a.put(mask, ramp, base + 0.2 * (stone - 0.5) + round_ + dirt - 0.13 * joint + light)


def window(a, x, y, w=3.0, h=7.0, ramp="fire", stained=False):
    glow = np.exp(-(np.hypot(a.X - x, (a.Y - y) * 0.8) / (w * 4.5)) ** 2)
    a.add(0.3 * glow, a.mat >= 0)
    d = np.minimum(box(a.X, a.Y, x - w, y - h * 0.35, x + w, y + h), ellipse(a.X, a.Y, x, y - h * 0.35, w, h * 0.65))
    a.put(d - 1.2, "stone", 0.05)
    if stained:
        for k, r in enumerate(("fire", "blood", "mana", "void")):
            a.put((d < 0) & ((np.floor(a.X / 2) + np.floor(a.Y / 3) * 2) % 4 == k), r, 0.72)
    else:
        a.put(d, ramp, 0.86 - 0.02 * np.abs(a.Y - y))
    a.put((d < 0) & ((np.abs(a.X - x) < 0.6) | (np.abs(a.Y - y) < 0.6)), "stone", 0.05)


def tower(a, x0, x1, top, foot, seed, roof=None, base=0.4, light=0.0, ramp="stone"):
    c, r = (x0 + x1) / 2, (x1 - x0) / 2
    mask = (a.X >= x0) & (a.X < x1) & (a.Y >= top) & (a.Y < foot)
    bricks(a, mask, seed, x0, x1, base, ramp=ramp, light=light)
    lip = (a.X >= x0 - 4) & (a.X < x1 + 4) & (a.Y >= top) & (a.Y < top + 9)
    bricks(a, lip, seed + 3, x0 - 4, x1 + 4, base + 0.08, ramp=ramp, light=light)
    a.put(lip & (a.Y >= top + 8), ramp, 0.06)
    if roof:
        d = polygon(a.X, a.Y, curve([(x0 - 7, top + 3), (c - r * 0.3, top - roof * 0.42), (c, top - roof)], 8) + curve([(c, top - roof), (c + r * 0.3, top - roof * 0.42), (x1 + 7, top + 3)], 8))
        slate = 0.1 * (((a.Y % 5) < 1) | (((a.X + np.floor(a.Y / 5) * 3) % 6) < 1))
        a.put(d, "halo" if ramp == "stone" else "warm", 0.44 - 0.4 * (a.X - c) / (r + 7) - slate + 0.1 * (noise(a.X, a.Y, seed, 9) - 0.5))
        a.put(segment(a.X, a.Y, (c, top - roof - 9), (c, top - roof), 0.6), "gold", 0.5)
    else:  # battlements, with a few stones missing
        teeth = np.floor((a.X - x0 + 4) / 7).astype(int)
        keep = np.random.default_rng(seed).random(200) > 0.16
        up = (a.X >= x0 - 4) & (a.X < x1 + 4) & (a.Y >= top - 6) & (a.Y < top) & (teeth % 2 == 0) & keep[np.clip(teeth, 0, 199)]
        bricks(a, up, seed + 5, x0 - 4, x1 + 4, base + 0.1, ramp=ramp, light=light)


def wall(a, x0, x1, top, foot, seed, base=0.36, light=0.0, ramp="stone"):
    tower(a, x0, x1, top, foot, seed, None, base, light, ramp)


def pine(a, x, foot, height, width, seed, value=0.35):
    k = (a.Y - (foot - height)) / height
    tiers = 8
    saw = (k * tiers) % 1.0
    half = width * (0.12 + 0.88 * k) * (0.45 + 0.55 * saw) * (0.78 + 0.5 * noise(a.X, a.Y, seed, 5, 2))
    mask = (k > 0) & (k < 1) & (np.abs(a.X - x) < half)
    a.put(mask, "pine", value + 0.25 * (0.5 - saw) - 0.25 * (a.X - x) / width + 0.2 * (noise(a.X, a.Y, seed + 1, 3) - 0.5))
    a.put((np.abs(a.X - x) < width * 0.05 + 1) & (a.Y > foot - height * 0.1) & (a.Y < foot + 10), "wood", 0.15)


def bare_tree(a, x, y, size, seed, lean=0.0):
    rng = np.random.default_rng(seed)

    def grow(px_, py, angle, length, r, depth):
        ex, ey = px_ + np.cos(angle) * length, py + np.sin(angle) * length
        d = segment(a.X, a.Y, (px_, py), (ex, ey), r, r * 0.6)
        a.put(d, "pine", 0.12 + 0.3 * (d > -0.9) * (a.X < (px_ + ex) / 2))
        if depth:
            for turn in (-1, 1):
                grow(ex, ey, angle + turn * rng.uniform(0.25, 0.75), length * rng.uniform(0.6, 0.82), r * 0.6, depth - 1)

    grow(x, y, -np.pi / 2 + lean, size * 0.34, size * 0.035, 6)


FLAME = ([[(-15, 0), (-17, -12), (-10, -22), (-11, -13), (-5, -26), (-1, -48), (7, -28), (8, -18), (13, -30), (16, -12), (14, 0)],
          [(-10, 0), (-10, -10), (-4, -20), (0, -34), (5, -20), (10, -14), (9, 0)], [(-5, 0), (-4, -10), (1, -20), (5, -8), (4, 0)]])


def burn(a, x, y, s, seed, phase=0.0):
    """Magenta fire on the middle of a rim."""
    rise = np.clip((y - a.Y) / (48 * s), 0, 1)
    wave = 1.6 * s * np.sin((a.Y - y) / (5 * s) + seed + phase) * (0.5 + rise)
    lift = 1 + 0.1 * np.sin(phase * 2 + seed)
    for i, points in enumerate(FLAME):
        d = polygon(a.X + wave * (1 - 0.25 * i), a.Y, [(x + u * s, y + v * s * lift) for u, v in points])
        a.put(d, "void", (0.55, 0.76, 0.95)[i] + 0.12 * (noise(a.X + 9, a.Y * 0.6 + phase * 5 + 9, seed + i, 5 * s) - 0.5))


def flame_sprites():
    """Four steps of the fires on the title screen, by name. Their middle foot is the middle of the rim."""
    keep, px.SS = px.SS, 1
    out = {}
    for side, s, seed in (("l", 1.15, 3), ("r", 1.3, 5)):
        for step in range(4):
            w, h = int(44 * s), int(60 * s)
            a = Art(w, h)
            burn(a, w / 2, h, s, seed, step * np.pi / 2)
            out[f"title_fire_{side}_{step}"] = a.resolve(0.85)
    px.SS = keep
    return out


def brazier(a, x, y, s, seed=3, lit=True):
    """Iron bowl on three legs. X, Y is the middle of the rim."""
    glow = np.exp(-(np.hypot(a.X - x, a.Y - y + 14 * s) / (56 * s)) ** 2)
    a.add(0.26 * glow, a.mat >= 0)
    fog(a, 0.5 * np.exp(-(np.hypot(a.X - x, a.Y - y + 16 * s) / (34 * s)) ** 2), "void", 0.4)
    for lx in (-13, 0, 13):
        a.solid(segment(a.X, a.Y, (x + lx * 0.45 * s, y + 10 * s), (x + lx * 1.15 * s, y + 46 * s), 1.6 * s), "iron", 1.6 * s, 0.3, 0.5)
    if lit:
        burn(a, x, y, s, seed)
    bowl = np.maximum(ellipse(a.X, a.Y, x, y, 20 * s, 15 * s), y - a.Y - 1)
    a.put(bowl - 1, "iron", 0.02)
    a.put(bowl, "iron", 0.3 - 0.012 * (a.X - x) / s + 0.1 * (np.sin((a.X - x) / s * 0.8) > 0.6))
    rim = box(a.X, a.Y, x - 21 * s, y - 2 * s, x + 21 * s, y + 2.5 * s, 1.5 * s)
    a.put(rim, "iron", 0.6 - 0.05 * (a.Y - y))
    for i in range(-2, 3):
        a.solid(polygon(a.X, a.Y, [(x + (i * 9 - 1.6) * s, y - 1.6 * s), (x + i * 10 * s, y - 8 * s), (x + (i * 9 + 1.6) * s, y - 1.6 * s)]), "iron", 1.4, 0.5, 0.5)


def bat(a, x, y, s, flap=0.0):
    for side in (-1, 1):
        wing = [(0, 0), (4, -3 - flap), (9, -2 + flap), (8, 1), (6, 0), (4, 2), (2, 0.6), (0, 2)]
        a.put(polygon(a.X, a.Y, [(x + side * u * s, y + v * s) for u, v in wing]), "night", 0.02)


def mage(a, x, foot, s, staff=1):
    """Hooded figure from behind."""
    glow = np.exp(-(np.hypot(a.X - x - staff * 8 * s, a.Y - foot + 27 * s) / (22 * s)) ** 2)
    a.add(0.36 * glow, a.mat >= 0)
    a.solid(segment(a.X, a.Y, (x + staff * 7 * s, foot), (x + staff * 8 * s, foot - 25 * s), 0.7 * s), "wood", 1, 0.5, 0.5)
    robe = polygon(a.X, a.Y, [(x + u * s, foot + v * s) for u, v in ((-7, 0), (-6, -9), (-4.4, -16), (0, -19), (4.4, -16), (6.6, -10), (7, 0), (3, -1.4), (0, 0.4), (-3, -1))])
    a.put(robe - 1, "night", 0.0)
    a.put(robe, "cloth3", 0.42 + 0.03 * staff * (a.X - x) / s + 0.1 * np.sin((a.X - x) / s * 1.4))
    hood = polygon(a.X, a.Y, [(x + u * s, foot + v * s) for u, v in ((-3.8, -15), (-3.6, -20), (-1, -24.6), (2.4, -23), (3.8, -18.6), (3.6, -15))])
    a.put(hood, "cloth3", 0.56 + 0.05 * staff * (a.X - x) / s)
    orb = circle(a.X, a.Y, x + staff * 8 * s, foot - 27 * s, 2.4 * s)
    a.put(orb - 1.2 * s, "mana", 0.62)
    a.put(orb, "mana", 0.98)


def save(a, name):
    from make_ui import save as write  # not at the top, because make_ui imports this file
    write(a.resolve(0.85), OUT / name)


def title():
    a = begin(MARGIN)
    X, Y = a.X, a.Y
    mx, my, mr = 652, 158, 96
    r = np.hypot(X - mx, Y - my)
    cloud = noise(X, Y * 2.6, 3, 150, 5)
    wisp = noise(X, Y * 4.2, 9, 90, 5)
    a.put(np.ones(X.shape, bool), "night", 0.12 + 0.34 * np.exp(-r / 260) + 0.4 * (cloud - 0.45) + 0.1 * Y / 400)
    stars = np.random.default_rng(4).random(X.shape)
    a.put((stars > 0.9988) & (Y < 260) & (cloud < 0.5), "night", 0.75)
    fog(a, 0.95 * np.exp(-np.maximum(r - mr, 0) / 78), "halo", 0.18 + 0.72 * np.exp(-np.maximum(r - mr, 0) / 60) + 0.25 * (cloud - 0.5))
    # Moon with dark seas and craters.
    seas = noise(X, Y, 21, 58, 4)
    a.put(r < mr, "moon", 0.8 - 0.3 * np.clip((r / mr) ** 3, 0, 1) - 0.55 * np.clip(seas - 0.47, 0, 1) * 1.7 - 0.0012 * (X - mx + Y - my))
    for cx, cy, cr in ((618, 124, 13), (690, 196, 17), (672, 108, 8), (640, 214, 10), (598, 176, 7), (706, 142, 9)):
        d = circle(X, Y, cx, cy, cr)
        a.add(-0.1 * (d < 0) + 0.16 * (np.abs(d) < 1.3) * np.where(X + Y > cx + cy, 1, -0.6), r < mr - 2)
    fog(a, np.clip((wisp - 0.5) * 3.2, 0, 0.85) * np.exp(-((Y - 200) / 60) ** 2) * np.exp(-(r / 125) ** 4), "halo", 0.32 + 0.3 * (wisp - 0.5))
    for i, (low, high, value) in enumerate(((330, 230, 0.3), (380, 290, 0.2))):
        line = ridge(X, 31 + i, 120, low, high)
        a.put(Y > line, "night", value + 0.12 * np.clip(1 - (Y - line) / 26, 0, 1) + 0.1 * (noise(X, Y, 41 + i, 20) - 0.5))
    fog(a, 0.7 * np.exp(-((Y - 372) / 40) ** 2) * (0.4 + noise(X, Y * 3, 51, 120, 4)), "night", 0.52)

    darken_rim(a)
    save(a, "title_sky.png")

    a = begin(MARGIN)
    # Cliff under the castle.
    top = np.interp(X, [0, 430, 470, 520, 590, 960], [900, 470, 404, 378, 366, 344]) + 16 * (noise(X, X * 0, 61, 26, 3) - 0.5)
    rock(a, Y > top, 62, base=0.27)
    a.add(0.14 * np.clip(1 - (Y - top) / 9, 0, 1), Y > top)

    # Castle, from the back to the front.
    tower(a, 742, 800, 118, 380, 71, 92, 0.3)
    tower(a, 838, 880, 176, 380, 72, 70, 0.3)
    wall(a, 560, 900, 262, 380, 73, 0.32)
    tower(a, 684, 728, 158, 380, 74, 78, 0.36)
    tower(a, 596, 636, 206, 390, 75, 66, 0.4)
    tower(a, 900, 972, 210, 400, 76, None, 0.34)
    wall(a, 640, 906, 300, 392, 77, 0.4)
    tower(a, 780, 846, 236, 400, 78, None, 0.42)
    tower(a, 548, 586, 270, 400, 79, 58, 0.44)
    for x, y, w, h, s in ((772, 158, 3, 8, 0), (772, 200, 3, 8, 0), (858, 214, 2.6, 7, 0), (706, 196, 3, 8, 0), (706, 236, 3, 8, 0), (616, 244, 2.6, 7, 0), (567, 304, 2.4, 6, 0),
                          (812, 276, 7, 15, 1), (930, 260, 4, 10, 0), (674, 334, 4, 9, 1), (752, 334, 4, 9, 1), (876, 336, 4, 9, 1)):
        window(a, x, y, w, h, stained=bool(s))
    # Gatehouse and gate.
    wall(a, 598, 660, 306, 400, 81, 0.46)
    gate = np.minimum(box(X, Y, 616, 352, 642, 402), circle(X, Y, 629, 352, 13))
    a.put(gate - 3, "stone", 0.6 - 0.01 * (X - 629))
    a.put(gate, "fire", 0.32 + 0.4 * np.exp(-np.hypot(X - 629, Y - 384) / 16))
    a.put((gate < 0) & (((X % 5) < 1) | ((Y % 7) < 1)) & (Y < 372), "iron", 0.08)
    for x in (608, 650):
        window(a, x, 352, 1.6, 3)

    # River of blood with the light of the moon in it.
    water = 462 + 3 * np.sin(X * 0.021)
    ripple = noise(X * 0.35, Y * 2.8, 91, 13, 3)
    path = np.exp(-((X - mx + 6 * np.sin(Y * 0.5)) / (36 + (Y - 462) * 0.9)) ** 2)
    a.put(Y > water, "blood", 0.12 + 0.24 * (ripple - 0.35) + 0.52 * path * np.clip(ripple * 1.9 - 0.45, 0, 1) + 0.0007 * (Y - 462))
    a.put(np.abs(Y - water) < 1, "blood", 0.5)

    # Bridge from the left bank to the gate.
    deck = lambda x: 402 - 10 * np.sin(np.clip((x - 330) / 280, 0, 1) * np.pi)
    d = deck(X)
    span = (X > 318) & (X < 622)
    arches = np.minimum.reduce([ellipse(X, Y, c, 470, 32, 46) for c in (372, 452, 532)])
    bricks(a, span & (Y > d) & (Y < 474) & (arches > 0), 95, 318, 622, 0.36, 12, 7)
    a.put(span & (Y > d) & (Y < 474) & (arches > 0) & (arches < 4), "stone", 0.55 + 0.1 * np.sin(np.arctan2(Y - 470, X % 80 - 52) * 16))
    parapet = span & (Y > d - 9) & (Y < d + 2)
    bricks(a, parapet & ((X % 20 < 13) | (Y > d - 4)), 96, 318, 622, 0.5, 10, 5)
    a.put(span & (np.abs(Y - d - 3) < 1), "stone", 0.08)
    for x in (352, 412, 492, 552):
        y = deck(x) - 22
        a.solid(segment(X, Y, (x, y), (x, y + 14), 0.9), "iron", 1, 0.4, 0.5)
        fog(a, 0.55 * np.exp(-(np.hypot(X - x, Y - y) / 12) ** 2), "ember", 0.34)
        a.put(box(X, Y, x - 2, y - 3, x + 2, y + 3), "ember", 0.95)
    mage(a, 452, deck(452) - 1, 1.25)

    darken_rim(a)
    save(a, "title_castle.png")

    a = begin(MARGIN)
    # Banks, trees and fires in front.
    bank = np.interp(X, [0, 180, 300, 350, 400], [418, 430, 452, 474, 540]) + 14 * (noise(X, X * 0, 97, 30, 3) - 0.5)
    rock(a, (Y > bank) & (X < 400), 98, base=0.16, gain=0.32)
    right = np.interp(X, [660, 740, 840, 960], [560, 512, 482, 452]) + 14 * (noise(X, X * 0, 99, 30, 3) - 0.5)
    rock(a, Y > right, 100, base=0.18, gain=0.34)
    for x, foot, height, width, seed in ((300, 462, 108, 25, 1), (262, 452, 150, 33, 2), (212, 456, 96, 24, 3), (936, 470, 190, 42, 4), (884, 486, 128, 30, 5), (836, 498, 84, 21, 6)):
        pine(a, x, foot, height, width, seed, 0.3)
    bare_tree(a, 16, 470, 250, 8, 0.24)
    for x, foot, height, width, seed in ((96, 548, 120, 34, 7), (166, 556, 86, 26, 8), (780, 560, 90, 26, 9)):
        pine(a, x, foot, height, width, seed, 0.16)
    brazier(a, 44, 476, 1.15, 3, False)
    brazier(a, 902, 474, 1.3, 5, False)
    darken_rim(a)
    save(a, "title_front.png")


def end():
    a = begin()
    X, Y = a.X, a.Y
    gx, horizon = 742, 356
    cloud = noise(X, Y * 3.0, 5, 170, 5)
    a.put(np.ones(X.shape, bool), "dawn", 0.1 + 0.62 * np.clip(Y / 330, 0, 1) ** 1.8 * np.exp(-np.abs(X - gx) / 420) + 0.3 * (cloud - 0.5) + 0.05)
    line = ridge(X, 33, 140, 330, 240)
    a.put(Y > line, "dawn", 0.24 + 0.18 * np.exp(-np.abs(X - gx) / 160) + 0.1 * (noise(X, Y, 12, 26) - 0.5))

    # Walls and towers around the yard, with the open gate on the right.
    tower(a, 40, 122, 62, 380, 21, 60, 0.26)
    wall(a, 116, 640, 176, 372, 22, 0.25)
    tower(a, 300, 366, 116, 374, 23, None, 0.29)
    tower(a, 596, 664, 92, 380, 24, 82, 0.34)
    tower(a, 826, 900, 80, 380, 25, 88, 0.28)
    wall(a, 894, 980, 170, 380, 26, 0.22)
    wall(a, 660, 830, 150, 372, 27, 0.33)
    gate = np.minimum(box(X, Y, gx - 46, 250, gx + 46, 372), ellipse(X, Y, gx, 252, 46, 52))
    a.put(gate - 9, "stone", 0.52 + 0.1 * np.sin(np.arctan2(Y - 252, X - gx) * 20) - 0.002 * (X - gx))
    light = np.exp(-(np.hypot(X - gx, (Y - 330) * 0.9) / 74) ** 2)
    a.put(gate, "dawn", 0.42 + 0.58 * light)
    a.put((gate < 0) & (Y > 338 + 5 * noise(X, X * 0, 4, 20)), "dawn", 0.34 + 0.2 * light)
    for side in (-1, 1):  # the doors, open
        door = polygon(X, Y, [(gx + side * 46, 214), (gx + side * 32, 226), (gx + side * 32, 374), (gx + side * 46, 372)])
        a.put(door, "wood", 0.4 - 0.12 * ((X % 5) < 1) - 0.2 * ((Y % 44) < 4))
    for x, y in ((332, 172), (332, 226), (630, 150), (630, 204), (80, 130), (863, 150), (863, 214)):
        window(a, x, y, 3.4, 9, stained=(y > 200))
    for x in (180, 240, 430, 500, 560):
        window(a, x, 252, 5, 14, stained=True)

    # Flagstones in perspective.
    depth = np.maximum(Y - horizon + 12, 1) / 60
    u, v = (X - 480) / depth / 46, 26 / depth
    row = np.floor(v * 0.42)
    column = u * 0.62 + (row % 2) * 0.5
    tone = noise(np.floor(column) * 3.7, row * 6.1, 41, 1.0, 1)
    joint = (np.abs(column % 1 - 0.5) > 0.5 - 0.03) | (np.abs((v * 0.42) % 1 - 0.5) > 0.5 - np.clip(0.05 * depth ** 0.2, 0.03, 0.12))
    floor = Y > horizon + 10
    shine = np.exp(-(((X - gx) + (Y - 366) * 0.9) / (46 + (Y - 366) * 0.75)) ** 2) * np.exp(-(Y - 366) / 120)
    a.put(floor, "stone", 0.24 + 0.17 * (tone - 0.5) + 0.12 * (noise(X, Y * 2, 42, 16, 3) - 0.5) - 0.1 * joint)
    fog(a, np.where(floor, 0.85 * shine, 0), "warm", 0.4 + 0.42 * shine + 0.2 * (tone - 0.5) - 0.14 * joint)

    # The summoning circle, cracked and dying.
    ex, ey = 268, 466
    ring = np.hypot((X - ex) / 1.0, (Y - ey) / 0.3)
    t = np.arctan2((Y - ey) / 0.3, X - ex)
    crack = noise(X, Y * 2.4, 51, 20, 3)
    fog(a, np.where(floor, 0.5 * np.exp(-(ring / 190) ** 2), 0), "blood", 0.24)
    lines = (np.abs(ring - 206) < 2.4) | (np.abs(ring - 186) < 1.5) | (np.abs(ring - 118) < 1.8)
    lines |= (ring > 186) & (ring < 206) & (np.abs(np.sin(t * 15)) < 0.12)
    for i in range(5):
        p, q = (np.pi * 2 * i / 5 + 0.3), (np.pi * 2 * (i + 2) / 5 + 0.3)
        lines |= segment(X, (Y - ey) / 0.3, (ex + 186 * np.cos(p), 186 * np.sin(p)), (ex + 186 * np.cos(q), 186 * np.sin(q))) < 1.9
    a.put(lines & floor & (crack > 0.34), "blood", 0.4 + 0.55 * (crack - 0.3))

    # Blood on the stones.
    pool = ellipse(X, Y, 306, 492, 118, 21) + 9 * (noise(X, Y * 2, 61, 14, 3) - 0.5)
    a.put(pool, "blood", 0.3 + 0.22 * (noise(X, Y * 3, 62, 18) - 0.5) + 0.25 * (np.abs(pool + 3) < 1.2))
    for x, y, r in ((470, 470, 15), (520, 440, 9), (432, 510, 12), (590, 420, 7), (150, 512, 13), (640, 404, 5)):
        d = ellipse(X, Y, x, y, r, r * 0.3) + 2 * (noise(X, Y, 63, 4) - 0.5)
        a.put(d, "blood", 0.34)

    # The revenant on its back: legs, cape, breastplate, arm, helmet with a crown.
    cape = polygon(X, Y, curve([(150, 492), (170, 440), (300, 430), (420, 470)], 14) + curve([(420, 470), (400, 506), (260, 512), (150, 492)], 14))
    a.put(cape, "cloth4", 0.22 + 0.16 * np.sin(X * 0.16 + Y * 0.09) + 0.12 * (noise(X, Y, 70, 12) - 0.5))

    def plate(d, bevel, base=0.26):
        """Blackened steel: dark, with a hard shine toward the light and the red of the circle on its lower edge."""
        a.put(d - 1.8, "dark", 0.0)
        light = a.lit(d, bevel, base, 0.95)
        a.put(d, "iron", light + 0.16 * (light > base + 0.24) + 0.12 * (noise(X, Y, 71, 7) - 0.5))
        below = np.gradient(d, axis=0) > 0.45
        a.put((d < 0) & (d > -2.2) & below, "blood", 0.52)

    def limb(p, q, r0, r1, lames, bevel=8):
        """An arm or a leg out of overlapping plates."""
        for k in range(lames):
            t0, t1 = k / lames, (k + 1) / lames
            at = lambda t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
            r = r0 + (r1 - r0) * (t0 + t1) / 2
            plate(segment(X, Y, at(t0 + 0.02), at(t1 - 0.02), r * 1.04, r * 0.86), bevel)

    def spike(x, y, angle, length, width):
        c, n = np.cos(angle), np.sin(angle)
        d = polygon(X, Y, [(x - n * width, y + c * width), (x + c * length, y + n * length), (x + n * width, y - c * width)])
        a.put(d - 1.4, "dark", 0.0)
        a.solid(d, "iron", 3, 0.42, 0.85)

    # Far leg, bent, then the near one.
    limb((322, 462), (372, 436), 12, 10, 3), limb((376, 438), (424, 474), 11, 8, 4)
    spike(374, 430, -1.4, 17, 5)
    plate(polygon(X, Y, [(418, 462), (430, 460), (452, 476), (450, 484), (424, 484)]), 5)
    limb((318, 482), (386, 480), 13, 11, 4), limb((392, 481), (448, 492), 11, 8, 4)
    spike(390, 472, -1.2, 15, 5)
    plate(polygon(X, Y, [(442, 480), (456, 472), (466, 486), (462, 500), (444, 500)]), 5)
    # Skirt of plates, then the breastplate with a ridge and hanging chain.
    for k in range(4):
        plate(polygon(X, Y, [(286 + k * 11, 436 + k * 3), (304 + k * 11, 440 + k * 3), (308 + k * 10, 484), (290 + k * 10, 490)]), 5)
    chest = polygon(X, Y, curve([(206, 452), (214, 424), (262, 420), (302, 436)], 14) + curve([(302, 436), (308, 466), (288, 490), (236, 488)], 14) + [(212, 478)])
    plate(chest, 17, 0.24)
    a.put(polyline(X, Y, curve([(210, 462), (246, 448), (304, 458)]), 1.0), "iron", 0.62)
    a.put(polyline(X, Y, curve([(211, 465), (246, 451), (304, 461)]), 1.0), "dark", 0.0)
    for k in range(3):
        a.put((np.abs(polyline(X, Y, curve([(232 + k * 22, 430), (244 + k * 22, 456), (234 + k * 22, 486)]), 0.0)) < 0.9) & (chest < -3), "dark", 0.1)
    # Pauldrons with spikes, the near arm, a fist that still holds nothing.
    plate(ellipse(X, Y, 224, 436, 23, 15, -0.35), 9)
    for x, y, q in ((210, 430, -2.3), (222, 423, -1.75), (238, 424, -1.2)):
        spike(x, y, q, 20, 5)
    limb((218, 466), (196, 492), 10, 8, 3), limb((196, 494), (238, 508), 8, 7, 3)
    for k in range(4):
        plate(segment(X, Y, (242 + k * 2.5, 502 + k * 4.4), (252 + k * 1.5, 503 + k * 4), 2.3), 2)
    plate(ellipse(X, Y, 214, 466, 20, 16, -0.2), 9)
    for x, y, q in ((198, 462, 2.9), (204, 454, -2.7)):
        spike(x, y, q, 17, 5)
    # Great helm on its side, with a crown of iron thorns.
    helm = polygon(X, Y, [(150, 446), (160, 436), (184, 434), (200, 444), (202, 462), (190, 474), (164, 474), (152, 464)])
    for x, y, q, n in ((154, 462, 2.75, 26), (150, 454, 3.05, 34), (152, 446, -2.85, 32), (160, 438, -2.45, 26), (174, 434, -2.0, 18)):
        spike(x, y, q, n, 5)
    plate(helm, 9, 0.3)
    a.put(polygon(X, Y, [(172, 443), (194, 448), (195, 454), (174, 451)]), "dark", 0.0)
    a.put(segment(X, Y, (180, 448), (187, 450), 1.2), "ember", 0.6)
    for k in range(4):
        a.put(segment(X, Y, (172 + k * 5, 459 + k * 0.6), (171 + k * 5, 467 + k * 0.6), 0.7), "dark", 0.0)
    # Its fire goes out: cracks in the breastplate.
    for points in ([(238, 442), (252, 456), (246, 470), (254, 480)], [(252, 456), (272, 452), (290, 464)], [(272, 452), (280, 438)]):
        d = polyline(X, Y, points, 1.3, 0.6)
        fog(a, 0.6 * np.exp(-np.maximum(d, 0) / 4), "fire", 0.42)
        a.put(d, "ember", 0.78)
    # A raven on the spoils.
    rx, ry = 268, 412
    raven = np.minimum.reduce([ellipse(X, Y, rx, ry, 9, 5, 0.5), circle(X, Y, rx - 8, ry - 6, 4), polygon(X, Y, [(rx + 5, ry), (rx + 18, ry + 9), (rx + 5, ry + 6)]), polygon(X, Y, [(rx - 11, ry - 8), (rx - 17, ry - 5), (rx - 10, ry - 4)]),
                               segment(X, Y, (rx, ry + 4), (rx - 1, ry + 10), 0.8)])
    a.put(raven, "night", 0.05 + 0.24 * (raven > -1.6) * (Y < ry))

    # Its sword, taller than a man, stuck in the ground.
    sx, tip = 604, 506
    fog(a, np.where(floor, 0.5 * np.exp(-(np.hypot((X - sx) / 34, (Y - tip) / 8)) ** 2), 0), "night", 0.02)
    blade = polygon(X, Y, [(sx - 13, 404), (sx + 9, 402), (sx + 12, tip - 4), (sx + 2, tip + 3), (sx - 7, tip - 4)])
    a.put(blade - 1.6, "steel", 0.0)
    a.put(blade, "steel", np.where(X < sx - 2 + (Y - 404) * 0.03, 0.62, 0.38) + 0.14 * (noise(X, Y, 81, 10, 3) - 0.5))
    a.put((blade < 0) & (np.abs(X - sx + 1) < 1), "steel", 0.2)
    a.put((blade < 0) & (noise(X, Y * 0.4, 82, 7, 3) + (Y - 478) / 90 > 0.6), "blood", 0.36 + 0.2 * (X < sx))
    for d, m in ((polygon(X, Y, [(sx - 34, 398), (sx - 26, 391), (sx + 22, 388), (sx + 31, 393), (sx + 24, 402), (sx - 25, 406)]), "iron"),
                 (segment(X, Y, (sx - 3, 392), (sx - 4, 378), 4.0), "leather"), (circle(X, Y, sx - 4, 374, 5.5), "iron")):
        a.put(d - 1.6, "iron", 0.0)
        a.put(d, m, a.lit(d, 4, 0.5, 0.7) - (0.14 * ((Y % 6) < 2) if m == "leather" else 0))
    a.put(circle(X, Y, sx - 4, 374, 2), "ember", 0.6)
    # Rubble where it went in.
    for x, y, r in ((sx - 26, tip, 7), (sx + 24, tip + 2, 8), (sx - 12, tip + 8, 5), (sx + 8, tip + 10, 6), (sx + 42, tip - 2, 4)):
        d = polygon(X, Y, [(x - r, y), (x - r * 0.4, y - r * 0.8), (x + r * 0.7, y - r * 0.6), (x + r, y + r * 0.2), (x, y + r * 0.4)])
        a.put(d - 1, "stone", 0.0)
        a.solid(d, "stone", 3, 0.44, 0.7)

    mage(a, gx - 6, 384, 1.5, 1)
    fog(a, np.where(floor, 0.4 * np.exp(-((X - gx + 26) / 14) ** 2) * np.exp(-((Y - 398) / 10) ** 2), 0), "night", 0.05)
    for x, y, s, f in ((410, 92, 1.3, 1), (446, 74, 1.0, -1), (520, 118, 0.9, 0), (724, 62, 1.1, 1), (770, 84, 0.8, -1)):
        bat(a, x, y, s, f)
    brazier(a, 64, 424, 0.9)
    brazier(a, 912, 440, 1.25, 6)
    darken_rim(a)
    save(a, "end_back.png")


if __name__ == "__main__":
    wanted = sys.argv[1:] or ["title", "end"]
    if "title" in wanted:
        title()
    if "end" in wanted:
        end()
