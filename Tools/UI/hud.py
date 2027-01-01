"""The sprites of the HUD: the player's vessels at the top left, the bars of enemies and bosses, and the frames of the toolbar.

Made with forge.py at the real size of each interface scale and packed by make_hud.py. The cells, where something fills up, have the same
numbers in RPGHudPaint.h. Moving things are loops of FRAMES pictures called <name>_0 and so on, which the game blends into
each other. What fills up is painted whole and cut by the game.
"""

import json
from pathlib import Path

import numpy as np

import pixel as px
from forge import SS, Piece, blur, churn, finish, grid_of, hexes, ramp, ring, smooth, still, to_linear

FRAMES = 8
REPO = Path(__file__).resolve().parents[2]

# x, y, width, height in the player's block.
BLOCK = (256, 62)
CENTRE = (30, 30)
HEALTH = (59, 8, 176, 15)
RESOURCE = (68, 35, 126, 14)
ORB = (14, 14, 32, 32)
# Where the art of a resource begins, and its size. Its cell lies inside.
PART = (54, 24, 158, 34)
PLATES = 6
SEAL, SEAL_CENTRE = 78, 39.0
BEADS = 30
SLOT, HOLE = 50, 40
BOSS_CAP, BOSS_MID, BOSS_LONG, BOSS_HIGH = 40, 16, 288, 10

BLOOD = hexes("140104 3d030a 7a0711 b80f17 e62a1e ff6a38 ffc08a")
MANA = hexes("03061c 0a1650 1433a4 2263e0 48a2ff 9fdcff f2feff")
SOUL = hexes("0b0420 260b56 52209a 8c46dc c58cff f4dcff")
HEAT = hexes("1a0303 5c0a05 b32407 f2600c ffb02e ffe98c fffdea")
SPARK = hexes("0e1a04 2c4a0a 62941a a8d83a dcff7a fbffe0")
TRAIL = hexes("2c0c06 6e2410 b85424 e8904a ffd08c")


def circle(X, Y, x, y, r):
    return np.hypot(X - x, Y - y) - r


def cells(w, h, k):
    X, Y = grid_of(w, h, k)
    return X, Y, np.ones(X.shape)


# --- liquids --------------------------------------------------------------------------------------------------------

def liquid(k, w, h, stops, t, seed, flow=1.0, bubbles=7, bright=0.0, sparkle=0):
    """What runs in a round glass: streams that turn into each other, darker towards the walls, with bubbles in it."""
    X, Y, a = cells(w, h, k)
    v = (Y - h / 2) / (h / 2)
    turn = 2 * np.pi * t
    bend = 3.2 * (churn(X, Y, seed + 50, 13, t, 2) - 0.5)
    body = churn(X * 0.55 + bend + flow * np.sin(turn) * 0.8, Y * 1.25 + bend, seed, 6.5, t)
    veins = 1 - np.abs(churn(X * 0.5 - bend * 1.4, Y * 1.5 + bend, seed + 9, 7.0, t, 2) - 0.5) * 7
    value = 0.47 + bright + 0.62 * (body - 0.5) + 0.20 * np.clip(veins, 0, 1) ** 2
    value = value - 0.30 * np.abs(v) ** 2.6 + 0.10 * smooth(0.25, 0.85, v) * (1 - smooth(0.85, 1, v))
    value = value + 0.17 * np.exp(-((v + 0.52) / 0.2) ** 2)
    rng = np.random.default_rng(seed)
    for i in range(bubbles):
        x0, phase, r = rng.uniform(4, w - 4), rng.random(), rng.uniform(0.55, 1.25)
        up = (t + phase) % 1.0
        d = circle(X, Y, x0 + 1.5 * np.sin(turn + i), h * (1.02 - 0.92 * up), r)
        fade = np.sin(np.pi * up)
        value = value + fade * (0.24 * np.exp(-(d / 0.24) ** 2) - 0.10 * (d < -0.2))
    for i in range(sparkle):
        x, y, phase = rng.uniform(2, w - 2), rng.uniform(2, h - 2), rng.random()
        life = max(0.0, np.sin(2 * np.pi * (t + phase))) ** 3
        d = np.hypot(X - x, Y - y)
        value = value + life * (0.9 * np.exp(-(d / 0.42) ** 2) + 0.18 * np.exp(-(d / 1.5) ** 2))
    return still(ramp(stops, np.clip(value, 0, 1)), a, k)


def lip(k, h, stops, t, seed, w=10):
    """The end of a liquid, which sloshes. Its own 4 first units lie over the liquid, the rest hangs over its edge."""
    X, Y, _ = cells(w, h, k)
    v = (Y - h / 2) / (h / 2)
    turn = 2 * np.pi * t
    front = 5.4 + 1.1 * np.sin(Y * 0.55 + turn) + 0.7 * np.sin(Y * 1.1 - 2 * turn + seed) - 1.5 * v ** 2
    d = X - front
    value = 0.60 + 0.34 * np.exp(-((d + 0.55) / 0.55) ** 2) - 0.3 * np.abs(v) ** 2.6
    alpha = smooth(0.25, -0.25, d) * smooth(0, 4, X)
    for i in range(3):
        up = (t + i / 3) % 1.0
        drop = circle(X, Y, 6.6 + 1.7 * np.sin(np.pi * up), h * (0.2 + 0.28 * i) + 1.5 * up, 0.75 * np.sin(np.pi * up))
        alpha = np.maximum(alpha, smooth(0.2, -0.2, drop) * (up > 0.05))
        value = np.where(drop < 0, 0.72, value)
    return still(ramp(stops, np.clip(value, 0, 1)), alpha, k)


def glass(k, w, h, seed, tint=(0.9, 0.95, 1.0), crack=False):
    """The light on a round glass, over whatever is in it."""
    X, Y, _ = cells(w, h, k)
    v = (Y - h / 2) / (h / 2)
    break_ = smooth(0.30, 0.48, px.noise(X, Y * 0.3, seed, 17, 2))
    streak = np.exp(-((v + 0.60) / 0.13) ** 2) * (0.34 + 0.34 * break_)
    low = np.exp(-((v - 0.80) / 0.10) ** 2) * 0.16
    dark = 0.62 * smooth(0.72, 1.02, np.abs(v)) + 0.50 * np.exp(-X / 1.6) + 0.50 * np.exp(-(w - X) / 1.6)
    white = np.clip(streak + low, 0, 1)
    alpha = np.clip(white + dark * (1 - white), 0, 0.92)
    rgb = np.asarray(tint) * (white / np.maximum(alpha, 1e-4))[..., None] * 1.0
    return still(rgb, alpha, k)


def cracks(k, w, h, seed, count=6):
    X, Y, _ = cells(w, h, k)
    rng = np.random.default_rng(seed)
    d = np.full(X.shape, 9.0)
    for i in range(count):
        x, y = rng.uniform(w * 0.08, w * 0.92), rng.choice([0.0, h])
        points, angle = [(x, y)], rng.uniform(0.6, 2.5) * (1 if y == 0 else -1)
        for _ in range(4):
            angle += rng.uniform(-0.7, 0.7)
            x, y = x + np.cos(angle) * h * 0.28, y + np.sin(angle) * h * 0.24
            points.append((x, y))
            if rng.random() < 0.6:
                turn = angle + rng.choice([-1, 1]) * rng.uniform(0.6, 1.1)
                d = np.minimum(d, px.segment(X, Y, (x, y), (x + np.cos(turn) * 3.4, y + np.sin(turn) * 3.4), 0.13, 0.02))
        d = np.minimum(d, px.polyline(X, Y, points, 0.24, 0.05))
    line, shine = smooth(0.25, 0.0, d), np.exp(-((d - 0.42) / 0.22) ** 2) * 0.5
    alpha = np.clip(line * 0.85 + shine, 0, 1)
    rgb = np.array([1.0, 0.86, 0.80]) * (shine * 1.2 / np.maximum(alpha, 1e-4))[..., None]
    return still(rgb, alpha, k)


