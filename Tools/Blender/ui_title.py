"""Takes the pictures of the title screen from the models of the game, in layers that the game moves against each other.

    powershell -File Tools/Blender/quiet.ps1 ui_title.py <layer> [<layer> ...] [--draft]

Writes Tools/UI/forged/title/<layer>.webp with a clear background (drafts into Tools/UI/out). Tools/UI/make_title.py adds the sky, the letters and
the frame, and cuts all of it for the game. Uses the processor only. Everything is placed in units of the interface: x from the left, y down.
"""

import argparse
import math
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
UI = HERE.parent / "UI"
STAGES = Path("D:/Games/Gravemage/Tools/Blender/out")

import bpy
import mathutils


def figure(name, action="Idle", frame=0.0):
    """A character of the game in a pose, in cm, its feet at the origin, looking along +X."""
    import animations
    import build_characters
    import characters
    import rpg_blender
    from render_preview import painted
    model, rig = characters.build(name)
    armature = rpg_blender.make_armature(model)
    mesh = build_characters.make_mesh(model, name)
    mesh.data.materials[0] = painted(name, HERE / "baked", name)
    rpg_blender.bind(mesh, armature, model)
    sample, height = animations.sample(model, rig, action, frame), model.bounds()[1][2]
    for bone in armature.pose.bones:
        rotation, offset, scale = sample.get(bone.name, (animations.NO_ROTATION, animations.NO_OFFSET, animations.NO_SCALE))
        rest = bone.bone.matrix_local.to_3x3()
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = (rest.inverted() @ mathutils.Euler([math.radians(a) for a in rotation], "XYZ").to_matrix() @ rest).to_quaternion()
        bone.location = rest.inverted() @ (mathutils.Vector(offset) * height)
    return armature, height


K = 10  # Blender's lengths in one unit of the interface
TREE = ("Blackwood", "HangingTree1")
STONE = {}


def matter(kind):
    """Dark things against the moon need little more than a surface that catches its rim."""
    if kind not in STONE:
        colour, rough = {"wood": ((0.030, 0.022, 0.024), 0.62), "stone": ((0.060, 0.056, 0.070), 0.70), "leaf": ((0.012, 0.022, 0.024), 0.8), "red": ((0.10, 0.012, 0.014), 0.7),
                         "bone": ((0.30, 0.24, 0.18), 0.5), "ground": ((0.007, 0.006, 0.009), 0.95), "cloth": ((0.12, 0.014, 0.018), 0.8), "window": ((0.4, 0.2, 0.1), 0.5), "wax": ((0.50, 0.40, 0.27), 0.4)}[kind]
        look = bpy.data.materials.new(kind)
        look.use_nodes = True
        nodes, links = look.node_tree.nodes, look.node_tree.links
        shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        grain, ramp, place, bump = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeValToRGB"), nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeBump")
        grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 0.09, 8
        links.new(place.outputs["Position"], grain.inputs["Vector"])
        links.new(grain.outputs["Fac"], ramp.inputs["Fac"])
        ramp.color_ramp.elements[0].color = (*[c * 0.35 for c in colour], 1)
        ramp.color_ramp.elements[1].color = (*[min(1, c * 1.9) for c in colour], 1)
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.32, 0.70
        links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.6, 3.0
        links.new(grain.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], shader.inputs["Normal"])
        shader.inputs["Roughness"].default_value = rough
        if kind == "window":
            shader.inputs["Emission Color"].default_value, shader.inputs["Emission Strength"].default_value = (1.0, 0.42, 0.12, 1), 2.2
        STONE[kind] = look
    return STONE[kind]


