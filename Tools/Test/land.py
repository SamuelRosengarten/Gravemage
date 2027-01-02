"""Writes the tests of the whole land from Content/Data/World_BloodForest.json, so that they fit wherever the places lie.

    python Tools/Test/land.py

land_look_a, land_look_b   every watchfire, chest and boss with a picture. Run with -Width 3840 -Height 2160
land_walk_a, _b, _c, _d    on foot once around the mountain, from fire to fire. Look for "Walk: arrived" for each "Walk: ... corners", and "Walk: stuck"
land_frames                four pieces of that way for the times of the frames: "Frames:". Alone, with -Width 3840 -Height 2160
In the logs "Terrain: ... was" means that somebody was below the ground.
"""

import heapq
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "Content" / "Data"
sys.path.insert(0, str(HERE.parent / "Data"))
import world  # noqa: E402

rows = json.loads((DATA / "World_BloodForest.json").read_text(encoding="utf-8-sig"))
START = ["0 fresh", "1 rpg.Peace 1", "1.5 rpg.God", "2 rpg.Seed 7"]


def spots():
    for row in rows:
        ox, oy = row["At"]
        stage = json.loads((DATA / f"{row['Stage']}.json").read_text(encoding="utf-8-sig"))
        boss = (stage.get("encounter") or {}).get("boss")
        for kind in ("Watchfires", "Chests", "Shrines"):
            for thing in row.get(kind, []):
                yield row["Id"], thing["Id"], ox + thing["At"][0] - 260, oy + thing["At"][1], kind
        if boss:
            yield row["Id"], "Boss", ox + boss["at"][0] - 700, oy + boss["at"][1], "Boss"


def write(name, words, lines):
    (HERE / f"{name}.txt").write_text("\n".join([f"# {words} Written by land.py.", *START, *lines]) + "\n", encoding="ascii", newline="\n")
    print(name, lines[-1].split()[0], "s")


def main():
    found = list(spots())
    for part, name in enumerate(("land_look_a", "land_look_b")):
        half = found[part * (len(found) + 1) // 2:(part + 1) * (len(found) + 1) // 2]
        time, lines = 8.0, []
        for place, thing, x, y, _ in half:
            lines += [f"{time:g} rpg.Teleport {x:.0f} {y:.0f}", f"{time + 4.5:g} shot showui filename=\"@OUT@/{place}-{thing}.png\""]
            time += 5.5
        write(name, "Everything there is to find in the land.", lines + [f"{time + 1:g} quit"])
    fires = [(x, y, place) for place, _, x, y, kind in found if kind == "Watchfires"]
    cx, cy = sum(f[0] for f in fires) / len(fires), sum(f[1] for f in fires) / len(fires)
    # One fire for each twelfth of the circle, the outermost
    ring = {}
    for x, y, place in fires:
        key = int((math.atan2(y - cy, x - cx) + math.pi) / math.tau * 12) % 12
        if key not in ring or math.hypot(x - cx, y - cy) > math.hypot(ring[key][0] - cx, ring[key][1] - cy):
            ring[key] = (x, y, place)
    way = [ring[k] for k in sorted(ring)]
    legs = list(zip(way, way[1:] + way[:1]))
    ground = world.Ground([world.Place(r, rows) for r in rows])
    # Only where somebody from the first fire can get to: behind a wall there may be floor as well
    seen = ground.walk(next(world.Place(r, rows) for r in rows).point(rows[0]["Watchfires"][0]["At"]))
    roads = [road(ground, seen, a[:2], b[:2]) for a, b in legs]
    quarter = -(-len(legs) // 4)
    for part, letter in enumerate("abcd"):
        walk(f"land_walk_{letter}", list(zip(legs, roads))[part * quarter:(part + 1) * quarter])
    time, lines = 8.0, []
    for corners in roads[::3]:
        x, y = corners[0]
        # The first seconds belong to the building of the places around
        lines += [f"{time:.1f} rpg.Teleport {x:.0f} {y:.0f}", f"{time + 5:.1f} rpg.WalkPath {text(corners[1:])}", f"{time + 5.5:.1f} rpg.Frames 1", f"{time + 30:.1f} rpg.Frames 0"]
        time += 31
    write("land_frames", "The times of the frames on foot.", lines + [f"{time + 1:.1f} quit"])


def text(corners):
    return " ".join(f"{v:.0f}" for c in corners for v in c)


def road(ground, seen, start, goal):
    """The corners of a way on foot, rather in the open than along a wall."""
    near = lambda at: min(((i, j) for i in range(max(at[0] - 12, 0), at[0] + 13) for j in range(max(at[1] - 12, 0), at[1] + 13) if free(i, j)), key=lambda c: math.dist(c, at))
    free = lambda i, j: seen[j][i]
    tight = lambda i, j: not all(free(i + a, j + b) for a, b in ((3, 0), (-3, 0), (0, 3), (0, -3)))
    first, last = near(ground.cell(*start)), near(ground.cell(*goal))
    cost, back, heap = {first: 0.0}, {}, [(0.0, first)]
    while heap:
        _, here = heapq.heappop(heap)
        if here == last:
            break
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            to = here[0] + a, here[1] + b
            if free(*to) and free(here[0] + a, here[1]) and free(here[0], here[1] + b):
                c = cost[here] + math.hypot(a, b) * (3 if tight(*to) else 1)
                if c < cost.get(to, 1e9):
                    cost[to], back[to] = c, here
                    heapq.heappush(heap, (c + math.dist(to, last), to))
    assert last in cost, f"No way from {start} to {goal}"
    cells = [last]
    while cells[-1] in back:
        cells.append(back[cells[-1]])
    cells.reverse()

    def open_line(a, b):
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2
        return all(free(x, y) and not tight(x, y) for x, y in ((round(a[0] + (b[0] - a[0]) * t / n), round(a[1] + (b[1] - a[1]) * t / n)) for t in range(1, n)))

    corners, k = [cells[0]], 0
    while k < len(cells) - 1:
        far = next((m for m in range(min(k + 60, len(cells) - 1), k + 1, -1) if open_line(cells[k], cells[m])), k + 1)
        corners.append(cells[far])
        k = far
    return [ground.point(c) for c in corners]


def walk(name, legs):
    time, lines = 9.0, [f"8 rpg.Teleport {legs[0][1][0][0]:.0f} {legs[0][1][0][1]:.0f}"]
    for (_, (_, _, place)), corners in legs:
        lines.append(f"{time:.1f} rpg.WalkPath {text(corners[1:])}")
        time += sum(math.dist(a, b) for a, b in zip(corners, corners[1:])) * 1.15 / 550 + 4
        lines.append(f"{time - 1:.1f} shot showui filename=\"@OUT@/{len(lines) // 2 + 1}-{place}.png\"")
    write(name, "On foot around the mountain.", lines + [f"{time + 1:.1f} quit"])


main()
