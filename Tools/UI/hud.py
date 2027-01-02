"""The sprites of the HUD: the block of the player at the top left, the bars of bosses and enemies, and what stands behind words.

The frames are sculpted in Blender by hud_forge.py and wait in forged/. Here they come to the size of the sheet, and what moves
in them is painted with forge.py: blood, mana, a hot blade, plates, a string, the stone of the attack, the flask and wax. make_hud.py packs
all of it. Places are in hud_layout.py and have the same numbers in RPGHudPaint.cpp. Moving things are loops of FRAMES pictures called
<name>_0 and so on, which the game blends into each other. What fills up is painted whole and cut by the game.
"""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

import pixel as px
from forge import SS, Piece, blur, churn, finish, grid_of, hexes, ramp, ring, smooth, still, to_linear, to_srgb
from hud_layout import (BELL, BELL_SWINGS, BRAZIER, FUSE, LOCK, POINTER, POINTER_WAYS, BLOCK, BOSS_CAP, BOSS_HIGH, BOSS_LONG, BOSS_TOP, CHANNEL, CLASSES, CREST, FLASK, FLASK_BELLY, HEALTH, OATH, OATH_WAX, RESOURCE, SCROLL,
                        DROP, STAMINA, STONE, STONE_RADIUS)

FRAMES = 8
REPO = Path(__file__).resolve().parents[2]
FORGED = Path(__file__).resolve().parent / "forged"

# Where the art of a resource begins, and its size. Its cell lies inside.
PART = (74, 32, 158, 34)
PLATES = 6
# The channel of experience, in a square around the head.
RING = 80

BLOOD = hexes("140104 3d030a 7a0711 b80f17 e62a1e ff6a38 ffc08a")
MANA = hexes("03061c 0a1650 1433a4 2263e0 48a2ff 9fdcff f2feff")
SOUL = hexes("0b0420 260b56 52209a 8c46dc c58cff f4dcff")
HEAT = hexes("1a0303 5c0a05 b32407 f2600c ffb02e ffe98c fffdea")
LIFE = hexes("04140a 0b3318 1a6a2c 35a542 6fdb5c b9f78c f2ffd8")
SPARK = hexes("0e1a04 2c4a0a 62941a a8d83a dcff7a fbffe0")
HOLY = hexes("1c0e02 5a3408 a8701a e2b04a ffe08c fff8d8")
TRAIL = hexes("2c0c06 6e2410 b85424 e8904a ffd08c")
# In the order of ERPGResource, with the class whose frame it has.
KINDS = {"mana": MANA, "fury": HEAT, "resolve": HOLY, "energy": SPARK}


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
    streak = np.exp(-((v + 0.60) / 0.13) ** 2) * (0.48 + 0.34 * break_)
    low = np.exp(-((v - 0.80) / 0.10) ** 2) * 0.16
    dark = 0.34 * smooth(0.15, 0.95, v) + 0.50 * smooth(0.70, 1.02, np.abs(v)) + 0.50 * np.exp(-X / 1.6) + 0.50 * np.exp(-(w - X) / 1.6)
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


def rivet(p, x, y, r=1.3, material="bronze", base=3.0):
    p.add(circle(p.X, p.Y, x, y, r), material, base, r)


# --- what Blender sculpted ------------------------------------------------------------------------------------------

@lru_cache(None)
def master(name):
    """Linear colour times alpha, and alpha, six pixels per unit."""
    a = np.asarray(Image.open(FORGED / f"{name}.webp").convert("RGBA"), float) / 255
    return np.dstack([to_linear(a[..., :3]) * a[..., 3:], a[..., 3:]])


def sculpted(k, name, dull=False, x0=0, x1=None):
    """A render at k pixels for a unit, with the dark line of everything else in the game."""
    a = master(name)
    h, w = a.shape[0] * k // 6, a.shape[1] * k // 6
    if k != 6:
        a = np.dstack([np.asarray(Image.fromarray(a[..., c].astype(np.float32), "F").resize((w, h), Image.Resampling.BOX if k < 6 else Image.Resampling.BICUBIC)) for c in range(4)])
    cover = np.clip(a[..., 3], 0, 1)
    shown = to_srgb(a[..., :3] / np.maximum(cover, 1e-4)[..., None])
    if dull:
        shown = (shown.mean(-1, keepdims=True) * 0.85 + shown * 0.15) * np.array([0.60, 0.58, 0.62])
    # A little sharper, with deeper shadows.
    solid = cover[..., None]
    soft = blur(shown * solid, 1) / np.maximum(blur(solid, 1), 0.05)
    shown = np.clip(shown + 0.40 * (shown - soft) * solid, 0, 1)
    shown = np.clip(shown * 1.10 - 0.16 * shown * (1 - shown) * (1 - shown) * 2.2, 0, 1)
    grey = shown.mean(-1, keepdims=True)
    shown = np.clip(grey + (shown - grey) * 1.12, 0, 1)
    out = np.uint8(np.dstack([shown, cover]) * 255 + 0.5)
    out[out[..., 3] < 3] = 0
    return ring(out, k)[:, x0 * k:None if x1 is None else x1 * k].copy()


# --- the block of the player ----------------------------------------------------------------------------------------

def health_shape(X, Y, grow=0.0):
    x, y, w, h = HEALTH
    return px.box(X, Y, x - 12, y - grow, x + w + grow, y + h + grow, min(2.0 + grow, 4))


def channel(X, Y, grow=0.0):
    """The round channel of experience."""
    r = np.hypot(X - CREST[0], Y - CREST[1])
    return np.maximum(CHANNEL[0] - grow - r, r - CHANNEL[1] - grow)


def block_back(k):
    """The hollows behind everything that fills up, a little larger than they look."""
    w, h = BLOCK
    X, Y = grid_of(w, h, k)
    film = px.noise(X * 0.5, Y, 3, 5, 3)
    rgb, a = np.zeros((*X.shape, 3)), np.zeros(X.shape)
    x, y, cw, ch = HEALTH
    v = np.clip((Y - y) / ch, 0, 1)
    for d, top, foot, t in ((px.box(X, Y, x - 8, y - 3, x + cw + 2, y + ch + 3, 1), (0.016, 0.004, 0.009), (0.088, 0.010, 0.020), v),
                            (px.box(X, Y, RESOURCE[0] - 8, RESOURCE[1] - 2, RESOURCE[0] + RESOURCE[2] + 6, RESOURCE[1] + RESOURCE[3] + 3, 1), (0.008, 0.007, 0.014), (0.030, 0.026, 0.044), np.clip((Y - RESOURCE[1]) / RESOURCE[3], 0, 1)),
                            (channel(X, Y, 1.6), (0.010, 0.005, 0.024), (0.045, 0.018, 0.105), np.clip((Y - CREST[1] + 36) / 72, 0, 1)),
                            (np.hypot(X - STONE[0], Y - STONE[1]) - STONE_RADIUS - 1.5, (0.008, 0.007, 0.012), (0.030, 0.024, 0.036), np.clip((Y - STONE[1] + 7) / 14, 0, 1))):
        here = d < 0
        rgb[here] = ((np.array(top) * (1 - t[..., None]) + np.array(foot) * t[..., None]) * (0.55 + 0.9 * film)[..., None])[here]
        a[here] = 1
    return still(rgb, a, k)


