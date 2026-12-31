"""Renders a line-up of characters or props, to judge the models without opening Unreal.

    blender --background --python Tools/Blender/render_preview.py -- --out lineup.png --only Mage,Slime,ThornWolf

--pose Attack:9 shows characters in that frame of a clip, through the same armature, skin and keys as the export.
--night lights them like the courtyard. sprite_preview.py is quicker and draws the pixel grid of the game.
"""

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import bpy
from mathutils import Vector

import characters
import props
import rpg_blender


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
    rpg_blender.bind(mesh, armature, model)
    rpg_blender.key_action(armature, model, rig, action)
    bpy.context.scene.frame_set(int(frame))
    shape = bpy.data.meshes.new_from_object(mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for old in (mesh, armature):
        bpy.data.objects.remove(old)
    item = bpy.data.objects.new(model.name, shape)
    bpy.context.collection.objects.link(item)
    return item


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
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

    rpg_blender.reset_scene()
    rows, y, depth = [], 0.0, 0.0
    names = args.only.split(",")
    for start in range(0, len(names), args.columns):
        x, tallest = 0.0, 0.0
        row = []
        for name in names[start:start + args.columns]:
            model, rig = characters.build(name) if name in characters.CHARACTERS else (props.build(*name.split("_", 1)), None)
            low, high = model.bounds()
            item = rpg_blender.make_mesh(model, name)
            if args.pose and rig:
                item = pose(model, rig, item, args.pose)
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
    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines else "BLENDER_EEVEE_NEXT"
    scene.render.filepath = str(Path(args.out).resolve())
    bpy.ops.render.render(write_still=True)


main()
