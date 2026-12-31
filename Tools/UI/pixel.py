"""A tiny painter for pixel art.

Shapes are painted several times larger than the sprite as (material, light) pairs. Resolving picks the material that
covers most of each pixel and turns its light into one step of a hand-picked colour ramp, with a little ordered
dithering. That gives clean edges, few colours and one light direction, like sprites that were drawn by hand.
"""

import numpy as np
from PIL import Image

SS = 6
LIGHT = np.array([-0.52, -0.66, 0.54])
LIGHT = LIGHT / np.linalg.norm(LIGHT)

# Dark to light. Shadows lean to violet and red, lights to yellow or cyan.
RAMPS = {
    "gold": "140c12 2a1a19 473020 6b4a2a 8d6a3b b08d53 d2b67a f2e2b2",
    "iron": "0c0b12 181823 272836 3a3d4c 545967 7a818c a9b0b4 dfe3dc",
    "dark": "08070c 0e0d15 15141e 1d1c29 272635 34334a",
    "blood": "18040b 330612 560a18 820f1c ad1a22 d2322c ec5c43 ff9d7a",
    "gore": "1a0306 3a060a 5f0a0e 86100f a91b14 c93022",
    "mana": "050920 0a1644 102a72 1a49a8 2a72d6 4b9ff0 89cbfc d6f3ff",
    "xp": "120a18 2c1430 54224a 86395a ba5f58 e09553 f6cb6a fff3b8",
    "fire": "110609 2b090d 58100c 92220b c9430e f07518 fcad35 ffe078 fffbe0",
    "arcane": "0a0618 1b0d3b 361568 5b219e 8737cc b75eec dd96fb f5d2ff ffffff",
    "frost": "050c1a 0a2036 113c57 1d6480 3893ab 6cc4d2 b0e9ec ecffff ffffff",
    "lightning": "05071c 0c1342 172579 294aba 4782ec 80b9fc c2e6ff ffffff",
    "nature": "070f0c 10230f 1e4116 37651b 5a8c24 8ab636 c1db61 f2f7b2",
    "void": "07030d 180622 310a40 510e5b 7d176d b02e82 de5e9b ffa8bf fff0ee",
    "steel": "0b0a12 1c1a28 353344 575768 80838f aeb3b6 dadfd8 ffffff",
    "bone": "1c1114 3b2826 63493c 8f7458 bca37a dfcfa2 f8f1d2",
    "cloth": "080818 10112c 1a1d49 28306c 3b4c93 5776b7 86a9d8",
    "leather": "150b0d 2b1614 48271c 6c3f28 946038 bd8a52",
    "wood": "140c0e 2a1917 46291e 684229 8d6238 b48b53",
    "rock": "0d090f 1d161d 31262b 4a3a3b 67534c 8a7362",
    "flesh": "22080f 47111b 74212a a03c3c c9655a e89a83 ffd2b6",
    "glass": "0f1220 222a40 3f4d66 6e8296 a7bcc4 e4f3ee",
    "poison": "0a1008 18290c 2c4a10 487216 6e9e20 a2cb3e dcf08a",
    # Cloth by rarity.
    "cloth0": "110d0f 2a2224 473a36 6b5848 8e785e b39d7c d4c29c",
    "cloth1": "08110c 12261a 1f4427 346735 56904a 86b968 bfe09a",
    "cloth2": "080818 10112c 1a1d49 28306c 3b4c93 5776b7 86a9d8",
    "cloth3": "0d0618 1b0d34 321a58 4c2c80 6d48a8 9674cc c8aef0",
    "cloth4": "14050a 330a14 5a1220 861c28 b53634 dc6a4c f6b07a",
    "copper": "160a0c 341611 5c2a1b 8c4527 bb6a39 dd9a5e f6d0a0",
    "ember": "1c0a08 4a160a 86300c c65e12 f09428 ffca5c fff2b4",
    "cork": "2a1712 5a3620 8e6034 c0925a",
}
RAMPS = {k: np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in v.split()], np.uint8) for k, v in RAMPS.items()}
NAMES = list(RAMPS)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47
OUTLINE = (11, 7, 12)


# --- distance fields, negative inside -------------------------------------------------------------------------------

def circle(X, Y, cx, cy, r):
    return np.hypot(X - cx, Y - cy) - r


def ellipse(X, Y, cx, cy, rx, ry, angle=0.0):
    c, s = np.cos(angle), np.sin(angle)
    u, v = (X - cx) * c + (Y - cy) * s, -(X - cx) * s + (Y - cy) * c
    return (np.hypot(u / rx, v / ry) - 1) * min(rx, ry)


