"""Draws the map of an open world from its own ground, so that everything lies on the sheet where it lies in the game.

    python Tools/UI/make_world_map.py [preview.png]

Reads Content/Data/World_BloodForest.json, its stages and MapArea of Zones.json, and writes Content/UI/map_BloodForest.png. Run it
again when a place moves or gets another shape. Ink, parchment, trees and towers are those of make_map.py.
World X goes up on the sheet and world Y to the right.
"""

import json
import sys

import numpy as np
from PIL import Image

import make_map as ink
from make_map import BLOOD, FADED, FRESH, H, INK, OUT, REPO, STONE, W, Sheet, dead_tree, noise, pine, red_tree, skull, splatter, stonework, tower

ZONE = "BloodForest"
DATA = REPO / "Content" / "Data"
FINE = 4  # samples in one art pixel, each way


def read(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8-sig"))


AREA = next(z for z in read("Zones") if z["Id"] == ZONE)["MapArea"]
PLACES = {p["Id"]: p for p in read(f"World_{ZONE}")}


def at(x, y):
    """From the world to the sheet."""
    return (y - AREA[1]) / (AREA[3] - AREA[1]) * W, (1 - (x - AREA[0]) / (AREA[2] - AREA[0])) * H


def ground():
    """How much of every art pixel can be walked on, 0 to 1, for each place."""
    covers = {}
    for name, place in PLACES.items():
        stage, origin = read(place["Stage"]), place["At"]
        fine = np.zeros((H * FINE, W * FINE), bool)

        def fill(x0, y0, x1, y1, value):
            (u0, v1), (u1, v0) = at(x0 + origin[0], y0 + origin[1]), at(x1 + origin[0], y1 + origin[1])
            fine[max(round(v0 * FINE), 0):round(v1 * FINE), max(round(u0 * FINE), 0):round(u1 * FINE)] = value

        floors = stage["floors"]
        for i in range(0, len(floors), 4):
            fill(*floors[i:i + 4], True)
        for wall in stage["blockers"]:
            fill(*wall["min"], *wall["max"], False)
        for hole in place.get("Open", []):
            fill(*hole["Area"], True)
        covers[name] = fine.reshape(H, FINE, W, FINE).mean((1, 3))
    return covers


def blur(a, r):
    for axis in (0, 1):
        pad = np.pad(a, [(r, r) if k == axis else (0, 0) for k in (0, 1)], mode="edge")
        total = np.cumsum(pad, axis)
        total = np.concatenate([np.zeros_like(np.take(total, [0], axis)), total], axis)
        n = a.shape[axis]
        a = (np.take(total, range(2 * r + 1, n + 2 * r + 1), axis) - np.take(total, range(0, n), axis)) / (2 * r + 1)
    return a


def land(s, covers):
    """The ground: pale, with an inked rim and a shadow under it, as if it were cut into the woods."""
    every = (slice(None), slice(None))
    whole = np.clip(sum(covers.values()), 0, 1)
    soft = blur(blur(whole, 1), 1) + (noise(s.X, s.Y, 51, 6, 3) - 0.5) * 0.3
    inside = soft > 0.3
    near = blur(whole, 7)
    s.put(every, ~inside & (near * 1.5 > s.dither + 0.05), (66, 40, 30), 0.5)
    tints = {"Blackwood": (150, 128, 84), "WildsFord": (150, 120, 88), "RedFord": (168, 96, 70), "GallowsGate": (172, 146, 104),
             "Courtyard": (176, 128, 104), "BloodAltar": (182, 92, 74), "WildsCastle": (174, 148, 118)}
    for name, cover in covers.items():
        s.put(every, inside & (blur(cover, 2) > 0.12), tints.get(name, (190, 160, 112)), 0.9)
    s.put(every, inside & (noise(s.X, s.Y, 17, 9, 3) > 0.56) & (s.dither < 0.5), FADED, 0.2)
    rim = inside & ~(np.roll(inside, 1, 0) & np.roll(inside, -1, 0) & np.roll(inside, 1, 1) & np.roll(inside, -1, 1))
    s.put(every, rim, INK, 0.95)
    return near


def track(s, *points):
    """The way that carts have taken, in dashes."""
    points = [at(*p) for p in points]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        n = max(int(np.hypot(x1 - x0, y1 - y0) / 6), 1)
        for i in range(n):
            a, b = (i + 0.2) / n, (i + 0.7) / n
            s.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)], (116, 74, 46), 0.5, 0.9, shake=0.5)


