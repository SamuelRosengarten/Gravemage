"""Paints the surfaces of Tools/Blender/grove_kit.py, in the way of clearing.py: smooth, with a height for everything. All of them are 1K.

    python Tools/Textures/grove.py [name ...]

The camera shows 1.6 pixels for a centimetre at the usual zoom in 4K and 2.8 at the nearest. All of them have at least 3.4 texels for one.

    grove_bark   tiles, 300 cm. Only the grain and the flakes: the plates and furrows are in the models
    grove_rock   tiles, 280 cm. Grain, pits and lichen: the beds and cracks are in the models
    grove_horn   a thorn, around it from left to right and from its foot (below) to its tip
    grove_moss   the moss of the clearing, for models: there it is a layer of the ground and no surface of its own
    grove_leaf   8 x 8 whole leaves, blades and stalks without any hole, for leaves that have the shape of a leaf: see LEAVES in grove_kit.py
    grove_herb   the same picture for what grows on the ground. The wind treats the two in different ways
"""

import math
import random
import sys

import numpy as np

import clearing as tools
from clearing import OUT, clamp, cloud, cells, hollow, image, mix, rgb, save, step


def grove_bark():
    s = (1024, 1024)
    y, x = np.mgrid[0:1024, 0:1024].astype(np.float32)
    sway = 12 * cloud(s, 151, 180) + 4 * cloud(s, 152, 40)
    at = lambda a: a[y.astype(int), (x + sway).astype(int) % 1024]
    first, second, who = cells(s, 2600, 153, 4.4)
    gap, who = at(second - first), at(who)
    flake = 1 - (1 - clamp(gap / 7)) ** 2
    own = np.random.default_rng(154).random(who.max() + 1).astype(np.float32)[who]
    grain, fine, broad = at(cloud(s, 155, 26, 1.15, (0.2, 1.7))), cloud(s, 156, 6, 1.0), cloud(s, 157, 230)
    h = clamp(0.24 + flake * (0.26 + 0.3 * own) + 0.15 * grain + 0.05 * fine)
    deep = hollow(h, 3, 9)
    colour = mix(rgb(56, 43, 40), rgb(122, 98, 84), clamp(h * 0.95 + 0.2 * grain))
    colour = mix(colour, rgb(150, 134, 120), 0.4 * step(0.6, 0.95, h + 0.14 * fine))
    colour = mix(colour, rgb(84, 80, 90), 0.5 * step(0.0, 0.9, broad))                                    # Grey where the weather comes from
    colour = mix(colour, rgb(104, 62, 46), 0.45 * step(0.25, 0.8, cloud(s, 158, 90)))                      # Red where it flaked off lately
    crust = step(0.5, 0.72, cloud(s, 159, 36, 1.4) + 0.25 * fine) * step(0.3, 0.6, h)
    colour = mix(colour, rgb(126, 136, 112), 0.5 * crust)
    save("grove_bark", colour * (0.5 + 0.5 * deep)[..., None], h, 0.84 + 0.08 * grain, 9, deep)