def box(X, Y, x0, y0, x1, y1, r=0.0):
    dx = np.abs(X - (x0 + x1) / 2) - (x1 - x0) / 2 + r
    dy = np.abs(Y - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    return np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - r


def segment(X, Y, a, b, ra=0.0, rb=None):
    rb = ra if rb is None else rb
    ax, ay, bx, by = *a, *b
    dx, dy = bx - ax, by - ay
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
    return np.hypot(X - ax - t * dx, Y - ay - t * dy) - (ra + (rb - ra) * t)


def polyline(X, Y, points, ra=0.0, rb=None):
    rb = ra if rb is None else rb
    n = len(points) - 1
    d = np.full(X.shape, 1e9)
    for i in range(n):
        d = np.minimum(d, segment(X, Y, points[i], points[i + 1], ra + (rb - ra) * i / n, ra + (rb - ra) * (i + 1) / n))
    return d


def curve(points, steps=18):
    """Quadratic or cubic bezier as a list of points."""
    t = np.linspace(0, 1, steps)[:, None]
    p = [np.array(q, float) for q in points]
    while len(p) > 1:
        p = [p[i] * (1 - t) + p[i + 1] * t for i in range(len(p) - 1)]
    return [tuple(q) for q in p[0]]


def polygon(X, Y, points):
    d = np.full(X.shape, 1e9)
    inside = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
        d = np.minimum(d, segment(X, Y, (ax, ay), (bx, by)))
        if ay != by:
            crosses = (ay > Y) != (by > Y)
            inside ^= crosses & (X < (bx - ax) * (Y - ay) / (by - ay) + ax)
    return np.where(inside, -d, d)


# --- noise ----------------------------------------------------------------------------------------------------------

def noise(X, Y, seed, scale=1.0, octaves=3):
    """Smooth value noise, roughly 0 to 1."""
    total, weight, amplitude = np.zeros(X.shape), 0.0, 1.0
    for octave in range(octaves):
        grid = np.random.default_rng(seed * 101 + octave).random((64, 64))
        u, v = X / scale * 2 ** octave, Y / scale * 2 ** octave
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - i, v - j
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        g = lambda a, b: grid[(j + b) % 64, (i + a) % 64]
        total += amplitude * ((g(0, 0) * (1 - fu) + g(1, 0) * fu) * (1 - fv) + (g(0, 1) * (1 - fu) + g(1, 1) * fu) * fv)
        weight += amplitude
        amplitude *= 0.5
    return total / weight


class Art:
    """A sprite of width by height pixels. Coordinates run from 0 to units along the width."""

    def __init__(self, width, height=None, units=None):
        height = height or width
        self.w, self.h = width, height
        self.scale = width / (units or width)
        x = (np.arange(width * SS) + 0.5) / SS / self.scale
        y = (np.arange(height * SS) + 0.5) / SS / self.scale
        self.X, self.Y = np.meshgrid(x, y)
        self.mat = np.full(self.X.shape, -1)
        self.val = np.zeros(self.X.shape)

    def put(self, mask, ramp, value):
        """Mask is a boolean array or a distance field. Value is the light, from 0 to 1."""
        mask = mask if mask.dtype == bool else mask < 0
        self.mat[mask] = NAMES.index(ramp)
        self.val[mask] = np.broadcast_to(value, self.X.shape)[mask]
        return self

    def add(self, amount, mask=None):
        amount = np.broadcast_to(amount, self.X.shape)
        if mask is None:
            self.val += amount
        else:
            mask = mask if mask.dtype == bool else mask < 0
            self.val[mask] += amount[mask]
        return self

    def lit(self, distance, bevel=2.0, base=0.5, gain=0.55):
        """Light on a pillow-shaped solid whose edge is where distance is 0."""
        k = np.clip(-distance / bevel, 0, 1)
        height = np.sqrt(1 - (1 - k) ** 2) * bevel
        return self.lit_height(height, base, gain)

    def lit_height(self, height, base=0.5, gain=0.55):
        step = 1 / SS / self.scale
        gy, gx = np.gradient(height, step)
        n = np.stack([-gx, -gy, np.ones_like(gx)])
        n /= np.linalg.norm(n, axis=0)
        return base + gain * (np.tensordot(LIGHT, n, 1) - LIGHT[2])

    def solid(self, distance, ramp, bevel=2.0, base=0.5, gain=0.55, extra=0.0):
        return self.put(distance, ramp, self.lit(distance, bevel, base, gain) + extra)

    def resolve(self, dither=0.55, outline=False, coverage=0.5):
        blocks = lambda a: a.reshape(self.h, SS, self.w, SS).mean(axis=(1, 3))
        best = np.zeros((self.h, self.w))
        total = np.zeros((self.h, self.w))
        out = np.zeros((self.h, self.w, 4), np.uint8)
        threshold = BAYER[np.arange(self.h)[:, None] % 4, np.arange(self.w)[None, :] % 4] * dither
        for m in np.unique(self.mat):
            if m < 0:
                continue
            here = self.mat == m
            cover = blocks(here.astype(float))
            total += cover
            value = blocks(np.where(here, np.clip(self.val, 0, 1), 0.0)) / np.maximum(cover, 1e-6)
            ramp = RAMPS[NAMES[m]]
            index = np.clip(np.floor(value * len(ramp) + threshold), 0, len(ramp) - 1).astype(int)
            wins = cover > best
            out[wins, :3] = ramp[index][wins]
            best = np.maximum(best, cover)
        out[..., 3] = np.where(total >= coverage, 255, 0)
        out[out[..., 3] == 0] = 0
        return add_outline(out) if outline else out


# --- finished sprites, as RGBA arrays -------------------------------------------------------------------------------

def add_outline(rgba, colour=OUTLINE, diagonal=False, alpha=255):
    """Puts a dark line around the sprite, in the transparent pixels next to it."""
    solid = np.pad(rgba[..., 3] > 0, 1)
    near = solid[:-2, 1:-1] | solid[2:, 1:-1] | solid[1:-1, :-2] | solid[1:-1, 2:]
    if diagonal:
        near |= solid[:-2, :-2] | solid[2:, 2:] | solid[:-2, 2:] | solid[2:, :-2]
    out = rgba.copy()
    out[near & (rgba[..., 3] == 0)] = (*colour, alpha)
    return out


def paste(target, sprite, x, y):
    """Alpha-blends a sprite onto an RGBA array and cuts what sticks out."""
    h, w = sprite.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, target.shape[1]), min(y + h, target.shape[0])
    if x1 <= x0 or y1 <= y0:
        return target
    src = sprite[y0 - y:y1 - y, x0 - x:x1 - x].astype(float)
    dst = target[y0:y1, x0:x1].astype(float)
    a = src[..., 3:] / 255
    b = dst[..., 3:] / 255
    alpha = a + b * (1 - a)
    rgb = (src[..., :3] * a + dst[..., :3] * b * (1 - a)) / np.maximum(alpha, 1e-6)
    target[y0:y1, x0:x1] = np.uint8(np.concatenate([rgb, alpha * 255], axis=2) + 0.5)
    return target


