"""Shows the models of grove_kit.py beside those they replace, as large as in the game at its nearest zoom, in warm light against cold shadow.

    quiet.ps1 grove_view.py --out Saved/Test/grove/trees.png --rows "kit_clearing:old_tree(1, 800, 56, 26)|grove_kit:tree(1, 800, 56)"

Rows are parted by /, models by |. Each is a call of a function of a kit. --scale is how many pixels one centimetre has.
Everything else of clearing_view.py works as well: grove_view.py --land --stage Blackwood --at 4020,8300 --out view.png
"""

import argparse
import importlib
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import bpy

import clearing_view as view
import rpg_blender
from kit import Part

view.blackwood.MATERIALS["plain"].setdefault("crystal", ((0.55, 0.02, 0.04), 0.12, 0.0, (1.0, 0.03, 0.05), 1.6))
view.CUTOUTS.update({"grove_leaf": 0.5, "grove_herb": 0.5})


def sheet():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--rows", required=True)
    parser.add_argument("--scale", type=float, default=2.0)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--gap", type=float, default=60)
    parser.add_argument("--dark", action="store_true", help="the cold shadow alone")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    rpg_blender.reset_scene()
    bpy.context.scene.unit_settings.scale_length = 1.0
    made, pitch = {}, math.radians(36)
    material_for = lambda name: made.get(name) or made.setdefault(name, view.surface(name))
    x, widest, tall = 0.0, 0.0, 0.0
    for line in args.rows.split("/"):
        y, back, front, top = 0.0, 0.0, 0.0, 0.0
        placed = []
        for call in line.split("|"):
            kit_name, code = call.strip().split(":", 1)
            found = eval(code, dict(vars(importlib.import_module(kit_name))))
            p = found[0] if isinstance(found, tuple) else found
            print(f"{p.name}: {p.triangles()} triangles")
            ys, xs, zs = [v[1] for v in p.verts], [v[0] for v in p.verts], [v[2] for v in p.verts]
            placed.append((p, y - min(ys)))
            y += max(ys) - min(ys) + args.gap
            back, front, top = max(back, max(xs)), min(front, min(xs)), max(top, max(z * math.cos(pitch) + a * math.sin(pitch) for z, a in zip(zs, xs)))
        x -= (top if x else 0) / math.sin(pitch) + 30 if x else 0
        for p, at in placed:
            view.put(view.mesh_of(p, material_for), p.name + str(len(bpy.data.objects)), (x, at, 0))
        tall = max(tall, top)
        low, widest = x + front, max(widest, y - args.gap)
        x = low
    ground = Part("Ground")
    c = (0.34, 0.34, 0.34)
    for i in range(40):
        for j in range(60):
            a, b = low - 600 + i * 100, -800 + j * 100
            q = [(a, b, 0), (a + 100, b, 0), (a + 100, b + 100, 0), (a, b + 100, 0)]
            ground.face(q, [(v / 720, -u / 720) for u, v, _ in q], "clearing_earth", [c] * 4)
    view.put(view.mesh_of(ground, material_for), "Ground")
    sun, moon = ((516, -661, 545), 9.0), ((-700, 1500, 1500), 0.5)
    from mathutils import Vector
    for (at, energy), colour, angle in zip(((sun) if not args.dark else (sun[0], 0.0), moon), ((1.0, 0.64, 0.34), (0.6, 0.78, 1.0)), (0.03, 0.2)):
        data = bpy.data.lights.new("L", "SUN")
        data.energy, data.color, data.angle = energy, colour, angle
        item = bpy.data.objects.new("L", data)
        item.rotation_euler = (-Vector((at[0], -at[1], at[2]))).to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(item)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    sky = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = (0.6, 0.78, 1.0, 1), 0.6
    wide, high = widest + 80, tall - low * math.sin(pitch) + 60
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.type, camera.data.clip_end, camera.data.sensor_fit, camera.data.ortho_scale = "ORTHO", 500, "HORIZONTAL", wide * 0.01
    middle = (tall + low * math.sin(pitch)) / 2
    away = 9000
    camera.location = ((-math.cos(pitch) * away + math.sin(pitch) * middle) * 0.01, -(widest / 2) * 0.01, (math.sin(pitch) * away + math.cos(pitch) * middle) * 0.01)
    camera.rotation_euler = (math.pi / 2 - pitch, 0, -math.pi / 2)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = "CYCLES"
    devices = bpy.context.preferences.addons["cycles"].preferences
    devices.compute_device_type = "OPTIX"
    devices.get_devices()
    for device in devices.devices:
        device.use = device.type == "OPTIX"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.denoiser = "GPU", args.samples, True, "OPTIX"
    scene.cycles.max_bounces = 4
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    scene.render.resolution_x, scene.render.resolution_y = round(wide * args.scale), round(high * args.scale)
    scene.render.filepath = str(Path(args.out).resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "--land" in sys.argv:
        sys.argv.remove("--land")
        if "--alone" in sys.argv:
            # Only the clearing and the grove: a quarter of the time
            sys.argv.remove("--alone")
            import random

            import blackwood
            import grove
            import openwood
            from courtyard import Stage

            def build():
                random.seed(77)
                s = Stage()
                blackwood.passage(s, type("Free", (), {"taken": [], "rng": random.Random(5), "free": lambda *_: True})())
                s.clearing = view.clearing.compose(s, type("Free", (), {"taken": []})())
                view.clearing.lay(s, blackwood.ground)
                grove.build(s, blackwood.ground)
                openwood.lift(s, "blackwood")
                return s

            blackwood.build = build
        view.main()
    else:
        sheet()
