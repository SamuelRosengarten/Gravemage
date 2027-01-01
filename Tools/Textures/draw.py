"""Draws the paintings that are easier to construct than to paint: ritual circle, stained glass, door, ivy, blood water
and foliage. Writes them to Tools/Textures/source, where process.py picks them up. Existing files are kept unless --redraw.
"""

import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "source"
KEY = (255, 0, 255)


def pixels(image, factor):
    return image.resize((image.width * factor, image.height * factor), Image.NEAREST)


def ramp(colors, value):
    return colors[max(0, min(len(colors) - 1, int(value * len(colors))))]


def rune(draw, x, y, angle, size, rng, color, width):
    """An invented letter: a stem with a few strokes at fixed angles."""
    c, s = math.cos(angle), math.sin(angle)
    place = lambda u, v: (x + (u * c - v * s) * size, y + (u * s + v * c) * size)
    draw.line([place(0, -1), place(0, 1)], fill=color, width=width)
    for _ in range(rng.randint(2, 3)):
        a, side = rng.choice((-1, -0.4, 0.3, 1)), rng.choice((-0.62, 0.62))
        draw.line([place(0, a), place(side, a + rng.choice((-0.6, 0, 0.6)))], fill=color, width=width)


def rune_circle():
    n, rng = 2048, random.Random(7)
    image = Image.new("RGB", (n, n), KEY)
    d, m = ImageDraw.Draw(image), n / 2
    red, bright = (214, 22, 26), (255, 78, 58)
    ring = lambda r, w, c=red: d.ellipse([m - r, m - r, m + r, m + r], outline=c, width=w)
    polar = lambda r, a: (m + r * math.cos(a), m + r * math.sin(a))
    ring(980, 12)
    ring(950, 5)
    ring(800, 9, bright)
    ring(772, 4)
    for i in range(36):
        rune(d, *polar(875, i * math.tau / 36), i * math.tau / 36 + math.pi / 2, 38, rng, red if i % 3 else bright, 9)
    for i in range(72):
        a = (i + 0.5) * math.tau / 72
        d.line([polar(950, a), polar(934 if i % 2 else 924, a)], fill=red, width=5)
    star = [polar(772, -math.pi / 2 + i * math.tau / 7) for i in range(7)]
    for step, w, c in ((3, 11, bright), (2, 5, red)):
        for i in range(7):
            d.line([star[i], star[(i + step) % 7]], fill=c, width=w)
    for i in range(7):
        a = -math.pi / 2 + i * math.tau / 7
        x, y = polar(786, a)
        d.ellipse([x - 62, y - 62, x + 62, y + 62], fill=KEY, outline=bright, width=9)
        d.ellipse([x - 46, y - 46, x + 46, y + 46], outline=red, width=4)
        rune(d, x, y, a + math.pi / 2, 27, rng, bright, 9)
    d.ellipse([m - 430, m - 430, m + 430, m + 430], fill=KEY)
    ring(430, 8, bright)
    ring(405, 4)
    ring(300, 6)
    ring(120, 8, bright)
    for i in range(14):
        rune(d, *polar(352, i * math.tau / 14), i * math.tau / 14 + math.pi / 2, 30, rng, red, 8)
    for turn, w, c in ((-math.pi / 2, 8, bright), (math.pi / 2, 6, red)):
        d.line([polar(300, turn + k / 3 * math.tau) for k in range(4)], fill=c, width=w)
    # An eye in the middle
    d.ellipse([m - 118, m - 118, m + 118, m + 118], fill=KEY)
    ring(120, 8, bright)
    upper = [(m + t * 100, m - 56 * (1 - t * t)) for t in np.linspace(-1, 1, 30)]
    d.line(upper, fill=bright, width=8)
    d.line([(x, 2 * m - y) for x, y in upper], fill=bright, width=8)
    d.ellipse([m - 20, m - 40, m + 20, m + 40], fill=bright)
    # Worn away in places
    a = np.asarray(image).copy()
    noise = np.random.default_rng(3).random((n // 16, n // 16)).astype(np.float32)
    noise = np.asarray(Image.fromarray(noise).resize((n, n), Image.BICUBIC))
    a[noise > 0.95] = KEY
    return Image.fromarray(a)


def stone_frame(d, outline, light, dark, rng, width):
    """Blocks that follow a path, lit from the upper left."""
    for (x0, y0), (x1, y1) in zip(outline, outline[1:]):
        length = math.hypot(x1 - x0, y1 - y0)
        nx, ny = (y1 - y0) / length * width, -(x1 - x0) / length * width
        shade = rng.uniform(0.75, 1.05) * (1.12 if (nx + ny) < 0 else 0.86)
        color = tuple(int(c * shade) for c in light)
        d.polygon([(x0, y0), (x1, y1), (x1 + nx, y1 + ny), (x0 + nx, y0 + ny)], fill=color, outline=dark)


def pointed(cx, half, spring, top, steps=9):
    """The two arcs of a gothic arch from the left spring point over the tip to the right one."""
    left = []
    for i in range(steps + 1):
        a = i / steps * math.pi / 2
        left.append((cx - half * math.cos(a) ** 1.15, spring - (spring - top) * math.sin(a)))
    return left + [(2 * cx - x, y) for x, y in reversed(left[:-1])]


def with_sides(cx, half, spring, top, base, blocks=5):
    left = [(cx - half, base + (spring - base) * i / blocks) for i in range(blocks)]
    return left + pointed(cx, half, spring, top) + [(2 * cx - x, y) for x, y in reversed(left)]


def stained_window():
    w = h = 128
    rng = random.Random(12)
    image = Image.new("RGB", (w, h), KEY)
    d = ImageDraw.Draw(image)
    cx, half, spring, top, base = 64, 30, 52, 12, 117
    path = with_sides(cx, half, spring, top, base)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(path, fill=255)
    inside, px = mask.load(), image.load()
    glass = {
        "amber": ((196, 88, 20), (240, 146, 36), (255, 206, 92)),
        "red": ((120, 14, 20), (190, 28, 26), (240, 76, 44)),
        "blue": ((22, 48, 120), (44, 92, 190), (104, 170, 236)),
        "violet": ((74, 24, 96), (126, 46, 150), (190, 96, 206)),
    }
    for y in range(h):
        for x in range(w):
            if not inside[x, y]:
                continue
            u, v = (x - cx) / 10.0, (y - top) / 12.0
            cell = (math.floor(u + v), math.floor(u - v))
            fu, fv = (u + v) % 1, (u - v) % 1
            lead = min(fu, 1 - fu, fv, 1 - fv) < 0.09 or abs(x - cx) < 1 or y in (56, 57, 86, 87)
            rose = math.hypot(x - cx, y - 38)
            if rose < 15:
                petal = math.sin(math.atan2(y - 38, x - cx) * 6)
                name = "amber" if rose < 5 else "red" if petal > 0 else "blue"
                lead = rose > 13.4 or 4.6 < rose < 5.6 or abs(petal) < 0.16
            else:
                name = ("amber", "red", "amber", "blue", "violet")[(cell[0] * 3 + cell[1] * 5) % 5]
            glow = 1 - math.hypot(x - cx, (y - 72) * 0.6) / 62 + rng.uniform(-0.13, 0.13)
            px[x, y] = (16, 10, 18) if lead else ramp(glass[name], glow)
    stone_frame(d, path, (112, 116, 134), (34, 32, 46), rng, 8)
    for i in range(6):
        tone = tuple(int(c * rng.uniform(0.8, 1.05)) for c in (120, 124, 142))
        d.rectangle([cx - 42 + i * 14, base, cx - 29 + i * 14, base + 8], fill=tone, outline=(34, 32, 46))
    return pixels(image, 8)


def door():
    w = h = 160
    rng = random.Random(5)
    image = Image.new("RGB", (w, h), KEY)
    d = ImageDraw.Draw(image)
    cx, half, spring, top, base = 80, 46, 62, 16, 159
    path = with_sides(cx, half, spring, top, base, 6)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(path, fill=255)
    wood = ((40, 22, 22), (62, 34, 26), (88, 50, 32), (118, 70, 40))
    px, inside = image.load(), mask.load()
    grain = [rng.random() for _ in range(w)]
    for y in range(h):
        for x in range(w):
            if not inside[x, y]:
                continue
            plank = (x - (cx - half)) % 13
            if plank == 0 or x in (cx - 1, cx):
                px[x, y] = (22, 13, 18)
            else:
                wave = math.sin(y * 0.09 + grain[x - plank] * 9 + plank * 0.7) * grain[x]
                px[x, y] = ramp(wood, 0.42 + 0.22 * (plank < 3) + 0.22 * wave - 0.18 * (plank > 10))
    for y in (72, 104, 136):
        for x in range(cx - half + 1, cx + half):
            if abs(x - cx) > 5:
                for k in range(7):
                    px[x, y + k] = (92, 94, 108) if k == 0 else (30, 28, 38) if k == 6 else (56, 56, 68)
        for x in range(cx - half + 6, cx + half - 4, 11):
            if abs(x - cx) > 7:
                d.rectangle([x, y + 2, x + 2, y + 4], fill=(138, 140, 152))
    for side in (-1, 1):
        d.ellipse([cx + side * 11 - 5, 90, cx + side * 11 + 5, 101], outline=(176, 150, 88), width=2)
    stone_frame(d, path, (108, 112, 130), (32, 30, 44), rng, 13)
    return pixels(image, 7)


def ivy():
    n, rng = 200, random.Random(21)
    image = Image.new("RGB", (n, n), KEY)
    d = ImageDraw.Draw(image)
    greens = ((18, 34, 26), (30, 54, 34), (48, 80, 42), (78, 112, 52))
    reds = ((44, 12, 22), (84, 20, 28), (130, 34, 34), (176, 62, 42))
    leaves = []
    for strand in range(30):
        x = 8 + strand * 6.4 + rng.uniform(-3, 3)
        middle = 1 - abs(x - n / 2) / (n / 2)
        length = (0.3 + 0.7 * rng.random()) * (0.45 + 0.55 * middle) * n * 0.98
        sway = rng.uniform(0, 6)
        points = [(x + math.sin(y * 0.05 + sway) * 5, y) for y in range(0, int(length), 5)]
        if len(points) < 2:
            continue
        d.line(points, fill=(34, 24, 24), width=1)
        for px, py in points:
            for _ in range(3 if py < n * 0.35 else 2):
                leaves.append((px + rng.uniform(-7, 7), py + rng.uniform(-3, 5), rng.random(), strand % 3 == 0))
    rng.shuffle(leaves)
    for depth in (0, 1):
        for x, y, tone, red in leaves[depth::2]:
            colors, size = (reds if red else greens), rng.choice((2, 3, 3, 4))
            base = min(2, int(tone * 2) + depth)
            d.polygon([(x, y - size), (x + size, y), (x, y + size + 1), (x - size, y)], fill=colors[base])
            if depth:
                d.line([(x - size + 1, y), (x, y - size + 1)], fill=colors[base + 1])
    return pixels(image, 5)


def wave_noise(n, seed, bands, stretch=1.0):
    """Noise that repeats at the edges, from random waves with whole numbers of periods."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n] / n * math.tau
    total = np.zeros((n, n))
    for low, high, weight in bands:
        for _ in range(14):
            fx = int(rng.integers(low, high + 1)) * int(rng.choice((-1, 1)))
            fy = round(int(rng.integers(low, high + 1)) * stretch) * int(rng.choice((-1, 1)))
            total += weight * np.sin(fx * x + fy * y + rng.uniform(0, math.tau))
    return (total - total.min()) / (total.max() - total.min())


def blood_water():
    n = 256
    flow = wave_noise(n, 4, ((1, 3, 1.0), (4, 8, 0.5)), 2.2)
    ridges = 1 - np.abs(((flow * 7) % 1) - 0.5) * 2
    colors = np.array([(34, 4, 14), (54, 6, 18), (78, 10, 22), (106, 16, 26), (146, 30, 34), (196, 66, 56)], dtype=np.uint8)
    value = 0.1 + 0.5 * flow + 0.42 * np.clip(ridges - 0.72, 0, 1) / 0.28 * wave_noise(n, 9, ((2, 5, 1.0),))
    bayer = np.array([[0, 2], [3, 1]]) / 4 - 0.375
    value += np.tile(bayer, (n // 2, n // 2)) * 0.1
    return pixels(Image.fromarray(colors[np.clip((value * 6).astype(int), 0, 5)]), 4)


def water_scum():
    """What a slow river carries: rafts of leaves, twigs, clots and strings of froth. Tiles, and is empty in between."""
    n, rng = 256, random.Random(61)
    froth, drift = cloud_noise(n, 62, 2.9, 6), cloud_noise(n, 63, 2.2, 2)
    image = np.zeros((n, n, 3), np.uint8) + np.array(KEY, np.uint8)
    strings = (np.abs(froth - 0.5) < 0.02) & (drift > 0.5)
    image[strings] = tones([(92, 26, 32), (122, 46, 46), (158, 80, 70), (196, 126, 106)], np.roll(froth, 2, 0) * 0.5 + drift * 0.5)[strings]
    clots = (froth > 0.88) & (drift > 0.32)
    image[clots] = tones([(30, 4, 12), (48, 6, 16), (74, 10, 20), (110, 20, 28)], (froth - 0.88) * 8)[clots]
    image = Image.fromarray(image)
    d = ImageDraw.Draw(image)
    placed = 0
    while placed < 150:
        x, y = rng.uniform(0, n), rng.uniform(0, n)
        if drift[int(y), int(x)] < 0.5 + rng.uniform(-0.1, 0.25):
            continue
        placed += 1
        a, s, tone = rng.uniform(0, math.tau), rng.uniform(3, 5.5), rng.choice((2, 2, 3, 3, 4))
        for q in wrapped(n, x, y, 10):
            if placed % 9 == 0:
                end = (q[0] + math.cos(a) * s * 3.4, q[1] + math.sin(a) * s * 3.4)
                d.line([(q[0], q[1] + 1), (end[0], end[1] + 1)], fill=(22, 12, 18), width=2)
                d.line([q, end], fill=(150, 128, 108) if placed % 2 else (214, 200, 176), width=1)
            else:
                leaf(d, *q, a, s, REDS[tone - 1], REDS[tone + 1], REDS[max(0, tone - 2)])
    return pixels(image, 4)


def foliage():
    n, rng = 256, random.Random(8)
    image = Image.new("RGB", (n, n), (8, 18, 24))
    d = ImageDraw.Draw(image)
    tones = ((12, 28, 32), (18, 42, 40), (28, 60, 48), (44, 84, 58), (74, 116, 70))
    for layer, count in ((0, 260), (1, 260), (2, 220), (3, 120)):
        for _ in range(count):
            x, y, a = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0.9, 2.2)
            for k in range(-4, 5):
                b, length = a + k * 0.17, rng.uniform(8, 15) * (1 - abs(k) * 0.07)
                color = tones[min(4, layer + (k < 0))]
                for ox in (-n, 0, n):
                    for oy in (-n, 0, n):
                        if -20 < x + ox < n + 20 and -20 < y + oy < n + 20:
                            tip = (x + ox + math.cos(b) * length, y + oy + math.sin(b) * length)
                            d.line([(x + ox, y + oy), tip], fill=color)
    return pixels(image, 4)


def flipbook(cell, frame):
    """Sixteen looping frames in a 4x4 sheet."""
    sheet = Image.new("RGB", (cell * 4, cell * 4))
    for i in range(16):
        sheet.paste(frame(i / 16), ((i % 4) * cell, (i // 4) * cell))
    return pixels(sheet, 1024 // (cell * 4))


def drifting_noise(n, t, seed, count=26):
    """Noise that rises, and is back where it started when t reaches 1."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n] / n
    total = np.zeros((n, n))
    for _ in range(count):
        fx, fy, turns = rng.uniform(-9, 9), rng.uniform(4, 15), int(rng.integers(1, 3))
        total += np.sin(fx * x + fy * y + math.tau * turns * t + rng.uniform(0, math.tau)) / (1 + 0.1 * fy)
    return total / total.std()


def flame():
    n = 64
    # Heat only. The material turns it into colour, from the tint at the edge to a pale core.
    colors = np.array([[int(255 * h)] * 3 for h in (0.0, 0.2, 0.36, 0.52, 0.7, 0.86, 1.0)], dtype=np.uint8)
    y, x = np.mgrid[0:n, 0:n]
    u, v = (x - n / 2 + 0.5) / (n / 2), (n - 1 - y) / n

    def frame(t):
        noise = drifting_noise(n, t, 5)
        sway = 0.13 * v * np.sin(math.tau * t + v * 5) + 0.05 * noise * v
        width = 0.5 * np.clip(1.06 - v * 1.12, 0, 1) ** 0.72 * np.clip(v * 9 + 0.35, 0, 1)
        body = 1 - np.abs(u - sway) / np.maximum(width, 0.02)
        heat = body * 1.05 + noise * (0.1 + 0.26 * v) - v * 0.42 + 0.12
        return Image.fromarray(colors[np.clip((np.clip(heat, 0, 0.999) * 7).astype(int), 0, 6)])

    return flipbook(n, frame)


def smoke():
    n = 64
    y, x = np.mgrid[0:n, 0:n]
    radius = np.hypot(x - n / 2 + 0.5, y - n / 2 + 0.5) / (n / 2)

    def frame(t):
        value = np.clip(1.0 - radius * 1.25 + 0.2 * drifting_noise(n, t, 11, 18), 0, 1) * np.clip((1 - radius) * 4, 0, 1)
        gray = (np.floor(value * 6) / 6 * 200).astype(np.uint8)
        return Image.fromarray(np.dstack([gray] * 3))

    return flipbook(n, frame)


# The Blackwood

def wrapped(n, x, y, reach):
    """Every place at which a shape near the edge has to be drawn, so that the painting repeats."""
    return [(x + ox, y + oy) for ox in (-n, 0, n) for oy in (-n, 0, n) if -reach < x + ox < n + reach and -reach < y + oy < n + reach]


def cloud_noise(n, seed, slope=1.6, low=1.0):
    """Clouds without any direction that repeat at the edges. A higher slope makes them softer."""
    fy, fx = np.fft.fftfreq(n)[:, None] * n, np.fft.fftfreq(n)[None] * n
    far = np.hypot(fx, fy)
    weight = np.where(far >= low, 1 / np.maximum(far, 1) ** slope, 0)
    value = np.real(np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).standard_normal((n, n))) * weight))
    edge = np.percentile(value, (1, 99))
    return np.clip((value - edge[0]) / (edge[1] - edge[0]), 0, 1)