def block_glass(k):
    """The light on the glass, over what moves and under the frame."""
    w, h = BLOCK
    X, Y = grid_of(w, h, k)
    r, q = np.hypot(X - CREST[0], Y - CREST[1]), np.arctan2(Y - CREST[1], X - CREST[0])
    d = channel(X, Y)
    middle = sum(CHANNEL) / 2
    white = np.exp(-((r - middle - 0.9) / 0.5) ** 2) * (0.20 + 0.55 * np.clip(np.cos(q + 2.25), 0, 1) ** 2)
    dark = 0.60 * smooth(-1.6, 0.1, d)
    alpha = np.clip(white + dark * (1 - white), 0, 1) * (d < 0.4)
    out = still(np.array([0.95, 0.9, 1.0]) * (white / np.maximum(alpha, 1e-4))[..., None], alpha, k)
    px.paste(out, glass(k, HEALTH[2], HEALTH[3], 11), HEALTH[0] * k, HEALTH[1] * k)
    return out


def block_glow(k):
    w, h = BLOCK
    X, Y = grid_of(w + 16, h + 16, k)
    X, Y = X - 8, Y - 8
    return halo(np.minimum(np.hypot(X - CREST[0], Y - CREST[1]) - 40, health_shape(X, Y, 6)), k, 5.5, 0.95)


def xp_fill(k, t):
    X, Y = grid_of(RING, RING, k)
    x, y = X + CREST[0] - RING / 2, Y + CREST[1] - RING / 2
    q, r = np.arctan2(y - CREST[1], x - CREST[0]), np.hypot(x - CREST[0], y - CREST[1])
    f = churn(x, y, 25, 5.5, t)
    v = (r - sum(CHANNEL) / 2) / ((CHANNEL[1] - CHANNEL[0]) / 2)
    value = 0.56 + 0.66 * (f - 0.5) - 0.24 * np.abs(v) ** 2.4
    rng = np.random.default_rng(6)
    for _ in range(22):
        a, phase = rng.uniform(0, 2 * np.pi), rng.random()
        life = max(0.0, np.sin(2 * np.pi * (t + phase))) ** 3
        value = value + life * 0.9 * np.exp(-(np.hypot(x - CREST[0] - 34.2 * np.cos(a), y - CREST[1] - 34.2 * np.sin(a)) / 0.6) ** 2)
    return still(ramp(SOUL, np.clip(value, 0, 1)), (channel(x, y, 0.8) < 0).astype(float), k)


def eyes(k, name):
    """The light in the eyes of the head, which burns while the weapon's own attack is ready."""
    w, h = BLOCK
    X, Y = grid_of(w, h, k)
    stops = KINDS[dict(zip(CLASSES, KINDS))[name]]
    core, aura = np.zeros(X.shape), np.zeros(X.shape)
    for x, y, a, b in json.loads((FORGED / "eyes.json").read_text())[name]:
        d = np.hypot((X - x) / max(a, 1.3), (Y - y) / max(b, 1.0))
        core = np.maximum(core, smooth(1.0, 0.35, d))
        aura = np.maximum(aura, np.exp(-np.maximum(d - 0.5, 0) / 0.62) * 0.72)
    alpha = np.clip(core + aura, 0, 1) * (aura > 0.04)
    return still(ramp(stops, np.clip(0.48 + 0.36 * core, 0, 1)) * (1 + 0.3 * core[..., None]), alpha, k)


def ward(k):
    """Ice in the glass, over the health that a shield protects."""
    w, h = HEALTH[2:]
    X, Y, _ = cells(w, h, k)
    crack = np.full(X.shape, 9.0)
    rng = np.random.default_rng(14)
    for i in range(26):
        x, y, a = rng.uniform(0, w), rng.choice([0.0, h]), rng.uniform(0.5, 2.6)
        y1 = y + np.sin(a) * rng.uniform(5, 13) * (1 if y == 0 else -1)
        crack = np.minimum(crack, px.segment(X, Y, (x, y), (x + np.cos(a) * 11, y1), 0.3, 0.05))
    frost = px.noise(X, Y, 15, 3.5, 3)
    rim = smooth(5.5, 0.5, np.minimum(Y, h - Y) + 3.0 * (frost - 0.5))
    line = smooth(0.3, 0.0, crack)
    alpha = np.clip(0.20 + 0.55 * rim + 0.5 * line, 0, 0.92)
    return still(np.array([0.34, 0.66, 0.86]) * (0.45 + 0.7 * frost + 0.9 * line + 0.5 * rim)[..., None], alpha, k)


def bleed(k):
    """What runs out of the vessel over its frame when little is left. As large as the block."""
    w, h = BLOCK
    X, Y = grid_of(w, h, k)
    p = Piece(w, h, k, 33)
    rng = np.random.default_rng(12)
    d = np.full(X.shape, 9.0)
    for i in range(15):
        x = HEALTH[0] + 4 + i * 12.6 + rng.uniform(-4, 4)
        y0, long, r = HEALTH[1] + HEALTH[3] - 1, rng.uniform(5, 24) * (1.25 - 0.5 * i / 15), rng.uniform(0.8, 1.5)
        bend = 0.5 * np.sin(Y * 0.35 + i)
        line = np.maximum(np.abs(X - x - bend) - r * (0.62 + 0.5 * np.clip((y0 + 3 - Y) / 3, 0, 1)), np.maximum(y0 - Y, Y - y0 - long))
        d = np.minimum(d, np.minimum(line, np.hypot(X - x - bend, (Y - y0 - long) * 0.8) - r * 1.25))
    d = np.minimum(d, np.abs(Y - HEALTH[1] - HEALTH[3] - 1.2 - 0.7 * np.sin(X * 0.5)) - 1.5 + 9 * (px.box(X, Y, HEALTH[0], 0, HEALTH[0] + HEALTH[2] - 4, h) > 0))
    p.add(d, "wax", 1, 1.3, tint=(150, 12, 18))
    return p.render()


def burst(k):
    """Rays behind the head when a level is won. White, for tinting. 120 by 120."""
    n = 120
    X, Y = grid_of(n, n, k)
    r, q = np.hypot(X - n / 2, Y - n / 2), np.arctan2(Y - n / 2, X - n / 2)
    rays = np.clip(np.cos(q * 12) * 0.5 + 0.5 + 0.35 * np.cos(q * 7 + 1), 0, 1.3) ** 2.5
    alpha = np.clip(rays * np.exp(-((r - 38) / 11.0)) * smooth(34, 39, r), 0, 1) * smooth(n / 2, n / 2 - 10, r)
    alpha = np.maximum(alpha, 0.75 * np.exp(-((r - 40) / 2.6) ** 2))
    return still(np.full((*X.shape, 3), 3.0), alpha, k)


