"""Small drawing kit for pixel-art effects: noise, puffs, lines, facets and colour ramps. Numpy and Pillow only.

A frame is a dictionary of square float maps:
    heat   0 to 1, position on the colour ramp. 0 is the dark edge, 1 the white-hot core.
    mix    0 draws with the first element's ramp, 1 with the second one
    alpha  coverage
"""

import numpy as np

SHADES = 16

# Colour ramps from dark to hot. Hues shift along each ramp, as a painter would do: cold shadows, warm lights or the reverse.
# The order is the order of ERPGFXRamp in Source/RPG/FX/RPGFXTypes.h.
RAMPS = {
    "Arcane": ("120a3a", "2c1580", "5a28d8", "8f4bff", "c98cff", "ffe2ff"),
    "Fire": ("1d0a12", "5a1010", "b52a08", "f56a0c", "ffb52e", "fffbd0"),
    "Frost": ("0a1a48", "12479c", "1f86dc", "58c4fa", "b0f0ff", "fbffff"),
    "Lightning": ("0c1450", "1a3cc0", "2f7cff", "62c0ff", "b8f0ff", "ffffff"),
    "Nature": ("0b1f14", "1a4a1c", "3f8a1a", "86c826", "d4f05a", "fdffd2"),
    "Void": ("05020c", "1a0636", "4a0c78", "9a1cc0", "ee4ce0", "ffd0ff"),
    "Physical": ("17131c", "3a3340", "6e6468", "a89a8c", "dccfb0", "fffbe8"),
    "Blood": ("16020a", "4a0414", "980a1c", "e02030", "ff6a62", "ffe0d0"),
    "Bone": ("2a0f1c", "5e2a34", "9c5a50", "d49a7c", "f4d4b0", "fff8e6"),
    "Smoke": ("0c0a12", "1c1922", "302b36", "4a434c", "6c6266", "958a86"),
    "Rock": ("0d0a10", "231c24", "40353a", "655650", "8e7c6a", "beae92"),
    "Bark": ("0e0a0c", "27181a", "46291f", "6c4429", "966a3c", "c8a062"),
    "Ice": ("123066", "1f5cae", "3f96e0", "7ccaf6", "c4eeff", "ffffff"),
    "Gold": ("2a0f10", "6e2c10", "c0701c", "f4b440", "ffe28a", "fffbe0"),
    "Danger": ("22030a", "6a0a10", "c81c12", "ff4a1e", "ff9a4a", "fff0c0"),
    "White": ("101018", "3a3c4c", "74788c", "aeb4c4", "e0e6ee", "ffffff"),
}


def ramp_table():
    """One row of sRGB colours per ramp."""
    rows = []
    for stops in RAMPS.values():
        keys = np.array([[int(s[i:i + 2], 16) for i in (0, 2, 4)] for s in stops], dtype=np.float32) / 255
        at = np.linspace(0, len(stops) - 1, SHADES)
        low = np.minimum(at.astype(int), len(stops) - 2)
        rows.append(keys[low] + (keys[low + 1] - keys[low]) * (at - low)[:, None])
    return np.array(rows, dtype=np.float32)


# Fields

def grid(size):
    """x to the right and y down, both from -1 to 1 at pixel centres."""
    a = (np.arange(size) + 0.5) / size * 2 - 1
    return np.meshgrid(a, a)


def smooth(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0, 1)
    return t * t * (3 - 2 * t)