def grove_rock():
    s = (1024, 1024)
    broad, lump, mid, fine = cloud(s, 171, 320), cloud(s, 172, 90), cloud(s, 173, 24, 1.4), cloud(s, 174, 5, 0.9)
    first, second, who = cells(s, 420, 175)
    own = np.random.default_rng(176).random((who.max() + 1, 2)).astype(np.float32)[who]
    planes = tools.blur(own[..., 0], 4)                                       # Shallow faces where flakes came off
    seam = np.exp(-((second - first) / 2.4) ** 2) * step(0.35, 0.8, own[..., 1])
    pits = step(0.55, 0.9, cloud(s, 177, 9, 0.9) + 0.3 * lump)
    h = clamp(0.52 + 0.1 * lump + 0.16 * (planes - 0.5) + 0.08 * mid + 0.05 * fine - 0.2 * pits - 0.06 * seam)
    deep = hollow(h, 3, 9)
    colour = mix(rgb(84, 82, 88), rgb(146, 140, 134), clamp(0.5 + 0.25 * broad + 0.25 * mid + 0.18 * (planes - 0.5) + 0.16 * fine))
    colour = mix(colour, rgb(138, 112, 88), 0.42 * step(0.05, 0.9, cloud(s, 178, 150)))
    colour = mix(colour, rgb(70, 74, 92), 0.45 * step(0.1, 0.9, cloud(s, 179, 190)))
    colour = colour * (1 - 0.34 * pits)[..., None] * (1 - 0.12 * seam)[..., None]
    rng = random.Random(180)
    y, x = np.mgrid[0:1024, 0:1024].astype(np.float32)
    for _ in range(95):
        cx, cy, r = rng.uniform(0, 1024), rng.uniform(0, 1024), rng.choice((6, 8, 11, 16, 24))
        dx, dy = np.minimum(np.abs(x - cx), 1024 - np.abs(x - cx)), np.minimum(np.abs(y - cy), 1024 - np.abs(y - cy))
        d = np.hypot(dx, dy) / r + 0.4 * mid + 0.22 * fine
        on, ring = step(1.0, 0.82, d), np.exp(-((d - 0.8) / 0.15) ** 2)
        colour = mix(colour, rng.choice((rgb(160, 162, 138), rgb(150, 128, 82), rgb(122, 140, 134))) * (0.7 + 0.3 * ring)[..., None], on * 0.7)
        h = h + 0.02 * on
    save("grove_rock", clamp(colour * (0.55 + 0.45 * deep)[..., None]), clamp(h), 0.78 + 0.1 * mid, 11, deep)


def grove_horn():
    """Dark wood at its foot, horn in the middle, pale and worn at its tip, with rings of growth."""
    s = (512, 512)
    y, x = np.mgrid[0:512, 0:512].astype(np.float32)
    t = 1 - y / 511                                                         # 0 at the foot
    grain, lump, fine = cloud(s, 191, 40, 1.1, (0.12, 2.0)), cloud(s, 192, 90), cloud(s, 193, 6, 1.0)
    rings = 0.5 + 0.5 * np.sin((t + 0.025 * lump) * 92 * (1.1 - 0.4 * t))
    h = clamp(0.5 + 0.22 * grain + 0.14 * rings * (1 - t) + 0.06 * fine)
    colour = mix(rgb(58, 42, 38), rgb(126, 92, 70), step(0.06, 0.42, t + 0.1 * grain))
    colour = mix(colour, rgb(186, 160, 126), step(0.4, 0.86, t + 0.1 * grain))
    colour = mix(colour, rgb(92, 34, 30), 0.55 * step(0.9, 0.99, t + 0.05 * grain))                        # Something was caught on it
    save("grove_horn", colour * (0.74 + 0.36 * h)[..., None], h, 0.5 + 0.16 * (1 - t), 8)


def grove_moss():
    colour, h, rough, deep = tools.moss_field((1024, 1024), 41)
    save("grove_moss", colour, h, rough, 9, deep)


# What the cells are is written in LEAVES of grove_kit.py. (dark, body, light, vein)
BROAD = {
    0: ((44, 17, 17), (104, 42, 31), (150, 74, 46), (176, 112, 76)), 1: ((36, 14, 19), (84, 30, 32), (122, 52, 44), (150, 88, 72)),
    2: ((58, 26, 18), (132, 66, 36), (178, 108, 58), (204, 150, 96)), 3: ((38, 24, 22), (88, 58, 46), (128, 92, 70), (160, 124, 96)),
    4: ((38, 17, 21), (82, 36, 38), (116, 60, 54), (140, 88, 76)), 5: ((18, 32, 24), (44, 68, 42), (78, 102, 60), (116, 138, 88)),
    6: ((18, 34, 36), (44, 74, 70), (80, 116, 102), (122, 158, 138)), 7: ((42, 34, 28), (100, 82, 60), (146, 124, 90), (180, 160, 122)),
}
NEEDLES = (16, 17, 18, 19)
NARROW = {
    8: ((48, 40, 26), (116, 96, 54), (182, 158, 98)), 9: ((20, 36, 36), (50, 80, 72), (108, 142, 118)), 10: ((40, 32, 32), (94, 78, 68), (152, 132, 110)), 11: ((36, 16, 20), (88, 40, 38), (136, 80, 62)),
    # Needles and what is fine: seen from far a twig is one shape with teeth of light
    16: ((22, 38, 32), (56, 86, 66), (122, 150, 106)), 17: ((18, 32, 34), (50, 78, 74), (112, 140, 122)), 18: ((34, 24, 18), (84, 58, 36), (132, 96, 58)), 19: ((24, 36, 20), (68, 84, 42), (132, 140, 76)),
    20: ((40, 20, 24), (92, 50, 52), (146, 96, 88)), 21: ((96, 92, 82), (168, 162, 148), (212, 208, 196)), 22: ((16, 14, 14), (36, 31, 30), (62, 54, 50)),
    12: ((34, 24, 24), (66, 48, 44), (98, 76, 66)), 13: ((26, 38, 22), (60, 80, 40), (112, 126, 64)), 14: ((52, 30, 30), (96, 62, 56), (134, 98, 84)), 15: ((120, 116, 108), (176, 170, 158), (214, 208, 192)),
}