def drop(k, i):
    """Blood that flies out of the vessel. 8 by 8."""
    n = 8
    p = Piece(n, n, k, 41 + i)
    rng = np.random.default_rng(60 + i)
    a, r = rng.uniform(0, np.pi), (2.9, 2.2, 1.6, 2.5, 1.8)[i]
    u, v = (p.X - 4) * np.cos(a) + (p.Y - 4) * np.sin(a), -(p.X - 4) * np.sin(a) + (p.Y - 4) * np.cos(a)
    p.add(np.hypot(u * 0.72, v * (1.15 + 0.12 * u)) - r, "wax", 0, r, tint=(190, 16, 20))
    return p.render()


# --- the stone of the attack ----------------------------------------------------------------------------------------

def stone(k, kind=None):
    """A cut stone, 16 by 16. Without a resource it is ash."""
    n = 16
    X, Y = grid_of(n, n, k)
    x, y = X - n / 2, Y - n / 2
    r, q = np.hypot(x, y), np.arctan2(y, x)
    edge = STONE_RADIUS * (0.985 + 0.02 * np.cos(q * 8))
    # Facets: eight sides and a table.
    side = np.floor((q + np.pi / 8) / (np.pi / 4)) * np.pi / 4
    table = r * np.cos(q - side) < 3.1
    light_ = np.where(table, 0.66, 0.50 - 0.30 * np.cos(side - np.arctan2(0.68, 0.5)))
    seam = np.exp(-((r * np.cos(q - side) - 3.1) / 0.22) ** 2) * 0.16
    spark = np.exp(-(np.hypot(x + 2.2, y + 2.6) / 0.85) ** 2) * 0.8
    if kind is None:
        line = np.minimum(px.polyline(x, y, [(-3.4, -5.6), (-1.4, -1.6), (-2.0, 1.0), (1.2, 5.9)], 0.34, 0.2), px.polyline(x, y, [(-1.4, -1.6), (2.0, -0.6), (5.8, -2.2)], 0.28, 0.1))
        grey = (0.10 * light_ + 0.02 + 0.4 * seam * 0.1 + 0.05 * spark)[..., None] * np.array([1.0, 0.92, 0.98])
        return still(grey * (1 - 0.9 * smooth(0.15, -0.15, line))[..., None], (r < edge).astype(float), k)
    inner = px.noise(X, Y, 71, 3.4, 3)
    value = 0.26 + 0.52 * light_ + 0.30 * (inner - 0.5) + seam + spark
    return still(ramp(KINDS[kind], np.clip(value, 0, 1)) * 1.15, (r < edge).astype(float), k)


def stone_glow(k):
    """Around the burning stone. White, for tinting. 40 by 40."""
    n = 40
    X, Y = grid_of(n, n, k)
    r = np.hypot(X - n / 2, Y - n / 2)
    return still(np.full((*X.shape, 3), 3.0), np.clip(0.9 * np.exp(-np.maximum(r - 7.5, 0) / 3.4), 0, 1) * smooth(20, 15, r), k)


def stone_flare(k):
    """The moment when it is ready again. White, for tinting. 64 by 40."""
    w, h = 64, 40
    X, Y = grid_of(w, h, k)
    dx, dy = np.abs(X - w / 2), np.abs(Y - h / 2)
    star = np.exp(-dy / 0.8 - dx / 9.0) + np.exp(-dx / 0.8 - dy / 5.5) + 0.8 * np.exp(-(np.hypot(dx, dy) / 6) ** 2)
    return still(np.full((*X.shape, 3), 3.0), np.clip(star, 0, 1) * smooth(32, 24, dx) * smooth(20, 15, dy), k)


def price_mark(k, short):
    """Two thorns that show how much of the resource the attack takes. 9 by 20, the cell of the resource begins at y 3."""
    w, h = 9, 20
    p = Piece(w, h, k, 47)
    X, Y, c = p.X, p.Y, w / 2
    for s, y in ((1, 0.6), (-1, h - 0.6)):
        p.add(px.polygon(X, Y, [(c - 3.3, y), (c + 3.3, y), (c + 0.5, y + s * 7.4), (c - 0.5, y + s * 7.4)]), "bone" if not short else "iron", 1, 1.5, tint=(255, 236, 200) if not short else (255, 120, 100))
    if short:
        p.light(smooth(0.5, 0, np.abs(X - c) - 0.5) * (p.alpha > 0) * 0.5, np.array([1.0, 0.10, 0.04]))
    return p.render()


# --- flasks ---------------------------------------------------------------------------------------------------------

FILLS = {"Health": BLOOD, "Mana": MANA, "Fury": HEAT, "Resolve": HOLY, "Energy": SPARK}


def flask_shape(X, Y):
    x, y, r = FLASK_BELLY
    return np.minimum(np.hypot(X - x, Y - y) - r, px.box(X, Y, x - 3.0, 11, x + 3.0, y, 1) - 0.4)


def flask_back(k):
    X, Y = grid_of(*FLASK, k)
    d = flask_shape(X, Y)
    rgb = np.array([0.020, 0.018, 0.030]) + np.array([0.06, 0.07, 0.10]) * (smooth(-2.4, 0, d) * 0.5)[..., None]
    return still(rgb, (d < 0) * 0.93, k)


def flask_fill(k, stops, t, seed):
    """Cut from below by the game: the belly lies between y 14 and 33."""
    w, h = FLASK
    X, Y = grid_of(w, h, k)
    x, y, r = FLASK_BELLY
    d, far = flask_shape(X, Y) + 1.1, np.hypot(X - x, Y - y) / r
    f = churn(X, Y, seed, 5.0, t)
    value = 0.50 + 0.62 * (f - 0.5) - 0.34 * far ** 3 + 0.16 * smooth(0.2, 0.9, (X - x + Y - y) / r) * (far < 0.86)
    rng = np.random.default_rng(seed)
    for i in range(5):
        up = (t + rng.random()) % 1.0
        b = np.hypot(X - x - rng.uniform(-5, 5), Y - (y + 8 - 15 * up)) - rng.uniform(0.5, 1.0)
        value = value + np.sin(np.pi * up) * 0.3 * np.exp(-(b / 0.25) ** 2)
    return still(ramp(stops, np.clip(value, 0, 1)), (d < 0).astype(float), k)


