"""Makes the painted things that have no bones: the weapons of arms.py and staffs.py, their halves for the forge (halves.py), the anvil of smithy.py and the gore of butchery.py.

    blender --background --python Tools/Blender/armoury.py -- --sculpt Greatswords [--draft]
    python Tools/Blender/armoury.py --paint Greatswords,Shields,Daggers,Gore
    blender --background --python Tools/Blender/armoury.py -- --out Tools/Blender/out [--only Gore]

The same way as the characters of sculpted.py, with the same sculpt.py and paintwork.py. A set is a family of things that share one
texture. Each thing is built on its own around its grip, then all of them stand in a lattice, far enough apart not to shade each other.
The first two steps leave their results in Tools/Blender/baked. The third writes one FBX for each thing and adds the sets to manifest.json,
for Tools/Unreal/import_assets.py. armoury_sheet.py shows them.
"""

import argparse
import copy
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import numpy as np

import arms
import bells
import butchery
import halves
import landmarks
import scythes
import smithy
import spoils
import staffs
import strawman
import weapons_two
from sculpted import BAKED, Sculpted, cells, fbm, ridge, step


class Set:
    """Things that share a texture. things: name of the mesh: (builder, triangles, lies flat in the hand)."""

    def __init__(self, folder, things, texels, finest, spacing, columns, grain, cluster, palette, pairs=False):
        self.folder, self.things, self.texels, self.finest = folder, things, texels, finest
        self.spacing, self.columns, self.grain, self.cluster, self.palette = spacing, columns, grain, cluster, palette
        # Grips stand behind the heads of the same number
        self.pairs = pairs

    def place(self, index, thing):
        """Where a thing stands in the lattice."""
        names = [n for n in self.things if ("_Grip" in n) == ("_Grip" in thing)] if self.pairs else None
        index = names.index(thing) if names else index
        return (-95.0 if names and "_Grip" in thing else 0.0, self.spacing[0] * (index % self.columns), self.spacing[1] * (index // self.columns))


SETS = {
    "Greatswords": Set("/Game/Weapons", arms.GREATSWORDS, 1024, 0.30, (78, 62), 3, 0.85, 0.75, 256),
    "Shields": Set("/Game/Weapons", arms.SHIELDS, 1024, 0.32, (92, 106), 4, 0.85, 0.75, 256),
    "Daggers": Set("/Game/Weapons", arms.DAGGERS, 1024, 0.17, (34, 30), 4, 0.55, 0.5, 256),
    "Staffs": Set("/Game/Weapons", staffs.STAFFS, 1024, 0.32, (92, 66), 3, 0.85, 0.75, 256),
    "Wands": Set("/Game/Weapons", staffs.WANDS, 1024, 0.30, (84, 72), 3, 0.85, 0.75, 256),
    "Scythes": Set("/Game/Weapons", scythes.SCYTHES, 1024, 0.32, (104, 60), 3, 0.85, 0.75, 256),
    "Bells": Set("/Game/Weapons", bells.BELLS, 1024, 0.30, (66, 66), 3, 0.85, 0.75, 256),
    "GreatswordHalves": Set("/Game/Weapons", halves.GREATSWORDS, 1024, 0.27, (78, 62), 3, 0.85, 0.42, 256, True),
    "ShieldHalves": Set("/Game/Weapons", halves.SHIELDS, 1024, 0.30, (92, 106), 4, 0.85, 0.42, 256),
    "DaggerHalves": Set("/Game/Weapons", halves.DAGGERS, 1024, 0.15, (34, 30), 4, 0.55, 0.26, 256, True),
    "StaffHalves": Set("/Game/Weapons", halves.STAFFS, 1024, 0.30, (92, 66), 3, 0.85, 0.42, 256, True),
    "WandHalves": Set("/Game/Weapons", halves.WANDS, 1024, 0.28, (84, 72), 3, 0.85, 0.42, 256, True),
    "ScytheHalves": Set("/Game/Weapons", halves.SCYTHES, 2048, 0.28, (104, 60), 3, 0.85, 0.42, 256, True),
    "BellHalves": Set("/Game/Weapons", halves.BELLS, 2048, 0.27, (66, 66), 3, 0.85, 0.42, 256, True),
    "Pieces": Set("/Game/Weapons", spoils.PIECES, 1024, 0.13, (27, 27), 5, 0.42, 0.24, 256),
    "Hearts": Set("/Game/Weapons", spoils.HEARTS, 512, 0.13, (27, 27), 3, 0.42, 0.24, 256),
    "Straw": Set("/Game/Weapons", strawman.THINGS, 1024, 0.46, (130, 190), 3, 0.9, 0.6, 256),
    "Forge": Set("/Game/Weapons", smithy.FORGE, 1024, 0.42, (200, 105), 1, 0.9, 0.8, 256),
    "Landmarks": Set("/Game/Environment/Landmark", landmarks.THINGS, 1024, 0.42, (150, 190), 2, 0.9, 0.8, 256),
    "Gore": Set("/Game/Gore", butchery.GORE, 512, 0.34, (62, 74), 3, 0.7, 0.7, 128),
}

SETS.update(weapons_two.sets(Set))


def shifted(part, origin):
    """The part at its place in the lattice. Rules that are functions of a point go on seeing it around the grip."""
    def there(value):
        return (lambda q, f=value: f(q - np.array(origin, np.float32))) if callable(value) else value
    move = lambda points: [tuple(a + b for a, b in zip(p, origin)) for p in points]
    rules = {k: [(there(f), *rest) for f, *rest in v] if k in ("carve", "marks") else there(v) for k, v in part["rules"].items()}
    return {**part, "verts": move(part["verts"]), "path": move(part["path"]) if part["path"] else None, "rules": rules, "bone": "root"}


def assemble(name):
    """The whole set as one figure, and for each thing (name, origin, its own figure, number of its first part, triangles)."""
    chosen = SETS[name]
    whole, things = Sculpted(name), []
    whole.grain, whole.palette, whole.bones = chosen.grain, chosen.palette, [("root", (0.0, 0.0, 0.0), None)]
    for index, (thing, (builder, triangles, flat)) in enumerate(chosen.things.items()):
        origin = chosen.place(index, thing)
        figure = Sculpted(thing)
        figure.grain, figure.bones = chosen.grain, whole.bones
        builder(figure)
        put = lambda p: tuple(a + b for a, b in zip(p, origin))
        figure.parts = [shifted(part, origin) for part in figure.parts]
        for part in figure.parts:
            part["rules"]["flat"] = flat
            part["fuse"] = part["fuse"] and f"{thing} {part['fuse']}"
            part["group"] = part["group"] and f"{thing} {part['group']}"
        figure.presses = [(put(p), radius, depth, way, only and f"{thing} {only}") for p, radius, depth, way, only in figure.presses]
        figure.gashes = [{**cut, "points": [put(p) for p in cut["points"]], "only": cut["only"] and f"{thing} {cut['only']}"} for cut in figure.gashes]
        figure.stains = [(put(p), radius, amount) for p, radius, amount in figure.stains]
        things.append((thing, origin, figure, len(whole.parts), triangles))
        whole.parts += figure.parts
        whole.gashes += figure.gashes
        whole.stains += figure.stains
    return whole, things


# Sculpting. Only in Blender.

def set_up_sculpture(sculpt):
    plain = sculpt.surface

    def surface(fig, part, p, n):
        """As before, and then what is cut into it or stands out. carve is a list of (where, height in cm)."""
        height = plain(fig, part, p, n)
        for where, amount in part["rules"].get("carve", ()):
            height = height + amount * np.clip(where(p), 0, 1).astype(np.float32)
        return height.astype(np.float32)

    def rough_ice(part, p, n):
        q = sculpt.fibres(part, p, 3)
        return 0.5 * fbm(q, 4, 2, 551) - 0.3 * step(0.7, 1, ridge(p, 10, 552))

    def rough_bark(part, p, n):
        q = sculpt.fibres(part, p, 6)
        return 0.75 * fbm(q, 3.2, 2, 553) - 0.85 * step(0.5, 1, ridge(q, 4.2, 554, 2)) + 0.2 * fbm(p, 1.6, 2, 555)

    def slate(part, p, n):
        return 0.45 * fbm(p, 9, 3, 556) - 0.7 * step(0.90, 0.99, ridge(p, 17, 557, 1)) - 0.22 * step(0.30, 0.1, cells(p, 3.4, 558)[0])

    def muscle(part, p, n):
        q = sculpt.fibres(part, p, 6)
        return 0.45 * fbm(q, 3.4, 2, 559) - 0.55 * step(0.6, 1, ridge(q, 4.8, 560, 1))

    def tubes(part, p, n):
        return 0.16 * fbm(p, 5, 2, 561)

    sculpt.surface = surface
    sculpt.SURFACES.update(ice=rough_ice, bark=rough_bark, grave=slate, raw=muscle, bowel=tubes)


def forge(name, draft):
    import sculpt
    import rpg_blender
    started = time.time()
    rpg_blender.reset_scene()
    set_up_sculpture(sculpt)
    chosen = SETS[name]
    _, things = assemble(name)
    voxel = chosen.finest * (1.6 if draft else 1.0)
    highs, lows, owners, count, base = [], [], [], 0, 0
    for number, (thing, _, figure, first, triangles) in enumerate(things):
        high, low, _ = sculpt.raise_models(figure, triangles, voxel)
        high["part"] = high["part"] + first
        high["faces"] = high["faces"] + count
        count += len(high["verts"])
        highs.append(high)
        verts, faces = sculpt.arrays(low.data)
        sculpt.bpy.data.objects.remove(low)
        lows.append((verts, faces + base))
        base += len(verts)
        owners += [number] * len(faces)
        span = verts.max(axis=0) - verts.min(axis=0)
        print(f"{thing}: {len(faces)} triangles, {len(high['faces'])} sculpted, {span[0]:.0f} x {span[1]:.0f} x {span[2]:.0f} cm, x up to {verts[:, 0].max():.0f}")
    low = sculpt.make("Low", np.concatenate([v for v, _ in lows]), np.concatenate([f for _, f in lows]))
    uvs = sculpt.unwrap(low)
    verts, faces = sculpt.arrays(low.data)
    BAKED.mkdir(exist_ok=True)
    np.savez_compressed(BAKED / f"{name}.npz", verts=verts.astype(np.float32), faces=faces, uvs=uvs.astype(np.float32), owner=np.array(owners, np.uint8),
                        names=np.array([t[0] for t in things]), origins=np.array([t[1] for t in things], np.float32))
    print(f"{name}: {len(faces)} triangles in all, {time.time() - started:.0f} s")
    if not draft:
        high = {key: np.concatenate([h[key] for h in highs]) for key in highs[0]}
        sculpt.RAW.mkdir(parents=True, exist_ok=True)
        np.savez(sculpt.RAW / f"{name}.npz", **sculpt.bake(high, low, chosen.texels, chosen.finest * 5))
        print(f"{name}: {time.time() - started:.0f} s in all")


def load(name):
    """Each thing of a baked set as (name, vertices around its grip, triangles, texture coordinates of their corners)."""
    with np.load(BAKED / f"{name}.npz") as data:
        kept = {key: data[key] for key in data.files}
    for number, thing in enumerate(kept["names"].tolist()):
        mine = kept["owner"] == number
        used, faces = np.unique(kept["faces"][mine], return_inverse=True)
        yield str(thing), kept["verts"][used] - kept["origins"][number], faces.reshape(-1, 3), kept["uvs"][mine]


def make_mesh(thing, verts, faces, uvs, material):
    import bpy
    mesh = bpy.data.meshes.new(thing)
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", uvs.ravel())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    mesh.materials.append(material)
    mesh.update()
    item = bpy.data.objects.new(thing, mesh)
    bpy.context.collection.objects.link(item)
    return item


def export(names, out):
    import bpy
    import rpg_blender
    built = {}
    for name in names:
        rpg_blender.reset_scene()
        folder = out / "Armoury" / name
        folder.mkdir(parents=True, exist_ok=True)
        material = bpy.data.materials.new("Painted")
        entry = {"folder": SETS[name].folder, "textures": {}, "meshes": []}
        for thing, verts, faces, uvs in load(name):
            rpg_blender.export(folder / f"{thing}.fbx", [make_mesh(thing, verts, faces, uvs, material)])
            entry["meshes"].append(f"Armoury/{name}/{thing}.fbx")
        for kind in "DNM":
            entry["textures"][kind] = f"Armoury/{name}/T_{name}_{kind}.png"
            shutil.copyfile(BAKED / f"T_{name}_{kind}.png", folder / f"T_{name}_{kind}.png")
        built[name] = entry
        print(f"{name}: {len(entry['meshes'])} meshes")
    path = out / "manifest.json"
    manifest = {"characters": {}, "props": {}}
    if path.is_file():
        manifest.update(json.loads(path.read_text(encoding="utf-8")))
    manifest.setdefault("sets", {}).update(built)
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(prog="armoury.py")
    parser.add_argument("--sculpt", default="")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--paint", default="")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--only", default="")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    for name in filter(None, args.sculpt.split(",")):
        forge(name, args.draft)
    if args.paint:
        # Blender's own Python has no Pillow
        import armoury_paint
        for name in args.paint.split(","):
            print(armoury_paint.paint(name))
    if args.out:
        export([n for n in args.only.split(",") if n] or list(SETS), args.out.resolve())


if __name__ == "__main__":
    main()
