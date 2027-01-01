"""Spell, element, item and status pictures. Every painter works in units of 32 and can be resolved at any size."""

import numpy as np

import pixel as px
from pixel import Art, box, circle, curve, ellipse, noise, polygon, polyline, segment

ELEMENTS = ["Arcane", "Fire", "Frost", "Lightning", "Nature", "Void", "Physical"]
SHAPES = ["Projectile", "Nova", "GroundArea", "Chain", "Beam", "Blink", "Shield",
          "Swing", "Slam", "Whirl", "Lunge", "Leap", "Guard", "Shelter", "Mark"]
RAMP = {"Arcane": "arcane", "Fire": "fire", "Frost": "frost", "Lightning": "lightning", "Nature": "nature",
        "Void": "void", "Physical": "steel"}


def soft(d, width):
    """1 on the line, fading to 0 with distance."""
    return np.exp(-np.maximum(d, 0) / width)


def backdrop(a, ramp, cx=16, cy=16, strength=0.24, seed=1, reach=17):
    """Dark painted ground with a glow behind the subject and darker corners."""
    r = np.hypot(a.X - cx, a.Y - cy) / reach
    cloud = noise(a.X, a.Y, seed, 7)
    a.put(np.ones(a.X.shape, bool), ramp, 0.07 + strength * np.clip(1 - r, 0, 1) ** 1.2 + 0.13 * (cloud - 0.5))
    return a


def sparks(a, spots, power=0.75, size=0.7):
    for x, y, k in spots:
        a.add(power * k * np.exp(-((np.abs(a.X - x) + np.abs(a.Y - y)) / (size * (0.6 + k))) ** 2))


def flare(a, x, y, size, power=0.9, diagonal=0.5):
    """Four long points and four short ones."""
    dx, dy = np.abs(a.X - x), np.abs(a.Y - y)
    star = np.exp(-(dy * 1.5 + 0.0) * (1 + dx * 0.25)) * np.clip(1 - dx / size, 0, 1)
    star = np.maximum(star, np.exp(-(dx * 1.5) * (1 + dy * 0.25)) * np.clip(1 - dy / size, 0, 1))
    u, v = np.abs(a.X - x + a.Y - y) * 0.707, np.abs(a.X - x - a.Y + y) * 0.707
    short = size * 0.62
    cross = np.maximum(np.exp(-u * 2.0) * np.clip(1 - v / short, 0, 1), np.exp(-v * 2.0) * np.clip(1 - u / short, 0, 1))
    a.add(power * np.maximum(star, diagonal * cross) + power * 0.8 * np.exp(-((dx ** 2 + dy ** 2) / (size * 0.16) ** 2)))


def comet(a, head, angle, length, radius, seed, power=1.0):
    """A burning head with a torn tail. Angle points from the head along the tail."""
    c, s = np.cos(angle), np.sin(angle)
    u = (a.X - head[0]) * c + (a.Y - head[1]) * s
    v = -(a.X - head[0]) * s + (a.Y - head[1]) * c
    k = np.clip(u / length, 0, 1)
    streaks = noise(u * 0.32, v * 1.25 + 20, seed, 1.6, 3)
    wobble = (noise(u, v * 0 + 5, seed + 3, 5, 2) - 0.5) * 5 * k
    width = radius * (1.12 - 0.72 * k) + 0.4
    across = np.abs(v + wobble) / width
    tail = np.clip(1.15 - across ** 1.4, 0, 1) * (1 - k) ** 0.75 * np.clip(0.35 + 1.25 * streaks, 0, 1.25)
    tail = np.where(u > -radius * 0.4, tail, 0)
    curl = noise(a.X + 3 * k, a.Y, seed + 5, radius * 0.8, 2) - 0.5
    ball = np.clip(0.98 - 0.5 * (np.hypot(u + radius * 0.3, v + radius * 0.15) / radius) ** 1.5 + 0.55 * curl, 0, 1) * (np.hypot(u, v) < radius * 1.08)
    # The ground glows there already, so the head is a little darker than white.
    inside = np.hypot(u, v) < radius * 1.08
    return power * np.where(inside, np.maximum(ball * 0.8, tail * 0.7), tail * 0.95)


def bolt_points(a, b, seed, jag=3.0, steps=7):
    rng = np.random.default_rng(seed)
    a, b = np.array(a, float), np.array(b, float)
    side = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a)
    out = []
    for i in range(steps + 1):
        t = i / steps
        offset = 0 if i in (0, steps) else (1 if i % 2 else -1) * jag * rng.uniform(0.35, 1)
        out.append(tuple(a + (b - a) * t + side * offset))
    return out


def bolt(a, points, width=0.6, glow=1.8, power=0.85):
    d = polyline(a.X, a.Y, points, width, width * 0.35)
    a.add(power * 0.5 * soft(d, glow))
    a.add(power * 0.75 * np.clip(1 - d / 0.35, 0, 1))


def crystal(a, base, tip, width, ramp="frost", seed=0):
    """A shard with a lit side, a shaded side and a bright ridge."""
    bx, by, tx, ty = *base, *tip
    dx, dy = tx - bx, ty - by
    n = np.hypot(dx, dy)
    ox, oy = -dy / n * width, dx / n * width
    waist = 0.62
    wx, wy = bx + dx * waist, by + dy * waist
    left = [(bx - ox * 0.55, by - oy * 0.55), (wx - ox, wy - oy), (tx, ty), (bx, by)]
    right = [(bx + ox * 0.55, by + oy * 0.55), (wx + ox, wy + oy), (tx, ty), (bx, by)]
    whole = [left[0], left[1], (tx, ty), right[1], right[0]]
    a.put(polygon(a.X, a.Y, whole) - 0.75, ramp, 0.06)
    along = np.clip(((a.X - bx) * dx + (a.Y - by) * dy) / (n * n), 0, 1)
    light_left = (-ox * px.LIGHT[0] - oy * px.LIGHT[1]) >= 0
    streak = 0.12 * (noise(a.X * 0.6 + a.Y, a.Y * 0.4, seed, 2.0, 2) - 0.5)
    a.put(polygon(a.X, a.Y, left), ramp, (0.6 if light_left else 0.32) + 0.24 * along + streak)
    a.put(polygon(a.X, a.Y, right), ramp, (0.32 if light_left else 0.6) + 0.24 * along + streak)
    a.put(segment(a.X, a.Y, (bx + dx * 0.15, by + dy * 0.15), tip, 0.22), ramp, 0.95)


# --- the shapes, each in the colours of any element -----------------------------------------------------------

def shape_projectile(a, ramp, seed=11):
    backdrop(a, ramp, 13, 19, 0.3, seed)
    a.add(0.95 * comet(a, (11, 21), -np.pi / 4, 25, 6.0, seed))
    sparks(a, [(6, 9, .7), (24, 22, .8), (20, 27, .5), (4, 15, .4), (27, 14, .5)])


def shape_nova(a, ramp, seed=12):
    backdrop(a, ramp, 16, 16, 0.35, seed, 19)
    r, t = np.hypot(a.X - 16, a.Y - 16), np.arctan2(a.Y - 16, a.X - 16)
    ragged = 10.2 + 1.2 * np.sin(t * 9) + 1.0 * np.sin(t * 5 + 1)
    a.add(0.75 * np.exp(-((r - ragged) / 1.4) ** 2) + 0.35 * np.exp(-((r - ragged + 2.6) / 1.8) ** 2))
    rays = np.clip(np.cos(t * 12 + 0.4), 0, 1) ** 8 * np.clip(1 - np.abs(r - 13) / 4, 0, 1)
    a.add(0.7 * rays)
    flare(a, 16, 16, 9, 0.85)


def shape_area(a, ramp, seed=13):
    backdrop(a, ramp, 16, 22, 0.32, seed, 18)
    ring = np.hypot((a.X - 16) / 1.0, (a.Y - 23) / 0.46)
    a.add(0.8 * np.exp(-((ring - 12.2) / 0.95) ** 2) + 0.45 * np.exp(-((ring - 8.4) / 0.8) ** 2) + 0.35 * np.exp(-(ring / 7) ** 2))
    for x, top, w in ((8, 12, 1.3), (12.4, 6, 1.6), (17, 2, 2.0), (21.4, 8, 1.5), (25, 14, 1.2)):
        foot = 23 + 3.4 * np.sin((x - 4) / 24 * np.pi)
        k = np.clip((foot - a.Y) / (foot - top), 0, 1.0)
        inside = (a.Y < foot) & (a.Y > top)
        a.add(np.where(inside, 0.85 * np.exp(-(np.abs(a.X - x) / (w * (1.05 - k * 0.8))) ** 2) * (1 - k * 0.45), 0))


def shape_chain(a, ramp, seed=14):
    backdrop(a, ramp, 16, 16, 0.26, seed)
    nodes = [(5, 24), (14, 9), (20, 21), (28, 7)]
    for i in range(3):
        bolt(a, bolt_points(nodes[i], nodes[i + 1], seed + i, 1.7, 5), 0.55, 1.6, 0.8)
    for x, y in nodes:
        a.add(0.8 * np.exp(-((np.hypot(a.X - x, a.Y - y) - 2.1) / 0.75) ** 2) + 0.6 * np.exp(-(np.hypot(a.X - x, a.Y - y) / 1.3) ** 2))


def shape_beam(a, ramp, seed=15):
    backdrop(a, ramp, 16, 16, 0.24, seed)
    d = segment(a.X, a.Y, (5, 27), (34, -2))
    u = ((a.X - 5) - (a.Y - 27)) * 0.707
    ripple = 0.35 * np.sin(u * 1.1) + 0.6 * (noise(u, u * 0, seed, 2) - 0.5)
    a.add(0.8 * np.clip(1.3 - d / (2.5 + ripple), 0, 1) + 0.4 * np.exp(-d / 3.2))
    v = ((a.X - 5) + (a.Y - 27)) * 0.707
    for phase in (0, np.pi):
        a.add(0.45 * np.exp(-(np.abs(v - 4.6 * np.sin(u * 0.55 + phase)) / 0.6) ** 2) * (u > 2))
    flare(a, 6.5, 25.5, 8, 0.8)