def blood_river(s):
    """Comes out of the south, floods the fields and runs along the near bank."""
    course = [at(-7400, 31500), at(-2500, 31000), at(900, 28300), at(3300, 24800), at(3300, 21300), at(1900, 17800), at(3000, 15300), at(4400, 14300)]
    points = [tuple(p) for a, b in zip(course, course[1:]) for p in np.linspace(a, b, 6)[:-1]] + [course[-1]]
    every = (slice(None), slice(None))
    d = ink.polyline(s.X, s.Y, points, 10.0, 2.5) + (noise(s.X, s.Y, 21, 15, 3) - 0.5) * 8
    for x, y, r in ((10200, 14300, 5), (9000, 14900, 4), (11300, 14700, 3.4), (5600, 15600, 3.2)):  # the drowned fields
        u, v = at(x, y)
        d = np.minimum(d, ink.ellipse(s.X, s.Y, u, v, r * 1.7, r) + (noise(s.X, s.Y, 23, 5, 2) - 0.5) * 3)
    s.put(every, (d < 7) & (d >= 1.6) & (s.dither < 0.5 - d * 0.06), (108, 38, 26), 0.5)
    s.put(every, d < 1.5, INK)
    s.put(every, d < 0.3, BLOOD)
    s.put(every, (d < -2.5) & (s.dither < 0.5), (78, 6, 12))
    s.put(every, (d < -1) & (np.abs(noise(s.X * 0.7, s.Y * 2.0, 9, 14, 2) - 0.5) < 0.022), (184, 52, 36))
    return d


# No trees around the signs: X and Y of the world, and how far on the sheet.
GLADES = [(-1600, 1800, 30, 20), (9600, 3600, 24, 26), (15400, 9500, 38, 26), (1500, 33900, 30, 24), (17900, 33900, 20, 22), (6400, 38900, 18, 22), (15300, 20900, 18, 14)]


def woods(s, near, river):
    rng = np.random.default_rng(6)
    trees = []
    for gy in range(0, 42):
        for gx in range(0, 72):
            x, y = 8 + gx * 11.5 + rng.uniform(-5, 5) + (gy % 2) * 5, 20 + gy * 11 + rng.uniform(-5, 5)
            i, j = int(min(y, H - 1)), int(min(x, W - 1))
            # Thick in the west, thin below the gallows, none on the rock of the castle.
            east = x / W
            density = 1.15 - max(east - 0.32, 0) * 2.3 + (noise(s.X[i:i + 1, j:j + 1], s.Y[i:i + 1, j:j + 1], 77, 60, 2)[0, 0] - 0.5) * 1.1
            foot = near[max(i - 9, 0):i + 1, max(j - 3, 0):j + 4].max()
            glade = any(np.hypot((x - at(a, b)[0]) / u, (y - 6 - at(a, b)[1]) / v) < 1 for a, b, u, v in GLADES)
            if not glade and 12 < x < W - 12 and y < H - 10 and foot < 0.1 and river[max(i - 8, 0):i + 1, j].min() > 4 and density > rng.uniform(0.15, 0.9):
                trees.append((x, y))
    for x, y in sorted(trees, key=lambda p: p[1]):
        size, roll, red = rng.uniform(9, 17), rng.random(), 0.2 < x / W < 0.5
        if roll < 0.1 or x > W * 0.52:
            dead_tree(s, x, y, size, rng)
        elif roll < (0.62 if red else 0.2):
            red_tree(s, x, y, size, (126, 30, 24) if rng.random() < 0.6 else (96, 22, 24))
        else:
            pine(s, x, y, size, (72, 62, 40) if rng.random() < 0.5 else (90, 72, 44))