def cells(n, count, seed, stretch=1.0):
    """Repeating Voronoi cells: distance to the nearest edge, number of the cell, and offset from its middle."""
    rng = np.random.default_rng(seed)
    points = rng.random((count, 2)) * n
    y, x = np.mgrid[0:n, 0:n]
    dx = (x[..., None] - points[:, 0] + n / 2) % n - n / 2
    dy = ((y[..., None] - points[:, 1] + n / 2) % n - n / 2) / stretch
    far = np.hypot(dx, dy)
    order = np.argsort(far, axis=2)[..., :2]
    near = np.take_along_axis(far, order, 2)
    first = order[..., :1]
    return near[..., 1] - near[..., 0], order[..., 0], np.take_along_axis(dx, first, 2)[..., 0], np.take_along_axis(dy, first, 2)[..., 0]


def tones(colors, value):
    colors = np.array(colors, dtype=np.uint8)
    return colors[np.clip((value * len(colors)).astype(int), 0, len(colors) - 1)]


def bark():
    """Long plates of dead bark with black cracks, lit from the upper left. Old blood has run down some of them."""
    n = 256
    bend = wave_noise(n, 6, ((1, 3, 1.0), (4, 9, 0.6)), 0.4)
    ragged = wave_noise(n, 8, ((6, 14, 1.0), (15, 30, 0.7)), 0.5)
    y, x = np.mgrid[0:n, 0:n]
    # Plates are cells, stretched along the trunk, whose edges have been shaken
    edge, cell, dx, dy = cells(n, 60, 5, 6.5)
    row, column = (y + (ragged - 0.5) * 26).astype(int) % n, (x + (bend - 0.5) * 22 + (ragged - 0.5) * 9).astype(int) % n
    edge, cell, dx = edge[row, column], cell[row, column], dx[row, column]
    grain = np.sin(x / n * math.tau * 38 + bend * 20 + ragged * 5) * 0.5 + 0.5
    part = np.random.default_rng(2).random(60)[cell]
    value = 0.36 + 0.16 * part - 0.02 * dx + 0.3 * (grain - 0.5) * (0.4 + ragged) + 0.2 * (bend - 0.5)
    value[edge < 3.4] -= 0.16
    value[(np.roll(edge, 1, 1) < 1.4) & (edge >= 1.4)] += 0.2
    value[edge < 1.4] = 0.0
    image = tones([(14, 11, 18), (26, 21, 29), (41, 33, 41), (58, 47, 52), (79, 65, 65), (106, 89, 84), (138, 121, 110)], value)
    blood = (part > 0.8) & (edge > 1.4) & (grain * 0.6 + ragged * 0.5 > 0.62)
    image[blood] = tones([(26, 6, 12), (44, 8, 16), (66, 12, 20), (90, 18, 24), (112, 26, 28)], value)[blood]
    return pixels(Image.fromarray(image), 4)


