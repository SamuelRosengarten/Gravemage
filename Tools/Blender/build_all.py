"""Generates every model and animation of the game as FBX files.

    blender --background --python Tools/Blender/build_all.py -- --out Tools/Blender/out [--only Mage,Forest,Snow_Pine]

--only takes character ids, themes and <Theme>_<Prop> names. Needs Blender 4.x or 5.x and no add-ons besides the bundled
FBX exporter. Then import the result with Tools/Unreal/import_assets.py.
"""

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# Blender would otherwise leave __pycache__ folders in the repository.
sys.dont_write_bytecode = True

try:
    import bpy
except ImportError:
    sys.exit("Run this with Blender: blender --background --python Tools/Blender/build_all.py -- --out <dir>")

import animations
import characters
import props
import rpg_blender


def build_character(name, out):
    rpg_blender.reset_scene()
    model, rig = characters.build(name)
    armature = rpg_blender.make_armature(model)
    mesh = rpg_blender.make_mesh(model, f"SK_{name}")
    rpg_blender.bind(mesh, armature, model)

    folder = out / "Characters" / name
    files = [folder / f"SK_{name}.fbx"]
    rpg_blender.export(files[0], [armature, mesh])
    for action in animations.actions(rig):
        rpg_blender.key_action(armature, model, rig, action)
        files.append(folder / f"A_{name}_{action}.fbx")
        rpg_blender.export(files[-1], [armature], animated=True)
        rpg_blender.rest_pose(armature)
    entry = {"mesh": files[0].relative_to(out).as_posix(), "animations": {a: f.relative_to(out).as_posix() for a, f in zip(animations.actions(rig), files[1:])}}
    return model, files, entry


def build_prop(theme, prop, out):
    rpg_blender.reset_scene()
    model = props.build(theme, prop)
    name = f"SM_{theme}_{prop}"
    items = [rpg_blender.make_mesh(model, name)] + rpg_blender.make_colliders(model, name)
    path = out / "Environment" / theme / f"{name}.fbx"
    rpg_blender.export(path, items)
    return model, [path], {"mesh": path.relative_to(out).as_posix(), "blocks": bool(model.colliders)}


def select_jobs(only):
    # Characters and the first zone come first, so that an interrupted run is already useful.
    jobs = [("characters", name, None) for name in characters.CHARACTERS]
    jobs += [("props", theme, prop) for theme, table in props.THEMES.items() for prop in table]
    if not only:
        return jobs
    wanted = {name.strip().lower() for name in only.split(",") if name.strip()}
    known = set()
    chosen = []
    for job in jobs:
        kind, first, second = job
        names = {first.lower()} | ({f"{first}_{second}".lower()} if second else set())
        known |= names
        if names & wanted:
            chosen.append(job)
    unknown = wanted - known
    if unknown:
        sys.exit(f"Unknown name in --only: {', '.join(sorted(unknown))}")
    return chosen


def write_manifest(path, built):
    """Adds to the manifest of earlier runs, so that --only does not lose the rest."""
    manifest = {"characters": {}, "props": {}}
    if path.is_file():
        try:
            manifest.update(json.loads(path.read_text(encoding="utf-8")))
        except ValueError:
            print(f"WARNING {path} was not valid and is written again")
    for kind, name, entry in built:
        manifest[kind][name] = entry
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(prog="build_all.py")
    parser.add_argument("--out", required=True, type=Path, help="output folder")
    parser.add_argument("--only", help="comma-separated character ids, themes or <Theme>_<Prop> names")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    jobs = select_jobs(args.only)
    built, failed, size, triangles, start = [], [], 0, 0, time.time()
    print(f"Blender {bpy.app.version_string}: building {len(jobs)} models into {out}")

    for index, (kind, first, second) in enumerate(jobs, 1):
        name = f"{first}_{second}" if second else first
        try:
            model, files, entry = build_character(first, out) if kind == "characters" else build_prop(first, second, out)
        except Exception as error:  # One broken model must not stop the others.
            traceback.print_exc()
            failed.append(f"{name}: {error}")
            continue
        built.append((kind, name, entry))
        triangles += model.triangles()
        size += sum(f.stat().st_size for f in files)
        print(f"[{index}/{len(jobs)}] {name}: {model.triangles()} triangles, {len(files)} file(s)")

    write_manifest(out / "manifest.json", built)
    print(f"\nBuilt {len(built)} of {len(jobs)} models, {triangles} triangles, {size / 1048576:.1f} MB in {time.time() - start:.0f} s")
    for line in failed:
        print(f"FAILED {line}")
    sys.exit(1 if failed else 0)


main()