def gallows(s, x, y, k=1.0):
    u, v = at(x, y)
    s.line([(u, v), (u, v - 24 * k)], INK, 1.2)
    s.line([(u - 1, v - 24 * k), (u + 13 * k, v - 24 * k)], INK, 1.1)
    s.line([(u, v - 17 * k), (u + 7 * k, v - 24 * k)], INK, 0.6)
    s.line([(u + 10 * k, v - 24 * k), (u + 10 * k, v - 16 * k)], INK, 0.3)
    s.disc(u + 10 * k, v - 15 * k, 1.9 * k, INK)
    s.shape([(u + 8 * k, v - 13 * k), (u + 12 * k, v - 13 * k), (u + 11.4 * k, v - 5 * k), (u + 8.6 * k, v - 5 * k)], INK)


def house(s, x, y, w=20, h=10, roof=(110, 32, 28)):
    s.rect(x, y - h, x + w, y, STONE)
    s.shape([(x - 2, y - h), (x + 4, y - h - 8), (x + w - 4, y - h - 8), (x + w + 2, y - h)], roof)
    s.shape([(x + w * 0.4, y), (x + w * 0.4, y - 6), (x + w * 0.62, y - 6), (x + w * 0.62, y)], INK)


def signs(s):
    """What stands beside the ways. Nothing here may cover ground, because the game draws its marks there."""
    u, v = at(-2100, 800)  # the burnt camp
    ink.tent(s, u, v, 0.7, True)
    ink.tent(s, u + 22, v + 4, 0.8, True)
    u, v = at(9600, 3600)  # the eldest tree
    dead_tree(s, u, v, 46, np.random.default_rng(5))
    skull(s, u + 2, v - 12, 0.7)
    u, v = at(15400, 9500)  # the eye that watches the road
    for lid in (-1, 1):
        s.line([(u - 24, v), (u - 11, v + lid * 9), (u, v + lid * 11), (u + 11, v + lid * 9), (u + 24, v)], INK, 0.7, shake=0.8)
    s.disc(u, v, 7, INK)
    s.disc(u, v, 5.6, FRESH)
    s.disc(u, v, 2.4, INK)
    for i in range(9):
        a = np.pi + i / 8 * np.pi
        s.line([(u + np.cos(a) * 22, v + np.sin(a) * 14), (u + np.cos(a) * 30, v + np.sin(a) * 21)], INK, 0.35, shake=1.0)
    u, v = at(1500, 33900)  # the Broodmother's silk
    for i in range(7):
        a = i / 7 * 2 * np.pi
        s.line([(u, v), (u + np.cos(a) * 22, v + np.sin(a) * 17)], ink.BONE, 0.5)
    for r in (0.35, 0.65, 0.95):
        ring = [(u + np.cos(a) * 22 * r, v + np.sin(a) * 17 * r) for a in np.linspace(0, 2 * np.pi, 8)]
        s.line(ring, ink.BONE, 0.45)
    s.disc(u + 4, v + 2, 4, INK, rx=5)
    s.disc(u - 1.5, v, 2.4, INK)
    for side in (-1, 1):
        for i in range(4):
            s.line([(u + 4, v + 2), (u + (i - 1.3) * 5, v + 2 + side * 6), (u + (i - 1.6) * 7, v + 2 + side * 11)], INK, 0.45)
    gallows(s, 17300, 33300)
    gallows(s, 18700, 34900, 0.8)
    gallows(s, 6400, 38400, 1.1)
    u, v = at(15500, 20600)  # a milestone that someone counted on
    for i in range(4):
        s.line([(u + i * 4, v), (u + i * 4 - 1, v + 11)], BLOOD, 0.5, shake=0.6)
    s.line([(u - 3, v + 8), (u + 15, v + 3)], BLOOD, 0.5)