def prop(stage, names, kind, x, y, foot, high, yaw=0.0):
    """Models of a stage as one thing, as they stand to each other there, all of it in one matter: high units tall, its middle over x, its foot at foot."""
    before = set(bpy.data.objects)
    for name in names.split():
        bpy.ops.import_scene.fbx(filepath=str(STAGES / stage / f"SM_{stage}_{name}.fbx"))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ mathutils.Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    low, top = [min(c[i] for c in corners) for i in range(3)], [max(c[i] for c in corners) for i in range(3)]
    scale = high * K / (top[2] - low[2])
    place = mathutils.Matrix.Translation((x * K, y * K, foot * K)) @ mathutils.Matrix.Rotation(math.radians(yaw), 4, "Z") @ mathutils.Matrix.Scale(scale, 4) @ mathutils.Matrix.Translation(
        (-(low[0] + top[0]) / 2, -(low[1] + top[1]) / 2, -low[2]))
    for item in new:
        if item.type == "MESH":
            item.data.materials.clear()
            item.data.materials.append(matter(kind))
        if item.parent is None:
            item.matrix_world = place @ item.matrix_world


def land(points, deep, seed, rough=2.0, kind="ground"):
    """Ground whose edge runs through the points (x, height), falling away to the front."""
    import numpy
    rng = numpy.random.default_rng(seed)
    across, rows = numpy.linspace(-40, 1000, 520), 40
    edge = numpy.interp(across, [p[0] for p in points], [p[1] for p in points])
    bumps = sum(numpy.interp(across, numpy.linspace(-40, 1000, n), rng.normal(0, rough * 40 / n, n)) for n in (30, 70, 160, 400))
    verts, faces = [], []
    for row in range(rows):
        share = row / (rows - 1)
        fall = edge + bumps * (1 - share * 0.5) - share ** 1.3 * 70 + rng.normal(0, rough * 0.25, across.size)
        verts += [(a * K, -share * deep * K, h * K) for a, h in zip(across, fall)]
    for row in range(rows - 1):
        for i in range(across.size - 1):
            q = row * across.size + i
            faces.append((q, q + across.size, q + across.size + 1, q + 1))
    mesh = bpy.data.meshes.new("Land")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(matter(kind))
    item = bpy.data.objects.new("Land", mesh)
    bpy.context.collection.objects.link(item)
    return lambda x: float(numpy.interp(x, across, edge + bumps))


def sun(name, angles, energy, colour, soft=0.1):
    lamp = bpy.data.lights.new(name, "SUN")
    lamp.energy, lamp.color, lamp.angle = energy, colour, soft
    item = bpy.data.objects.new(name, lamp)
    item.rotation_euler = [math.radians(a) for a in angles]
    bpy.context.collection.objects.link(item)


def lamp(x, y, z, watt, colour, soft=6.0):
    light = bpy.data.lights.new("Flame", "POINT")
    light.energy, light.color, light.shadow_soft_size = watt, colour, soft
    item = bpy.data.objects.new("Flame", light)
    item.location = (x, y, z)
    bpy.context.collection.objects.link(item)


