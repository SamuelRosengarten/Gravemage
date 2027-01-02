"""Paints heads for the map, the bar of a boss and the choice of a class, from the models of the game.

    powershell -File Tools/Blender/quiet.ps1 ui_portraits.py [<Id> ...] [--size 384]

Writes Tools/UI/forged/altar/face_<Id>.webp, square, with a clear background. Uses the processor only. HEADS says how each is framed.
"""

import argparse
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
OUT = HERE.parent / "UI" / "forged" / "altar"
# How far the head is turned, how much of the body is seen (in parts of its height), how high its middle is, and how far to the side
HEADS = {"HollowGrandfather": (28, 0.30, 0.47, 0.10), "Broodmother": (28, 0.27, 0.835, 0.152), "Gatekeeper": (24, 0.25, 0.715, 0.03), "IronRevenant": (-24, 0.27, 0.715, -0.078), "BloodWeaver": (22, 0.23, 0.775, 0.034),
         "Mage": (26, 0.27, 0.785, 0.005), "Warrior": (-22, 0.26, 0.845, -0.007), "Guardian": (24, 0.27, 0.80, 0.02), "Assassin": (-24, 0.24, 0.755, -0.165), "Ranger": (24, 0.32, 0.815, 0.05), "Alchemist": (-24, 0.36, 0.83, -0.01)}


def main():
    import bpy
    from mathutils import Euler, Vector

    import animations
    import build_characters
    import characters
    import rpg_blender
    from render_preview import light, painted

    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*")
    parser.add_argument("--size", type=int, default=384)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    for name in args.names or HEADS:
        begun = time.time()
        rpg_blender.reset_scene()
        turn, part, middle, aside = HEADS[name]
        model, rig = characters.build(name)
        armature = rpg_blender.make_armature(model)
        mesh = build_characters.make_mesh(model, name)
        mesh.data.materials[0] = painted(name, HERE / "baked", name)
        rpg_blender.bind(mesh, armature, model)
        sample, height = animations.sample(model, rig, "Idle", 0), model.bounds()[1][2]
        for bone in armature.pose.bones:
            rotation, offset, scale = sample.get(bone.name, (animations.NO_ROTATION, animations.NO_OFFSET, animations.NO_SCALE))
            rest = bone.bone.matrix_local.to_3x3()
            bone.rotation_mode = "QUATERNION"
            bone.rotation_quaternion = (rest.inverted() @ Euler([math.radians(a) for a in rotation], "XYZ").to_matrix() @ rest).to_quaternion()
            bone.location = rest.inverted() @ (Vector(offset) * height)
        armature.rotation_euler[2] += math.radians(turn - 90)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", 40, True
        scene.render.threads_mode, scene.render.threads = "FIXED", 6
        scene.render.film_transparent = True
        scene.view_settings.view_transform = "Standard"
        # One candle from below, the moon from behind
        light("Key", "SUN", 4.6, (1.0, 0.80, 0.56), (58, 0, -44), 0.05)
        light("Moon", "SUN", 3.4, (0.46, 0.60, 1.0), (62, 0, 148), 0.15)
        light("Front", "SUN", 0.7, (0.85, 0.6, 0.7), (78, 0, 20), 0.5)
        scene.world = bpy.data.worlds.new("World")
        scene.world.use_nodes = True
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.035, 0.03, 0.05, 1)
        camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
        camera.data.type, camera.data.ortho_scale, camera.data.clip_end = "ORTHO", height * part, 100000
        camera.rotation_euler = (math.radians(86), 0, 0)
        camera.location = (aside * height, -5000 * math.cos(math.radians(4)), height * middle + 5000 * math.sin(math.radians(4)))
        bpy.context.collection.objects.link(camera)
        scene.camera = camera
        scene.render.resolution_x = scene.render.resolution_y = args.size
        scene.render.resolution_percentage = 100
        settings = scene.render.image_settings
        settings.file_format, settings.color_mode, settings.quality = "WEBP", "RGBA", 95
        OUT.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(OUT / f"face_{name}.webp")
        bpy.ops.render.render(write_still=True)
        print(f"File face_{name}: {time.time() - begun:.0f} s")


main()