def shape_blink(a, ramp, seed=16):
    backdrop(a, ramp, 16, 16, 0.26, seed)
    lines = noise(a.X * 0.12, a.Y * 1.5, seed, 1.0, 2)
    a.add(0.62 * np.clip(lines - 0.45, 0, 1) * 2 * np.clip(1.1 - np.abs(a.Y - 16) / 15, 0, 1))
    # Hooded runner: hood with a point at the back, cloak torn into the wind, two legs and the staff in front.
    parts = [[(13.6, 5.6), (18, 3.2), (22, 4.2), (24, 7.6), (22.8, 11.4), (18, 12.4), (16, 8.4)],
             [(17, 10.6), (22.8, 11), (23.4, 16), (22.4, 21), (15.8, 21.4), (11, 23.4), (12.4, 20.4), (5.6, 20.8), (11, 17), (7, 15.6), (13.6, 13.6)],
             [(19, 20), (22.6, 20), (26.2, 23.6), (24.6, 29), (22, 29), (23, 24.8), (18.6, 22.6)],
             [(15.6, 20.6), (19.6, 21), (16, 26), (9.4, 28.6), (8.4, 26.4), (13.4, 24)]]
    d = np.minimum.reduce([polygon(a.X, a.Y, p) for p in parts] + [segment(a.X, a.Y, (22, 13.4), (27.4, 15.6), 1.1), segment(a.X, a.Y, (28.6, 8), (25.4, 24), 0.55)])
    a.add(0.55 * soft(d, 1.6))
    a.put(d, ramp, 0.04)
    a.add(0.42 * (d > -0.8) * ((a.X < 15) | (a.Y < 6.4)), d)
    sparks(a, [(4, 8, .7), (7, 14, .6), (3, 21, .6), (28, 8, .4), (28, 21, .5)])
    a.add(0.95 * np.exp(-((np.abs(a.X - 21.4) + np.abs(a.Y - 7.8)) / 0.8) ** 2))


def shield_outline(cx=16, top=5.0, w=9.2, h=22.0):
    left = curve([(cx - w, top + 2), (cx - w - 0.4, top + h * 0.62), (cx, top + h)], 10)
    right = [(2 * cx - x, y) for x, y in reversed(left)]
    return [(cx, top - 0.6), *curve([(cx - w * 0.35, top + 1.6), (cx - w * 0.75, top + 1.4), (cx - w, top + 0.4)], 5), *left, *right[1:],
            *[(2 * cx - x, y) for x, y in reversed(curve([(cx - w * 0.35, top + 1.6), (cx - w * 0.75, top + 1.4), (cx - w, top + 0.4)], 5))]]


def shape_shield(a, ramp, seed=17):
    backdrop(a, ramp, 16, 16, 0.42, seed, 17)
    t, r = np.arctan2(a.Y - 16, a.X - 16), np.hypot(a.X - 16, a.Y - 16)
    a.add(0.3 * np.clip(np.cos(t * 14), 0, 1) ** 6 * np.clip((16 - r) / 4, 0, 1) * (r > 9))
    d = polygon(a.X, a.Y, shield_outline())
    a.add(0.4 * soft(d, 1.4))
    a.put(d - 0.7, ramp, 0.05)
    a.solid(d, ramp, 1.7, 0.62, 0.7)
    inner = d + 2.1
    side = np.where(a.X < 16, 0.17, -0.09)
    a.put(inner - 0.55, ramp, 0.16)
    a.put(inner, ramp, 0.42 + side + 0.015 * (18 - a.Y) + 0.1 * (noise(a.X, a.Y, seed, 5) - 0.5))
    rune = np.minimum(np.abs(polygon(a.X, a.Y, [(16, 9.5), (20, 15), (16, 21), (12, 15)])) - 0.45,
                      segment(a.X, a.Y, (16, 12), (16, 24), 0.42))
    a.add(0.36, (rune < 0) & (inner < -0.6))


# --- the shapes of weapons that are swung ----------------------------------------------------------------------------

def edge(a, ramp, cx, cy, r, inner, shift, power=0.95):
    """A crescent of light: what a blade leaves in the air."""
    d = np.maximum(circle(a.X, a.Y, cx, cy, r), -circle(a.X, a.Y, cx + shift[0], cy + shift[1], inner))
    a.add(0.4 * soft(d, 1.5))
    rim = np.clip(1 + circle(a.X, a.Y, cx, cy, r) / 5.0, 0, 1)
    a.put(d, ramp, np.clip(0.35 + power * 0.6 * rim, 0, 1))


def small_blade(a, tip, end, half=1.7, ramp="steel"):
    """A sword from end, where the hand is, to tip."""
    (x0, y0), (x1, y1) = end, tip
    n = np.hypot(x1 - x0, y1 - y0)
    u, v = ((a.X - x0) * (x1 - x0) + (a.Y - y0) * (y1 - y0)) / n, (-(a.X - x0) * (y1 - y0) + (a.Y - y0) * (x1 - x0)) / n
    parts = ((box(u, v, 0, -0.9, n * 0.26, 0.9, 0.5), "leather", 0.6), (box(u, v, n * 0.24, -half * 2.1, n * 0.3, half * 2.1, 0.4), "gold", 0.75),
             (polygon(u, v, [(n * 0.3, -half), (n * 0.84, -half), (n, 0), (n * 0.84, half), (n * 0.3, half)]), ramp, np.where(v < 0, 0.95, 0.62)))
    for d, r, value in parts:
        a.put(d - 0.6, "dark", 0.0)
    for d, r, value in parts:
        a.put(d, r, value)


def shape_swing(a, ramp, seed=71):
    backdrop(a, ramp, 14, 18, 0.3, seed)
    edge(a, ramp, 12, 20, 15.5, 14.6, (-4, 4.4))
    small_blade(a, (26.5, 19), (6, 26))
    sparks(a, [(27, 9, .8), (22, 4, .7), (29, 24, .6), (13, 3, .4)])


def shape_slam(a, ramp, seed=72):
    backdrop(a, ramp, 16, 24, 0.36, seed, 18)
    ring = np.hypot(a.X - 16, (a.Y - 25) / 0.42)
    a.add(0.85 * np.exp(-((ring - 12.4) / 1.0) ** 2) + 0.5 * np.exp(-(ring / 6) ** 2))
    for x, y in ((4, 14), (8.4, 9.6), (23.6, 9.6), (28, 14)):
        a.add(0.8 * np.exp(-(segment(a.X, a.Y, (16 + (x - 16) * 0.5, 23 + (y - 23) * 0.35), (x, y)) / 0.8) ** 2))
    small_blade(a, (16, 25.4), (16, 2), 2.4)


def shape_whirl(a, ramp, seed=73):
    backdrop(a, ramp, 16, 16, 0.32, seed, 19)
    edge(a, ramp, 16, 16, 13.6, 12.4, (-3.4, 3.4))
    edge(a, ramp, 16, 16, 13.6, 12.4, (3.4, -3.4), 0.75)
    a.put(circle(a.X, a.Y, 16, 16, 8.4), ramp, 0.12)
    small_blade(a, (25, 9.4), (9, 21))


def shape_lunge(a, ramp, seed=74):
    backdrop(a, ramp, 20, 14, 0.3, seed)
    for offset, start, power in ((-6, 9, 0.5), (-3, 4, 0.75), (3.4, 6, 0.7), (6.4, 12, 0.45)):
        a.add(power * np.exp(-(segment(a.X, a.Y, (start, 28 - start + offset * 1.4), (start + 11, 17 - start + offset * 1.4)) / 0.75) ** 2))
    small_blade(a, (29, 4), (9, 23), 1.9)
    flare(a, 28.6, 4.4, 7, 0.8)


def shape_leap(a, ramp, seed=75):
    backdrop(a, ramp, 21, 23, 0.32, seed)
    ring = np.hypot(a.X - 21.5, (a.Y - 26) / 0.4)
    a.add(0.8 * np.exp(-((ring - 8.6) / 0.9) ** 2) + 0.4 * np.exp(-(ring / 5) ** 2))
    way = polyline(a.X, a.Y, curve([(4, 26), (9, 3), (19, 6), (21.4, 17)], 24), 0.3)
    a.add(0.75 * np.exp(-(way / 0.8) ** 2) * (np.sin((a.X + a.Y * 0.4) * 2.1) > -0.35))
    arrow = polygon(a.X, a.Y, [(16.4, 15), (26.6, 15), (21.5, 25)])
    a.put(arrow - 0.7, "dark", 0.0)
    a.put(arrow, ramp, np.where(a.X < 21.5, 0.92, 0.66))


def shape_guard(a, ramp, seed=76):
    backdrop(a, ramp, 14, 16, 0.34, seed, 17)
    d = polygon(a.X, a.Y, shield_outline(13, 6, 7.8, 19.5))
    a.add(0.35 * soft(d, 1.4))
    a.put(d - 0.7, "dark", 0.05)
    a.solid(d, "steel", 1.7, 0.6, 0.7)
    a.put(d + 2.1, ramp, 0.5 + np.where(a.X < 13, 0.16, -0.1))
    front = np.maximum(np.abs(circle(a.X, a.Y, 11, 16, 14.6)) - 0.9, 17 - a.X)
    a.add(0.95 * np.exp(-(np.maximum(front, 0) / 0.6) ** 2))
    for y in (8, 16, 24):
        flare(a, 27.4 - abs(y - 16) * 0.35, y, 4.6, 0.8)


def shape_shelter(a, ramp, seed=77):
    backdrop(a, ramp, 16, 20, 0.22, seed, 18)
    puffs = [(6, 23, 5), (12, 19, 6), (20, 18.4, 6.4), (27, 22.6, 5), (9, 13.6, 4), (16, 10.6, 4.8), (22.6, 12, 4)]
    cloud = np.minimum.reduce([circle(a.X, a.Y, *p) for p in puffs]) + 1.4 * (noise(a.X, a.Y, seed, 3) - 0.5)
    a.put(cloud - 0.6, ramp, 0.08)
    a.put(np.maximum(cloud, a.Y - 27), ramp, np.clip(0.62 - 0.022 * (a.Y - 8) + 0.36 * (noise(a.X, a.Y, seed + 1, 3.4) - 0.5) - 0.03 * (a.X - 16), 0.15, 0.85))
    body = np.minimum(circle(a.X, a.Y, 16, 16.6, 2.9), polygon(a.X, a.Y, [(11.6, 28), (13.4, 19.6), (18.6, 19.6), (20.4, 28)]))
    a.put(body, ramp, 0.05)
    for x in (14.8, 17.2):
        a.add(0.95 * np.exp(-(np.hypot(a.X - x, a.Y - 16.6) / 0.7) ** 2))


