"""Contact sheets of what armoury.py made, as large as in the game and enlarged.

    blender --background --python Tools/Blender/armoury_sheet.py -- --weapons sheet.png [--only Greatswords]
    blender --background --python Tools/Blender/armoury_sheet.py -- --gore sheet.png
    blender --background --python Tools/Blender/armoury_sheet.py -- --staffs sheet.png [--only Staffs,Wands]
    blender --background --python Tools/Blender/armoury_sheet.py -- --forge sheet.png
    python Tools/Blender/armoury_sheet.py --join sheet.png first.png second.png ...    puts sheets below each other, with a strip of each as large as in the game

Weapons hang on the hands of the sculpted players the way URPGVisualComponent::AttachToHand hangs them. Needs the stones of Tools/Textures/out.
"""

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

# Pixels for a centimetre in the game, where somebody of 140 is 110 pixels tall
GAME = 0.96


def join(out, paths, scale):
    """Without Blender, whose Python has no Pillow."""
    from PIL import Image
    rows = []
    for path in paths:
        large = Image.open(path).convert("RGB")
        small = large.resize([round(c * GAME / scale) for c in large.size], Image.Resampling.BOX)
        rows += [large, small]
    sheet = Image.new("RGB", (max(r.width for r in rows), sum(r.height + 6 for r in rows)))
    top = 0
    for row in rows:
        sheet.paste(row, (0, top))
        top += row.height + 6
    sheet.save(out)


if "--join" in sys.argv:
    join(sys.argv[2], sys.argv[3:], 2.2)
    sys.exit()

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import armoury
import build_characters
import characters
import rpg_blender
import smithy
from render_preview import TEXTURES, finish, light, painted

PITCH = 35.0
HEROES = {"Greatswords": "Warrior", "Shields": "Guardian", "Daggers": "Assassin", "Staffs": "Mage", "Wands": "Mage", "Scythes": "Reaper", "Bells": "Summoner"}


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
    drop_weapon(shape, model)
    for old in (mesh, armature):
        bpy.data.objects.remove(old)
    return shape, hands


def drop_weapon(shape, model):
    """The staff of the Mage is part of him. The game hides it by its bone."""
    own = [i for i, w in enumerate(model.weights) if (w == "weapon" if isinstance(w, str) else max(w, key=lambda pair: pair[1])[0] == "weapon")]
    if own and len(model.weights) == len(shape.vertices):
        work = bmesh.new()
        work.from_mesh(shape)
        work.verts.ensure_lookup_table()
        bmesh.ops.delete(work, geom=[work.verts[i] for i in own], context="VERTS")
        work.to_mesh(shape)
        work.free()


def things_of(name):
    """The finished meshes of a set, with nothing in the scene."""
    material = painted(name, armoury.BAKED, name)
    things = {thing: armoury.make_mesh(thing, *rest, material).data for thing, *rest in armoury.load(name)}
    for item in list(bpy.data.objects):
        bpy.data.objects.remove(item)
    return things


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
    for name in (args.only or "Greatswords,Shields,Daggers").split(","):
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


def staffs(args):
    """The Mage with each of his weapons: standing, in the blow, and the weapon alone as the camera sees it."""
    for name in (args.only or "Staffs,Wands").split(","):
        rpg_blender.reset_scene()
        things = things_of(name)
        pitch, middle = 150, (len(things) - 1) / 2
        for row, (action, frame, yaw) in enumerate((("Idle", 0, -62), ("Attack", 11, -35))):
            body, (right, _) = hero(HEROES[name], action, frame)
            for i, data in enumerate(things.values()):
                place = Matrix.Translation(((i - middle) * pitch, 300 - row * 255, 0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
                put(body, place)
                put(data, place @ right)
        c, s = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))
        # Columns: where the head, the left and the front of a weapon go
        facing = Matrix(((0, -1, 0, 0), (s, 0, -c, 0), (c, 0, s, 0), (0, 0, 0, 1)))
        for i, data in enumerate(things.values()):
            put(data, Matrix.Translation(((i - middle) * pitch, -250, 55)) @ facing @ Matrix.Rotation(math.radians(14), 4, "X"))
        stage(pitch * len(things) + 20, 720, args.scale, f"{args.staffs.rsplit('.', 1)[0]}_{name}.png", args.exposure)


def forge(args):
    """The anvil from the front and from a corner, a greatsword flat on it, and the hammer."""
    rpg_blender.reset_scene()
    things, swords = things_of("Forge"), things_of("Greatswords")
    for x, yaw, sword in ((-250, 90, None), (-40, 90, "SM_Weapon_SwordVerdict"), (190, 50, "SM_Weapon_SwordHeadsman")):
        place = Matrix.Translation((x, 40, 0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        put(things["SM_Forge_Anvil"], place)
        if sword:
            put(swords[sword], place @ Matrix.Translation((0, -52, smithy.FACE + 2.6)) @ Matrix.Rotation(math.radians(90), 4, "Z"))
        else:
            put(things["SM_Forge_Hammer"], place @ Matrix.Translation((2, 24, smithy.FACE + 8)) @ Matrix.Rotation(math.radians(-70), 4, "Z"))
    for x, turn in ((-250, 0), (-130, 80), (-10, 180)):
        put(things["SM_Forge_Hammer"], Matrix.Translation((x, -190, 30)) @ Matrix.Rotation(math.radians(55), 4, "X") @ Matrix.Rotation(math.radians(turn), 4, "X") @ Matrix.Scale(1.6, 4))
    stage(660, 470, args.scale, args.forge, args.exposure)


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


def landmarks(args):
    """In a row, from the camera of the game and from the side."""
    rpg_blender.reset_scene()
    material = painted("Landmarks", armoury.BAKED, "Landmarks")
    things = [armoury.make_mesh(thing, *rest, material).data for thing, *rest in armoury.load("Landmarks")]
    for item in list(bpy.data.objects):
        bpy.data.objects.remove(item)
    for i, data in enumerate(things):
        for k, yaw in enumerate((90, 50)):
            put(data, Matrix.Translation(((i - (len(things) - 1) / 2) * 190, 120 - k * 260, 0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"))
    stage(190 * len(things) + 30, 620, args.scale, args.landmarks, args.exposure)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--weapons")
    parser.add_argument("--gore")
    parser.add_argument("--staffs")
    parser.add_argument("--forge")
    parser.add_argument("--landmarks")
    parser.add_argument("--only", help="sets for --weapons or --staffs")
    parser.add_argument("--scale", type=float, default=2.2)
    parser.add_argument("--exposure", type=float, default=-0.7)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.weapons:
        weapons(args)
    if args.staffs:
        staffs(args)
    if args.forge:
        forge(args)
    if args.gore:
        gore(args)
    if args.landmarks:
        landmarks(args)


if __name__ == "__main__":
    main()