def shoot(name, wide, high, pixels, draft, samples=40, world=(0.020, 0.018, 0.040)):
    """A straight view along +Y of wide by high cm, its lower left corner at x 0, z 0."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", samples // (2 if draft else 1), True
    scene.cycles.max_bounces = 3
    scene.render.threads_mode, scene.render.threads = "FIXED", 6
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (*world, 1)
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.type, camera.data.ortho_scale, camera.data.clip_end = "ORTHO", max(wide, high), 100000
    camera.rotation_euler = (math.radians(90), 0, 0)
    camera.location = (wide / 2, -6000, high / 2)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    k = pixels / wide * (0.3 if draft else 1)
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = round(wide * k), round(high * k), 100
    settings = scene.render.image_settings
    settings.file_format, settings.color_mode, settings.quality = "WEBP", "RGBA", 95
    folder = UI / "out" if draft else UI / "forged" / "title"
    folder.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(folder / f"title_{name}.webp" if draft else folder / f"{name}.webp")
    bpy.ops.render.render(write_still=True)


RED, COLD, CANDLE = (1.0, 0.20, 0.10), (0.42, 0.52, 1.0), (1.0, 0.55, 0.22)


def moonlight(back=5.0, cold=0.55):
    # The moon hangs behind everything, and something cold is left of the day
    sun("Moon", (-68, 0, 14), back, RED, 0.08)
    sun("MoonLeft", (-76, 0, -38), back * 0.5, (1.0, 0.34, 0.20), 0.1)
    sun("Sky", (35, 0, -30), cold, COLD, 0.6)


def seraphine(draft):
    """The lady of the castle, as large as the night. 640 by 500 units."""
    armature, height = figure("BloodWeaver", "Cast", 0.42)
    armature.rotation_euler[2] += math.radians(-90 + 8)
    size = height * 0.80
    armature.location = (size * 0.64, 0, -height * 0.235)
    sun("Key", (48, 0, -52), 1.7, (1.0, 0.66, 0.48), 0.05)
    sun("Fill", (62, 0, 48), 0.50, COLD, 0.5)
    sun("Moon", (-62, 0, 24), 9.0, RED, 0.08), sun("MoonRight", (-66, 0, -46), 7.0, (1.0, 0.30, 0.14), 0.08), sun("MoonAbove", (-28, 0, 0), 4.0, (1.0, 0.36, 0.20), 0.1)
    shoot("seraphine", size * 1.28, size, 1920, draft, 56)


def block(verts, faces, kind):
    mesh = bpy.data.meshes.new("Block")
    mesh.from_pydata([(x * K, y * K, z * K) for x, y, z in verts], [], faces)
    mesh.materials.append(matter(kind))
    item = bpy.data.objects.new("Block", mesh)
    bpy.context.collection.objects.link(item)


def cube(x0, x1, y0, y1, z0, z1, kind="stone"):
    block([(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], kind)


def tower(x, y, foot, wide, high, roof, sides=8):
    """A tower of the castle far away: a shaft, a crown with teeth, a pointed roof with a spike, windows with a light."""
    def ring(r, z):
        return [(x + r * math.cos((i + 0.5) * math.tau / sides), y + r * math.sin((i + 0.5) * math.tau / sides), z) for i in range(sides)]
    r, top = wide / 2, foot + high
    heights = [(r * 1.12, foot), (r, foot + high * 0.25), (r * 0.94, top - r * 0.9), (r * 1.22, top - r * 0.3), (r * 1.22, top + r * 0.12)]
    if roof:
        heights += [(r * 1.34, top + r * 0.10), (r * 0.62, top + roof * 0.42), (r * 0.20, top + roof * 0.84), (r * 0.05, top + roof)]
    verts = [p for rr, z in heights for p in ring(rr, z)]
    faces = [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i) for k in range(len(heights) - 1) for i in range(sides)]
    faces.append(tuple(range((len(heights) - 1) * sides, len(heights) * sides)))
    block(verts, faces, "stone")
    if roof:
        cube(x - 0.3, x + 0.3, y - 0.3, y + 0.3, top + roof * 0.95, top + roof * 1.22)
        cube(x - 1.3, x + 1.3, y - 0.3, y + 0.3, top + roof * 1.08, top + roof * 1.11)
    else:
        for i in range(5):
            cube(x - r * 1.2 + i * r * 0.55, x - r * 1.2 + i * r * 0.55 + r * 0.3, y - r * 1.2, y - r * 0.9, top, top + r * 0.30)
    rng = random.Random(int(x))
    for _ in range(max(2, int(high / 16))):
        wx, wz = x + rng.uniform(-0.45, 0.45) * r, foot + high * rng.uniform(0.42, 0.90)
        cube(wx - 0.55, wx + 0.55, y - r * 1.06, y - r * 0.5, wz, wz + 3.4, "window")


def wall(x0, x1, y, foot, high):
    cube(x0, x1, y, y + 6, foot, foot + high)
    for i in range(int((x1 - x0) / 4)):
        cube(x0 + i * 4, x0 + i * 4 + 2.3, y, y + 1.5, foot + high, foot + high + 2.8)


def castle(draft):
    """Far away: the castle between its trees, 960 by 260 units."""
    ground = land([(-40, 50), (150, 58), (300, 52), (430, 76), (520, 100), (760, 104), (860, 80), (1000, 60)], 120, 3, 1.2)
    for x, y, wide, high, roof in ((455, 0, 13, 40, 22), (492, 8, 18, 54, 34), (528, 4, 12, 78, 40), (560, 14, 24, 70, 46), (586, 6, 11, 108, 46), (612, 18, 20, 96, 64), (640, 22, 30, 84, 0), (668, 18, 20, 112, 70),
                                   (696, 6, 11, 92, 44), (722, 14, 24, 74, 48), (754, 4, 12, 86, 40), (790, 8, 18, 50, 34), (826, 0, 13, 36, 24)):
        tower(x, y, ground(x) - 12, wide, high + 12, roof)
    for x0, x1, high in ((455, 528, 26), (528, 612, 44), (612, 668, 66), (668, 754, 42), (754, 826, 24)):
        wall(x0, x1, 2, ground((x0 + x1) / 2) - 16, high + 16)
    for i, (x, high) in enumerate(((40, 58), (200, 44), (270, 50), (350, 40), (410, 50), (840, 54), (890, 66), (940, 50))):
        prop("GallowsGate", ("BareTree3", "BurntTree1", "BurntTree2", "BareTree4")[i % 4], "wood", x, -4, ground(x) - 3, high, i * 67)
    for x, high, name in ((312, 36, "GallowsTriple1"), (865, 40, "GallowsTriple2"), (160, 30, "GallowsLine1")):
        prop("GallowsGate", name, "wood", x, -10, ground(x) - 3, high, 80)
    moonlight(6.0, 0.35)
    shoot("castle", 960 * K, 260 * K, 1920, draft)


def near(draft):
    """The ridge the mage stands on, with the hanging tree, 960 by 440 units."""
    ground = land([(-40, 92), (120, 84), (300, 62), (400, 74), (470, 78), (560, 56), (760, 64), (880, 96), (1000, 110)], 160, 8, 1.6)
    prop(*TREE, "wood", 898, 4, ground(898) - 10, 330, 20)
    for stage, name, x, high, yaw in (("GallowsGate", "Impaled2", 130, 62, 30), ("Blackwood", "Fence1", 70, 22, 8), ("Blackwood", "FenceOld2", 205, 20, -8), ("GallowsGate", "Impaled1", 290, 54, 80), ("GallowsGate", "LanternPost1", 560, 62, 30),
                                       ("Blackwood", "FenceOld1", 620, 20, 5), ("GallowsGate", "Impaled3", 690, 56, 140), ("BloodAltar", "SkullHeap1", 500, 13, 0), ("BloodAltar", "CandleFloor1", 380, 12, 0), ("BloodAltar", "Mourner1", 770, 40, 200)):
        prop(stage, name, "wood", x, -8, ground(x) - 3, high, yaw)
    armature, height = figure("Mage", "Idle", 0.3)
    armature.rotation_euler[2] += math.radians(90 - 14)
    armature.scale = [v * 118 * K / height for v in armature.scale]
    armature.location = (430 * K, 0, (ground(430) - 3) * K)
    moonlight(7.0, 0.30)
    lamp(470 * K, 14 * K, 180 * K, 7e6, (0.9, 0.16, 0.45), 20)
    for x in (70, 240, 600, 780):
        lamp(x * K, -24 * K, 84 * K, 0.35e6, CANDLE, 15)
    shoot("near", 960 * K, 440 * K, 2048, draft)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("layers", nargs="+")
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    import rpg_blender
    for name in args.layers:
        begun = time.time()
        rpg_blender.reset_scene()
        STONE.clear()
        globals()[name](args.draft)
        print(f"File title {name}: {time.time() - begun:.0f} s")


main()