def pit(w, h, k, top, foot, seed):
    """The inside of an empty vessel, with what stuck to its walls."""
    X, Y, a = cells(w, h, k)
    v = (Y - h / 2) / (h / 2)
    film = px.noise(X * 0.5, Y, seed, 5, 3)
    shade = np.clip(0.5 + 0.5 * v, 0, 1)[..., None]
    rgb = np.asarray(top) * (1 - shade) + np.asarray(foot) * shade
    rgb = rgb * (0.55 + 0.9 * film)[..., None] * (1 - 0.6 * np.abs(v) ** 3)[..., None]
    return rgb, a


def halo(shape, k, reach=6.0, strength=1.0):
    """A soft light around a shape, white, for tinting. shape is a distance on a grid of the picture."""
    n = k * SS
    solid = blur((shape < 0).astype(float), reach * n / 3.2)
    alpha = np.clip(solid * 1.35, 0, 1) ** 1.3 * strength
    return still(np.full((*shape.shape, 3), 3.0), alpha, k)


# --- ornaments ------------------------------------------------------------------------------------------------------

def rivet(p, x, y, r=1.3, material="bronze", base=3.0):
    p.add(circle(p.X, p.Y, x, y, r), material, base, r)


def gem(p, x, y, r, colour, base=3.0):
    """A cut stone in a bronze setting, with its own light."""
    X, Y = p.X, p.Y
    d = np.abs(X - x) + np.abs(Y - y) * 0.9 - r
    p.add(d - 1.1, "bronze", base, 1.0)
    p.add(d, "black", base + 0.3, 0.8)
    facet = np.where(Y < y, 1.0, 0.45) * np.where(X < x, 1.0, 0.66)
    p.light(smooth(0.1, -0.5, d) * facet * 0.6, np.asarray(colour))
    p.light(np.exp(-(np.hypot(X - x + r * 0.3, Y - y + r * 0.35) / (r * 0.17)) ** 2) * 1.0, np.array([1, 0.9, 0.85]))


def skull(p, x, y, s, base=4.0):
    """A small skull, s is half its width."""
    X, Y = (p.X - x) / s, (p.Y - y) / s
    M = np.abs(X)
    top = (np.hypot(X, (Y + 0.15) / 0.95) - 1) * s
    jaw = px.box(X, Y, -0.56, 0.3, 0.56, 1.28, 0.18) * s
    p.add(np.minimum(top, jaw), "bone", base, s * 0.62)
    for d, deep in ((np.hypot((M - 0.44) / 0.30, (Y - 0.10 - 0.18 * (M - 0.44)) / 0.27) - 1, 1.5), (np.maximum(np.abs(X) - 0.11 - (Y - 0.42) * 0.35, np.abs(Y - 0.5) - 0.13) * 3, 0.9),
                    (np.hypot((M - 0.92) / 0.18, (Y - 0.62) / 0.3) - 1, 0.7)):
        p.carve(d * s * 0.3, deep * s * 0.24, 0.25 * s * 0.3)
        p.stain = np.where(d < 0, 0.0, p.stain)
    teeth = np.minimum(np.abs(M - 0.13), np.abs(M - 0.37)) * s - 0.16
    p.carve(np.maximum(teeth, px.box(X, Y, -0.6, 0.82, 0.6, 1.3) * s), 0.5, 0.2)
    dark = np.minimum(np.hypot((M - 0.44) / 0.27, (Y - 0.10) / 0.24) - 1, np.abs(X) * 5 + np.abs(Y - 0.5) * 6 - 0.85)
    p.tint[dark < 0] = 0.04


# --- the player's block ---------------------------------------------------------------------------------------------

def health_shape(X, Y, grow=0.0):
    x, y, w, h = HEALTH
    return px.box(X, Y, x - 12, y - grow, x + w + grow, y + h + grow, min(2.0 + grow, 4))


def player_back(k):
    """The hollows of the medallion and of the blood vessel."""
    w, h = BLOCK
    X, Y = grid_of(w, h, k)
    out = np.zeros((h * k, w * k, 4), np.uint8)
    x, y, cw, ch = HEALTH
    rgb, a = pit(cw, ch, k, (0.018, 0.004, 0.010), (0.085, 0.010, 0.020), 3)
    px.paste(out, still(rgb, a, k), x * k, y * k)
    ox, oy, ow, oh = ORB
    rgb, a = pit(ow, oh, k, (0.010, 0.006, 0.024), (0.045, 0.018, 0.10), 5)
    px.paste(out, still(rgb, a * (circle(*grid_of(ow, oh, k), ow / 2, oh / 2, 16.2) < 0), k), ox * k, oy * k)
    return out


def orb_glass(k):
    w = ORB[2]
    X, Y = grid_of(w, w, k)
    r = np.hypot(X - w / 2, Y - w / 2) / 16
    shine = np.exp(-(((X - 10.5) * 0.75 + (Y - 7.5) * 0.9) / 2.6) ** 2 - (((X - 10.5) * 0.7 - (Y - 7.5) * 0.9) / 5.2) ** 2) * 0.62
    low = np.exp(-((r - 0.86) / 0.07) ** 2) * smooth(0.1, 0.9, (X + Y - w) / w) * 0.42
    dark = smooth(0.70, 1.03, r) * 0.80
    white = np.clip(shine + low, 0, 1)
    alpha = np.clip(white + dark * (1 - white), 0, 1) * (r < 1.02)
    return still(np.array([0.95, 0.9, 1.0]) * (white / np.maximum(alpha, 1e-4))[..., None], alpha, k)


def player_frame(k):
    w, h = BLOCK
    p = Piece(w, h, k, 21)
    X, Y = p.X, p.Y
    cx, cy = CENTRE
    x, y, cw, ch = HEALTH
    x1, mid = x + cw, y + ch / 2
    # The cage of the vessel: two forged rails that meet in a spear head.
    rails = px.box(X, Y, cx, y - 4.0, x1 + 3.4, y + ch + 4.0, 2.4)
    p.add(rails, "iron", 0, 2.0)
    head = px.polygon(X, Y, [(x1 + 1, y - 4.6), (x1 + 8, y - 2.2), (x1 + 11.5, mid - 2.6), (x1 + 20, mid), (x1 + 11.5, mid + 2.6), (x1 + 8, y + ch + 2.2), (x1 + 1, y + ch + 4.6)])
    p.add(head, "iron", 0.4, 3.2, 0.7)
    for s in (-1, 1):
        # A bronze wire along each rail, and thorns that hold the glass.
        line = mid + s * (ch / 2 + 2.3)
        p.add(np.maximum(np.abs(Y - line) - 0.75, px.box(X, Y, x + 2, 0, x1 - 3, h)), "bronze", 1.6, 0.75)
        for at in np.linspace(x + 14, x1 - 10, 12):
            p.carve(np.maximum(np.abs(X - at) - 0.35, np.abs(Y - line) - 1.0), 0.8, 0.3)
    hole = px.box(X, Y, x, y, x1, y + ch, 1.6)
    p.hole(hole)
    for at, wide in ((x + cw * 0.25, 2.1), (x + cw * 0.75, 2.1)):
        d = px.box(X, Y, at - wide, y - 5.2, at + wide, y + ch + 5.2, 1.2)
        claw = np.maximum(d, np.minimum(Y - (y + 3.2 - 1.1 * np.abs(X - at)), -(Y - (y + ch - 3.2 + 1.1 * np.abs(X - at)))))
        p.add(claw, "bronze", 2.2, 1.3)
        for s in (-1, 1):
            rivet(p, at, mid + s * (ch / 2 + 2.9), 1.05, "iron", 3.2)
    gem(p, x1 + 7.2, mid, 3.5, (0.95, 0.03, 0.04), 2.6)
    # The medallion: a thick ring with a bronze lip, cut with runes, held by four claws.
    d = circle(X, Y, cx, cy, 27.6) + 0.5 * (px.noise(X, Y, 77, 7, 2) - 0.5)
    p.add(d, "iron", 1.5, 3.4)
    angle = np.arctan2(Y - cy, X - cx)
    r = np.hypot(X - cx, Y - cy)
    p.carve(np.abs(r - 22.2) - 2.1, 0.9, 0.6)
    rune = (np.abs(((angle / (2 * np.pi) * 24) % 1) - 0.5) * 2 * np.pi * 22.2 / 24 - 0.55 - 1.0 * (px.noise(angle * 9 + 40, r * 0.7, 91, 1.3, 1) > 0.55) * (np.abs(r - 22.2) < 0.7))
    p.raise_(np.maximum(rune, np.abs(r - 22.2) - 1.4), 0.9, 0.4)
    p.add(np.abs(r - 17.6) - 1.5, "bronze", 3.4, 1.4)
    p.hole(circle(X, Y, cx, cy, 16.2))
    for q in (np.pi * 0.25, np.pi * 0.75, -np.pi * 0.25, -np.pi * 0.75):
        c, s = np.cos(q), np.sin(q)
        at = lambda u, v: (cx + c * u - s * v, cy + s * u + c * v)
        d = px.polygon(X, Y, [at(29.6, -2.6), at(29.6, 2.6), at(20, 2.4), at(13.4, 0), at(20, -2.4)])
        p.add(d, "bronze", 3.8, 1.7)
        rivet(p, *at(24.6, 0), 1.25, "iron", 5.4)
    skull(p, cx, cy + 24.0, 5.0, 5.0)
    p.blood(np.exp(-(((X - 46) / 11) ** 2 + ((Y - 52) / 7) ** 2)) * 1.1)
    p.blood(np.exp(-(((X - 226) / 13) ** 2 + ((Y - 4) / 5) ** 2)) * 0.95)
    p.blood(np.exp(-(((X - 128) / 16) ** 2 + ((Y - 27) / 3) ** 2)) * 0.9)
    out = p.render()
    under = np.zeros_like(out)
    px.paste(under, glass(k, cw, ch, 11), x * k, y * k)
    px.paste(under, orb_glass(k), ORB[0] * k, ORB[1] * k)
    return px.paste(under, out, 0, 0)


