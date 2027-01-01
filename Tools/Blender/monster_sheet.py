"""Sheets for judging a monster: old beside new, enlarged and at the size of the game, beside a hero, and a strip of its clips.

    blender --background --python Tools/Blender/monster_sheet.py -- <Id> [--old] [--clips Attack,Death] [--look]
    python Tools/Blender/monster_sheet.py <Id> <picture.jpg>

Blender draws into Tools/Blender/out/sheets, from Tools/Blender/baked or, with --old, from out/old, where the former bake was put aside.
--look draws only the enlarged views, --front the clips from in front, into a picture of their own. The second line puts the pictures together, with plain Python.
"""

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

SHEETS, OLD = HERE / "out" / "sheets", HERE / "out" / "old"
HERO = "Warrior"
# A man of 137 cm is 110 pixels tall on the screen
GAME = 0.80
# The frames that show what a clip does
FRAMES = {"Idle": (0, 30), "Walk": (0, 5, 10, 15), "Attack": (4, 8, 9, 11, 13), "Attack2": (4, 8, 9, 11, 13), "Cast": (5, 10, 12, 14), "Hit": (2, 5), "Death": (4, 8, 13, 17, 28), "Sleep": (0,), "Wake": (12, 24, 31, 39, 48, 54, 62), "Tear": (10, 24, 36, 48)}
# Lengths for which these were chosen. Longer clips show the same moments
USUAL = {"Idle": 60, "Walk": 20, "Attack": 18, "Attack2": 18, "Cast": 20, "Hit": 10, "Death": 28, "Sleep": 90, "Wake": 72, "Tear": 60}


