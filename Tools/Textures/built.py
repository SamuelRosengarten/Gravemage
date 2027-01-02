"""Paints the surfaces of Tools/Blender/built_parts.py: what people made of stone, wood, iron and cloth. In the way of clearing.py, all of them 1K.

    python Tools/Textures/built.py [name ...]

Joints, chips, staves and folds are in the models. Here is only what is finer than they are, and the colours are quiet and far apart:
stone is a warm grey, timber a silver brown, iron nearly black with rust in its hollows, canvas pale.

    built_stone    tiles, 300 cm. Chisel strokes, pits, lichen and what the rain left
    built_timber   the grain runs up. Three quarters are old wood (300 cm up, 225 across), the last one is a cut end below and torn pale wood above
    built_iron     tiles, 150 cm. Hammer marks, scale and rust
    built_moss     tiles, 300 cm. The moss of the grove without its colour, which comes from the model: green cushions, and ivy of any hue
    built_canvas   tiles, 240 cm. Weave, water marks, patches and seams, the seams running up
"""

import math
import random
import sys

import numpy as np
from PIL import Image

import clearing
from clearing import OUT, cells, clamp, cloud, hollow, mix, rgb, step

S = (1024, 1024)
# The corners of a model can only darken a painting. So all of these are painted lighter than they shall look: GAIN in built_parts.py takes it back
LIGHTER = 1.26


def save(name, colour, height, rough, bump, occlusion):
    clearing.save(name, clamp(colour * LIGHTER), height, rough, bump, occlusion)


def _at():
    return np.mgrid[0:1024, 0:1024].astype(np.float32)


def built_stone():
    broad, lump, mid, fine = cloud(S, 301, 300), cloud(S, 302, 90), cloud(S, 303, 26, 1.4), cloud(S, 304, 5, 0.9)
    # Strokes of the chisel, which change their way from field to field
    first, second, who = cells(S, 300, 307)
    own = np.random.default_rng(308).random((who.max() + 1, 3)).astype(np.float32)[who]
    ways = [cloud(S, 305 + k, 17, 1.2, way) for k, way in enumerate(((0.3, 1.5), (1.5, 0.3)))]
    strokes = 0.8 * mix(ways[0], ways[1], step(0.45, 0.55, own[..., 2]))
    spall = step(0.8, 0.86, own[..., 0]) * step(0.0, 9.0, second - first)     # Where the skin flaked off
    pits = step(0.56, 0.9, cloud(S, 309, 9, 0.9) + 0.3 * lump)
    h = clamp(0.55 + 0.09 * lump + 0.07 * mid + 0.05 * fine + 0.07 * strokes * (1 - spall) - 0.17 * spall - 0.2 * pits)
    deep = hollow(h, 3, 9)
    colour = mix(rgb(96, 92, 89), rgb(162, 154, 142), clamp(0.5 + 0.22 * broad + 0.2 * mid + 0.16 * strokes + 0.14 * fine))
    colour = mix(colour, rgb(156, 128, 98), 0.38 * step(0.1, 0.9, cloud(S, 310, 170)))
    colour = mix(colour, rgb(82, 86, 92), 0.4 * step(0.15, 0.9, cloud(S, 311, 210)))
    colour = mix(colour, rgb(178, 168, 150), 0.5 * spall)
    runs = step(0.35, 0.95, cloud(S, 312, 70, 1.3, (1.6, 0.14)))              # Rain, straight down
    colour = colour * (1 - 0.3 * pits)[..., None] * (1 - 0.24 * runs)[..., None]
    crust = step(0.62, 0.8, cloud(S, 313, 34, 1.4) + 0.22 * fine)
    colour = mix(colour, mix(rgb(150, 156, 130), rgb(176, 138, 74), step(0.5, 0.8, cloud(S, 314, 200))), 0.55 * crust)
    save("built_stone", colour * (0.52 + 0.48 * deep)[..., None], h, 0.84 + 0.07 * fine - 0.08 * runs, 9, deep)


def built_timber():
    y, x = _at()
    grain, fine, broad = cloud(S, 321, 46, 1.1, (0.07, 2.2)), cloud(S, 322, 12, 1.0, (0.1, 2.0)), cloud(S, 323, 240)
    splits = step(0.58, 0.86, cloud(S, 324, 120, 1.25, (0.035, 1.9)))
    h = 0.62 + 0.15 * grain + 0.1 * fine - 0.5 * splits
    rng = random.Random(325)
    for _ in range(16):
        cx, cy, r = rng.uniform(0, 768), rng.uniform(0, 1024), rng.uniform(7, 16)
        dy = np.minimum(np.abs(y - cy), 1024 - np.abs(y - cy))
        d = np.hypot(x - cx, dy * 0.55) / r
        h = h + np.where(d < 2.4, 0.13 * np.sin(d * 9) * np.exp(-d * 0.8), 0) - 0.28 * np.exp(-(d / 0.35) ** 2)
    colour = mix(rgb(66, 52, 44), rgb(152, 126, 100), clamp(h * 0.95 + 0.14 * grain))
    colour = mix(colour, mix(rgb(84, 80, 78), rgb(168, 160, 150), clamp(h)), 0.62 * step(-0.3, 0.7, broad + 0.3 * grain))      # Silver where the rain gets
    colour = mix(colour, rgb(70, 76, 56), 0.35 * step(0.5, 0.95, cloud(S, 326, 130)))
    last = x >= 768
    u, v = x - 896, y - 896
    d = np.hypot(u, v) + 5 * cloud(S, 327, 60)
    rings = 0.5 + 0.5 * np.sin(d * 0.66 + 2 * cloud(S, 328, 90))
    star = clamp(1 - np.abs(np.sin(np.arctan2(v, u) * 2.5 + 0.9 + 0.25 * cloud(S, 329, 50))) * d / 7) * step(6, 40, d)
    end = last & (y >= 768)
    h = np.where(end, 0.45 + 0.24 * rings + 0.05 * fine - 0.45 * star, h)
    pale = mix(rgb(120, 96, 74), rgb(186, 156, 120), rings) * (1 - 0.7 * star)[..., None]
    colour = np.where(end[..., None], pale, colour)
    torn = last & (y < 768)
    colour = np.where(torn[..., None], mix(rgb(128, 92, 62), rgb(206, 170, 122), clamp(h + 0.2 * grain)), colour)
    h = clamp(h)
    deep = hollow(h, 3, 9)
    save("built_timber", colour * (0.45 + 0.55 * deep)[..., None], h, 0.8 + 0.08 * fine, 10, deep)


