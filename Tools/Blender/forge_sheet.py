"""Contact sheets of what lies on the anvil.

    blender --background --python Tools/Blender/forge_sheet.py -- --pairs GreatswordHalves sheet.png [--seed 1]     twelve heads and grips, close and in the hand
    blender --background --python Tools/Blender/forge_sheet.py -- --spoils sheet.png                                pieces, hearts and straw men
"""

import argparse
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import numpy as np
import bpy
from mathutils import Matrix, Vector

import armoury
import rpg_blender
from armoury_sheet import HEROES, PITCH, hero, put, stage, things_of

JOINTS = json.loads((armoury.BAKED / "forge_joints.json").read_text()) if (armoury.BAKED / "forge_joints.json").exists() else None
FACING = Matrix.Rotation(math.radians(90 - PITCH), 4, "X")


def lights(at, energy=2.2e5):
    """The pieces are small and the lamps of the courtyard far away."""
    data = bpy.data.lights.new("Near", "POINT")
    data.energy, data.color, data.shadow_soft_size, data.use_shadow = energy, (1.0, 0.72, 0.46), 12, False
    lamp = bpy.data.objects.new("Near", data)
    lamp.location = at
    bpy.context.collection.objects.link(lamp)


def seated(spoils, place, half, chosen):
    """Pieces in the sockets of one half, whose origin is at place. Back from the axes of Unreal."""
    for socket, piece in zip(half["Sockets"], chosen):
        at, way = (Vector((v[0], -v[1], v[2])) for v in (socket["At"], socket["Way"]))
        ahead = Vector((1, 0, 0)) if abs(way.x) < 0.9 else Vector((0, 0, 1))
        side = way.cross(ahead).normalized()
        turn = Matrix((side.cross(way), side, way)).transposed().to_4x4()
        put(spoils[piece], place @ Matrix.Translation(at) @ turn @ Matrix.Scale(half["Size"] / JOINTS["PieceWidth"], 4))


def pairs(args):
    name = args.pairs
    rpg_blender.reset_scene()
    halves, spoils = things_of(name), things_of("Pieces")
    known = {w: e for w, e in JOINTS["Weapons"].items() if "Grip" in e and e["Head"]["Mesh"] in halves}
    chance = random.Random(args.seed)
    heads, grips = list(known), list(known)
    chance.shuffle(heads)
    chance.shuffle(grips)
    heads, grips = (heads * 2)[:12], (grips[1:] * 3)[:12]
    names = [n for n in spoils]
    chance.shuffle(names)
    names = (names * 2)[:36]
    daggers, shields = name.startswith("Dagger"), name.startswith("Shield")
    size = 2.3 if daggers else 1.0
    wide, tall = (190, 74) if name.startswith(("Staff", "Wand")) else (165, 64) if not shields else (165, 84)
    if daggers:
        wide, tall = 165, 62
    body, (right, left) = hero(HEROES[name.replace("Halves", "s")], "Idle", 0)
    rows = 6
    for i, (head, grip) in enumerate(zip(heads, grips)):
        joint = known[grip]["Joint"]
        mine = names[i * 3:i * 3 + 3]
        
        def weapon(place, other):
            put(halves[known[grip]["Grip"]["Mesh"]], place @ Matrix.Translation((joint, 0, 0)))
            if shields:
                seated(spoils, place, known[grip]["Grip"], mine)
                put(halves[known[head]["Head"]["Mesh"]], other)
                seated(spoils, other, known[head]["Head"], mine)
            else:
                put(halves[known[head]["Head"]["Mesh"]], place @ Matrix.Translation((joint, 0, 0)))
                seated(spoils, place @ Matrix.Translation((joint, 0, 0)), known[head]["Head"], mine)
        x, y = (i % 2 - 0.5) * wide, 330 - (i // 2) * tall * 1.72
        start = -62 if shields else -42 if not name.startswith(("Staff", "Wand")) else -14
        if daggers:
            start = -34
        weapon(Matrix.Translation((x + start, y, 60)) @ FACING @ Matrix.Scale(size, 4), Matrix.Translation((x + 50, y, 60)) @ FACING @ Matrix.Rotation(math.radians(-90), 4, "Y") @ Matrix.Rotation(math.radians(180), 4, "X"))
        # As large as in the game, in the hand
        place = Matrix.Translation(((i % 6 - 2.5) * wide / 3, 330 - rows * tall * 1.72 - 190 - (i // 6) * 260, 0)) @ Matrix.Rotation(math.radians(-62), 4, "Z")
        put(body, place)
        weapon(place @ right, place @ left)
        if daggers:
            put(halves[known[grip]["Grip"]["Mesh"]], place @ left @ Matrix.Translation((joint, 0, 0)))
            put(halves.get(known[head]["Head"]["Mesh"] + "_Off", halves[known[head]["Head"]["Mesh"]]), place @ left @ Matrix.Translation((joint, 0, 0)))
    deep = rows * tall * 1.72 + 560
    shift = 330 + tall * 0.9 - deep / 2
    for item in bpy.data.objects:
        item.location.y -= shift
    stage(wide * 2 + 10, deep, args.scale, args.out, args.exposure)


def spoils_sheet(args):
    rpg_blender.reset_scene()
    small, hearts = things_of("Pieces"), things_of("Hearts")
    straw = things_of("Straw") if (armoury.BAKED / "Straw.npz").exists() else {}
    columns = 8
    for i, data in enumerate([*small.values(), *hearts.values()]):
        x, y = (i % columns - (columns - 1) / 2) * 30, 150 - (i // columns) * 46
        # Seen as on the blade, a little turned
        put(data, Matrix.Translation((x, y, 20)) @ FACING @ Matrix.Rotation(math.radians(90), 4, "Z") @ Matrix.Rotation(math.radians(8), 4, "X"))
    for i, data in enumerate(straw.values()):
        put(data, Matrix.Translation(((i - 1) * 78, -235, 0)) @ Matrix.Rotation(math.radians(-70), 4, "Z"))
    stage(columns * 30 + 10, 480, args.scale, args.out, args.exposure)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pairs")
    parser.add_argument("--spoils", action="store_true")
    parser.add_argument("out")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--scale", type=float, default=5.0)
    parser.add_argument("--exposure", type=float, default=-0.7)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    pairs(args) if args.pairs else spoils_sheet(args)


if __name__ == "__main__":
    main()
