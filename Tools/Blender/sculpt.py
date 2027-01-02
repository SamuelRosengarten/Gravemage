"""Sculpts a character of sculpted.py and bakes the raw maps that paintwork.py paints from.

    blender --background --python Tools/Blender/sculpt.py -- --only Drowned [--size 512] [--draft]

Writes Tools/Blender/baked/<Id>.npz, the low model for the game, and Tools/Blender/out/raw/<Id>.npz, which stays on this computer.
--draft skips the baking and is enough to judge forms. With --size as well it bakes the rough form, for a quick look at the paint. Uses the processor only: the graphics card belongs to the game.
"""

import argparse
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

import bossworks
import characters
import heroes_two_paint
import rpg_blender
from sculpted import BAKED, cells, fbm, nearest_on_path, perlin, ridge, step

RAW = Path(__file__).resolve().parent / "out" / "raw"


# Meshes as arrays

def make(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.asarray(verts, float).tolist() if isinstance(verts, np.ndarray) else verts, [], faces.tolist() if isinstance(faces, np.ndarray) else faces)
    mesh.update()
    item = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(item)
    return item


def modified(item, *modifiers):
    """The mesh after some modifiers, as a new mesh. The object is removed."""
    for kind, options in modifiers:
        modifier = item.modifiers.new(kind, kind)
        for key, value in options.items():
            setattr(modifier, key, value)
    mesh = bpy.data.meshes.new_from_object(item.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old = item.data
    bpy.data.objects.remove(item)
    bpy.data.meshes.remove(old)
    return mesh


def arrays(mesh):
    """Vertices and triangles."""
    mesh.calc_loop_triangles()
    verts = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", verts)
    faces = np.empty(len(mesh.loop_triangles) * 3, np.int32)
    mesh.loop_triangles.foreach_get("vertices", faces)
    return verts.reshape(-1, 3), faces.reshape(-1, 3)


def normals(verts, faces):
    a, b, c = (verts[faces[:, k]] for k in range(3))
    n = np.cross(b - a, c - a)
    total = np.stack([sum(np.bincount(faces[:, k], n[:, axis], len(verts)) for k in range(3)) for axis in range(3)], axis=1)
    return (total / np.maximum(np.linalg.norm(total, axis=1, keepdims=True), 1e-9)).astype(np.float32)


def relax(values, faces, rounds, strength=0.6):
    """Averages values of vertices with those of their neighbours."""
    a = np.concatenate([faces[:, 0], faces[:, 1], faces[:, 2], faces[:, 1], faces[:, 2], faces[:, 0]])
    b = np.concatenate([faces[:, 1], faces[:, 2], faces[:, 0], faces[:, 0], faces[:, 1], faces[:, 2]])
    count = np.maximum(np.bincount(a, minlength=len(values)), 1)[:, None]
    flat = values.reshape(len(values), -1)
    for _ in range(rounds):
        mean = np.stack([np.bincount(a, flat[b, k], len(flat)) for k in range(flat.shape[1])], axis=1) / count
        flat = flat + (mean - flat) * strength
    return flat.reshape(values.shape).astype(np.float32)


def area(verts, faces):
    a, b, c = (verts[faces[:, k]] for k in range(3))
    return float(np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2)


# Surfaces: how far a point stands out, in cm. What is smaller than a finger is left to paintwork.py.

def fibres(part, p, stretch):
    """Coordinates that are drawn out along the path of a part, or along its height."""
    if part["path"]:
        along, away, _ = nearest_on_path(part["path"], p)
        return away + np.array([1.0, 0.6, 0.3], np.float32) * (along / stretch / 1.2)[:, None]
    return p * np.array([1, 1, 1 / stretch], np.float32)


def skin(part, p, n):
    q = fibres(part, p, 3.5)
    return 0.42 * fbm(p, 7, 3, 3) - 0.34 * step(0.55, 1, ridge(q, 5.2, 11)) - 0.16 * step(0.5, 1, ridge(q, 2.4, 12)) + 0.12 * fbm(p, 1.6, 2, 13)


def bloated(part, p, n):
    """Skin about to split: smooth, with thick veins and a few blisters."""
    near, second, name = cells(p, 9.0, 5)
    blister = np.where(name > 0.72, np.clip(1 - near * 2.6, 0, 1) ** 0.6, 0)
    return 0.7 * fbm(p, 16, 2, 4) + 0.62 * step(0.62, 0.98, ridge(p + 5 * fbm(p, 14, 2, 8)[:, None], 17, 21)) + 0.85 * blister + 0.12 * fbm(p, 2.2, 2, 6)


def flesh(part, p, n):
    q = fibres(part, p, 5.0)
    return 0.55 * fbm(q, 2.6, 3, 31) - 0.5 * step(0.55, 1, ridge(q, 3.6, 32)) + 0.35 * fbm(p, 6, 2, 33)


def bone(part, p, n):
    q = fibres(part, p, 7.0)
    return 0.22 * fbm(p, 4, 3, 41) - 0.3 * step(0.7, 1, ridge(q, 3.4, 42)) - 0.2 * step(0.25, 0.0, cells(p, 2.6, 43)[0])


def cloth(part, p, n):
    q = fibres(part, p, 4.5)
    return 1.15 * fbm(q, 6.0, 2, 51) + 0.45 * fbm(p, 2.6, 3, 52) - 0.4 * step(0.6, 1, ridge(p, 7, 53))


def hair(part, p, n):
    q = fibres(part, p, 16.0)
    return 0.75 * fbm(q, 1.5, 2, 61) - 0.5 * step(0.45, 1, ridge(q, 2.2, 62))


def silk(part, p, n):
    q = fibres(part, p, 9.0)
    return 0.4 * fbm(q, 1.6, 2, 71) + 0.35 * step(0.5, 1, ridge(p, 5, 72)) + 0.5 * fbm(p, 7, 2, 73)


def egg(part, p, n):
    return 0.35 * fbm(p, 5, 2, 81) + 0.4 * step(0.6, 1, ridge(p, 8, 82)) - 0.12 * step(0.3, 0.05, cells(p, 1.8, 83)[0])


def chitin(part, p, n):
    q = fibres(part, p, 2.2)
    near, second, _ = cells(q, 3.0, 91)
    return 0.35 * fbm(p, 6, 2, 92) - 0.42 * step(0.16, 0.0, second - near) + 0.12 * fbm(p, 1.4, 2, 93)


def horn(part, p, n):
    q = fibres(part, p, 8.0)
    return 0.12 * fbm(q, 1.0, 2, 95) + 0.1 * fbm(p, 3, 2, 96)


def stone(part, p, n):
    near, second, _ = cells(p, 6.5, 97)
    return 0.7 * fbm(p, 7, 3, 98) - 0.5 * step(0.2, 0, second - near) - 0.35 * step(0.25, 0, cells(p, 2.4, 99)[0])


def rope(part, p, n):
    """Three strands around each other."""
    along, away, _ = nearest_on_path(part["path"], p)
    path = np.asarray(part["path"], np.float32)
    k = np.clip(np.searchsorted(np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]), along) - 1, 0, len(path) - 2)
    way = np.diff(path, axis=0)[k]
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-6)
    side = np.cross(way, np.array([0.31, 0.22, 0.92], np.float32))
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-6)
    turn = np.arctan2(np.einsum("ij,ij->i", away, np.cross(way, side)), np.einsum("ij,ij->i", away, side))
    size = part["rules"].get("thick", 1.6)
    return size * 0.32 * (np.abs(np.sin(1.5 * turn + along / size * 0.9)) - 0.6) + 0.08 * fbm(p, 0.9, 2, 101)


