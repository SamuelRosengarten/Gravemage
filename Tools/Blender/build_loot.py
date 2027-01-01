"""Builds the loot models for the game, or renders all of them in one picture.

    blender --background --python Tools/Blender/build_loot.py -- --out Tools/Blender/out/Loot
    blender --background --python Tools/Blender/build_loot.py -- --preview loot.png [--pixels] [--only Hat]

The first form writes one FBX per model, manifest.json and materials.json, and checks that the table in RPGLootStyle.h
names a model for every item. --pixels renders the picture as coarse as the game does, --only shows a few models larger.
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import bmesh
import bpy

import loot
import rpg_blender

# build_courtyard.py runs when it is imported. Without options it only sets up a scene, which is thrown away.
arguments, sys.argv = sys.argv, ["build_courtyard.py", "--"]
import build_courtyard
sys.argv = arguments

METRE = 0.01
RARITIES = {"Common": (0.72, 0.7, 0.64), "Uncommon": (0.12, 0.75, 0.16), "Rare": (0.08, 0.35, 1.0), "Epic": (0.55, 0.1, 0.95), "Legendary": (1.0, 0.36, 0.02)}
# Shaft width and height in cm, its brightness, ring radius. The same numbers as in RPGPickup.cpp.
EFFECTS = {"Common": (0, 0, 0, 0), "Uncommon": (46, 120, 0.6, 0), "Rare": (56, 180, 0.9, 46), "Epic": (64, 230, 1.2, 50), "Legendary": (74, 280, 1.5, 56)}


def make(part, name, material_for, scale=1.0):
    """A mesh whose faces share their corners, because smooth shading needs that."""
    item = build_courtyard.make_mesh(part, name, material_for, scale)
    work = bmesh.new()
    work.from_mesh(item.data)
    if loot.LIGHT not in part.materials:
        bmesh.ops.remove_doubles(work, verts=work.verts, dist=0.01 * scale)
    work.to_mesh(item.data)
    work.free()
    item.data.color_attributes.active_color = item.data.color_attributes["Color"]
    item.data.update()
    return item


def check_table(names):
    """Every model in the table must exist and belong to an item. An item without one is only named: RPGPickup draws it without."""
    root = HERE.parents[1]
    table = dict(re.findall(r'\{ TEXT\("(\w+)"\), TEXT\("(\w+)"\) \}', (root / "Source" / "RPG" / "Loot" / "RPGLootStyle.h").read_text(encoding="utf-8")))
    items = {row["Id"]: row["Type"] for row in json.loads((root / "Content" / "Data" / "Items.json").read_text(encoding="utf-8"))}
    missing = [item for item, kind in items.items() if kind != "Gold" and item not in table]
    if missing:
        print("No loot model for " + ", ".join(missing))
    problems = [f"{item} is not an item" for item in table if item not in items]
    problems += [f"{item} uses the unknown model {model}" for item, model in table.items() if model not in names]
    if problems:
        raise SystemExit("RPGLootStyle.h: " + ", ".join(problems))
    print(f"The table covers {len(table)} of {len(items)} items")


def export(parts, out):
    material_for = lambda name: bpy.data.materials.get(name) or bpy.data.materials.new(name)
    entries = []
    for part in parts:
        name = f"SM_Loot_{part.name}"
        item = make(part, name, material_for)
        low, high = ([f(v.co[k] for v in item.data.vertices) for k in range(3)] for f in (min, max))
        print(f"{part.name}: {part.triangles()} triangles, " + " x ".join(f"{b - a:.0f}" for a, b in zip(low, high)) + " cm")
        rpg_blender.export(out / f"{name}.fbx", [item])
        entries.append({"name": part.name, "materials": sorted(set(part.materials))})
    (out / "manifest.json").write_text(json.dumps(entries, indent="\t"))
    (out / "materials.json").write_text(json.dumps(loot.MATERIALS, indent="\t"))
    print(f"Exported {len(entries)} loot models")


def solid_material(name):
    """The look of M_Plain in the game."""
    if name in loot.MATERIALS:
        color, roughness, metal, glow_color, glow = loot.MATERIALS[name]
    else:
        color, roughness, metal, glow_color, glow = build_courtyard.PLAIN[name], {"flesh": 0.2, "fat": 0.3, "guts": 0.16, "iron": 0.42}.get(name, 0.6), 0.0, (0, 0, 0), 0.0
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    colors, multiply = nodes.new("ShaderNodeVertexColor"), nodes.new("ShaderNodeMix")
    colors.layer_name = "Color"
    multiply.data_type, multiply.blend_type = "RGBA", "MULTIPLY"
    multiply.inputs["Factor"].default_value = 1.0
    multiply.inputs[7].default_value = (*color, 1)
    links.new(colors.outputs["Color"], multiply.inputs[6])
    links.new(multiply.outputs[2], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    if glow:
        slant, rim = nodes.new("ShaderNodeLayerWeight"), nodes.new("ShaderNodeMath")
        slant.inputs["Blend"].default_value = 0.35
        rim.operation = "MULTIPLY_ADD"
        rim.inputs[1].default_value, rim.inputs[2].default_value = 1.4 * glow, 0.5 * glow
        links.new(slant.outputs["Facing"], rim.inputs[0])
        links.new(rim.outputs[0], shader.inputs["Emission Strength"])
        shader.inputs["Emission Color"].default_value = (*glow_color, 1)
    return material


def light_material(color, glow):
    material = bpy.data.materials.new("light")
    material.use_nodes = True
    material.surface_render_method = "BLENDED"
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    colors, tint, emission, clear, add, output = (nodes.new(f"ShaderNode{n}") for n in ("VertexColor", "Mix", "Emission", "BsdfTransparent", "AddShader", "OutputMaterial"))
    colors.layer_name = "Color"
    tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
    tint.inputs["Factor"].default_value = 1.0
    tint.inputs[7].default_value = (*color, 1)
    emission.inputs["Strength"].default_value = glow
    links.new(colors.outputs["Color"], tint.inputs[6])
    links.new(tint.outputs[2], emission.inputs["Color"])
    links.new(emission.outputs[0], add.inputs[0])
    links.new(clear.outputs[0], add.inputs[1])
    links.new(add.outputs[0], output.inputs["Surface"])
    return material


def place(item, x, y, z, rotation=(0, 0, 0), scale=(1, 1, 1)):
    item.location = (x * METRE, -y * METRE, z * METRE)
    item.rotation_euler, item.scale = [math.radians(a) for a in rotation], scale


def label(text, x, y, pitch, material):
    curve = bpy.data.curves.new(text, "FONT")
    curve.body, curve.size, curve.align_x = text, 5.4 * METRE, "CENTER"
    curve.materials.append(material)
    item = bpy.data.objects.new(text, curve)
    bpy.context.collection.objects.link(item)
    place(item, x, y, 1.0)
    item.rotation_euler = (math.pi / 2 - math.radians(pitch), 0, -math.pi / 2)


def drop(rarity, model, x, y, made, lights):
    """One item on the ground as RPGPickup shows it."""
    color = RARITIES[rarity]
    width, height, glow, ring = EFFECTS[rarity]
    place(make(model, f"Drop{rarity}", made, METRE), x, y, 40)

    def add(name, strength, at, rotation=(0, 0, 0), scale=(1, 1, 1)):
        tint = light_material(color, strength)
        item = make(lights[name], f"{name}{rarity}", lambda _: tint, METRE)
        place(item, x + at[0], y + at[1], at[2], rotation, scale)

    add("Halo", 0.16 if rarity == "Common" else 0.3, (0, 0, 4.6), (0, 90, 0), (1, 0.9, 0.9))
    add("Halo", 0.06 if rarity == "Common" else 0.18, (18, 0, 40), (0, 33, 0), (1, 0.7, 0.7))
    if height:
        add("Shaft", glow, (14, 0, 4.6), scale=(1, width / 100, height / 100))
    if ring:
        add("Runes", 1.3, (0, 0, 5.4), (0, 0, 20), (ring / 50, ring / 50, 1))
    if rarity in ("Epic", "Legendary"):
        for i in range(10 if rarity == "Epic" else 18):
            t = (i * 0.618) % 1
            a, r = i * i * 1.7 + t * 3, 38 - 18 * t
            size = math.sin(math.pi * t) * 1.1
            add("Spark", 5, (math.cos(a) * r, math.sin(a) * r, 8 + t * 125), (0, 33, 0), (size, size, size))
    build_courtyard.add_light("POINT", rarity, 6 if rarity != "Common" else 1, color, ((x - 10) * METRE, -y * METRE, 0.6)).use_shadow = False


def preview(parts, lights, args):
    pitch, columns, wide, deep = 33, 9, 64, 138
    parts = [p for p in parts if args.only.lower() in p.name.lower()]
    if len(parts) < 20:
        columns = max(3, math.ceil(math.sqrt(len(parts) * 1.6)))
    known = {}
    made = lambda name: known.setdefault(name, None) or known.__setitem__(name, solid_material(name)) or known[name]
    white = bpy.data.materials.new("Text")
    white.use_nodes = True
    next(n for n in white.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 0.6
    next(n for n in white.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Color"].default_value = (0.8, 0.75, 0.65, 1)
    rows = math.ceil(len(parts) / columns)
    for i, part in enumerate(parts):
        x, y = -deep * (i // columns), wide * (i % columns - (columns - 1) / 2)
        low = min(v[2] for v in part.verts)
        place(make(part, part.name, made, METRE), x, y, 7 - low)
        label(part.name, x - 38, y, pitch, white)
        build_courtyard.add_light("POINT", "Key", 3.4, (1.0, 0.8, 0.6), ((x - 45) * METRE, -(y - 28) * METRE, 0.75)).use_shadow = False
        build_courtyard.add_light("POINT", "Rim", 2.4, (0.45, 0.5, 1.0), ((x + 38) * METRE, -(y + 24) * METRE, 0.6)).use_shadow = False
    top, bottom = 60.0, -deep * (rows - 1) - 50.0
    if not args.only:
        by_name = {p.name: p for p in parts}
        for i, (rarity, name) in enumerate((("Common", "HatFelt"), ("Uncommon", "WandNail"), ("Rare", "HealthLarge"), ("Epic", "WandRedVow"), ("Legendary", "HatPrismHalo"))):
            x, y = -deep * rows - 250, 116 * (i - 2)
            drop(rarity, by_name[name], x, y, made, lights)
            label(rarity, x - 74, y, pitch, white)
        bottom = -deep * rows - 345.0

    ground = build_courtyard.courtyard.kit.Part("Ground")
    ground.face([(-3000, -3000, 0), (3000, -3000, 0), (3000, 3000, 0), (-3000, 3000, 0)], [(0, 0)] * 4, "loot_matte", [(0.1, 0.1, 0.14)] * 4)
    make(ground, "Ground", made, METRE)
    build_courtyard.add_light("SUN", "Moon", 1.0, (0.5, 0.62, 1.0), rotation=(-30, 26, 60)).angle = 0.05
    scene = bpy.context.scene
    scene.unit_settings.scale_length = 1.0
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    background = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    background.inputs["Color"].default_value, background.inputs["Strength"].default_value = (0.09, 0.1, 0.17, 1), 1.0

    # Straight lines instead of perspective, so that every model is seen at the angle of the game
    angle = math.radians(pitch)
    tall, across = (top - bottom) * math.sin(angle) + 30, wide * columns + 24
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.type, camera.data.ortho_scale, camera.data.clip_end = "ORTHO", max(across, tall) * METRE, 200
    middle = (top + bottom) / 2
    camera.location = (middle * METRE - math.cos(angle) * 40, 0, math.sin(angle) * 40 + 0.12)
    camera.rotation_euler = (math.pi / 2 - angle, 0, -math.pi / 2)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 24
    scene.view_settings.view_transform = "Standard"
    density = 1 / 2.3 if args.pixels else 1920 / max(across, tall)
    scene.render.resolution_x, scene.render.resolution_y = round(across * density), round(tall * density)
    scene.render.filepath = str(Path(args.preview).resolve())
    bpy.ops.render.render(write_still=True)
    if args.pixels:
        enlarge(Path(args.preview).resolve(), 5)


def enlarge(path, times):
    small = bpy.data.images.load(str(path))
    width, height = small.size
    source = list(small.pixels)
    rows = []
    for y in range(height):
        row = [c for x in range(width) for c in source[(y * width + x) * 4:(y * width + x) * 4 + 4] * times]
        rows += row * times
    large = bpy.data.images.new("Large", width * times, height * times)
    large.pixels = rows
    large.filepath_raw, large.file_format = str(path), "PNG"
    large.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out")
    parser.add_argument("--preview")
    parser.add_argument("--pixels", action="store_true")
    parser.add_argument("--only", default="")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    rpg_blender.reset_scene()
    parts, lights = loot.models(), loot.lights()
    if args.out:
        check_table({p.name for p in parts})
        export(parts + lights, Path(args.out).resolve())
    if args.preview:
        rpg_blender.reset_scene()
        preview(parts, {p.name: p for p in lights}, args)


main()
