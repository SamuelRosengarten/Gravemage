"""Contact sheets for judging the heroes of heroes.py and their clothes, in one run of Blender.

    blender --background --python Tools/Blender/hero_sheet.py -- <job> [<job> ...]

A job is <kind>=<picture.png>=<figures>, and figures are <Hero>[+Item+Item][@yaw][:<Clip>:<frame>], parted by commas, rows by slashes.
    full   at full height, as the bag shows them, in its light. 0 faces the camera
    game   from the camera of the game, twice as large as there
    clay   like full, without paint
--scale: pixels for a centimetre, else 4.2 for full and 2.9 for game. --bare leaves out the weapons of the game and keeps those of the model.
"""

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import animations
import armoury_sheet
import build_characters
import characters
import rpg_blender
import wardrobe
import wardrobe_sheet
from render_preview import finish, light, painted
from sculpted import BAKED

_made, _dolls, _kinds = {}, {}, {}


def doll(hero, wear):
    """A hero in some clothes, bound to its bones and kept, so that another pose costs next to nothing."""
    key = (hero, *wear)
    if key not in _dolls:
        robe = next((w for w in wear if w.startswith("Robe")), None)
        if hero not in _kinds:
            _kinds[hero] = wardrobe.cut(hero).astype(str)
        kinds = _kinds[hero]
        model, rig = characters.build(hero)
        armature = rpg_blender.make_armature(model)
        mesh = (wardrobe.PLAIN_MESH or build_characters.make_mesh)(model, f"{hero} {'+'.join(wear)}")
        mesh.data.materials[0] = bpy.data.materials.get(f"M {hero}") or painted(f"M {hero}", BAKED, hero)
        gone = [kind for kind, prefix in ((wardrobe.HEADGEAR, "Hat"), (wardrobe.DRESS, "Robe")) if any(w.startswith(prefix) for w in wear)]
        hidden = np.nonzero(np.isin(kinds, gone))[0].tolist()
        rpg_blender.bind(mesh, armature, model)
        if hidden:
            edit = bmesh.new()
            edit.from_mesh(mesh.data)
            edit.faces.ensure_lookup_table()
            bmesh.ops.delete(edit, geom=[edit.faces[i] for i in hidden], context="FACES")
            edit.to_mesh(mesh.data)
            edit.free()
        items = [mesh]
        if robe:
            cloth = wardrobe.fitted(robe, hero)
            item = (wardrobe.PLAIN_MESH or build_characters.make_mesh)(cloth, f"{hero} {robe}")
            item.data.materials[0] = bpy.data.materials.get(f"M {robe}") or painted(f"M {robe}", BAKED, robe)
            rpg_blender.bind(item, armature, cloth)
            items.append(item)
        # Apart from the scene that is drawn, which is emptied for every picture
        shelf = bpy.data.collections.new(" ".join(key))
        bpy.context.scene.collection.children.link(shelf)
        for item in (*items, armature):
            for old in list(item.users_collection):
                old.objects.unlink(item)
            shelf.objects.link(item)
            item.hide_render = True
        _dolls[key] = model, rig, armature, items
    return _dolls[key]


def posed(hero, wear, pose, bare):
    """What wardrobe_sheet.dressed() gives: meshes and their places."""
    model, rig, armature, items = doll(hero, wear)
    action, frame = pose.split(":")
    frames = animations.actions(rig)[action][0]
    sample, height = animations.sample(model, rig, action, int(frame) / frames), model.bounds()[1][2]
    for bone in armature.pose.bones:
        rotation, offset, _ = sample.get(bone.name, (animations.NO_ROTATION, animations.NO_OFFSET, animations.NO_SCALE))
        rest = bone.bone.matrix_local.to_3x3()
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = (rest.inverted() @ Euler([math.radians(a) for a in rotation], "XYZ").to_matrix() @ rest).to_quaternion()
        bone.location = rest.inverted() @ (Vector(offset) * height)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    hang = lambda bone, point: armature.pose.bones[bone].matrix @ armature.data.bones[bone].matrix_local.inverted() @ Matrix.Translation(point)
    result = [(bpy.data.meshes.new_from_object(item.evaluated_get(graph)), Matrix.Identity(4)) for item in items]
    at, scale, pitch, ring_bone, ring_at, ring_pitch = wardrobe_sheet.fits()[hero]
    for thing in wear:
        if thing.startswith("Hat"):
            result.append((wardrobe_sheet.small(f"SM_Worn_{thing}"), hang("head", at) @ Matrix.Rotation(math.radians(-pitch), 4, "Y") @ Matrix.Scale(scale, 4)))
        if thing.startswith("Ring"):
            result.append((wardrobe_sheet.small(f"SM_Worn_{thing}"), hang(ring_bone, ring_at) @ Matrix.Rotation(math.radians(-ring_pitch), 4, "Y") @ Matrix.Rotation(math.pi if ring_bone.endswith("_r") else 0, 4, "Z")))
    main, off = (None, None) if bare else wardrobe_sheet.weapon(hero)
    for data, bone in ((main, "weapon"), (off, "palm_l")):
        if data:
            result.append((data, hang(bone, Vector(next(h for n, h, _ in model.bones if n == bone)))))
    return result