def metal(part, p, n):
    """Hammered, dented and pitted."""
    near, second, name = cells(p, 5.5, 105)
    return 0.16 * fbm(p, 8, 2, 106) - 0.24 * np.where(name > 0.6, np.clip(1 - near * 2.2, 0, 1), 0) - 0.12 * step(0.35, 0.75, fbm(p, 2.2, 3, 107))


def leather(part, p, n):
    return 0.2 * fbm(p, 4, 3, 111) - 0.2 * step(0.6, 1, ridge(p, 3.0, 112))


def wood(part, p, n):
    q = fibres(part, p, 9.0)
    return 0.35 * fbm(q, 1.6, 2, 115) - 0.4 * step(0.6, 1, ridge(q, 2.6, 116))


def smooth(part, p, n):
    return np.zeros(len(p), np.float32)


def mail(part, p, n):
    """Rings that hang in rows. A little larger than real ones, or nobody would see them."""
    row = p[:, 2] / 1.5
    turn = (np.arctan2(p[:, 1], p[:, 0] + 0.001) * np.maximum(6.0, np.linalg.norm(p[:, :2], axis=1) if not part["path"] else 6.0) / 1.7) + 0.5 * (np.floor(row) % 2)
    return 0.28 * np.sin(np.pi * (row % 1)) * np.abs(np.sin(np.pi * turn)) + 0.25 * fbm(p, 7, 2, 121) - 0.15