def shape_mark(a, ramp, seed=78):
    backdrop(a, ramp, 16, 16, 0.4, seed, 17)
    r = np.hypot(a.X - 16, a.Y - 16)
    a.add(0.85 * np.exp(-((r - 11.4) / 0.85) ** 2))
    for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a.add(0.9 * np.exp(-(segment(a.X, a.Y, (16 + 9 * x, 16 + 9 * y), (16 + 14.4 * x, 16 + 14.4 * y)) / 0.8) ** 2))
    skull = np.minimum(ellipse(a.X, a.Y, 16, 14.6, 5.4, 5.2), box(a.X, a.Y, 13, 17, 19, 21.6, 0.9))
    a.put(skull - 0.7, "dark", 0.0)
    a.solid(skull, "bone", 2.4, 0.66, 0.7)
    holes = np.minimum.reduce([ellipse(a.X, a.Y, 13.8, 15.2, 1.5, 1.7), ellipse(a.X, a.Y, 18.2, 15.2, 1.5, 1.7), polygon(a.X, a.Y, [(16, 16.8), (17, 18.8), (15, 18.8)])])
    a.put(holes, ramp, 0.55)
    for x in (14.6, 16, 17.4):
        a.put(segment(a.X, a.Y, (x, 20), (x, 21.8), 0.25), "dark", 0.2)


SHAPE_PAINTERS = dict(zip(SHAPES, [shape_projectile, shape_nova, shape_area, shape_chain, shape_beam, shape_blink, shape_shield,
                                   shape_swing, shape_slam, shape_whirl, shape_lunge, shape_leap, shape_guard, shape_shelter, shape_mark]))


# --- the elements by themselves -------------------------------------------------------------------------------------

def element_arcane(a):
    backdrop(a, "arcane", strength=0.36, seed=21)
    r = np.hypot(a.X - 16, a.Y - 16)
    a.add(0.4 * np.exp(-((r - 10.5) / 0.7) ** 2))
    flare(a, 16, 16, 15, 1.0, 0.7)


def flame(a, cx, foot, height, width, seed, ramp="fire", lean=0.0):
    k = np.clip((foot - a.Y) / height, 0, 1.2)
    sway = np.sin(k * 4.2 + seed) * 1.5 * k * width / 8 + lean * k * height
    w = width * np.clip(np.sin(np.clip(k * 0.86 + 0.16, 0, 1) * np.pi) ** 0.8, 0, 1) * (1 - 0.35 * k)
    d = np.abs(a.X - cx - sway) - w
    lick = (noise(a.X, a.Y + 3 * k, seed, 3.4, 2) - 0.5) * 3.2 * k
    body = np.where((k > 0) & (k < 1.1), np.clip(-(d + lick) / width * 1.25, 0, 1), 0)
    return body * (1.18 - 0.5 * k)


def element_fire(a):
    backdrop(a, "fire", 16, 20, 0.3, 22)
    tongues = [[(16, 30), (3, 29), (5, 18), (10, 13), (9.6, 19), (12, 12), (15.6, 8), (15, 1.5), (22, 9), (22.6, 15), (25, 11), (28, 20), (26, 28)],
               [(16, 30), (8, 28), (9.6, 21), (12.4, 18.6), (15.4, 12), (18.6, 16), (20, 20.6), (22, 18), (23.6, 23), (22, 28)],
               [(16, 30), (12, 27.6), (13.4, 23), (16, 19), (18, 23), (20, 26), (18, 29)]]
    wave = 1.1 * np.sin(a.Y * 0.8 + a.X * 0.25)
    a.add(0.25 * soft(polygon(a.X + wave, a.Y, tongues[0]), 1.6))
    for i, points in enumerate(tongues):
        d = polygon(a.X + wave * (1 - 0.3 * i), a.Y, points)
        a.put(d, "fire", (0.44, 0.68, 0.9)[i] + 0.05 * np.clip(-d, 0, 3) + 0.12 * (noise(a.X, a.Y * 0.6, 22 + i, 3) - 0.5))
    sparks(a, [(6, 7, .6), (25, 5, .7), (28, 12, .4), (11, 4, .4)])


def element_frost(a):
    backdrop(a, "frost", strength=0.32, seed=23)
    for i in range(6):
        t = i * np.pi / 3 + np.pi / 6
        c, s = np.cos(t), np.sin(t)
        lines = [segment(a.X, a.Y, (16, 16), (16 + 12.4 * c, 16 + 12.4 * s), 0.85, 0.5)]
        for r, n in ((5.2, 3.0), (8.6, 3.4)):
            for side in (-1, 1):
                q = t + side * np.pi / 3.4
                lines.append(segment(a.X, a.Y, (16 + r * c, 16 + r * s), (16 + r * c + n * np.cos(q), 16 + r * s + n * np.sin(q)), 0.5, 0.35))
        d = np.minimum.reduce(lines)
        a.add(0.16 * soft(d, 1.2))
        a.put(d, "frost", 0.78 + 0.16 * (px.LIGHT[0] * c + px.LIGHT[1] * s))
    a.solid(polygon(a.X, a.Y, [(16, 12.6), (19, 14.4), (19, 17.8), (16, 19.4), (13, 17.8), (13, 14.4)]), "frost", 1.5, 0.8, 0.5)


def element_lightning(a):
    backdrop(a, "lightning", strength=0.36, seed=24)
    d = polygon(a.X, a.Y, [(18.5, 2.5), (7.5, 17.5), (14.2, 17.5), (10.2, 29.5), (24.5, 12.8), (17.4, 12.8), (22.5, 2.5)])
    a.add(0.5 * soft(d, 2.0))
    a.put(d - 0.7, "lightning", 0.1)
    a.put(d, "lightning", 0.74 + 0.25 * (d < -0.9) - 0.012 * (a.X - 16))
    bolt(a, bolt_points((27, 18), (23, 29), 3, 1.4, 4), 0.35, 1.2, 0.6)
    bolt(a, bolt_points((8, 4), (4, 13), 5, 1.4, 4), 0.35, 1.2, 0.6)


def element_nature(a):
    backdrop(a, "nature", strength=0.3, seed=25)
    stem = curve([(5, 29), (12, 22), (16, 16), (27, 4)])
    leaf = curve([(9, 25), (4, 10), (27, 3.5)], 14) + curve([(27, 3.5), (28, 22), (9, 25)], 14)
    d = polygon(a.X, a.Y, leaf) + 0.55 * np.abs(np.sin((a.X - a.Y) * 0.75))
    a.put(d - 0.8, "nature", 0.05)
    lit = np.where((a.X + a.Y) < 30.5, 0.62, 0.4)
    veins = np.abs(np.sin((a.X - a.Y) * 0.55 + np.abs(a.X + a.Y - 30) * 0.32))
    a.put(d, "nature", lit + 0.1 * (veins - 0.5) + 0.08 * (noise(a.X, a.Y, 4, 4) - 0.5) - 0.1 * (d > -0.9))
    a.put(polyline(a.X, a.Y, stem, 0.75, 0.3), "nature", 0.88)
    for x, y in ((21, 23), (24.5, 25.5), (22, 28)):
        a.solid(circle(a.X, a.Y, x, y, 1.9), "blood", 1.9, 0.6, 0.7)


def element_void(a):
    backdrop(a, "void", strength=0.3, seed=26)
    eye = polygon(a.X, a.Y, curve([(3, 16), (16, 3.5), (29, 16)], 16) + curve([(29, 16), (16, 28.5), (3, 16)], 16))
    a.add(0.4 * soft(eye, 2.0))
    a.put(eye, "void", 0.62 + 0.03 * (-eye) + 0.2 * (noise(a.X * 2, a.Y, 5, 3) - 0.5))
    r = np.hypot(a.X - 16, a.Y - 16)
    a.put(circle(a.X, a.Y, 16, 16, 5.4), "void", 0.88 - 0.05 * r)
    a.put(ellipse(a.X, a.Y, 16, 16, 2.0, 5.0), "void", 0.0)
    a.put(circle(a.X, a.Y, 14, 13.4, 0.9), "void", 0.99)
    a.put(np.abs(eye) - 0.55, "void", 0.12)


def element_physical(a):
    backdrop(a, "blood", strength=0.22, seed=27)
    slash = np.abs(circle(a.X, a.Y, 4, 4, 23)) / (0.3 + 1.7 * np.clip(1 - np.abs(np.arctan2(a.Y - 4, a.X - 4) - np.pi / 4) / 0.8, 0, 1))
    a.add(0.6 * np.clip(1.2 - slash, 0, 1))
    blade = [(26.5, 3), (28.5, 5), (28, 8), (13, 22.5), (9.5, 19), (24, 3.6)]
    d = polygon(a.X, a.Y, blade)
    a.put(d - 0.8, "steel", 0.03)
    a.put(d, "steel", np.where(a.X + a.Y < 31.6, 0.78, 0.48) + 0.012 * (a.X - a.Y))
    a.solid(segment(a.X, a.Y, (6.5, 17.5), (14.5, 25.5), 1.3), "gold", 1.2, 0.62, 0.6)
    a.solid(segment(a.X, a.Y, (9.5, 22.5), (5, 27), 1.2), "leather", 1.2, 0.55, 0.6)
    a.solid(circle(a.X, a.Y, 4.4, 27.6, 1.8), "gold", 1.6, 0.62, 0.6)
    for x, y, r in ((21, 11, 1.5), (18.6, 14, 1.1), (23.4, 8.4, 0.9), (22, 14.6, 0.8), (22, 17, 0.6)):
        a.solid(circle(a.X, a.Y, x, y, r), "blood", 1, 0.62, 0.5)


ELEMENT_PAINTERS = dict(zip(ELEMENTS, [element_arcane, element_fire, element_frost, element_lightning, element_nature, element_void, element_physical]))


# --- the spells of Content/Data/Spells.json -------------------------------------------------------------------------

def spell_arcane_bolt(a):
    backdrop(a, "arcane", 20, 12, 0.3, 31)
    a.add(0.9 * comet(a, (21, 11), 3 * np.pi / 4, 25, 3.4, 32))
    for off, n in ((-5, 13), (5.2, 11)):
        p = (17 + off * 0.707, 15 + off * 0.707)
        a.add(0.55 * soft(segment(a.X, a.Y, p, (p[0] - n * 0.707, p[1] + n * 0.707), 0.35, 0.05), 0.55))
    flare(a, 21, 11, 11, 1.0, 0.55)
    sparks(a, [(6, 8, .6), (26, 23, .7), (17, 26, .5), (29, 4, .4)])


def spell_fireball(a):
    backdrop(a, "fire", 12, 20, 0.34, 41)
    a.add(1.05 * comet(a, (11, 21), -np.pi / 4, 27, 6.6, 44))
    a.add(0.25 * np.exp(-(np.hypot(a.X - 9.6, a.Y - 22) / 3.4) ** 2))
    sparks(a, [(25, 21, .8), (21, 25, .6), (6, 8, .7), (11, 5, .5), (28, 16, .5), (3, 13, .4), (24, 28, .4)])


