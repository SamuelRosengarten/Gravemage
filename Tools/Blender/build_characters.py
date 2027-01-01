"""Exports the characters of the new standard, see sculpted.py, for Tools/Unreal/import_assets.py.

    blender --background --python Tools/Blender/build_characters.py -- --out Tools/Blender/out [--only Drowned,Broodling]

Needs what sculpt.py and paintwork.py left in Tools/Blender/baked, which is in the repository. Adds to the manifest of build_all.py,
with the textures of each character.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import bpy
import numpy as np

import animations
import characters
import rpg_blender
from sculpted import BAKED


def make_mesh(model, name):
    """The low model with its unwrapped texture coordinates. rpg_blender.make_mesh is for painted vertices."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(model.verts, [], model.faces)
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", model.uvs.ravel())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    mesh.materials.append(bpy.data.materials.get("Painted") or bpy.data.materials.new("Painted"))
    mesh.update()
    item = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(item)
    return item


def build(name, out):
    rpg_blender.reset_scene()
    model, rig = characters.build(name)
    armature = rpg_blender.make_armature(model)
    mesh = make_mesh(model, f"SK_{name}")
    rpg_blender.bind(mesh, armature, model)
    folder = out / "Characters" / name
    entry = {"mesh": f"Characters/{name}/SK_{name}.fbx", "animations": {}, "textures": {}}
    rpg_blender.export(out / entry["mesh"], [armature, mesh])
    for action in animations.actions(rig):
        entry["animations"][action] = f"Characters/{name}/A_{name}_{action}.fbx"
        rpg_blender.key_action(armature, model, rig, action)
        rpg_blender.export(out / entry["animations"][action], [armature], animated=True)
        rpg_blender.rest_pose(armature)
    for kind in "DNM":
        entry["textures"][kind] = f"Characters/{name}/T_{name}_{kind}.png"
        shutil.copyfile(BAKED / f"T_{name}_{kind}.png", folder / f"T_{name}_{kind}.png")
    print(f"{name}: {model.triangles()} triangles, {len(model.bones)} bones, {len(entry['animations'])} clips")
    return entry


def main():
    parser = argparse.ArgumentParser(prog="build_characters.py")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--only", default="")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = args.out.resolve()
    wanted = [n for n in args.only.split(",") if n] or list(characters.SCULPTED)
    built = {name: build(name, out) for name in wanted}
    path = out / "manifest.json"
    manifest = {"characters": {}, "props": {}}
    if path.is_file():
        manifest.update(json.loads(path.read_text(encoding="utf-8")))
    manifest["characters"].update(built)
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