def leaf(d, x, y, angle, size, dark, light, vein):
    """A pointed leaf in two halves, the upper one lit."""
    c, s = math.cos(angle), math.sin(angle)
    at = lambda u, v: (x + (u * c - v * s) * size, y + (u * s + v * c) * size)
    upper, lower = [at(-1, 0), at(-0.25, -0.52), at(0.35, -0.4), at(1.15, 0)], [at(-1, 0), at(-0.25, 0.52), at(0.35, 0.4), at(1.15, 0)]
    if c < 0:
        upper, lower = lower, upper
    d.polygon(lower, fill=dark)
    d.polygon(upper, fill=light)
    d.line([at(-1.3, 0), at(0.9, 0)], fill=vein)


REDS = ((26, 6, 16), (46, 9, 20), (74, 13, 24), (110, 20, 28), (150, 32, 32), (194, 56, 40), (228, 98, 58))


def red_leaves():
    """The mass of a crown, seen from outside."""
    n, rng = 256, random.Random(17)
    image = Image.new("RGB", (n, n), (12, 5, 14))
    d = ImageDraw.Draw(image)
    for layer, count, size in ((0, 420, 11), (1, 400, 10), (2, 330, 9), (3, 210, 8.5), (4, 80, 8)):
        for _ in range(count):
            x, y, a, s = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0.2, 2.9), size * rng.uniform(0.75, 1.15)
            for q in wrapped(n, x, y, 20):
                leaf(d, *q, a, s, REDS[layer], REDS[layer + 1], REDS[max(0, layer - 1)])
    return pixels(image, 4)


