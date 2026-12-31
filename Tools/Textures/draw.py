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


def main():
    OUT.mkdir(exist_ok=True)
    jobs = {"decal_rune_circle": rune_circle, "window_stained": stained_window, "door_wood": door, "decal_ivy": ivy,
            "blood_water": blood_water, "bark_leaves": foliage, "fx_flame": flame, "fx_smoke": smoke}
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