def figure(text, bare):
    """Meshes and their places, around the origin and facing +X, and the yaw that was asked for."""
    name, _, pose = text.partition(":")
    name, _, yaw = name.partition("@")
    hero, *wear = name.split("+")
    key = (hero, *wear, pose)
    if key not in _made:
        _made[key] = posed(hero, wear, pose or "Show:0", bare)
    return _made[key], float(yaw or 0)


def lamp(name, at, energy, color, size=6):
    data = bpy.data.lights.new(name, "POINT")
    data.energy, data.color, data.shadow_soft_size, data.use_shadow = energy, color, size, True
    item = bpy.data.objects.new(name, data)
    item.location = at
    bpy.context.collection.objects.link(item)


def draw(kind, picture, rows, args):
    kept = {item for *_, armature, items in _dolls.values() for item in (armature, *items)}
    for item in list(bpy.data.objects):
        if item not in kept:
            bpy.data.objects.remove(item)
    game = kind == "game"
    pitch, scale = math.radians(50 if game else 5), args.scale or (2.9 if game else 4.2)
    wide, high = args.pitch or (150 if game else 126), 235 if game else 192
    width, tall = wide * max(len(r) for r in rows), high * len(rows)
    clay = None
    if kind == "clay":
        clay = bpy.data.materials.new("Clay")
        clay.use_nodes = True
        shader = next(n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Base Color"].default_value, shader.inputs["Roughness"].default_value = (0.42, 0.40, 0.38, 1), 0.55
    up = -1 / math.sin(pitch) if game else 1
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            pieces, yaw = figure(text, args.bare)
            x = (j - (len(row) - 1) / 2) * wide
            # Rows lie behind each other on the floor of the game, and above each other in the bag
            at = (x, ((len(rows) - 1) / 2 - i) * high / math.sin(pitch), 0) if game else (x, 0, ((len(rows) - 1) / 2 - i) * high)
            for data, place in pieces:
                item = armoury_sheet.put(data, Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw - 90), 4, "Z") @ place)
                if clay:
                    for slot in item.material_slots:
                        slot.link = "OBJECT"
                        slot.material = clay
            if not game:
                # The three lamps of the bag, for everybody his own
                x, _, z = at
                for name, (dx, dy, dz), energy, color in (("Key", (-125, -165, 190), 105, (1.0, 0.84, 0.66)), ("Cold", (120, 125, 190), 130, (0.42, 0.55, 1.0)), ("Red", (-105, 130, 125), 70, (1.0, 0.30, 0.34))):
                    data = bpy.data.lights.new(name, "SPOT")
                    data.energy, data.color, data.shadow_soft_size, data.spot_size = energy * args.lamp * 4, color, 8, math.radians(50)
                    item = bpy.data.objects.new(name, data)
                    item.location = (x + dx, dy, z + dz)
                    item.rotation_euler = Vector((-dx, -dy, 80 - dz)).to_track_quat("-Z", "Y").to_euler()
                    bpy.context.collection.objects.link(item)
    if game:
        bpy.ops.mesh.primitive_plane_add(size=9000)
        floor = bpy.data.materials.new("Floor")
        floor.use_nodes = True
        next(n for n in floor.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.055, 0.062, 0.085, 1)
        bpy.context.object.data.materials.append(floor)
        light("Moon", "SUN", 3.4, (0.62, 0.74, 1.0), (40, 0, -142), 0.03)
        light("Fire", "SUN", 2.0, (1.0, 0.62, 0.42), (48, 0, 30), 0.1)
    else:
        light("Front", "SUN", 1.3, (0.72, 0.78, 1.0), (62, 0, 18), 0.3)
    scene = bpy.context.scene
    scene.world = scene.world or bpy.data.worlds.new("World")
    scene.world.color = (0.018, 0.02, 0.03)
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.type, camera.data.ortho_scale, camera.data.clip_end = "ORTHO", max(width, tall), 100000
    camera.rotation_euler = (math.radians(90) - pitch, 0, 0)
    lift = 62 if game else 86
    camera.location = (0, -5000 * math.cos(pitch), lift + 5000 * math.sin(pitch))
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = round(width * scale), round(tall * scale)
    scene.view_settings.view_transform, scene.view_settings.exposure = "Standard", args.exposure
    finish(picture)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("jobs", nargs="+")
    parser.add_argument("--scale", type=float, default=0)
    parser.add_argument("--pitch", type=float, default=0, help="cm between two figures")
    parser.add_argument("--lamp", type=float, default=7000)
    parser.add_argument("--exposure", type=float, default=0.0)
    parser.add_argument("--bare", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    rpg_blender.reset_scene()
    for job in args.jobs:
        kind, picture, figures = job.split("=", 2)
        draw(kind, picture, [row.split(",") for row in figures.split("/")], args)


if __name__ == "__main__":
    main()
