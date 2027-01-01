"""Looks for skin that comes through the clothes: every robe on every hero, in every clip.

    blender --background --python Tools/Blender/check_fit.py -- [--only Mage,Warrior] [--robes RobeQuilt] [--frames 4]

A corner of the body counts when cloth lies before it at rest, well above the hem, and none does in a pose. Prints for each pair the
share of such corners in the worst moment.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import numpy as np
from mathutils.bvhtree import BVHTree

import acting
import animations
import characters
import clothes
import wardrobe

# Below the limit it is the inside of a shin that sees the ground past the hem. Compared with pictures.
LIMIT, ROLLS = 0.08, ("Dodge", "Roll", "Death")


def skinning(model):
    """Corners, and a table of the share that each bone has in them."""
    names = [b for b, _, _ in model.bones]
    table = np.zeros((len(model.verts), len(names)), np.float32)
    for i, w in enumerate(model.weights):
        for bone, share in ((w, 1.0),) if isinstance(w, str) else w:
            table[i, names.index(bone)] += share
    return np.array(model.verts, float), table


def moved(model, height, pose, verts, table):
    """Corners in a pose of animations.sample()."""
    rest, world, result = {b: np.array(h, float) for b, h, _ in model.bones}, {}, np.zeros_like(verts)
    for k, (bone, _, parent) in enumerate(model.bones):
        rotation, offset, _ = pose.get(bone, ((0, 0, 0), (0, 0, 0), None))
        turn = acting.matrix(rotation)
        if parent is None:
            world[bone] = turn, rest[bone] + np.array(offset) * height
        else:
            base, at = world[parent]
            world[bone] = base @ turn, at + base @ (rest[bone] - rest[parent] + np.array(offset) * height)
        if table[:, k].any():
            turn, at = world[bone]
            result += table[:, k:k + 1] * ((verts - rest[bone]) @ turn.T + at)
    return result


def normals(verts, faces):
    a, b, c = (verts[faces[:, k]] for k in range(3))
    n = np.cross(b - a, c - a)
    total = np.stack([sum(np.bincount(faces[:, k], n[:, axis], len(verts)) for k in range(3)) for axis in range(3)], axis=1)
    return total / np.maximum(np.linalg.norm(total, axis=1, keepdims=True), 1e-9)


def seen(points, ways, cloth, faces):
    """Which points have nothing before them."""
    tree = BVHTree.FromPolygons(cloth.tolist(), faces.tolist())
    return np.array([tree.ray_cast(p, n, 45.0)[0] is None for p, n in zip(points.tolist(), ways.tolist())], bool)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default=",".join(clothes.BODIES))
    parser.add_argument("--robes", default=",".join(clothes.ROBES))
    parser.add_argument("--frames", type=int, default=4)
    parser.add_argument("--where", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    for hero in args.only.split(","):
        model, rig = characters.build(hero)
        kinds, height = wardrobe.cut(hero).astype(str), model.bounds()[1][2]
        verts, table = skinning(model)
        skin = np.array(model.faces)[kinds == wardrobe.SKIN]
        bare = np.unique(skin)
        names = [b for b, _, _ in model.bones]
        trunk = [names.index(b) for b in ("hips", "body", "leg_l", "leg_r", "shin_l", "shin_r")]
        bare = bare[table[bare][:, trunk].sum(axis=1) > 0.6]
        poses = []
        for action, (frames, _) in animations.actions(rig).items():
            # Most of all the moments of the blow
            for t in sorted({round(x * frames) for x in np.linspace(0, 1, args.frames + 1)[:-1]} | {round(0.6 * frames)}):
                poses.append((f"{action}:{t}", animations.sample(model, rig, action, t / frames)))
        for robe in args.robes.split(","):
            cloth = wardrobe.fitted(robe, hero)
            c_verts, c_table = skinning(cloth)
            faces, hem = np.array(cloth.faces), clothes_hem(c_verts)
            ways = normals(verts, skin)[bare]
            # What looks up or down may see past a collar or a hem
            under = bare[(np.abs(ways[:, 2]) < 0.5) & (verts[bare][:, 2] > hem + 6) & (verts[bare][:, 2] < 106)]
            under = under[~seen(verts[under], normals(verts, skin)[under], c_verts, faces)]
            # A few hundred corners tell as much as all of them
            under, shares = under[:: max(1, len(under) // 500)], []
            def bared(pose):
                body = moved(model, height, pose, verts, table)
                ways = normals(body, skin)[under]
                # The inside of a leg looks down and out below the hem, and that is no hole
                return (ways[:, 2] > -0.2) & seen(body[under], ways, moved(model, height, pose, c_verts, c_table), faces)
            for label, pose in poses:
                shares.append((float(bared(pose).mean()) if len(under) else 0.0, label))
            # With the knees at the chest cloth cannot be right, and nobody sees it in a roll of half a second
            rolls = max(share for share, label in shares if label.split(":")[0] in ROLLS)
            shares = sorted((item for item in shares if item[1].split(":")[0] not in ROLLS), reverse=True)
            print(f"{'PROBLEM ' if shares[0][0] > LIMIT else ''}{hero} {robe}: through at most {shares[0][0]:.1%} of {len(under)}, in {', '.join(f'{label} {share:.1%}' for share, label in shares[:4])}; rolling {rolls:.1%}; on average {np.mean([v for v, _ in shares]):.1%}", flush=True)
            if args.where and shares[0][0] > 0:
                spots = verts[under][bared(dict(poses)[shares[0][1]])]
                print("   through at rest position:", ", ".join(f"z {z}-{z + 10}: {int(((spots[:, 2] >= z) & (spots[:, 2] < z + 10)).sum())} (x {spots[(spots[:, 2] >= z) & (spots[:, 2] < z + 10), 0].mean():.0f})" for z in range(20, 110, 10) if ((spots[:, 2] >= z) & (spots[:, 2] < z + 10)).any()))


def clothes_hem(verts):
    """Where the cloth ends at the bottom, without the threads and ribbons that hang from it."""
    return float(np.percentile(verts[:, 2], 2))


if __name__ == "__main__":
    main()
