"""Draws the paintings of the Blood Altar: polished marble, walls of bones, the soaked carpet, gilded ornaments, glowing and woven
blood, and its glass. Writes them to Tools/Textures/source like draw.py. Existing files are kept unless --redraw.

    python Tools/Textures/altar.py [name ...] [--redraw] ; python Tools/Textures/process.py altar_marble bone_wall ...
"""

import math
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from draw import KEY, OUT, cells, cloud_noise, pixels, pointed, tones, wave_noise, wrapped

GOLD = [(24, 14, 14), (48, 28, 20), (80, 50, 26), (118, 78, 34), (160, 112, 48), (204, 156, 76), (240, 206, 132)]
BONE = [(20, 14, 18), (44, 32, 32), (76, 60, 52), (112, 94, 76), (148, 128, 102), (184, 164, 132), (214, 198, 164)]
BLOOD = [(22, 3, 9), (40, 5, 13), (64, 8, 17), (94, 13, 21), (132, 24, 28)]


def lit(height, strength, shift=1):
    """Brightness of a relief under light from the upper left."""
    return np.clip((np.roll(height, -shift, (0, 1)) - np.roll(height, shift, (0, 1))) * -strength, -0.4, 0.5)


def altar_marble():
    """Black slabs with red diamonds at their corners, set in tarnished gold. Worn, cracked, and never quite washed."""
    n, step, rng = 512, 128, np.random.default_rng(201)
    y, x = np.mgrid[0:n, 0:n]
    row, column = y // step, x // step
    u, v = x % step - step / 2 + 0.5, y % step - step / 2 + 0.5
    part = rng.random((n // step, n // step))[row, column]
    # Every slab was cut from another block: its veins stop at the joint
    shift = rng.integers(0, n, (2, n // step, n // step))
    a, b = (y + shift[0][row, column]) % n, (x + shift[1][row, column]) % n
    soft, fine, veins = cloud_noise(n, 202, 2.0, 3), cloud_noise(n, 203, 1.6, 12), cloud_noise(n, 204, 2.1, 4)
    ridge = np.clip(1 - np.abs(veins[a, b] - 0.5) * 22, 0, 1) * np.clip(soft[a, b] * 2 - 0.5, 0, 1)
    thin = np.clip(1 - np.abs(cloud_noise(n, 205, 1.9, 7)[a, b] - 0.5) * 30, 0, 1)
    wear = cloud_noise(n, 206, 2.2, 2)
    value = 0.2 + 0.16 * part + 0.18 * (soft[a, b] - 0.5) + 0.1 * (fine - 0.5) + 0.46 * ridge + 0.2 * thin * soft[a, b] + 0.1 * (wear - 0.5)
    corner = (step / 2 - np.abs(u)) + (step / 2 - np.abs(v))
    side = np.minimum(step / 2 - np.abs(u), step / 2 - np.abs(v))
    light = (np.minimum(u, v) < -step / 2 + 4) * 0.16 - (np.maximum(u, v) > step / 2 - 4) * 0.1
    image = tones([(20, 17, 26), (33, 29, 40), (47, 42, 55), (63, 57, 71), (84, 77, 91), (114, 105, 117), (156, 146, 152)], value + light)
    red = corner < 36
    image[red] = tones([(46, 8, 16), (72, 12, 22), (102, 18, 28), (134, 28, 36), (168, 50, 50), (200, 92, 82)], 0.3 + 0.9 * (value - 0.2) + 0.16 * (corner < 30) * ((u + v) % step > step / 2))[red]
    gold = (corner >= 33) & (corner < 38)
    image[gold] = tones(GOLD[1:], 0.28 + 0.5 * fine + 0.3 * (wear - 0.4))[gold]
    image[(side < 1.2) & (corner >= 38)] = (6, 5, 9)
    # Cracks follow cells, but only where something heavy fell
    edge = cells(n // 2, 46, 207)[0].repeat(2, 0).repeat(2, 1) + (fine - 0.5) * 4
    crack = (edge < 1.1) & (wear > 0.6)
    image[np.roll(crack, 1, (0, 1)) & ~crack] = (88, 80, 92)
    image[crack] = (5, 4, 8)
    dried = (cloud_noise(n, 208, 2.3, 3) > 0.84) & (fine > 0.34)
    image[dried] = (image[dried] * 0.45 + np.array(BLOOD[2]) * 0.75).astype(np.uint8)
    return pixels(Image.fromarray(image), 2)


def _quiet(part, side, n, seed):
    """A floor to fight on: slabs of one cold, dark colour that hardly differ, and joints that are only a little darker. Everything that
    happens on it has to be brighter than this."""
    soft, fine, veins = cloud_noise(n, seed, 2.3, 2), cloud_noise(n, seed + 1, 1.8, 8), cloud_noise(n, seed + 2, 2.3, 2)
    vein = np.clip(1 - np.abs(veins - 0.5) * 34, 0, 1) * np.clip(soft * 2 - 0.9, 0, 1)
    value = 0.38 + 0.2 * (part - 0.5) + 0.24 * (soft - 0.5) + 0.1 * (fine - 0.5) + 0.16 * vein + 0.1 * (np.roll(side, 2, (0, 1)) < 1.5)
    image = tones([(21, 19, 27), (25, 23, 32), (29, 26, 37), (33, 30, 42), (38, 34, 47), (44, 40, 54)], value)
    image[side < 1.5] = (13, 11, 17)
    return pixels(Image.fromarray(image), 2)


def quiet_marble():
    """Polished slabs of 320 cm, laid in a square."""
    n, step = 512, 256
    y, x = np.mgrid[0:n, 0:n]
    side = np.minimum(np.minimum(x % step, step - 1 - x % step), np.minimum(y % step, step - 1 - y % step))
    return _quiet(np.random.default_rng(291).random((2, 2))[y // step, x // step], side.astype(float), n, 292)


def quiet_slabs():
    """The same stone where nobody polished it: broad slabs without any order."""
    edge, cell, _, _ = cells(512, 9, 296)
    return _quiet(np.random.default_rng(297).random(9)[cell], edge + (cloud_noise(512, 298, 1.9, 5) - 0.5) * 5, 512, 299)


def _skull(d, x, y, r, rng, tone):
    """Seen from the front, a little from above. Light from the upper left."""
    bone = lambda k: BONE[max(0, min(6, k + tone))]
    d.ellipse([x - r - 2, y - r - 1, x + r + 3, y + r + 2], fill=BONE[0])
    d.rounded_rectangle([x - r * 0.56, y + r * 0.3, x + r * 0.58, y + r * 1.24], 2, fill=bone(2))
    d.ellipse([x - r, y - r, x + r, y + r * 0.72], fill=bone(3))
    d.ellipse([x - r * 0.9, y - r * 0.94, x + r * 0.56, y + r * 0.34], fill=bone(4))
    d.ellipse([x - r * 0.68, y - r * 0.8, x + r * 0.12, y - r * 0.12], fill=bone(5))
    for side in (-1, 1):
        cx = x + side * r * 0.42
        d.ellipse([cx - r * 0.3, y - r * 0.08, cx + r * 0.3, y + r * 0.46], fill=(9, 6, 10))
        d.arc([cx - r * 0.34, y - r * 0.14, cx + r * 0.34, y + r * 0.5], 190, 340, fill=bone(5), width=1)
    d.polygon([(x, y + r * 0.36), (x - r * 0.14, y + r * 0.66), (x + r * 0.14, y + r * 0.66)], fill=(12, 8, 12))
    for k in range(-2, 3):
        d.line([(x + k * r * 0.2, y + r * 0.84), (x + k * r * 0.2, y + r * 1.16)], fill=BONE[1])
    d.line([(x - r * 0.5, y + r * 0.82), (x + r * 0.5, y + r * 0.82)], fill=bone(5))
    if rng.random() < 0.3:
        # It was opened
        a = (x + rng.uniform(-0.5, 0.3) * r, y - r * 0.9)
        d.line([a, (a[0] + r * 0.2, a[1] + r * 0.36), (a[0] - r * 0.1, a[1] + r * 0.62)], fill=(18, 12, 16), width=2)


def bone_wall():
    """An ossuary: courses of skulls between the knobs of stacked thigh bones."""
    n, rng = 384, random.Random(211)
    image = Image.new("RGB", (n, n), (12, 8, 12))
    d = ImageDraw.Draw(image)
    for band in range(3):
        top = band * 128
        for k in range(36):
            for level in range(4):
                x, y, r = (k + 0.5 * (level % 2)) * n / 36 + rng.uniform(-1, 1), top + 50 + level * 9.5 + rng.uniform(-1, 1), rng.uniform(5.0, 6.2)
                tone = rng.choice((-1, -1, 0, 0, 1))
                for px, py in wrapped(n, x, y, 9):
                    d.ellipse([px - r, py - r, px + r + 1, py + r + 1], fill=BONE[0])
                    d.ellipse([px - r, py - r, px + r - 1, py + r - 1], fill=BONE[2 + tone])
                    d.ellipse([px - r + 1, py - r + 1, px + r * 0.3, py + r * 0.3], fill=BONE[4 + tone])
                    d.point((px + 1, py + 1), fill=BONE[1])
        for x, y, side in ((rng.uniform(0, n), top + 92 + rng.uniform(0, 4) + 8 * (k % 2), 1) for k in range(15)):
            long = rng.uniform(40, 62)
            for px, py in wrapped(n, x, y, 70):
                d.line([(px, py + 2), (px + long, py + 2)], fill=BONE[0], width=7)
                d.line([(px, py), (px + long, py)], fill=BONE[3], width=5)
                d.line([(px, py - 1), (px + long, py - 1)], fill=BONE[5], width=1)
        for row, y, count in ((0, top + 27, 11), (1, top + 120, 11)):
            for k in range(count):
                x, r, tone = (k + 0.5 * row + 0.25) * n / count + rng.uniform(-2, 2), rng.uniform(14.5, 16.5), rng.choice((-1, 0, 0, 1))
                up = rng.uniform(-2, 2)
                state = rng.getstate()
                for px, py in wrapped(n, x, y + up, 30):
                    rng.setstate(state)
                    _skull(d, px, py, r, rng, tone)
    image = np.asarray(image).copy()
    soft, run = cloud_noise(n, 212, 2.2, 2), wave_noise(n, 213, ((2, 6, 1.0), (8, 15, 0.7)), 0.25)
    image = (image * (0.78 + 0.4 * soft)[..., None]).clip(0, 255).astype(np.uint8)
    wet = run > 0.74
    image[wet] = (image[wet] * np.array([0.72, 0.3, 0.3])).astype(np.uint8)
    return pixels(Image.fromarray(image), 3)


def soaked_carpet():
    """One width of a runner: borders of gold thread at the left and right, and a red field that has drunk too much."""
    n = 256
    y, x = np.mgrid[0:n, 0:n]
    mirror = np.minimum(x, n - 1 - x)
    soft, fine, soak = cloud_noise(n, 221, 2.0, 2), cloud_noise(n, 222, 1.5, 10), cloud_noise(n, 223, 2.3, 2)
    weave = 0.06 * ((x + y) % 2) + 0.05 * (y % 3 == 0)
    value = 0.34 + 0.24 * (soft - 0.5) + 0.14 * (fine - 0.5) + weave
    image = tones([(28, 4, 10), (46, 6, 14), (70, 9, 18), (98, 14, 23), (130, 24, 30), (164, 46, 42)], value)
    # A damask of thorned flowers, two in the length
    v = (y % 128) - 64 + 0.5
    u = np.abs(x - n / 2 + 0.5)
    far, turn = np.hypot(u, v), np.arctan2(v, u)
    flower = (far < 17 + 9 * np.cos(turn * 4)) & ~(far < 7) | (np.abs(far - 40 - 5 * np.cos(turn * 8)) < 2.6) | ((np.abs(u - 52 - 7 * np.cos(v / 64 * math.pi)) < 2.2))
    flower |= (np.hypot(u - 52, np.abs(v) - 64) < 9 + 4 * np.cos(np.arctan2(np.abs(v) - 64, u - 52) * 3))
    image[flower] = tones([(64, 9, 16), (100, 20, 24), (138, 40, 32), (172, 72, 44), (196, 110, 62)], value * 1.05)[flower]
    border = (mirror > 7) & (mirror < 41)
    image[border] = tones([(16, 9, 16), (26, 14, 22), (38, 21, 28), (54, 30, 34)], value * 1.2)[border]
    zig = np.abs((y % 32) - 16)
    gold = border & ((np.abs(mirror - 10) < 2) | (np.abs(mirror - 38) < 2) | (np.abs(mirror - 24 - (zig - 8) * 0.9) < 2.2) | (np.hypot(mirror - 24 + 7 * np.sign((y % 32) - 16), (y % 16) - 8) < 3))
    image[gold] = tones(GOLD[1:6], value * 1.25 + 0.14)[gold]
    image[mirror < 3] = (18, 8, 12)
    wet = soak + 0.2 * (fine - 0.5) > 0.62
    image[wet] = (image[wet] * np.array([0.58, 0.4, 0.42])).astype(np.uint8)
    rim = np.abs(soak + 0.2 * (fine - 0.5) - 0.62) < 0.012
    image[rim] = (image[rim] * 0.5).astype(np.uint8)
    bare = (cloud_noise(n, 224, 1.9, 4) > 0.86) & ((y % 3 == 0) | (fine > 0.7))
    image[bare] = tones([(34, 24, 26), (58, 42, 38), (88, 66, 54)], fine)[bare]
    return pixels(Image.fromarray(image), 4)


def gilded_relief():
    """Carved and gilded: scrolls between two mouldings. Most of the gold has gone black, and something has run down it."""
    n = 256
    plan = Image.new("L", (n * 2, n * 2), 0)
    d = ImageDraw.Draw(plan)
    for base in (0, n):
        for k in range(4):
            cx = k * n // 2 + n // 4
            for side in (-1, 1):
                # A spiral that opens into the next one, with leaves along its back
                path = [(cx + side * (52 - t * 4.2) * math.cos(t * 0.62 + 0.4) * 0.9, base + 128 + (56 - t * 4.4) * math.sin(t * 0.62 + 0.4)) for t in np.linspace(0, 11, 60)]
                d.line(path, fill=210, width=11, joint="curve")
                for t in range(0, 40, 6):
                    px, py = path[t]
                    d.ellipse([px - 8 + side * 9, py - 8, px + 8 + side * 9, py + 8], fill=170)
            d.ellipse([cx - 15, base + 113, cx + 15, base + 143], fill=255)
            d.polygon([(cx, base + 50), (cx - 17, base + 86), (cx, base + 104), (cx + 17, base + 86)], fill=230)
            d.polygon([(cx, base + 206), (cx - 17, base + 170), (cx, base + 152), (cx + 17, base + 170)], fill=230)
        for top, high, level in ((0, 16, 235), (20, 8, 150), (228, 8, 150), (240, 15, 235)):
            d.rectangle([0, base + top, n * 2, base + top + high], fill=level)
        for k in range(32):
            d.ellipse([k * 16 + 2, base + 28, k * 16 + 14, base + 40], fill=220)
            d.ellipse([k * 16 + 2, base + 214, k * 16 + 14, base + 226], fill=220)
    relief = np.asarray(plan.filter(ImageFilter.GaussianBlur(2.6)).resize((n, n), Image.BOX), np.float32) / 255
    soft, fine, run = cloud_noise(n, 231, 2.0, 2), cloud_noise(n, 232, 1.6, 9), wave_noise(n, 233, ((2, 6, 1.0), (8, 17, 0.7)), 0.25)
    value = 0.1 + 0.42 * relief + lit(relief, 0.75) + 0.16 * (fine - 0.5) + 0.12 * (soft - 0.5)
    image = tones(GOLD, value)
    black = (soft + 0.35 * (fine - 0.5) - 0.25 * relief) > 0.5
    image[black] = tones([(10, 9, 14), (20, 18, 25), (34, 31, 38), (52, 48, 54), (78, 70, 68), (112, 96, 78)], value)[black]
    wet = (run > 0.76) & (relief > 0.12)
    image[wet] = tones(BLOOD, value * 1.1)[wet]
    image[relief < 0.05] = (9, 6, 10)
    return pixels(Image.fromarray(image), 4)


def altar_blood():
    """Blood that gives light: dark clots drift on bright veins. It runs along the height of the picture."""
    n = 256
    bend, fine, clots = cloud_noise(n, 241, 2.2, 2), cloud_noise(n, 242, 1.7, 7), cloud_noise(n, 243, 2.1, 3)
    y, x = np.mgrid[0:n, 0:n]
    # Veins of two widths that wind past each other
    wide = np.sin(x / n * math.tau * 4 + bend * 9 + 0.8 * np.sin(y / n * math.tau * 2)) * 0.5 + 0.5
    thin = np.sin(x / n * math.tau * 11 - bend * 14 + fine * 2 + 1.2 * np.sin(y / n * math.tau)) * 0.5 + 0.5
    value = 0.16 + 0.42 * wide ** 2 + 0.3 * thin ** 5 * (0.4 + wide) + 0.2 * (clots - 0.5) + 0.14 * (fine - 0.5)
    image = tones([(34, 2, 6), (62, 3, 8), (98, 4, 9), (140, 7, 10), (184, 14, 12), (222, 34, 20), (250, 84, 44)], value)
    clot = clots + 0.35 * (fine - 0.5) < 0.24
    image[clot] = tones([(20, 2, 6), (34, 3, 8), (56, 5, 10)], fine)[clot]
    return pixels(Image.fromarray(image), 4)


def woven_blood():
    """Cloth out of threads that were drawn from veins. Here and there one of gold, or one that has come loose."""
    n, rng = 256, np.random.default_rng(251)
    y, x = np.mgrid[0:n, 0:n]
    soft, fine = cloud_noise(n, 252, 2.0, 2), cloud_noise(n, 253, 1.5, 9)
    fold = np.sin(x / n * math.tau * 4 + 1.3 * np.sin(y / n * math.tau)) * 0.5 + 0.5
    a, b = x % 4, y % 4
    over = (x // 4 + y // 8) % 2 == 0
    round_ = np.where(over, 1 - np.abs(a - 1.2) / 2.8, 1 - np.abs(b - 1.2) / 2.8)
    thread = np.where(over, rng.random(n // 4)[x // 4], rng.random(n // 4)[y // 4])
    value = 0.12 + 0.4 * round_ + 0.2 * (thread - 0.5) + 0.26 * (fold - 0.4) + 0.2 * (soft - 0.5) + 0.1 * (fine - 0.5)
    image = tones([(18, 2, 8), (38, 4, 12), (64, 7, 16), (98, 11, 20), (140, 20, 26), (186, 44, 40), (224, 96, 74)], value)
    gold = thread > 0.97
    image[gold] = tones(GOLD[1:], value)[gold]
    gap = (soft > 0.8) & (round_ < 0.45)
    image[gap] = (8, 3, 7)
    return pixels(Image.fromarray(image), 4)


GLASS = {1: [(54, 6, 10), (104, 10, 14), (168, 20, 18), (224, 48, 26), (255, 112, 60)], 2: [(104, 52, 12), (168, 90, 20), (224, 140, 36), (255, 196, 84), (255, 232, 158)],
         3: [(10, 26, 50), (16, 46, 88), (28, 78, 134), (58, 124, 178), (128, 184, 212)], 4: [(66, 60, 56), (120, 110, 96), (176, 160, 134), (222, 206, 172), (246, 236, 208)],
         5: [(28, 6, 10), (52, 8, 14), (84, 12, 18), (120, 18, 22), (160, 32, 28)], 6: [(14, 34, 30), (22, 60, 50), (40, 96, 74), (80, 142, 104), (150, 196, 150)]}
LEAD = (11, 9, 13)


def _panes(labels, inside, seed, count, broken):
    """Turns a plan of colours into leaded glass. Returns colours, and where the glass is gone."""
    n = labels.shape[0]
    edge, cell, dx, dy = cells(n, count, seed)
    rng = np.random.default_rng(seed + 1)
    fine, soft = cloud_noise(n, seed + 2, 1.6, 8), cloud_noise(n, seed + 3, 2.2, 2)
    value = 0.34 + 0.34 * rng.random(count)[cell] - 0.006 * (dx + dy) + 0.2 * (fine - 0.5) + 0.24 * (soft - 0.4)
    image = np.zeros((n, n, 3), np.uint8)
    for label, colors in GLASS.items():
        here = labels == label
        image[here] = tones(colors, value)[here]
    border = np.zeros_like(inside)
    for axis in (0, 1):
        border |= labels != np.roll(labels, 1, axis)
    lead = border | np.roll(border, 1, 0) | (edge < 1.7)
    image[lead] = LEAD
    gone = broken(rng.random(count))[cell] if callable(broken) else rng.random(count)[cell] < broken
    return image, inside & ~(gone & (edge > 2.4)), lead


def _lancet_plan(kind):
    """256 x 512: a pointed window. 0 is a queen from whose hands threads fall, 1 a knight who carries his own head."""
    w, h, cx = 256, 512, 128
    plan, mask = Image.new("L", (w, h), 3), Image.new("L", (w, h), 0)
    outline = [(cx - 112, h - 6)] + pointed(cx, 112, 170, 8, 14) + [(cx + 112, h - 6)]
    ImageDraw.Draw(mask).polygon(outline, fill=255)
    d = ImageDraw.Draw(plan)
    for k in range(9):
        # Rays behind the figure
        a0, a1 = math.pi * (k - 0.25) / 8, math.pi * (k + 0.25) / 8
        d.polygon([(cx, 170)] + [(cx + math.cos(a) * 320, 170 - math.sin(a) * 320) for a in (a0, a1)], fill=1)
    d.ellipse([cx - 58, 70, cx + 58, 186], fill=2)
    d.ellipse([cx - 45, 83, cx + 45, 173], fill=5)
    if kind == 0:
        d.polygon([(cx, 88), (cx - 34, 128), (cx - 46, 210), (cx - 84, 470), (cx + 84, 470), (cx + 46, 210), (cx + 34, 128)], fill=1)
        d.polygon([(cx - 16, 190), (cx - 30, 470), (cx + 30, 470), (cx + 16, 190)], fill=5)
        d.ellipse([cx - 19, 106, cx + 19, 158], fill=4)
        for side in (-1, 1):
            d.polygon([(cx + side * 30, 196), (cx + side * 84, 262), (cx + side * 76, 284), (cx + side * 26, 246)], fill=1)
            d.ellipse([cx + side * 80 - 12, 258, cx + side * 80 + 12, 288], fill=4)
            for k in range(3):
                d.line([(cx + side * (74 + k * 7), 284), (cx + side * (64 + k * 15), 470)], fill=2, width=5)
        for k in range(5):
            d.polygon([(cx - 30 + k * 15, 104), (cx - 24 + k * 12, 74 - 8 * (k % 2)), (cx - 18 + k * 9, 104)], fill=2)
    else:
        d.polygon([(cx - 30, 176), (cx - 62, 210), (cx - 66, 330), (cx - 44, 470), (cx + 44, 470), (cx + 66, 330), (cx + 62, 210), (cx + 30, 176)], fill=4)
        d.polygon([(cx - 24, 186), (cx - 34, 470), (cx + 34, 470), (cx + 24, 186)], fill=5)
        d.polygon([(cx - 15, 178), (cx - 8, 112), (cx, 142), (cx + 7, 98), (cx + 15, 178)], fill=1)
        d.ellipse([cx - 28, 262, cx + 28, 330], fill=2)
        d.ellipse([cx - 19, 270, cx + 19, 324], fill=4)
        for side in (-1, 1):
            d.polygon([(cx + side * 62, 216), (cx + side * 74, 300), (cx + side * 26, 330), (cx + side * 22, 308), (cx + side * 50, 284)], fill=4)
    d.rectangle([0, 470, w, h], fill=2)
    d.rectangle([0, 480, w, h - 10], fill=5)
    rim = mask.filter(ImageFilter.MinFilter(21))
    labels, inside, inner = np.asarray(plan).copy(), np.asarray(mask) > 0, np.asarray(rim) > 0
    y = np.mgrid[0:h, 0:w][0]
    labels[inside & ~inner] = np.where((y // 16) % 2, 1, 2)[inside & ~inner]
    bars = (y % 118 < 4) | (np.abs(np.mgrid[0:h, 0:w][1] - cx + 0.5) < 1.5) & (y > 480)
    return labels, inside, bars


def _sheet():
    """Both lancets side by side: labels, glass, iron bars."""
    return tuple(np.concatenate(pair, axis=1) for pair in zip(_lancet_plan(0), _lancet_plan(1)))


def glass_lancets():
    labels, inside, bars = _sheet()
    image, glass, lead = _panes(labels, inside, 261, 420, lambda chance: chance < 0.07)
    image[bars & inside] = LEAD
    keep = glass | (bars | lead) & inside
    image[~keep] = KEY
    return pixels(Image.fromarray(image), 2)


def glass_cast():
    """The light of the two lancets where it falls on the floor: only every other texel, so that the stones show through."""
    labels, inside, bars = _sheet()
    image, glass, lead = _panes(labels, inside, 261, 420, lambda chance: chance < 0.07)
    image, inside, lead = image[::2, ::2], (inside & ~bars)[::2, ::2], lead[::2, ::2]
    n = image.shape[0]
    y, x = np.mgrid[0:n, 0:n]
    worn = cloud_noise(n, 262, 1.8, 4)
    image[~(inside & ~lead & ((x + y) % 2 == 0) & (worn < 0.86 - 0.5 * np.clip(np.abs(y - n / 2) / n * 2, 0, 1) ** 3))] = KEY
    return pixels(Image.fromarray(image), 4)


def glass_rose():
    """The great window behind the altar. Something came through its lower right, and the lead still hangs in the hole."""
    n = 512
    y, x = np.mgrid[0:n, 0:n]
    u, v = x - n / 2 + 0.5, y - n / 2 + 0.5
    far, turn = np.hypot(u, v), np.arctan2(v, u)
    labels = np.full((n, n), 5, np.uint8)
    petal = np.cos(turn * 12)
    labels[(far > 176)] = 3
    labels[(far > 176) & (np.cos(turn * 24) > 0.1)] = 1
    labels[(far > 224)] = 2
    labels[(far > 66) & (far < 166 + 10 * petal) & (petal > -0.35)] = 1
    labels[(far > 84) & (far < 142 + 8 * petal) & (petal > 0.35)] = 2
    labels[(far > 100) & (far < 126 + 5 * petal) & (petal > 0.66)] = 4
    labels[far < 60] = 2
    labels[far < 46] = 5
    lid = np.abs(v) < 34 * np.clip(1 - (u / 42) ** 2, 0, 1)
    labels[lid] = 4
    labels[np.hypot(u * 1.9, v) < 24] = 1
    inside = far < 250
    hole = np.hypot(u - 120, v - 120) + 60 * (cloud_noise(n, 272, 1.8, 3) - 0.5)
    image, glass, lead = _panes(labels, inside, 271, 380, lambda chance: chance < 0.06)
    stone = (np.abs(far - 171) < 6) | (np.abs(far - 63) < 5) | (far > 241) | ((np.abs(np.abs(((turn / math.tau * 12 + 0.5) % 1) - 0.5)) * far * math.tau / 12 < 3.6) & (far > 62)) & (petal < -0.4) | (np.abs(((turn / math.tau * 12) % 1) - 0.5) * far * math.tau / 12 < 4.5) & (far > 62)
    grain = cloud_noise(n, 273, 1.6, 8)
    image[stone] = tones([(20, 18, 26), (36, 33, 44), (56, 52, 64), (82, 78, 90)], 0.3 + 0.5 * grain - 0.3 * (u + v) / n)[stone]
    keep = (glass & (hole > 92)) | (stone & inside & (hole > 74)) | (lead & inside & (hole > 60) & (grain > 0.45))
    image[~keep] = KEY
    return pixels(Image.fromarray(image), 2)


def red_moon():
    """It stands behind the great window, far too near."""
    n = 512
    y, x = np.mgrid[0:n, 0:n]
    u, v = (x - n / 2 + 0.5) / (n / 2), (y - n / 2 + 0.5) / (n / 2)
    far = np.hypot(u, v)
    seas, fine = cloud_noise(n, 281, 2.1, 2), cloud_noise(n, 282, 1.6, 8)
    value = 0.62 + 0.5 * (seas - 0.55) + 0.2 * (fine - 0.5) - 0.34 * far ** 4 - 0.16 * (u + v)
    rng = random.Random(283)
    for _ in range(46):
        cx, cy, r = rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), rng.uniform(0.02, 0.1) * rng.choice((1, 1, 1.7))
        away = np.hypot(u - cx, v - cy) / r
        value += 0.1 * np.exp(-((away - 1) * 5) ** 2) * np.sign((u - cx) + (v - cy)) - 0.07 * (away < 0.9)
    image = tones([(54, 4, 8), (92, 8, 12), (134, 16, 16), (178, 30, 22), (216, 58, 34), (242, 102, 58), (255, 158, 104)], value)
    image[far > 0.985] = KEY
    return pixels(Image.fromarray(image), 2)


JOBS = {f.__name__: f for f in (altar_marble, quiet_marble, quiet_slabs, bone_wall, soaked_carpet, gilded_relief, altar_blood, woven_blood, glass_lancets, glass_cast, glass_rose, red_moon)}


def main():
    for name in [a for a in sys.argv[1:] if not a.startswith("--")] or JOBS:
        path = OUT / f"{name}.png"
        if path.exists() and "--redraw" not in sys.argv:
            print("kept", name)
            continue
        JOBS[name]().convert("RGB").save(path)
        print("drew", name)


if __name__ == "__main__":
    main()
