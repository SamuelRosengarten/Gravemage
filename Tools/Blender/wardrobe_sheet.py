"""Shows the heroes in their clothes, without the engine.

    blender --background --python Tools/Blender/wardrobe_sheet.py -- --sheet hats.png --what hats [--close]
    blender --background --python Tools/Blender/wardrobe_sheet.py -- --bag Mage --wear HatEyes,RobeHide --out figure.png
    blender --background --python Tools/Blender/wardrobe_sheet.py -- --bag "Mage:HatEyes,RobeHide:a.png;Warrior:HatSkull:b.png:DonHat:14:1"

--sheet: every hero in every hat or robe. As large as in the game and from its angle, or with --close from the front and larger.
--bag: one hero through the camera and the lights of URPGWardrobeComponent, at 1920x1080. bag_mockup.py lays the window over it.
Where hats and rings sit is read from RPGWardrobeComponent.cpp, so that what is seen here is what the game does.
"""

import argparse
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import bpy
import numpy as np
from mathutils import Matrix, Vector

import armoury
import armoury_sheet
import build_characters
import characters
import clothes
import heroes_two_fit
import render_preview
import rpg_blender
import wardrobe
from render_preview import finish, light, painted
from sculpted import BAKED

CODE = Path(__file__).resolve().parents[2] / "Source/RPG/Player/RPGWardrobeComponent.cpp"
WEAPONS = {"Warrior": ("Greatswords", "SM_Weapon_SwordHeirloom", None), "Guardian": ("Shields", "SM_Weapon_ShieldTombdoor", "SM_Weapon_ShieldTombdoor_Off"), "Assassin": ("Daggers", "SM_Weapon_DaggerRegret", "SM_Weapon_DaggerRegret"),
           "Reaper": ("Scythes", "SM_Weapon_ScytheBread", None), "Summoner": ("Bells", "SM_Weapon_BellSupper", None),
           "Ranger": ("Bows", "SM_Weapon_BowBranch", "SM_Weapon_BowBranch_Off"), "Alchemist": ("Flasks", "SM_Weapon_FlaskVinegar", None)}
_kept = {}


def fits():
    """Hero: (hat point, scale, pitch, bone of the ring, ring point, its pitch)."""
    found = {}
    number = r"(-?[\d.]+)f?"
    vector = rf"FVector\({number}, {number}, {number}\)"
    for line in CODE.read_text(encoding="utf-8").splitlines():
        match = re.search(rf'\{{ (?:TEXT\("(\w+)"\)|MageId), {vector}, {number}, {number}, TEXT\("(\w+)"\), {vector}, {number} \}}', line)
        if match:
            name, *rest = match.groups()
            values = [float(v) for v in (*rest[:5], *rest[6:])]
            # Left and right are the other way round in the engine
            values[1], values[6] = -values[1], -values[6]
            found[name or "Mage"] = (Vector(values[:3]), values[3], values[4], rest[5], Vector(values[5:8]), values[8])
    for name, fit in heroes_two_fit.FITS.items():
        found.setdefault(name, (Vector(fit[0]), fit[1], fit[2], fit[3], Vector(fit[4]), fit[5]))
    if len(found) < 4:
        raise RuntimeError(f"The table of fits in {CODE.name} has changed")
    return found


def small(name):
    """A hat or ring of the set as mesh data."""
    if "small" not in _kept or name not in _kept["small"]:
        material = painted("Worn", BAKED, "Worn")
        _kept["small"] = {}
        for thing, *rest in armoury.load("Worn"):
            item = armoury.make_mesh(thing, *rest, material)
            _kept["small"][thing] = item.data
            item.data.use_fake_user = True
            bpy.data.objects.remove(item)
    return _kept["small"][name]


def weapon(hero):
    if hero not in WEAPONS:
        return None, None
    family, main, off = WEAPONS[hero]
    if family not in _kept:
        material = painted(family, BAKED, family)
        _kept[family] = {}
        for thing, *rest in armoury.load(family):
            item = armoury.make_mesh(thing, *rest, material)
            _kept[family][thing] = item.data
            bpy.data.objects.remove(item)
    return _kept[family].get(main) or next(iter(_kept[family].values())), _kept[family].get(off) if off else None