def chord(part):
    """The same part with a straight path: fibres along a bent one break at each of its joints."""
    return {**part, "path": [part["path"][0], part["path"][-1]] if part["path"] else None}


def robe(part, p, n):
    """Long soft folds, where cloth() is crumpled."""
    q = fibres(chord(part), p, 9.0)
    return 1.1 * fbm(q, 5.5, 1, 131) - 0.3 * step(0.6, 1, ridge(q, 7, 133, 1))


def hide(part, p, n):
    """Skin with somebody strong in it."""
    q = fibres(part, p, 4.0)
    return 0.26 * fbm(p, 6, 2, 135) - 0.26 * step(0.6, 1, ridge(q, 5.5, 136)) + 0.08 * fbm(p, 1.6, 2, 137)


def fur(part, p, n):
    q = fibres(chord(part), p, 9.0)
    return 0.95 * fbm(q, 1.9, 2, 141) - 0.6 * step(0.5, 1, ridge(q, 2.6, 142))


SURFACES = {f.__name__: f for f in (robe, hide, fur, skin, bloated, flesh, bone, cloth, hair, silk, egg, chitin, horn, stone, rope, metal, leather, wood, mail, smooth)}


def bark(part, p, n):
    """Dead bark: furrows along the wood, plates between them, and the plates have cracked across."""
    q = fibres(part, p, 6.0)
    furrow = step(0.42, 0.95, ridge(q, 4.2, 151))
    return 0.55 * fbm(q, 3.0, 3, 152) - 0.85 * furrow - 0.3 * step(0.62, 1, ridge(p, 5.0, 153)) * (1 - furrow) + 0.3 * fbm(p, 9, 2, 154)


SURFACES["bark"] = bark


# Of the heroes and their clothes, see anatomy.py. Large folds and muscles are in the parts themselves, here is only what lies on them.

def wool(part, p, n):
    q = fibres(chord(part), p, 6.0)
    return 0.36 * fbm(q, 4.6, 1, 161) + 0.07 * fbm(p, 1.7, 2, 162) - 0.26 * step(0.68, 1, ridge(q, 6.0, 163, 1))


def cured(part, p, n):
    """Leather that was wet and dried by a fire too often."""
    near, second, _ = cells(p + 0.8 * fbm(p, 3, 2, 165)[:, None], 2.6, 166)
    dry = step(-0.15, 0.2, fbm(p, 8, 2, 167))
    return 0.16 * fbm(p, 4, 2, 168) - 0.07 * dry * step(0.13, 0.02, second - near) - 0.18 * step(0.72, 1, ridge(p, 5.5, 169, 1))


def plate(part, p, n):
    """Forged flat and even. What is not even are the blows it has taken."""
    near, _, name = cells(p, 6.5, 171)
    cut = step(0.90, 0.99, ridge(p * np.array([0.5, 1.2, 1.0], np.float32), 9.0, 172, 1)) * step(0.0, 0.2, fbm(p, 9, 2, 173))
    return 0.07 * fbm(p, 9, 2, 174) - 0.22 * np.where(name > 0.70, np.clip(1 - near * 2.3, 0, 1) ** 1.5, 0) - 0.16 * cut


def living(part, p, n):
    q = fibres(part, p, 4.0)
    return 0.09 * fbm(p, 4, 2, 176) + 0.045 * fbm(p, 1.1, 2, 177) - 0.09 * step(0.72, 1, ridge(q, 3.4, 178))


def locks(part, p, n):
    q = fibres(chord(part), p, 14.0)
    return 0.42 * fbm(q, 1.2, 2, 179) - 0.34 * step(0.5, 1, ridge(q, 1.7, 180))


SURFACES.update(locks=locks, wool=wool, cured=cured, plate=plate, living=living)
SURFACES.update(bossworks.surfaces(sys.modules[__name__]))
SURFACES.update(heroes_two_paint.surfaces(sys.modules[__name__]))


def surface(fig, part, p, n):
    """Blood, eyes and whatever else has no grain stays smooth. The skin of a giant has larger veins and folds."""
    grain = fig.grain
    small = {**part, "path": [tuple(c / grain for c in q) for q in part["path"]] if part["path"] else None, "rules": {**part["rules"], "thick": part["rules"].get("thick", 1.6) / grain}}
    return (SURFACES.get(part["paint"], smooth)(small, p / grain, n) * part["detail"] * grain ** 0.75).astype(np.float32)