def leaves(name):
    n, c = 1024, 128
    colour = np.zeros((n, n, 3), np.float32)
    y, x = np.mgrid[0:c, 0:c].astype(np.float32)
    u, t = (x + 0.5) / c * 2 - 1, 1 - (y + 0.5) / c                          # Across from -1 to 1, and 0 at the stalk
    for cell in sorted({*BROAD, *NARROW}):
        pad = lambda seed, size, slope=1.5, stretch=(1, 1): cloud((c * 2, c * 2), 2000 + cell * 10 + seed, size, slope, stretch)[:c, :c]
        lump, fine = pad(0, 70), pad(1, 8, 1.0)
        if cell in BROAD:
            dark, body, light, vein = (rgb(*q) * 1.3 for q in BROAD[cell])
            rib = np.exp(-(u / 0.045) ** 2)
            side = (t * 7.5 - np.abs(u) * 2.1 + 0.16 * lump) % 1.0           # Veins that leave the rib and run to the rim
            veins = np.exp(-((side - 0.5) / 0.075) ** 2) * step(0.04, 0.16, np.abs(u))
            between = 0.5 - 0.5 * np.cos(side * math.tau)                    # The skin is blown up between them
            a = mix(body, light, clamp(0.36 * between + 0.34 * lump + 0.26 * t))
            a = mix(a, dark, clamp(0.55 * step(0.45, 1.0, np.abs(u)) + 0.5 * step(0.35, 0.9, pad(2, 40)) + 0.3 * step(0.3, 0.0, t)))
            a = mix(a, dark * 0.8, 0.6 * step(0.5, 0.62, pad(3, 20)))        # Spots of rot
            a = mix(a, vein, clamp(0.34 * veins + 0.6 * rib * (1 - 0.5 * t)))
            a = a * np.where(u < 0, 1.07, 0.93)[..., None]                   # The two halves never lie in the same light
        else:
            dark, body, light = (rgb(*q) for q in NARROW[cell])
            if cell in NEEDLES:
                # Rows of needles to both sides of a twig, slanted towards its tip
                row = (t * 15 - np.abs(u) * 3.4 + 0.1 * lump) % 1.0
                strand = 1.6 * np.exp(-((row - 0.5) / 0.2) ** 2) - 0.7
            else:
                strand = pad(4, 16, 1.1, (0.1, 2.4)) if cell != 13 else pad(4, 9)
            a = mix(mix(dark, body, step(0.0, 0.45, t)), light, clamp(step(0.4, 1.05, t) * 0.8 + 0.3 * strand))
            a = a * (1 - 0.3 * np.exp(-(u / 0.12) ** 2))[..., None]
        a = a * (1 + 0.12 * fine)[..., None]
        top, left = cell // 8 * c, cell % 8 * c
        colour[top:top + c, left:left + c] = a
    image(np.dstack([clamp(colour), np.ones((n, n), np.float32)])).save(OUT / f"T_{name}_D.png")
    print(f"{name}: {n} x {n}, brightness {colour.mean():.2f}")


JOBS = {"grove_bark": grove_bark, "grove_rock": grove_rock, "grove_horn": grove_horn, "grove_moss": grove_moss, "grove_leaf": lambda: leaves("grove_leaf"), "grove_herb": lambda: leaves("grove_herb")}

if __name__ == "__main__":
    for job in [a for a in sys.argv[1:] if a in JOBS] or JOBS:
        JOBS[job]()