class Noise:
    """Smooth random field that repeats every `period` cells in all three directions."""

    def __init__(self, seed, period=16):
        self.period = period
        self.table = np.random.default_rng(seed).random((period, period, period), dtype=np.float32)

    def __call__(self, x, y, t=0.0):
        p = self.period
        x, y, t = np.broadcast_arrays(np.asarray(x, np.float32), np.asarray(y, np.float32), np.asarray(t, np.float32))
        cells, parts = [], []
        for v in (x, y, t):
            f = np.floor(v)
            r = v - f
            cells.append(f.astype(int))
            parts.append(r * r * (3 - 2 * r))
        total = 0
        for i in (0, 1):
            for j in (0, 1):
                for k in (0, 1):
                    weight = (parts[0] if i else 1 - parts[0]) * (parts[1] if j else 1 - parts[1]) * (parts[2] if k else 1 - parts[2])
                    total = total + weight * self.table[(cells[2] + k) % p, (cells[1] + j) % p, (cells[0] + i) % p]
        return total

    def fbm(self, x, y, t=0.0, octaves=3):
        total, size, scale = 0, 0, 1.0
        for i in range(octaves):
            total = total + self(x * 2 ** i + 5.3 * i, y * 2 ** i + 2.1 * i, t * 2 ** i) * scale
            size += scale
            scale *= 0.5
        return total / size


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32) / 16 + 1 / 32


