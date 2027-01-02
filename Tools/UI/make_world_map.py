"""Paints the map of an open world from its own ground, so that everything lies on the panel where it lies in the game.

    python Tools/UI/make_world_map.py [--draft] [--look folder]

Reads Content/Data/World_BloodForest.json with its stages, MapArea of Zones.json, the heights of Terrain_BloodForest.bin and the brooks of
Tools/Blender/terrain.py. Writes, four pixels for each unit and never more than 2K in one file:

    Content/UI/map_BloodForest_0.jpg to _3.jpg    the painted land: upper left, upper right, lower left, lower right
    Content/UI/map_BloodForest_wood.jpg           the same panel before it was painted, with a faint drawing on it: what nobody has seen yet

Run it again when a place moves or gets another shape. Nothing in here has to be changed for that: trees, camps, walls and ways come from
the stages, and the river is measured from the places it runs through. World X goes up on the panel and world Y to the right.
"""

import heapq
import json
import re
import struct
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "Blender")]
import map_things as things  # noqa: E402
import terrain  # noqa: E402
from relief import blur, cells, mix, noise, smooth  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
DATA, OUT = REPO / "Content" / "Data", REPO / "Content" / "UI"
ZONE = "BloodForest"
W, H = 960, 540
OVERLAP = 32   # pixels, also in RPGMapSheet.cpp


def read(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8-sig"))


AREA = next(z for z in read("Zones") if z["Id"] == ZONE)["MapArea"]
PLACES = {p["Id"]: p for p in read(f"World_{ZONE}")}
STAGES = {name: read(p["Stage"]) for name, p in PLACES.items()}
BUILT = ("GallowsGate", "WildsWall", "WildsCastle", "Courtyard", "BloodAltar")   # walls of stone around the ground instead of trees
# The colours of the ground, painted at night
TINTS = {"Blackwood": (62, 78, 68), "WildsFord": (76, 82, 86), "RedFord": (98, 66, 56), "WildsRoad": (92, 84, 66), "WildsHill": (98, 90, 70), "GallowsGate": (98, 90, 82),
         "WildsWall": (94, 88, 84), "WildsCastle": (100, 92, 90), "Courtyard": (108, 78, 72), "BloodAltar": (100, 54, 54),
         "WildsMoor": (70, 66, 58), "WildsRidge": (82, 88, 100), "WildsHeath": (98, 66, 54), "WildsFoot": (112, 108, 100), "WildsMeadow": (64, 80, 56)}
# The great building behind a place
LANDMARKS = {"GallowsGate": "gate", "Courtyard": "keep", "BloodAltar": "altar"}
# The river of blood: a place, and where it runs in it, in cm of that place. Downstream
RIVER = [("RedFord", -11140, 12940), ("RedFord", -6240, 12440), ("RedFord", -2840, 9740), ("RedFord", -440, 6240), ("RedFord", -440, 2740), ("WildsFord", 1900, 6100), ("WildsFord", 3000, 3600), ("WildsFord", 4400, 2600), ("WildsFord", 7000, 400), ("WildsFord", 9500, -2200)]   # from the meadow up to the gorge, where the creek ends
POOLS = [("WildsFord", 10200, 2600, 5), ("WildsFord", 9000, 3200, 4), ("WildsFord", 11300, 3000, 3.4), ("WildsFord", 5600, 3900, 3.2)]


def at(x, y):
    """From the world to the panel, in units."""
    return (y - AREA[1]) / (AREA[3] - AREA[1]) * W, (1 - (x - AREA[0]) / (AREA[2] - AREA[0])) * H


def of(place, x, y):
    return at(PLACES[place]["At"][0] + x, PLACES[place]["At"][1] + y)


class Panel:
    def __init__(self, k):
        self.k = k
        self.x, self.y = np.meshgrid((np.arange(W * k, dtype=np.float32) + 0.5) / k, (np.arange(H * k, dtype=np.float32) + 0.5) / k)


def cover(k):
    """What can be walked on, for each place."""
    out = {}
    for name, place in PLACES.items():
        stage, origin = STAGES[name], place["At"]
        ground = np.zeros((H * k, W * k), bool)

        def fill(x0, y0, x1, y1, value):
            (u0, v1), (u1, v0) = at(x0 + origin[0], y0 + origin[1]), at(x1 + origin[0], y1 + origin[1])
            ground[max(round(v0 * k), 0):max(round(v1 * k), 0), max(round(u0 * k), 0):max(round(u1 * k), 0)] = value

        floors = stage["floors"]
        for i in range(0, len(floors), 4):
            fill(*floors[i:i + 4], True)
        for wall in stage["blockers"]:
            fill(*wall["min"], *wall["max"], False)
        for hole in place.get("Open", []):
            fill(*hole["Area"], True)
        out[name] = ground
    return out


def heights(k):
    """In cm, for each pixel of the panel. Flat without the file."""
    path = DATA / f"Terrain_{ZONE}.bin"
    if not path.exists():
        return np.zeros((H * k, W * k), np.float32)
    raw = path.read_bytes()
    _, rows, columns, cell, x0, y0 = struct.unpack("<iiifff", raw[:24])
    grid = np.frombuffer(raw, np.int16, rows * columns, 24).reshape(rows, columns).astype(np.float32)[::-1]   # north up
    top, left = x0 + (rows - 1) * cell, y0
    box = ((AREA[1] - left) / cell + 0.5, (top - AREA[2]) / cell + 0.5, (AREA[3] - left) / cell + 0.5, (top - AREA[0]) / cell + 0.5)
    pad = 8 + int(max(0, -box[0], -box[1], box[2] - columns, box[3] - rows))   # the map shows more than the ground reaches
    wide = np.pad(grid, pad, mode="edge")
    return np.asarray(Image.fromarray(wide, "F").resize((W * k, H * k), Image.Resampling.BICUBIC, box=tuple(b + pad for b in box)))


def stroke(panel, points, wide):
    """Distance to a line of points in units, by drawing it: 0 outside of 3 times its width."""
    k = panel.k
    out = np.full(panel.x.shape, 99.0, np.float32)
    for a, b in zip(points, points[1:]):
        m = wide * 3 + 2
        s = (slice(max(int((min(a[1], b[1]) - m) * k), 0), max(int((max(a[1], b[1]) + m) * k), 0)), slice(max(int((min(a[0], b[0]) - m) * k), 0), max(int((max(a[0], b[0]) + m) * k), 0)))
        x, y = panel.x[s], panel.y[s]
        if not x.size:
            continue
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy + 1e-6), 0, 1)
        out[s] = np.minimum(out[s], np.hypot(x - a[0] - t * dx, y - a[1] - t * dy))
    return out