# From cages to the two models

def pressed(fig, verts, faces, fuse):
    """The marks of the thumbs, on one skin."""
    for at, radius, depth, way, only in fig.presses:
        if only and only != fuse:
            continue
        r = np.linalg.norm((verts - np.array(at, np.float32)) / np.array(radius, np.float32), axis=1)
        near = r < 1
        if near.any():
            push = (1 - r[near] ** 2) ** 2 * depth
            n = normals(verts, faces)[near] if way is None else np.asarray(way, np.float32) * -1 / np.linalg.norm(way)
            verts[near] -= n * push[:, None]
    return verts


def gashed(fig, p, fuse, height):
    for cut in fig.gashes:
        if cut["only"] and cut["only"] != fuse:
            continue
        _, away, share = nearest_on_path(cut["points"], p)
        r = np.linalg.norm(away, axis=1) / (cut["width"] * (0.35 + 0.65 * np.sin(np.pi * np.clip(share, 0, 1))))
        height = height + np.where((share > -0.02) & (share < 1.02), 0.45 * cut["depth"] * np.exp(-((r - 1.25) / 0.35) ** 2) - cut["depth"] * step(1.0, 0.35, r), 0)
    return height


def finest(size):
    """Subdivision steps from a cage face of this size down to the detail of a sculpture."""
    return max(0, min(4, math.ceil(math.log2(max(size, 1e-3)))))


def skins(fig, voxel):
    """Grown together parts: one high mesh per group, with the part that each vertex came from."""
    for fuse in dict.fromkeys(part["fuse"] for part in fig.parts if part["fuse"]):
        members = [i for i, part in enumerate(fig.parts) if part["fuse"] == fuse]
        verts, faces, owner = [], [], []
        for index in members:
            part = fig.parts[index]
            v, f = arrays(modified(make("cage", part["verts"], part["faces"]), ("SUBSURF", dict(levels=part["sub"], render_levels=part["sub"]))))
            offset = sum(len(k) for k in verts)
            verts.append(v)
            faces.append(f + offset)
            owner += [index] * len(f)
        v, f = np.concatenate(verts), np.concatenate(faces)
        tree = BVHTree.FromPolygons(v.tolist(), f.tolist())
        # Hands and faces are worked finer than the rest, where a figure asks for it
        small = voxel * getattr(fig, "fine", {}).get(fuse, 1.0)
        v, f = arrays(modified(make("skin", v, f), ("REMESH", dict(mode="VOXEL", voxel_size=small, adaptivity=0.0))))
        v = relax(v, f, getattr(fig, "melt", 6))
        found = np.array([owner[tree.find_nearest(p)[2]] for p in v.tolist()], np.int32)
        v = pressed(fig, v, f, fuse)
        n = normals(v, f)
        height = np.zeros(len(v), np.float32)
        for index in members:
            chosen = found == index
            if chosen.any():
                part = fig.parts[index]
                height[chosen] = surface(fig, part, v[chosen], n[chosen])
        # Two surfaces that meet must not leave a cliff
        height = relax(height, f, 2)
        height = gashed(fig, v, fuse, height)
        yield fuse, v + n * height[:, None], f, found, height


def pieces(fig, voxel):
    for index, part in enumerate(fig.parts):
        if part["fuse"]:
            continue
        v = np.array(part["verts"], np.float32)
        longest = np.median([np.linalg.norm(v[a] - v[b]) for face in part["faces"] for a, b in zip(face, face[1:] + face[:1])])
        levels = min(5, part["sub"] + finest(longest / 2 ** part["sub"] / (voxel * 1.5)))
        steps = [("SUBSURF", dict(levels=part["sub"], render_levels=part["sub"]))] if part["sub"] else []
        if part["rules"].get("bevel"):
            steps = [("BEVEL", dict(width=part["rules"]["bevel"], segments=2, limit_method="ANGLE", angle_limit=0.6))]
        steps.append(("SUBSURF", dict(levels=levels - part["sub"], render_levels=levels - part["sub"], subdivision_type="SIMPLE")))
        v, f = arrays(modified(make("piece", part["verts"], part["faces"]), *steps))
        v = pressed(fig, v, f, part["group"] or "-") if part["group"] else v
        n = normals(v, f)
        height = surface(fig, part, v, n)
        yield index, v + n * height[:, None], f, np.full(len(v), index, np.int32), height