def flask_front(k, empty=False):
    X, Y = grid_of(*FLASK, k)
    x, y, r = FLASK_BELLY
    d, far = flask_shape(X, Y), np.hypot(X - x, Y - y) / r
    shine = np.exp(-(((X - x + 3.6) * 0.72 + (Y - y + 3.9) * 0.70) / 1.15) ** 2 - (((X - x + 3.6) * 0.70 - (Y - y + 3.9) * 0.72) / 2.7) ** 2) * (0.25 if empty else 0.85)
    low = np.exp(-((far - 0.84) / 0.06) ** 2) * smooth(0.5, 1.2, (X - x + Y - y) / r) * (0.14 if empty else 0.5)
    dark = 0.55 * smooth(-1.6, 0, d)
    white = np.clip(shine + low, 0, 1)
    alpha = np.clip(white + dark * (1 - white), 0, 1) * (d < 0)
    out = still(np.array([1.0, 0.97, 0.94]) * (white / np.maximum(alpha, 1e-4))[..., None], alpha, k)
    if empty:
        line = np.minimum(px.polyline(X, Y, [(x - 6, y - 6), (x - 2, y - 2), (x - 3, y + 2), (x + 1, y + 8)], 0.26, 0.14), px.polyline(X, Y, [(x - 2, y - 2), (x + 3, y - 3), (x + 7, y)], 0.22, 0.1))
        px.paste(out, still(np.full((*X.shape, 3), 0.20), smooth(0.2, -0.1, line) * 0.7, k), 0, 0)
    return px.paste(out, sculpted(k, "Flask", empty), 0, 0)


# --- the four resources. All pictures are PART in size ----------------------------------------------------------------

def part(k, seed):
    p = Piece(PART[2], PART[3], k, seed)
    p.X, p.Y = p.X + PART[0], p.Y + PART[1]
    return p


def part_grid(k):
    X, Y = grid_of(PART[2], PART[3], k)
    return X + PART[0], Y + PART[1]


def tube(X, Y, grow=0.0):
    """Mana runs in a long phial with round ends."""
    x, y, w, h = RESOURCE
    return px.box(X, Y, x - 5 - grow, y - grow, x + w + 3 + grow, y + h + grow, h / 2)


def mana_back(k):
    X, Y = part_grid(k)
    v = (Y - RESOURCE[1]) / RESOURCE[3]
    film = px.noise(X * 0.5, Y, 8, 5, 3)
    rgb = (np.array([0.006, 0.010, 0.040]) + np.array([0.012, 0.030, 0.13]) * v[..., None]) * (0.5 + film)[..., None]
    return still(rgb, (tube(X, Y) < 0) * 0.96, k)