def spell_frost_nova(a):
    backdrop(a, "frost", 16, 24, 0.42, 51, 22)
    a.add(0.25 * np.exp(-(np.hypot((a.X - 16), (a.Y - 27) / 0.4) / 13) ** 2))
    for base, tip, w in (((14, 28), (2.5, 14), 1.9), ((19, 28), (30, 13), 2.0), ((13, 29), (8, 5), 2.4), ((20, 29), (24.5, 4), 2.5),
                         ((16.4, 30), (16, 1.5), 3.0), ((10, 30), (3.5, 24), 1.7), ((23, 30), (29.5, 23), 1.7)):
        crystal(a, base, tip, w, seed=int(tip[0] * 7))
    sparks(a, [(11.6, 3, .6), (28, 6, .7), (4, 8, .7), (20.4, 6, .4)])
    a.add(0.2 * np.clip((a.Y - 26) / 6, 0, 1))


def spell_blink(a):
    shape_blink(a, "arcane", 61)


def spell_chain_lightning(a):
    backdrop(a, "lightning", 16, 15, 0.34, 71)
    bolt(a, bolt_points((3, 7), (29, 24), 72, 3.4, 7), 0.75, 2.0, 0.95)
    bolt(a, bolt_points((13, 13), (26, 3), 75, 1.9, 5), 0.5, 1.4, 0.8)
    bolt(a, bolt_points((17, 17), (7, 28), 77, 2.0, 5), 0.5, 1.4, 0.8)
    bolt(a, bolt_points((9, 26), (2, 21), 79, 1.2, 3), 0.3, 1.1, 0.6)
    bolt(a, bolt_points((23, 20), (21, 30), 81, 1.4, 4), 0.35, 1.1, 0.65)
    sparks(a, [(28, 10, .7), (5, 15, .5), (28, 30, .4)])


def spell_void_rift(a):
    backdrop(a, "void", 16, 16, 0.24, 91)
    x, y = a.X - 16, (a.Y - 16) * 1.12
    r, t = np.hypot(x, y), np.arctan2(y, x)
    arms = 0.5 + 0.5 * np.cos(3 * t + 5.2 * np.log(r + 1) + 1)
    a.add(0.7 * arms ** 2.2 * np.clip(1 - np.abs(r - 9) / 7.5, 0, 1) * (0.7 + 0.6 * noise(a.X, a.Y, 92, 3)))
    a.add(0.95 * np.exp(-((r - 5.9) / 1.0) ** 2))
    a.put(circle(a.X, a.Y, 16, 16, 5.1), "void", 0.0)
    a.add(0.16 * np.clip(1 - np.hypot(a.X - 14.4, a.Y - 14.4) / 3, 0, 1), circle(a.X, a.Y, 16, 16, 5.1))
    for i, (px_, py) in enumerate(((4, 6), (27, 5), (28.5, 25), (5, 27))):
        a.solid(polygon(a.X, a.Y, [(px_ - 1.7, py), (px_, py - 1.5), (px_ + 1.6, py + 0.4), (px_ - 0.2, py + 1.6)]), "rock", 1, 0.75, 0.7)


def spell_arcane_shield(a):
    shape_shield(a, "lightning", 95)
    a.add(-0.02)


def rock(a, x, y, r, seed):
    t = np.arctan2(a.Y - y, a.X - x)
    d = circle(a.X, a.Y, x, y, r * (0.93 + 0.12 * np.sin(t * 5 + seed) + 0.06 * np.sin(t * 3 + 2 * seed)))
    lump = noise(a.X, a.Y, seed, r * 0.7, 2)
    a.put(d - 0.7, "fire", 0.98)
    a.put(d, "rock", a.lit_height(np.sqrt(np.clip(-d, 0, None) * r) * 0.9 + lump * r * 0.42, 0.5, 0.75))
    cracks = np.abs(noise(a.X, a.Y, seed + 9, r * 0.75, 1) - 0.5)
    a.put((cracks < 0.035) & (d < -0.6), "fire", 0.78)


def spell_meteor(a):
    backdrop(a, "fire", 13, 20, 0.3, 101)
    a.add(0.95 * comet(a, (12, 21), -np.pi / 4, 28, 8.4, 103))
    rock(a, 11.6, 21.0, 6.4, 7)
    for x, y, s in ((6, 7, 1.5), (26, 23, 1.9)):
        a.add(0.8 * comet(a, (x, y), -np.pi / 4, 9, s * 1.3, int(x)))
        a.solid(circle(a.X, a.Y, x, y, s * 0.8), "rock", 1, 0.6, 0.6)
    sparks(a, [(3, 13, .5), (21, 29, .6), (29, 17, .5), (14, 4, .5)])


def spell_nail_spray(a):
    backdrop(a, "blood", 6, 26, 0.34, 111, 24)
    for i, (angle, n) in enumerate(((0.06, 27), (0.42, 29.5), (0.785, 33), (1.15, 29.5), (1.51, 27))):
        c, s = np.cos(angle), -np.sin(angle)
        tip = (3 + n * c, 29 + n * s)
        back = (tip[0] - 14 * c, tip[1] - 14 * s)
        a.add(0.34 * soft(segment(a.X, a.Y, back, (3 + 3 * c, 29 + 3 * s), 0.7, 0.1), 0.8))
        d = polygon(a.X, a.Y, [tip, (back[0] - s * 1.25, back[1] + c * 1.25), (back[0] + s * 1.25, back[1] - c * 1.25)])
        side = (a.X - tip[0]) * s - (a.Y - tip[1]) * c
        a.put(d - 0.7, "steel", 0.03)
        a.put(d, "steel", np.where(side > 0, 0.85, 0.5))
        head = segment(a.X, a.Y, (back[0] - s * 2.4, back[1] + c * 2.4), (back[0] + s * 2.4, back[1] - c * 2.4), 0.95)
        a.put(head - 0.6, "steel", 0.03)
        a.solid(head, "steel", 1, 0.66, 0.7)
    for x, y, r in ((29, 25.4, 1.1), (24.6, 4.4, 1.0), (28.6, 13, 0.8), (13, 2.6, 0.7)):
        a.solid(circle(a.X, a.Y, x, y, r), "blood", 1, 0.66, 0.5)


def bone(a, p, q, r, base=0.62):
    """A thigh bone from p to q."""
    dx, dy = np.array(q, float) - p
    n = np.hypot(dx, dy)
    ox, oy = -dy / n * r * 1.15, dx / n * r * 1.15
    d = np.minimum.reduce([segment(a.X, a.Y, p, q, r)] + [circle(a.X, a.Y, x + s * ox, y + s * oy, r * 1.5) for x, y in (p, q) for s in (-1, 1)])
    a.put(d - 0.8, "dark", 0.0)
    a.solid(d, "bone", r * 1.3, base, 0.75)


def spell_bone_return(a):
    backdrop(a, "blood", 15, 17, 0.3, 121)
    r, t = np.hypot(a.X - 16, a.Y - 16), np.arctan2(a.Y - 16, a.X - 16)
    for phase in (0.35, 0.35 + np.pi):  # two blurred arcs of the spin
        k = np.mod(t - phase, 2 * np.pi) / 2.3
        a.add(np.where(k < 1, 0.62 * k * np.exp(-((r - 12) / (0.5 + 1.9 * k)) ** 2) + 0.3 * k * np.exp(-((r - 8.4) / 1.0) ** 2), 0))
    bone(a, (8.4, 22.6), (23.4, 9.4), 2.3)
    a.solid(polyline(a.X, a.Y, curve([(22, 6), (27.6, 7), (27, 12.4)]), 1.0), "blood", 1, 0.6, 0.5)
    sparks(a, [(5, 7, .6), (27, 26, .6), (3, 14, .4)])


def spell_helping_hand(a):
    backdrop(a, "blood", 20, 12, 0.32, 131)
    for p in ([(2, 30), (8, 29), (9, 24)], [(1, 24), (5, 25), (8, 22)]):
        a.solid(polyline(a.X, a.Y, curve(p), 0.9, 1.3), "blood", 1, 0.56, 0.6)
    arm = segment(a.X, a.Y, (7, 25.6), (15.4, 16.4), 3.3, 2.7)
    palm = ellipse(a.X, a.Y, 18.2, 13.4, 4.6, 4.1, -0.8)
    fingers = [([(15.6, 11), (13.4, 6), (17, 3)], 1.35), ([(18, 10), (18.4, 4), (23, 2.6)], 1.45), ([(20.6, 11.4), (24.6, 6.4), (28.4, 7.6)], 1.45),
               ([(21.4, 14), (27, 11.6), (29.4, 14.4)], 1.35), ([(18.6, 16.6), (23.6, 19.6), (26.6, 17.6)], 1.5)]
    a.put(np.minimum(arm, palm) - 0.8, "flesh", 0.0)
    for p, r in fingers:
        a.put(polyline(a.X, a.Y, curve(p), r + 0.8, r * 0.7 + 0.8), "flesh", 0.0)
    a.solid(arm, "poison", 2.8, 0.52, 0.7)
    a.solid(np.minimum(arm, palm), "flesh", 2.8, 0.58, 0.75)
    for p, r in fingers:
        a.solid(polyline(a.X, a.Y, curve(p), r, r * 0.7), "flesh", 1.4, 0.66, 0.7)
        a.put(circle(a.X, a.Y, *p[2], 0.75), "dark", 0.1)
    a.solid(ellipse(a.X, a.Y, 6.4, 26.2, 2.5, 3.4, 0.75), "blood", 1.6, 0.56, 0.7)
    a.solid(circle(a.X, a.Y, 6.2, 26.4, 1.4), "bone", 1.2, 0.74, 0.5)
    a.put(segment(a.X, a.Y, (12.2, 17.4), (15, 20.2), 0.8), "leather", 0.7)


def fly(a, x, y, k, angle):
    c, s = np.cos(angle), np.sin(angle)
    at = lambda u, v: (x + (u * c - v * s) * k, y + (u * s + v * c) * k)
    for side in (-1, 1):
        d = ellipse(a.X, a.Y, *at(-2.6, side * 2.9), 3.7 * k, 1.6 * k, angle + side * -0.62)
        a.put(d - 0.4, "nature", 0.05)
        a.put(d, "glass", np.where(np.abs(d + 0.9 * k) < 0.22 * k, 0.55, 0.92))
        for u in (-1, 0.8, 2):
            a.put(segment(a.X, a.Y, at(u, 0), at(u + 0.6, side * 3), 0.28 * k), "dark", 0.05)
    body = np.minimum(segment(a.X, a.Y, at(-3.8, 0), at(0, 0), 1.5 * k, 1.7 * k), circle(a.X, a.Y, *at(2.5, 0), 1.4 * k))
    a.put(body - 0.6, "dark", 0.0)
    a.solid(body, "poison", 1.5 * k, 0.4, 0.8)
    for side in (-1, 1):
        a.solid(circle(a.X, a.Y, *at(3, side * 1.0), 0.95 * k), "blood", 0.8, 0.76, 0.5)