def curvature(verts, faces, size):
    """About -1 in creases and 1 on edges, seen over two distances."""
    n = normals(verts, faces)
    near, far = relax(verts, faces, 3), relax(verts, faces, 14)
    curve = (np.einsum("ij,ij->i", verts - near, n) * 5 + np.einsum("ij,ij->i", verts - far, n) * 1.6) / size
    # A thin limb is round everywhere. That is no edge, so only what differs from its surroundings counts.
    return np.clip(curve - 0.85 * relax(np.clip(curve, -1.5, 1.5), faces, 24), -1, 1)


def raise_models(fig, budget, voxel):
    """High model as arrays, and the low one as a Blender object with its weights."""
    high = dict(verts=[], faces=[], part=[], height=[], curve=[])
    lows, offset = [], 0
    everything = [*skins(fig, voxel), *pieces(fig, voxel)]
    worth = [max(1.0, area(v, f)) ** 0.8 * (1.0 if isinstance(key, str) else fig.parts[key]["share"]) for key, v, f, _, _ in everything]
    for (key, v, f, owner, height), value in zip(everything, worth):
        wanted = max(10, budget * value / sum(worth))
        low = modified(make("low", v, f), ("DECIMATE", dict(ratio=min(1.0, wanted / len(f)), use_collapse_triangulate=True)))
        lows.append((key, *arrays(low)))
        high["verts"].append(v)
        high["faces"].append(f + offset)
        high["part"].append(owner)
        high["height"].append(height)
        high["curve"].append(curvature(v, f, voxel))
        offset += len(v)
    high = {name: np.concatenate(items) for name, items in high.items()}

    names = [b for b, _, _ in fig.bones]
    verts, faces, weights, offset = [], [], [], 0
    for key, v, f in lows:
        share = np.zeros((len(v), len(names)), np.float32)
        if isinstance(key, str):
            members = [(i, part) for i, part in enumerate(fig.parts) if part["fuse"] == key]
            points = [p for _, part in members for p in part["verts"]]
            polygons, owner, start = [], [], 0
            for index, part in members:
                polygons += [tuple(i + start for i in face) for face in part["faces"]]
                owner += [index] * len(part["faces"])
                start += len(part["verts"])
            tree = BVHTree.FromPolygons(points, polygons)
            found = np.array([owner[tree.find_nearest(p)[2]] for p in v.tolist()])
        else:
            found = np.full(len(v), key)
        for index in set(found.tolist()):
            chosen = np.nonzero(found == index)[0]
            for i, pairs in zip(chosen, fig.weigh(index, v[chosen].tolist())):
                for bone_name, amount in pairs:
                    share[i, names.index(bone_name)] += amount
        if isinstance(key, str):
            share = relax(share, f, 5, 0.7)
        verts.append(v)
        faces.append(f + offset)
        weights.append(share)
        offset += len(v)
    low = make("Low", np.concatenate(verts), np.concatenate(faces))
    return high, low, np.concatenate(weights)


def unwrap(low):
    bpy.ops.object.select_all(action="DESELECT")
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    for polygon in low.data.polygons:
        polygon.use_smooth = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(72), island_margin=0.0015, area_weight=0.0)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=0.0012, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    uvs = np.empty(len(low.data.loops) * 2, np.float32)
    low.data.uv_layers.active.data.foreach_get("uv", uvs)
    return uvs.reshape(-1, 3, 2)


# Baking

