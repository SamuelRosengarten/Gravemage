"""Shows what hands have built with the camera and the light of the game (CALM in openwood.py): one low warm sun from up the screen on the left, a dark
sky without a colour. Models beside each other, or a place of a stage. For judging, not for the game.

    quiet.ps1 built_view.py --out Saved/Test/built/walls.png --rows "kit:made(lambda p: wall(p, (0, 0), (0, 900), 400))|kit_siege:wagon(1)/kit:crate()"
    quiet.ps1 built_view.py --out Saved/Test/built/gate.png --stage GallowsGate --at 3050,11300/1500,4800 [--zoom 1.0] [--sun 1.0] [--skip plants,growth]

Rows are parted by /, models by |. made(f) is a part into which f builds. --kits takes the kits of another folder, such as an older state of this one.
--sun is how much of the sun gets through the leaves: 0 is the shade alone. --part shows only the parts of a stage whose names begin so.
"""

import argparse
import importlib
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--out", required=True)
parser.add_argument("--rows")
parser.add_argument("--stage")
parser.add_argument("--at")
parser.add_argument("--part", default="")
parser.add_argument("--skip", default="", help="functions of the stage that are left out, to be faster")
parser.add_argument("--kits", default=str(HERE))
parser.add_argument("--scale", type=float, default=1.6, help="pixels for a centimetre: 1.6 is the game in 4K, 2.8 its nearest zoom")
parser.add_argument("--zoom", type=float, default=1.0)
parser.add_argument("--sun", type=float, default=1.0)
parser.add_argument("--samples", type=int, default=40)
parser.add_argument("--width", type=int, default=1920)
parser.add_argument("--gap", type=float, default=60)
parser.add_argument("--pitch", type=float, default=36)
parser.add_argument("--exposure", type=float, default=0.0)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
sys.path.insert(0, str(Path(args.kits).resolve()))
sys.dont_write_bytecode = True

import bpy

import build_layout
import clearing_view as view
import openwood
import rpg_blender
from kit import Part

if Path(args.kits).resolve() == HERE:
    # What the other kits will give out once they take it from built_camp.py
    import built_camp
    for kit_name, names in built_camp.REPLACES.items():
        for name in names:
            setattr(importlib.import_module(kit_name), name, getattr(built_camp, name))

view.TEXTURES, view.BAKED = HERE.parent / "Textures" / "out", HERE / "baked"
view.CUTOUTS.update({"grove_leaf": 0.5, "grove_herb": 0.5, "decal_ivy": 0.4, "banner_cloth": 0.4, "window_stained": 0.4, "door_wood": 0.4, "plants": 0.4, "web": 0.4, "fish_net": 0.4, "reeds": 0.4, "pine_bough": 0.4})


def made(build):
    p = Part("Made")
    build(p)
    return p


raw = view.mesh_of


def as_in_the_game(part, material_for):
    """The game cuts the colours of corners at 1."""
    part.colors = [[tuple(min(1.0, c) for c in corner) for corner in row] for row in part.colors]
    return raw(part, material_for)


view.mesh_of = as_in_the_game


def light_up():
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.color, sun.angle = 7.5 * args.sun, (1.0, 0.64, 0.34), 0.012
    item = bpy.data.objects.new("Sun", sun)
    from mathutils import Vector
    yaw, pitch = math.radians(148), math.radians(-33)
    item.rotation_euler = Vector((math.cos(yaw) * math.cos(pitch), -math.sin(yaw) * math.cos(pitch), math.sin(pitch))).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(item)
    world = bpy.context.scene.world = bpy.data.worlds.new("World")
    world.use_nodes = True
    sky = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = (0.6, 0.72, 0.86, 1), 0.42


def render(out, width, height):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    devices = bpy.context.preferences.addons["cycles"].preferences
    devices.compute_device_type = "OPTIX"
    devices.get_devices()
    for device in devices.devices:
        device.use = device.type == "OPTIX"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.denoiser = "GPU", args.samples, True, "OPTIX"
    scene.cycles.max_bounces, scene.cycles.transparent_max_bounces, scene.cycles.sample_clamp_indirect = 3, 24, 4
    scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure = "AgX", "AgX - Medium High Contrast", args.exposure
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.filepath = str(Path(out).resolve())
    bpy.ops.render.render(write_still=True)


def camera():
    item = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    bpy.context.collection.objects.link(item)
    bpy.context.scene.camera = item
    item.data.sensor_fit, item.data.clip_end = "HORIZONTAL", 500
    return item


