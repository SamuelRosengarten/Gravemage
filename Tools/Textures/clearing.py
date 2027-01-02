"""Paints the surfaces of the clearing in the Blackwood for a 4K screen: smooth, with a height for every stone and leaf.

    python Tools/Textures/clearing.py [name ...] [--show folder]

Writes T_<name>_D/_N/_M.png into Tools/Textures/out, as process.py does: colour, normal, and occlusion, roughness, height. Nothing here
is reduced to a palette or to a pixel grid. About three texels are one centimetre, which is one to two texels for a pixel at 4K.
Everything that tiles is made on a torus: it has no seam to hide. The layouts of the sheets are in Tools/Blender/kit_clearing.py.

    clearing_earth   2048  packed earth with sunk stones, tiles          clearing_litter  1024  fallen leaves, tiles
    clearing_moss    1024  cushions of moss, tiles                       hewn_stone       2048  sheet of faces of hewn stones, and moss
    old_bark         1024  tiles                                         old_timber       1024  four boards and a cut end
    cap_skin         1024  sheet: cap, gills and stem of the mushrooms   leaf_mass        1024  cutout, 2 x 2 sprays of a full crown
    undergrowth      1024  cutout, 4 x 4 small plants
"""

import math
import multiprocessing
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent / "out"


# Tools

def rgb(*c):
    return np.array(c, np.float32) / 255


def clamp(a, low=0.0, high=1.0):
    return np.clip(a, low, high)


def step(a, b, t):
    t = clamp((t - a) / (b - a))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t, np.float32)
    if np.ndim(a) and np.shape(a)[-1] == 3 or np.ndim(b) and np.shape(b)[-1] == 3:
        t = t[..., None] if t.ndim == 2 else t
    return a + (b - a) * t


def blur(a, r):
    if a.ndim == 3:
        return np.dstack([blur(a[..., k], r) for k in range(a.shape[2])])
    fy, fx = np.fft.fftfreq(a.shape[0])[:, None], np.fft.rfftfreq(a.shape[1])[None, :]
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (np.pi * r) ** 2 * (fx ** 2 + fy ** 2)), a.shape).astype(np.float32)


def even(a):
    """Spread evenly from 0 to 1."""
    order = np.empty(a.size, np.float32)
    order[a.ravel().argsort()] = np.linspace(0, 1, a.size, dtype=np.float32)
    return order.reshape(a.shape)


def cloud(shape, seed, size, slope=1.7, stretch=(1.0, 1.0)):
    """Soft noise on a torus, from -1 to 1, whose largest lumps are about `size` texels wide. stretch is how far they are drawn out: below 1 across and above 1 down makes strands that run down."""
    h, w = shape
    fy, fx = np.fft.fftfreq(h)[:, None] * stretch[1], np.fft.rfftfreq(w)[None, :] * stretch[0]
    f = np.sqrt(fx ** 2 + fy ** 2)
    low = 0.5 / size
    power = np.where(f > 0, 1 / np.maximum(f, low) ** slope, 0) * np.exp(-(low * 0.5 / np.maximum(f, 1e-9)) ** 2)
    waves = np.fft.rfft2(np.random.default_rng(seed).standard_normal(shape)) * power
    a = np.fft.irfft2(waves, shape).astype(np.float32)
    return clamp(a / (a.std() * 2.4), -1, 1)


def cells(shape, count, seed, stretch=1.0):
    """Distance to the nearest and second nearest of `count` points on a torus, and which it is. stretch makes cells long down the picture."""
    h, w = shape
    rng = np.random.default_rng(seed)
    rows = max(3, round(math.sqrt(count * h / w / stretch)))
    cols = max(3, round(count / rows))
    px = (np.arange(cols)[None, :] + rng.random((rows, cols))) / cols * w
    py = (np.arange(rows)[:, None] + rng.random((rows, cols))) / rows * h
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    ci, cj = (x / w * cols).astype(int), (y / h * rows).astype(int)
    first, second, who = np.full(shape, 1e9, np.float32), np.full(shape, 1e9, np.float32), np.zeros(shape, np.int32)
    for a in (-2, -1, 0, 1, 2):
        for b in (-2, -1, 0, 1, 2):
            i, j = (ci + a) % cols, (cj + b) % rows
            dx, dy = np.abs(x - px[j, i]), np.abs(y - py[j, i])
            dx, dy = np.minimum(dx, w - dx), np.minimum(dy, h - dy) / stretch
            d = np.sqrt(dx ** 2 + dy ** 2).astype(np.float32)
            near = d < first
            second = np.where(near, first, np.minimum(second, d))
            first, who = np.where(near, d, first), np.where(near, j * cols + i, who)
    return first, second, who