def spell_corpse_flies(a):
    backdrop(a, "nature", 16, 16, 0.42, 141)
    a.add(0.36 * (noise(a.X, a.Y, 142, 5) - 0.42))
    for x, y, k, q in ((25.4, 24.6, 0.62, 0.9), (6.4, 25.6, 0.66, -2.4), (6.6, 6.4, 0.62, -0.5), (26, 6.8, 0.7, -0.9)):
        fly(a, x, y, k, q)
    fly(a, 16.4, 15.4, 1.5, -0.7)


def spell_blood_stream(a):
    backdrop(a, "blood", 8, 24, 0.3, 151, 24)
    u, v = ((a.X - 4) - (a.Y - 28)) * 0.707, ((a.X - 4) + (a.Y - 28)) * 0.707
    edge = 3.1 + 0.7 * np.sin(u * 0.75) + 1.8 * (noise(u, v * 0, 152, 3) - 0.5) + 0.035 * u
    d = np.maximum(np.abs(v + 0.8 * np.sin(u * 0.36)) - edge, 1.5 - u)
    a.add(0.3 * soft(d, 1.8))
    a.put(d - 0.8, "gore", 0.0)
    a.solid(d, "blood", 3, 0.52, 0.8, 0.2 * (noise(u * 0.4, v * 1.8, 153, 1.6) - 0.5))
    for shift, w in ((-1.2, 0.42), (0.9, 0.3)):
        a.put(np.maximum(np.abs(v + 0.8 * np.sin(u * 0.36) - shift) - w, 4 - u), "blood", 0.93)
    for x, y, r in ((13, 9.4, 1.6), (9.4, 13, 1.0), (24.4, 18.6, 1.7), (19.6, 24, 1.2), (18, 4.4, 1.0), (28.6, 14.4, 0.9), (23, 28, 0.8)):
        a.put(circle(a.X, a.Y, x, y, r + 0.6), "gore", 0.0)
        a.solid(circle(a.X, a.Y, x, y, r), "blood", 1.2, 0.62, 0.7)
    flare(a, 5, 27, 6, 0.7)


def spell_shrill_note(a):
    backdrop(a, "arcane", 22, 16, 0.3, 161)
    r, t = np.hypot(a.X - 4, a.Y - 16), np.arctan2(a.Y - 16, a.X - 4)
    for k, radius in enumerate((10, 15.4, 20.8, 26.2)):
        a.add((0.72 - 0.1 * k) * np.exp(-((r - radius) / 0.75) ** 2) * np.clip(1.5 - np.abs(t) * 1.75, 0, 1))
    a.add(0.55 * np.exp(-np.abs(a.Y - 16) / 0.55) * (a.X > 8))
    # A skull that sings until it cracks.
    skull = np.minimum(ellipse(a.X, a.Y, 7.8, 13, 6.2, 6.6), box(a.X, a.Y, 5.2, 16, 11.8, 21.2, 1.6))
    jaw = polygon(a.X, a.Y, [(4.4, 22.8), (11.4, 22.2), (11.2, 26.8), (6, 27.2)])
    a.put(np.minimum(skull, jaw) - 0.9, "dark", 0.0)
    a.solid(skull, "bone", 3.4, 0.64, 0.7)
    a.solid(jaw, "bone", 1.6, 0.56, 0.7)
    a.put(ellipse(a.X, a.Y, 9.6, 13.4, 1.8, 2.2), "dark", 0.0)
    a.put(ellipse(a.X, a.Y, 4.6, 13.6, 1.1, 2.0), "dark", 0.0)
    a.add(0.9, circle(a.X, a.Y, 9.8, 13.6, 0.6))
    a.put(polygon(a.X, a.Y, [(7, 18.4), (8.2, 18.4), (7.6, 16.4)]), "dark", 0.0)
    for x in (6.6, 8.4, 10.2):
        a.put(segment(a.X, a.Y, (x, 19.4), (x, 21.2), 0.25), "dark", 0.1)
    a.put(polyline(a.X, a.Y, [(7, 6.6), (8.4, 8.4), (7, 9.8), (8, 11)], 0.35), "dark", 0.0)


def spell_crimson_oath(a):
    backdrop(a, "blood", 17, 26, 0.36, 171, 22)
    pool = np.hypot(a.X - 16, (a.Y - 27) / 0.3)
    a.put(pool < 14, "blood", np.clip(0.5 - 0.02 * pool + 0.2 * (noise(a.X, a.Y * 3, 172, 3) - 0.5), 0.12, 0.7))
    for base, tip, w in (((24, 27), (30, 11), 1.8), ((8, 27.6), (2.6, 13), 1.8), ((20, 28), (23, 4), 2.5), ((11.4, 28.4), (9.6, 5.6), 2.4), ((16, 29.6), (16, 1.2), 3.0)):
        crystal(a, base, tip, w, "blood", int(tip[0] * 3))
    for x, y, r in ((13, 12, 0.9), (26.6, 5.4, 0.8), (5.6, 7.4, 0.9), (19.6, 6.4, 0.7), (28.6, 20, 0.8)):
        a.solid(circle(a.X, a.Y, x, y, r), "blood", 0.8, 0.72, 0.5)


def spell_grasping_roots(a):
    backdrop(a, "nature", 16, 22, 0.34, 181, 19)
    ring = np.hypot(a.X - 16, (a.Y - 24.4) / 0.42)
    a.add(0.6 * np.exp(-((ring - 13) / 1.0) ** 2) + 0.25 * np.exp(-(ring / 8) ** 2))
    # A hand still reaches out of what the roots have closed.
    a.solid(segment(a.X, a.Y, (16, 25), (16, 13), 2.0), "flesh", 2, 0.5, 0.7)
    for p in ([(15, 13), (11.4, 9), (12, 5.4)], [(15.4, 12), (14.4, 6), (15.2, 2.8)], [(16.6, 12), (18, 6), (18.8, 3.4)], [(17, 13), (21, 10), (21.8, 7)]):
        d = polyline(a.X, a.Y, curve(p), 1.25, 0.8)
        a.put(d - 0.6, "flesh", 0.0)
        a.solid(d, "flesh", 1.2, 0.66, 0.6)
    for p, r in (([(2, 20), (8, 29), (20, 25), (24, 15)], 1.5), ([(29.6, 21), (24, 31), (12, 27), (8.4, 15.6)], 1.6), ([(1.6, 31), (12, 31), (24, 24), (15, 17.6)], 2.0), ([(30.6, 31), (18, 33), (7, 24), (13, 19.4)], 1.7)):
        line = curve(p, 24)
        d = polyline(a.X, a.Y, line, r, 0.5)
        a.put(d - 0.8, "wood", 0.0)
        a.solid(d, "wood", r, 0.68, 0.8, 0.2 * (noise(a.X * 2, a.Y, 183, 2) - 0.5))
        for i in (7, 15):
            x, y = line[i]
            a.solid(polygon(a.X, a.Y, [(x - 1, y), (x + 1, y + 0.3), (x + (1.8 if i % 2 else -1.8), y - 3.2)]), "poison", 0.8, 0.76, 0.5)
    sparks(a, [(6, 6, .7), (26, 5, .6), (16, 4, .6), (29, 24, .5)])


def spell_tyrant_stride(a):
    backdrop(a, "fire", 17, 20, 0.28, 191, 20)
    for i, (x, y) in enumerate(((4, 24), (27, 27), (8, 8.6), (28, 11))):
        a.solid(polygon(a.X, a.Y, [(x - 2.4, y + 0.8), (x - 0.6, y - 2.2), (x + 2.2, y - 0.8), (x + 1.4, y + 1.8)]), "rock", 1.4, 0.62, 0.7)
    crack = bolt_points((2, 30.6), (30.6, 3), 192, 2.6, 9)
    d = polyline(a.X, a.Y, crack, 2.7, 1.0)
    a.add(0.5 * soft(d, 2.4))
    a.put(d - 0.8, "rock", 0.05)
    a.put(d, "fire", np.clip(0.62 - 0.2 * d, 0, 1))
    for i in (2, 4, 6):
        x, y = crack[i]
        a.add(0.62 * soft(polyline(a.X, a.Y, bolt_points((x, y), (x + (6.4 if i % 4 else -7), y + (5 if i % 4 else -5)), 193 + i, 1.0, 3), 0.7, 0.2), 0.6))
    # The footprint: a heel, a ball and three claws.
    foot = np.minimum.reduce([ellipse(a.X, a.Y, 13.8, 21.6, 3.6, 4.4, 0.7), ellipse(a.X, a.Y, 18, 14.6, 5.6, 4.6, 0.7)] +
                             [segment(a.X, a.Y, p, q, 1.7, 0.4) for p, q in (((15, 10.6), (14.6, 4.4)), ((20, 9.8), (22.4, 3.8)), ((23, 13.4), (28.4, 9.6)))])
    a.put(foot - 0.9, "fire", 0.86)
    a.put(foot, "rock", np.clip(0.1 - 0.05 * foot + 0.2 * (noise(a.X, a.Y, 194, 3) - 0.5), 0, 0.42))
    a.put((np.abs(noise(a.X, a.Y, 195, 4, 1) - 0.5) < 0.03) & (foot < -0.7), "fire", 0.72)
    sparks(a, [(6, 14, .7), (25, 21, .7), (10, 3, .5), (20, 28, .6), (3, 5, .4)])


def painted(shape, ramp):
    """The picture of a shape in other colours than those of its element."""
    return lambda a: SHAPE_PAINTERS[shape](a, ramp)


def spell_knives(a, ramp, number, seed):
    backdrop(a, ramp, 10, 24, 0.32, seed, 24)
    for i in range(number):
        t = np.radians(12 + 66 * (i + 0.5) / number)
        c, s = np.cos(t), -np.sin(t)
        a.add(0.45 * np.exp(-(segment(a.X, a.Y, (4 + 4 * c, 29 + 4 * s), (4 + 13 * c, 29 + 13 * s)) / 0.8) ** 2))
        small_blade(a, (4 + 29 * c, 29 + 29 * s), (4 + 14 * c, 29 + 14 * s), 1.5, "steel" if ramp in ("steel", "blood") else ramp)


def spell_thrown_sword(a):
    backdrop(a, "void", 16, 16, 0.34, 81, 19)
    edge(a, "void", 16, 16, 14, 12.6, (-3, 3))
    edge(a, "void", 16, 16, 14, 12.6, (3, -3), 0.7)
    small_blade(a, (25.6, 6.4), (6.4, 25.6), 2.0, "iron")


