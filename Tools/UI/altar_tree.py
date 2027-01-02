"""The tree of a class, carved out of the boards of the altarpiece: bones for boughs, with a channel in them that fills with blood.

Where the nodes sit is worked out here, from their names in Upgrades.json without the class (LifeA1, DamageN2, ...), and written into
Content/UI/altar_tree.json with the line of every link. SRPGUpgradeScreen.cpp reads it. All in units of a field of 680 by 464.
The art grows at the top, with its three paths as the last boughs. Life is in the roots, harm to the right, speed to the left.
"""

import json
import math
import re
from pathlib import Path

import numpy as np

import relief as rl
from relief import BLOOD, BONE, GLASS, GOLD, IRON, SILVER, WOOD, Relief, curve

DATA = Path(__file__).resolve().parents[2] / "Content" / "Data" / "Upgrades.json"
FIELD = (680, 464)
MIDDLE = (340, 262)
# For each bough: its middle line from the heart of the tree outwards, one point for each step, and how far a step to the side is
SPINES = {"Damage": ([(0, 0), (48, -4), (88, -14), (128, -24), (168, -22), (208, -34), (250, -50), (297, -46)], 27),
          "Speed": ([(0, 0), (-46, -6), (-88, -12), (-128, -18), (-170, -30), (-212, -26), (-252, -38), (-297, -56)], 27),
          "Class": ([(0, 0), (-3, -33), (4, -62), (3, -84), (-2, -102), (0, -118), (2, -133), (0, -174)], 36),
          "Life": ([(0, 0), (3, 35), (-4, 65), (-2, 86), (2, 104), (0, 119), (-2, 134), (0, 176)], 38)}
PATHS = [(-118, -186), (0, -222), (118, -186)]
STEPS = {"A1": (1, 0), "A2": (2, 0), "L1": (3, -1), "R1": (3, 1), "N1": (4, -2), "N2": (4, 2), "T1": (5, -1), "T2": (5, 1), "N3": (6, 0), "K": (7, 0)}
# Which way the side of a bough with N1 goes: 1 is down or right
SIDES = {"Damage": (0, -1), "Speed": (0, 1), "Class": (1, 0), "Life": (-1, 0)}


def rows():
    return json.loads(DATA.read_text(encoding="utf-8-sig"))


def places():
    """Name of a node without its class -> place in the field."""
    out = {"Start": MIDDLE}
    up = {(r["Id"].split("_")[1]): (r["X"], r["Y"]) for r in rows()}
    for name, (x, y) in up.items():
        m = re.match(r"(Life|Damage|Class|Speed)(.+)", name)
        if not m:
            continue
        branch = m.group(1)
        spine, wide = SPINES[branch]
        # Steps along the bough and to the side, from the plain cross of the data
        along, aside = {"Life": (-y, x), "Damage": (x, y), "Class": (y, x), "Speed": (-x, y)}[branch]
        px, py = spine[round(along)]
        lean = 1 - 0.10 * abs(aside)
        if branch in ("Damage", "Speed"):
            # Life lies below here, so what was above goes below
            out[name] = (MIDDLE[0] + px + 5 * abs(aside) * (1 if branch == "Damage" else -1) * 0, MIDDLE[1] + py - aside * wide * lean * (1 if branch == "Damage" else 1))
        else:
            out[name] = (MIDDLE[0] + px + aside * wide * lean, MIDDLE[1] + py)
    return out


def links():
    found = set()
    for r in rows():
        a = r["Id"].split("_")[1]
        for other in r["Links"]:
            found.add(tuple(sorted((a, other.split("_")[1]))))
    return sorted(found)


def line(a, b, where):
    """The bend of a bough between two nodes. Always the same, from the first name to the second."""
    p, q = np.array(where[a], float), np.array(where[b], float)
    way = q - p
    side = np.array((-way[1], way[0]))
    seed = sum(ord(c) * (i + 3) for i, c in enumerate(a + b))
    rng = np.random.default_rng(seed)
    far = a[:3] != b[:3] and "Start" not in (a, b)
    bend = rng.uniform(0.05, 0.13) * rng.choice((-1, 1)) if not far else 0.16 * np.sign(np.dot(side, (p + q) / 2 - MIDDLE) or 1)
    return curve(tuple(p), tuple(p + way * 0.33 + side * bend), tuple(p + way * 0.68 + side * bend * 0.75), tuple(q), n=7)