def built_iron():
    first, second, who = cells(S, 900, 341)
    own = np.random.default_rng(342).random(who.max() + 1).astype(np.float32)[who]
    dents = clamp(first / 26) ** 2
    lump, mid, fine = cloud(S, 343, 120), cloud(S, 344, 22, 1.3), cloud(S, 345, 4, 0.8)
    rust = step(0.1, 0.75, cloud(S, 346, 150, 1.5) + 0.35 * mid)
    flakes = step(0.5, 0.8, cloud(S, 347, 14, 1.0)) * rust
    h = clamp(0.5 + 0.16 * dents + 0.06 * (own - 0.5) + 0.06 * mid + 0.05 * fine * (0.4 + rust) - 0.16 * flakes)
    deep = hollow(h, 3, 9)
    colour = mix(rgb(50, 49, 51), rgb(98, 95, 94), clamp(0.35 + 0.5 * (own - 0.5) + 0.5 * dents + 0.15 * fine + 0.15 * lump))
    colour = mix(colour, mix(rgb(84, 44, 28), rgb(146, 84, 46), clamp(0.5 + 0.5 * mid + 0.3 * fine)), 0.78 * rust)
    save("built_iron", colour * (0.5 + 0.5 * deep)[..., None], h, 0.46 + 0.4 * rust + 0.05 * fine, 7, deep)


def built_canvas():
    y, x = _at()
    broad, lump, fine = cloud(S, 361, 260), cloud(S, 362, 90), cloud(S, 363, 7, 0.9)
    weave = 0.5 * np.sin(x * math.tau / 8) * np.sign(np.sin(y * math.tau / 16)) + 0.5 * np.sin(y * math.tau / 8)
    folds = cloud(S, 364, 70, 1.5, (1.7, 0.2))
    h = 0.5 + 0.06 * weave + 0.14 * folds + 0.05 * lump + 0.03 * fine
    colour = mix(rgb(132, 116, 94), rgb(196, 180, 150), clamp(0.55 + 0.25 * broad + 0.22 * folds + 0.1 * fine + 0.06 * weave))
    # Water marks with a dark rim
    for k in range(3):
        field = cloud(S, 366 + k, 210)
        colour = colour * (1 - 0.2 * step(0.34, 0.4, field) * (1 - 0.6 * step(0.4, 0.5, field)))[..., None]
    colour = mix(colour, rgb(84, 88, 66), 0.34 * step(0.45, 1.0, cloud(S, 370, 120) + 0.2 * fine))
    # Seams every 80 cm, with their stitches, and a few patches
    off = np.abs((x + 3 * cloud(S, 371, 120)) % (1024 / 3) - 1024 / 6)
    seam, stitch = step(9, 6, off), step(3.2, 1.6, np.abs(off - 6)) * (np.sin(y * math.tau / 14) > 0)
    h = h + 0.2 * seam - 0.18 * np.exp(-((off - 10) / 2) ** 2)
    colour = colour * (1 - 0.16 * np.exp(-((off - 10) / 2.4) ** 2))[..., None]
    colour = mix(colour, rgb(74, 60, 48), 0.75 * stitch)
    rng = random.Random(372)
    for _ in range(4):
        cx, cy, a, b, t = rng.uniform(0, 1024), rng.uniform(0, 1024), rng.uniform(34, 62), rng.uniform(34, 62), rng.uniform(-0.3, 0.3)
        u, v = (x - cx + 512) % 1024 - 512, (y - cy + 512) % 1024 - 512
        u, v = np.abs(u * math.cos(t) + v * math.sin(t)) - a, np.abs(v * math.cos(t) - u * math.sin(t)) - b
        rim = np.maximum(u, v)
        on, thread = step(1, -1, rim), step(2.4, 1.0, np.abs(rim + 5)) * (np.sin((x + y) * math.tau / 15) > 0)
        h = h + 0.2 * on
        colour = mix(colour, colour * rgb(*rng.choice(((214, 190, 160), (178, 190, 196), (222, 206, 180)))), on)
        colour = mix(colour, rgb(70, 56, 46), 0.8 * thread)
    h = clamp(h)
    deep = hollow(h, 3, 9)
    save("built_canvas", colour * (0.6 + 0.4 * deep)[..., None], h, 0.9 + 0.04 * fine, 7, deep)


def built_moss():
    paint, masks = (np.asarray(Image.open(OUT / f"T_grove_moss_{kind}.png").convert("RGB"), np.float32) / 255 for kind in "DM")
    grey = paint @ np.array((0.3, 0.59, 0.11), np.float32)
    clearing.save("built_moss", clamp(mix(np.dstack([grey] * 3), paint, 0.3) * 0.6 / grey.mean()), masks[..., 2], masks[..., 1], 9, masks[..., 0])


if __name__ == "__main__":
    for name in sys.argv[1:] or ("built_moss", "built_stone", "built_timber", "built_iron", "built_canvas"):
        globals()[name]()