def rounded(points, n=8):
    p = [np.array(q, float) for q in points]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        out += [tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)) for t in np.linspace(0, 1, n, endpoint=False)]
    return [*out, tuple(p[-2])]


def ways(open_, steep):
    """Paths that feet would wear: from fire to fire and to every stronghold, over ground that is open and not steep. In units."""
    n = 4   # units in a cell
    free = open_.reshape(H // n, n, W // n, n).mean((1, 3))
    hard = steep.reshape(H // n, n, W // n, n).mean((1, 3))
    price = np.where(free > 0.5, 1.0, np.where(free > 0.05, 3.0, 40.0)) + 1.2 * (1 - blur(free.astype(np.float32), 2)) + 3.0 * np.clip(hard, 0, 1)
    spots = []
    for place in PLACES.values():
        origin = place["At"]
        spots += [at(f["At"][0] + origin[0], f["At"][1] + origin[1]) for f in place.get("Watchfires", [])]
        spots += [at(s["At"][0] + origin[0], s["At"][1] + origin[1]) for s in place.get("Shrines", [])]
        spots += [at((o["Area"][0] + o["Area"][2]) / 2 + origin[0], (o["Area"][1] + o["Area"][3]) / 2 + origin[1]) for o in place.get("Open", [])]
    spots = [s for s in spots if 0 <= s[0] < W and 0 <= s[1] < H]
    # All of them spread at once; where two of them meet, there is a way between them. The cheapest net that joins all is kept.
    cost, owner, back = np.full(price.shape, 1e9), np.full(price.shape, -1), {}
    heap = []
    for i, s in enumerate(spots):
        here = (int(s[1]) // n, int(s[0]) // n)
        if cost[here] > 0:
            cost[here], owner[here] = 0, i
            heapq.heappush(heap, (0.0, here))
    meets = {}
    while heap:
        c, here = heapq.heappop(heap)
        if c > cost[here]:
            continue
        for dy, dx, long in ((0, 1, 1), (0, -1, 1), (1, 0, 1), (-1, 0, 1), (1, 1, 1.42), (1, -1, 1.42), (-1, 1, 1.42), (-1, -1, 1.42)):
            to = (here[0] + dy, here[1] + dx)
            if not (0 <= to[0] < price.shape[0] and 0 <= to[1] < price.shape[1]):
                continue
            d = c + long * price[to]
            if d < cost[to]:
                cost[to], owner[to], back[to] = d, owner[here], here
                heapq.heappush(heap, (d, to))
            elif owner[to] != owner[here]:
                pair = tuple(sorted((int(owner[to]), int(owner[here]))))
                if c + cost[to] < meets.get(pair, (1e9,))[0]:
                    meets[pair] = (c + cost[to], here, to)
    group = list(range(len(spots)))

    def root(i):
        while group[i] != i:
            i = group[i]
        return i

    def home(here):
        path = [here]
        while path[-1] in back:
            path.append(back[path[-1]])
        return [((x + 0.5) * n, (y + 0.5) * n) for y, x in path]

    lines = []
    for (a, b), (c, here, to) in sorted(meets.items(), key=lambda m: m[1][0]):
        loop = root(a) == root(b)
        if c < 500 and (not loop or c < 26):
            group[root(a)] = root(b)
            path = home(here)[::-1] + home(to)
            lines.append(rounded([path[0], *path[2:-2:3], path[-1]], 4) if len(path) > 4 else path)
    return lines


def land(p):
    """The ground: colour, and everything about it that others need."""
    k, x, y = p.k, p.x, p.y
    covers = cover(k)
    whole = np.zeros(x.shape, np.float32)
    for c in covers.values():
        whole = np.maximum(whole, c)
    open1 = blur(whole, 1.6 * k)
    edge = open1 + (noise(x * 0.16, y * 0.16, 51, 4) - 0.5) * 0.42
    inside = smooth(0.40, 0.56, edge)
    near = blur(whole, 9 * k)
    h = heights(k)
    gy, gx = np.gradient(h, 7083.0 / 100 / k)   # cm over cm
    here = smooth(0.02, 0.25, near)   # no heights behind the last place: the file only repeats its edge there
    gx, gy = gx * here, gy * here
    steep = np.hypot(gx, gy)
    warp = noise(x * 0.05, y * 0.05, 5, 3) * 6
    dabs = noise(x * 0.75 + warp, y * 0.42 - warp, 9, 3, 0.6)          # short strokes of a brush
    broad = noise(x * 0.022, y * 0.03, 12, 4)
    grass = noise(x * 2.2, y * 0.9 + warp, 14, 2)
    # Colour of each place, flowing into each other
    total, tint = np.full(x.shape, 1e-4, np.float32), np.zeros((*x.shape, 3), np.float32) + np.array((46, 60, 58), np.float32) * 1e-4
    for name, c in covers.items():
        small = np.asarray(Image.fromarray(c).convert("L").resize((W, H), Image.Resampling.BOX)).astype(np.float32) / 255
        w = np.asarray(Image.fromarray(blur(blur(small, 10), 14), "F").resize((W * k, H * k), Image.Resampling.BILINEAR)) ** 1.4
        total += w
        tint += w[..., None] * np.array(TINTS.get(name, (92, 90, 72)), np.float32)
    tint /= total[..., None]
    wood = tint * 0.34 + np.array((8, 15, 20), np.float32)
    ground = tint * (0.62 + 0.55 * dabs + 0.34 * (broad - 0.5) + 0.18 * (grass - 0.5))[..., None] * 1.32
    colour = mix(wood * (0.7 + 0.6 * dabs)[..., None], ground, inside[..., None])
    # Built places have flags instead of grass
    stone = np.zeros(x.shape, np.float32)
    for name in BUILT:
        if name in covers:
            stone = np.maximum(stone, blur(covers[name].astype(np.float32), 2 * k))
    d, mark = cells(x * 0.33, y * 0.42, 21)
    flags = (0.80 + 0.45 * mark) * (0.45 + 0.55 * smooth(0.02, 0.10, d))
    colour = mix(colour, colour * flags[..., None] * 1.12, (stone * inside * smooth(0.30, 0.55, noise(x * 0.04, y * 0.04, 22, 3)) * 0.85)[..., None])
    # Moonlight from the upper left over hills and dips
    slope = np.clip(1 + 1.9 * (gx + gy) / np.sqrt(1 + 2.5 * steep ** 2), 0.35, 1.55)
    colour *= slope[..., None]
    level = (h - np.percentile(h, 5)) / max(np.ptp(np.percentile(h, (5, 95))), 1)
    colour *= mix(0.90, 1.18, np.clip(level, 0, 1))[..., None]
    # Rock where nobody can climb, with strokes down the fall
    rock = smooth(0.42, 0.75, steep + (dabs - 0.5) * 0.2)
    strokes = noise(x * 1.5 + 0.5 * np.sin(y), y * 0.28, 31, 3)
    face = np.array((92, 88, 96), np.float32) * (0.22 + 1.15 * strokes)[..., None] * np.clip(slope, 0.5, 1.5)[..., None]
    colour = mix(colour, face, (rock * 0.94)[..., None])
    foot = blur(rock, 1.6 * k)
    colour *= (1 - 0.55 * np.clip(np.roll(foot, 2 * k, 0) - rock, 0, 1))[..., None]
    crest = np.clip(rock - np.roll(rock, k // 2 + 1, 0), 0, 1)
    colour += crest[..., None] * np.array((92, 94, 104), np.float32) * 0.6
    # The rim of the open land lies lower than the trees: shade from above
    lip = np.clip(np.roll(1 - inside, round(1.7 * k), 0) - (1 - inside), 0, 1)
    colour *= (1 - 0.5 * blur(lip, 0.5 * k))[..., None]
    return dict(colour=colour, inside=inside, near=near, whole=whole, covers=covers, steep=steep, rock=rock, dabs=dabs, stone=stone)


def waters(p, colour):
    k, x, y = p.k, p.x, p.y
    wet = np.zeros(x.shape, np.float32)
    ripple = noise(x * 0.5, y * 2.2, 41, 3)
    shaky = (noise(x * 0.22, y * 0.22, 42, 3) - 0.5)
    for points, half, _ in terrain.BROOKS:
        line = rounded([at(a * 100, b * 100) for a, b in points])
        d = stroke(p, line, 3) + shaky * 1.6 - max(half * 100 / 70.8, 1.0) * 1.15
        bank = smooth(1.6, 0.1, d)
        body = smooth(0.35, -0.35, d)
        colour = mix(colour, np.array((30, 30, 30), np.float32), (bank * 0.55)[..., None])
        water = np.array((40, 78, 98), np.float32) * (0.55 + 0.7 * ripple)[..., None] + smooth(0.66, 0.76, ripple)[..., None] * np.array((120, 170, 190), np.float32)
        colour = mix(colour, water, body[..., None])
        wet = np.maximum(wet, smooth(2, 0, d))
    for a, b, c, e in terrain.LAKES:
        u, v = at(a * 100, b * 100)
        ru, rv = e * 100 * W / (AREA[3] - AREA[1]), c * 100 * H / (AREA[2] - AREA[0])
        d = (np.hypot((x - u) / ru, (y - v) / rv) - 1) * min(ru, rv) + shaky * 3
        colour = mix(colour, np.array((26, 30, 30), np.float32), (smooth(2.4, 0.2, d) * 0.6)[..., None])
        colour = mix(colour, np.array((26, 52, 64), np.float32) * (0.6 + 0.6 * ripple)[..., None], smooth(0.35, -0.35, d)[..., None])
        wet = np.maximum(wet, smooth(2, 0, d))
    if all(place in PLACES for place, *_ in RIVER):
        line = rounded([of(*q) for q in RIVER])
        d = stroke(p, line, 9) + shaky * 7
        t = np.full(x.shape, 99.0, np.float32)
        for place, a, b, r in POOLS:
            u, v = of(place, a, b)
            t = np.minimum(t, (np.hypot((x - u) / 1.7, y - v) - r) * 1.2)
        d = np.minimum(d - 6.0, t + shaky * 5)
        bank, body = smooth(3.0, 0.2, d), smooth(0.4, -0.4, d)
        colour = mix(colour, np.array((36, 14, 14), np.float32), (bank * 0.75)[..., None])
        deep = smooth(0, -5, d)
        blood = mix(np.array((112, 16, 20), np.float32), np.array((54, 5, 12), np.float32), deep[..., None]) * (0.62 + 0.75 * ripple)[..., None]
        shine = smooth(0.68, 0.78, ripple) * smooth(0, -1.2, d)
        blood += shine[..., None] * np.array((120, 54, 48), np.float32)
        colour = mix(colour, blood, body[..., None])
        wet = np.maximum(wet, smooth(2.5, 0, d))
    return colour, wet


def standing(g, wet, rng):
    """Everything that stands on the land, from the back to the front: (x, y, kind, size)."""
    kinds = [(re.compile(rule), kind, size, share) for rule, kind, size, share in things.RULES]
    out, seen = [], {}
    k = g["whole"].shape[1] // W
    for name, stage in STAGES.items():
        for thing in stage["instances"]:
            word = re.sub(r"\d+$", "", thing["mesh"])
            rule = next(((kind, size, share) for r, kind, size, share in kinds if r.match(word)), None)
            if not rule or rng.random() > rule[2]:
                continue
            x, y = of(name, *thing["at"][:2])
            if not (4 < x < W - 4 and 8 < y < H - 2):
                continue
            # Things of one kind keep their distance
            far = rule[1] * 0.42
            cell = (rule[0], int(x / far), int(y / far))
            if cell in seen:
                continue
            seen[cell] = True
            out.append((x, y, rule[0], rule[1] * rng.uniform(0.85, 1.15)))
    # The deep wood that nobody enters: what grows at the edge of the nearest place goes on
    small = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((W, H), Image.Resampling.BOX))
    near, water, rock, stone = small(g["near"]), small(wet), small(g["rock"]), small(g["stone"])
    who = np.stack([blur(small(c), 40) + 1e-6 * i for i, c in enumerate(g["covers"].values())])
    names, sure, who = list(g["covers"]), who.max(0), who.argmax(0)
    thin = noise(*np.meshgrid(np.arange(W, dtype=np.float32) * 0.016, np.arange(H, dtype=np.float32) * 0.022), 77, 3)
    for j in range(0, 92):
        for i in range(0, 122):
            x, y = 3 + i * 8.1 + rng.uniform(-3, 3) + (j % 2) * 4, 10 + j * 6.1 + rng.uniform(-2.4, 2.4)
            a, b = min(int(y), H - 1), min(int(x), W - 1)
            if x > W - 3 or y > H + 6 or near[a, b] > 0.10 or water[max(a - 3, 0):a + 2, b].max() > 0.1 or rock[a, b] > 0.4 or stone[a, b] > 0.02:
                continue
            place = names[who[a, b]] if sure[a, b] > 0.012 else None
            mixed = things.WOODS.get(place, things.WOODS[None])
            if thin[a, b] + rng.uniform(-0.15, 0.15) < mixed[0]:
                continue
            kind = rng.choice([m[0] for m in mixed[1]], p=[m[1] for m in mixed[1]])
            out.append((x, y, kind, things.SIZES[kind] * rng.uniform(0.8, 1.2), 0.58))
    # Towers where the walls turn, and the great buildings
    for name in BUILT:
        if name not in g["covers"]:
            continue
        ground = small(g["covers"][name]) > 0.4
        band = (blur(ground.astype(np.float32), 2) > 0.04) & ~(blur(small(g["whole"]), 1) > 0.3)
        corner = np.abs(blur(ground.astype(np.float32), 5) - 0.5) * band
        taken = []
        for i in np.argsort(-corner, axis=None)[:600]:
            b, a = divmod(int(i), W)
            if corner[b, a] > 0.14 and 12 < a < W - 12 and b > 20 and all(np.hypot(a - u, b - v) > 30 for u, v in taken):
                taken.append((a, b))
                out.append((a, b + 3, "tower", 17))
        if name in LANDMARKS:
            rows, columns = np.nonzero(ground)
            x = float(np.median(columns))
            y = float(rows[np.abs(columns - x) < 12].min()) + 4
            kind = LANDMARKS[name]
            out = [q for q in out if not (abs(q[0] - x) < 30 and y - 50 < q[1] < y + 2)]
            out.append((x, max(y, 64), kind, things.SIZES[kind]))
    return sorted(out, key=lambda t: t[1])


def walls(p, g, colour):
    """Stone around the places that were built."""
    k = p.k
    for name in BUILT:
        if name not in g["covers"]:
            continue
        c = blur(g["covers"][name].astype(np.float32), 1.0 * k) > 0.5
        wide = blur(c.astype(np.float32), 1.7 * k)
        band = (wide > 0.03) & ~c & (g["inside"] < 0.5)
        m = smooth(0.3, 0.7, blur(band.astype(np.float32), 0.3 * k))
        row, column = np.floor(p.y / 1.5), np.floor(p.x / 2.6 + 0.5 * (np.floor(p.y / 1.5) % 2))
        brick = 0.75 + 0.5 * noise(column + 0.5, row + 0.5, 61, 1)
        joint = np.minimum(np.abs(p.y / 1.5 - row - 0.5), 0.5 + 0 * p.x)
        stone = np.array((112, 102, 104), np.float32) * (brick * (1 - 0.45 * smooth(0.36, 0.5, joint)) * (0.7 + 0.6 * g["dabs"]))[..., None]
        light = np.clip(m - np.roll(m, round(0.8 * k), 0), 0, 1)
        shade = np.clip(np.roll(m, (round(2.6 * k), round(1.2 * k)), (0, 1)) - m, 0, 1)
        colour *= (1 - 0.6 * blur(shade, 0.6 * k))[..., None]
        colour = mix(colour, stone + light[..., None] * np.array((70, 74, 86), np.float32), m[..., None])
    return colour


def paths(p, colour, lines, wet):
    d = np.minimum.reduce([stroke(p, line, 1.2) for line in lines]) if lines else np.full(p.x.shape, 99.0, np.float32)
    here = np.nonzero(d < 4)
    x, y, d = p.x[here], p.y[here], d[here] + (noise(p.x[here] * 0.5, p.y[here] * 0.5, 71, 3) - 0.5) * 1.3
    m = smooth(1.25, 0.25, d) * smooth(0.28, 0.5, noise(x * 0.33, y * 0.33, 72, 2)) * (1 - 0.8 * wet[here])
    colour[here] = mix(colour[here], np.array((178, 150, 108), np.float32) * (0.72 + 0.5 * noise(x * 1.4, y * 1.4, 73, 2))[..., None], (m * 0.62)[..., None])
    return colour


def stamp(colour, line, picture, x, y, k):
    """A picture with its foot at (x, y). Also keeps its outline for the drawing."""
    h, w = picture.shape[:2]
    x0, y0 = round(x * k - w / 2), round(y * k - h * things.FOOT)
    a, b, c, d = max(0, x0), max(0, y0), min(colour.shape[1], x0 + w), min(colour.shape[0], y0 + h)
    if c <= a or d <= b:
        return
    part = picture[b - y0:d - y0, a - x0:c - x0]
    solid = part[..., 3:4]
    here = (slice(b, d), slice(a, c))
    colour[here] = colour[here] * (1 - solid) + part[..., :3]   # its colour is already multiplied
    line[here] = line[here] * (1 - solid[..., 0]) + part[..., 4]


def paint(k):
    begun = time.time()
    say = lambda what: print(f"{what}: {time.time() - begun:.0f} s", flush=True)
    p = Panel(k)
    g = land(p)
    say("ground")
    colour, wet = waters(p, g["colour"])
    shrink = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((W, H), Image.Resampling.BOX))
    colour = paths(p, colour, ways(shrink(g["whole"]) > 0.5, shrink(g["steep"])), wet)
    colour = walls(p, g, colour)
    say("water, ways and walls")
    rng = np.random.default_rng(6)
    line = np.zeros(p.x.shape, np.float32)
    rim = np.clip(g["inside"] * (1 - g["inside"]) * 4, 0, 1)
    line = np.maximum(line, rim * 0.9)
    line = np.maximum(line, smooth(0.25, 0.9, g["rock"]) * smooth(0.5, 0.7, noise(p.x * 1.5, p.y * 0.2, 31, 2)))
    stock = things.pictures(k)
    crowd = standing(g, wet, rng)
    for x, y, kind, size, *dark in crowd:
        picture = stock[kind][rng.integers(len(stock[kind]))]
        if abs(size / things.SIZES[kind] - 1) > 0.07:
            picture = things.scaled(picture, size / things.SIZES[kind])
        if dark:   # the wood that nobody enters stays behind
            picture = picture * np.array((dark[0] * 0.9, dark[0], dark[0] * 1.08, 1, 0.9 if rng.random() < 0.05 else 0), np.float32)
        stamp(colour, line, picture, x, y, k)
    say(f"{len(crowd)} things")
    # Mist in the deep wood, and the varnish of four hundred years
    mist = smooth(0.52, 0.80, noise(p.x * 0.012, p.y * 0.03, 81, 4)) * (1 - 0.7 * g["inside"])
    colour = mix(colour, np.array((70, 88, 104), np.float32), (mist * 0.22)[..., None])
    # What is nearer to the middle of the painter's lamp is warmer
    lamp = 1.14 * np.clip(1.10 - 0.34 * np.hypot((p.x / W - 0.45) * 1.3, p.y / H - 0.45) ** 1.6 * 2, 0.5, 1.1)
    colour *= lamp[..., None] * np.array((1.06, 1.0, 0.93), np.float32)
    grey = colour.mean(-1, keepdims=True)
    colour = grey + (colour - grey) * 0.98
    d, _ = cells(p.x * 0.11 + 0.8 * noise(p.x * 0.12, p.y * 0.12, 91, 2), p.y * 0.16, 92)
    fine, _ = cells(p.x * 0.32 + 0.6 * noise(p.x * 0.3, p.y * 0.3, 93, 2), p.y * 0.40, 94)
    crack = np.maximum(smooth(0.014, 0.002, d) * 0.55, smooth(0.020, 0.002, fine) * 0.24 * smooth(0.45, 0.62, noise(p.x * 0.03, p.y * 0.03, 95, 2)))
    colour *= (1 - crack)[..., None]
    colour += np.roll(crack, (1, 1), (0, 1))[..., None] * np.array((34, 32, 30), np.float32) * 0.5
    colour *= (0.94 + 0.12 * noise(p.x * 1.9, p.y * 1.9, 96, 2))[..., None]
    say("varnish")
    return np.uint8(np.clip(colour, 0, 255) + 0.5), line


def wood(line, k):
    """The bare panel: pale chalk on dark boards."""
    half = (W * 2, H * 2)
    boards = np.asarray(Image.open(OUT / "altar_boards.jpg").convert("RGB").resize(half, Image.Resampling.LANCZOS)).astype(np.float32)
    chalk = np.asarray(Image.fromarray(line, "F").resize(half, Image.Resampling.BOX))
    x, y = np.meshgrid(np.arange(half[0], dtype=np.float32) / 2, np.arange(half[1], dtype=np.float32) / 2)
    worn = smooth(0.28, 0.62, noise(x * 0.9, y * 0.9, 5, 3)) * (0.55 + 0.6 * noise(x * 0.03, y * 0.03, 6, 3))
    out = boards * 1.0 + (chalk * worn)[..., None] * np.array((116, 104, 92), np.float32) * 0.95
    return np.uint8(np.clip(out, 0, 255) + 0.5)


def main():
    k = 2 if "--draft" in sys.argv else 4
    picture, line = paint(k)
    if "--look" in sys.argv:
        folder = Path(sys.argv[sys.argv.index("--look") + 1])
        Image.fromarray(picture).save(folder / "map.png")
        Image.fromarray(wood(line, k)).save(folder / "map_wood.png")
    if k == 4:
        w, h = W * k // 2, H * k // 2
        for i in range(4):
            # Neighbours overlap, so that a triangle of the game's mesh finds all of itself in one of them
            x0, y0 = max(i % 2 * w - OVERLAP, 0), max(i // 2 * h - OVERLAP, 0)
            x1, y1 = min((i % 2 + 1) * w + OVERLAP, 2 * w), min((i // 2 + 1) * h + OVERLAP, 2 * h)
            Image.fromarray(picture[y0:y1, x0:x1]).save(OUT / f"map_{ZONE}_{i}.jpg", quality=90, subsampling=0)
        Image.fromarray(wood(line, k)).save(OUT / f"map_{ZONE}_wood.jpg", quality=88)
        print(f"{sum(f.stat().st_size for f in OUT.glob(f'map_{ZONE}_*.jpg')) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
