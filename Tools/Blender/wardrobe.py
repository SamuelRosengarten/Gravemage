"""Makes what the player wears, out of clothes.py, and cuts the heroes into the parts that clothes take the place of.

    blender --background --python Tools/Blender/wardrobe.py -- --sculpt Worn,RobeQuilt [--draft]
    python Tools/Blender/wardrobe.py --paint Worn,RobeQuilt
    blender --background --python Tools/Blender/wardrobe.py -- --out Tools/Blender/out [--only Worn,Robes,Heroes]

Worn is the set of hats and rings, in one texture and without bones. Every robe is sculpted and painted once, on the body of
clothes.MODEL. --out then bends the finished model over each hero: a point keeps its place on the rough parts below it, and those are
built anew for each body. All four use the same texture.

--out writes the heroes as build_characters.py does, and that is why it has to be run after it: with the faces of their headgear and of
their dress under material names of their own, which the game can hide, and with the clips of dressing.py.
Needs baked/, which is in the repository. Adds to manifest.json, for Tools/Unreal/import_assets.py.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import numpy as np

import animations
import armoury
import characters
import clothes
import dressing
from anatomy import DRESS, HEADGEAR, PAINTED as SKIN
from sculpted import BAKED, Sculpted

HEROES = list(clothes.BODIES)

armoury.SETS["Worn"] = armoury.Set("/Game/Wardrobe", {name: (builder, count, False) for name, (builder, count) in clothes.SMALL.items()}, 1024, 0.27, (78, 74), 4, 0.8, 0.7, 256)
for robe, (_, triangles, finest) in clothes.ROBES.items():
    characters.SCULPTED[robe] = (lambda m, robe=robe: clothes.build(m, robe, clothes.MODEL), None, 140, triangles, 1024, finest)
dressing.register(animations)


def sculpt_all(names, draft):
    import sculpt
    sculpt.SURFACES.update(clothes.surfaces())
    for name in names:
        if name in armoury.SETS:
            armoury.forge(name, draft)
        else:
            sculpt.sculpt(name, 0, draft)


def paint_all(names):
    import paintwork
    clothes.paints(paintwork)
    for name in names:
        if name in armoury.SETS:
            import armoury_paint
            clean, sculpture = dict(paintwork.PAINTS), characters.sculpture
            print(armoury_paint.paint(name))
            # That changed the painter for blades
            paintwork.PAINTS.clear()
            paintwork.PAINTS.update(clean)
            paintwork.Spot, paintwork.CLUSTER, characters.sculpture = armoury_paint.paintwork.Spot.__mro__[1], 0.9, sculpture
        else:
            print(paintwork.paint(name))


# The heroes in parts

def part_of(part):
    """Which of the three a part of heroes.py belongs to, see worn() of anatomy.py."""
    return part["rules"].get("wear", SKIN)


def loose_pieces(count, faces):
    """A name for every corner, the same for all that hang together."""
    root = np.arange(count)
    def top(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i
    for a, b, c in faces.tolist():
        root[top(a)] = top(b)
        root[top(b)] = top(c)
    return np.array([top(i) for i in range(count)])


def boxes(parts):
    """Lowest and highest corner of each part, for belongs()."""
    return np.array([(v.min(axis=0), v.max(axis=0)) for v in parts])


def belongs(points, trees, room):
    """The rough part that a loose piece was made of. By the sum over its points: a strap follows the coat below it for a while, but not everywhere."""
    points = points[:: max(1, len(points) // 60)]
    # Whoever is further away than 6 at every point is not asked
    apart = np.maximum(0, np.maximum(room[:, 0] - points.max(axis=0), points.min(axis=0) - room[:, 1]))
    near = np.nonzero(np.linalg.norm(apart, axis=1) < 6.0)[0]
    near, points = near if len(near) else np.arange(len(trees)), points.tolist()
    return int(near[np.argmin([sum(min(trees[i].find_nearest(p)[3], 6.0) for p in points) for i in near])])


def cut(hero):
    """For every triangle of the finished hero the name of its part. Finds the rough part that lies nearest to each loose piece of the model."""
    from mathutils.bvhtree import BVHTree
    import sculpt
    fig, *_ = characters.sculpture(hero)
    trees, kinds, parts = [], [], []
    for index, part in enumerate(fig.parts):
        mesh = sculpt.modified(sculpt.make("cage", part["verts"], part["faces"]), *([("SUBSURF", dict(levels=part["sub"], render_levels=part["sub"]))] if part["sub"] else []))
        verts, faces = sculpt.arrays(mesh)
        trees.append(BVHTree.FromPolygons(verts.tolist(), faces.tolist()))
        parts.append(verts)
        kinds.append(part_of(part))
    with np.load(BAKED / f"{hero}.npz") as data:
        verts, faces = data["verts"].astype(float), data["faces"].astype(int)
    piece, room = loose_pieces(len(verts), faces), boxes(parts)
    result = np.empty(len(faces), dtype=object)
    for name in np.unique(piece):
        result[piece[faces[:, 0]] == name] = kinds[belongs(verts[piece == name], trees, room)]
    counts = {kind: int((result == kind).sum()) for kind in (SKIN, HEADGEAR, DRESS)}
    print(f"{hero}: {counts}")
    return result


def hero_mesh(model, name):
    """make_mesh of build_characters.py with three materials instead of one."""
    import bpy
    import build_characters
    item = PLAIN_MESH(model, name)
    hero = name.removeprefix("SK_")
    if hero in HEROES:
        kinds = cut(hero)
        names = (SKIN, HEADGEAR, DRESS)
        for extra in names[1:]:
            item.data.materials.append(bpy.data.materials.new(extra))
        item.data.polygons.foreach_set("material_index", np.array([names.index(k) for k in kinds], np.int32))
        item.data.update()
    return item


PLAIN_MESH = None


def split_heroes():
    """From now on build_characters.py makes heroes in parts."""
    global PLAIN_MESH
    import build_characters
    if PLAIN_MESH is None:
        PLAIN_MESH, build_characters.make_mesh = build_characters.make_mesh, hero_mesh


# Robes on every body

def dense(fig):
    """All rough parts after rounding, as one mesh, and the part of each triangle. The same order for every body."""
    import sculpt
    verts, faces, owner, count = [], [], [], 0
    for index, part in enumerate(fig.parts):
        level = max(1, part["sub"])
        v, f = sculpt.arrays(sculpt.modified(sculpt.make("cage", part["verts"], part["faces"]), ("SUBSURF", dict(levels=level, render_levels=level, subdivision_type="CATMULL_CLARK" if part["sub"] else "SIMPLE"))))
        verts.append(v), faces.append(f + count), owner.append(np.full(len(f), index))
        count += len(v)
    return np.concatenate(verts).astype(float), np.concatenate(faces), np.concatenate(owner)


def fitted(robe, hero):
    """The finished robe on the body of a hero: a model for rpg_blender.bind, with the bones of that hero."""
    from mathutils.bvhtree import BVHTree
    import sculpt
    with np.load(BAKED / f"{robe}.npz") as data:
        verts, faces, uvs = data["verts"].astype(float), data["faces"].astype(int), data["uvs"].astype(np.float32)
    figures = []
    for name in (clothes.MODEL, hero):
        figure = Sculpted(robe)
        clothes.build(figure, robe, name)
        figures.append(figure)
    # The same corners in the same order. Squares may be cut along the other diagonal, so only the triangles of the first count.
    (from_verts, from_faces, owner), (to_verts, _, _) = (dense(f) for f in figures)
    if [p["faces"] for p in figures[0].parts] != [p["faces"] for p in figures[1].parts] or len(from_verts) != len(to_verts):
        raise ValueError(f"{robe}: the parts for {hero} are not those of {clothes.MODEL}")
    # Each piece of the finished robe is looked up only on the parts it was made of: a cuff hangs close to the skirt, but does not belong to it
    groups = [part["fuse"] or index for index, part in enumerate(figures[0].parts)]
    names = list(dict.fromkeys(groups))
    rows = [np.nonzero(np.array([groups[o] == name for o in owner]))[0] for name in names]
    trees = [BVHTree.FromPolygons(from_verts.tolist(), from_faces[row].tolist()) for row in rows]
    room = boxes([from_verts[from_faces[row].ravel()] for row in rows])
    triangle, spot = np.empty(len(verts), int), np.empty((len(verts), 3))
    piece = loose_pieces(len(verts), faces)
    for name in np.unique(piece):
        mine = np.nonzero(piece == name)[0]
        group = belongs(verts[mine], trees, room)
        for i in mine.tolist():
            at, _, index, _ = trees[group].find_nearest(verts[i].tolist())
            triangle[i], spot[i] = rows[group][index], tuple(at)

    def corners(points):
        return (points[from_faces[triangle, k]] for k in range(3))

    def normal(a, b, c):
        n = np.cross(b - a, c - a)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    a, b, c = corners(from_verts)
    u, v, w = b - a, c - a, spot - a
    dot = lambda p, q: np.einsum("ij,ij->i", p, q)
    below = np.maximum(dot(u, u) * dot(v, v) - dot(u, v) ** 2, 1e-9)
    s = (dot(v, v) * dot(w, u) - dot(u, v) * dot(w, v)) / below
    t = (dot(u, u) * dot(w, v) - dot(u, v) * dot(w, u)) / below
    n = normal(a, b, c)
    away = verts - spot
    height = dot(away, n)
    aside = away - n * height[:, None]
    a, b, c = corners(to_verts)
    new = a + (b - a) * s[:, None] + (c - a) * t[:, None] + normal(a, b, c) * height[:, None] + aside

    model = Sculpted(f"{hero}_{robe}")
    model.verts, model.faces, model.uvs = [tuple(p) for p in new.tolist()], [tuple(f) for f in faces.tolist()], uvs
    weights = [None] * len(new)
    parts = owner[triangle]
    for index in np.unique(parts):
        chosen = np.nonzero(parts == index)[0]
        for i, pairs in zip(chosen.tolist(), figures[1].weigh(int(index), new[chosen].tolist())):
            weights[i] = pairs[0][0] if len(pairs) == 1 else tuple(pairs)
    model.weights = weights
    body = characters.sculpture(hero)[0]
    model.bones, model.joints = body.bones, body.joints
    model._finish()
    return model


# For Unreal

def save_manifest(out, change):
    path = out / "manifest.json"
    manifest = {"characters": {}, "props": {}}
    if path.is_file():
        manifest.update(json.loads(path.read_text(encoding="utf-8")))
    change(manifest)
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")


def export_robes(out):
    import build_characters
    import rpg_blender
    built = {}
    for robe in clothes.ROBES:
        entry = {"folder": "/Game/Wardrobe", "meshes": {}, "textures": {}}
        for hero in HEROES:
            rpg_blender.reset_scene()
            model = fitted(robe, hero)
            armature = rpg_blender.make_armature(model)
            mesh = (PLAIN_MESH or build_characters.make_mesh)(model, f"SK_Worn_{hero}_{robe}")
            rpg_blender.bind(mesh, armature, model)
            entry["meshes"][hero] = f"Wardrobe/{robe}/SK_Worn_{hero}_{robe}.fbx"
            rpg_blender.export(out / entry["meshes"][hero], [armature, mesh])
        for kind in "DNM":
            entry["textures"][kind] = f"Wardrobe/{robe}/T_{robe}_{kind}.png"
            shutil.copyfile(BAKED / f"T_{robe}_{kind}.png", out / entry["textures"][kind])
        built[robe] = entry
        print(f"{robe}: {len(model.faces)} triangles on {len(HEROES)} bodies")
    save_manifest(out, lambda manifest: manifest.setdefault("robes", {}).update(built))


def export_heroes(out):
    import build_characters
    split_heroes()
    built = {name: build_characters.build(name, out) for name in HEROES}
    save_manifest(out, lambda manifest: manifest["characters"].update(built))


def main():
    parser = argparse.ArgumentParser(prog="wardrobe.py")
    parser.add_argument("--sculpt", default="")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--paint", default="")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--only", default="Worn,Robes,Heroes")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    every = lambda text: ["Worn", *clothes.ROBES] if text == "all" else [n for n in text.split(",") if n]
    if args.sculpt:
        sculpt_all(every(args.sculpt), args.draft)
    if args.paint:
        # Blender's own Python has no Pillow
        paint_all(every(args.paint))
    if args.out:
        out, wanted = args.out.resolve(), args.only.split(",")
        if "Worn" in wanted:
            armoury.export(["Worn"], out)
        if "Robes" in wanted:
            export_robes(out)
        if "Heroes" in wanted:
            export_heroes(out)


if __name__ == "__main__":
    main()