def leaf_spray():
    """Twigs full of leaves that fan out from the bottom centre. The ragged edge of every crown and bush."""
    n, rng = 192, random.Random(23)
    image = Image.new("RGB", (n, n), KEY)
    d = ImageDraw.Draw(image)
    leaves = []
    for i in range(17):
        a = -math.pi / 2 + (i - 8) * 0.185 + rng.uniform(-0.08, 0.08)
        length, x, y = rng.uniform(0.66, 1.0) * (146 - abs(i - 8) * 8.5), n / 2, n - 22
        points = [(x, y)]
        for k in range(int(length / 8)):
            a += rng.uniform(-0.09, 0.09)
            x, y = x + math.cos(a) * 8, y + math.sin(a) * 8
            points.append((x, y))
            if k > 1:
                for side in (-1, 1):
                    leaves.append((x, y, a + side * rng.uniform(0.6, 1.2), rng.uniform(6.5, 10), k * 8 / length))
        leaves.append((x, y, a, 9, 1.0))
        d.line(points, fill=(30, 16, 24), width=2)
    rng.shuffle(leaves)
    leaves.sort(key=lambda q: q[4] + rng.uniform(0, 0.5))
    for x, y, a, s, out in leaves:
        tone = max(0, min(5, int(1 + out * 3 + rng.uniform(-1, 1.3) - (y - n / 2) / 70)))
        leaf(d, x + math.cos(a) * s, y + math.sin(a) * s, a, s, REDS[tone], REDS[tone + 1], REDS[max(0, tone - 1)])
    return pixels(image, 5)


def pebble(d, x, y, r, tones, flat=0.72):
    """A round stone: shadow on the lower right, a dark rim, and a light side on the upper left."""
    low = r * flat
    d.ellipse([x - r + 1, y - low + 2, x + r + 2, y + low + 2.5], fill=(17, 13, 21))
    d.ellipse([x - r, y - low, x + r, y + low], fill=tones[0])
    for k, (size, shift) in enumerate(((0.86, 0.06), (0.62, 0.2), (0.32, 0.36))):
        if r * size >= 1:
            cx, cy = x - r * shift, y - low * shift
            d.ellipse([cx - r * size, cy - low * size, cx + r * size, cy + low * size], fill=tones[k + 1])


def forest_floor():
    """Bare earth in three colours: wet and violet in the hollows, brown where it is trodden, and a grey crust with cracks.

    Grass, leaves and bones are models that stand on it (Tools/Blender/kit_ground.py), so here are only stones, roots and soil.
    One texel is one pixel of the screen.
    """
    n, rng = 512, random.Random(31)
    low, soil, rough = cloud_noise(n, 12, 2.0, 5), cloud_noise(n, 17, 2.1, 5), cloud_noise(n, 13, 1.9, 12)
    lit = np.clip((np.roll(rough, 2, (0, 1)) - np.roll(rough, -2, (0, 1))) * -0.9, -0.16, 0.16)
    grit = np.random.default_rng(4).random((n, n))
    value = 0.24 + 0.2 * low + 0.14 * rough + lit + 0.1 * (grit > 0.965) - 0.1 * (grit < 0.03)
    ragged = soil + (rough - 0.5) * 0.22
    image = tones([(34, 26, 34), (45, 35, 41), (57, 45, 48), (70, 56, 56), (86, 69, 65), (106, 86, 78)], value * 1.25)
    wet = low + (rough - 0.5) * 0.2 < 0.24
    image[wet] = tones([(25, 20, 31), (33, 27, 39), (42, 35, 47), (53, 45, 57)], value * 1.3)[wet]
    crust = (ragged > 0.74) & ~wet
    image[crust] = tones([(46, 40, 47), (60, 53, 58), (74, 66, 69), (90, 81, 80), (108, 98, 93)], value * 1.15)[crust]
    # The crust has dried into plates
    edge = cells(n // 2, 64, 19)[0].repeat(2, 0).repeat(2, 1)
    crack = (edge + (rough - 0.5) * 5 < 1.3) & (ragged > 0.76) & ~wet
    image[np.roll(crack, 1, 0) & ~crack & crust] = (116, 105, 99)
    image[crack] = (22, 18, 27)
    image = Image.fromarray(image)
    d = ImageDraw.Draw(image)
    # Roots that surface and dive again
    for _ in range(11):
        x, y, a = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, math.tau)
        for k in range(rng.randint(9, 20)):
            a += rng.uniform(-0.35, 0.35)
            end, wide = (x + math.cos(a) * 6, y + math.sin(a) * 6), 3 if k < 9 else 2
            for px, py in wrapped(n, x, y, 10):
                q = (px + end[0] - x, py + end[1] - y)
                d.line([(px + 1, py + 2), (q[0] + 1, q[1] + 2)], fill=(18, 13, 20), width=wide)
                d.line([(px, py), q], fill=(74, 55, 52), width=wide)
                d.line([(px, py - 1), (q[0], q[1] - 1)], fill=(112, 88, 76), width=1)
            x, y = end
    stones = (((48, 46, 62), (74, 73, 90), (104, 104, 120), (144, 145, 156)), ((56, 46, 52), (86, 72, 74), (120, 104, 100), (164, 148, 136)), ((36, 32, 46), (54, 50, 66), (76, 72, 88), (104, 101, 116)))
    gathered = cloud_noise(n, 21, 2.2, 4)
    for _ in range(330):
        x, y = rng.uniform(0, n), rng.uniform(0, n)
        if gathered[int(y), int(x)] < rng.uniform(0.2, 0.75):
            continue
        r, colours = min(13, 1.8 / rng.uniform(0.13, 1.0) ** 0.95), rng.choice(stones)
        flat = rng.uniform(0.66, 0.9)
        for q in wrapped(n, x, y, 20):
            pebble(d, *q, r, colours, flat)
    for _ in range(34):
        x, y, a, s, tone = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, math.tau), rng.uniform(6, 9), rng.choice((0, 0, 1, 1, 2))
        for px, py in wrapped(n, x, y, 14):
            leaf(d, px + 1, py + 2, a, s, (14, 9, 16), (14, 9, 16), (14, 9, 16))
            leaf(d, px, py, a, s, REDS[tone], REDS[tone + 1], REDS[max(0, tone - 1)])
    return pixels(image, 2)