def castle(s):
    """Its walls stand around the places behind the gate, from the wall in the west to the cliff in the east."""
    stonework(s, at(18400, 41600), at(18900, 48400), 11, broken=(3, 8))
    tower(s, *at(18300, 41300), 15, 24, ruin=True)
    tower(s, *at(18900, 48600), 15, 28)
    stonework(s, at(6400, 50300), at(7100, 57700), 10, broken=(2, 6))
    tower(s, *at(6300, 50000), 15, 24, ruin=True)
    tower(s, *at(7000, 58000), 15, 22, roof=False)
    stonework(s, at(22900, 49300), at(27800, 53300), 10)
    stonework(s, at(27900, 53300), at(28400, 62300), 10, broken=(5,))
    tower(s, *at(22600, 49000), 16, 30)
    tower(s, *at(27800, 53200), 16, 34)
    tower(s, *at(28300, 62600), 16, 30)
    stonework(s, at(12300, 57300), at(13400, 62600), 10)
    tower(s, *at(12200, 57000), 15, 24, roof=False)
    tower(s, *at(13400, 62900), 15, 28)
    u, v = at(17900, 61900)  # the keep
    s.rect(u - 15, v - 24, u + 15, v, STONE)
    s.shape([(u - 18, v - 24), (u, v - 38), (u + 18, v - 24)], (110, 32, 28))
    for dx in (-10, -2, 6):
        s.shape([(u + dx, v - 8), (u + dx, v - 16), (u + dx + 2, v - 19), (u + dx + 4, v - 16), (u + dx + 4, v - 8)], INK)
    house(s, *at(21900, 52600))
    house(s, *at(11000, 58600), 18, 9, (84, 52, 46))
    u, v = at(24300, 62600)  # circles that the monk could not stop drawing
    for k in range(3):
        a = np.linspace(k * 1.7, k * 1.7 + 2 * np.pi * 0.93, 40)
        r = 27 + k * 2.6
        s.line([(u + np.cos(t) * r * 1.0 + s.rng.uniform(-1.3, 1.3), v + np.sin(t) * r * 0.9 + s.rng.uniform(-1.3, 1.3)) for t in a], BLOOD, 0.45, 0.8)


def margins(s):
    rng = np.random.default_rng(11)
    for x, y, n in ((470, 26, 128), (470, 36, 104), (470, 46, 118), (478, 56, 60), (300, 30, 90), (300, 40, 64)):
        ink.scribble(s, x, y, n, rng)
    for x, y, n in ((500, 436, 92), (500, 446, 70), (640, 420, 84), (640, 430, 96), (640, 440, 50)):
        ink.scribble(s, x, y, n, rng, BLOOD if y > 440 else INK)
    for x, y, r, seed, drips in ((30, 440, 15, 8, 1), (470, 420, 7, 12, 1), (600, 404, 9, 23, 2)):
        splatter(s, x, y, r, seed, drips)
    ink.handprint(s, 440, 90, 0.35)


def picture():
    s = Sheet()
    covers = ground()
    for x, y, rx, ry, colour, strength, seed in (
            (5000, 4500, 190, 200, (70, 62, 34), 0.95, 1), (7000, 25500, 170, 150, (122, 38, 26), 0.8, 2), (12500, 45500, 130, 120, (104, 80, 54), 0.5, 5),
            (19500, 58000, 130, 130, (92, 72, 76), 0.85, 6)):
        s.wash(*at(x, y), rx, ry, colour, strength, seed)
    river = blood_river(s)
    near = land(s, covers)
    # The pools lie on the ground.
    track(s, (200, 200), (1500, 3800), (2400, 6600), (4000, 8300), (5490, 11000), (5490, 13500), (7200, 14500), (12800, 14500), (12800, 34000), (12800, 37000), (15800, 37400), (15800, 48800))
    track(s, (5490, 14500), (5490, 18800))
    track(s, (12800, 37200), (9200, 37200), (9200, 41500))
    woods(s, near, river)
    signs(s)
    castle(s)
    margins(s)
    cover = ink.age(s)
    flat = Image.fromarray(np.uint8(np.clip(s.rgb, 0, 255) + 0.5)).quantize(64, dither=Image.Dither.NONE).convert("RGB")
    out = np.zeros((H, W, 4), np.uint8)
    out[..., :3] = np.asarray(flat)
    out[..., 3] = 255
    out[~cover] = 0
    return out


if __name__ == "__main__":
    image = Image.fromarray(picture())
    path = OUT / f"map_{ZONE}.png"
    image.save(path, optimize=True)
    print(f"{path.name}: {W} x {H}, {path.stat().st_size // 1024} KB")
    if len(sys.argv) > 1:
        image.resize((W * 2, H * 2), Image.NEAREST).save(sys.argv[1])
