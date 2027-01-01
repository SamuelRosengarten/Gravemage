"""Renders a line-up of characters or props, to judge the models without opening Unreal.

    blender --background --python Tools/Blender/render_preview.py -- --out lineup.png --only Mage,Slime,ThornWolf

--pose Attack:9 shows characters in that frame of a clip, through the same armature, skin and keys as the export.
--night lights them like the courtyard. --game shows them on its stones, through the camera of the game and as large as there. sprite_preview.py is quicker and draws the pixel grid of the game.
"""

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import bpy
from mathutils import Vector

import build_characters
import characters
import props
import rpg_blender


TEXTURES = Path(__file__).resolve().parents[1] / "Textures" / "out"


def painted(name, folder, stem, scale=None, rim=True):
    """A material out of three maps, close to M_RPG_CharacterPainted and M_Painted in Unreal."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")

    def picture(kind):
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(folder / f"T_{stem}_{kind}.png"), check_existing=True)
        if kind != "D":
            node.image.colorspace_settings.name = "Non-Color"
        else:
            node.image.alpha_mode = "CHANNEL_PACKED"
        if scale:
            place, size = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
            size.inputs["Scale"].default_value = (1 / scale, 1 / scale, 1)
            links.new(place.outputs["Object"], size.inputs["Vector"])
            links.new(size.outputs["Vector"], node.inputs["Vector"])
        return node

    def maths(kind, a, b):
        node = nodes.new("ShaderNodeMath")
        node.operation, node.use_clamp = kind, True
        for pin, value in zip(node.inputs, (a, b)):
            if isinstance(value, (int, float)):
                pin.default_value = value
            else:
                links.new(value, pin)
        return node.outputs[0]

    color, masks, bumps = picture("D"), nodes.new("ShaderNodeSeparateColor"), nodes.new("ShaderNodeSeparateColor")
    links.new(picture("M").outputs["Color"], masks.inputs[0])
    links.new(picture("N").outputs["Color"], bumps.inputs[0])
    # The game's normal maps point down the picture, Blender's up
    joined, normal = nodes.new("ShaderNodeCombineColor"), nodes.new("ShaderNodeNormalMap")
    links.new(bumps.outputs[0], joined.inputs[0])
    links.new(maths("SUBTRACT", 1.0, bumps.outputs[1]), joined.inputs[1])
    links.new(bumps.outputs[2], joined.inputs[2])
    links.new(joined.outputs[0], normal.inputs["Color"])
    links.new(normal.outputs[0], shader.inputs["Normal"])
    shade = nodes.new("ShaderNodeMix")
    shade.data_type, shade.blend_type = "RGBA", "MULTIPLY"
    shade.inputs["Factor"].default_value = 0.6
    links.new(color.outputs["Color"], shade.inputs["A"])
    links.new(masks.outputs[0], shade.inputs["B"])
    links.new(shade.outputs["Result"], shader.inputs["Base Color"])
    links.new(masks.outputs[1], shader.inputs["Roughness"])
    if not scale:
        links.new(masks.outputs[2], shader.inputs["Metallic"])
        glow = maths("MULTIPLY", maths("SUBTRACT", color.outputs["Alpha"], 0.5), 2.0)
        fresnel = nodes.new("ShaderNodeLayerWeight")
        fresnel.inputs["Blend"].default_value = 0.25
        edge = maths("MULTIPLY", maths("POWER", fresnel.outputs["Facing"], 3.0), 0.05 if rim else 0.0)
        links.new(color.outputs["Color"], shader.inputs["Emission Color"])
        total = nodes.new("ShaderNodeMath")
        total.operation = "MULTIPLY_ADD"
        total.inputs[1].default_value = 5.0
        links.new(glow, total.inputs[0])
        links.new(edge, total.inputs[2])
        links.new(total.outputs[0], shader.inputs["Emission Strength"])
    return material


def light(name, kind, energy, color, rotation, angle=0.1):
    data = bpy.data.lights.new(name, kind)
    data.energy, data.color, data.angle = energy, color, angle
    item = bpy.data.objects.new(name, data)
    item.rotation_euler = [math.radians(a) for a in rotation]
    bpy.context.collection.objects.link(item)


def pose(model, rig, mesh, wanted):
    """Skins and keys the model like build_all.py, then keeps only the shape that the wanted frame has."""
    action, frame = wanted.split(":")
    armature = rpg_blender.make_armature(model)
    mesh.location, mesh.rotation_euler = (0, 0, 0), (0, 0, 0)
    rpg_blender.bind(mesh, armature, model)
    rpg_blender.key_action(armature, model, rig, action)
    bpy.context.scene.frame_set(int(frame))
    shape = bpy.data.meshes.new_from_object(mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for old in (mesh, armature):
        bpy.data.objects.remove(old)
    item = bpy.data.objects.new(model.name, shape)
    bpy.context.collection.objects.link(item)
    return item


def figure(name, wanted):
    """One character or prop as it stands in the game, and its bounds."""
    model, rig = characters.build(name) if name in characters.CHARACTERS or name in characters.SCULPTED else (props.build(*name.split("_", 1)), None)
    if getattr(model, "textured", False):
        item = build_characters.make_mesh(model, name)
        item.data.materials[0] = painted(name, build_characters.BAKED, name)
    else:
        item = rpg_blender.make_mesh(model, name)
    if wanted and rig:
        item = pose(model, rig, item, wanted)
    return item, model.bounds()


def game_view(args):
    """Everybody on the stones of the courtyard, one pixel of the picture for one of the game at 1920 pixels."""
    bpy.ops.mesh.primitive_plane_add(size=9000)
    bpy.context.object.data.materials.append(painted("Floor", TEXTURES, "floor_flagstone", 620))
    row, x = [], 0.0
    for entry in args.only.split(","):
        # Name, then optionally @yaw and :clip:frame
        name, _, wanted = entry.partition(":")
        name, _, yaw = name.partition("@")
        item, (low, high) = figure(name, wanted or args.pose)
        width = max(high[0] - low[0], high[1] - low[1]) * args.close + 26
        item.rotation_euler = (0, 0, math.radians(float(yaw or args.turn)))
        item.location = (x + width / 2, 0, 0)
        x += width
        row.append((item, high[2]))
    for item, _ in row:
        item.location.x -= x / 2
    for name, kind, at, energy, color, size in (("Fire", "POINT", (-x / 2 - 170, 210, 170), 5.5e6, (1.0, 0.42, 0.75), 26), ("Lamp", "POINT", (x / 2 + 150, 180, 210), 4.5e6, (1.0, 0.62, 0.32), 20),
                                                ("Near", "POINT", (-x / 4, -420, 330), 3.2e6, (0.75, 0.55, 1.0), 60)):
        data = bpy.data.lights.new(name, kind)
        data.energy, data.color, data.shadow_soft_size = energy, color, size
        lamp = bpy.data.objects.new(name, data)
        lamp.location = at
        bpy.context.collection.objects.link(lamp)
    light("Moon", "SUN", 2.6, (0.60, 0.76, 1.0), (40, 0, -142), 0.03)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0.045, 0.05, 0.10)
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.sensor_fit, camera.data.angle, camera.data.clip_end = "HORIZONTAL", math.radians(35), 100000
    # As close as the camera stands in the game: 1.45 pixels for a centimetre
    away = 1920 / 1.45 / 2 / math.tan(math.radians(17.5))
    tall = max(h for _, h in row)
    pitch = math.radians(args.pitch)
    camera.rotation_euler = (math.radians(90) - pitch, 0, 0)
    camera.location = (0, -away * math.cos(pitch), tall * 0.42 + away * math.sin(pitch))
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    wide, high = min(1.0, (x + 40) * 1.45 / 1920), min(1.0, (tall * 1.3 + 120) * 1.45 / 1080)
    scene.render.use_border = scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = 0.5 - wide / 2, 0.5 + wide / 2
    scene.render.border_min_y, scene.render.border_max_y = 0.5 - high / 2, 0.5 + high / 2
    scene.render.resolution_percentage = args.zoom * 100
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = args.exposure


def finish(path):
    scene = bpy.context.scene
    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines else "BLENDER_EEVEE_NEXT"
    scene.render.filepath = str(Path(path).resolve())
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--only", required=True)
    parser.add_argument("--columns", type=int, default=7)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--pitch", type=float, default=42, help="degrees that the camera looks down")
    parser.add_argument("--turn", type=float, default=-68, help="yaw of the models. -90 faces the camera")
    parser.add_argument("--ground", default="0.10,0.22,0.05")
    parser.add_argument("--pose", help="<Action>:<frame>, for characters")
    parser.add_argument("--night", action="store_true")
    parser.add_argument("--game", action="store_true", help="names may be <Name>[@yaw][:<Action>:<frame>]")
    parser.add_argument("--zoom", type=int, default=1, help="pixels of the picture for one of the game")
    parser.add_argument("--close", type=float, default=0.8, help="room that each one gets, for --game")
    parser.add_argument("--exposure", type=float, default=0.0)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

    rpg_blender.reset_scene()
    if args.game:
        game_view(args)
        finish(args.out)
        return
    rows, y, depth = [], 0.0, 0.0
    names = args.only.split(",")
    for start in range(0, len(names), args.columns):
        x, tallest = 0.0, 0.0
        row = []
        for name in names[start:start + args.columns]:
            item, (low, high) = figure(name, args.pose)
            # Models face +X. Turned to face the camera, which looks along +Y, with a little three-quarter view.
            item.rotation_euler = (0, 0, math.radians(args.turn))
            width = max(high[0] - low[0], high[1] - low[1]) * 1.05 + 20
            item.location = (x + width / 2, depth, 0)
            x += width
            tallest = max(tallest, high[2])
            row.append(item)
        rows.append((row, x))
        depth += tallest * 1.1 + 60
    widest = max(width for _, width in rows)
    for row, width in rows:
        for item in row:
            item.location.x += (widest - width) / 2

    bpy.ops.mesh.primitive_plane_add(size=40000)
    ground = bpy.data.materials.new("Ground")
    ground.use_nodes = True
    shader = next(n for n in ground.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*[float(c) for c in args.ground.split(",")], 1)
    shader.inputs["Roughness"].default_value = 0.9
    bpy.context.object.data.materials.append(ground)

    if args.night:
        light("Moon", "SUN", 3.0, (0.72, 0.82, 1.0), (33, 0, -40))
        light("Brazier", "SUN", 1.2, (0.95, 0.4, 1.0), (72, 0, 70))
    else:
        light("Sun", "SUN", 4.0, (1.0, 0.86, 0.66), (48, 0, -38))
        light("Rim", "SUN", 1.2, (0.5, 0.65, 1.0), (60, 0, 150))
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0.05, 0.055, 0.1) if args.night else (0.12, 0.15, 0.2)

    bpy.context.view_layer.update()
    corners = [item.matrix_world @ Vector(c) for row, _ in rows for item in row for c in item.bound_box]
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.type = "ORTHO"
    camera.data.clip_end = 100000
    camera.rotation_euler = (math.radians(90 - args.pitch), 0, 0)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    bpy.context.view_layer.update()
    view = camera.matrix_world.to_3x3().inverted()
    seen = [view @ c for c in corners]
    low = Vector([min(p[k] for p in seen) for k in range(3)])
    high = Vector([max(p[k] for p in seen) for k in range(3)])
    size = (high - low) * 1.08
    camera.location = camera.matrix_world.to_3x3() @ Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, high.z + 5000))
    camera.data.ortho_scale = max(size.x, size.y)

    # The default view of Blender turns every bright colour white.
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = args.width
    scene.render.resolution_y = int(args.width * size.y / size.x)
    finish(args.out)


# armoury_sheet.py uses its materials and poses
if __name__ == "__main__":
    main()