def bayer(size):
    return np.tile(BAYER, (size // 4 + 1, size // 4 + 1))[:size, :size]


# Frames

def blank(size):
    return {k: np.zeros((size, size), np.float32) for k in ("heat", "mix", "alpha")}


def finish(frame, levels=10, dither=0.45, edge=0.5, soft=False):
    """Hard edges and few shades. Dither only breaks up the steps between neighbouring shades."""
    size = frame["heat"].shape[0]
    threshold = bayer(size)
    if soft:
        # Glows fade out in dithered steps instead of a smooth gradient.
        steps = 5
        frame["alpha"] = np.floor(np.clip(frame["alpha"], 0, 1) * steps + threshold) / steps
    else:
        frame["alpha"] = (frame["alpha"] >= edge).astype(np.float32)
    heat = np.clip(frame["heat"], 0, 1) * (levels - 1)
    frame["heat"] = np.clip(np.floor(heat + 0.5 + (threshold - 0.5) * dither), 0, levels - 1) / (levels - 1)
    frame["mix"] = (frame["mix"] > threshold * 0.6 + 0.2).astype(np.float32)
    return frame


def put(frame, mask, heat, mix=0.0):
    """Paints over what is there."""
    frame["heat"] = np.where(mask, heat, frame["heat"])
    frame["mix"] = np.where(mask, mix, frame["mix"])
    frame["alpha"] = np.where(mask, 1.0, frame["alpha"])


def brighten(frame, mask, heat, mix=None):
    """Paints only where the new colour is hotter."""
    hotter = mask & ((heat > frame["heat"]) | (frame["alpha"] < 0.5))
    frame["heat"] = np.where(hotter, heat, frame["heat"])
    frame["alpha"] = np.where(mask, 1.0, frame["alpha"])
    if mix is not None:
        frame["mix"] = np.where(hotter, mix, frame["mix"])


def outline(frame, heat=0.0, mix=0.0, holes=True):
    """A one pixel dark line around the shape."""
    a = frame["alpha"] >= 0.5
    grown = a.copy()
    grown[1:] |= a[:-1]
    grown[:-1] |= a[1:]
    grown[:, 1:] |= a[:, :-1]
    grown[:, :-1] |= a[:, 1:]
    put(frame, grown & ~a, heat, mix)


def segment(x, y, a, b):
    """Distance to the segment a-b and the position along it from 0 to 1."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
    return np.hypot(x - a[0] - t * dx, y - a[1] - t * dy), t


LIGHT = np.array([-0.45, -0.72, 0.53])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def puff(frame, x, y, cx, cy, radius, base, contrast, mix=0.0, ragged=0.0, wobble=None):
    """One billow of smoke or fire, shaded as a ball lit from the upper left, painted over the others."""
    dx, dy = (x - cx) / radius, (y - cy) / radius
    d = np.hypot(dx, dy)
    if wobble is not None:
        d = d + (wobble - 0.5) * ragged
    inside = d < 1
    nz = np.sqrt(np.clip(1 - d * d, 0, 1))
    light = dx * LIGHT[0] + dy * LIGHT[1] + nz * LIGHT[2]
    put(frame, inside, np.clip(base + contrast * light, 0, 1), mix)


# Solid shapes seen by the game camera, which never turns. It looks 33 degrees down in the courtyard and 42 in the older lands.

PITCH = np.radians(35)
RIGHT = np.array([0, 1, 0.0])
UP = np.array([np.sin(PITCH), 0, np.cos(PITCH)])
TOWARDS = np.array([-np.cos(PITCH), 0, np.sin(PITCH)])


def project(points, scale, origin):
    """World X up the screen, Y right, Z up. Returns screen x, screen y (down) and nearness."""
    p = np.atleast_2d(points)
    return np.stack([origin[0] + p @ RIGHT * scale, origin[1] - p @ UP * scale, p @ TOWARDS], axis=1)


def triangle(depth, x, y, corners):
    """Mask of the pixels of a screen triangle that are nearer than `depth`, and its barycentric weights."""
    (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = corners
    area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    if abs(area) < 1e-9:
        return np.zeros_like(depth, bool), None
    w1 = ((x - x0) * (y2 - y0) - (x2 - x0) * (y - y0)) / area
    w2 = ((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)) / area
    w0 = 1 - w1 - w2
    z = w0 * z0 + w1 * z1 + w2 * z2
    mask = (w0 >= 0) & (w1 >= 0) & (w2 >= 0) & (z > depth)
    depth[mask] = z[mask]
    return mask, (w0, w1, w2)


def crystal(frame, depth, x, y, base, axis, length, width, scale, origin, turn, grain, sides=6, mix=0.0):
    """A six-sided crystal with a slanted point. Every facet has its own brightness, streaks and a bright ridge."""
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    side = np.cross(axis, [0.3, 1.0, 0.1])
    side /= np.linalg.norm(side)
    other = np.cross(axis, side)
    ring = []
    for i in range(sides):
        a = turn + 2 * np.pi * i / sides
        ring.append(np.cos(a) * side + np.sin(a) * other)
    base = np.asarray(base, float)
    low = [base + r * width * 0.72 for r in ring]
    shoulder = [base + axis * length * (0.52 + 0.1 * np.sin(turn * 3 + i * 2.4)) + r * width for i, r in enumerate(ring)]
    tip = base + axis * length + ring[1] * width * 0.12
    for i in range(sides):
        j = (i + 1) % sides
        normal = ring[i] + ring[j]
        normal /= np.linalg.norm(normal)
        if normal @ TOWARDS < -0.25:
            continue
        light = normal @ (np.array([0.35, -0.62, 0.7]))
        facet = 0.45 + 0.42 * light
        for corners, along in (((low[i], low[j], shoulder[j]), (0, 0, 0.6)), ((low[i], shoulder[j], shoulder[i]), (0, 0.6, 0.6)),
                               ((shoulder[i], shoulder[j], tip), (0.6, 0.6, 1.0))):
            screen = project(np.array(corners), scale, origin)
            mask, weights = triangle(depth, x, y, screen)
            if weights is None or not mask.any():
                continue
            t = sum(w * a for w, a in zip(weights, along))
            top = along[2] == 1.0
            # Clear and deep in the middle, white at the tip and frosted at the foot.
            heat = facet + (0.22 if top else 0.0) * (0.3 + light) + 0.42 * np.clip(t - 0.72, 0, 1) / 0.28 * 0.8 + 0.3 * np.clip(0.2 - t, 0, 1) / 0.2
            streak = grain(x * 5 + i * 3.1 + t * 2, y * 5 - t * 5 + i, turn)
            heat = heat + (streak - 0.5) * 0.2
            put(frame, mask, np.clip(heat, 0.08, 1), mix)
        # Ridge between two facets
        for a, b in ((low[j], shoulder[j]), (shoulder[j], tip)):
            s = project(np.array([a, b]), scale, origin)
            d, t = segment(x, y, s[0, :2], s[1, :2])
            near = s[0, 2] + (s[1, 2] - s[0, 2]) * t + 0.02
            line = (d < 1.1 / x.shape[0]) & (near >= depth - 0.03) & (frame["alpha"] > 0.5)
            brighten(frame, line, np.full_like(d, 0.95 if light > 0.1 else 0.62), mix)