def bake(high, low, size, reach):
    """Raw maps of the texels that are covered: index, position, both normals, occlusion, curvature and height."""
    started = time.time()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    scene.world = bpy.data.worlds.new("World")
    item = make("High", high["verts"], high["faces"])
    item.data.polygons.foreach_set("use_smooth", np.ones(len(item.data.polygons), bool))
    raw = item.data.attributes.new("raw", "FLOAT_COLOR", "POINT")
    raw.data.foreach_set("color", np.stack([high["curve"], high["height"], high["height"] * 0, high["height"] * 0 + 1], axis=1).astype(np.float32).ravel())

    # One number per face, so that nothing is mixed where two parts meet
    owner = item.data.attributes.new("owner", "FLOAT", "FACE")
    owner.data.foreach_set("value", high["part"][high["faces"][:, 0]].astype(np.float32))

    material = bpy.data.materials.new("Raw")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    emission, output = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeOutputMaterial")
    links.new(emission.outputs[0], output.inputs["Surface"])
    place, attribute = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeAttribute")
    attribute.attribute_name = "raw"
    item.data.materials.append(material)

    target = bpy.data.materials.new("Target")
    target.use_nodes = True
    picture = target.node_tree.nodes.new("ShaderNodeTexImage")
    target.node_tree.nodes.active = picture
    low.data.materials.clear()
    low.data.materials.append(target)

    settings = scene.render.bake
    settings.use_selected_to_active, settings.use_clear, settings.margin = True, False, 0
    settings.cage_extrusion, settings.max_ray_distance = reach, reach * 2.5
    settings.normal_r, settings.normal_g, settings.normal_b = "POS_X", "NEG_Y", "POS_Z"
    bpy.ops.object.select_all(action="DESELECT")
    item.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low

    def run(name, kind, samples=1, **options):
        image = bpy.data.images.new(name, size, size, alpha=False, float_buffer=True, is_data=True)
        empty = np.full(size * size * 4, -9999.0, np.float32)
        image.pixels.foreach_set(empty)
        picture.image = image
        scene.cycles.samples = samples
        bpy.ops.object.bake(type=kind, **options)
        values = np.empty(size * size * 4, np.float32)
        image.pixels.foreach_get(values)
        bpy.data.images.remove(image)
        # Row 0 is the lowest in Blender and the highest in a picture
        return values.reshape(size, size, 4)[::-1, :, :3].reshape(-1, 3)

    links.new(place.outputs["Position"], emission.inputs["Color"])
    position = run("position", "EMIT")
    inside = np.nonzero(position[:, 0] > -9000)[0]
    links.new(attribute.outputs["Color"], emission.inputs["Color"])
    values = run("raw", "EMIT")[inside]
    attribute.attribute_name = "owner"
    links.new(attribute.outputs["Fac"], emission.inputs["Color"])
    part = np.clip(np.rint(run("owner", "EMIT")[inside, 0]), 0, high["part"].max()).astype(np.int16)
    tangent = run("tangent", "NORMAL", normal_space="TANGENT")[inside]
    world = run("object", "NORMAL", normal_space="OBJECT")[inside]
    scene.world.light_settings.distance = max(v for v in low.dimensions) * 0.22
    sky = run("sky", "AO", samples=24)[inside, 0]
    position = position[inside]
    print(f"baked {len(inside) / size / size:.0%} of {size} px in {time.time() - started:.0f} s")

    # The object space normal was written with the green channel of the game
    world = world * 2 - 1
    world[:, 1] *= -1
    return dict(size=size, index=inside.astype(np.int32), position=position.astype(np.float32), tangent=(tangent * 2 - 1).astype(np.float16), normal=world.astype(np.float16),
                sky=sky.astype(np.float16), curve=values[:, 0].astype(np.float16), height=values[:, 1].astype(np.float16), part=part)


def sculpt(name, size, draft):
    started = time.time()
    rpg_blender.reset_scene()
    fig, budget, texture, voxel = characters.sculpture(name)
    high, low, weights = raise_models(fig, budget, voxel * (1.6 if draft else 1.0))
    uvs = unwrap(low)
    verts, faces = arrays(low.data)
    order = np.argsort(-weights, axis=1)[:, :4]
    shares = np.take_along_axis(weights, order, axis=1)
    shares = np.where(shares < 0.02, 0, shares)
    shares = np.round(shares / shares.sum(axis=1, keepdims=True) * 255).astype(np.uint8)
    BAKED.mkdir(exist_ok=True)
    np.savez_compressed(BAKED / f"{name}.npz", verts=verts.astype(np.float32), faces=faces, uvs=uvs.astype(np.float32), weight_bones=order.astype(np.uint8), weight_shares=shares,
                        bones=np.array([b for b, _, _ in fig.bones]))
    print(f"{name}: high {len(high['faces'])} faces, low {len(faces)}, {len(fig.parts)} parts, {time.time() - started:.0f} s")
    if not draft or size:
        RAW.mkdir(parents=True, exist_ok=True)
        np.savez(RAW / f"{name}.npz", **bake(high, low, size or texture, voxel * 5))
        print(f"{name}: {time.time() - started:.0f} s in all")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", required=True)
    parser.add_argument("--size", type=int, default=0, help="texels per side, else what the character asks for")
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    for name in args.only.split(","):
        sculpt(name, args.size, args.draft)


if __name__ == "__main__":
    main()