def dressed(hero, wear=(), pose="Idle:0", away=0.0, look=(0.0, 0.0)):
    """Everything that the hero shows, as (mesh, matrix), with the feet at the origin and X forward. wear: ids of items."""
    hat, robe, ring = (next((w for w in wear if w.startswith(kind)), None) for kind in ("Hat", "Robe", "Ring"))
    key = f"cut {hero}"
    if key not in _kept:
        _kept[key] = wardrobe.cut(hero)
    kinds = _kept[key]
    model, rig = characters.build(hero)
    gone = [k for k, piece in ((wardrobe.HEADGEAR, hat), (wardrobe.DRESS, robe)) if piece]
    hidden = np.isin(kinds.astype(str), gone)
    mesh = (wardrobe.PLAIN_MESH or build_characters.make_mesh)(model, hero)
    mesh.data.materials[0] = bpy.data.materials.get(f"M {hero}") or painted(f"M {hero}", BAKED, hero)
    armature = rpg_blender.make_armature(model)
    rpg_blender.bind(mesh, armature, model)
    if hidden.any():
        import bmesh
        edit = bmesh.new()
        edit.from_mesh(mesh.data)
        edit.faces.ensure_lookup_table()
        bmesh.ops.delete(edit, geom=[edit.faces[i] for i in np.nonzero(hidden)[0].tolist()], context="FACES")
        edit.to_mesh(mesh.data)
        edit.free()
    items = [mesh]
    if robe:
        cloth = wardrobe.fitted(robe, hero)
        item = (wardrobe.PLAIN_MESH or build_characters.make_mesh)(cloth, f"{hero} {robe}")
        item.data.materials[0] = bpy.data.materials.get(f"M {robe}") or painted(f"M {robe}", BAKED, robe)
        rpg_blender.bind(item, armature, cloth)
        items.append(item)
    action, frame = pose.split(":")
    rpg_blender.key_action(armature, model, rig, action)
    bpy.context.scene.frame_set(int(frame))
    if any(look):
        # Yaw and pitch of the head, as the figure looks at the cursor
        for bone, share in (("body", 0.33), ("head", 0.67)):
            joint = armature.pose.bones[bone]
            turn = Matrix.Rotation(math.radians(look[0] * share), 3, "Z") @ Matrix.Rotation(math.radians(-look[1] * share), 3, "Y")
            at = joint.matrix.to_translation()
            joint.matrix = Matrix.Translation(at) @ turn.to_4x4() @ Matrix.Translation(-at) @ joint.matrix
            bpy.context.view_layer.update()
    bpy.context.view_layer.update()

    def hang(bone, point):
        joint = armature.pose.bones[bone]
        return joint.matrix @ armature.data.bones[bone].matrix_local.inverted() @ Matrix.Translation(point)
    result = []
    for item in items:
        result.append((bpy.data.meshes.new_from_object(item.evaluated_get(bpy.context.evaluated_depsgraph_get())), Matrix.Identity(4)))
    at, scale, pitch, ring_bone, ring_at, ring_pitch = fits()[hero]
    if hat:
        # The pitch of the engine lifts the front
        place = hang("head", at + Vector((3.0 * away, 0, 24.0 * away)))
        result.append((small(f"SM_Worn_{hat}"), place @ Matrix.Rotation(math.radians(-(pitch + 16 * away)), 4, "Y") @ Matrix.Scale(scale, 4)))
    if ring:
        result.append((small(f"SM_Worn_{ring}"), hang(ring_bone, ring_at) @ Matrix.Rotation(math.radians(-ring_pitch), 4, "Y") @ Matrix.Rotation(math.pi if ring_bone.endswith("_r") else 0, 4, "Z")))
    main, off = weapon(hero)
    for data, bone in ((main, "weapon"), (off, "palm_l")):
        if data:
            result.append((data, hang(bone, Vector(next(h for n, h, _ in model.bones if n == bone)))))
    for old in (*items, armature):
        bpy.data.objects.remove(old)
    return result


def put(pieces, matrix):
    for data, place in pieces:
        armoury_sheet.put(data, matrix @ place)


def sheet(args):
    rows = list(clothes.BODIES) if not args.only else args.only.split(",")
    things = [None, *[n.removeprefix("SM_Worn_") for n in clothes.SMALL if "Hat" in n]] if args.what == "hats" else [None, *clothes.ROBES]
    if args.things:
        things = [None if t == "-" else t for t in args.things.split(",")]
    wide, deep = args.pitch_x, 250
    for i, hero in enumerate(rows):
        for j, thing in enumerate(things):
            extra = [t for t in args.wear.split(",") if t]
            place = Matrix.Translation(((j - (len(things) - 1) / 2) * wide, ((len(rows) - 1) / 2 - i) * deep, 0)) @ Matrix.Rotation(math.radians(args.yaw), 4, "Z")
            put(dressed(hero, [*([thing] if thing else []), *extra], args.pose), place)
    # 1.45 pixels for a centimetre are what the game has at 1920
    armoury_sheet.PITCH = args.pitch
    armoury_sheet.stage(wide * len(things), deep * len(rows), args.scale, args.sheet, args.exposure)