def forest_road():
    """Old paving that sinks into black mud. Between the stones stands what has run down the road."""
    n = 384
    edge, cell, dx, dy = cells(n, 88, 14)
    rough = cloud_noise(n, 15, 1.2, 4)
    sunk = cloud_noise(n, 16, 2.0)
    grit = np.random.default_rng(6).random((n, n))
    part = np.random.default_rng(7).random(88)[cell]
    joint = 4.2 + rough * 6 + np.clip(sunk - 0.6, 0, 1) * 62 * (0.5 + part)
    value = 0.42 + 0.2 * part - 0.009 * dx - 0.012 * dy + 0.3 * (rough - 0.5) + 0.08 * (grit - 0.5)
    value[(edge - joint) < 3] -= 0.2
    value[(np.roll(np.roll(edge - joint, 1, 0), 1, 1) < 0) & (edge > joint)] += 0.24
    image = tones([(28, 25, 36), (42, 40, 54), (58, 57, 72), (76, 76, 92), (96, 97, 112), (120, 121, 134), (146, 147, 156)], value)
    mud = tones([(28, 23, 32), (40, 33, 41), (55, 45, 50), (72, 59, 60), (90, 75, 71)], 0.12 + rough * 0.6 + (grit - 0.5) * 0.24)
    low = edge <= joint
    image[low] = mud[low]
    puddle = low & (sunk > 0.72) & (rough < 0.56)
    image[puddle] = tones([(38, 5, 12), (54, 7, 16), (72, 10, 19), (100, 18, 25)], np.clip(rough * 1.7, 0, 1))[puddle]
    image = Image.fromarray(image)
    d, rng = ImageDraw.Draw(image), random.Random(9)
    for _ in range(120):
        x, y, a, s, tone = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, math.tau), rng.uniform(4, 7), rng.choice((1, 2, 3))
        for px, py in wrapped(n, x, y, 12):
            leaf(d, px, py, a, s, REDS[tone], REDS[tone + 1], REDS[tone - 1])
    return pixels(image, 3)


def tent_cloth():
    """Canvas that was patched, slept under, burnt and bled on. The weave runs along the sheet, stains run down."""
    n, rng = 256, random.Random(41)
    y, x = np.mgrid[0:n, 0:n]
    fold = np.sin(x / n * math.tau * 5 + 1.6 * np.sin(y / n * math.tau)) * 0.5 + 0.5
    dirt = wave_noise(n, 42, ((1, 3, 1.0), (4, 9, 0.6)), 0.6)
    weave = ((x + y) % 2) * 0.05 + ((y % 4) == 0) * 0.05
    value = 0.38 + 0.24 * fold + 0.42 * (dirt - 0.5) + weave - 0.05
    image = Image.fromarray(tones([(40, 32, 38), (62, 50, 50), (88, 72, 64), (116, 97, 80), (144, 124, 98), (172, 152, 120), (196, 178, 146)], value))
    d = ImageDraw.Draw(image)
    for _ in range(7):
        px, py, w, h = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(22, 40), rng.uniform(20, 34)
        tone = rng.choice(((92, 66, 58), (110, 92, 80), (78, 62, 70)))
        for qx, qy in wrapped(n, px, py, 44):
            d.rectangle([qx, qy, qx + w, qy + h], fill=tone, outline=(46, 34, 40))
            for k in range(0, int(w), 5):
                d.line([(qx + k, qy - 2), (qx + k, qy + 2)], fill=(200, 184, 150))
                d.line([(qx + k, qy + h - 2), (qx + k, qy + h + 2)], fill=(200, 184, 150))
    image = np.asarray(image).copy()
    burn = wave_noise(n, 44, ((1, 2, 1.0), (4, 7, 0.5), (12, 25, 0.25)))
    stain = wave_noise(n, 45, ((1, 3, 1.0), (6, 13, 0.5)), 0.4)
    image[stain > 0.8] = tones([(52, 10, 18), (78, 14, 22), (108, 22, 28), (136, 36, 36)], value)[stain > 0.8]
    image[burn > 0.8] = (58, 38, 34)
    image[burn > 0.83] = tones([(12, 9, 14), (20, 15, 20), (32, 24, 28)], value)[burn > 0.83]
    return pixels(Image.fromarray(image), 4)


def blood_pool():
    """A puddle with splashes around it, for the ground."""
    n, rng = 192, random.Random(52)
    y, x = np.mgrid[0:n, 0:n]
    noise = wave_noise(n, 53, ((1, 3, 1.0), (4, 8, 0.6)))
    far = np.hypot(x - n / 2, y - n / 2) / (n / 2)
    body = 0.62 - far + (noise - 0.5) * 0.75
    for _ in range(46):
        a, r, s = rng.uniform(0, math.tau), rng.uniform(0.45, 0.9), rng.uniform(1.5, 6.5) * 1.1
        cx, cy = n / 2 + math.cos(a) * r * n / 2, n / 2 + math.sin(a) * r * n / 2
        u, v = (x - cx) * math.cos(a) + (y - cy) * math.sin(a), -(x - cx) * math.sin(a) + (y - cy) * math.cos(a)
        body = np.maximum(body, 0.3 * (1 - np.hypot(u / (s * 1.7), v / s)))
    image = np.zeros((n, n, 3), dtype=np.uint8) + np.array(KEY, dtype=np.uint8)
    shine = np.clip(body * 1.5 + (noise - 0.4) * 0.5, 0, 0.7) + 0.4 * (np.abs(noise - 0.62) < 0.018) * (body > 0.1)
    inside = body > 0
    image[inside] = tones([(34, 4, 11), (46, 6, 13), (62, 8, 16), (82, 12, 20), (108, 20, 27), (158, 58, 58)], shine)[inside]
    return pixels(Image.fromarray(image), 5)


# The Red Ford

MUD = ((18, 14, 22), (28, 22, 29), (41, 32, 36), (56, 44, 44), (74, 59, 54), (96, 78, 68))
STAINS = ((38, 5, 12), (54, 7, 16), (74, 11, 20), (104, 20, 27), (150, 44, 44))
MOSS = ((20, 28, 24), (32, 44, 32), (48, 62, 38), (70, 84, 48))


def swamp_mud():
    """Wet mud that things were dragged through. Red water stands in a few hollows, with a pale rim around it."""
    n, rng = 384, random.Random(61)
    soft, clods, grit = cloud_noise(n, 62, 2.0, 2), cloud_noise(n, 63, 2.1, 9), np.random.default_rng(64).random((n, n))
    drag = wave_noise(n, 65, ((2, 5, 1.0), (7, 13, 0.6)), 0.3)
    ruts = np.abs(((drag * 5) % 1) - 0.5) * 2
    lit = np.clip((np.roll(clods, 1, (0, 1)) - np.roll(clods, -1, (0, 1))) * -1.3, -0.22, 0.22)
    image = tones(MUD, 0.2 + 0.3 * soft + 0.24 * clods + 0.13 * (ruts - 0.5) + lit + (grit - 0.5) * 0.09)
    low = 0.13 - soft + (clods - 0.5) * 0.12
    image[(low > -0.028) & (low <= 0)] = MUD[5]
    image[low > 0] = tones(((24, 8, 14), (36, 9, 16), (52, 11, 19)), np.clip(0.1 + low * 1.8 + 0.4 * (np.abs((clods * 6 % 1) - 0.5) < 0.05), 0, 0.99))[low > 0]
    moss = (cloud_noise(n, 66, 1.7, 3) > 0.74) & (low < -0.05)
    image[moss] = tones(MOSS, np.clip(clods * 0.8 + grit * 0.3, 0, 0.99))[moss]
    image = Image.fromarray(image)
    d = ImageDraw.Draw(image)
    for _ in range(34):
        # Reeds that were trodden flat
        x, y, a, length = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, math.pi), rng.uniform(14, 40)
        for px, py in wrapped(n, x, y, 44):
            end = (px + math.cos(a) * length, py + math.sin(a) * length)
            d.line([(px, py + 2), (end[0], end[1] + 2)], fill=MUD[0], width=2)
            d.line([(px, py), end], fill=rng.choice(((104, 92, 66), (84, 78, 56), (124, 108, 78))), width=2)
    for _ in range(26):
        x, y, r = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(2.5, 6)
        for px, py in wrapped(n, x, y, 14):
            d.ellipse([px - r, py - r * 0.7 + 2, px + r, py + r * 0.7 + 3], fill=MUD[0])
            d.ellipse([px - r, py - r * 0.7, px + r, py + r * 0.7], fill=(80, 78, 92))
            d.ellipse([px - r * 0.8, py - r * 0.6, px + r * 0.3, py + r * 0.2], fill=(118, 116, 128))
    return pixels(image, 3)