def spell_thrown_shield(a):
    backdrop(a, "gold", 18, 16, 0.3, 82, 18)
    for y, start in ((9, 3), (16, 1), (23, 3)):
        a.add(0.6 * np.exp(-(segment(a.X, a.Y, (start, y), (start + 12, y)) / 0.8) ** 2))
    d = ellipse(a.X, a.Y, 19.5, 16, 9.6, 9.6)
    a.put(d - 0.7, "dark", 0.0)
    a.solid(d, "steel", 2, 0.62, 0.8)
    a.put(d + 2.4, "steel", 0.2)
    a.solid(d + 2.9, "gold", 4, 0.56, 0.7)
    a.put(np.maximum(ellipse(a.X, a.Y, 21, 17.4, 4, 3) + noise(a.X, a.Y, 83, 2), d + 3), "blood", 0.55)


def spell_banner(a):
    backdrop(a, "arcane", 16, 24, 0.36, 84, 18)
    ring = np.hypot(a.X - 13, (a.Y - 27) / 0.36)
    a.add(0.8 * np.exp(-((ring - 11.6) / 0.9) ** 2))
    pole = segment(a.X, a.Y, (10, 27), (10, 3), 0.8)
    cloth = polygon(a.X, a.Y, [(10.8, 4.6), (26, 6), (23.4, 11), (26.6, 16.4), (20.4, 18.4), (18.6, 22), (15, 18.4), (10.8, 19.6)])
    a.put(np.minimum(pole, cloth) - 0.7, "dark", 0.0)
    a.put(cloth, "arcane", 0.52 + 0.16 * np.sin(a.X * 0.8 + a.Y * 0.2))
    a.put(pole, "wood", 0.7)
    a.put(np.minimum(circle(a.X, a.Y, 18, 11, 2.8), box(a.X, a.Y, 16.6, 12.6, 19.4, 15, 0.4)), "bone", 0.85)


SPELLS = {
    "ArcaneBolt": (spell_arcane_bolt, "Arcane"), "Fireball": (spell_fireball, "Fire"), "FrostNova": (spell_frost_nova, "Frost"),
    "Blink": (spell_blink, "Arcane"), "ChainLightning": (spell_chain_lightning, "Lightning"), "VoidRift": (spell_void_rift, "Void"),
    "ArcaneShield": (spell_arcane_shield, "Arcane"), "MeteorStorm": (spell_meteor, "Fire"),
    "NailSpray": (spell_nail_spray, "Physical"), "BoneReturn": (spell_bone_return, "Physical"), "HelpingHand": (spell_helping_hand, "Physical"),
    "CorpseFlies": (spell_corpse_flies, "Nature"), "BloodStream": (spell_blood_stream, "Physical"), "ShrillNote": (spell_shrill_note, "Arcane"),
    "CrimsonOath": (spell_crimson_oath, "Physical"), "GraspingRoots": (spell_grasping_roots, "Nature"), "TyrantStride": (spell_tyrant_stride, "Fire"),
    # Two attacks of one class with the same shape and element need two pictures. The rest has the picture of its shape.
    "LastCourtesy": (painted("Slam", "blood"), "Physical"), "CrimsonVerdict": (painted("Leap", "blood"), "Physical"),
    "RedRefusal": (painted("Guard", "blood"), "Physical"), "RedCrossing": (painted("Lunge", "blood"), "Physical"),
    "ReturnedHeirloom": (spell_thrown_sword, "Void"), "HeadOnAPlatter": (spell_thrown_shield, "Physical"), "LostCause": (spell_banner, "Arcane"),
    "SpecialDelivery": (lambda a: spell_knives(a, "steel", 4, 85), "Physical"), "MeltingEvidence": (lambda a: spell_knives(a, "frost", 3, 86), "Frost"),
    "Splinters": (lambda a: spell_knives(a, "nature", 5, 87), "Nature"),
}


def emblem(picture):
    """A spell picture of 16 as a small round medal, for the corner of a wand slot."""
    n = 16
    y, x = np.mgrid[0:n, 0:n] - 7.5
    r = np.hypot(x, y)
    out = picture.copy()
    out[r > 6.4] = (*px.RAMPS["gold"][4], 255)
    out[(r > 6.4) & (x + y < 0)] = (*px.RAMPS["gold"][6], 255)
    out[(r > 5.4) & (r <= 6.4)] = (*px.OUTLINE, 255)
    out[r > 7.4] = (*px.OUTLINE, 255)
    out[r > 8.3] = 0
    return out


def framed(a):
    """Darkens the rim, so that the picture sits inside its slot."""
    edge = np.minimum.reduce([a.X, a.Y, 32 - a.X, 32 - a.Y])
    a.add(-0.1 * np.clip(1 - edge / 2.2, 0, 1))
    return a.resolve(0.6)


def spell_icon(name, size=32):
    a = Art(size, units=32)
    SPELLS[name][0](a)
    return framed(a)


def element_icon(name, size=32):
    a = Art(size, units=32)
    ELEMENT_PAINTERS[name](a)
    return framed(a)


def generic_icon(element, shape, size=32):
    a = Art(size, units=32)
    SHAPE_PAINTERS[shape](a, RAMP[element])
    return framed(a)


def icon_for(spell, size=32):
    """The picture of a row of Spells.json: its own one, or the generic one for its element and shape."""
    if spell["Id"] in SPELLS:
        return spell_icon(spell["Id"], size)
    return generic_icon(spell.get("Element", "Arcane"), spell.get("Shape", "Projectile"), size)


def tear(size):
    """The glowing edge between two merged icons."""
    out = px.blank(size, size)
    for y in range(size):
        cut = seam(y, size)
        for x, colour in ((cut - 2, (90, 50, 30)), (cut - 1, (242, 226, 178)), (cut, (255, 255, 255)), (cut + 1, (210, 150, 70)), (cut + 2, (40, 20, 24))):
            if 0 <= x < size:
                out[y, x] = (*colour, 255)
    return out


def merge_icons(first, second):
    """One icon out of two: the first above a glowing diagonal tear, the second below it. FRPGArtPainter::SplitIcon does the same."""
    size = first.shape[0]
    out = first.copy()
    for y in range(size):
        cut = min(max(seam(y, size), 0), size)
        out[y, cut:] = second[y, cut:]
    return px.paste(out, tear(size), 0, 0)


def seam(y, size):
    """Where the tear crosses row y. A diagonal with small teeth."""
    return size - 1 - y + (0, 0, 1, 1, 0, 0, -1, -1)[y % 8]


def compose_spells(first, second, size=32):
    """Icon for a spell merged from two rows of Spells.json."""
    return merge_icons(icon_for(first, size), icon_for(second, size))


# --- items ----------------------------------------------------------------------------------------------------------

def item_potion(a, ramp):
    # Leaning flask, as if it had just been put down.
    c, s = np.cos(0.42), np.sin(0.42)
    U = (a.X - 14) * c + (a.Y - 20) * s
    V = -(a.X - 14) * s + (a.Y - 20) * c
    body = np.hypot(U, V) - 9.2
    neck = np.maximum(np.abs(U) - 3.0, np.abs(V + 11) - 5.5)
    flask = np.minimum(body, neck)
    a.put(flask, "glass", a.lit(flask, 2.4, 0.5, 0.8))
    inner = np.minimum(np.hypot(U, V) - 7.4, 99)
    level = (a.Y - 17.6) + 0.5 * np.sin(a.X * 0.9)
    a.put(inner, "glass", 0.22 + 0.02 * (20 - a.Y))
    a.put((inner < 0) & (level > 0), ramp, 0.66 - 0.035 * (a.Y - 18) - 0.02 * (a.X - 14) + 0.1 * (noise(a.X, a.Y, 6, 4) - 0.5))
    a.put((inner < 0) & (np.abs(level) < 0.6), ramp, 0.92)
    a.put(ellipse(a.X, a.Y, 10.4, 15.6, 1.2, 2.8, 0.6), "glass", 0.99)
    for x, y, r in ((16, 24, 0.9), (12, 22, 0.7), (17.5, 20.5, 0.6)):
        a.put(circle(a.X, a.Y, x, y, r), ramp, 0.98)
    a.put(np.maximum(np.abs(U) - 4.0, np.abs(V + 9.2) - 0.9), "gold", 0.68 - 0.06 * U)
    a.put(np.maximum(np.abs(U) - 3.9, np.abs(V + 15.4) - 1.1), "glass", 0.75 - 0.08 * U)
    a.put(np.maximum(np.abs(U) - 2.7, np.abs(V + 18) - 2.2), "cork", 0.62 - 0.12 * U + 0.2 * (noise(a.X, a.Y, 3, 1.5) - 0.5))


def item_coin(a):
    for x, y, r in ((21.5, 21.5, 7.4), (12, 13.5, 9.4)):
        d = circle(a.X, a.Y, x, y, r)
        a.put(d - 1, "xp", 0.0)
        a.solid(d, "xp", 1.8, 0.72, 0.45)
        a.solid(d + 2.4, "xp", 1.0, 0.68, -0.5)
    skull = np.minimum(ellipse(a.X, a.Y, 12, 12.4, 4.0, 3.7), box(a.X, a.Y, 10, 14, 14, 18, 0.6))
    a.put(skull, "xp", 0.96)
    for x in (10.3, 13.7):
        a.put(circle(a.X, a.Y, x, 13, 1.1), "xp", 0.3)


RARITIES = ["Common", "Uncommon", "Rare", "Epic", "Legendary"]


def gemstone(a, x, y, w, h, ramp):
    gem = np.abs(a.X - x) / w + np.abs(a.Y - y) / h - 1
    a.put(gem - 0.32, ramp, 0.12)
    a.put(gem, ramp, np.where(a.X + a.Y * 0.4 < x + y * 0.4, 0.82, 0.52) + 0.05 * (y - a.Y) / h)
    a.put(circle(a.X, a.Y, x - w * 0.25, y - h * 0.35, 0.75), ramp, 1.0)