def player_glow(k):
    w, h = BLOCK
    X, Y = grid_of(w + 16, h + 16, k)
    X, Y = X - 8, Y - 8
    return halo(np.minimum(circle(X, Y, *CENTRE, 27), health_shape(X, Y, 4)), k, 5.5, 0.95)


# --- the four resources. All pictures are PART in size ----------------------------------------------------------------

def part(k, seed):
    p = Piece(PART[2], PART[3], k, seed)
    p.X, p.Y = p.X + PART[0], p.Y + PART[1]
    return p


def part_grid(k):
    X, Y = grid_of(PART[2], PART[3], k)
    return X + PART[0], Y + PART[1]


def vial_shape(X, Y, grow=0.0):
    """A long phial that lies on its side: a round belly at the medallion, a neck to the right."""
    x, y, w, h = RESOURCE
    mid, end = y + h / 2, x + w
    half = (h / 2 + 1.2 * np.exp(-((X - x - 9) / 11) ** 2)) * 1.0
    half = half * (1 - 0.46 * smooth(end - 13, end - 5, X))
    return np.maximum(np.abs(Y - mid) - half - grow, np.maximum(x - 6 - X, X - end - grow))


def mana_back(k):
    X, Y = part_grid(k)
    v = (Y - RESOURCE[1]) / RESOURCE[3]
    film = px.noise(X * 0.5, Y, 8, 5, 3)
    rgb = (np.array([0.006, 0.010, 0.040]) + np.array([0.012, 0.030, 0.13]) * v[..., None]) * (0.5 + film)[..., None]
    return still(rgb, (vial_shape(X, Y) < 0) * 0.96, k)


