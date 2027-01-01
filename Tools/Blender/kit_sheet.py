"""Renders props of the kits side by side as the game shows them: moonlight, a lamp, its camera and its size.

    blender --background --python Tools/Blender/kit_sheet.py -- --out new.png [--kits DIR] "kit.pine(11, 640)" + "forest.boulder(1, 78)"

--kits takes the kits from another folder, such as an older state of this one, for a comparison. A + starts a new row in
front. Writes the picture at 1.5 times the size of the game, and prints triangles and the time each prop took.
"""

import argparse
import math
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("props", nargs="+")
parser.add_argument("--out", required=True)
parser.add_argument("--kits", default=str(HERE))
parser.add_argument("--wide", type=float, default=1550, help="how long a row is")
parser.add_argument("--deep", type=float, default=340, help="how far apart the rows are")
parser.add_argument("--yaw", type=float, default=0)
parser.add_argument("--tall", type=float, default=300, help="height that is in the middle of the picture")
parser.add_argument("--arm", type=float, default=2050)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
sys.path.insert(0, str(Path(args.kits).resolve()))
sys.dont_write_bytecode = True

import bpy

# build_stage.py runs when it is imported, so everything but its last line is taken. Its materials and lights are the game's.
stage = {"__file__": str(HERE / "build_stage.py"), "__name__": "stage"}
exec(compile((HERE / "build_stage.py").read_text(encoding="utf-8").rsplit("\nmain()", 1)[0].replace("sys.path.insert(0, str(HERE))", ""), "build_stage.py", "exec"), stage)
import blackwood
import kit
import kit_forest as forest
import kit_river as river
import kit_altar as altar
import kit_siege as siege
import kit_wilds as wilds

stage["use_materials"](blackwood)
stage["CUTOUTS"].update(("pine_bough", "reeds", "fish_net", "web"))


def leafy(material):
    """Leaves are lit as in M_Plant: from both sides, and partly as if they faced the sky."""
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    face, blend, up = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeMix"), nodes.new("ShaderNodeVectorMath")
    blend.data_type = "VECTOR"
    blend.inputs["Factor"].default_value = 0.35
    links.new(face.outputs["Normal"], blend.inputs[4])
    blend.inputs[5].default_value = (-0.25, 0, 0.97)
    up.operation = "NORMALIZE"
    links.new(blend.outputs[1], up.inputs[0])
    links.new(up.outputs[0], shader.inputs["Normal"])
    shader.inputs["Specular IOR Level"].default_value = 0.3


made = {}


def material_for(name):
    if name not in made:
        made[name] = stage["preview_material"](name)
        # The game does not draw the backs of solid surfaces, so a face that is turned the wrong way has to show here
        made[name].use_backface_culling = name not in stage["CUTOUTS"]
        if name in ("leaf_spray", "pine_bough"):
            leafy(made[name])
    return made[name]


def main():
    stage["rpg_blender"].reset_scene()
    metre, rows = 0.01, [[]]
    for text in args.props:
        rows.append([]) if text == "+" else rows[-1].append(text)
    light = stage["add_light"]
    for j, row in enumerate(rows):
        x, gap = -j * args.deep, args.wide / len(row)
        for i, text in enumerate(row):
            start = time.time()
            random.seed(1)
            part = eval(text)
            took = time.time() - start
            low, high = ([f(v[k] for v in part.verts) for k in range(3)] for f in (min, max))
            print(f"PROP {text}: {part.triangles()} triangles, {took:.2f} s, from {[round(c) for c in low]} to {[round(c) for c in high]}")
            item = stage["make_mesh"](part, part.name, material_for, metre)
            item.location = (x * metre, -(i - (len(row) - 1) / 2) * gap * metre, 0)
            item.rotation_euler = (0, 0, -math.radians(args.yaw))
            if i % 2 and not j:
                light("POINT", f"Lamp{i}", 420, (1.0, 0.6, 0.26), (x * metre - 2.6, -(i - len(row) / 2) * gap * metre, 2.2)).shadow_soft_size = 0.15
    ground = kit.Part("Ground")
    ground.add(kit.grid(4000, 4000, 400), "forest_floor", shift=(0, 0), tint=(0.3, 0.3, 0.3))
    stage["make_mesh"](ground, "Ground", material_for, metre)
    light("SUN", "Moon", 1.5, (0.5, 0.64, 1.0), rotation=(-38, 22, 60)).angle = 0.05
    light("SUN", "Sky", 0.5, (0.5, 0.6, 1.0), rotation=(10, -50, 0)).angle = 1.0
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    sky = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = (0.05, 0.08, 0.17, 1), 1.6
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.sensor_fit, camera.data.angle, camera.data.clip_end = "HORIZONTAL", math.radians(48), 500
    pitch, arm = math.radians(33), args.arm * metre
    camera.location = (-math.cos(pitch) * arm, 0, args.tall * metre + math.sin(pitch) * arm)
    camera.rotation_euler = (math.pi / 2 - pitch, 0, -math.pi / 2)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines else "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 8
    scene.view_settings.exposure = 1.1
    scene.render.resolution_x, scene.render.resolution_y = 2880, 1620
    scene.render.filepath = str(Path(args.out).resolve())
    bpy.ops.render.render(write_still=True)


main()