def item_hat(a, rarity=2):
    cloth, metal = f"cloth{rarity}", ("leather", "copper", "steel", "gold", "gold")[rarity]
    cone = polygon(a.X, a.Y, [(7.5, 24), (11, 14), (15, 6.5), (22, 2.5), (27.5, 5.6), (22.4, 7), (22, 13), (25, 24)])
    a.put(cone, cloth, a.lit(cone, 6, 0.55, 0.75) - 0.12 * np.abs(np.sin(a.X * 0.7 + a.Y * 0.35)) ** 3)
    if rarity == 0:
        a.solid(polygon(a.X, a.Y, [(11, 10), (16, 9), (17, 13.6), (12.4, 14.6)]), "leather", 1, 0.6, 0.5)
    a.solid(polygon(a.X, a.Y, [(8.2, 21), (9.3, 17.4), (23.4, 17.4), (24.4, 21), (16, 23)]), "leather" if rarity < 3 else "dark", 1.4, 0.62, 0.5)
    a.solid(ellipse(a.X, a.Y, 16, 25, 14.4, 3.9), cloth, 2.6, 0.55, 0.8)
    a.put((ellipse(a.X, a.Y, 16, 23.6, 9.3, 2.2) < 0) & (a.Y > 23), cloth, 0.12)
    if rarity in (1, 2):
        a.solid(box(a.X, a.Y, 13.6, 16.8, 18.4, 21.8, 0.6), metal, 1.1, 0.7, 0.6)
        a.put(box(a.X, a.Y, 15, 18.2, 17, 20.4), "leather", 0.15)
    if rarity >= 3:  # eyes, or a jewel with a gold brim
        rim = np.maximum(np.abs(ellipse(a.X, a.Y, 16, 25, 13.9, 3.5)) - 0.5, 24.6 - a.Y)
        a.put(rim, "gold", 0.72)
        if rarity == 3:
            for x, y, r in ((12, 19, 2.0), (17.4, 18.6, 2.6), (21.6, 11.4, 1.7), (15.6, 11.6, 1.9)):
                a.put(circle(a.X, a.Y, x, y, r + 0.7), "dark", 0.0)
                a.put(circle(a.X, a.Y, x, y, r), "bone", 0.92)
                a.put(circle(a.X, a.Y, x - 0.2, y + 0.2, r * 0.5), "blood", 0.5)
        else:
            gemstone(a, 16, 18.6, 3.2, 4.2, "ember")
            for x in (10.4, 21.8):
                a.solid(circle(a.X, a.Y, x, 19.4, 1.3), "gold", 1.2, 0.7, 0.6)


def item_robe(a, rarity=2):
    cloth, metal = f"cloth{rarity}", ("wood", "copper", "steel", "gold", "gold")[rarity]
    d = polygon(a.X, a.Y, [(12, 3), (20, 3), (25, 6.4), (29.5, 18), (24.5, 20), (22.4, 14.5), (25.4, 29), (6.6, 29), (9.6, 14.5), (7.5, 20), (2.5, 18), (7, 6.4)])
    folds = 0.16 * np.sin(a.X * 1.25 + (a.Y - 14) * 0.05 * (a.X - 16)) * np.clip((a.Y - 9) / 8, 0, 1)
    a.put(d, cloth, a.lit(d, 3.4, 0.55, 0.7) + folds)
    a.put(polygon(a.X, a.Y, [(12.6, 3), (19.4, 3), (16, 12)]), cloth, 0.08)
    for pts in ([(12, 3), (16, 12.6)], [(20, 3), (16, 12.6)], [(16, 12.6), (16, 29)]):
        a.solid(segment(a.X, a.Y, *pts, 0.85), metal, 0.9, 0.66, 0.5)
    a.solid(polygon(a.X, a.Y, [(8.8, 14.6), (23.2, 14.6), (23.6, 17.6), (8.4, 17.6)]), "leather", 1.2, 0.6, 0.6)
    if rarity:
        a.solid(box(a.X, a.Y, 13.8, 13.8, 18.2, 18.4, 0.8), metal, 1, 0.72, 0.6)
        a.put((d < 0) & (a.Y > 26.8), metal, 0.5 + folds)
    else:
        a.put((d < 0) & (a.Y > 27 + 1.4 * np.sin(a.X * 1.7)), cloth, 0.1)
        a.solid(box(a.X, a.Y, 18.6, 20, 22.4, 24, 0.3), "leather", 1, 0.6, 0.5)
    if rarity >= 3:
        for x in (6.6, 25.4):  # shoulders
            a.solid(ellipse(a.X, a.Y, x, 7.6, 4.0, 2.8, 0.7 if x > 16 else -0.7), metal, 2, 0.6, 0.7)
    if rarity == 4:
        gemstone(a, 16, 16, 2.4, 3.0, "ember")
        for x in (3.4, 28.6):
            a.solid(segment(a.X, a.Y, (x, 6.6), (x + (1.6 if x > 16 else -1.6), 2.6), 1.0, 0.3), "gold", 1, 0.66, 0.6)


def item_ring(a, rarity=2):
    metal = ("copper", "steel", "gold", "iron", "gold")[rarity]
    stone = ("copper", "poison", "mana", "arcane", "ember")[rarity]
    ring = np.abs(ellipse(a.X, a.Y, 16, 20, 9.4, 9.0)) - (1.7 if rarity < 3 else 2.2)
    a.solid(ring, metal, 1.9, 0.6, 0.75)
    if rarity == 0:
        a.put((ring < -0.6) & (np.sin(np.arctan2(a.Y - 20, a.X - 16) * 14) > 0.3), metal, 0.3)
        a.solid(circle(a.X, a.Y, 16, 10.6, 2.6), metal, 2, 0.66, 0.6)
        return
    for x in (11.4, 20.6):
        a.solid(polygon(a.X, a.Y, [(x - 1.8, 8), (x + 1.8, 8), (x + 1, 13.4), (x - 1, 13.4)]), metal, 1.2, 0.62, 0.6)
    if rarity >= 3:
        for side in (-1, 1):
            a.solid(polyline(a.X, a.Y, curve([(16 + side * 6, 12), (16 + side * 12, 9), (16 + side * 9.6, 2.6)]), 1.4, 0.4), "bone" if rarity == 3 else "gold", 1.2, 0.64, 0.6)
    gem = polygon(a.X, a.Y, [(12, 3), (20, 3), (23, 7), (16, 14.5), (9, 7)])
    a.put(gem - 0.9, metal, 0.15)
    a.put(gem, stone, np.where(a.X < 16, 0.74, 0.46) + 0.25 * ((a.Y < 7) & (np.abs(a.X - 16) < 3.4)))
    a.put(circle(a.X, a.Y, 13.4, 5, 0.9), stone, 1.0)


def mat_gland(a):
    d = np.minimum.reduce([circle(a.X, a.Y, 12, 19, 8.4), circle(a.X, a.Y, 21.4, 20.4, 7.2), circle(a.X, a.Y, 17.6, 12, 6.6)])
    a.put(d, "poison", a.lit(d, 5, 0.52, 0.7) + 0.14 * (noise(a.X, a.Y, 3, 4) - 0.5))
    for x, y, r in ((12, 21, 2.2), (20, 22, 1.6), (21, 14, 1.4)):
        a.put(np.abs(circle(a.X, a.Y, x, y, r)) - 0.4, "poison", 0.3)
    a.put(ellipse(a.X, a.Y, 11.4, 13, 2.8, 1.5, -0.6), "poison", 1.0)


def mat_knuckles(a):
    for p, q, r in (((5, 24), (14, 27), 1.9), ((20, 27), (27, 20), 1.9), ((8, 14), (19, 20), 2.1), ((15, 11), (25, 7), 1.9)):
        d = np.minimum.reduce([segment(a.X, a.Y, p, q, r * 0.72), circle(a.X, a.Y, *p, r * 1.35), circle(a.X, a.Y, *q, r * 1.35)])
        a.put(d - 0.8, "bone", 0.05)
        a.solid(d, "bone", 1.8, 0.66, 0.6)
    a.solid(circle(a.X, a.Y, 25, 8, 1.4), "blood", 1.2, 0.5, 0.5)


def mat_cube(a):
    top, left, right = [(16, 5), (27, 10), (16, 15.5), (5, 10)], [(5, 10), (16, 15.5), (16, 28), (5, 22)], [(16, 15.5), (27, 10), (27, 22), (16, 28)]
    swirl = 0.16 * (noise(a.X, a.Y, 13, 3) - 0.5)
    a.put(polygon(a.X, a.Y, top), "blood", 0.82 + swirl)
    a.put(polygon(a.X, a.Y, left), "blood", 0.58 + swirl)
    a.put(polygon(a.X, a.Y, right), "blood", 0.36 + swirl)
    a.put(segment(a.X, a.Y, (7, 10.6), (16, 15), 0.4), "blood", 0.99)
    a.put(ellipse(a.X, a.Y, 13, 9.4, 2.4, 0.8), "blood", 1.0)
    a.solid(ellipse(a.X, a.Y, 24, 28, 4.2, 1.4), "gore", 1.2, 0.6, 0.5)


def mat_sinew(a):
    for i, (p, r) in enumerate((([(5, 27), (6, 9), (20, 24), (26, 4)], 1.5), ([(4, 18), (17, 30), (12, 4), (28, 13)], 1.4), ([(9, 29), (24, 27), (12, 13), (19, 4)], 1.2))):
        d = polyline(a.X, a.Y, curve(p, 22), r)
        a.put(d - 0.7, "flesh", 0.05)
        a.put(d, "flesh", a.lit(d, r, 0.62 - i * 0.05, 0.6))


def mat_eye(a):
    for p in ([(18, 24), (22, 30), (28, 26)], [(16, 25), (16, 31), (21, 31)], [(20, 23), (27, 24), (29, 19)]):
        a.solid(polyline(a.X, a.Y, curve(p), 1.2, 0.5), "blood", 1.1, 0.58, 0.6)
    d = circle(a.X, a.Y, 14.6, 14.6, 10.8)
    a.put(d, "bone", a.lit(d, 9, 0.78, 0.5))
    for i in range(9):
        t = i * 0.7 + 0.2
        p = [(14.6 + 10.4 * np.cos(t), 14.6 + 10.4 * np.sin(t)), (14.6 + 7.4 * np.cos(t + 0.2), 14.6 + 7.4 * np.sin(t + 0.2))]
        a.put((polyline(a.X, a.Y, p, 0.45, 0.2) < 0) & (d < 0), "blood", 0.62)
    a.put(circle(a.X, a.Y, 12.8, 13.4, 5.2), "mana", 0.3)
    a.put(circle(a.X, a.Y, 12.8, 13.4, 4.4), "mana", 0.62 + 0.16 * np.sin(np.arctan2(a.Y - 13.4, a.X - 12.8) * 9))
    a.put(circle(a.X, a.Y, 12.8, 13.4, 2.1), "dark", 0.05)
    a.put(circle(a.X, a.Y, 10.8, 11.2, 1.2), "bone", 1.0)