def mana_fill(k, t):
    """Only the cell: cut by the shape of the phial."""
    x, y, w, h = RESOURCE
    tall = h + 4
    out = liquid(k, w, tall, MANA, t, 31, 1.4, 5, 0.03, 16)
    X, Y = grid_of(w, tall, k)
    cover = finish(np.ones((*X.shape, 3)), (vial_shape(X + x, Y + y - 2) < 0).astype(float), k)[..., 3]
    out[..., 3] = np.uint8(out[..., 3].astype(int) * cover // 255)
    return out


def mana_frame(k):
    p = part(k, 41)
    X, Y = p.X, p.Y
    x, y, w, h = RESOURCE
    mid, end = y + h / 2, x + w
    body = vial_shape(X, Y)
    # Silver at both ends and a thin net of wire between them.
    p.add(np.maximum(vial_shape(X, Y, 2.4), X - x - 4.5 - 1.6 * np.cos((Y - mid) * 0.9)), "steel", 0.5, 1.8, tint=(214, 220, 255))
    p.add(np.maximum(vial_shape(X, Y, 2.2), np.abs(X - end + 3.2) - 2.2), "steel", 0.6, 1.6, tint=(214, 220, 255))
    p.add(px.box(X, Y, end - 1, mid - 5.6, end + 3.4, mid + 5.6, 1.4), "steel", 1.4, 1.6, tint=(214, 220, 255))
    p.add(px.box(X, Y, end + 3, mid - 3.8, end + 11, mid + 3.8, 1.6), "cork", 0.4, 2.2)
    p.add(px.box(X, Y, end + 5, mid - 4.4, end + 7, mid + 4.4, 0.9), "leather", 1.2, 0.9)
    shell = np.abs(body + 0.1) - 0.85
    p.add(np.maximum(shell, px.box(X, Y, x + 2, 0, end - 3, 99)), "steel", 0.4, 0.8, tint=(150, 166, 220))
    for at in (x + w * 0.25, x + w * 0.5, x + w * 0.75):
        band = np.maximum(np.abs(X - at) - 1.1, vial_shape(X, Y, 1.7))
        p.add(np.maximum(band, 2.8 - np.abs(Y - mid) - 2.0), "steel", 1.0, 0.9, tint=(190, 200, 245))
    p.add(circle(X, Y, x - 3.5, mid, 8.2), "steel", 0.8, 3.0, tint=(206, 212, 250))
    gem(p, x - 2.4, mid, 3.6, (0.10, 0.35, 1.0), 3.4)
    out = p.render()
    under = np.zeros_like(out)
    shine = glass(k, w, h, 17, (0.75, 0.88, 1.0))
    px.paste(under, shine, (x - PART[0]) * k, (y - PART[1]) * k)
    cover = finish(np.ones((*X.shape, 3)), (body < 0).astype(float), k)[..., 3]
    under[..., 3] = np.uint8(under[..., 3].astype(int) * cover // 255)
    return px.paste(under, out, 0, 0)


def blade_shape(X, Y):
    x, y, w, h = RESOURCE
    mid, end = y + h / 2, x + w
    half = (h / 2 - 0.3) * (1 - smooth(end - 20, end + 1.0, X) ** 1.25) + 0.0
    nicks = 0.0
    for at, side, deep, wide in ((92, -1, 1.5, 1.5), (117, 1, 1.9, 1.9), (131, -1, 1.1, 1.2), (150, -1, 2.0, 1.7), (163, 1, 1.3, 1.3), (104, 1, 0.9, 1.1)):
        nicks = nicks + deep * np.exp(-((X - at) / wide) ** 2) * (np.sign(Y - mid) == side)
    edge = 0.35 * (px.noise(X, Y * 0.1, 15, 3, 2) - 0.5)
    return np.maximum(np.abs(Y - mid) - half + nicks + edge, np.maximum(x - 3 - X, X - end))


def blade(k, heat=None, t=0.0):
    """The blade, cold or glowing. heat 0 is a dull red and 1 nearly white."""
    p = part(k, 52)
    X, Y = p.X, p.Y
    x, y, w, h = RESOURCE
    mid = y + h / 2
    d = blade_shape(X, Y)
    p.add(d, "iron", 0, 4.6, 0.25, 0.5)
    groove = np.maximum(np.abs(Y - mid) - 1.7, X - (x + w - 26))
    p.carve(groove, 1.1, 1.2)
    if heat is not None:
        flow = churn(X * 0.6, Y * 1.2, 61, 5.5, t)
        scale = px.noise(X, Y, 63, 3.2, 3)
        core = smooth(-0.4, -4.6, d)
        value = 0.12 + 0.20 * heat + 0.24 * core + 0.46 * (flow - 0.5) - 0.34 * smooth(0.52, 0.72, scale) * (1 - 0.6 * heat) + 0.13 * np.exp(-((d + 0.5) / 0.7) ** 2)
        p.glow = ramp(HEAT, np.clip(value, 0, 1)) * (0.72 + 0.5 * heat)
        p.glow *= (d < 0)[..., None]
    return p.render()


def fury_fill(k, t, heat):
    whole = blade(k, heat, t)
    x, y, w, h = RESOURCE
    a, b = (x - PART[0]) * k, (y - 2 - PART[1]) * k
    return whole[b:b + (h + 4) * k, a:a + w * k].copy()


def fury_front(k, t):
    """The last of the glow, running out into the cold steel."""
    w, h = 16, RESOURCE[3] + 4
    X, Y = grid_of(w, h, k)
    v = np.abs(Y - h / 2) / (h / 2)
    f = churn(X, Y, 71, 4, t)
    value = 1.0 - X / w + 0.5 * (f - 0.5)
    alpha = np.clip(value * 1.25 - 0.12, 0, 1) * smooth(0.84, 0.62, v)
    return still(ramp(HEAT, np.clip(0.18 + 0.62 * value * (1 - 0.4 * v), 0, 1)), alpha, k)


def fury_flame(k, t):
    """Fire on the upper edge of the blade."""
    w, h = RESOURCE[2], 20
    X, Y = grid_of(w, h, k)
    up = (h - 5 - Y) / (h - 5)
    sway = 2.4 * (churn(X, Y, 83, 9, t, 2) - 0.5) * np.clip(up, 0, 1)
    tongues = churn((X + sway) * 1.0, Y * 0.40 + 0.0, 81, 4.2, t, 2)
    value = tongues * 1.45 - 0.34 - 0.92 * up
    alpha = smooth(0.0, 0.16, value) * smooth(h, h - 6, Y)
    return still(ramp(HEAT, np.clip(0.24 + value * 1.25, 0, 1)), alpha * 0.92, k)


def fury_frame(k):
    """The hilt, and a hook that carries the point."""
    p = part(k, 53)
    X, Y = p.X, p.Y
    x, y, w, h = RESOURCE
    mid = y + h / 2
    for s in (-1, 1):
        arm = px.curve([(x - 3, mid), (x - 4, mid + s * 7), (x + 1.5, mid + s * 11.6)], 12)
        p.add(px.polyline(X, Y, arm, 2.9, 1.7), "bronze", 1.0, 1.9)
        p.add(circle(X, Y, x + 1.6, mid + s * 11.0, 2.1), "bronze", 1.8, 2.0)
    p.add(px.box(X, Y, x - 7, mid - 5.6, x + 1.2, mid + 5.6, 2.2), "iron", 2.0, 2.2)
    gem(p, x - 2.8, mid, 3.2, (1.0, 0.24, 0.02), 4.0)
    p.blood(np.exp(-(((X - x) / 8) ** 2 + ((Y - mid - 8) / 5) ** 2)) * 1.0)
    return p.render()


def resolve_back(k):
    """A dark rack with a place for each plate."""
    p = part(k, 64)
    X, Y = p.X, p.Y
    x, y, w, h = RESOURCE
    p.add(px.box(X, Y, x - 8, y - 3.4, x + w + 3.6, y + h + 3.4, 2.2), "iron", 0, 1.8)
    for s in (y - 1.9, y + h + 1.9):
        p.add(np.maximum(np.abs(Y - s) - 0.6, px.box(X, Y, x, 0, x + w, 99)), "gold", 1.4, 0.6)
    for i in range(PLATES):
        d = px.box(X, Y, x + i * 21 + 0.8, y, x + i * 21 + 20.2, y + h, 1.5)
        p.add(d, "pit", -3.0, 0.1)
        p.light(smooth(0, -3, d) * (0.30 + 0.5 * px.noise(X, Y, 65 + i, 4, 2)) * np.exp(-((Y - y - h / 2) / 2.6) ** 2), np.array([0.030, 0.012, 0.003]))
    return p.render()


def plate(k, step, steps=6):
    """One pair of plates, from wide open to shut. 21 by 14."""
    w, h = 21, RESOURCE[3]
    p = Piece(w, h, k, 75)
    X, Y = p.X, p.Y
    t = step / (steps - 1)
    gap = (1 - t) * (h / 2 - 1.6)
    mid = h / 2
    shut = step == steps - 1
    for s in (-1, 1):
        V = (Y - mid) * s
        # The edge of each plate has a tooth that locks into the other one.
        tooth = 1.5 * np.clip(1 - np.abs(X - w / 2 - s * 4.2) / 2.4, 0, 1) - 1.5 * np.clip(1 - np.abs(X - w / 2 + s * 4.2) / 2.4, 0, 1)
        lower = gap - V - tooth * s * 0.5
        d = np.maximum(px.box(X, Y, 0.9, 0.1, w - 0.9, h - 0.1, 1.5), lower)
        p.add(d, "steel", 0.6, 2.2, 0.8, tint=(196, 212, 244))
        trim = np.maximum(np.abs(lower + 1.3) - 0.55, d)
        p.add(trim, "gold", 2.5, 0.5)
        if h / 2 - gap > 4:
            rivet(p, 3.6, mid + s * (gap + (h / 2 - gap) * 0.62), 0.8, "gold", 2.6)
            rivet(p, w - 3.6, mid + s * (gap + (h / 2 - gap) * 0.62), 0.8, "gold", 2.6)
    if shut:
        cross = np.minimum(px.box(X, Y, w / 2 - 1.25, 1.6, w / 2 + 1.25, h - 1.6, 0.4), px.box(X, Y, w / 2 - 4.4, mid - 2.6, w / 2 + 4.4, mid - 0.3, 0.4))
        p.add(cross - 0.7, "iron", 2.4, 0.8)
        p.add(cross, "gold", 3.1, 1.0)
        p.light(smooth(0.4, -0.5, cross) * 0.34, np.array([1.0, 0.62, 0.18]))
    else:
        p.light(np.exp(-((np.abs(Y - mid) - gap) / 0.5) ** 2) * (p.alpha > 0) * 0.16 * t, np.array([1.0, 0.55, 0.14]))
    return p.render(False)


def resolve_frame(k):
    p = part(k, 66)
    X, Y = p.X, p.Y
    x, y, w, h = RESOURCE
    mid = y + h / 2
    d = px.polygon(X, Y, [(x - 9, mid - 9.5), (x - 1, mid - 9.5), (x - 0.4, mid + 2), (x - 5, mid + 10.5), (x - 9, mid + 10.5)])
    p.add(d, "iron", 1.0, 2.2)
    end = x + w
    tip = px.polygon(X, Y, [(end + 0.6, mid - 9.2), (end + 7.2, mid - 7.4), (end + 9.4, mid - 1), (end + 6.0, mid + 6.6), (end + 0.6, mid + 10.6)])
    p.add(tip, "steel", 1.0, 2.6, 0.8, tint=(196, 212, 244))
    p.add(np.abs(tip + 1.6) - 0.6, "gold", 2.8, 0.5)
    gem(p, end + 4.4, mid - 0.4, 2.3, (1.0, 0.55, 0.08), 3.2)
    for i in range(1, PLATES):
        p.add(px.box(X, Y, x + i * 21 - 0.9, y - 3.2, x + i * 21 + 0.9, y + 1.4, 0.7), "iron", 1.2, 0.9)
        p.add(px.box(X, Y, x + i * 21 - 0.9, y + h - 1.4, x + i * 21 + 0.9, y + h + 3.2, 0.7), "iron", 1.2, 0.9)
    return p.render()


def string_line(X, t, slack, wave):
    x, y, w, h = RESOURCE
    u = (X - x) / w
    mid = y + h / 2
    turn = 2 * np.pi * t
    return mid + slack * 4 * u * (1 - u) + wave * np.sqrt(np.clip(np.sin(np.pi * u), 0, 1)) * (np.sin(u * 21 - turn * 2) + 0.5 * np.sin(u * 34 + turn * 3))


def energy_back(k):
    """A bow of dark horn lies behind the string, so that it can be read on any ground. The string hangs."""
    p = part(k, 86)
    X, Y = p.X, p.Y
    x, y, w, h = RESOURCE
    mid = y + h / 2
    u = np.clip((X - x) / w, 0, 1)
    thick = h / 2 - 0.4 - 1.9 * np.abs(u - 0.5) * 2
    d = np.maximum(np.abs(Y - mid) - thick, np.maximum(x - 8 - X, X - x - w - 2))
    p.add(d, "black", 0, 2.6)
    p.add(np.maximum(d + 1.5, -99), "pit", -1.2, 0.3)
    p.light(smooth(-1.4, -3, d) * 0.05 * (0.5 + px.noise(X, Y, 87, 5, 2)), np.array([0.45, 0.6, 0.25]))
    for i in range(1, 4):
        p.add(np.maximum(np.abs(X - x - w * i / 4) - 0.5, d), "bronze", 0.8, 0.5)
    line = np.abs(Y - string_line(X, 0, 2.6, 0)) - 0.55
    p.add(np.maximum(line, np.maximum(x - X, X - x - w)), "bone", 1.5, 0.55, tint=(150, 150, 120))
    return p.render()


def energy_fill(k, t, wave):
    w, h = RESOURCE[2], RESOURCE[3] + 4
    X, Y = grid_of(w, h, k)
    X, Y = X + RESOURCE[0], Y + RESOURCE[1] - 2
    u = (X - RESOURCE[0]) / w
    line = string_line(X, t, 0, wave)
    d = np.abs(Y - line)
    pulse = np.exp(-((((u * 3 - t) % 1.0) - 0.5) / 0.13) ** 2)
    core = smooth(0.95 + 0.5 * pulse, 0.35, d)
    aura = np.exp(-(d / (2.0 + 1.6 * pulse)) ** 2) * (0.50 + 0.45 * pulse)
    ghost = np.exp(-((Y - 2 * (RESOURCE[1] + RESOURCE[3] / 2) + line) / 0.7) ** 2) * 0.35
    edge = smooth(h / 2, h / 2 - 3, np.abs(Y - RESOURCE[1] - RESOURCE[3] / 2))
    alpha = np.clip(core + aura + ghost, 0, 1) * edge
    return still(ramp(SPARK, np.clip(0.36 + 0.62 * core + 0.20 * pulse, 0, 1)), alpha, k)


def energy_front(k, t):
    """The knot of light where the tight part ends."""
    w, h = 16, RESOURCE[3] + 4
    X, Y = grid_of(w, h, k)
    dx, dy = np.abs(X - w / 2), np.abs(Y - h / 2)
    r = np.hypot(dx, dy)
    beat = 0.85 + 0.15 * np.sin(2 * np.pi * t)
    star = np.exp(-dx / (0.55 * beat) - dy / (3.0 * beat)) + np.exp(-dy / 0.5 - dx / (2.3 * beat))
    alpha = np.clip(1.3 * np.exp(-(r / (1.7 * beat)) ** 2) + star * 0.95 + 0.34 * np.exp(-(r / 4) ** 2), 0, 1) * smooth(h / 2, h / 2 - 2, dy)
    return still(ramp(SPARK, np.clip(0.55 + alpha * 0.5, 0, 1)), alpha, k)


def energy_frame(k):
    """Two daggers hold the string."""
    p = part(k, 88)
    X, Y = p.X, p.Y
    x, y, w, h = RESOURCE
    mid = y + h / 2
    for at, s in ((x - 2.5, -1), (x + w + 2.5, 1)):
        edge = px.polygon(X, Y, [(at - 1.9, mid + 1), (at + 1.9, mid + 1), (at + 1.5, mid + 9), (at, mid + 13.6), (at - 1.5, mid + 9)])
        p.add(edge, "steel", 1.0, 1.9, 0.2)
        p.add(px.box(X, Y, at - 1.5, mid - 11, at + 1.5, mid - 1, 1.0), "leather", 1.2, 1.4)
        for j in range(4):
            p.carve(np.abs((Y - mid + 9.4 - j * 2.3) + (X - at) * 0.5) - 0.3, 0.5, 0.3)
        p.add(px.box(X, Y, at - 5.0, mid - 1.5, at + 5.0, mid + 1.5, 1.3), "bronze", 2.2, 1.4)
        p.add(circle(X, Y, at, mid - 11.6, 2.0), "bronze", 2.0, 1.9)
        p.add(circle(X, Y, at, mid, 1.9), "bone", 3.4, 1.4, tint=(215, 235, 150))
    return p.render()


def part_glow(k, name):
    X, Y = part_grid(k)
    x, y, w, h = RESOURCE
    bow = np.maximum(np.abs(Y - y - h / 2) - h / 2 + 2.4 + 1.9 * np.abs(np.clip((X - x) / w, 0, 1) - 0.5) * 2, px.box(X, Y, x - 4, 0, x + w + 4, 99))
    return halo({"mana": vial_shape(X, Y, 2), "fury": blade_shape(X, Y), "energy": bow}.get(name, px.box(X, Y, x - 4, y - 2, x + w + 4, y + h + 2, 3)), k, 4.5, 0.9)


# --- bosses and enemies ---------------------------------------------------------------------------------------------

def boss_piece(w, k, seed, left=None, right=None):
    """A stretch of the rails. The hollow is BOSS_HIGH high and begins at y 8."""
    p = Piece(w, 26, k, seed)
    X, Y = p.X, p.Y
    mid = 8 + BOSS_HIGH / 2
    p.add(np.abs(Y - mid) - BOSS_HIGH / 2 - 4.2, "iron", 0, 2.0)
    for s in (-1, 1):
        p.add(np.abs(Y - mid - s * (BOSS_HIGH / 2 + 2.3)) - 0.75, "bronze", 1.6, 0.75)
    p.hole(np.abs(Y - mid) - BOSS_HIGH / 2)
    return p, X, Y, mid


def boss_mid(k):
    p, X, Y, mid = boss_piece(BOSS_MID * 3, k, 101)
    for i in range(3):
        for s in (-1, 1):
            thorn = px.polygon(X, Y, [(i * 16 + 6.6, mid + s * 9.4), (i * 16 + 9.4, mid + s * 9.4), (i * 16 + 8, mid + s * (BOSS_HIGH / 2 - 2.4))])
            p.add(thorn, "iron", 2.4, 1.0)
    out = p.render()
    return out[:, BOSS_MID * k:2 * BOSS_MID * k]


def boss_cap(k, right):
    """The end of the bar, BOSS_CAP wide, with the hollow against its inner edge. A winged blade."""
    p = Piece(BOSS_CAP, 26, k, 103 + right)
    X = p.X if right else BOSS_CAP - p.X
    Y, mid = p.Y, 8 + BOSS_HIGH / 2
    p.add(np.maximum(np.abs(Y - mid) - BOSS_HIGH / 2 - 4.2, X - 8), "iron", 0, 2.0)
    for s in (-1, 1):
        p.add(np.maximum(np.abs(Y - mid - s * (BOSS_HIGH / 2 + 2.3)) - 0.75, X - 3), "bronze", 1.6, 0.75)
        wing = px.polygon(X, Y, [(2, mid + s * 4), (4, mid + s * 11.6), (13, mid + s * 12.6), (25, mid + s * 8.0), (17, mid + s * 6.4), (22, mid + s * 3.0), (10, mid + s * 2)])
        p.add(wing, "iron", 1.0, 2.4, 0.7)
        p.carve(px.polyline(X, Y, [(6, mid + s * 9.6), (13, mid + s * 9.8), (20, mid + s * 7.8)], 0.5), 0.9, 0.4)
    spike = px.polygon(X, Y, [(5, mid - 4.6), (14, mid - 3.4), (37.5, mid), (14, mid + 3.4), (5, mid + 4.6)])
    p.add(spike, "steel", 2.0, 2.6, 0.2, tint=(190, 180, 196))
    x = 8.2
    d = np.abs(X - x) + np.abs(Y - mid) * 0.9 - 4.0
    p.add(d - 1.2, "bronze", 4.0, 1.0)
    p.add(d, "black", 4.3, 0.8)
    p.light(smooth(0.1, -0.5, d) * np.where(Y < mid, 1.0, 0.45), np.array([0.95, 0.03, 0.04]))
    p.hole(np.maximum(np.abs(Y - mid) - BOSS_HIGH / 2, X - 1.0))
    p.blood(np.exp(-(((X - 13) / 9) ** 2 + ((Y - mid - 8) / 4) ** 2)) * 1.05)
    return p.render()


def boss_crest(k):
    """A horned skull over crossed bones and torn wings of iron."""
    w, h, c = 92, 38, 46
    p = Piece(w, h, k, 111)
    X, Y = p.X, p.Y
    M = np.abs(X - c)
    for tip, root, low in (((43, 24), 27, 31), ((36, 17.5), 23, 28), ((27, 12), 19, 25)):
        d = px.polygon(M, Y, px.curve([(6, low), (20, low - 1), tip], 10) + px.curve([tip, (20, root - 4), (6, root - 5)], 10))
        p.add(d, "iron", 0.5, 2.0, 0.6)
        p.carve(px.polyline(M, Y, px.curve([(8, root - 1), (20, root - 1.5), (tip[0] - 2, tip[1] + 0.8)], 10), 0.35), 0.8, 0.4)
    horn = px.curve([(7, 14), (17, 14), (21, 8), (16.4, 1.0)], 18)
    d = px.polyline(M, Y, horn, 3.5, 0.5)
    p.add(d, "bone", 2.0, 3.0, tint=(150, 120, 110))
    along = np.arctan2(Y - 8, M - 10)
    p.carve(np.where(d < 0, np.abs(((along * 4.4) % 1) - 0.5) * 2.0 - 0.28, 9), 0.5, 0.3)
    skull(p, c, 16.0, 11.0, 4.0)
    for s in (-1, 1):
        r = np.hypot(X - c - s * 4.9, Y - 17.1)
        p.light(np.exp(-(r / 1.15) ** 2) * 2.2, np.array([1.0, 0.42, 0.10]))
        p.light(np.exp(-(r / 2.9) ** 2) * 0.5, np.array([1.0, 0.07, 0.02]))
    p.blood(np.exp(-(((X - c - 3) / 7) ** 2 + ((Y - 29) / 4) ** 2)) * 1.1)
    p.blood(np.exp(-(((X - 15) / 9) ** 2 + ((Y - 24) / 4) ** 2)) * 1.0)
    return p.render()


FOES = {"foe": (40, 4), "elite": (64, 5)}


def foe_frame(k, name):
    """A sliver of forged iron with a point at each end. The hollow begins at x 7 and y 3."""
    w, h = FOES[name]
    p = Piece(w + 14, h + 6, k, 121)
    X, Y = p.X, p.Y
    mid, far = 3 + h / 2, w + 7
    d = px.polygon(X, Y, [(6, 0.9), (far + 1, 0.9), (far + 6.4, mid), (far + 1, h + 5.1), (6, h + 5.1), (0.6, mid)])
    p.add(d, "iron", 0, 1.5)
    p.hole(px.box(X, Y, 7, 3, far, 3 + h, 0.5))
    if name == "elite":
        for x in (4.2, far + 2.8):
            p.add(np.abs(X - x) + np.abs(Y - mid) - 2.1, "gold", 1.4, 1.0)
    return p.render()


def foe_back(k, name):
    w, h = FOES[name]
    rgb, a = pit(w, h, k, (0.014, 0.004, 0.008), (0.060, 0.010, 0.016), 9)
    return still(rgb, a * 0.94, k)


# --- the toolbar ----------------------------------------------------------------------------------------------------

RARITY = {"Common": ("iron", (230, 226, 220), None), "Uncommon": ("bronze", (176, 214, 150), (0.10, 0.62, 0.12)), "Rare": ("steel", (150, 178, 236), (0.08, 0.30, 1.0)),
          "Epic": ("steel", (206, 150, 232), (0.55, 0.10, 0.95)), "Legendary": ("gold", (255, 214, 150), (1.0, 0.33, 0.03)),
          "Empty": ("black", (200, 196, 214), None), "Locked": ("black", (170, 166, 190), None)}


def slot_frame(k, name):
    """A forged frame, SLOT wide around a hollow of HOLE."""
    material, tint, light = RARITY[name]
    p = Piece(SLOT, SLOT, k, 131 + list(RARITY).index(name))
    X, Y = p.X, p.Y
    n, a = SLOT, (SLOT - HOLE) / 2
    U, V = np.minimum(X, n - X), np.minimum(Y, n - Y)
    outer = px.box(X, Y, 0.8, 0.8, n - 0.8, n - 0.8, 3.2)
    p.add(outer, "iron" if material != "black" else "black", 0, 2.3)
    inner = np.abs(px.box(X, Y, a - 0.9, a - 0.9, n - a + 0.9, n - a + 0.9, 1.6)) - 0.85
    p.add(inner, material, 1.8, 0.8, tint=tint)
    # Corners of the finer metal, like the claws of a setting.
    d = px.polygon(U, V, [(0.6, 0.6), (11.5, 0.6), (8.4, 3.4), (6.6, 6.6), (3.4, 8.4), (0.6, 11.5)])
    p.add(d, material, 1.6, 1.5, tint=tint)
    p.add(np.hypot(U - 3.7, V - 3.7) - 1.35, "iron", 3.2, 1.3)
    p.hole(px.box(X, Y, a, a, n - a, n - a, 1.0))
    if light is not None:
        for x, y in ((n / 2, 2.5), (n / 2, n - 2.5)):
            q = np.abs(X - x) * 0.8 + np.abs(Y - y) - 2.0
            p.add(q - 0.8, material, 2.2, 0.8, tint=tint)
            p.add(q, "black", 2.6, 0.6)
            p.light(smooth(0.1, -0.4, q) * np.where(Y < y, 1.0, 0.6), np.array(light))
    spots = {"Uncommon": (8, 44), "Epic": (44, 7), "Legendary": (43, 44), "Common": (45, 42)}
    if name in spots:
        x, y = spots[name]
        p.blood(np.exp(-(((X - x) / 7) ** 2 + ((Y - y) / 7) ** 2)) * 0.95)
    out = p.render()
    # The frame throws a shadow into its hollow.
    shade = px.box(X, Y, a, a, n - a, n - a, 1.0)
    light_ = np.clip(1 + (px.box(X, Y, a + 1.5, a + 2.2, n - a + 1, n - a + 1, 1.0)) / 4.2, 0, 1) * (shade < 0)
    return px.paste(still(np.zeros((*X.shape, 3)), light_ * 0.62, k), out, 0, 0)


def potion_frame(k, on):
    n = 36
    p = Piece(n, n, k, 141)
    X, Y = p.X, p.Y
    U, V = np.minimum(X, n - X), np.minimum(Y, n - Y)
    p.add(px.box(X, Y, 0.5, 0.5, n - 0.5, n - 0.5, 4), "iron" if on else "black", 0, 1.5)
    p.add(px.polygon(U, V, [(0.4, 0.4), (8, 0.4), (4.6, 2.6), (2.6, 4.6), (0.4, 8)]), "bronze" if on else "black", 1.2, 1.1)
    p.hole(px.box(X, Y, 2.2, 2.2, n - 2.2, n - 2.2, 2.4))
    return p.render()


def seal_shape(p):
    X, Y = p.X, p.Y
    c = SEAL_CENTRE
    return X, Y, np.hypot(X - c, Y - c), np.arctan2(Y - c, X - c)


# The three claws between the steps of fervour: lower middle, upper left, upper right.
CLAWS = (np.pi / 2, -np.pi * 5 / 6, -np.pi / 6)


def seal_ring(p, broken=False):
    X, Y, r, q = seal_shape(p)
    c = SEAL_CENTRE
    p.add(r - 36.4 + 0.5 * (px.noise(X, Y, 151, 6, 2) - 0.5), "iron", 0, 2.6)
    p.add(np.abs(r - 35.0) - 0.8, "black" if broken else "bronze", 2.0, 0.7)
    p.carve(np.abs(r - 30.6) - 2.9, 2.3, 0.7)
    p.add(np.abs(r - 26.2) - 1.3, "iron" if broken else "bronze", 1.8, 1.2)
    for a in CLAWS:
        u, v = np.cos(a), np.sin(a)
        at = lambda along, side: (c + u * along - v * side, c + v * along + u * side)
        d = px.polygon(X, Y, [at(38.0, -4.2), at(38.0, 4.2), at(29, 3.8), at(21.6, 0), at(29, -3.8)])
        p.add(d, "iron", 2.2, 2.2)
        p.add(d + 1.7, "black" if broken else "bronze", 3.6, 1.0)
        rivet(p, *at(32.6, 0), 1.5, "iron", 4.8)
    for i in range(BEADS):
        a = bead_angle(i)
        p.carve(circle(X, Y, c + 30.6 * np.cos(a), c + 30.6 * np.sin(a), 2.0), 0.9, 0.8)
    p.hole(r - 25.0)


def bead_angle(i):
    """Clockwise from the lower claw, ten for each step, with room for the claws."""
    step, place = divmod(i, 10)
    room = 0.19
    return np.pi / 2 + (step + room / 2 / (2 * np.pi / 3) * 2 + (place + 0.5) / 10 * (1 - 2 * room / (2 * np.pi / 3))) * 2 * np.pi / 3


def crack_lines(X, Y, seed, count, reach=(24.0, 37.5)):
    c = SEAL_CENTRE
    rng = np.random.default_rng(seed)
    d = np.full(X.shape, 9.0)
    for i in range(count):
        a = 2 * np.pi * (i + rng.uniform(0.15, 0.85)) / count
        points = []
        for r in np.linspace(reach[1], reach[0], 7):
            points.append((c + r * np.cos(a), c + r * np.sin(a)))
            a += rng.uniform(-0.085, 0.085)
        d = np.minimum(d, px.polyline(X, Y, points, 0.62, 0.22))
        x, y = points[3]
        b = a + rng.choice([-1, 1]) * 1.3
        d = np.minimum(d, px.segment(X, Y, (x, y), (x + 4.5 * np.cos(b), y + 4.5 * np.sin(b)), 0.34, 0.05))
    return d


def seal(k, broken=False):
    p = Piece(SEAL, SEAL, k, 150)
    seal_ring(p, broken)
    if not broken:
        return p.render()
    X, Y = p.X, p.Y
    p.carve(crack_lines(X, Y, 5, 9) - 0.25, 2.6, 0.5)
    p.tint *= 0.62
    whole = p.render()
    # Three pieces that have slipped, each a little way out and round.
    out, yy, xx = np.zeros_like(whole), *np.mgrid[0:SEAL * k, 0:SEAL * k]
    c = SEAL_CENTRE * k
    q = np.arctan2(yy - c, xx - c)
    wobble = 0.05 * np.sin(np.hypot(xx - c, yy - c) / k * 1.7)
    for start, end, dx, dy in ((0.35, 2.45, 0.9, 1.5), (2.45, 4.30, -1.7, 0.2), (4.30, 6.633, 0.7, -1.1)):
        a = (q - 0.35 + wobble) % (2 * np.pi) + 0.35
        piece = whole.copy()
        piece[(a < start) | (a >= end - 0.035)] = 0
        px.paste(out, ring(piece, k), round(dx * k), round(dy * k))
    return out


def seal_cracks(k):
    """Glowing cracks for the warning. They show more the closer the oath is to breaking."""
    X, Y = grid_of(SEAL, SEAL, k)
    d = crack_lines(X, Y, 5, 9)
    core, aura = smooth(0.25, -0.2, d), np.exp(-(np.maximum(d, 0) / 1.1) ** 2) * 0.55
    alpha = np.clip(core + aura, 0, 1)
    return still(ramp(HEAT, np.clip(0.32 + 0.6 * core, 0, 1)), alpha, k)


def seal_back(k):
    """The round hollow behind the weapon."""
    n = 52
    X, Y = grid_of(n, n, k)
    r = np.hypot(X - n / 2, Y - n / 2) / 25.4
    film = px.noise(X, Y, 161, 7, 3)
    rgb = np.array([0.050, 0.046, 0.085])[None, None] * (1.5 - 1.15 * r + 0.9 * (film - 0.5))[..., None]
    shade = np.clip((np.hypot(X - n / 2 - 1.4, Y - n / 2 - 2.0) - 20) / 6, 0, 1)
    return still(rgb * (1 - 0.8 * shade)[..., None], (r < 1).astype(float), k)


def seal_light(k):
    """Light inside the hollow while the fervour is high. White, for tinting."""
    n = 52
    X, Y = grid_of(n, n, k)
    r = np.hypot(X - n / 2, Y - n / 2) / 25.4
    alpha = smooth(0.15, 1.0, r) ** 1.5 * (r < 1) * 0.75
    return still(np.full((*X.shape, 3), 2.0), alpha, k)


def seal_glow(k):
    n = SEAL + 20
    X, Y = grid_of(n, n, k)
    r = np.hypot(X - n / 2, Y - n / 2)
    return still(np.full((*X.shape, 3), 3.0), np.clip(np.exp(-((r - 35) / 5.5) ** 2) * 0.85, 0, 1), k)


def bead(k, i, hot):
    """One ember in the groove of the seal: its light, which takes the colour of the oath, and its white core."""
    n = 10
    X, Y = grid_of(n, n, k)
    a = bead_angle(i)
    # The middle of the bead, less the whole units that its place is rounded to.
    x, y = SEAL_CENTRE + 30.6 * np.cos(a), SEAL_CENTRE + 30.6 * np.sin(a)
    X, Y = X - n / 2 - (x - round(x)), Y - n / 2 - (y - round(y))
    u, v = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a)
    d = np.hypot(u / 2.0, v / 2.35)
    if hot:
        return still(np.full((*X.shape, 3), 3.0), np.exp(-(d / 0.44) ** 2) * 0.95, k)
    solid = smooth(1.05, 0.85, d)
    value = 0.50 + 0.5 * np.exp(-((d - 0.1) / 0.75) ** 2)
    return still(np.ones((*X.shape, 3)) * value[..., None] * 1.5, np.clip(solid + np.exp(-(d / 1.25) ** 2) * 0.55, 0, 1), k)


def emblem(X, Y, name):
    """The sign of each oath in a square from -1 to 1."""
    M = np.abs(X)
    box = lambda x0, y0, x1, y1, r=0.05: px.box(X, Y, x0, y0, x1, y1, r)
    if name == "NoRetreat":      # a foot that stays: a boot print over a line
        return np.minimum.reduce([box(-0.34, -0.8, 0.16, 0.34, 0.16), box(-0.34, 0.0, 0.62, 0.36, 0.16), box(-0.8, 0.58, 0.8, 0.82)])
    if name == "StrongestFirst":  # a crown
        return np.minimum(px.polygon(X, Y, [(-0.8, 0.28), (-0.82, -0.52), (-0.38, -0.08), (0, -0.78), (0.38, -0.08), (0.82, -0.52), (0.8, 0.28)]), box(-0.8, 0.46, 0.8, 0.74))
    if name == "NoHealing":      # a drop, struck through
        drop = np.minimum(np.hypot(X, Y - 0.24) - 0.50, px.polygon(X, Y, [(0, -0.88), (0.43, -0.02), (-0.43, -0.02)]))
        slash = px.segment(X, Y, (-0.78, 0.70), (0.78, -0.62), 0.11)
        return np.minimum(np.maximum(drop, -(slash - 0.13)), slash)
    if name == "NoRest":         # an hourglass
        return np.minimum.reduce([px.polygon(X, Y, [(-0.52, -0.62), (0.52, -0.62), (0.05, 0), (0.52, 0.62), (-0.52, 0.62), (-0.05, 0)]), box(-0.68, -0.86, 0.68, -0.64), box(-0.68, 0.64, 0.68, 0.86)])
    if name == "TrueAim":       # a sword
        return np.minimum.reduce([px.polygon(X, Y, [(-0.17, -0.55), (0, -0.92), (0.17, -0.55), (0.17, 0.3), (-0.17, 0.3)]), box(-0.52, 0.28, 0.52, 0.48), box(-0.1, 0.45, 0.1, 0.78), np.hypot(X, Y - 0.82) - 0.14])
    return np.minimum.reduce([px.segment(X, Y, (-0.62 + i * 0.5, 0.66), (-0.38 + i * 0.5, -0.66), 0.13, 0.06) for i in range(3)])   # three cuts


def oath_seal(k, name, colour, broken=False):
    """A drop of wax with the sign of the oath pressed into it, 24 by 24."""
    n = 24
    p = Piece(n, n, k, 171 + len(name))
    X, Y = p.X, p.Y
    c = n / 2
    q = np.arctan2(Y - c, X - c)
    edge = 10.0 + 0.55 * np.sin(q * 5 + len(name)) + 0.4 * np.sin(q * 3 + 1.0)
    tint = np.array(colour)
    d = np.hypot(X - c, Y - c) - edge
    p.add(d, "wax", 0, 2.8)
    p.carve(np.hypot(X - c, Y - c) - 7.5, 1.2, 0.7)
    p.raise_(emblem((X - c) / 6.3, (Y - c) / 6.3, name) * 6.3, 1.5, 0.75)
    sign = smooth(0.25, -0.25, emblem((X - c) / 6.3, (Y - c) / 6.3, name) * 6.3)
    base = np.clip(tint, 0.02, 1)
    grey = np.full(3, base.mean() * 0.35 + 0.05)
    shown = grey if broken else base * 0.8 + 0.01
    pale = grey * 1.9 if broken else np.minimum(base * 0.9 + 0.55, 1.0)
    p.tint = (shown * (1 - sign[..., None]) + pale * sign[..., None]) * 1.5
    if broken:
        line = px.polyline(X, Y, [(5, 1), (9, 7), (8, 12), (14, 16), (13.5, 23)], 0.75, 0.6)
        p.hole(line)
    return p.render()


def shard(k, i):
    n = 12
    p = Piece(n, n, k, 181 + i)
    rng = np.random.default_rng(190 + i)
    points = [(6 + rng.uniform(2.4, 5) * np.cos(a), 6 + rng.uniform(2.4, 5) * np.sin(a)) for a in np.sort(rng.uniform(0, 2 * np.pi, 3)) + np.array([0, 0.4, 0.8])]
    p.add(px.polygon(p.X, p.Y, points), "iron", 0, 1.6)
    return p.render()


def gold_back(k):
    w, h = 72, 18
    X, Y = grid_of(w, h, k)
    alpha = 0.62 * smooth(w, w * 0.45, X) * smooth(0, 3, Y) * smooth(h, h - 3, Y) * smooth(0, 4, X)
    return still(np.full((*X.shape, 3), 0.004), alpha, k)


def words_back(k):
    """Behind the words of the oath: dark at the seal, nothing at the far end. 200 by 40."""
    w, h = 200, 40
    X, Y = grid_of(w, h, k)
    alpha = 0.72 * smooth(0, w * 0.62, X) * np.exp(-((Y - h / 2) / (h * 0.36)) ** 4)
    return still(np.full((*X.shape, 3), 0.004), alpha, k)


def oaths():
    rows = json.loads((REPO / "Content/Data/Oaths.json").read_text(encoding="utf-8-sig"))
    return {r["Id"]: [r["Color"][c] for c in "RGB"] for r in rows}


def jobs():
    """Name of each sprite, and what paints it. Every painter takes the scale first."""
    x, y, w, h = HEALTH
    rx, ry, rw, rh = RESOURCE
    out = {"player_back": (player_back,), "player_frame": (player_frame,), "player_glow": (player_glow,), "health_cracks": (cracks, w, h, 7),
           "mana_back": (mana_back,), "mana_frame": (mana_frame,), "fury_back": (blade,), "fury_frame": (fury_frame,),
           "resolve_back": (resolve_back,), "resolve_frame": (resolve_frame,), "energy_back": (energy_back,), "energy_frame": (energy_frame,),
           "boss_left": (boss_cap, False), "boss_mid": (boss_mid,), "boss_right": (boss_cap, True), "boss_crest": (boss_crest,), "boss_glass": (glass, BOSS_LONG, BOSS_HIGH, 19),
           "seal": (seal,), "seal_broken": (seal, True), "seal_cracks": (seal_cracks,), "seal_back": (seal_back,), "seal_light": (seal_light,), "seal_glow": (seal_glow,),
           "potion_on": (potion_frame, True), "potion_off": (potion_frame, False), "gold_back": (gold_back,), "words_back": (words_back,)}
    for name in ("mana", "fury", "resolve", "energy"):
        out[f"{name}_glow"] = (part_glow, name)
    for i in range(6):
        out[f"plate_{i}"] = (plate, i)
    for name in RARITY:
        out[f"slot_{name}"] = (slot_frame, name)
    for name in FOES:
        fw, fh = FOES[name]
        out[f"{name}_frame"], out[f"{name}_back"] = (foe_frame, name), (foe_back, name)
        out[f"{name}_fill"], out[f"{name}_trail"] = (liquid, fw, fh, BLOOD, 0.2, 5, 1, 0, 0.14), (liquid, fw, fh, TRAIL, 0.2, 6, 1, 0, 0.1)
    for i in range(BEADS):
        out[f"bead_{i}"], out[f"ember_{i}"] = (bead, i, False), (bead, i, True)
    for name, colour in oaths().items():
        out[f"oath_{name}"], out[f"oath_{name}_broken"] = (oath_seal, name, colour), (oath_seal, name, colour, True)
    for i in range(5):
        out[f"shard_{i}"] = (shard, i)
    for f in range(FRAMES):
        t = f / FRAMES
        out[f"health_fill_{f}"] = (liquid, w, h, BLOOD, t, 21, 1.0, 9)
        out[f"health_front_{f}"] = (lip, h, BLOOD, t, 1)
        out[f"xp_fill_{f}"] = (liquid, ORB[2], ORB[3], SOUL, t, 25, 1.0, 6, 0.0, 7)
        out[f"mana_fill_{f}"] = (mana_fill, t)
        out[f"mana_front_{f}"] = (lip, rh, MANA, t, 2)
        out[f"fury_ember_{f}"], out[f"fury_hot_{f}"] = (fury_fill, t, 0.12), (fury_fill, t, 1.0)
        out[f"fury_front_{f}"], out[f"fury_flame_{f}"] = (fury_front, t), (fury_flame, t)
        out[f"energy_fill_{f}"], out[f"energy_snap_{f}"] = (energy_fill, t, 0.55), (energy_fill, t, 2.6)
        out[f"energy_front_{f}"] = (energy_front, t)
    for f in range(0, FRAMES, 2):
        t = f / FRAMES
        out[f"boss_fill_{f // 2}"] = (liquid, BOSS_LONG, BOSS_HIGH, BLOOD, t, 27, 1.0, 10)
        out[f"boss_front_{f // 2}"] = (lip, BOSS_HIGH, BLOOD, t, 4)
        out[f"health_trail_{f // 2}"] = (liquid, w, h, TRAIL, t, 23, 1.0, 5, 0.06)
    out["boss_trail"] = (liquid, BOSS_LONG, BOSS_HIGH, TRAIL, 0.0, 29, 1.0, 5, 0.06)
    return out


def to_srgb_ints(colour):
    """A colour of the data files, as the game shows it in letters and tints."""
    c = np.clip([colour[i] for i in "RGB"], 0, 1)
    return np.where(c < 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255