def bag(args):
    """The same numbers as in RPGWardrobeComponent.cpp: Middle, HalfHeight, Pitch, Aside and the places of the lights."""
    middle, half, pitch, aside = 84.0, 97.0, 5.0, 16.0
    up = math.tan(math.radians(17.5)) / (16 / 9)
    side, away = up * 16 / 9, half / up
    shift = (1 - 2 * args.center) * away * side
    # In the engine the camera looks along +X and +Y is to its right. Blender's Y is mirrored: everything here is turned by hand.
    eye = Vector((-away * math.cos(math.radians(pitch)), -shift, middle + away * math.sin(math.radians(pitch))))
    yaw = math.degrees(math.atan2(eye.y, eye.x)) + aside + args.spin
    look = [float(v) for v in args.look.split(",")]
    put(dressed(args.bag, [w for w in args.wear.split(",") if w], args.pose, args.away, look), Matrix.Rotation(math.radians(yaw), 4, "Z"))
    # Only the body: in the game these lights reach nothing else, and bag_mockup.py puts a real place behind it
    for name, at, energy, color in (("Key", (-165, -125, 190), 105, (1.0, 0.80, 0.58)), ("Cold", (125, 120, 190), 130, (0.42, 0.55, 1.0)), ("Red", (130, -105, 125), 120, (1.0, 0.22, 0.30))):
        data = bpy.data.lights.new(name, "POINT")
        data.energy, data.color, data.shadow_soft_size, data.use_shadow = energy * args.lamp, color, 6, False
        lamp = bpy.data.objects.new(name, data)
        lamp.location = at
        bpy.context.collection.objects.link(lamp)
    light("Moon", "SUN", 1.0, (0.60, 0.76, 1.0), (40, 0, -142), 0.03)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0.012, 0.014, 0.028)
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.sensor_fit, camera.data.angle, camera.data.clip_end = "HORIZONTAL", math.radians(35), 100000
    camera.location = eye
    camera.rotation_euler = (math.radians(90 - pitch), 0, math.radians(-90))
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = args.exposure
    finish(args.out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sheet")
    parser.add_argument("--what", default="hats", choices=("hats", "robes"))
    parser.add_argument("--things", default="", help="ids instead of all, - for the clothes of the hero")
    parser.add_argument("--only", default="", help="heroes")
    parser.add_argument("--close", action="store_true")
    parser.add_argument("--scale", type=float, default=1.45)
    parser.add_argument("--pitch", type=float, default=45.0)
    parser.add_argument("--pitch-x", dest="pitch_x", type=float, default=150.0)
    parser.add_argument("--yaw", type=float, default=-62.0)
    parser.add_argument("--pose", default="Idle:0")
    parser.add_argument("--bag", default="")
    parser.add_argument("--wear", default="")
    parser.add_argument("--out", default="figure.png")
    parser.add_argument("--away", type=float, default=0.0)
    parser.add_argument("--spin", type=float, default=0.0)
    parser.add_argument("--look", default="0,0")
    parser.add_argument("--center", type=float, default=0.2135)
    parser.add_argument("--lamp", type=float, default=7000.0)
    parser.add_argument("--exposure", type=float, default=-0.7)
    parser.add_argument("--textures", default="", help="where the stones are, if not in this checkout")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.close:
        args.scale, args.pitch = 2.6, 14.0
    if args.textures:
        render_preview.TEXTURES = armoury_sheet.TEXTURES = Path(args.textures)
    rpg_blender.reset_scene()
    if args.sheet:
        sheet(args)
    for one in filter(None, args.bag.split(";")):
        # <Hero>[:<things>:<picture>[:<Clip>:<frame>[:<away>]]]
        for item in list(bpy.data.objects):
            bpy.data.objects.remove(item)
        args.bag, *more = one.split(":")
        if more:
            args.wear, args.out = more[0], more[1]
            args.pose = ":".join(more[2:4]) or "Idle:0"
            args.away = float(more[4]) if len(more) > 4 else 0.0
        bag(args)


if __name__ == "__main__":
    main()