def wet_planks():
    """Boards that have stood in the river for years: grey, swollen, green along the joints. They run along the picture's height."""
    n, count, rng = 256, 6, random.Random(71)
    y, x = np.mgrid[0:n, 0:n]
    wide, board = n / count, (x * count // n)
    part = np.random.default_rng(72).random(count)[board]
    inside = x - board * wide
    wander = wave_noise(n, 73, ((1, 3, 1.0), (4, 9, 0.5)), 0.5)
    grain = np.sin((x + (wander - 0.5) * 16) * 0.95 + part * 40 + np.sin(y / n * math.tau * 2 + part * 9) * 1.5) * 0.5 + 0.5
    value = 0.34 + 0.2 * part + 0.26 * (grain - 0.5) + 0.22 * (wander - 0.5)
    value[inside < 4.5] += 0.2
    value[inside > wide - 5] -= 0.16
    image = tones([(20, 17, 24), (34, 30, 36), (52, 46, 50), (72, 65, 65), (95, 87, 83), (122, 113, 104), (150, 140, 126)], value)
    rot = wave_noise(n, 74, ((1, 4, 1.0), (6, 13, 0.7))) + 0.22 * (np.minimum(inside, wide - inside) < 6)
    image[rot > 0.8] = tones(MOSS, np.clip(value * 1.3, 0, 0.99))[rot > 0.8]
    run = wave_noise(n, 75, ((1, 3, 1.0), (5, 11, 0.7)), 0.35)
    image[run > 0.87] = tones(STAINS, np.clip(value, 0, 0.8))[run > 0.87]
    image[(inside < 1.6) | (inside > wide - 1.2)] = (9, 7, 13)
    image = Image.fromarray(image)
    d = ImageDraw.Draw(image)
    for i in range(count):
        end = rng.randrange(20, n - 20)
        d.line([(i * wide + 1, end), ((i + 1) * wide - 2, end)], fill=(9, 7, 13), width=2)
        for dy in (-8, 9):
            for side in (0.25, 0.72):
                at = (int((i + side) * wide), end + dy)
                d.rectangle([at[0], at[1], at[0] + 3, at[1] + 3], fill=(26, 18, 22))
                d.point(at, fill=(142, 92, 74))
                d.line([(at[0] + 1, at[1] + 4), (at[0] + 1, at[1] + rng.randrange(8, 18))], fill=(84, 44, 36))
    return pixels(image, 4)


def thatch():
    """Rotten reed in courses that hang over each other, like the roofs of the river people. Down is down."""
    n, rows, rng = 256, 5, random.Random(81)
    image = Image.new("RGB", (n, n), (14, 11, 16))
    d = ImageDraw.Draw(image)
    straw = ((26, 21, 26), (44, 36, 34), (66, 54, 43), (92, 76, 54), (122, 102, 70), (152, 130, 90))
    high = n / rows
    for row in range(rows - 1, -2, -1):
        for _ in range(460):
            x, a = rng.uniform(0, n), rng.uniform(-0.12, 0.12)
            y, length = row * high + rng.uniform(-6, 10), high * rng.uniform(0.9, 1.3)
            tone = rng.choice((1, 2, 2, 3, 3, 4)) if rng.random() < 0.93 else 5
            for ox in (-n, 0, n):
                for oy in (0, n):
                    p, q = (x + ox, y + oy), (x + ox + math.sin(a) * length, y + oy + length)
                    d.line([p, q], fill=straw[tone], width=2)
                    d.line([(p[0] + (q[0] - p[0]) * 0.72, p[1] + (q[1] - p[1]) * 0.72), q], fill=straw[max(0, tone - 1)], width=2)
    a = np.asarray(image).copy()
    y = np.mgrid[0:n, 0:n][0]
    under = (y % high) / high
    a[under < 0.13] = (a[under < 0.13] * 0.5).astype(np.uint8)
    moss = cloud_noise(n, 82, 1.8, 2) > 0.72
    a[moss] = tones(MOSS, np.clip(a[moss].mean(axis=1) / 150, 0, 0.99))
    return pixels(Image.fromarray(a), 4)


def reeds():
    """A tuft of reeds and bulrushes that fans out from the bottom centre."""
    n, rng = 192, random.Random(91)
    image = Image.new("RGB", (n, n), KEY)
    d = ImageDraw.Draw(image)
    greens = ((26, 28, 26), (42, 46, 34), (62, 66, 42), (90, 88, 52), (124, 114, 68))
    stems = []
    for i in range(70):
        lean = rng.uniform(-0.62, 0.62)
        stems.append((n / 2 + rng.uniform(-26, 26), lean, rng.uniform(0.5, 1.0) * 178 * (1 - abs(lean) * 0.36), rng.random()))
    stems.sort(key=lambda s: -s[2])
    for i, (x, lean, length, kind) in enumerate(stems):
        bend, points = rng.uniform(0.0, 0.5) * (1 if lean > 0 else -1), []
        for k in range(9):
            t = k / 8
            points.append((x + math.sin(lean + bend * t) * length * t * 0.62, n - 3 - length * t * math.cos(lean * 0.8) * (1 - 0.13 * abs(bend) * t)))
        tone = min(3, int(1 + 3 * i / len(stems) * rng.uniform(0.5, 1.1)))
        for (a, b), (c, e) in zip(points, points[1:]):
            d.line([(a - 1, b), (c - 1, e)], fill=greens[tone - 1], width=2)
            d.line([(a + 1, b), (c + 1, e)], fill=greens[tone + (b < n * 0.5)], width=2)
        if kind > 0.66 and length > 95:
            # The heads have soaked up what the river carries
            (a, b), (c, e) = points[-3], points[-1]
            d.line([(a, b), (c, e)], fill=(44, 12, 18), width=8)
            d.line([(a - 2, b), (c - 2, e)], fill=(104, 26, 28), width=3)
            d.line([(c, e), (c + (c - a) * 0.3, e + (e - b) * 0.3)], fill=greens[4], width=2)
    return pixels(image, 5)


def egg_skin():
    """A wet membrane with veins. Dark shapes lie behind it."""
    n, rng = 256, random.Random(101)
    soft, fine = cloud_noise(n, 102, 1.9, 2), cloud_noise(n, 103, 1.5, 7)
    edge, _, dx, dy = cells(n, 13, 104)
    value = 0.56 + 0.34 * (soft - 0.5) + 0.2 * (fine - 0.5)
    curled = np.hypot(dx, dy * 1.3)
    value -= 0.44 * np.clip(1 - np.abs(curled - 13) / 8, 0, 1) * (np.arctan2(dy, dx) > -2.0)
    value -= 0.3 * np.clip(1 - np.hypot(dx - 9, dy + 9) / 9, 0, 1)
    image = Image.fromarray(tones([(62, 20, 34), (98, 36, 46), (138, 66, 66), (174, 104, 90), (204, 146, 116), (226, 184, 146), (242, 216, 182)], value))
    d = ImageDraw.Draw(image)

    def vein(x, y, a, length, width):
        for _ in range(int(length / 5)):
            a += rng.uniform(-0.45, 0.45)
            to = (x + math.cos(a) * 5, y + math.sin(a) * 5)
            for px, py in wrapped(n, x, y, 12):
                d.line([(px, py), (px + to[0] - x, py + to[1] - y)], fill=(122, 20, 36) if width > 1 else (156, 52, 58), width=width)
            x, y = to[0] % n, to[1] % n
            if width > 1 and rng.random() < 0.3:
                vein(x, y, a + rng.choice((-1, 1)) * rng.uniform(0.5, 1.1), length * 0.45, width - 1)

    for _ in range(9):
        vein(rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, math.tau), 120, 3)
    return pixels(image, 4)