def mana_fill(k, t):
    """Only the cell: cut by the shape of the phial."""
    x, y, w, h = RESOURCE
    tall = h + 4
    out = liquid(k, w, tall, MANA, t, 31, 1.4, 5, 0.03, 16)
    X, Y = grid_of(w, tall, k)
    cover = finish(np.ones((*X.shape, 3)), (tube(X + x, Y + y - 2) < 0).astype(float), k)[..., 3]
    out[..., 3] = np.uint8(out[..., 3].astype(int) * cover // 255)
    return out


def blade_shape(X, Y):
    x, y, w, h = RESOURCE
    mid, end = y + h / 2, x + w
    half = (h / 2 - 0.3) * (1 - smooth(end - 20, end + 1.0, X) ** 1.25) + 0.0
    nicks = 0.0
    for at, side, deep, wide in ((24, -1, 1.5, 1.5), (49, 1, 1.9, 1.9), (63, -1, 1.1, 1.2), (82, -1, 2.0, 1.7), (95, 1, 1.3, 1.3), (36, 1, 0.9, 1.1)):
        nicks = nicks + deep * np.exp(-((X - x - at) / wide) ** 2) * (np.sign(Y - mid) == side)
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


def part_glow(k, name):
    X, Y = part_grid(k)
    x, y, w, h = RESOURCE
    bow = np.maximum(np.abs(Y - y - h / 2) - h / 2 + 2.4 + 1.9 * np.abs(np.clip((X - x) / w, 0, 1) - 0.5) * 2, px.box(X, Y, x - 4, 0, x + w + 4, 99))
    return halo({"mana": tube(X, Y, 2), "fury": blade_shape(X, Y), "energy": bow}.get(name, px.box(X, Y, x - 4, y - 2, x + w + 4, y + h + 2, 3)), k, 4.5, 0.9)


# --- stamina, blood that is carried, and what wears down ------------------------------------------------------------

def stamina_back(k):
    rgb, a = pit(STAMINA[2], STAMINA[3], k, (0.004, 0.010, 0.006), (0.014, 0.040, 0.020), 61)
    return still(rgb, a * 0.96, k)


def stamina_frame(k):
    """A slim channel of black iron, pointed like a thorn at its free end. The hollow begins at x 8 and y 4."""
    w, h = STAMINA[2], STAMINA[3]
    p = Piece(w + 26, h + 8, k, 63)
    X, Y = p.X, p.Y
    mid, far = 4 + h / 2, w + 8
    p.add(px.polygon(X, Y, [(1, 1.4), (far + 1, 1.4), (far + 6, 2.6), (far + 16, mid), (far + 6, h + 5.4), (far + 1, h + 6.6), (1, h + 6.6)]), "iron", 0, 1.5)
    p.hole(px.box(X, Y, 8, 4, far, 4 + h, 1.2))
    for x in (4.4, far + 4.2):
        p.add(np.abs(X - x) * 1.15 + np.abs(Y - mid) - 3.0, "gold", 1.3, 1.1)
    for x in (w * 0.25 + 8, w * 0.5 + 8, w * 0.75 + 8):
        p.add(np.maximum(np.abs(X - x) - 0.5, np.maximum(1.2 - Y, Y - 4.0)), "gold", 1.2, 0.4)
    return p.render()


def blood_drop(k):
    """What the dead leave. It hangs heavy and has a light in it."""
    w, h = DROP
    X, Y = grid_of(w, h, k)
    d = np.minimum(np.hypot(X - 8, (Y - 12.6) * 0.96) - 5.5, px.polygon(X, Y, px.curve([(8, 1), (8.2, 6), (13.3, 8.6), (13.2, 13)], 12) + px.curve([(2.8, 13), (2.7, 8.6), (7.8, 6), (8, 1)], 12)))
    light = np.exp(-(((X - 5.9) / 1.3) ** 2 + ((Y - 11.2) / 2.3) ** 2)) * 0.62 + np.exp(-(((X - 9.8) / 2.6) ** 2 + ((Y - 15.6) / 1.4) ** 2)) * 0.22
    value = 0.50 - 0.10 * (X - 8) / 5 - 0.05 * (Y - 10) / 8 + light - 0.26 * smooth(-1.6, 0, d)
    return ring(still(ramp(BLOOD, np.clip(value, 0, 1)), smooth(0.12, -0.12, d), k), k)


def thread(k, w, h):
    """A thin line of light, white for tinting: the balance of an enemy that wears down."""
    X, Y = grid_of(w, h, k)
    v = (Y - h / 2) / (h / 2)
    return still(np.ones((*X.shape, 3)) * (0.55 + 0.45 * np.exp(-(v / 0.5) ** 2))[..., None], smooth(1.02, 0.7, np.abs(v)) * np.ones(X.shape), k)


def thread_back(k, w, h):
    X, Y = grid_of(w, h, k)
    d = px.box(X, Y, 0.4, 0.4, w - 0.4, h - 0.4, 0.8)
    return still(np.full((*X.shape, 3), 0.006), smooth(0.3, -0.3, d) * 0.86, k)


# --- bosses and enemies ---------------------------------------------------------------------------------------------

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


def boss_back(k):
    rgb, a = pit(BOSS_LONG, BOSS_HIGH + 4, k, (0.014, 0.004, 0.008), (0.070, 0.010, 0.018), 9)
    return still(rgb, a, k)


# --- the oath -------------------------------------------------------------------------------------------------------

def oath_cracks(k):
    """Glowing cracks over the wax while it is in danger. 30 by 30."""
    n = 30
    X, Y = grid_of(n, n, k)
    rng = np.random.default_rng(5)
    d = np.full(X.shape, 9.0)
    for i in range(6):
        a, points = 2 * np.pi * (i + rng.uniform(0.2, 0.8)) / 6, []
        for r in np.linspace(13.0, 2.5, 6):
            points.append((n / 2 + r * np.cos(a), n / 2 + r * np.sin(a)))
            a += rng.uniform(-0.28, 0.28)
        d = np.minimum(d, px.polyline(X, Y, points, 0.55, 0.12))
    core, aura = smooth(0.25, -0.2, d), np.exp(-(np.maximum(d, 0) / 1.0) ** 2) * 0.55
    return still(ramp(HEAT, np.clip(0.32 + 0.6 * core, 0, 1)), np.clip(core + aura, 0, 1), k)


def ember(k, hot):
    """One step of fervour in its cup: the light, which takes the colour of the oath, and the white heart. 16 by 16."""
    n = 16
    X, Y = grid_of(n, n, k)
    r = np.hypot(X - n / 2, Y - n / 2)
    if hot:
        return still(np.full((*X.shape, 3), 3.0), np.exp(-(r / 1.25) ** 2) * 0.95, k)
    value = 0.55 + 0.45 * np.exp(-(r / 1.9) ** 2)
    return still(np.ones((*X.shape, 3)) * value[..., None] * 1.5, np.clip(smooth(3.1, 2.5, r) + np.exp(-(r / 3.9) ** 2) * 0.55, 0, 1) * smooth(8, 6, r), k)


def oath_glow(k):
    """Around the setting. White, for tinting. 52 by 52."""
    n = 52
    X, Y = grid_of(n, n, k)
    r = np.hypot(X - n / 2, Y - n / 2)
    return still(np.full((*X.shape, 3), 3.0), np.clip(0.9 * np.exp(-np.maximum(r - 13, 0) / 4.2), 0, 1) * smooth(26, 20, r), k)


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
    R = np.hypot(X, Y)
    ring = lambda r, t: np.abs(R - r) - t
    if name == "HoldGround":     # somebody in a circle
        return np.minimum.reduce([ring(0.78, 0.10), np.hypot(X, Y + 0.28) - 0.18, px.polygon(X, Y, [(-0.14, -0.06), (0.14, -0.06), (0.34, 0.46), (-0.34, 0.46)])])
    if name == "Answer":         # two blades that meet
        return np.minimum.reduce([px.segment(X, Y, (-0.72, -0.72), (0.6, 0.6), 0.10, 0.14), px.segment(X, Y, (0.72, -0.72), (-0.6, 0.6), 0.10, 0.14),
                                  px.segment(X, Y, (0.18, 0.72), (0.72, 0.18), 0.09), px.segment(X, Y, (-0.18, 0.72), (-0.72, 0.18), 0.09)])
    if name in ("FaceThem", "TheirBacks"):  # an eye, and one that is shut
        lids = np.maximum(np.hypot(X, Y - 0.62) - 1.02, np.hypot(X, Y + 0.62) - 1.02)
        if name == "FaceThem":
            return np.minimum(np.abs(lids + 0.10) - 0.10, R - 0.26)
        lashes = [px.segment(X, Y, (0.36 * i, 0.30 - 0.06 * abs(i)), (0.52 * i, 0.74 - 0.14 * abs(i)), 0.09, 0.05) for i in (-1.4, -0.5, 0.5, 1.4)]
        return np.minimum.reduce([np.maximum(np.abs(lids + 0.10) - 0.11, -Y - 0.06), *lashes])
    if name == "NoLinger":       # a wing
        return np.minimum.reduce([px.segment(X, Y, (-0.62, 0.62), (0.80 - 0.10 * i, -0.66 + 0.36 * i), 0.15, 0.05) for i in range(4)])
    if name == "NeverStill":     # a wind that turns back on itself
        swirl = np.maximum(ring(0.50, 0.11), np.minimum(-X - 0.0, -Y - 0.1))
        return np.minimum.reduce([swirl, box(-0.86, 0.38, 0.06, 0.60), box(-0.62, 0.72, 0.30, 0.90), px.polygon(X, Y, [(-0.86, -0.12), (-0.14, -0.12), (-0.50, 0.28)])])
    if name == "KeepDistance":   # a hand held out
        fingers = [px.segment(X, Y, (-0.36 + 0.24 * i, 0.1), (-0.50 + 0.33 * i, (-0.62, -0.84, -0.82, -0.58)[i]), 0.115) for i in range(4)]
        return np.minimum.reduce([box(-0.48, -0.06, 0.48, 0.66, 0.2), px.segment(X, Y, (-0.36, 0.42), (-0.84, 0.02), 0.12), *fingers])
    if name == "KeepMana":       # a well with something left in it
        return np.minimum.reduce([box(-0.72, 0.02, 0.72, 0.80, 0.08), box(-0.86, -0.16, 0.86, 0.06), np.hypot(X, Y + 0.44) - 0.20, px.polygon(X, Y, [(0, -0.96), (0.17, -0.52), (-0.17, -0.52)])])
    if name == "NoSilence":      # a mouth wide open
        mouth = np.hypot(X / 1.15, Y) - 0.62
        teeth = np.minimum.reduce([px.polygon(X, Y, [(x - 0.13, -0.62), (x + 0.13, -0.62), (x, -0.18)]) for x in (-0.28, 0.0, 0.28)])
        return np.minimum(np.abs(mouth) - 0.13, np.maximum(teeth, mouth))
    if name == "NoWaste":        # a spark that hits the middle
        star = np.minimum.reduce([px.polygon(X, Y, [(0.9 * np.cos(a), 0.9 * np.sin(a)), (0.20 * np.cos(a + 0.8), 0.20 * np.sin(a + 0.8)), (0.20 * np.cos(a - 0.8), 0.20 * np.sin(a - 0.8))]) for a in np.arange(4) * np.pi / 2])
        return np.minimum.reduce([star, R - 0.24, np.maximum(ring(0.58, 0.07), 0.16 - np.minimum(np.abs(X), np.abs(Y)))])
    if name == "TallestFirst":   # a tower that burns
        return np.minimum.reduce([box(-0.34, -0.16, 0.34, 0.84), box(-0.50, -0.30, 0.50, -0.06), px.polygon(X, Y, [(-0.34, -0.36), (-0.24, -0.66), (-0.08, -0.52), (0.02, -0.98), (0.20, -0.60), (0.32, -0.74), (0.36, -0.36)])])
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


# --- what words stand on --------------------------------------------------------------------------------------------

def scroll(k):
    """A strip of old hide with burnt edges, which the game unrolls from above."""
    w, h = SCROLL
    p = Piece(w, h, k, 201)
    X, Y = p.X, p.Y
    rag = 4.2 * (px.noise(X * 0.6, Y, 202, 6, 4) - 0.42) + 1.2 * (px.noise(X, Y, 206, 1.8, 2) - 0.5)
    d = px.box(X, Y, 7, -9, w - 7, h + 9) + rag
    p.add(d, "leather", 0, 0.9, tint=(222, 168, 128))
    p.height += 2.6 * (px.noise(X, Y * 0.3, 203, 22, 2) - 0.5) + 0.7 * (px.noise(X * 0.3, Y, 207, 5, 3) - 0.5)
    edge = np.exp(-np.maximum(-d, 0) / 4.0)
    blot = smooth(0.50, 0.72, px.noise(X, Y, 208, 15, 3))
    p.tint *= ((1 - 0.86 * edge) * (1 - 0.35 * blot))[..., None] * 0.62
    for x, y, r in ((w - 24, 9, 1.0), (w - 30, 15, 0.5), (w - 17, 20, 0.4)):
        p.blood(np.exp(-(((X - x) / (9 * r)) ** 2 + ((Y - y) / (7 * r)) ** 2)) * 0.62)
    return p.render()


def scroll_rod(k):
    """What the hide is rolled around: it hangs at the lower end and goes down with it. SCROLL wide, 9 high."""
    w, h = SCROLL[0], 9
    p = Piece(w, h, k, 205)
    X, Y = p.X, p.Y
    p.add(px.box(X, Y, 5, 1.6, w - 5, h - 1.6, 2.4), "leather", 0, 3.0, tint=(140, 104, 104))
    for x in (4.5, w - 4.5):
        p.add(px.box(X, Y, x - 3.4, 0.6, x + 3.4, h - 0.6, 2.4), "bronze", 1.2, 2.6)
    return p.render()


def smear(k):
    """A stroke of soot behind letters, 400 by 26. The game takes as much of both ends as it needs."""
    w, h = 400, 26
    X, Y = grid_of(w, h, k)
    u, v = np.minimum(X, w - X), (Y - h / 2) / (h / 2)
    hair = px.noise(X * 0.10, Y, 211, 1.5, 3)
    edge = np.abs(v) + 0.5 * (hair - 0.5) + 0.25 * (px.noise(X, Y, 212, 9, 2) - 0.5)
    alpha = 0.66 * smooth(0.98, 0.55, edge) * smooth(0, 46, u - 26 * (hair - 0.3))
    return still(np.full((*X.shape, 3), 0.0045), alpha, k)


def strap(k):
    """Behind a pickup: leather that ends in an iron tongue at the right, 220 by 20. Its left end is torn off where the game cuts it."""
    w, h = 220, 20
    p = Piece(w, h, k, 215)
    X, Y = p.X, p.Y
    p.add(px.box(X, Y, -4, 1.4 , w - 9, h - 1.4, 1.5) + 0.8 * (px.noise(X, Y, 216, 4, 2) - 0.5), "leather", 0, 1.4, tint=(104, 74, 66))
    for s in (3.5, h - 3.5):
        p.carve(np.maximum(np.abs(Y - s) - 0.35, np.abs(((X / 5) % 1) - 0.5) * 5 - 1.5), 0.6, 0.3)
    p.tint *= 0.62
    d = px.polygon(X, Y, [(w - 14, 0.8), (w - 5, 0.8), (w - 0.8, h / 2), (w - 5, h - 0.8), (w - 14, h - 0.8), (w - 11.5, h / 2)])
    p.add(d, "iron", 1.0, 1.8)
    p.add(np.hypot(X - w + 6.4, Y - h / 2) - 3.4, "bronze", 2.0, 1.0)
    p.hole(np.hypot(X - w + 6.4, Y - h / 2) - 2.5)
    return p.render()


def strap_stone(k):
    """The colour of what was found. White, for tinting. 8 by 8."""
    X, Y = grid_of(8, 8, k)
    r = np.hypot(X - 4, Y - 4)
    value = 0.45 + 0.9 * np.exp(-(np.hypot(X - 3.1, Y - 2.9) / 1.3) ** 2)
    return still(np.ones((*X.shape, 3)) * value[..., None], smooth(3.0, 2.6, r), k)


def splat(k):
    """Under a critical number, 60 by 30."""
    w, h = 60, 30
    X, Y = grid_of(w, h, k)
    rng = np.random.default_rng(8)
    d = np.hypot((X - 29) / 2.1, Y - 15) - 6.2 - 3.2 * (px.noise(X, Y, 221, 5, 2) - 0.5)
    for _ in range(13):
        a, far = rng.uniform(0, 2 * np.pi), rng.uniform(8, 14)
        x, y = 30 + 1.9 * far * np.cos(a), 15 + 0.95 * far * np.sin(a)
        d = np.minimum(d, np.minimum(np.hypot(X - x, Y - y) - rng.uniform(0.6, 1.7), px.segment(X, Y, (30, 15), (x, y), 1.5, 0.2)))
    value = 0.26 + 0.18 * px.noise(X, Y, 222, 4, 2)
    return still(ramp(BLOOD, value), smooth(0.3, -0.3, d) * 0.85, k)


# --- the night ------------------------------------------------------------------------------------------------------

def moment_glow(k):
    """Behind a bell or a seal. White, for tinting. 320 by 130."""
    w, h = 320, 130
    X, Y = grid_of(w, h, k)
    r = np.hypot((X - w / 2) / 2.3, Y - h / 2)
    smoke = px.noise(X * 0.5, Y, 231, 22, 3) - 0.5
    return still(np.full((*X.shape, 3), 3.0), np.clip(0.95 * np.exp(-(np.maximum(r + 24 * smoke, 0) / 33) ** 2.4), 0, 1) * smooth(w / 2, w / 2 - 40, np.abs(X - w / 2)) * smooth(h / 2, h / 2 - 20, np.abs(Y - h / 2)), k)


def fuse_back(k):
    rgb, a = pit(FUSE[2], FUSE[3], k, (0.010, 0.008, 0.012), (0.040, 0.030, 0.040), 232)
    return still(rgb, a, k)


def fuse(k, t):
    """A cord that burns from within. White, for tinting."""
    w, h = FUSE[2:]
    X, Y, a = cells(w, h, k)
    v = (Y - h / 2) / (h / 2)
    cord = 0.5 + 0.5 * np.sin((X * 0.9 + Y * 1.1) * 1.9)
    heat = churn(X, Y, 233, 7, t, 2)
    value = (0.30 + 0.42 * heat + 0.34 * cord) * (1 - 0.72 * np.abs(v) ** 2.4)
    return still(np.ones((*X.shape, 3)) * value[..., None], a, k)


def fuse_spark(k, t):
    """Where the cord burns. 24 by 24."""
    n = 24
    X, Y = grid_of(n, n, k)
    x, y = X - n / 2, Y - n / 2
    alpha = 1.3 * np.exp(-(np.hypot(x, y) / 2.0) ** 2) + 0.34 * np.exp(-(np.hypot(x, y) / 5) ** 2)
    rng = np.random.default_rng(234)
    for _ in range(9):
        q, phase = rng.uniform(0, 2 * np.pi), rng.random()
        far = 11 * ((t + phase) % 1.0)
        alpha = alpha + (1 - far / 11) * np.exp(-(np.hypot(x - far * np.cos(q), y - far * np.sin(q) - 0.02 * far ** 2) / 0.6) ** 2)
    return still(ramp(HEAT, np.clip(0.62 + 0.38 * alpha, 0, 1)), np.clip(alpha, 0, 1) * smooth(n / 2, n / 2 - 2, np.hypot(x, y)), k)


def pointer(k, way):
    """A sign at the edge of the screen: an iron ring for a stone in the colour of the event, and a thorn that shows where."""
    n = POINTER
    p = Piece(n, n, k, 241)
    q = 2 * np.pi * way / POINTER_WAYS
    x, y = p.X - n / 2, p.Y - n / 2
    u, v = x * np.cos(q) + y * np.sin(q), -x * np.sin(q) + y * np.cos(q)
    p.add(px.polygon(u, np.abs(v), [(4, -1), (4, 9.4), (10.5, 5.4), (18.6, 0), (18.6, -1)]), "iron", 0, 2.6, 0.5)
    p.add(px.polygon(u, np.abs(v), [(11, -1), (11, 2.2), (17, 0), (17, -1)]), "bronze", 2.2, 1.0, 0.5)
    r = np.hypot(x, y)
    p.add(r - 10.6, "iron", 1.0, 2.6)
    p.add(np.abs(r - 7.4) - 1.0, "bronze", 3.0, 1.0)
    for a in (q + 2.2, q - 2.2, q + np.pi):
        rivet(p, n / 2 + 9.3 * np.cos(a), n / 2 + 9.3 * np.sin(a), 1.1, "bronze", 3.4)
    p.hole(r - 6.4)
    return p.render()


def pointer_stone(k):
    """White, for tinting. 16 by 16."""
    n = 16
    X, Y = grid_of(n, n, k)
    x, y = X - n / 2, Y - n / 2
    r = np.hypot(x, y)
    value = 0.34 + 0.5 * np.exp(-(r / 3.4) ** 2) + 0.9 * np.exp(-(np.hypot(x + 2.2, y + 2.4) / 1.0) ** 2) + 0.25 * (px.noise(X, Y, 242, 3, 2) - 0.5)
    return still(np.ones((*X.shape, 3)) * value[..., None], smooth(7.0, 6.6, r), k)


def pip(k, lit):
    """One of those that had to be killed, 11 by 13."""
    w, h = 11, 13
    p = Piece(w, h, k, 245)
    X, Y = (p.X - w / 2) / 4.2, (p.Y - 5.4) / 4.2
    d = np.minimum(np.hypot(X, Y * 1.05) - 1, px.box(X, Y, -0.55, 0.4, 0.55, 1.35, 0.2)) * 4.2
    p.add(d, "bone" if lit else "black", 0, 2.6)
    for s in (-1, 1):
        hole = np.hypot((X - s * 0.42) / 0.30, (Y - 0.18) / 0.30) - 1
        p.tint[hole < 0] = 0.03
    return p.render()


def watch_flame(k, t, calm):
    """The fire in the basket, as large as its picture. calm: only what is left of it, for a rest."""
    w, h = BRAZIER
    X, Y = grid_of(w, h, k)
    x, up = (X - w / 2) / 13.5, (25 - Y) / (12 if calm else 24)
    sway = 0.30 * (churn(X, Y, 251, 11, t, 2) - 0.5) * np.clip(up, 0, 1)
    body = 1 - np.abs(x + sway) ** 1.7 * (1 + 2.6 * np.clip(up, 0, 2)) - 1.28 * np.clip(up, 0, 2) ** 1.1
    value = body + 0.9 * (churn(X + 6 * sway, Y * 0.55, 252, 5.5, t, 2) - 0.55)
    alpha = smooth(0.0, 0.22, value) * smooth(-0.20, 0.0, up)
    return still(ramp(HEAT, np.clip(0.26 + 0.72 * value, 0, 1)), alpha * 0.95, k)


def lock_crack(k):
    """Where the seal of the castle breaks, over the whole lock."""
    X, Y = grid_of(*LOCK, k)
    c = LOCK[0] / 2
    d = px.polyline(X, Y, [(c - 5, c - 17), (c - 1, c - 8), (c - 5, c - 2), (c + 3, c + 4), (c, c + 10), (c + 5, c + 17)], 0.9, 0.9)
    d = np.minimum(d, px.polyline(X, Y, [(c - 5, c - 2), (c - 11, c + 1), (c - 16, c - 1)], 0.6, 0.15))
    d = np.minimum(d, px.polyline(X, Y, [(c + 3, c + 4), (c + 9, c + 2), (c + 15, c + 7)], 0.6, 0.15))
    return X, Y, d


def lock_seal(k, broken=False):
    """The wax of the castle with its crown, in the middle of a lock."""
    w, h = LOCK
    p = Piece(w, h, k, 261)
    X, Y, c = p.X, p.Y, w / 2
    q = np.arctan2(Y - c, X - c)
    r = np.hypot(X - c, Y - c)
    sign = emblem((X - c) / 8.6, (Y - c) / 8.6, "StrongestFirst") * 8.6
    p.add(r - 15.0 - 0.8 * np.sin(q * 5 + 1) - 0.5 * np.sin(q * 3), "wax", 0, 4.0)
    p.carve(r - 11.6, 1.5, 0.9)
    p.raise_(sign, 1.9, 1.0)
    on = smooth(0.25, -0.25, sign)[..., None]
    red = np.array([0.60, 0.030, 0.035]) if not broken else np.array([0.11, 0.050, 0.055])
    p.tint = (red * (1 - on) + (red * 1.3 + (0.20 if not broken else 0.05)) * on) * 1.5
    if broken:
        d = lock_crack(k)[2]
        p.hole(d)
        # A piece of it is gone.
        p.hole(np.hypot(X - c - 11, Y - c + 9) - 6.5)
    return p.render()


def lock_light(k):
    """The crack before it opens."""
    d = lock_crack(k)[2]
    core, aura = smooth(0.3, -0.3, d), np.exp(-(np.maximum(d, 0) / 1.6) ** 2) * 0.6
    return still(ramp(HEAT, np.clip(0.34 + 0.6 * core, 0, 1)), np.clip(core + aura, 0, 1), k)


def lock_glow(k):
    """White, for tinting. 90 by 90."""
    n = 90
    X, Y = grid_of(n, n, k)
    r = np.hypot(X - n / 2, Y - n / 2)
    return still(np.full((*X.shape, 3), 3.0), np.clip(0.85 * np.exp(-np.maximum(r - 19, 0) / 6.5), 0, 1) * smooth(n / 2, n / 2 - 12, r), k)


def wax_shard(k, i):
    n = 14
    p = Piece(n, n, k, 265 + i)
    rng = np.random.default_rng(270 + i)
    points = [(7 + rng.uniform(3, 6) * np.cos(a), 7 + rng.uniform(3, 6) * np.sin(a)) for a in np.sort(rng.uniform(0, 2 * np.pi, 3)) + np.array([0, 0.5, 1.0])]
    p.add(px.polygon(p.X, p.Y, points), "wax", 0, 1.8, tint=(214, 50, 52))
    return p.render()


def oaths():
    rows = json.loads((REPO / "Content/Data/Oaths.json").read_text(encoding="utf-8-sig"))
    return {r["Id"]: [r["Color"][c] for c in "RGB"] for r in rows}


def jobs():
    """Name of each sprite, and what paints it. Every painter takes the scale first."""
    x, y, w, h = HEALTH
    rx, ry, rw, rh = RESOURCE
    half = BOSS_CAP + 8
    out = {"block_back": (block_back,), "block_glass": (block_glass,), "block_glow": (block_glow,), "health_cracks": (cracks, w, h, 7), "ward": (ward,), "bleed": (bleed,), "burst": (burst,),
           "mana_back": (mana_back,), "mana_glass": (glass, rw, rh, 17, (0.75, 0.88, 1.0)), "fury_back": (blade,), "resolve_back": (resolve_back,), "energy_back": (energy_back,),
           "price_mark": (price_mark, False), "price_short": (price_mark, True), "stone_dead": (stone,), "stone_glow": (stone_glow,), "stone_flare": (stone_flare,),
           "flask_back": (flask_back,), "flask_front": (flask_front,), "flask_empty": (flask_front, True),
           "stamina_back": (stamina_back,), "stamina_frame": (stamina_frame,), "blood_drop": (blood_drop,),
           "posture_back": (thread_back, 68, 4), "posture": (thread, 64, 2), "boss_posture_back": (thread_back, BOSS_LONG, 5), "boss_posture": (thread, BOSS_LONG, 3), "smear": (smear,), "strap": (strap,), "strap_stone": (strap_stone,), "splat": (splat,),
           "boss_back": (boss_back,), "boss_rail": (sculpted, "BossRail"), "boss_left": (sculpted, "BossCaps", False, 0, half), "boss_right": (sculpted, "BossCaps", False, half, 2 * half),
           "boss_crest": (sculpted, "BossCrest"), "boss_glass": (glass, BOSS_LONG, BOSS_HIGH, 19)}
    out |= {"clock": (sculpted, "Clock"), "flourish": (sculpted, "Flourish"), "lock": (sculpted, "Lock"), "brazier": (sculpted, "Brazier"), "moment_glow": (moment_glow,), "fuse_back": (fuse_back,),
            "pointer_stone": (pointer_stone,), "pip_on": (pip, True), "pip_off": (pip, False), "lock_seal": (lock_seal,), "lock_broken": (lock_seal, True), "lock_light": (lock_light,), "lock_glow": (lock_glow,),
            "bell_cold": (sculpted, "Bell", True, 2 * BELL[0], 3 * BELL[0])}
    for i in range(len(BELL_SWINGS)):
        out[f"bell_{i}"] = (sculpted, "Bell", False, i * BELL[0], (i + 1) * BELL[0])
    for i in range(POINTER_WAYS):
        out[f"pointer_{i}"] = (pointer, i)
    for name in CLASSES:
        out[f"frame_{name}"], out[f"eyes_{name}"] = (sculpted, name), (eyes, name)
    for name in KINDS:
        out[f"{name}_glow"], out[f"stone_{name}"] = (part_glow, name), (stone, name)
    for i in range(6):
        out[f"plate_{i}"] = (plate, i)
    for name in FOES:
        fw, fh = FOES[name]
        out[f"{name}_frame"], out[f"{name}_back"] = (foe_frame, name), (foe_back, name)
        out[f"{name}_fill"], out[f"{name}_trail"] = (liquid, fw, fh, BLOOD, 0.2, 5, 1, 0, 0.14), (liquid, fw, fh, TRAIL, 0.2, 6, 1, 0, 0.1)
    for i in range(5):
        out[f"drop_{i}"], out[f"wax_{i}"] = (drop, i), (wax_shard, i)
    for f in range(FRAMES):
        t = f / FRAMES
        out[f"health_fill_{f}"] = (liquid, w, h, BLOOD, t, 21, 1.0, 9)
        out[f"health_front_{f}"] = (lip, h, BLOOD, t, 1)
        out[f"stamina_fill_{f}"] = (liquid, STAMINA[2], STAMINA[3], LIFE, t, 41, 1.0, 5, 0.10)
        out[f"xp_fill_{f}"] = (xp_fill, t)
        out[f"mana_fill_{f}"] = (mana_fill, t)
        out[f"mana_front_{f}"] = (lip, rh, MANA, t, 2)
        out[f"fury_ember_{f}"], out[f"fury_hot_{f}"] = (fury_fill, t, 0.12), (fury_fill, t, 1.0)
        out[f"fury_front_{f}"], out[f"fury_flame_{f}"] = (fury_front, t), (fury_flame, t)
        out[f"energy_fill_{f}"], out[f"energy_snap_{f}"] = (energy_fill, t, 0.55), (energy_fill, t, 2.6)
        out[f"energy_front_{f}"] = (energy_front, t)
        out[f"flame_{f}"], out[f"embers_{f}"] = (watch_flame, t, False), (watch_flame, t, True)
    for f in range(4):
        t = f / 4
        out[f"boss_fill_{f}"] = (liquid, BOSS_LONG, BOSS_HIGH, BLOOD, t, 27, 1.0, 10)
        out[f"boss_front_{f}"] = (lip, BOSS_HIGH, BLOOD, t, 4)
        out[f"fuse_{f}"], out[f"spark_{f}"] = (fuse, t), (fuse_spark, t)
        out[f"health_trail_{f}"] = (liquid, w, h, TRAIL, t, 23, 1.0, 5, 0.06)
        for i, (name, stops) in enumerate(FILLS.items()):
            out[f"flask_{name}_{f}"] = (flask_fill, stops, t, 51 + i)
    out["boss_trail"] = (liquid, BOSS_LONG, BOSS_HIGH, TRAIL, 0.0, 29, 1.0, 5, 0.06)
    return out


def to_srgb_ints(colour):
    """A colour of the data files, as the game shows it in letters and tints."""
    c = np.clip([colour[i] for i in "RGB"], 0, 1)
    return np.where(c < 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255
