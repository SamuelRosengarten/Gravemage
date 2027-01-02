"""Builds a stage for the game, or renders it through the game camera. Without --stage it is the courtyard.

    blender --background --python Tools/Blender/build_stage.py -- --stage Blackwood --out Tools/Blender/out/Blackwood
    blender --background --python Tools/Blender/build_stage.py -- --stage Blackwood --preview view.png [--at 30,1900] [--zoom 1.0]
    blender --background --python Tools/Blender/build_stage.py -- --gore Tools/Blender/out/Gore

The first form writes one FBX per part and prop, and Content/Data/<stage>.json with everything the game places at run time.
What a stage consists of is described in build_layout.py. Import the result with Tools/Unreal/import_stage.py.
"""

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import bpy

import build_layout
import deadkit
import kit
import kit_ground
import kit_nature
import openwood
import rpg_blender
import rpg_mesh as shapes
import sleepers
from sculpted import BAKED

TEXTURES = HERE.parent / "Textures" / "out"
CUTOUTS = {"decal_rune_circle", "decal_ivy", "window_stained", "door_wood", "leaf_spray", "decal_blood", "plants", "plants_glow", "pine_bough"}
GLOW = {"crystal": ((1.0, 0.03, 0.05), 2.5), "lamp": ((1.0, 0.6, 0.25), 9.0), "ember": ((1.0, 0.2, 0.75), 4.0), "decal_rune_circle": (None, 7.0), "window_stained": (None, 2.2)}
PLAIN = {"flesh": (0.3, 0.012, 0.018), "fat": (0.62, 0.4, 0.22), "guts": (0.5, 0.13, 0.13), "skin": (0.3, 0.27, 0.24), "bone": (0.62, 0.55, 0.42), "cloth": (0.5, 0.03, 0.05), "wax": (0.75, 0.66, 0.5), "iron": (0.35, 0.35, 0.38), "crystal": (0.5, 0.02, 0.04), "lamp": (1.0, 0.7, 0.4), "ember": (0.4, 0.1, 0.25)}


def painting(name, kind):
    """A picture of a surface, or of a character that sleeps in the stage."""
    if name == deadkit.MATERIAL:
        return BAKED / f"T_{deadkit.NAME}_{kind}.png"
    if name.startswith(sleepers.PREFIX):
        return BAKED / f"T_{name.removeprefix(sleepers.PREFIX)}_{kind}.png"
    return TEXTURES / f"T_{name}_{kind}.png"