def fish_net():
    """Knotted rope with torn meshes and weed in it."""
    n, step, rng = 192, 24, random.Random(111)
    image = Image.new("RGB", (n, n), KEY)
    d = ImageDraw.Draw(image)
    knot = lambda i, j: ((i + 0.5 * (j % 2)) * step + 3 * math.sin(i * 2.1 + j), j * step / 2 * 1.02 + 2 * math.sin(i + j * 1.7))
    ropes = ((58, 47, 42), (112, 94, 72))
    for j in range(-1, 18):
        for i in range(-1, 10):
            for to in ((i + (j % 2), j + 1), (i + (j % 2) - 1, j + 1)):
                hole = min(math.hypot(knot(i, j)[0] - x, knot(i, j)[1] - y) / r for x, y, r in ((58, 120, 26), (146, 66, 21), (120, 176, 24)))
                if hole < 1 or rng.random() < 0.035:
                    continue
                a, b = knot(i, j), knot(*to)
                d.line([a, b], fill=ropes[0], width=4)
                d.line([(a[0] - 1, a[1] - 1), (b[0] - 1, b[1] - 1)], fill=ropes[1], width=2)
            x, y = knot(i, j)
            if min(math.hypot(x - a, y - b) / r for a, b, r in ((58, 120, 26), (146, 66, 21), (120, 176, 24))) > 1:
                d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(142, 122, 92), outline=ropes[0])
    for _ in range(34):
        x, y = rng.uniform(0, n), rng.uniform(0, n)
        length, color = rng.uniform(8, 24), rng.choice(((44, 56, 38), (66, 76, 44), (92, 20, 26)))
        d.line([(x, y), (x + rng.uniform(-4, 4), y + length * 0.6), (x + rng.uniform(-5, 5), y + length)], fill=color, width=3)
    return pixels(image, 5)


def web():
    """Old, dirty silk that hangs in sheets, thick at the top and torn below."""
    n, rng = 192, random.Random(121)
    image = Image.new("RGB", (n, n), KEY)
    d = ImageDraw.Draw(image)
    silk = ((92, 84, 96), (134, 124, 130), (178, 168, 166), (214, 204, 194))
    strands = []
    for i in range(33):
        x, length = n * (i + rng.uniform(-0.3, 0.3)) / 32, n * rng.uniform(0.5, 1.02)
        sway = rng.uniform(-14, 14)
        strands.append([(x + sway * math.sin(k / 10 * math.pi), length * k / 10) for k in range(11)])
    for k in range(1, 10):
        for a, b in zip(strands, strands[1:]):
            if rng.random() < 0.95 - k * 0.075:
                (x0, y0), (x1, y1) = a[k], b[k]
                d.line([(x0, y0), ((x0 + x1) / 2, max(y0, y1) + 5), (x1, y1)], fill=silk[rng.choice((0, 1, 1, 2))], width=2)
    for i, s in enumerate(strands):
        d.line(s, fill=silk[1 + i % 3], width=2 if i % 3 else 3)
    # Felted together where it is oldest
    for _ in range(210):
        x, y = rng.uniform(0, n), rng.uniform(0, 1) ** 2.2 * n * 0.62
        d.line([(x - rng.uniform(5, 15), y), (x, y + rng.uniform(2, 7)), (x + rng.uniform(5, 15), y + rng.uniform(-2, 3))], fill=rng.choice(silk[:3]), width=2)
    return pixels(image, 5)


# The Gallows Gate

def rusted_iron():
    """Hammered plates, held by rivets and eaten by rust that runs down from every one of them. Lit from the upper left."""
    n, rng = 256, random.Random(131)
    soft, fine, grit = cloud_noise(n, 132, 2.0, 2), cloud_noise(n, 133, 1.6, 9), np.random.default_rng(134).random((n, n))
    dents = np.clip((np.roll(fine, 2, (0, 1)) - np.roll(fine, -2, (0, 1))) * -1.0, -0.2, 0.2)
    value = 0.36 + 0.24 * (soft - 0.5) + 0.2 * (fine - 0.5) + dents + 0.08 * (grit - 0.5)
    y, x = np.mgrid[0:n, 0:n]
    seam = np.minimum(y % 64, 64 - y % 64), np.minimum((x + 64 * (y // 64 % 2)) % 128, 128 - (x + 64 * (y // 64 % 2)) % 128)
    near = np.minimum(*seam)
    value[near == 2] += 0.2
    image = tones([(17, 16, 24), (29, 28, 38), (43, 43, 55), (60, 60, 73), (82, 82, 95), (112, 112, 122), (152, 150, 154)], value)
    streaks = wave_noise(n, 135, ((2, 6, 1.0), (8, 17, 0.8)), 0.25)
    rust = 0.55 * streaks + 0.45 * soft + 0.16 * (near < 9) + 0.12 * (fine - 0.5)
    eaten = rust > 0.56
    image[eaten] = tones([(34, 16, 18), (58, 25, 21), (88, 38, 26), (120, 56, 32), (156, 80, 42), (190, 112, 62)], value * 0.9 + (rust - 0.56) * 1.1)[eaten]
    image[near < 2] = (11, 9, 15)
    image = Image.fromarray(image)
    d = ImageDraw.Draw(image)
    for row in range(4):
        for k in range(8):
            px, py = (k * 32 + 16) % n, row * 64 + 9
            d.line([(px + 1, py + 4), (px + 1, py + rng.randrange(12, 34))], fill=(74, 30, 24), width=3)
            d.ellipse([px - 4, py - 3, px + 5, py + 6], fill=(13, 10, 16))
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(70, 64, 74))
            d.ellipse([px - 3, py - 3, px + 1, py + 1], fill=(148, 138, 136))
    return pixels(image, 4)


def rutted_mud():
    """Earth that an army has walked to mud: clods, drag marks, and the prints of hooves and boots. The water on it comes from the material."""
    n, rng = 384, random.Random(161)
    soft, clods, grit = cloud_noise(n, 162, 2.0, 2), cloud_noise(n, 163, 1.9, 10), np.random.default_rng(164).random((n, n))
    drag = wave_noise(n, 165, ((2, 5, 1.0), (7, 13, 0.6)), 0.4)
    ruts = np.abs(((drag * 6) % 1) - 0.5) * 2
    lit = np.clip((np.roll(clods, 1, (0, 1)) - np.roll(clods, -1, (0, 1))) * -1.5, -0.24, 0.24)
    image = Image.fromarray(tones([(19, 16, 23), (30, 24, 31), (43, 34, 38), (58, 46, 46), (76, 61, 56), (98, 80, 70)], 0.2 + 0.3 * soft + 0.26 * clods + 0.15 * (ruts - 0.5) + lit + (grit - 0.5) * 0.09))
    d = ImageDraw.Draw(image)
    for k in range(58):
        x, y, a = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, math.tau)
        c, s = math.cos(a), math.sin(a)
        for px, py in wrapped(n, x, y, 20):
            if k % 3:
                # A horseshoe, open at the back, with a lit lip
                for shift, color, wide in ((1.5, (104, 86, 74), 3), (0, (16, 13, 20), 3)):
                    d.line([(px + math.cos(a + t) * 8 + shift, py + math.sin(a + t) * 8 + shift) for t in np.linspace(-2.3, 2.3, 12)], fill=color, width=wide)
            else:
                for along, r in ((-6, 4.2), (4, 5.4), (8, 4.6)):
                    d.ellipse([px + c * along - r + 1.5, py + s * along - r + 1.5, px + c * along + r + 1.5, py + s * along + r + 1.5], fill=(98, 80, 70))
                for along, r in ((-6, 4.2), (4, 5.4), (8, 4.6)):
                    d.ellipse([px + c * along - r, py + s * along - r, px + c * along + r, py + s * along + r], fill=(17, 14, 21))
    for _ in range(44):
        x, y, r = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(2, 6)
        for q in wrapped(n, x, y, 14):
            pebble(d, *q, r, ((42, 38, 50), (66, 62, 76), (94, 90, 102), (126, 122, 130)))
    for _ in range(30):
        x, y, a, length = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, math.pi), rng.uniform(8, 22)
        for px, py in wrapped(n, x, y, 26):
            d.line([(px, py + 1), (px + math.cos(a) * length, py + math.sin(a) * length + 1)], fill=(17, 14, 21), width=2)
            d.line([(px, py), (px + math.cos(a) * length, py + math.sin(a) * length)], fill=(112, 98, 72), width=1)
    return pixels(image, 3)


