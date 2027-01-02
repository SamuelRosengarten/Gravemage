"""The plan of the land as it is, from above: python Tools/Data/round_plan.py out.png

Heights from Tools/Blender/terrain.py, what can be walked on from the stages, and the fires, chests and bosses from the file of the world.
"""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import world
from world import terrain

STEP = 50  # cm for each pixel


def main():
    rows = json.loads((world.DATA / "World_BloodForest.json").read_text(encoding="utf-8"))
    area = next(z for z in json.loads((world.DATA / "Zones.json").read_text(encoding="utf-8")) if z["Id"] == "BloodForest")["MapArea"]
    places = [world.Place(r, rows) for r in rows]
    ground = world.Ground(places)
    seen = np.array([np.frombuffer(row, np.uint8) for row in ground.walk(places[0].point(places[0].stage["encounter"]["start"]))], bool)
    xs, ys = np.arange(area[2], area[0], -STEP), np.arange(area[1], area[3], STEP)
    pick = lambda at, low, size, most: np.clip(np.round((at - low) / size).astype(int), 0, most - 1)
    grid = terrain.grid().astype(float)
    u, v = pick(xs, terrain.LOW[0], terrain.CELL, grid.shape[0]), pick(ys, terrain.LOW[1], terrain.CELL, grid.shape[1])
    h, (a, b) = grid[np.ix_(u, v)], (g[np.ix_(u, v)] for g in np.gradient(grid, terrain.CELL))
    i, j = np.floor((xs - ground.low[0]) / world.CELL).astype(int), np.floor((ys - ground.low[1]) / world.CELL).astype(int)
    inside = ((i >= 0) & (i < ground.size[0]))[:, None] & ((j >= 0) & (j < ground.size[1]))[None]
    walk = seen.T[np.ix_(np.clip(i, 0, ground.size[0] - 1), np.clip(j, 0, ground.size[1] - 1))] & inside
    low, high = np.array([44, 66, 42]), np.array([206, 190, 160])
    t = np.clip((h + 150) / 2700, 0, 1)[..., None]
    rgb = (low * (1 - t) + high * t) * np.clip(1 + 1.2 * (a - 0.5 * b), 0.5, 1.6)[..., None]
    rgb[~walk] = rgb[~walk] * 0.25 + 8
    rgb[np.hypot(a, b) > terrain.STEEPEST] = (112, 60, 44)
    picture = Image.fromarray(np.uint8(np.clip(rgb, 0, 255)))
    draw = ImageDraw.Draw(picture)
    at = lambda p: ((p[1] - area[1]) / STEP, (area[2] - p[0]) / STEP)
    for points, half, _ in terrain.BROOKS:
        draw.line([at((x * 100, y * 100)) for x, y in points], fill=(70, 110, 150), width=5, joint="curve")
    for x, y, c, d in terrain.LAKES:
        (x0, y0), (x1, y1) = at(((x + c) * 100, (y - d) * 100)), at(((x - c) * 100, (y + d) * 100))
        draw.ellipse((x0, y0, x1, y1), fill=(50, 84, 120))
    big, small = ImageFont.truetype("georgiab.ttf", 22), ImageFont.truetype("georgia.ttf", 18)
    dot = lambda p, r, colour: draw.ellipse((at(p)[0] - r, at(p)[1] - r, at(p)[0] + r, at(p)[1] + r), fill=colour, outline=(20, 10, 10))
    for p in places:
        for key, colour in (("Chests", (230, 200, 80)), ("Shrines", (170, 110, 240)), ("Watchfires", (255, 140, 40))):
            for entry in p.row.get(key, []):
                dot(p.point(entry["At"]), 6, colour)
        boss = p.boss() if p.row.get("Boss") else None
        if boss:
            dot(boss[0], 12, (200, 30, 30))
        name = ((p.box[0] + p.box[2]) / 2, (p.box[1] + p.box[3]) / 2)
        draw.text(at(name), p.row["Name"], font=big if boss else small, fill=(255, 232, 190), anchor="mm", stroke_width=3, stroke_fill=(10, 8, 8))
    picture.save(sys.argv[1])
    print(f"{walk.sum() * STEP * STEP / 1e4:.0f} m2 to walk on, {picture.size}")


main()
