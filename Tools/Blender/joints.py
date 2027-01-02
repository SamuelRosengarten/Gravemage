"""Where the halves of a weapon meet, and where the pieces of its three blows sit.

    python Tools/Blender/joints.py      reads the bakes of armoury.py, writes Tools/Blender/out/forge_joints.json and the same file beside the bakes

Everything is in centimetres and in the axes of Unreal, where Y is mirrored against Blender. Joint: from the hand to the joint along +X, which is
where the origin of both halves goes. Sockets: At is a place on the half, Way points out of it, Size is how wide a piece looks right there.
A model of a piece is PIECE wide, so its scale is Size / PIECE. Way is the +Z of the piece, and its +X goes towards the tip.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import numpy as np

import armoury
import halves
import weapons_two

PIECE = 20.0
# Set: class in the game, width of a piece on the head and on the grip
SETS = {"GreatswordHalves": ("Warrior", 14.0, 7.0), "ShieldHalves": ("Guardian", 15.0, 6.5), "DaggerHalves": ("Assassin", 5.5, 3.2), "StaffHalves": ("Mage", 10.0, 6.0), "WandHalves": ("Mage", 10.0, 6.0), "ScytheHalves": ("Reaper", 11.0, 6.0), "BellHalves": ("Summoner", 10.0, 5.5),
        "BowHalves": ("Ranger", 8.0, 4.5), "BossBowHalves": ("Ranger", 8.0, 4.5), "FlaskHalves": ("Alchemist", 9.0, 4.5), "BossFlaskHalves": ("Alchemist", 9.0, 4.5)}
halves.AT.update(weapons_two.KINDS)
# Shares of the length for the three blows
HEAD, GRIP, BOARD = (0.20, 0.47, 0.74), (0.86, 0.45, 0.10), ((0.0, -0.52), (-0.46, 0.34), (0.46, 0.34))
# Faces that no piece may cover, as circles (x, y, radius) on the half, and sockets set by hand as (x, y)
AVOID = {"StaffTwig_Head": [(42, 0, 8)], "StaffSpine_Head": [(53, 2, 10), (21, 3, 5)], "StaffCradle_Head": [(44, 0, 10)], "StaffRotroot_Head": [(37, 5, 4), (37, -5, 4), (25, 0, 5)], "StaffMeatHook_Head": [(20, -27, 11)],
         "StaffBroom_Head": [(42, -10, 4)], "WandCandle_Head": [(34, 0, 7)], "WandFlies_Head": [(28, 0, 8)], "WandFork_Head": [(36, 0, 10)], "WandRedVow_Head": [(32, 0, 9)], "DaggerSpoons_Head": [(25, 0, 4)], "DaggerLetters_Head": [(16, 0, 2.5)],
         "ShieldPlatter_Head": [(2, 0, 9)], "ShieldDoorman_Head": [(24, 0, 11)], "ShieldBark_Head": [(12, 10, 6), (12, -10, 6), (-13, 0, 9)], "ShieldRefusal_Head": [(6, 0, 10), (34, 0, 5)], "ShieldBanner_Head": [(0, 0, 10)]}
FIXED = {"SwordHeadsman_Head": {1: (27, 7.5), 2: (54, -7.5), 3: (84, 7.5)}}


def surface(verts, faces, step):
    """What a camera above sees: height for each cell of a grid, and the corner of the grid."""
    low = verts[:, :2].min(axis=0) - step
    size = np.ceil((verts[:, :2].max(axis=0) + step - low) / step).astype(int) + 1
    top = np.full(size, -np.inf)
    for a, b, c in verts[faces]:
        i0, j0 = np.floor((np.minimum(np.minimum(a, b), c)[:2] - low) / step).astype(int)
        i1, j1 = np.ceil((np.maximum(np.maximum(a, b), c)[:2] - low) / step).astype(int)
        u, v = np.meshgrid(low[0] + np.arange(i0, i1 + 1) * step, low[1] + np.arange(j0, j1 + 1) * step, indexing="ij")
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-9:
            continue
        s = ((u - a[0]) * (c[1] - a[1]) - (v - a[1]) * (c[0] - a[0])) / area
        t = ((b[0] - a[0]) * (v - a[1]) - (b[1] - a[1]) * (u - a[0])) / area
        inside = (s >= -1e-6) & (t >= -1e-6) & (s + t <= 1 + 1e-6)
        block = top[i0:i1 + 1, j0:j1 + 1]
        block[inside] = np.maximum(block[inside], (a[2] + s * (b[2] - a[2]) + t * (c[2] - a[2]))[inside])
    return top, low


def seat(name, top, low, step, wanted, reach, radius, taken):
    """The flattest place near the one that is wanted: (point, direction)."""
    n = int(np.ceil(radius / step))
    du, dv = np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1), indexing="ij")
    disc = du ** 2 + dv ** 2 <= (radius / step) ** 2
    best, chosen = np.inf, None
    for i in range(n, top.shape[0] - n, 2):
        for j in range(n, top.shape[1] - n, 1):
            p = low + np.array([i, j]) * step
            off = (p - wanted) / reach
            if abs(off[0]) > 1 or abs(off[1]) > 1 or not np.isfinite(top[i, j]):
                continue
            patch = top[i - n:i + n + 1, j - n:j + n + 1][disc]
            solid = np.isfinite(patch)
            gaps = 1 - solid.mean()
            middle = np.median(patch[solid])
            cost = 1.2 * gaps + 0.5 * np.abs(patch[solid] - middle).mean() / radius + 0.5 * np.hypot(*off) + 0.8 * max(0.0, middle - top[i, j]) / radius
            cost += sum(3.0 * max(0.0, 1 - np.hypot(*(p - q[:2])) / (radius * 2.3)) for q in taken)
            cost += sum(3.0 * (np.hypot(p[0] - x, p[1] - y) < r + radius * 0.7) for x, y, r in AVOID.get(name, ()))
            if cost < best:
                inner = solid & (np.abs(patch - middle) < radius * 0.8)
                rows = np.column_stack([du[disc][inner] * step, dv[disc][inner] * step, np.ones(inner.sum())])
                slope = np.linalg.lstsq(rows, patch[inner], rcond=None)[0] if inner.sum() > 5 else np.array([0, 0, middle])
                way = np.array([-slope[0], -slope[1], 1.0]) * (0.6, 0.6, 1.0)
                best, chosen = cost, (np.array([*p, middle]), way / np.linalg.norm(way))
    return chosen


def sockets(name, verts, faces, kind, size):
    """Three of them. A board is a shield, which looks along +X."""
    if kind == "Board":
        # Up becomes along and the front becomes up
        verts = verts[:, [2, 1, 0]] * (1, -1, 1)
    step = max(0.25, size / 24)
    top, low = surface(verts, faces, step)
    span = verts.max(axis=0) - verts.min(axis=0)
    found = []
    for blow in range(3):
        if kind == "Board":
            middle = (verts.max(axis=0) + verts.min(axis=0)) / 2
            u, v = BOARD[blow][1], BOARD[blow][0]
            wanted, reach = np.array([middle[0] + u * span[0] / 2, v * span[1] / 2]), np.array([span[0] * 0.16, span[1] * 0.2])
        else:
            share = (HEAD if kind == "Head" else GRIP)[blow]
            x0, x1 = (4.0 if size > 6 else 2.5, verts[:, 0].max()) if kind == "Head" else (verts[:, 0].min(), -2.0)
            wanted, reach = np.array([x0 + (x1 - x0) * share, 0.0]), np.array([(x1 - x0) * 0.13, max(span[1] * 0.45, 3.0)])
        reach = reach * (1.5 if name in AVOID else 1.0)
        spot = FIXED.get(name, {}).get(blow + 1)
        if spot:
            wanted, reach = np.array(spot, float), np.array([step * 2.1, step * 2.1])
        radius, place = size * 0.36, None
        while place is None and radius > step:
            place = seat(name, top, low, step, wanted, reach, radius, [p for p, _ in found])
            if place is None:
                reach = reach * 1.4
                radius *= 0.85
        found.append(place)
    if kind == "Board":
        back = lambda p: np.array([p[2], -p[1], p[0]])
        found = [(back(p), back(w)) for p, w in found]
    return found


def measured(job):
    """One half: its set, name and shape in, its weapon, which half and its entry out."""
    name, thing, verts, faces = job
    _, wide, narrow = SETS[name]
    short = thing.replace("SM_Weapon_", "")
    which = "Head" if "_Head" in short else "Grip"
    shield = name == "ShieldHalves"
    # The blade of the other hand strikes, so it is the grip of a shield that has the places of a head
    kind, size = ("Board", wide) if shield and which == "Head" else ("Head", narrow) if shield else (which, wide if which == "Head" else narrow)
    return short.replace(f"_{which}", ""), which, {"Mesh": thing, "Triangles": len(faces), "Length": round(float(verts[:, 0].max()), 1), "Size": size,
                                                   "Sockets": [{"At": [round(float(v), 2) for v in p * (1, -1, 1)], "Way": [round(float(v), 3) for v in w * (1, -1, 1)]} for p, w in sockets(short, verts, faces, kind, size)]}


def table():
    out = {"PieceWidth": PIECE, "Weapons": {}}
    jobs = [(name, thing, verts, faces) for name in SETS if (armoury.BAKED / f"{name}.npz").exists() for thing, verts, faces, _ in armoury.load(name)]
    with ProcessPoolExecutor(6) as pool:
        done = list(pool.map(measured, jobs, chunksize=2))
    for (name, *_), (weapon, which, half) in zip(jobs, done):
        entry = out["Weapons"].setdefault(weapon, {"Class": SETS[name][0]})
        entry[which] = half
        if which == "Grip":
            entry["Joint"] = 0.0 if name == "ShieldHalves" else halves.AT[weapon][0]
    return out


def main():
    data = table()
    text = json.dumps(data, indent=1)
    for path in (Path(__file__).resolve().parent / "out" / "forge_joints.json", armoury.BAKED / "forge_joints.json"):
        path.parent.mkdir(exist_ok=True)
        path.write_text(text + "\n", encoding="ascii", newline="\n")
    print(f"{len(data['Weapons'])} weapons")
    for weapon, entry in data["Weapons"].items():
        print(f"{weapon}: joint {entry.get('Joint', '-')}, triangles {' + '.join(str(entry[w]['Triangles']) for w in ('Head', 'Grip') if w in entry)}")


if __name__ == "__main__":
    main()
