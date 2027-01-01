"""Contact sheets of what armoury.py made, as large as in the game and enlarged.

    blender --background --python Tools/Blender/armoury_sheet.py -- --weapons sheet.png [--only Greatswords]
    blender --background --python Tools/Blender/armoury_sheet.py -- --gore sheet.png

Weapons hang on the hands of the sculpted players the way URPGVisualComponent::AttachToHand hangs them. Needs the stones of Tools/Textures/out.
"""

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import bpy
import numpy as np
from mathutils import Matrix, Vector

import armoury
import build_characters
import characters
import rpg_blender
from render_preview import TEXTURES, finish, light, painted

PITCH = 35.0
HEROES = {"Greatswords": "Warrior", "Shields": "Guardian", "Daggers": "Assassin"}


def hero(name, action, frame):
    """The posed body without its own weapon, and where its hands carry things."""
    model, rig = characters.build(name)
    mesh = build_characters.make_mesh(model, name)
    mesh.data.materials[0] = painted(name, build_characters.BAKED, name)
    armature = rpg_blender.make_armature(model)
    rpg_blender.bind(mesh, armature, model)
    rpg_blender.key_action(armature, model, rig, action)
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    hands = []
    for bone in ("weapon", "palm_l"):
        at = Vector(next(h for n, h, _ in model.bones if n == bone))
        hands.append(armature.pose.bones[bone].matrix @ armature.data.bones[bone].matrix_local.inverted() @ Matrix.Translation(at))
    shape = bpy.data.meshes.new_from_object(mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for old in (mesh, armature):
        bpy.data.objects.remove(old)
    return shape, hands


def put(data, matrix):
    item = bpy.data.objects.new(data.name, data)
    item.matrix_world = matrix
    bpy.context.collection.objects.link(item)
    return item


def stage(width, deep, scale, path, exposure):
    """Stones, the lights of a courtyard at night, and a camera without perspective, scale pixels for a centimetre."""
    bpy.ops.mesh.primitive_plane_add(size=9000)
    bpy.context.object.data.materials.append(painted("Floor", TEXTURES, "floor_flagstone", 620))
    for x in np.arange(-width / 2 + 120, width / 2, 420):
        for name, at, energy, color, size in (("Fire", (x - 40, deep * 0.5 + 130, 190), 3.4e6, (1.0, 0.42, 0.75), 26), ("Lamp", (x + 190, -deep * 0.5 - 60, 230), 2.9e6, (1.0, 0.66, 0.40), 24)):
            data = bpy.data.lights.new(name, "POINT")
            data.energy, data.color, data.shadow_soft_size, data.use_shadow = energy, color, size, False
            lamp = bpy.data.objects.new(name, data)
            lamp.location = at
            bpy.context.collection.objects.link(lamp)
    light("Moon", "SUN", 2.6, (0.60, 0.76, 1.0), (40, 0, -142), 0.03)
    light("Front", "SUN", 1.1, (0.75, 0.72, 0.95), (38, 0, 24), 0.1)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0.045, 0.05, 0.10)
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    pitch = math.radians(PITCH)
    tall = deep * math.sin(pitch) + 190 * math.cos(pitch)
    camera.data.type, camera.data.ortho_scale, camera.data.clip_end = "ORTHO", max(width, tall), 100000
    camera.rotation_euler = (math.radians(90) - pitch, 0, 0)
    camera.location = (0, -5000 * math.cos(pitch), 70 + 5000 * math.sin(pitch))
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = round(width * scale), round(tall * scale)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = exposure
    finish(path)


def weapons(args):
    for name in args.only.split(","):
        rpg_blender.reset_scene()
        material = painted(name, armoury.BAKED, name)
        things = {thing: armoury.make_mesh(thing, *rest, material).data for thing, *rest in armoury.load(name)}
        for item in list(bpy.data.objects):
            bpy.data.objects.remove(item)
        mains = [thing for thing in things if not thing.endswith("_Off")]
        pitch = 190 if name == "Greatswords" else 150
        # Standing, in the blow at 0.6 of the attack, and lying on the ground
        for row, (action, frame, yaw) in enumerate((("Idle", 0, -62), ("Attack", 11, -35))):
            body, (right, left) = hero(HEROES[name], action, frame)
            for i, thing in enumerate(mains):
                place = Matrix.Translation(((i - (len(mains) - 1) / 2) * pitch, 200 - row * 250, 0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
                put(body, place)
                put(things[thing], place @ right)
                off = things.get(f"{thing}_Off", things[thing] if name == "Daggers" else None)
                if off:
                    put(off, place @ left)
        for i, thing in enumerate(mains):
            size = 1.0 if name == "Greatswords" else 1.0 if name == "Shields" else 1.9
            x = (i - (len(mains) - 1) / 2) * pitch
            facing = Matrix.Rotation(math.radians(90 - PITCH), 4, "X")
            put(things[thing], Matrix.Translation((x - (55 if name != "Daggers" else 42), -230, 62)) @ facing @ Matrix.Scale(size, 4) @ Matrix.Rotation(math.radians(0), 4, "Z"))
            off = things.get(f"{thing}_Off")
            if off:
                turn = Matrix.Rotation(math.radians(-90), 4, "Z") if name == "Shields" else Matrix.Identity(4)
                put(off, Matrix.Translation((x + (22 if name == "Shields" else -42), -322 if name == "Shields" else -290, 62)) @ (turn if name == "Shields" else facing @ Matrix.Scale(size, 4)))
        stage(pitch * len(mains) + 40, 800, args.scale, f"{args.weapons.rsplit('.', 1)[0]}_{name}.png", args.exposure)


def gore(args):
    rpg_blender.reset_scene()
    material = painted("Gore", armoury.BAKED, "Gore")
    things = [armoury.make_mesh(thing, *rest, material).data for thing, *rest in armoury.load("Gore")]
    for item in list(bpy.data.objects):
        bpy.data.objects.remove(item)
    for i, data in enumerate(things):
        for k in range(3):
            put(data, Matrix.Translation(((i - 2.5) * 105, 190 - k * 75, 30)) @ Matrix.Rotation(math.radians(-90 + k * 120), 4, "Z") @ Matrix.Rotation(math.radians(k * 75), 4, "X") @ Matrix.Scale(1.25, 4))
    # Three that burst, as Dismember() throws them
    chance = np.random.default_rng(5)
    for at in (-210, 0, 210):
        for data, count in zip(things, (1, 1, 5, 7, 1, 2)):
            for _ in range(count):
                a, r = chance.uniform(0, math.tau), chance.uniform(15, 105)
                turn = Matrix.Rotation(chance.uniform(0, math.tau), 4, "Z") @ Matrix.Rotation(chance.uniform(0, math.tau), 4, "X") @ Matrix.Rotation(chance.uniform(0, math.tau), 4, "Y")
                put(data, Matrix.Translation((at + r * math.cos(a), -150 + r * math.sin(a) * 1.1, 8.75)) @ turn @ Matrix.Scale(1.25 * chance.uniform(0.8, 1.2), 4))
    stage(700, 620, args.scale, args.gore, args.exposure)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--weapons")
    parser.add_argument("--gore")
    parser.add_argument("--only", default="Greatswords,Shields,Daggers")
    parser.add_argument("--scale", type=float, default=2.2)
    parser.add_argument("--exposure", type=float, default=-0.7)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.weapons:
        weapons(args)
    if args.gore:
        gore(args)


if __name__ == "__main__":
    main()