def blank(w, h):
    return np.zeros((h, w, 4), np.uint8)


def tint(sprite, colour, alpha=1.0):
    out = sprite.astype(float) * np.array([*(np.array(colour) / 255), alpha])
    return np.uint8(out + 0.5)


def relief(height, ramp, base=0.34, step=0.085, edge=0.13, dither=0.0):
    """Lights a small hand-made height map. 0 is transparent. Works on whole pixels, so that thin lines stay sharp."""
    h = np.pad(height.astype(float), 1)
    c = h[1:-1, 1:-1]
    toward = (c - h[:-2, 1:-1]) + (c - h[1:-1, :-2])
    away = (c - h[2:, 1:-1]) + (c - h[1:-1, 2:])
    value = base + step * c + edge * np.clip(toward, -2, 2) * 0.5 - edge * np.clip(away, -2, 2) * 0.5
    colours = RAMPS[ramp]
    grid = BAYER[np.arange(c.shape[0])[:, None] % 4, np.arange(c.shape[1])[None, :] % 4] * dither
    index = np.clip(np.floor(value * len(colours) + grid), 0, len(colours) - 1).astype(int)
    out = blank(c.shape[1], c.shape[0])
    out[..., :3] = colours[index]
    out[..., 3] = 255
    out[c <= 0] = 0
    return out


def grid(text):
    """Digits to a height map. Dots and blanks are 0."""
    rows = [r.strip() for r in text.strip().split("\n")]
    w = max(map(len, rows))
    return np.array([[int(c) if c.isdigit() else 0 for c in r.ljust(w, ".")] for r in rows])


def to_image(rgba):
    return Image.fromarray(rgba)


def enlarge(rgba, k):
    return np.repeat(np.repeat(rgba, k, 0), k, 1)