def sheet(material_for):
    pitch = math.radians(args.pitch)
    x, widest, tall, low = 0.0, 0.0, 0.0, 0.0
    for line in args.rows.split("/"):
        y, back, front, top, placed = 0.0, 0.0, 0.0, 0.0, []
        for call in line.split("|"):
            name, code = call.strip().split(":", 1)
            found = eval(code, {**vars(importlib.import_module(name)), "made": made})
            p = found[0] if isinstance(found, tuple) else found
            print(f"{code[:60]}: {p.triangles()} triangles, {', '.join(sorted(set(p.materials)))}")
            ys, xs, zs = [v[1] for v in p.verts], [v[0] for v in p.verts], [v[2] for v in p.verts]
            placed.append((p, y - min(ys)))
            y += max(ys) - min(ys) + args.gap
            back, front, top = max(back, max(xs)), min(front, min(xs)), max(top, max(z * math.cos(pitch) + a * math.sin(pitch) for z, a in zip(zs, xs)))
        x -= (top if x else 0) / math.sin(pitch) + 30 if x else 0
        for p, at in placed:
            view.put(view.mesh_of(p, material_for), f"{p.name}{len(bpy.data.objects)}", (x, at, 0))
        tall = max(tall, top)
        low, widest = x + front, max(widest, y - args.gap)
        x = low
    ground = Part("Ground")
    for i in range(50):
        for j in range(70):
            a, b = low - 600 + i * 100, -1200 + j * 100
            q = [(a, b, 0), (a + 100, b, 0), (a + 100, b + 100, 0), (a, b + 100, 0)]
            ground.face(q, [(v / 720, -u / 720) for u, v, _ in q], "clearing_earth", [(0.5,) * 3] * 4)
    view.put(view.mesh_of(ground, material_for), "Ground")
    wide, high = widest + 80, tall - low * math.sin(pitch) + 60
    eye = camera()
    eye.data.type, eye.data.ortho_scale = "ORTHO", wide * 0.01
    middle, away = (tall + low * math.sin(pitch)) / 2, 9000
    eye.location = ((-math.cos(pitch) * away + math.sin(pitch) * middle) * 0.01, -(widest / 2) * 0.01, (math.sin(pitch) * away + math.cos(pitch) * middle) * 0.01)
    eye.rotation_euler = (math.pi / 2 - pitch, 0, -math.pi / 2)
    render(args.out, round(wide * args.scale), round(high * args.scale))


def place(material_for):
    begin = time.time()
    module = build_layout.load(args.stage)
    for other in {"redford", "gallowsgate", "bloodaltar", "blackwood", args.stage.lower()}:
        own = getattr(build_layout.load(other), "MATERIALS", {})
        view.blackwood.MATERIALS["plain"].update(own.get("plain", {}))
        view.CUTOUTS.update({name: 0.4 for name in own.get("cutout", {})})
    for name in filter(None, args.skip.split(",")):
        setattr(module, name, lambda *_, **__: None)
    s = module.build()
    points = [tuple(float(c) for c in at.split(",")) for at in args.at.split("/")]
    view.crop(s, points, 1500, 5200, 3600)
    count = 0
    for part in s.parts:
        if part.name.startswith(args.part):
            view.put(view.mesh_of(part, material_for), part.name)
            count += part.triangles()
    meshes = {name: view.mesh_of(prop, material_for) for name, prop in s.props.items()}
    for thing in s.instances:
        if not thing["mesh"].startswith(args.part):
            continue
        rows = thing.get("many") or [*thing["at"], thing["yaw"], thing["scale"], 1.0]
        for k in range(0, len(rows), 6):
            view.put(meshes[thing["mesh"]], thing["mesh"], rows[k:k + 3], rows[k + 3], rows[k + 4])
            count += s.props[thing["mesh"]].triangles()
    print(f"in all {count} triangles near these points, {time.time() - begin:.0f} s")
    for l in s.lights:
        if l["tag"] != "sun" and not build_layout.is_false_moon(l):
            view.lamp("POINT", l["candelas"] * 3, l["color"], l["at"], shadow_soft_size=0.25)
    for f in s.fx:
        if f["kind"] == "flame":
            view.put(view.mesh_of(made(lambda p: p.add(view.kit_ground.kit.shapes.cone(f["size"] * 0.16, f["size"] * 0.8, 8), "lamp")), material_for), "Flame", f["at"])
    look, eye = getattr(module, "CAMERA"), camera()
    for i, (x, y) in enumerate(points):
        z = openwood.high(args.stage.lower(), x, y)
        view.put(view.mesh_of(made(lambda p: p.add(view.kit_ground.kit.shapes.cone(30, 170, 12), "cloth")), material_for), "You", (x, y, z))
        eye.data.angle = math.radians(look["fov"])
        pitch, arm = math.radians(look["pitch"]), look["arm"] * args.zoom * 0.01
        eye.location = ((x + look["ahead"]) * 0.01 - math.cos(pitch) * arm, -y * 0.01, 0.7 + z * 0.01 + math.sin(pitch) * arm)
        eye.rotation_euler = (math.pi / 2 - pitch, 0, -math.pi / 2)
        out = Path(args.out)
        render(out if len(points) == 1 else out.with_stem(f"{out.stem}{i + 1}"), args.width, args.width * 9 // 16)


rpg_blender.reset_scene()
bpy.context.scene.unit_settings.scale_length = 1.0
ready = {}
surface = lambda name: ready.get(name) or ready.setdefault(name, view.surface(name))
light_up()
(place if args.stage else sheet)(surface)