def scorched_wood():
    """Beams that burnt to scales of coal. In the deepest cracks the fire is not out. The grain runs along the picture's width, as in wood_planks."""
    n = 256
    edge, cell, dx, dy = cells(n, 190, 141)
    soft, fine = cloud_noise(n, 142, 2.0, 2), cloud_noise(n, 143, 1.7, 10)
    y = np.mgrid[0:n, 0:n][0]
    board = np.minimum(y % 43, 42 - y % 43)
    part = np.random.default_rng(144).random(190)[cell]
    value = 0.3 + 0.22 * part - 0.016 * dx - 0.03 * dy + 0.3 * (fine - 0.5) + 0.2 * (soft - 0.5)
    value[(np.roll(edge, 1, (0, 1)) < 1.8) & (edge >= 1.8)] += 0.24
    image = tones([(9, 8, 13), (17, 15, 21), (28, 25, 32), (42, 38, 45), (62, 56, 62), (92, 84, 88), (132, 124, 124)], value)
    brown = soft > 0.72
    image[brown] = tones([(18, 12, 16), (34, 22, 24), (54, 35, 31), (78, 51, 41), (106, 72, 54)], value)[brown]
    crack = edge < 1.8 + 1.2 * fine
    image[crack] = (5, 4, 8)
    hot = crack & (soft < 0.3)
    image[hot] = tones([(96, 16, 10), (172, 42, 14), (232, 96, 24), (255, 176, 70)], np.clip((0.3 - soft) * 3.4 + 0.3 * fine, 0, 0.99))[hot]
    image[board < 1] = (4, 3, 6)
    return pixels(Image.fromarray(image), 4)


def banner_cloth():
    """Two banners side by side. Left the army that came, a pale sun on blue, right the castle's, an eye in a ring on red. Both were shot at and burnt."""
    n, half, rng = 256, 128, random.Random(151)
    y, x = np.mgrid[0:n, 0:n]
    folds = np.sin(x / half * math.tau * 2.5 + 1.1 * np.sin(y / n * 7)) * 0.5 + 0.5
    dirt, fine = cloud_noise(n, 152, 2.0, 2), cloud_noise(n, 153, 1.5, 9)
    value = 0.34 + 0.26 * folds + 0.3 * (dirt - 0.5) + 0.05 * ((x + y) % 2) - 0.16 * y / n
    image = np.where((x < half)[..., None], tones([(13, 19, 31), (22, 32, 50), (33, 48, 72), (47, 68, 97), (68, 94, 124), (100, 128, 152)], value),
                     tones([(34, 7, 12), (58, 11, 17), (88, 17, 23), (122, 27, 30), (158, 44, 40), (192, 78, 62)], value))
    pale = tones([(74, 62, 58), (112, 96, 82), (150, 132, 106), (188, 168, 134), (218, 200, 164)], value * 1.1 + 0.1)
    for side in (0, 1):
        u, v = x - (side * half + half / 2 - 0.5), y - 88
        far, turn = np.hypot(u, v), np.arctan2(v, u)
        if side:
            lid = np.abs(v) < 17 * np.clip(1 - (u / 34) ** 2, 0, 1)
            sign = ((far > 38) & (far < 45)) | (lid & ~(np.abs(v) < 13 * np.clip(1 - (u / 29) ** 2, 0, 1))) | (np.hypot(u * 2.1, v) < 11)
        else:
            sign = (far < 15) | ((far > 20) & (far < 22 + 25 * np.clip(np.cos(turn * 8), 0, 1) ** 3))
            sign |= (np.abs(u) < 3.2) & (v > 20) & (v < 84) | (np.abs(v - 62) < 3) & (np.abs(u) < 15)
        sign |= (np.abs(np.abs(u) - 53) < 2) | (np.abs(y - 9) < 2)
        worn = sign & (x // half == side) & (fine < 0.8)
        image[worn] = pale[worn]
    stain = cloud_noise(n, 154, 2.1, 2) > 0.8
    image[stain] = (image[stain] * np.array([0.62, 0.42, 0.42])).astype(np.uint8)
    # Torn into strips below, with holes that have black rims
    u = x % half
    strips = np.array([rng.uniform(0.66, 0.99) for _ in range(half // 11 + 1)] + [rng.uniform(0.6, 0.97) for _ in range(half // 11 + 1)])
    hem = strips[np.clip(u // 11 + (x // half) * (half // 11 + 1), 0, len(strips) - 1)] * n - 9 * np.abs(u % 11 - 5) / 5 + 10 * (fine - 0.5)
    depth = np.minimum(hem - y, np.minimum(u - 3, half - 4 - u) * 1.0 - 3 * (fine - 0.3))
    for _ in range(11):
        cx, cy, r = rng.uniform(14, n - 14), rng.uniform(40, 215), rng.uniform(3, 10)
        depth = np.minimum(depth, np.hypot(x - cx, (y - cy) * 0.8) - r * (0.7 + 0.7 * fine))
    image[depth < 4] = (image[depth < 4] * 0.5).astype(np.uint8)
    image[depth < 2] = (17, 11, 13)
    image[depth <= 0] = KEY
    return pixels(Image.fromarray(image.astype(np.uint8)), 4)


def main():
    OUT.mkdir(exist_ok=True)
    jobs = {"decal_rune_circle": rune_circle, "window_stained": stained_window, "door_wood": door, "decal_ivy": ivy,
            "water_scum": water_scum,
            "blood_water": blood_water, "bark_leaves": foliage, "fx_flame": flame, "fx_smoke": smoke,
            "bark_dead": bark, "leaves_red": red_leaves, "leaf_spray": leaf_spray, "forest_floor": forest_floor, "forest_road": forest_road,
            "tent_cloth": tent_cloth, "decal_blood": blood_pool,
            "swamp_mud": swamp_mud, "wet_planks": wet_planks, "thatch": thatch, "reeds": reeds, "egg_skin": egg_skin, "fish_net": fish_net, "web": web,
            "rutted_mud": rutted_mud, "rusted_iron": rusted_iron, "scorched_wood": scorched_wood, "banner_cloth": banner_cloth}
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or jobs
    for name in names:
        path = OUT / f"{name}.png"
        if path.exists() and "--redraw" not in sys.argv:
            print("kept", name)
            continue
        jobs[name]().convert("RGB").save(path)
        print("drew", name)


if __name__ == "__main__":
    main()