def mat_tongue(a):
    d = polyline(a.X, a.Y, curve([(6, 7), (18, 2), (22, 16), (17, 26)]), 3.6, 4.6)
    a.put(d, "flesh", a.lit(d, 4, 0.55, 0.65) + 0.16 * (noise(a.X, a.Y, 5, 1.3, 1) - 0.5))
    a.put(polyline(a.X, a.Y, curve([(9, 7), (17, 5), (19.6, 16), (17, 25)]), 0.45), "flesh", 0.3)
    a.solid(ellipse(a.X, a.Y, 6, 7.6, 2.4, 4.2, 0.3), "blood", 2, 0.55, 0.6)
    a.put(ellipse(a.X, a.Y, 15, 26, 1.0, 1.8, 0.3), "flesh", 0.99)


def mat_liver(a):
    d = polygon(a.X, a.Y, curve([(3, 18), (3, 5), (20, 4), (30, 11)], 14) + curve([(30, 11), (30, 17), (20, 17), (17, 24)], 10) + curve([(17, 24), (9, 31), (3, 26), (3, 18)], 10))
    a.put(d, "gore", a.lit(d, 5, 0.6, 0.85) + 0.14 * (noise(a.X, a.Y, 8, 4) - 0.5))
    a.put(ellipse(a.X, a.Y, 11, 11.4, 3.6, 1.3, -0.35), "flesh", 0.9)
    a.solid(polyline(a.X, a.Y, curve([(18, 15), (24, 20), (22, 27)]), 1.1, 0.7), "poison", 1, 0.6, 0.6)


def mat_tooth(a):
    d = polygon(a.X, a.Y, [(7, 8), (11, 4), (16, 6), (21, 4), (25.5, 8), (25, 16), (22.6, 28), (19.4, 28), (17.6, 20), (14.4, 20), (12.4, 28), (9.4, 28), (7, 16)])
    a.solid(d, "bone", 4, 0.7, 0.6)
    a.put(ellipse(a.X, a.Y, 16, 15.4, 2.8, 3.8), "blood", 0.12)
    a.put(ellipse(a.X, a.Y, 16, 17.4, 1.8, 1.4), "blood", 0.6)
    for x in (11.4, 20.6):
        a.put(ellipse(a.X, a.Y, x, 10, 1.4, 1.7), "dark", 0.05)
    a.solid(ellipse(a.X, a.Y, 10.8, 28, 2.2, 1.4), "blood", 1, 0.55, 0.5)


def mat_heart(a):
    d = np.minimum.reduce([circle(a.X, a.Y, 11.4, 14, 7), circle(a.X, a.Y, 20.6, 13.6, 6.6), polygon(a.X, a.Y, [(4.6, 15.6), (27, 15), (17.4, 30)])])
    for p, m in (([(13, 10), (11, 2), (17, 1.6)], "blood"), ([(19, 9), (20, 3), (26, 3)], "mana"), ([(16, 9), (16.4, 4), (15.6, 1)], "blood")):
        a.solid(polyline(a.X, a.Y, curve(p), 1.9, 1.5), m, 1.6, 0.55, 0.6)
    a.put(d - 0.6, "blood", 0.08)
    a.put(d, "blood", a.lit(d, 6, 0.55, 0.7) + 0.12 * (noise(a.X, a.Y, 7, 4) - 0.5))
    for p in ([(17, 10), (13, 17), (17, 27)], [(14.6, 16), (10, 19), (9.6, 23)], [(15, 18), (20, 19), (21.4, 15)]):
        a.put(polyline(a.X, a.Y, curve(p), 0.6, 0.3), "blood", 0.28)
    a.put(ellipse(a.X, a.Y, 9, 11.4, 2.4, 1.4, -0.7), "blood", 0.98)


def mat_bottle(a):
    d = np.minimum(box(a.X, a.Y, 8, 11, 24, 29, 3), box(a.X, a.Y, 12.6, 5, 19.4, 13, 0.6))
    a.solid(d, "glass", 2.2, 0.48, 0.8)
    a.put(box(a.X, a.Y, 9.8, 13, 22.2, 27.4, 2), "arcane", 0.16)
    x, y = a.X - 16, a.Y - 20
    mist = 0.5 + 0.5 * np.sin(2 * np.arctan2(y, x) + np.hypot(x, y) * 1.1)
    a.put(box(a.X, a.Y, 9.8, 13, 22.2, 27.4, 2) + 0.4, "arcane", 0.2 + 0.5 * mist * np.clip(1.3 - np.hypot(x, y) / 7, 0, 1))
    a.put(ellipse(a.X, a.Y, 16, 19.6, 2.8, 3.4), "arcane", 0.95)
    for ex in (14.9, 17.3):
        a.put(ellipse(a.X, a.Y, ex, 19, 0.7, 0.9), "arcane", 0.1)
    a.put(ellipse(a.X, a.Y, 16, 21.6, 0.8, 1.0), "arcane", 0.1)
    a.solid(box(a.X, a.Y, 12.8, 1.8, 19.2, 6.4, 0.8), "cork", 1.4, 0.55, 0.6)
    a.put(segment(a.X, a.Y, (10.6, 15), (10.6, 23), 0.5), "glass", 0.95)


ITEMS = {
    "Gold": item_coin,
    "HealthPotion": lambda a: item_potion(a, "blood"), "ManaPotion": lambda a: item_potion(a, "mana"),
    "FuryPotion": lambda a: item_potion(a, "ember"), "ResolvePotion": lambda a: item_potion(a, "gold"), "EnergyPotion": lambda a: item_potion(a, "poison"),
    "MatSlimeGland": mat_gland, "MatKnuckleBones": mat_knuckles, "MatBloodThimble": mat_cube, "MatStringySinew": mat_sinew,
    "MatStaringEye": mat_eye, "MatPickledTongue": mat_tongue, "MatWarmLiver": mat_liver, "MatScreamingTooth": mat_tooth,
    "MatBeatingHeart": mat_heart, "MatBottledLastWords": mat_bottle,
}

for kind, painter in (("Hat", item_hat), ("Robe", item_robe), ("Ring", item_ring)):
    for level, rarity in enumerate(RARITIES):
        ITEMS[f"{kind}_{rarity}"] = lambda a, painter=painter, level=level: painter(a, level)


def rarity_glow(rarity, size=32):
    """Ground behind an item, in the colour of its rarity."""
    a = Art(size, units=32)
    r = np.hypot(a.X - 16, a.Y - 17) / 20
    level = RARITIES.index(rarity)
    ramp = ("dark", "nature", "mana", "arcane", "ember")[level]
    a.put(np.ones(a.X.shape, bool), ramp, (0.62 if level == 0 else 0.3 + 0.03 * level) * np.clip(1 - r, 0, 1) + (0.2 if level == 0 else 0.1) + 0.12 * (noise(a.X, a.Y, 5, 6) - 0.5))
    if level == 4:
        t = np.arctan2(a.Y - 17, a.X - 16)
        a.add(0.08 * np.clip(np.cos(t * 10), 0, 1) * np.clip(1.1 - r, 0, 1))
    return a.resolve(0.9)


def item_icon(name, size=32):
    a = Art(size, units=32)
    ITEMS[name](a)
    return a.resolve(0.45, outline=True)


# --- status effects -------------------------------------------------------------------------------------------------

def status_burning(a):
    for i, p in enumerate(([(16, 32), (4, 27), (5, 17), (10, 11), (12, 15), (15, 0), (24, 10), (28, 20), (26, 28)],
                           [(16, 32), (9, 27), (11, 20), (15, 12), (21, 20), (22, 28)], [(16, 32), (13, 27), (16, 20), (20, 27)])):
        a.put(polygon(a.X, a.Y, p), "fire", (0.5, 0.72, 0.94)[i])


def status_chilled(a):
    for i in range(6):
        t = i * np.pi / 3 + np.pi / 6
        c, s = np.cos(t), np.sin(t)
        a.put(segment(a.X, a.Y, (16, 16), (16 + 14 * c, 16 + 14 * s), 1.5), "frost", 0.75)
        for side in (-1, 1):
            q = t + side * np.pi / 3.2
            a.put(segment(a.X, a.Y, (16 + 7.5 * c, 16 + 7.5 * s), (16 + 7.5 * c + 5 * np.cos(q), 16 + 7.5 * s + 5 * np.sin(q)), 1.2), "frost", 0.6)
    a.put(circle(a.X, a.Y, 16, 16, 3), "frost", 0.98)


def status_shocked(a):
    d = polygon(a.X, a.Y, [(19, 1), (6, 18), (14, 18), (9, 31), (27, 12.6), (18, 12.6), (25, 1)])
    a.put(d, "lightning", 0.98 - 0.02 * a.X)


def status_poisoned(a):
    d = np.minimum(circle(a.X, a.Y, 16, 20, 10), polygon(a.X, a.Y, [(16, 1), (24, 15), (8, 15)]))
    a.solid(d, "poison", 6, 0.6, 0.7)
    for x in (12.4, 19.6):
        a.put(circle(a.X, a.Y, x, 19, 2.3), "poison", 0.05)
    a.put(box(a.X, a.Y, 13, 24, 19, 26), "poison", 0.05)


def status_bleeding(a):
    for x, y, r in ((12, 20, 8.4), (24, 24, 5)):
        d = np.minimum(circle(a.X, a.Y, x, y, r), polygon(a.X, a.Y, [(x, y - r * 2.2), (x + r * 0.86, y - r * 0.5), (x - r * 0.86, y - r * 0.5)]))
        a.put(d - 1.2, "blood", 0.08)
        a.solid(d, "blood", 5, 0.62, 0.7)
    a.put(ellipse(a.X, a.Y, 9, 18, 1.4, 2.6), "blood", 1.0)


def status_shielded(a):
    d = polygon(a.X, a.Y, shield_outline(16, 3, 12, 27))
    a.solid(d, "lightning", 2.4, 0.62, 0.7)
    a.put(d + 4, "lightning", np.where(a.X < 16, 0.55, 0.35))


def status_cursed(a):
    d = np.minimum(ellipse(a.X, a.Y, 16, 13, 12, 11), box(a.X, a.Y, 9.6, 18, 22.4, 29, 1.5))
    a.solid(d, "arcane", 6, 0.62, 0.6)
    for x in (11, 21):
        a.put(circle(a.X, a.Y, x, 14.6, 3.3), "arcane", 0.04)
    for x in (13, 16, 19):
        a.put(box(a.X, a.Y, x - 0.7, 24, x + 0.7, 30), "arcane", 0.08)


STATUSES = {"Burning": status_burning, "Chilled": status_chilled, "Shocked": status_shocked, "Poisoned": status_poisoned,
            "Bleeding": status_bleeding, "Shielded": status_shielded, "Cursed": status_cursed}


def status_icon(name, size=14):
    a = Art(size - 2, units=32)
    STATUSES[name](a)
    return px.add_outline(np.pad(a.resolve(0.3), ((1, 1), (1, 1), (0, 0))))
