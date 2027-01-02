"""Renders a picture of every weapon and every item, out of the models of the game and with one light for all of them.

    powershell -File Tools/Blender/quiet.ps1 icons_things.py [--only SwordHeadstone,HatFelt] [--samples 64]

Writes Tools/Blender/out/things/<Id>.png, 512 pixels wide without a background. Tools/UI/things.py finishes them into the 256 pixels
that make_ui.py packs. Weapons lie from the lower left to the upper right, with the head up. Uses the processor only, like hud_forge.py:
the graphics card belongs to the game.

The picture: +X goes right, +Z up, and the eye looks along +Y.
"""

import argparse
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import bpy
import numpy as np
from mathutils import Matrix, Vector

import armoury
import build_loot
import loot
import rpg_blender
import wardrobe_sheet
from render_preview import painted

ROOT = HERE.parents[1]
OUT = HERE / "out" / "things"
SIZE = 512
# Of the picture, left free around the thing
MARGIN = 0.05
ITEMS = {row["Id"]: row for row in json.loads((ROOT / "Content" / "Data" / "Items.json").read_text(encoding="utf-8"))}
SETS = ("Greatswords", "Shields", "Daggers", "Staffs", "Wands", "Scythes", "Bells", "Bows", "BossBows", "Flasks", "BossFlasks")
# A staff is long and thin: only so much of it is shown, from the head down, or nobody would know it in a small cell.
SHOWN = {"Staffs": 0.62, "Greatswords": 0.84, "Wands": 1.0, "Scythes": 0.78}
# The item and its model where they are not called the same, from RPGLootStyle.h
LOOT = {"Gold": "GoldLarge", "HealthPotionSmall": "HealthSmall", "HealthPotionMedium": "HealthMedium", "HealthPotionLarge": "HealthLarge",
        "ManaPotionSmall": "ManaSmall", "ManaPotionMedium": "ManaMedium", "ManaPotionLarge": "ManaLarge",
        "MatBloodThimble": "MatBloodCube", "MatStringySinew": "MatSinew"}


def turn(degrees, axis):
    return Matrix.Rotation(math.radians(degrees), 4, axis)


def diagonal(lean=45.0, roll=16.0):
    """A weapon is long along its own X, wide along Y and has its front at Z."""
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    return Matrix(((s, -c, 0, 0), (0, 0, -1, 0), (c, s, 0, 0), (0, 0, 0, 1))) @ turn(roll, "X")


def sun(name, energy, color, way, angle):
    """way: where the light comes from, right, up and towards the eye."""
    data = bpy.data.lights.new(name, "SUN")
    data.energy, data.color, data.angle = energy, color, angle
    item = bpy.data.objects.new(name, data)
    item.rotation_euler = Vector((-way[0], way[2], -way[1])).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(item)