def thick(name):
    if name == "Start":
        return 11.5
    step = name[-2:] if name[-1] != "K" else "K"
    return {"A1": 9.8, "A2": 8.2, "L1": 5.6, "R1": 5.6, "N1": 4.8, "N2": 4.8, "T1": 4.0, "T2": 4.0, "N3": 4.6, "K": 3.6}[step]


def tendon(a, b):
    """Boughs that only touch: a thin root between two of them."""
    return a != "Start" and b != "Start" and re.match(r"[A-Z][a-z]+", a).group(0) != re.match(r"[A-Z][a-z]+", b).group(0)


def channel(r, points, wide, deep):
    """Cuts the bed of the sap, and returns where it is."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    s, x, y = r.area(min(xs) - 4, min(ys) - 4, max(xs) + 4, max(ys) + 4)
    d = np.full(x.shape, 99.0, np.float32)
    for a, b in zip(points, points[1:]):
        d = np.minimum(d, rl.segment(x, y, a, b)[0])
    w = wide * (0.8 + 0.5 * rl.noise(x * 0.25, y * 0.25, 5, 2))
    r.cut(s, deep * rl.smooth(w, w * 0.35, d))
    return s, rl.smooth(w * 0.86, w * 0.62, d)


def carve(full):
    """The tree on its boards. full: the same with blood in every channel."""
    import altar
    w, h = FIELD
    r = Relief(w, h, seed=7)
    for i, (a, b) in enumerate(((-10, 84), (84, 197), (197, 322), (322, 431), (431, 560), (560, 690))):
        altar.board(r, a + 0.3, -10, b - 0.3, h + 10, 0, 2.0, 1.1, burn=0.15, grain=1, tone=0.05 + 0.04 * ((i * 5) % 4) / 3)
    where = places()
    rng = np.random.default_rng(3)
    # Boughs without a node, behind: where the tree ends in fingers
    for name, (x, y) in where.items():
        if name[-2:] not in ("N1", "N2", "T1", "T2", "N3", "L1", "R1") or name == "Start":
            continue
        out = np.array((x, y)) - MIDDLE
        out = out / np.hypot(*out)
        for k in range(3):
            turn = rng.uniform(-1.1, 1.1)
            way = np.array((out[0] * math.cos(turn) - out[1] * math.sin(turn), out[0] * math.sin(turn) + out[1] * math.cos(turn)))
            n = rng.uniform(24, 50)
            p = [np.array((x, y)) + way * n * t + np.array((-way[1], way[0])) * math.sin(t * 3) * rng.uniform(-3, 3) for t in (0, 0.42, 0.75, 1)]
            r.finger([tuple(q) for q in p], rng.uniform(1.9, 2.9), (3, 2.5, 1.5, 0.4), tone=0.16)
    # Roots of the wood itself, and the limbs of bone
    beds = []
    for a, b in links():
        points = line(a, b, where)
        ra, rb = thick(a), thick(b)
        if tendon(a, b):
            r.thorns(points[::4] + [points[-1]], 1.5, 2.0, sum(map(ord, a + b)) % 97, WOOD, 9, 5, True, burn=0.15, tone=0.7)
            continue
        n = len(points)
        radii = [1.2 * (ra + (rb - ra) * i / (n - 1)) for i in range(n)]
        # Bones are thin in their middle and thick at the joints
        radii = [q * (0.70 + 0.34 * abs(2 * i / (n - 1) - 1) ** 2.2) for i, q in enumerate(radii)]
        lifted = [(x, y, 2.5) for x, y in points]
        r.rod(lifted, radii, BONE, flat=0.72, soft=1.2, tone=0.30)
        beds.append((points, min(ra, rb)))
    for name, (x, y) in where.items():
        t = thick(name)
        for k in range(3):
            a = rng.uniform(0, math.tau)
            r.ball(x + math.cos(a) * t * 0.35, y + math.sin(a) * t * 0.35, t * 0.95, t * 0.85, 2.0, t * 0.75, BONE, rng.uniform(0, 180), soft=1.5, tone=0.30)
    # The heart of the tree: ribs around it
    for s in (-1, 1):
        for i in range(5):
            y = MIDDLE[1] - 26 + i * 13
            n = 27 - abs(i - 2) * 4
            r.rod(curve((MIDDLE[0] + s * 4, y - 3), (MIDDLE[0] + s * n * 0.8, y - 6), (MIDDLE[0] + s * n * 1.1, y + 5), (MIDDLE[0] + s * n * 0.62, y + 13), n=8), [2.4, 2.1, 1.7, 0.9], BONE, z=6.5, tone=0.24)
    # Three last boughs for the paths of the art
    top = where["ClassN3"]
    for (px, py), start in zip(PATHS, (where["ClassN2"], where["ClassK"], where["ClassN1"])):
        end = (MIDDLE[0] + px, MIDDLE[1] + py)
        points = curve(start, ((start[0] * 0.5 + end[0] * 0.5) + (8 if px < 0 else -8 if px > 0 else 3), start[1] * 0.45 + end[1] * 0.55), end, n=9)
        r.rod([(x, y, 2) for x, y in points], [4.4, 3.1, 2.8, 3.4], BONE, flat=0.72, soft=1.2, tone=0.30)
        beds.append((points, 3.4))
    # Hands at the ends, that hold the greatest nodes
    for name, turn in (("DamageK", 0), ("SpeedK", 180), ("LifeK", 90), (0, -125), (1, -90), (2, -55)):
        x, y = where[name] if isinstance(name, str) else (MIDDLE[0] + PATHS[name][0], MIDDLE[1] + PATHS[name][1])
        for i in range(5):
            a = math.radians(turn + 180 + (i - 2) * 38)
            c, s = math.cos(a), math.sin(a)
            far = 19.5
            bend = (i - 2) * 0.16
            p = [(x + c * 5, y + s * 5), (x + c * far * 0.9, y + s * far * 0.9), (x + math.cos(a + bend) * far * 1.18, y + math.sin(a + bend) * far * 1.18), (x + math.cos(a + bend * 2.2) * far * 0.88, y + math.sin(a + bend * 2.2) * far * 0.88)]
            r.finger(p, 2.5, (2, 5, 9, 11), tone=0.26)
    masks = []
    for points, t in beds:
        masks.append(channel(r, points, max(1.5, t * 0.30), 1.6))
    if full:
        r.wet = np.zeros(r.z.shape, np.float32)
        for s, m in masks:
            r.wet[s] = np.maximum(r.wet[s], m)
        inside = r.wet > 0.5
        r.z = np.where(inside, r.z + 1.15, r.z)
        r.mat = np.where(inside, BLOOD, r.mat)
        r.glow[inside] += np.array((0.30, 0.012, 0.012), np.float32)
    return r


# Nodes: how wide each is, and what it is made of in each state
SIZES = {"Start": 50, "Small": 24, "Notable": 34, "Keystone": 42}
STATES = ("far", "near", "own")
PITCH = 64


def node(r, x, y, kind, state):
    """far: iron, shut. near: a golden rim with open claws. own: silver around a drop of blood that is lit."""
    n = SIZES[kind] / 2
    mat, tone = {"far": (IRON, 0.35), "near": (GOLD, 0.6), "own": (SILVER, 0.6)}[state]
    s, u, v = r.area(x - n, y - n, x + n, y + n)
    q = np.hypot(u - x, v - y)
    corners = {"Small": 0, "Notable": 8, "Keystone": 6, "Start": 12}[kind]
    a = np.arctan2(v - y, u - x)
    shape = q if not corners else q * np.cos((a + math.pi / corners) % (math.tau / corners) - math.pi / corners) / math.cos(math.pi / corners) * 0.98
    r.lay(s, 1.5 + 0 * q, shape < n * 0.86, GLASS if state == "own" else rl.LEATHER, tone=0.12)
    if state == "own":
        r.mat[s] = np.where((shape < n * 0.72), BLOOD, r.mat[s])
        r.z[s] = np.where(shape < n * 0.72, 1.5 + 0.9 * np.sqrt(np.clip(1 - (q / (n * 0.74)) ** 2, 0, 1)), r.z[s])
        r.glow[s] += (rl.smooth(n * 0.74, 0, q) * (shape < n * 0.72) * 0.22)[..., None] * np.array((1.0, 0.06, 0.05), np.float32)
    d = np.abs(shape - n * 0.84)
    t = n * 0.13
    r.lay(s, 2 + np.sqrt(np.clip(t * t - d * d, 0, None)) * 1.2, d < t, mat, tone=tone)
    if kind != "Small":
        d = np.abs(shape - n * 0.66)
        r.lay(s, 2 + np.sqrt(np.clip((n * 0.03) ** 2 - d * d, 0, None)), d < n * 0.03, mat, tone=tone + 0.15)
        for i in range(corners):
            b = math.tau * i / corners
            r.ball(x + math.cos(b) * n * 0.86, y + math.sin(b) * n * 0.86, n * 0.085, z=3, rz=n * 0.08, mat=mat, tone=tone + 0.2)
    if state != "far" or kind in ("Keystone", "Start"):
        for i in range(4):
            b = math.tau * (i + 0.5) / 4
            long = 1.24 if kind != "Small" else 1.30
            r.rod([(x + math.cos(b) * n * 0.86, y + math.sin(b) * n * 0.86, 2.5), (x + math.cos(b) * n * long, y + math.sin(b) * n * long, 1.5)], [n * 0.10, 0.12], mat, tone=tone)
    if state == "near":
        r.glow[s] += (rl.smooth(n * 0.2, n * 0.75, q) * (shape < n * 0.76) * 0.10)[..., None] * np.array((1.0, 0.50, 0.12), np.float32)


def nodes():
    r = Relief(PITCH * len(STATES), PITCH * len(SIZES))
    for j, kind in enumerate(SIZES):
        for i, state in enumerate(STATES):
            node(r, PITCH * (i + 0.5), PITCH * (j + 0.5), kind, state)
    return r


def signs():
    """The pictures of the boughs, 64 wide: a heart that is tied, a blade, a winged foot, and an eye in a hand. In tarnished silver."""
    r = Relief(64 * 4, 64)
    # Heart
    x, y = 32, 32
    for s in (-1, 1):
        r.ball(x + s * 6.5, y - 5, 10.5, 12, 1, 8, SILVER, s * 24, soft=2, tone=0.5)
    r.ball(x, y + 6, 10.5, 15, 1, 8, SILVER, soft=3, tone=0.5)
    r.rod(curve((x - 2, y - 13), (x - 4, y - 21), (x + 3, y - 26), n=6), [3.6, 2.9], SILVER, z=3, tone=0.5), r.rod(curve((x + 5, y - 13), (x + 9, y - 20), (x + 15, y - 21), n=6), [3.0, 2.2], SILVER, z=3, tone=0.5)
    for a, b in (((16, 24), (49, 36)), ((15, 36), (46, 24)), ((20, 44), (44, 42))):
        r.thorns([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 2.5), b], 1.1, 9, a[1], WOOD, 5, 3.5, False, burn=0.2, tone=0.8)
    # Blade
    x = 96
    r.plate(lambda a, b: rl.polygon(a, b, [(x - 4.5, 41), (x - 4.5, 12), (x, 2), (x + 4.5, 12), (x + 4.5, 41)]), (x - 5, 2, x + 5, 41), 1, 4.5, 4.5, SILVER, round_=False, tone=0.7)
    r.rod(curve((x - 15, 38), (x - 7, 42), (x, 41.5), (x + 7, 42), (x + 15, 38), n=6), [1.2, 2.6, 2.6, 1.2], SILVER, z=4, tone=0.45), r.rod([(x, 42, 3), (x, 56, 3)], [2.2, 2.2], SILVER, tone=0.3), r.ball(x, 58, 3.6, z=3, mat=BLOOD)
    r.wrap((x, 44), (x, 55), 2.6, 7, 0.55, 3, SILVER, 0.4)
    # Foot with a wing
    x = 160
    r.rod(curve((x - 4, 12), (x - 3, 30), (x - 1, 43), n=6), [6.5, 4.6, 5.0], SILVER, z=2, tone=0.5), r.rod(curve((x - 3, 45), (x + 6, 49), (x + 17, 52), n=6), [5.6, 4.4, 2.6], SILVER, z=2, tone=0.5), r.ball(x - 4, 47.5, 5.4, 4.8, 2, 4.5, SILVER, soft=1, tone=0.5)
    for i in range(6):
        r.rod(curve((x - 5, 38 - i * 2.2), (x - 15 - i * 0.6, 35 - i * 4.6), (x - 24 + i * 1.6, 30 - i * 5.0), n=6), [2.4, 2.6, 0.3], SILVER, z=5 - i * 0.5, tone=0.62 - i * 0.03)
    # A hand with an eye: the art
    x = 224
    r.ball(x, 42, 11, 12, 1, 5, SILVER, soft=1, tone=0.45), r.rod([(x - 1, 50, 1), (x - 1, 62, 1)], [7.5, 6.5], SILVER, soft=1, tone=0.45)
    for dx, tipx, tipy, t in ((-8, -12, 14, 2.5), (-3, -4.5, 5, 2.8), (3, 3.5, 5, 2.8), (8, 11, 12, 2.4)):
        r.rod(curve((x + dx, 36), (x + (dx + tipx) / 2, (36 + tipy) / 2), (x + tipx, tipy), n=6), [t * 1.1, t, t * 0.75], SILVER, z=2, soft=0.6, tone=0.5)
    r.rod(curve((x + 9, 47), (x + 17, 41), (x + 21, 32), n=6), [3.1, 2.7, 2.0], SILVER, z=2, soft=0.6, tone=0.5)
    r.ball(x, 42, 7.5, 4.6, 5.5, 2.4, GLASS, tone=0.9), r.ball(x, 42, 3.2, 3.2, 7, 1.8, BLOOD)
    for s in (-1, 1):
        r.rod(curve((x - 8.5, 42), (x, 42 + s * 6), (x + 8.5, 42), n=8), [0.3, 1.0, 0.3], SILVER, z=7.4, tone=0.8)
    return r


def bed(w, h):
    """Where blood runs, as a share of each pixel of a picture of the field."""
    where = places()
    x, y = np.meshgrid((np.arange(w, dtype=np.float32) + 0.5) * FIELD[0] / w, (np.arange(h, dtype=np.float32) + 0.5) * FIELD[1] / h)
    out = np.zeros(x.shape, np.float32)
    lines = [(line(a, b, where), min(thick(a), thick(b))) for a, b in links() if not tendon(a, b)]
    for points, t in lines:
        q = np.array(points)
        i0, i1 = np.searchsorted(x[0], (q[:, 0].min() - 6, q[:, 0].max() + 6))
        j0, j1 = np.searchsorted(y[:, 0], (q[:, 1].min() - 6, q[:, 1].max() + 6))
        s = (slice(j0, j1), slice(i0, i1))
        d = np.minimum.reduce([rl.segment(x[s], y[s], a, b)[0] for a, b in zip(points, points[1:])])
        wide = max(1.5, t * 0.30)
        out[s] = np.maximum(out[s], rl.smooth(wide * 1.15, wide * 0.7, d))
    return out


def tell():
    """What the game has to know: the places, and the line of each link."""
    where = places()
    out = {"Field": FIELD, "Places": {k: [round(v, 1) for v in p] for k, p in sorted(where.items())}, "Paths": [[MIDDLE[0] + x, MIDDLE[1] + y] for x, y in PATHS],
           "Links": [{"From": a, "To": b, "Line": [round(v, 1) for p in line(a, b, where)[::2] + [line(a, b, where)[-1]] for v in p]} for a, b in links()]}
    return json.dumps(out, separators=(",", ":")).replace("},{", "},\n{")