def normal(height, strength):
    """Like process.py: green points down the picture, as the engine wants it."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5 * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5 * strength
    n = np.dstack([-dx, -dy, np.ones_like(dx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def hollow(height, *sizes):
    """How deep a place lies among its neighbours, 1 on open ground."""
    dark = sum(np.maximum(blur(height, r) - height, 0) for r in sizes) / len(sizes)
    return clamp(1 - 3.4 * dark, 0.15, 1)


def image(a):
    return Image.fromarray(np.uint8(clamp(a) * 255 + 0.5))


def save(name, colour, height, rough, bump, occlusion=None):
    occlusion = hollow(height, 4, 12) if occlusion is None else occlusion
    image(colour).save(OUT / f"T_{name}_D.png")
    image(normal(height, bump)).save(OUT / f"T_{name}_N.png")
    image(np.dstack([occlusion, clamp(rough), clamp(height)])).save(OUT / f"T_{name}_M.png")
    print(f"{name}: {colour.shape[1]} x {colour.shape[0]}, brightness {colour.mean():.2f}")


class Layers:
    """Things that lie on each other, each with a height of its own. Wraps around."""

    def __init__(self, height):
        self.h = height
        self.n = height.shape[0]
        self.who = np.full(height.shape, -1, np.int32)
        self.inner = np.zeros(height.shape, np.float32)   # 0 at the edge of a thing, 1 well inside
        self.extra = np.zeros(height.shape, np.float32)
        self.count = 0

    def lay(self, x, y, reach, make, sink=None):
        """make(dx, dy) gives (height over its foot, how far inside, extra), the height below 0 where it is not."""
        r = int(reach) + 1
        ys, xs = np.arange(int(y) - r, int(y) + r + 1), np.arange(int(x) - r, int(x) + r + 1)
        at = np.ix_(ys % self.n, xs % self.h.shape[1])
        dy, dx = np.meshgrid(ys - y, xs - x, indexing="ij")
        high, inner, extra = make(dx.astype(np.float32), dy.astype(np.float32))
        here = high > 0
        if not here.any():
            return
        ground = self.h[at]
        foot = float(np.median(ground[here])) if sink is None else float(ground[here].mean()) - sink
        top = foot + high
        here &= top > ground
        self.h[at] = np.where(here, top, ground)
        self.who[at] = np.where(here, self.count, self.who[at])
        self.inner[at] = np.where(here, inner, self.inner[at])
        self.extra[at] = np.where(here, extra, self.extra[at])
        self.count += 1


def cut(rng, size, flat, squash=1.0, sides=None):
    """A stone with an angular outline and a top of a few planes. flat is how much of it is top."""
    sides = sides or rng.randint(5, 8)
    turn, lean = rng.uniform(0, math.tau), rng.uniform(0, math.tau)
    planes = [(turn + math.tau * (k + rng.uniform(-0.28, 0.28)) / sides, size * rng.uniform(0.78, 1.08), rng.uniform(0.7, 1.5)) for k in range(sides)]
    tilt = rng.uniform(0.02, 0.16)
    c, s = math.cos(turn * 1.7), math.sin(turn * 1.7)

    def make(dx, dy):
        u, v = (dx * c + dy * s), (-dx * s + dy * c) / squash
        rim = np.full(dx.shape, 1e9, np.float32)
        for a, far, steep in planes:
            rim = np.minimum(rim, (far - (u * math.cos(a) + v * math.sin(a))) * steep)
        inner = clamp(rim / (size * (1 - flat) + 1e-6))
        top = 0.86 + tilt * (u * math.cos(lean) + v * math.sin(lean)) / size
        return np.where(rim > 0, np.minimum(1 - (1 - inner) ** 2.2, top), -1), inner, u / size

    return make


# The ground

def clearing_earth():
    """Packed earth that many have walked on: crumbs, pebbles, and stones up to a hand wide that have sunk in. 720 cm."""
    n, rng = 2048, random.Random(11)
    s = (n, n)
    broad, mid, fine = cloud(s, 1, 300), cloud(s, 2, 46, 1.5), cloud(s, 3, 9, 1.1)
    first, second, _ = cells(s, 9000, 4)
    crumbs = clamp((second - first) / 9)                       # Clods with cracks between them
    soil = 0.30 + 0.07 * broad + 0.085 * mid + 0.022 * fine + 0.05 * crumbs * step(-0.2, 0.5, mid + 0.5 * broad)
    ground = Layers(soil.copy())
    places = lambda: (rng.uniform(0, n), rng.uniform(0, n))
    gather = cloud(s, 5, 210)
    sizes = [(15, 22)] * 130 + [(7, 13)] * 1300 + [(3, 6.5)] * 7600
    for low, high in sizes:
        x, y = places()
        # Small stones gather, and leave other places to the bare earth
        if gather[int(y), int(x)] < rng.uniform(-0.9, 0.55) and high < 30:
            continue
        size = rng.uniform(low, high)
        shape, tall = cut(rng, size, rng.uniform(0.35, 0.6), rng.uniform(0.62, 1.0)), (0.07 + size * 0.0062) * rng.uniform(0.7, 1.15)
        def stone(dx, dy, shape=shape, tall=tall):
            h, inner, extra = shape(dx, dy)
            return np.where(h > 0, h * tall, -1), inner, extra
        ground.lay(x, y, size * 1.35, stone, sink=tall * rng.uniform(0.25, 0.62))
    h, on = ground.h, ground.who >= 0
    h += np.where(on, 0.012 * fine + 0.012 * mid, 0)
    # Dust lies against every stone, so that none of them looks dropped
    dust = blur(h, 5)
    h = np.where(on, h, np.maximum(h, mix(h, dust, 0.55)))
    h = (h - h.min()) / (np.percentile(h, 99.9) - h.min())
    deep = hollow(h, 3, 9, 24)

    random_of = np.random.default_rng(6).random((ground.count + 1, 3)).astype(np.float32)
    own = random_of[ground.who]
    earth = mix(rgb(48, 38, 38), rgb(118, 95, 76), clamp(0.5 + 0.32 * broad + 0.46 * mid + 0.2 * fine))
    earth = mix(earth, rgb(74, 66, 76), 0.55 * step(0.0, 0.8, cloud(s, 7, 380)))
    earth = mix(earth, earth * rgb(206, 200, 198), (1 - clamp(crumbs * 2.2)) * step(0.1, 0.7, broad + 0.5 * mid))
    stone = mix(rgb(98, 92, 96), rgb(142, 134, 126), own[..., 0])
    stone = mix(stone, rgb(112, 88, 76), step(0.72, 0.9, own[..., 1]))
    stone = stone * (0.84 + 0.24 * clamp(ground.inner) + 0.10 * ground.extra[..., ] * 1.0)[..., None]
    stone = stone * (1 + 0.16 * mid + 0.14 * fine)[..., None]
    rim = np.exp(-((ground.inner - 0.62) / 0.2) ** 2) * on     # Worn edges catch the light
    stone = stone * (1 + 0.20 * rim)[..., None]
    stone = mix(stone, earth * 1.1, 0.55 * step(0.25, 0.75, cloud(s, 8, 22, 1.3)) * (1 - 0.6 * ground.inner))
    colour = np.where(on[..., None], stone, earth)
    colour = colour * (0.42 + 0.58 * deep)[..., None] * (0.9 + 0.22 * h)[..., None]
    rough = np.where(on, 0.66 + 0.1 * fine, 0.92 + 0.05 * mid) + 0.1 * (1 - deep)
    save("clearing_earth", colour, h, rough, 25, deep)


LEAVES = (((58, 18, 20), (128, 42, 32)), ((76, 26, 20), (164, 66, 36)), ((46, 16, 24), (98, 30, 36)), ((84, 44, 24), (176, 104, 48)), ((44, 28, 26), (92, 60, 46)))


def clearing_litter():
    """What has fallen from the red trees, over years: layer on layer, the lowest rotten. 340 cm."""
    n, rng = 1024, random.Random(21)
    s = (n, n)
    h = 0.18 + 0.05 * cloud(s, 22, 130) + 0.05 * cloud(s, 23, 20, 1.4)
    pile = Layers(h.copy())
    looks = []
    for i in range(5200):
        x, y, a, long = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, math.tau), rng.uniform(11, 23)
        age = i / 5200
        wide, curl, sides, c, q = long * rng.uniform(0.34, 0.5), rng.uniform(-0.05, 0.07), rng.choice((0, 0, 3)), math.cos(a), math.sin(a)
        twist = rng.uniform(-0.05, 0.05)

        def leaf(dx, dy):
            u, v = (dx * c + dy * q) / long, -dx * q + dy * c
            v = v - 2.2 * curl * long * (u * u)
            lobes = 1 + (0.24 * np.cos(u * 9 + 1) if sides else 0)
            half = wide * np.sqrt(clamp(1 - u * u)) * (1 - 0.32 * u) * lobes
            inner = clamp(1 - np.abs(v) / np.maximum(half, 1e-3))
            vein = np.exp(-(v / 0.9) ** 2)
            side = np.exp(-((np.abs(v) * 0.9 + u * long * 0.8) % 5.5 - 2.7) ** 2 * 1.2)
            high = 0.05 + 0.035 * (1 - inner) ** 2 + curl * u * u + twist * v / wide - 0.022 * vein
            return np.where((np.abs(u) < 1) & (np.abs(v) < half), np.maximum(high, 0.005), -1), inner, vein + 0.3 * side

        pile.lay(x, y, long * 1.1, leaf)
        dark, light = rng.choice(LEAVES[:3] if rng.random() < 0.7 else LEAVES)
        t = rng.random() ** 1.5 * (0.45 + 0.55 * age)
        looks.append([(d + (l - d) * t) / 255 for d, l in zip(dark, light)])
    for _ in range(70):
        # Twigs
        x, y, a, long, c = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, math.tau), rng.uniform(20, 62), 0
        c, q, bend = math.cos(a), math.sin(a), rng.uniform(-0.2, 0.2)
        def twig(dx, dy):
            u, v = dx * c + dy * q, -dx * q + dy * c - 0.0
            v = v - bend * long * np.sin(u / long * 1.6)
            r = 2.3 * (1.1 - np.abs(u) / long * 0.5)
            return np.where((np.abs(u) < long) & (np.abs(v) < r), 0.07 * np.sqrt(clamp(1 - (v / r) ** 2)) + 0.03, -1), clamp(1 - np.abs(v) / r), v * 0
        pile.lay(x, y, long * 1.05, twig)
        looks.append(list(rgb(72, 56, 50) * rng.uniform(0.7, 1.2)))
    h = pile.h
    h = (h - h.min()) / (h.max() - h.min())
    deep = hollow(h, 2.5, 8)
    looks = np.array(looks + [[0.16, 0.11, 0.1]], np.float32)
    colour = looks[pile.who] * (1 - 0.3 * clamp(pile.extra))[..., None] * (0.86 + 0.3 * pile.inner)[..., None]
    colour = colour * (1 + 0.16 * cloud(s, 24, 10, 1.3))[..., None] * (0.34 + 0.66 * deep)[..., None]
    save("clearing_litter", colour, h, 0.62 + 0.2 * (1 - pile.inner), 13, deep)


def moss_field(shape, seed, scale=1.0):
    """Cushions, with the small stars that moss is made of. Returns colour, height and roughness."""
    first, second, who = cells(shape, int(shape[0] * shape[1] / (62 * scale) ** 2), seed)
    big = np.sqrt(clamp(1 - (first / (48 * scale)) ** 2)) * (0.55 + 0.45 * step(0, 26 * scale, second - first + 8 * scale * cloud(shape, seed + 5, 30 * scale)))
    f2, s2, w2 = cells(shape, int(shape[0] * shape[1] / (6.4 * scale) ** 2), seed + 1)
    star = clamp(1 - f2 / (5.2 * scale))
    mid = cloud(shape, seed + 2, 24 * scale)
    h = 0.16 + 0.44 * blur(big, 6 * scale) + 0.16 * mid + 0.24 * star
    h = clamp((h - 0.0) / 0.98)
    tone = np.random.default_rng(seed + 3).random(w2.max() + 1).astype(np.float32)[w2]
    light = clamp(0.1 + 0.5 * big + 0.28 * mid + 0.55 * star * (0.5 + tone) - 0.12)
    deep = hollow(h, 2.5, 8)
    colour = mix(rgb(18, 30, 24), rgb(58, 78, 34), step(0.0, 0.6, light))
    colour = mix(colour, rgb(112, 120, 54), step(0.6, 1.1, light))
    colour = mix(colour, colour * rgb(200, 250, 255), 0.5 * step(-0.1, 0.7, cloud(shape, seed + 4, 90 * scale)))
    return colour * (0.5 + 0.5 * deep)[..., None], h, np.full(shape, 0.93, np.float32), deep


def clearing_moss():
    colour, h, rough, deep = moss_field((1024, 1024), 41)
    save("clearing_moss", colour, h, rough, 9, deep)


# Stone

def face(w, h, seed, moss=0.0, lichen=0.4, warm=0.5):
    """One side of a hewn stone with its edges: dressed by hand, cracked by frost, chipped where it was knocked."""
    rng = random.Random(seed)
    shape = (h, w)
    pad = lambda s, size, slope=1.7, stretch=(1, 1): cloud((h * 2, w * 2), s, size, slope, stretch)[:h, :w]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    lump, mid, fine = pad(seed, 90), pad(seed + 1, 22, 1.4), pad(seed + 2, 6, 1.0)
    rim = np.minimum(np.minimum(x + 0.5, w - 0.5 - x), np.minimum(y + 0.5, h - 0.5 - y)) + 2.2 * mid + 1.2 * fine
    # Pieces that broke off an edge
    for _ in range(rng.randint(2, 5)):
        side, r = rng.randrange(4), rng.uniform(5, 17)
        cx, cy = (rng.uniform(0, w), rng.choice((0, h))) if side < 2 else (rng.choice((0, w)), rng.uniform(0, h))
        rim = np.minimum(rim, np.hypot(x - cx, (y - cy) * rng.uniform(0.8, 1.3)) - r + 3 * mid + 3)
    edge = 1 - (1 - clamp(rim / 10)) ** 2
    # The mason's chisel leaves shallow planes
    first, second, who = cells((h * 2, w * 2), max(8, int(h * w * 4 / rng.uniform(1100, 2200))), seed + 3)
    who, plane = who[:h, :w], np.random.default_rng(seed + 4).random((who.max() + 1, 3)).astype(np.float32)
    planes = plane[who]
    dressed = blur(planes[..., 0] + (planes[..., 1] - 0.5) * 0.02 * x + (planes[..., 2] - 0.5) * 0.02 * y, 3.2)
    crack = np.zeros(shape, np.float32)
    for _ in range(rng.choice((0, 1, 1, 2))):
        px, py, a = rng.uniform(0.2, 0.8) * w, rng.choice((0.0, h)), rng.uniform(0.8, 2.3)
        a = a if py == 0 else -a
        line = []
        for _ in range(rng.randint(5, 13)):
            line.append((px, py))
            a += rng.uniform(-0.5, 0.5)
            px, py = px + math.cos(a) * 11, py + math.sin(a) * 11
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            dx, dy = x1 - x0, y1 - y0
            t = clamp(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy))
            crack = np.maximum(crack, clamp(1.5 - np.hypot(x - x0 - dx * t, y - y0 - dy * t) / 1.5))
    pits = step(0.52, 0.85, pad(seed + 5, 8, 0.9))
    high = 0.52 + 0.16 * lump + 0.12 * dressed + 0.05 * mid + 0.03 * fine - 0.16 * pits - 0.3 * crack
    high = high * (0.12 + 0.88 * edge)
    tone = clamp(0.5 + 0.3 * lump + 0.22 * mid + 0.1 * (dressed - 0.5) + 0.16 * fine + rng.uniform(-0.18, 0.18))
    colour = mix(rgb(84, 80, 84), rgb(150, 142, 130), tone)
    colour = mix(colour, rgb(146, 120, 92), warm * 0.55 * step(0.0, 0.9, pad(seed + 6, 60)))
    # Worn edges are pale, and below each of them is a line of dirt
    worn = np.exp(-((rim - 8.5) / 3.6) ** 2)
    colour = colour * (1 + 0.34 * worn * (0.5 + 0.5 * clamp(0.5 + mid)))[..., None]
    colour = colour * (0.3 + 0.7 * clamp(rim / 6.5))[..., None] * (1 - 0.66 * crack)[..., None] * (1 - 0.34 * pits)[..., None]
    colour = colour * (1 - 0.2 * step(0.2, 0.9, pad(seed + 7, 50, 1.7, (0.35, 1.3))))[..., None]     # Streaks of rain
    # Lichen in round crusts
    for _ in range(int(rng.random() * 7 * lichen + lichen * 2)):
        cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(5, 16)
        d = np.hypot(x - cx, y - cy) / r + 0.35 * mid + 0.2 * fine
        on, ring = step(1.0, 0.8, d), np.exp(-((d - 0.78) / 0.16) ** 2)
        tint = rng.choice((rgb(158, 160, 132), rgb(170, 138, 72), rgb(128, 146, 138)))
        colour = mix(colour, tint * (0.72 + 0.3 * ring)[..., None], on * 0.8)
        high += 0.02 * on
    rough = 0.72 + 0.1 * mid + 0.16 * (1 - edge)
    if moss:
        green, bulk, _, _ = moss_field((h * 2, w * 2), seed + 9, 0.8)
        green, bulk = green[:h, :w], bulk[:h, :w]
        # It sits in the joints and comes down from the upper edge
        want = moss * 1.5 * (np.exp(-clamp(rim, 0, 99) / 11) + 0.8 * np.exp(-y / (h * 0.3))) + 0.7 * lump + 0.25 * mid - 0.62
        on = step(0.0, 0.16, want)
        colour = mix(colour, green * 1.15, on) * (1 - 0.35 * np.exp(-((want + 0.05) / 0.09) ** 2))[..., None]
        high = mix(high, 0.42 + 0.5 * bulk, on)
        rough = mix(rough, 0.95, on)
    return clamp(colour), clamp(high), clamp(rough)


def hewn_stone():
    """64 long faces of 256 x 128 in the upper half, 28 square ones of 256 in the lower half, and four squares of moss at its end."""
    n = 2048
    colour, high, rough = np.zeros((n, n, 3), np.float32), np.zeros((n, n), np.float32), np.zeros((n, n), np.float32)
    bumps = np.zeros((n, n, 3), np.float32)
    def lay(x, y, parts):
        c, h, r = parts
        box = np.s_[y:y + h.shape[0], x:x + h.shape[1]]
        colour[box], high[box], rough[box] = c, h, r
        near = np.pad(h, 1, mode="edge")
        bumps[box] = normal(near, 15)[1:-1, 1:-1]
    for i in range(64):
        # The last three rows are overgrown
        lay(i % 8 * 256, i // 8 * 128, face(256, 128, 900 + i * 20, 0 if i < 24 else 0.35 if i < 40 else 0.85, 0.5 if i < 48 else 0.2))
    for i in range(28):
        lay(i % 8 * 256, 1024 + i // 8 * 256, face(256, 256, 4000 + i * 20, 0 if i < 12 else 0.4 if i < 20 else 0.9, 0.5))
    c, h, r, _ = moss_field((256, 1024), 77, 0.9)
    lay(1024, 1792, (c * 1.1, h, r))
    image(colour).save(OUT / "T_hewn_stone_D.png")
    image(bumps).save(OUT / "T_hewn_stone_N.png")
    image(np.dstack([hollow(high, 3, 8), rough, high])).save(OUT / "T_hewn_stone_M.png")
    print(f"hewn_stone: {n} x {n}, brightness {colour.mean():.2f}")


# Wood

def old_bark():
    """Long plates with deep furrows that part and join again. 300 cm."""
    s = (1024, 1024)
    y, x = np.mgrid[0:1024, 0:1024].astype(np.float32)
    sway = 20 * cloud(s, 51, 220) + 7 * cloud(s, 52, 50)
    at = lambda a: a[y.astype(int), (x + sway).astype(int) % 1024]
    first, second, who = cells(s, 620, 53, 5.2)
    gap, who = at(second - first), at(who)
    plate = 1 - (1 - clamp(gap / 15)) ** 2
    small_first, small_second, _ = cells(s, 4200, 54, 3.0)
    flakes = clamp(at(small_second - small_first) / 7)
    grain, fine = at(cloud(s, 55, 30, 1.2, (0.22, 1.6))), cloud(s, 56, 7, 1.1)
    own = np.random.default_rng(57).random(who.max() + 1).astype(np.float32)[who]
    h = clamp(plate * (0.56 + 0.16 * own) + 0.16 * flakes * plate + 0.09 * grain + 0.03 * fine)
    deep = hollow(h, 4, 12)
    colour = mix(rgb(38, 28, 28), rgb(112, 86, 70), clamp(h * 1.05 + 0.16 * grain))
    colour = mix(colour, rgb(146, 124, 106), 0.55 * step(0.62, 0.95, h + 0.12 * fine))
    colour = mix(colour, rgb(66, 60, 72), 0.5 * step(0.0, 0.9, cloud(s, 58, 240)))
    green = step(0.25, 0.8, cloud(s, 59, 170) + 0.35 * fine) * step(0.2, 0.6, h)
    colour = mix(colour, rgb(84, 92, 50), 0.45 * green)
    colour = colour * (0.4 + 0.6 * deep)[..., None]
    save("old_bark", colour, h, 0.82 + 0.1 * grain, 15, deep)


def old_timber():
    """Four boards side by side, 256 texels each, the grain running up. 300 cm. The last one is the cut end of a trunk below, splinters above."""
    s = (1024, 1024)
    y, x = np.mgrid[0:1024, 0:1024].astype(np.float32)
    grain, fine, broad = cloud(s, 61, 60, 1.1, (0.07, 2.2)), cloud(s, 62, 14, 1.0, (0.12, 2.0)), cloud(s, 63, 260)
    splits = step(0.5, 0.8, cloud(s, 64, 110, 1.25, (0.05, 1.7)))
    edge = np.minimum(x % 256, 255 - x % 256)
    h = 0.62 + 0.16 * grain + 0.1 * fine - 0.5 * splits
    rng = random.Random(65)
    for _ in range(15):
        cx, cy, r = rng.uniform(0, 768), rng.uniform(0, 1024), rng.uniform(8, 17)
        dy = np.minimum(np.abs(y - cy), 1024 - np.abs(y - cy))
        d = np.hypot(x - cx, dy * 0.6) / r
        h = h + np.where(d < 2.2, 0.13 * np.sin(d * 9) * np.exp(-d * 0.8), 0) - 0.25 * np.exp(-(d / 0.35) ** 2)
    h = h * (0.25 + 0.75 * clamp(edge / 7))
    colour = mix(rgb(60, 44, 38), rgb(150, 116, 86), clamp(h * 0.95 + 0.1 * grain))
    colour = mix(colour, rgb(126, 118, 116), 0.5 * step(-0.2, 0.8, broad))                          # Grey where the rain gets
    # The end of a trunk: rings and cracks out of its middle
    u, v = x - 896, y - 896
    d = np.hypot(u, v) + 5 * cloud(s, 66, 60)
    a = np.arctan2(v, u)
    rings = 0.5 + 0.5 * np.sin(d * 0.62 + 2 * cloud(s, 67, 90))
    star = clamp(1 - np.abs(np.sin(a * 2.5 + 0.9 + 0.25 * cloud(s, 68, 50))) * d / 7) * step(6, 40, d)
    end = (x >= 768) & (y >= 768)
    h = np.where(end, clamp(0.45 + 0.24 * rings + 0.05 * fine - 0.45 * star), h)
    pale = mix(rgb(112, 80, 58), rgb(176, 136, 96), rings) * (1 - 0.7 * star)[..., None] * (1 - 0.35 * step(70, 128, d))[..., None]
    colour = np.where(end[..., None], pale, colour)
    h = clamp(h)
    deep = hollow(h, 3, 9)
    save("old_timber", colour * (0.45 + 0.55 * deep)[..., None], h, 0.8 + 0.08 * fine, 11, deep)


# Mushrooms

def cap_skin():
    """Its colour is also its light. Upper half: the cap, around it from left to right and from the crown (above) to the rim (below).
    Lower left: gills, from the stem (left) to the rim (right). Lower right: the stem, its foot below."""
    n, rng = 1024, random.Random(81)
    colour, h = np.zeros((n, n, 3), np.float32), np.zeros((n, n), np.float32)
    top = (512, n)
    y, x = np.mgrid[0:512, 0:n].astype(np.float32)
    v = y / 512
    wide, mid, fine = cloud(top, 82, 190), cloud(top, 83, 46), cloud(top, 84, 9, 1.1)
    # Ribs run from the crown to the rim and wander a little. Between them the skin is thin and lets the light out
    a = x / n * math.tau + 0.05 * wide * v
    ribs = np.abs(np.sin(a * 11 + 0.7 * mid * v))
    rib = np.exp(-(ribs / 0.1) ** 2) * step(0.1, 0.4, v)
    veins = np.exp(-((cells(top, 420, 85)[1] - cells(top, 420, 85)[0]) / 2.6) ** 2) * step(0.12, 0.35, v) * (1 - step(0.7, 0.8, v))
    panes = clamp(0.5 + 0.5 * mid + 0.35 * wide)
    body = mix(rgb(4, 70, 60), rgb(18, 136, 108), panes)
    body = mix(body, rgb(70, 184, 148), 0.5 * step(0.55, 0.9, clamp(0.5 + 0.6 * wide + 0.2 * mid)))
    body = mix(body, rgb(112, 226, 184), 0.62 * rib)
    body = mix(body, rgb(56, 178, 140), 0.45 * veins)
    body = body * (0.84 + 0.3 * step(0.35, 0.0, v))[..., None]
    # Near the rim the gills shine through as bright teeth of different lengths
    teeth = np.abs(np.sin(a * 46 + 0.5 * mid))
    reach = 0.77 + 0.07 * np.random.default_rng(86).random(92).astype(np.float32)[(a / math.tau * 92).astype(int) % 92]
    tooth = np.exp(-(teeth / 0.42) ** 2) * step(reach, reach + 0.07, v)
    band = step(0.72, 0.78, v)
    body = mix(body, mix(rgb(6, 88, 72), rgb(16, 134, 106), v), band)
    body = mix(body, rgb(150, 250, 206), 0.95 * tooth)
    body = mix(body, rgb(190, 255, 222), step(0.955, 0.99, v))
    high = 0.5 + 0.14 * mid + 0.05 * fine + 0.16 * rib + 0.07 * veins - 0.10 * band + 0.1 * tooth
    for _ in range(46):
        cx, cy = rng.uniform(0, n), 512 * (0.12 + 0.6 * math.sqrt(rng.random()))
        r = rng.choice((5, 7, 7, 10, 14, 19)) * (0.7 + 0.5 * cy / 512)
        dx = np.minimum(np.abs(x - cx), n - np.abs(x - cx)) / max(0.3, cy / 512) * 0.62
        d = np.hypot(dx, y - cy) / r + 0.14 * fine + 0.1 * mid
        on = step(1.0, 0.82, d)
        body = mix(body, rgb(200, 250, 226) * (0.72 + 0.28 * step(1.1, 0.2, d))[..., None], on)
        body = body * (1 - 0.4 * np.exp(-((d - 1.12) / 0.13) ** 2))[..., None]
        high = mix(high, 0.72 + 0.16 * np.sqrt(clamp(1 - d * d)), on)
    colour[:512], h[:512] = body, clamp(high)

    y, x = np.mgrid[0:512, 0:512].astype(np.float32)
    q = (512, 512)
    u, soft = x / 512, cloud(q, 87, 60)
    long = np.abs(np.sin(y / 512 * math.tau * 16 + 0.5 * soft))
    short = np.abs(np.cos(y / 512 * math.tau * 16 + 0.5 * soft)) + (1 - step(0.3, 0.5, u)) * 2
    blades = np.maximum(np.exp(-(long / 0.34) ** 2), np.exp(-(short / 0.3) ** 2))
    gills = mix(rgb(8, 72, 60), rgb(104, 232, 184), blades * (0.35 + 0.65 * u))
    colour[512:, :512], h[512:, :512] = gills, 0.25 + 0.6 * blades

    strands = cloud(q, 88, 60, 1.1, (0.06, 1.8)) * 0.6 + cloud(q, 89, 18, 1.0, (0.1, 1.8)) * 0.4
    v = y / 512
    stem = mix(rgb(40, 138, 108), rgb(176, 234, 190), clamp(0.5 + 0.9 * strands))
    stem = stem * mix(1.0, 0.42, step(0.45, 1.0, v))[..., None]
    scales = step(0.45, 0.7, cloud(q, 90, 26, 1.3, (0.5, 1.2))) * step(0.3, 0.8, v)
    stem = mix(stem, rgb(30, 84, 74), 0.6 * scales)
    colour[512:, 512:], h[512:, 512:] = stem, clamp(0.5 + 0.35 * strands - 0.15 * scales)
    save("cap_skin", colour, h, np.full((n, n), 0.34, np.float32), 9)


# Leaves and small plants: drawn at four times their size

class Sheet:
    def __init__(self, n, columns, seed, over=3):
        self.n, self.cell, self.k = n, n // columns, over
        self.picture = Image.new("RGBA", (n * over, n * over), (0, 0, 0, 0))
        self.draw, self.rng = ImageDraw.Draw(self.picture), random.Random(seed)
        self.columns = columns

    def at(self, cell):
        """A function from the cell, x from -1 to 1 and y from 0 at its foot to 1, to the large picture."""
        left, top, size = cell % self.columns * self.cell, cell // self.columns * self.cell, self.cell
        return lambda x, y: ((left + size * (0.5 + 0.48 * max(-1, min(1, x)))) * self.k, (top + size * (0.985 - 0.965 * max(-0.01, min(1, y)))) * self.k)

    def shape(self, points, colour):
        self.draw.polygon(points, fill=tuple(int(max(0, min(255, c))) for c in colour) + (255,))

    def save(self, name):
        small = self.picture.resize((self.n, self.n), Image.LANCZOS)
        a = np.asarray(small).astype(np.float32) / 255
        alpha = a[..., 3]
        # What cannot be seen gets the colour of what is next to it, so that no dark seam comes up in the smaller pictures
        filled, weight = a[..., :3] * alpha[..., None], alpha.copy()
        for r in (1.5, 4, 12, 40):
            wide, w = blur(a[..., :3] * alpha[..., None], r), blur(alpha, r)
            need = weight < 0.5
            filled = np.where(need[..., None], wide / np.maximum(w, 1e-3)[..., None] * 0.99, filled)
            weight = np.where(need, np.where(w > 0.02, 1.0, weight), weight)
        colour = np.where((alpha > 0.5)[..., None], a[..., :3], clamp(filled))
        image(np.dstack([colour, step(0.25, 0.75, alpha)])).save(OUT / f"T_{name}_D.png")
        print(f"{name}: {self.n} x {self.n}, {100 * (alpha > 0.5).mean():.0f}% covered")


def tone(ramp, t):
    t = max(0.0, min(0.999, t)) * (len(ramp) - 1)
    i = int(t)
    return [a + (b - a) * (t - i) for a, b in zip(ramp[i], ramp[i + 1])]


RED = ((20, 9, 12), (52, 19, 19), (98, 37, 26), (146, 66, 38), (192, 108, 62), (230, 168, 110))
GOLD = ((34, 26, 18), (78, 60, 30), (134, 106, 48), (186, 154, 76), (232, 206, 128))
TEAL = ((12, 24, 28), (26, 52, 54), (52, 92, 84), (98, 142, 118), (168, 198, 160))
FERN = ((12, 24, 18), (26, 52, 32), (54, 88, 44), (100, 130, 60), (164, 182, 98))
DEAD = ((32, 24, 26), (70, 54, 50), (116, 94, 80), (164, 142, 118), (210, 192, 162))
MOSS = ((14, 24, 18), (36, 54, 28), (74, 92, 40), (122, 134, 58), (178, 184, 98))


def leaf_shape(x, y, a, long, wide, bend=0.0, lobed=False):
    """Outline of a leaf from its stalk at x, y, and its middle line."""
    c, s = math.sin(a), math.cos(a)
    side, line = [[], []], []
    for k in range(9):
        t = k / 8
        half = wide * math.sin(math.pi * min(1, t ** 0.8)) ** 0.85 * (1 + (0.22 if k % 2 else -0.16) * (1 if lobed else 0.35))
        u, v = bend * t * t * long, t * long
        cx, cy = x + c * v + s * u, y + s * v - c * u
        line.append((cx, cy))
        side[0].append((cx + s * half, cy - c * half))
        side[1].append((cx - s * half, cy + c * half))
    return side[0] + line[::-1], side[1] + line[::-1], line


def draw_leaf(sheet, at, x, y, a, long, wide, ramp, light, bend=0.0, lobed=False):
    """Two halves, one of them lit, and a vein."""
    left, right, line = leaf_shape(x, y, a, long, wide, bend, lobed)
    flip = math.sin(a) > 0
    for half, l in ((left, light + (0.07 if flip else -0.07)), (right, light + (-0.07 if flip else 0.07))):
        sheet.shape([at(*q) for q in half], tone(ramp, l))
    sheet.draw.line([at(*q) for q in line[:-1]], fill=tuple(int(c) for c in tone(ramp, light + 0.16)) + (255,), width=max(1, sheet.k))


def leaf_mass():
    """Four thick sprays: leaves over leaves, black at the back and glowing at the front. They grow from the lower edge of their cell."""
    sheet = Sheet(1024, 2, 101)
    for cell in range(4):
        rng, at = random.Random(110 + cell), sheet.at(cell)
        twigs = []
        for i in range(9):
            a = (i - 4) * 0.34 + rng.uniform(-0.1, 0.1)
            long = (0.86 - 0.05 * abs(i - 4)) * rng.uniform(0.82, 1.08)
            twigs.append([(1.02 * math.sin(a) * long * t + 0.05 * math.sin(5 * t + i), 0.03 + math.cos(a) * long * t * (1 - 0.1 * t)) for t in (k / 12 for k in range(13))])
        for line in twigs:
            sheet.draw.line([at(*q) for q in line], fill=(26, 15, 17, 255), width=4 * sheet.k)
        leaves = []
        for line in twigs:
            for k in range(1, 13):
                for _ in range(6):
                    x, y = line[k]
                    leaves.append((rng.random(), x + rng.gauss(0, 0.1), y + rng.gauss(0, 0.08), k / 12))
        leaves.sort()
        for depth, x, y, t in leaves:
            a = x * 1.2 + rng.uniform(-2.4, 2.4)
            long = rng.uniform(0.105, 0.15) * (0.85 + 0.3 * depth)
            # The light comes from above: upper leaves are bright, and the ones in front of them stand out from the dark
            light = 0.02 + 0.40 * depth ** 2.4 + 0.24 * t * depth ** 1.5 + rng.uniform(-0.10, 0.24) * depth
            if abs(x) < 0.9 and 0.02 < y < 0.86:
                draw_leaf(sheet, at, x, y, a, long, long * rng.uniform(0.4, 0.54), RED, light, rng.uniform(-0.25, 0.25), rng.random() < 0.6)
    sheet.save("leaf_mass")


def undergrowth():
    """4 x 4 cells, by rows: dry grass 1 2, blue grass 1 2; fern 1 2, red shoots 1 2; dead stalks 1 2, moss 1 2; ivy, hanging moss, hanging roots, clover."""
    sheet = Sheet(1024, 4, 121, 4)

    def blade(at, rng, x, y, a, long, wide, ramp, low, high, bend):
        steps, left, right = 9, [], []
        for k in range(steps + 1):
            t = k / steps
            turn = a + bend * t
            left.append((x - math.cos(turn) * wide * (1 - t) ** 0.7, y + math.sin(turn) * wide * (1 - t) ** 0.7))
            right.append((x + math.cos(turn) * wide * (1 - t) ** 0.7, y - math.sin(turn) * wide * (1 - t) ** 0.7))
            x, y = x + math.sin(turn) * long / steps, y + math.cos(turn) * long / steps
        for k in range(steps):
            l = low + (high - low) * (k / steps)
            sheet.shape([at(*q) for q in (left[k], right[k], right[k + 1], left[k + 1])], tone(ramp, l))
        return x, y

    def tuft(cell, ramp, count, tall, wild, ears=None, seed=0):
        rng, at = random.Random(130 + cell + seed), sheet.at(cell)
        for i in range(count):
            d = i / count
            x = rng.gauss(0, 0.24)
            a = x * 1.3 + rng.uniform(-wild, wild)
            tip = blade(at, rng, x, 0, a, tall * rng.uniform(0.5, 1.0) * (1.05 - 0.3 * abs(x)), rng.uniform(0.014, 0.026), ramp, 0.02 + 0.2 * d, 0.3 + 0.6 * d * rng.uniform(0.6, 1.1), rng.uniform(0.2, 1.0) * (1 if a > 0 else -1))
            if ears and rng.random() < 0.16 and d > 0.4:
                for k in range(7):
                    draw_leaf(sheet, at, tip[0] + rng.uniform(-0.01, 0.01), tip[1] - k * 0.018, a + rng.uniform(-0.7, 0.7), 0.05, 0.012, ears, 0.55 + 0.4 * d)

    tuft(0, GOLD, 120, 0.9, 0.32, GOLD)
    tuft(1, GOLD, 90, 0.6, 0.6)
    tuft(2, TEAL, 130, 0.72, 0.5)
    tuft(3, TEAL, 110, 0.52, 0.8, seed=7)

    for cell, fronds, tall in ((4, 7, 0.95), (5, 6, 0.7)):
        rng, at = random.Random(150 + cell), sheet.at(cell)
        order = sorted(range(fronds), key=lambda i: -abs(i - (fronds - 1) / 2))
        for n_, i in enumerate(order):
            d = n_ / fronds
            a, bend = (i - (fronds - 1) / 2) * 0.3 + rng.uniform(-0.08, 0.08), 0.0
            bend = a * 1.5 + rng.uniform(-0.1, 0.1)
            x, y, long = 0.05 * a, 0.0, tall * rng.uniform(0.82, 1.05)
            steps = 21
            for k in range(steps):
                t = k / steps
                turn = a + bend * t
                leaf = 0.15 * math.sin(math.pi * min(1, 0.12 + t * 0.9)) ** 0.8 * (1 - 0.25 * t)
                for side in (-1, 1):
                    light = 0.02 + 0.36 * d + 0.36 * t + (0.1 if side * (a or 0.1) < 0 else -0.03) + rng.uniform(-0.05, 0.05)
                    draw_leaf(sheet, at, x, y, turn + side * 1.0, leaf, 0.0135, FERN, light, -0.3 * side)
                x, y = x + math.sin(turn) * long / steps, y + math.cos(turn) * long / steps

    for cell, count in ((6, 11), (7, 8)):
        rng, at = random.Random(170 + cell), sheet.at(cell)
        for i in range(count):
            d = i / count
            x = rng.gauss(0, 0.26)
            a, long = x * 1.1 + rng.uniform(-0.25, 0.25), rng.uniform(0.4, 0.88) * (1 - 0.3 * abs(x))
            y = 0.0
            line = [(x, y)]
            for k in range(8):
                a += rng.uniform(-0.16, 0.16)
                x, y = x + math.sin(a) * long / 8, y + math.cos(a) * long / 8
                line.append((x, y))
            sheet.draw.line([at(*q) for q in line], fill=(44, 20, 22, 255), width=int(2.4 * sheet.k))
            for k in range(1, 9):
                for side in (-1, 1, 0) if k == 8 else (-1, 1):
                    draw_leaf(sheet, at, *line[k], a + side * rng.uniform(0.8, 1.3), rng.uniform(0.1, 0.16), rng.uniform(0.032, 0.046), RED, 0.1 + 0.35 * d + 0.36 * k / 9 + rng.uniform(-0.08, 0.08), rng.uniform(-0.3, 0.3))

    for cell, count in ((8, 15), (9, 10)):
        rng, at = random.Random(190 + cell), sheet.at(cell)
        for i in range(count):
            d = i / count
            x = rng.gauss(0, 0.2)
            a = x * 1.2 + rng.uniform(-0.2, 0.2)
            long = rng.uniform(0.5, 0.95)
            tip = blade(at, rng, x, 0, a, long, 0.013, DEAD, 0.08 + 0.2 * d, 0.35 + 0.4 * d, rng.uniform(-0.25, 0.25))
            if cell == 8:
                for k in range(9):
                    b = -1.3 + 2.6 * k / 8
                    draw_leaf(sheet, at, tip[0], tip[1] - 0.01, a + b, rng.uniform(0.05, 0.085), 0.007, DEAD, 0.4 + 0.5 * d)
            else:
                for k in range(3):
                    draw_leaf(sheet, at, x + math.sin(a) * long * (0.3 + 0.2 * k), math.cos(a) * long * (0.3 + 0.2 * k), a + rng.choice((-1, 1)) * rng.uniform(0.9, 1.9), rng.uniform(0.1, 0.18), 0.022, DEAD, 0.2 + 0.4 * d, rng.uniform(-0.6, 0.6))

    for cell, wide, tall in ((10, 0.8, 0.44), (11, 0.62, 0.3)):
        rng, at = random.Random(210 + cell), sheet.at(cell)
        for i in range(620):
            d = i / 620
            x = rng.uniform(-wide, wide)
            dome = tall * math.sqrt(max(0, 1 - (x / wide) ** 2)) * (0.8 + 0.2 * math.sin(x * 9 + cell))
            y = dome * rng.random() ** 0.6 * (1.0 - 0.35 * d)
            for side in (-0.7, 0, 0.7):
                draw_leaf(sheet, at, x, y, x * 0.6 + side + rng.uniform(-0.2, 0.2), rng.uniform(0.045, 0.075), 0.011, MOSS, 0.03 + 0.5 * d * 0.7 + 0.5 * y / tall + rng.uniform(-0.1, 0.1))

    # What hangs is drawn from the top of its cell
    rng, at = random.Random(231), sheet.at(12)
    for i in range(13):
        x, y, a = rng.gauss(0, 0.34), 1.0, rng.uniform(-0.2, 0.2)
        long = rng.uniform(0.4, 0.97) * (1 - 0.4 * abs(x))
        for k in range(18):
            nx, ny = x + math.sin(a) * long / 18, y - math.cos(a) * long / 18
            sheet.draw.line([at(x, y), at(nx, ny)], fill=(32, 22, 22, 255), width=2 * sheet.k)
            x, y, a = nx, ny, a * 0.8 + rng.uniform(-0.25, 0.25)
            side = rng.choice((-1, 1))
            size = rng.uniform(0.06, 0.1)
            draw_leaf(sheet, at, x, y, math.pi + side * rng.uniform(0.3, 1.1), size, size * 0.42, FERN if rng.random() < 0.72 else RED, 0.12 + 0.035 * i + rng.uniform(0, 0.25), 0, True)
    rng, at = random.Random(232), sheet.at(13)
    for i in range(170):
        x = rng.uniform(-0.85, 0.85)
        long = (0.3 + 0.55 * (0.5 + 0.5 * math.sin(x * 5 + 1))) * rng.uniform(0.35, 1.0)
        blade(at, rng, x, 1.0, math.pi + rng.uniform(-0.12, 0.12), long, 0.02, MOSS, 0.5 * i / 170 + 0.2, 0.1 + 0.55 * i / 170, rng.uniform(-0.25, 0.25))
    rng, at = random.Random(233), sheet.at(14)
    for i in range(26):
        blade(at, rng, rng.uniform(-0.8, 0.8), 1.0, math.pi + rng.uniform(-0.3, 0.3), rng.uniform(0.3, 0.95), rng.uniform(0.01, 0.026), DEAD, 0.1 + 0.3 * i / 26, 0.5 * i / 26 + 0.1, rng.uniform(-0.9, 0.9))
    rng, at = random.Random(234), sheet.at(15)
    for i in range(210):
        d = i / 210
        x, y = rng.gauss(0, 0.36), 0.36 * rng.random() ** 0.8 * (1 - 0.3 * d)
        size, turn = rng.uniform(0.045, 0.075), rng.uniform(0, 2)
        for k in range(3):
            draw_leaf(sheet, at, x, y, turn + k * 2.1, size, size * 0.5, FERN, 0.1 + 0.55 * d + rng.uniform(-0.08, 0.1))
    sheet.save("undergrowth")


JOBS = {f.__name__: f for f in (clearing_earth, clearing_litter, clearing_moss, hewn_stone, old_bark, old_timber, cap_skin, leaf_mass, undergrowth)}


def paint(name):
    JOBS[name]()


def main():
    names = [a for a in sys.argv[1:] if a in JOBS] or list(JOBS)
    with multiprocessing.Pool(min(4, len(names))) as pool:
        pool.map(paint, names, 1)
    if "--show" in sys.argv:
        folder = Path(sys.argv[sys.argv.index("--show") + 1])
        tiles = []
        for name in names:
            d = Image.open(OUT / f"T_{name}_D.png").convert("RGBA")
            back = Image.new("RGBA", d.size, (40, 42, 52, 255))
            back.alpha_composite(d)
            crop = back if name in ("cap_skin", "leaf_mass", "undergrowth") else back.crop((0, 0, 1024, 1024))
            tiles.append(crop.convert("RGB").resize((800, 800), Image.LANCZOS))
        wide = min(3, len(tiles))
        sheet = Image.new("RGB", (wide * 800, -(-len(tiles) // wide) * 800))
        for i, t in enumerate(tiles):
            sheet.paste(t, (i % wide * 800, i // wide * 800))
        sheet.save(folder / "textures.png")


if __name__ == "__main__":
    main()