def studio(samples):
    """The light of hud_forge.py: a warm key from the upper left, a cold front, the magenta of the night from the lower right."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", samples, True
    scene.render.threads_mode, scene.render.threads = "FIXED", 5
    scene.render.film_transparent = True
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = -0.25
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    settings = scene.render.image_settings
    settings.file_format, settings.color_mode = "PNG", "RGBA"
    sun("Key", 4.6, (1.0, 0.88, 0.72), (-0.62, 0.95, 0.90), 0.16)
    sun("Rim", 3.0, (0.72, 0.30, 0.95), (0.95, -0.55, 0.05), 0.30)
    sun("Front", 1.5, (0.72, 0.82, 1.0), (0.45, 0.10, 1.0), 1.0)
    world = bpy.data.worlds.new("Night")
    scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    ground = next(n for n in nodes if n.type == "BACKGROUND")
    where, parts, shift, band = (nodes.new(f"ShaderNode{n}") for n in ("TexCoord", "SeparateXYZ", "MapRange", "ValToRGB"))
    links.new(where.outputs["Generated"], parts.inputs["Vector"])
    shift.inputs["From Min"].default_value, shift.inputs["From Max"].default_value = -1, 1
    links.new(parts.outputs["Z"], shift.inputs["Value"])
    links.new(shift.outputs["Result"], band.inputs["Fac"])
    stops = ((0.0, (0.10, 0.03, 0.12)), (0.30, (0.20, 0.07, 0.24)), (0.48, (0.06, 0.06, 0.10)), (0.60, (0.18, 0.18, 0.26)), (0.74, (1.3, 1.1, 0.9)), (0.86, (0.8, 0.8, 0.85)), (1.0, (0.25, 0.32, 0.55)))
    ramp = band.color_ramp
    while len(ramp.elements) < len(stops):
        ramp.elements.new(0.5)
    for element, (at, colour) in zip(ramp.elements, stops):
        element.position, element.color = at, (*colour, 1)
    links.new(band.outputs["Color"], ground.inputs["Color"])
    ground.inputs["Strength"].default_value = 0.75
    camera = bpy.data.cameras.new("Eye")
    camera.type, camera.clip_end = "ORTHO", 10000
    eye = bpy.data.objects.new("Eye", camera)
    eye.rotation_euler = (math.pi / 2, 0, 0)
    bpy.context.collection.objects.link(eye)
    scene.camera = eye
    return eye


def points(pieces):
    """Every corner of the meshes, where it stands."""
    found = []
    for mesh, matrix in pieces:
        raw = np.empty(len(mesh.vertices) * 3, np.float32)
        mesh.vertices.foreach_get("co", raw)
        m = np.array(matrix)
        found.append(raw.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
    return np.concatenate(found)


def shoot(eye, name, pieces, shown=1.0):
    """pieces: (mesh, matrix). shown: how much of its length, from the upper right corner down."""
    started = time.time()
    items = []
    for mesh, matrix in pieces:
        item = bpy.data.objects.new(name, mesh)
        item.matrix_world = matrix
        bpy.context.collection.objects.link(item)
        items.append(item)
    at = points(pieces)
    if shown < 1:
        along = at[:, 0] + at[:, 2]
        at = at[along > along.max() - (along.max() - along.min()) * shown]
    low, high = at.min(0), at.max(0)
    eye.data.ortho_scale = max(high[0] - low[0], high[2] - low[2]) / (1 - 2 * MARGIN)
    eye.location = ((low[0] + high[0]) / 2, low[1] - 2000, (low[2] + high[2]) / 2)
    bpy.context.scene.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    for item in items:
        bpy.data.objects.remove(item)
    print(f"{name}: shot in {time.time() - started:.0f} s, faces {sum(len(m.polygons) for m, _ in pieces)}", flush=True)


def things_of(name):
    """The meshes of a baked set. Each of them has to outlive the object that it was made with."""
    material = painted(name, armoury.BAKED, name, rim=False)
    found = {}
    for thing, *rest in armoury.load(name):
        item = armoury.make_mesh(thing, *rest, material)
        found[thing] = item.data
        item.data.use_fake_user = True
        bpy.data.objects.remove(item)
    return found


def weapons(wanted):
    for name in SETS:
        ids = [i for i, row in ITEMS.items() if row["Type"] == "Staff" and wanted(i)]
        things = things_of(name) if ids else {}
        for thing in [t for t in things if not t.endswith("_Off")]:
            item = thing.removeprefix("SM_Weapon_")
            if item not in ids:
                continue
            main, off = things[thing], things.get(f"{thing}_Off")
            if name == "Shields" and off:
                # The shield in front, its face along X, and the blade behind it
                size = np.ptp(points([(off, Matrix.Identity(4))])[:, 2])
                long = np.ptp(points([(main, Matrix.Identity(4))])[:, 0])
                blade = Matrix.Translation((0, 30, 0)) @ diagonal() @ Matrix.Translation((-long * 0.36, 0, 0)) @ Matrix.Scale(max(1.0, size * 1.3 / long), 4)
                middle = points([(off, Matrix.Identity(4))])
                centre = Matrix.Translation(-Vector([float(v) for v in (middle.min(0) + middle.max(0)) / 2]))
                yield item, [(main, blade), (off, turn(-90 + 24, "Z") @ centre)], 1.0
            elif name == "Daggers":
                # A pair, crossed: the one of the other hand lies behind
                other = off or main
                yield item, [(main, diagonal(38)), (other, Matrix.Translation((0, 14, 0)) @ diagonal(-38, -16))], 1.0
            elif name.endswith("Bows"):
                # From the side, with the string below
                yield item, [(main, diagonal(45, -78))], 1.0
            elif name.endswith("Flasks"):
                # Upright, as one sets a bottle down
                yield item, [(main, diagonal(192, 14))], 1.0
            else:
                yield item, [(main, diagonal())], SHOWN.get(name, 1.0)


def clothes(wanted):
    small = things_of("Worn")
    for item, row in ITEMS.items():
        if not wanted(item) or row["Type"] not in ("Hat", "Ring", "Robe"):
            continue
        mesh = small.get(f"SM_Worn_{item}")
        if mesh and row["Type"] == "Hat":
            # Its front is X. From a little above, turned a little to the left
            yield item, [(mesh, turn(14, "X") @ turn(-90 + 28, "Z"))], 1.0
        elif mesh:
            # What it has on top is at X: that goes up, and the eye looks through the ring from the side
            yield item, [(mesh, turn(-20, "X") @ turn(-30, "Z") @ diagonal(84, 0))], 1.0
        elif row["Type"] == "Robe" and (armoury.BAKED / f"{item}.npz").exists():
            shape = wardrobe_sheet.dressed("Mage", (item,))[1][0]
            yield item, [(shape, turn(6, "X") @ turn(-90 + 20, "Z"))], 1.0


def spoils(wanted, done):
    models = {part.name: part for part in loot.models()}
    for item, row in ITEMS.items():
        part = models.get(LOOT.get(item, item))
        if not wanted(item) or item in done or row["Type"] == "Staff" or part is None:
            continue
        made = build_loot.make(part, item, lambda name: bpy.data.materials.get(name) or build_loot.solid_material(name))
        # They were made for twenty pixels: rounder, because here they are ten times as large
        smooth = made.modifiers.new("Round", "SUBSURF")
        smooth.levels = smooth.render_levels = 2
        mesh = bpy.data.meshes.new_from_object(made.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        mesh.use_fake_user = True
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        bpy.data.objects.remove(made)
        # These look at the camera of the game from X = minus
        yield item, [(mesh, turn(20, "X") @ turn(90 - 24, "Z"))], 1.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", help="ids, with commas between them")
    parser.add_argument("--samples", type=int, default=64)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    only = set(args.only.split(",")) if args.only else None
    wanted = lambda name: not only or name in only
    OUT.mkdir(parents=True, exist_ok=True)
    rpg_blender.reset_scene()
    jobs = [*weapons(wanted), *clothes(wanted)]
    jobs += spoils(wanted, {name for name, *_ in jobs})
    for item in list(bpy.data.objects):
        bpy.data.objects.remove(item)
    eye = studio(args.samples)
    for job in jobs:
        shoot(eye, *job)
    missing = [i for i in ITEMS if wanted(i) and i not in {name for name, *_ in jobs}]
    print(f"{len(jobs)} things in all. PROBLEM, no model: {missing}" if missing else f"{len(jobs)} things in all")


if __name__ == "__main__":
    main()