def draw(name, old, clips, look, yaw=65, kind="clips"):
    import bpy
    import numpy as np
    from mathutils import Euler, Matrix, Vector

    import animations
    import build_characters
    import characters
    import rpg_blender
    import sculpted
    from render_preview import finish, light, painted

    rpg_blender.reset_scene()
    SHEETS.mkdir(parents=True, exist_ok=True)
    made = {}

    def doll(who, folder):
        if (who, folder) not in made:
            sculpted.BAKED = folder
            model, rig = characters.build(who)
            sculpted.BAKED = HERE / "baked"
            armature = rpg_blender.make_armature(model)
            mesh = build_characters.make_mesh(model, who)
            mesh.data.materials[0] = painted(f"{who} {folder.name}", folder, who)
            rpg_blender.bind(mesh, armature, model)
            shelf = bpy.data.collections.new(f"{who} {folder.name}")
            bpy.context.scene.collection.children.link(shelf)
            for item in (mesh, armature):
                for home in list(item.users_collection):
                    home.objects.unlink(item)
                shelf.objects.link(item)
                item.hide_render = True
            made[who, folder] = model, rig, armature, mesh
        return made[who, folder]

    def posed(who, folder, action, frame):
        model, rig, armature, mesh = doll(who, folder)
        frames = animations.actions(rig)[action][0]
        sample, height = animations.sample(model, rig, action, frame / frames), model.bounds()[1][2]
        for bone in armature.pose.bones:
            rotation, offset, scale = sample.get(bone.name, (animations.NO_ROTATION, animations.NO_OFFSET, animations.NO_SCALE))
            rest = bone.bone.matrix_local.to_3x3()
            bone.rotation_mode = "QUATERNION"
            bone.rotation_quaternion = (rest.inverted() @ Euler([math.radians(a) for a in rotation], "XYZ").to_matrix() @ rest).to_quaternion()
            bone.location = rest.inverted() @ (Vector(offset) * height)
            x, y, z = (abs(c) for c in rest.inverted() @ Vector(scale))
            bone.scale = (x, y, z)
        bpy.context.view_layer.update()
        return bpy.data.meshes.new_from_object(mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()))

    def picture(path, rows, wide, high, scale, pitch, lift):
        """rows of (mesh, yaw). 0 faces the camera."""
        kept = {item for *_, armature, mesh in made.values() for item in (armature, mesh)}
        for item in list(bpy.data.objects):
            if item not in kept:
                bpy.data.objects.remove(item)
        tilt, width, tall = math.radians(pitch), wide * max(map(len, rows)), high * len(rows)
        for i, row in enumerate(rows):
            for j, (data, yaw) in enumerate(row):
                item = bpy.data.objects.new("Shown", data)
                up = ((len(rows) - 1) / 2 - i) * high
                item.matrix_world = Matrix.Translation(((j - (len(row) - 1) / 2) * wide, up * math.sin(tilt), up * math.cos(tilt))) @ Matrix.Rotation(math.radians(yaw - 90), 4, "Z")
                bpy.context.collection.objects.link(item)
        # A low evening sun from one side, cold sky from the other, and a little from the front, as in the wood
        light("Sun", "SUN", 4.2, (1.0, 0.80, 0.58), (52, 0, -48), 0.03)
        light("Sky", "SUN", 1.7, (0.50, 0.66, 1.0), (50, 0, 130), 0.3)
        light("Front", "SUN", 0.8, (0.72, 0.78, 1.0), (40, 0, 15), 0.3)
        scene = bpy.context.scene
        scene.world = scene.world or bpy.data.worlds.new("World")
        scene.world.use_nodes = True
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.045, 0.05, 0.065, 1)
        camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
        camera.data.type, camera.data.ortho_scale, camera.data.clip_end = "ORTHO", max(width, tall), 100000
        camera.rotation_euler = (math.radians(90) - tilt, 0, 0)
        camera.location = (0, -5000 * math.cos(tilt), lift + 5000 * math.sin(tilt))
        bpy.context.collection.objects.link(camera)
        scene.camera = camera
        scene.render.resolution_x, scene.render.resolution_y = round(width * scale), round(tall * scale)
        scene.view_settings.view_transform = "Standard"
        scene.eevee.taa_render_samples = 12
        finish(path)

    folder, tag = (OLD, "old") if old else (HERE / "baked", "new")
    model, rig, *_ = doll(name, folder)
    low, top = model.bounds()
    long = max(top[0] - low[0], top[1] - low[1])
    size = max(top[2], 0.8 * long)
    still = posed(name, folder, "Idle", 0)
    print(f"{name} {tag}: {model.triangles()} triangles, {[round(c) for c in low]} to {[round(c) for c in top]} cm, {len(model.bones)} bones")
    picture(SHEETS / f"{name}-{tag}-large.png", [[(still, yaw) for yaw in (0, 40, 90, 205)]], max(size, long) * 1.04, top[2] * 1.06 + 0.34 * long, 560 / (max(size, long) * 1.04), 20, top[2] * 0.47)
    if look:
        return
    hero = posed(HERO, HERE / "baked", "Idle", 0)
    picture(SHEETS / f"{name}-{tag}-game.png", [[(hero, 30), (still, 20), (still, 75), (still, 160), (still, -60)]], max(150, long * 1.1), max(190, top[2] * 1.02 + 0.3 * long), GAME, 33, max(55, top[2] * 0.42))
    chosen = [a for a in (clips or FRAMES) if a in animations.actions(rig)]
    strips = [[(posed(name, folder, action, round(f * animations.actions(rig)[action][0] / USUAL[action])), yaw) for f in FRAMES[action]] for action in chosen]
    shown = [cell for strip in strips for cell in strip]
    picture(SHEETS / f"{name}-{tag}-{kind}.png", [shown[i:i + 8] for i in range(0, len(shown), 8)], size * 1.5, size * 1.45, (420 if top[2] > 250 else 260) / (size * 1.45), 22, top[2] * 0.45)


def join(name, path):
    from PIL import Image

    def load(tag, kind):
        file = SHEETS / f"{name}-{tag}-{kind}.png"
        return Image.open(file).convert("RGB") if file.is_file() else None

    rows = [load("old", "large"), load("new", "large")]
    for tag in ("old", "new"):
        game = load(tag, "game")
        if game:
            rows.append(game)
    if rows[-1]:
        rows.append(rows[-1].resize((rows[-1].width * 2, rows[-1].height * 2), Image.Resampling.NEAREST))
    rows += [load("new", "clips")]
    rows = [r for r in rows if r]
    rows = [r.resize((2400, r.height * 2400 // r.width), Image.Resampling.LANCZOS) if r.width > 2400 else r for r in rows]
    sheet = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows)), (52, 56, 64))
    y = 0
    for row in rows:
        sheet.paste(row, (0, y))
        y += row.height
    sheet.save(path, quality=88)
    print(path, sheet.size)


if __name__ == "__main__":
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        clips = args[args.index("--clips") + 1].split(",") if "--clips" in args else None
        for name in args[0].split(","):
            if "--front" in args:
                draw(name, False, clips, False, 15, "front")
            else:
                draw(name, "--old" in args, clips, "--look" in args)
    else:
        join(sys.argv[1], sys.argv[2])