def preview_material(name):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.75
    paint = painting(name, "D")

    def picture(path, data=False):
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(path), check_existing=True)
        node.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        if name.startswith((sleepers.PREFIX, deadkit.MATERIAL)):
            # Their alpha says how much they glow, not where they end
            node.image.alpha_mode = "CHANNEL_PACKED"
        return node

    colors = nodes.new("ShaderNodeVertexColor")
    colors.layer_name = "Color"
    multiply = nodes.new("ShaderNodeMix")
    multiply.data_type, multiply.blend_type = "RGBA", "MULTIPLY"
    multiply.inputs["Factor"].default_value = 1.0
    links.new(colors.outputs["Color"], multiply.inputs[6])
    if paint.is_file():
        base = picture(paint)
        links.new(base.outputs["Color"], multiply.inputs[7])
        if name in CUTOUTS:
            links.new(base.outputs["Alpha"], shader.inputs["Alpha"])
        bumps = painting(name, "N")
        if bumps.is_file():
            # Blender's green channel points the other way
            split, join = nodes.new("ShaderNodeSeparateColor"), nodes.new("ShaderNodeCombineColor")
            flip = nodes.new("ShaderNodeMath")
            flip.operation, flip.inputs[0].default_value = "SUBTRACT", 1.0
            normal = nodes.new("ShaderNodeNormalMap")
            links.new(picture(bumps, True).outputs["Color"], split.inputs["Color"])
            links.new(split.outputs["Red"], join.inputs["Red"])
            links.new(split.outputs["Green"], flip.inputs[1])
            links.new(flip.outputs[0], join.inputs["Green"])
            links.new(split.outputs["Blue"], join.inputs["Blue"])
            links.new(join.outputs["Color"], normal.inputs["Color"])
            links.new(normal.outputs["Normal"], shader.inputs["Normal"])
            split2 = nodes.new("ShaderNodeSeparateColor")
            links.new(picture(painting(name, "M"), True).outputs["Color"], split2.inputs["Color"])
            links.new(split2.outputs["Green"], shader.inputs["Roughness"])
    else:
        multiply.inputs[7].default_value = (*PLAIN.get(name, (0.25, 0.25, 0.3)), 1)
    links.new(multiply.outputs[2], shader.inputs["Base Color"])
    if name in GLOW:
        color, strength = GLOW[name]
        if color:
            shader.inputs["Emission Color"].default_value = (*color, 1)
        else:
            links.new(multiply.outputs[2], shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = strength
    return material


def make_mesh(part, name, material_for, scale=1.0):
    mesh = bpy.data.meshes.new(name)
    # In Unreal +Y is to the right of +X, in Blender to the left. Mirroring keeps the layout, and turns every face around.
    mesh.from_pydata([(v[0] * scale, -v[1] * scale, v[2] * scale) for v in part.verts], [], [f[::-1] for f in part.faces])
    slots = sorted(set(part.materials))
    for slot in slots:
        mesh.materials.append(material_for(slot))
    mesh.color_attributes.new(name="Color", type="BYTE_COLOR", domain="CORNER")
    mesh.uv_layers.new(name="UVMap")
    colors, uvs = mesh.color_attributes["Color"], mesh.uv_layers["UVMap"]
    for polygon in mesh.polygons:
        i = polygon.index
        polygon.material_index = slots.index(part.materials[i])
        polygon.use_smooth = part.smooth[i]
        for k, loop in enumerate(polygon.loop_indices):
            # How firmly the corner is held, for the wind
            colors.data[loop].color = (*part.colors[i][-1 - k], kit_ground.held(part, i, -1 - k))
            uvs.data[loop].uv = part.uvs[i][-1 - k]
    mesh.color_attributes.active_color = colors
    mesh.update()
    item = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(item)
    return item


def add_light(kind, name, energy, color, location=(0, 0, 0), rotation=(0, 0, 0)):
    data = bpy.data.lights.new(name, kind)
    data.energy, data.color = energy, color
    item = bpy.data.objects.new(name, data)
    item.location, item.rotation_euler = location, [math.radians(a) for a in rotation]
    bpy.context.collection.objects.link(item)
    return data


def use_materials(module):
    """The surfaces that only this stage has, for the preview."""
    own = getattr(module, "MATERIALS", {})
    CUTOUTS.update(own.get("cutout", {}))
    GLOW.update({name: (None, glow) for name, glow in own.get("cutout", {}).items() if glow})
    PLAIN.update({name: row[0] for name, row in own.get("plain", {}).items()})
    GLOW.update({name: (row[3], row[4]) for name, row in own.get("plain", {}).items() if row[4]})


def preview(module, stage, args):
    metre = 0.01
    mirrored = lambda at: (at[0] * metre, -at[1] * metre, at[2] * metre)
    made = {}
    material_for = lambda name: made.setdefault(name, None) or made.__setitem__(name, preview_material(name)) or made[name]
    for part in stage.parts:
        if all((TEXTURES / f"T_{m}_D.png").is_file() or m not in CUTOUTS for m in part.materials):
            make_mesh(part, part.name, material_for, metre)
    library = {name: make_mesh(prop, name, material_for, metre) for name, prop in stage.props.items()}
    for item in library.values():
        item.hide_render = True
    for i, place in enumerate(stage.instances):
        copy = bpy.data.objects.new(f"{place['mesh']}_{i}", library[place["mesh"]].data)
        copy.location = mirrored(place["at"])
        copy.rotation_euler = (0, 0, -math.radians(place["yaw"]))
        copy.scale = [place["scale"]] * 3
        bpy.context.collection.objects.link(copy)
    for i, l in enumerate(stage.lights):
        add_light("POINT", f"L{i}", l["candelas"] * 9, l["color"], mirrored(l["at"])).shadow_soft_size = 0.12
    add_light("SUN", "Moon", 0.75, (0.45, 0.6, 1.0), rotation=(-38, 22, 60)).angle = 0.05
    x, y = look_at(module, args)
    ground = openwood.high(args.stage.lower(), x, y)
    # A stand-in as tall as the mage, to judge the scale by
    body = kit.Part("Mage")
    body.add(shapes.cone(38, 140, 10), "iron", tint=(0.5, 0.2, 1.0))
    make_mesh(body, "Mage", material_for, metre).location = mirrored((x, y, ground))
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    background = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    background.inputs["Color"].default_value, background.inputs["Strength"].default_value = (0.05, 0.08, 0.17, 1), 1.0

    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    look = module.CAMERA
    camera.data.sensor_fit, camera.data.angle, camera.data.clip_end = "HORIZONTAL", math.radians(look["fov"]), 500
    pitch, arm = math.radians(look["pitch"]), look["arm"] * metre / args.zoom
    camera.location = ((x + look["ahead"]) * metre - math.cos(pitch) * arm, -y * metre, 0.7 + ground * metre + math.sin(pitch) * arm)
    camera.rotation_euler = (math.pi / 2 - pitch, 0, -math.pi / 2)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines else "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 24
    scene.view_settings.exposure = args.exposure
    scene.render.resolution_x, scene.render.resolution_y = 1344, 756
    scene.render.filepath = str(Path(args.preview).resolve())
    bpy.ops.render.render(write_still=True)


def export(name, module, stage, out):
    material_for = lambda name: bpy.data.materials.get(name) or bpy.data.materials.new(name)
    meshes = []
    for part in stage.parts + list(stage.props.values()):
        mesh = f"SM_{name}_{part.name}"
        item = make_mesh(part, mesh, material_for)
        # Unreal drops a whole tile of ground when it cannot cut one of its faces
        rpg_blender.export(out / f"{mesh}.fbx", [item], triangles=part.name.startswith("Ground"))
        meshes.append({"name": part.name, "materials": sorted(set(part.materials)), "prop": part.name in stage.props})
    (out / "manifest.json").write_text(json.dumps(meshes, indent="\t"))
    # The nature of kit_nature.py stands in every stage, and gets its steps for the distance in all of them
    own = getattr(module, "MATERIALS", {})
    (out / "materials.json").write_text(json.dumps({**own, "steps": sorted({*own.get("steps", []), *kit_nature.STEPS})}, indent="\t"))
    layout = build_layout.layout(module, stage)
    build_layout.report(name, layout)
    data = build_layout.write(name, layout)
    print(f"Exported {len(meshes)} meshes and {data.name}")


def export_gore(out):
    material_for = lambda name: bpy.data.materials.get(name) or bpy.data.materials.new(name)
    entries = []
    for part in kit.gore():
        rpg_blender.export(out / f"SM_Gore_{part.name}.fbx", [make_mesh(part, f"SM_Gore_{part.name}", material_for)])
        entries.append({"name": part.name, "materials": sorted(set(part.materials)), "prop": True})
    (out / "manifest.json").write_text(json.dumps(entries, indent="\t"))
    print(f"Exported {len(entries)} pieces of gore")


def look_at(module, args):
    """Where the player stands in the preview: the given point, the ritual circle or the start."""
    if args.at:
        return tuple(float(c) for c in args.at.split(","))
    return tuple(getattr(module, "RITUAL", None) or module.ENCOUNTER["start"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", default="Courtyard", help="id of the area in Zones.json")
    parser.add_argument("--out")
    parser.add_argument("--preview")
    parser.add_argument("--gore")
    parser.add_argument("--show-gore", action="store_true", help="lays the gore out in the middle of the preview")
    parser.add_argument("--at")
    parser.add_argument("--zoom", type=float, default=1.0)
    parser.add_argument("--exposure", type=float, default=0.0)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    rpg_blender.reset_scene()
    if args.gore:
        export_gore(Path(args.gore).resolve())
        return
    module = build_layout.load(args.stage)
    use_materials(module)
    stage = module.build()
    if args.show_gore:
        x, y = look_at(module, args)
        for i, part in enumerate(kit.gore()):
            stage.put(part, (x + module.CAMERA["ahead"], y - 120 + i * 48, 18), 20 * i)
    if args.preview:
        bpy.context.scene.unit_settings.scale_length = 1.0
        preview(module, stage, args)
    if args.out:
        export(args.stage, module, stage, Path(args.out).resolve())


main()
