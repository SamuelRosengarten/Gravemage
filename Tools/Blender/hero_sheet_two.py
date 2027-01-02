"""Contact sheets of the bows and flasks, by the means and in the light of hero_sheet.py.

    blender --background --python Tools/Blender/hero_sheet_two.py -- <job> [<job> ...]

    rack=<picture.png>=<Weapon>,<Weapon>/<Weapon>...      on their own. Head+Grip puts two halves together. Rows by slashes
    held=<picture.png>=<Weapon>[@yaw]:<Clip>:<frame>,...   in the hands of their hero, as the camera of the game sees them
"""

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import bpy
from mathutils import Matrix

import armoury
import hero_sheet
import rpg_blender
import wardrobe_sheet
import weapons_two
from render_preview import painted
from sculpted import BAKED

_shapes = {}


def shape(name):
    """One thing of any of the sets that are baked."""
    full = name if name.startswith("SM_") else f"SM_Weapon_{name}"
    for family in weapons_two.sets(armoury.Set):
        if full in armoury.SETS[family].things and (BAKED / f"T_{family}_D.png").exists():
            if family not in _shapes:
                material = painted(family, BAKED, family)
                _shapes[family] = {}
                for thing, *rest in armoury.load(family):
                    item = armoury.make_mesh(thing, *rest, material)
                    _shapes[family][thing] = item.data
                    item.data.use_fake_user = True
                    bpy.data.objects.remove(item)
            return _shapes[family][full]
    raise KeyError(name)


def on_rack(text, _):
    name, _, yaw = text.partition("@")
    if name.startswith("SM_"):
        # As it flies
        place = Matrix.Translation((0, 0, 86)) @ Matrix.Scale(1.6, 4)
    elif name.startswith("Bow"):
        # Upright, the archer on the left and the arrow to the right
        place = Matrix.Translation((0, 0, 86)) @ Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1))) @ Matrix.Scale(1.05, 4)
    else:
        place = Matrix.Translation((0, 0, 124)) @ Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1))) @ Matrix.Scale(2.5, 4)
    if "+" in name:
        head, grip = name.split("+")
        at = Matrix.Translation((weapons_two.KINDS[grip][0], 0, 0))
        return [(shape(f"{head}_Head"), place @ at), (shape(f"{grip}_Grip"), place @ at)], float(yaw or 20)
    pieces = [(shape(name), place)]
    if name.startswith("Bow"):
        pieces.append((shape(f"{name}_Off"), Matrix.Translation((0, 6, 14)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))))
    return pieces, float(yaw or 20)


def in_hand(text, _):
    name, _, pose = text.partition(":")
    name, _, yaw = name.partition("@")
    hero = "Ranger" if name.startswith("Bow") else "Alchemist"
    wardrobe_sheet.weapon = lambda _: (shape(name), shape(f"{name}_Off") if hero == "Ranger" else None)
    return hero_sheet.posed(hero, [], pose, False), float(yaw or 0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("jobs", nargs="+")
    parser.add_argument("--scale", type=float, default=0)
    parser.add_argument("--pitch", type=float, default=0)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.lamp, args.exposure, args.bare = 7000, 0.0, False
    rpg_blender.reset_scene()
    for job in args.jobs:
        kind, picture, things = job.split("=", 2)
        hero_sheet.figure = on_rack if kind == "rack" else in_hand
        hero_sheet.draw("full" if kind == "rack" else "game", picture, [row.split(",") for row in things.split("/")], args)


if __name__ == "__main__":
    main()
