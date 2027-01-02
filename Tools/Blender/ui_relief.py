"""Lights the carvings of the interface. Called by Tools/UI/altar.py, which draws them:

    powershell -File Tools/Blender/quiet.ps1 ui_relief.py <folder> <name> [<name> ...] [--samples 48] [--key 1.0]

Reads <folder>/<name>.npz (heights, colours, roughness, metal, light, all per pixel), raises it to a surface and writes <folder>/<name>.png
with a clear background. The light is that of the HUD: a warm key from the upper left, a cold sky, and candles where the carving has them.
Uses the processor only: the graphics card belongs to the game.
"""

import argparse
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

NOTHING = -60.0


def linear(c):
    return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def surface(data):
    z, k = data["height"], float(data["detail"])
    rows, cols = z.shape
    there = z > NOTHING / 2
    solid = np.where(there, z, 0)
    # Edges fall back a little, so that they catch the light.
    index = np.full(z.size, -1, np.int32)
    use = there.ravel()
    index[use] = np.arange(use.sum())
    jj, ii = np.nonzero(there)
    verts = np.stack([(ii + 0.5) / k, -(jj + 0.5) / k, solid[there]], 1).astype(np.float32)
    grid = index.reshape(rows, cols)
    a, b, c, d = grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]
    whole = (a >= 0) & (b >= 0) & (c >= 0) & (d >= 0)
    faces = np.stack([a[whole], b[whole], c[whole], d[whole]], 1)
    mesh = bpy.data.meshes.new("Relief")
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set("co", verts.ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4, dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    mesh.update(calc_edges=True)
    full = np.ones((len(verts), 4), np.float32)
    full[:, :3] = linear(data["colour"][there])
    other = np.ones((len(verts), 4), np.float32)
    other[:, 0], other[:, 1] = data["rough"][there], data["metal"][there]
    light = np.ones((len(verts), 4), np.float32)
    light[:, :3] = data["glow"][there]
    for name, values in (("Paint", full), ("Surface", other), ("Light", light)):
        mesh.color_attributes.new(name, "FLOAT_COLOR", "POINT").data.foreach_set("color", values.ravel())
    item = bpy.data.objects.new("Relief", mesh)
    bpy.context.collection.objects.link(item)
    mesh.materials.append(material())
    return cols / k, rows / k


def material():
    look = bpy.data.materials.new("Painted")
    look.use_nodes = True
    nodes, links = look.node_tree.nodes, look.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    paint, other, light, split = nodes.new("ShaderNodeVertexColor"), nodes.new("ShaderNodeVertexColor"), nodes.new("ShaderNodeVertexColor"), nodes.new("ShaderNodeSeparateColor")
    paint.layer_name, other.layer_name, light.layer_name = "Paint", "Surface", "Light"
    links.new(paint.outputs["Color"], shader.inputs["Base Color"])
    links.new(other.outputs["Color"], split.inputs["Color"])
    links.new(split.outputs["Red"], shader.inputs["Roughness"])
    links.new(split.outputs["Green"], shader.inputs["Metallic"])
    links.new(light.outputs["Color"], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = 1.0
    return look


def sun(name, toward, energy, colour, angle):
    lamp = bpy.data.lights.new(name, "SUN")
    lamp.energy, lamp.color, lamp.angle = energy, colour, angle
    item = bpy.data.objects.new(name, lamp)
    item.rotation_euler = (-Vector(toward)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(item)


def stage(w, h, k, lights, samples, key):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    cycles = scene.cycles
    cycles.device, cycles.samples, cycles.use_denoising = "CPU", samples, True
    cycles.max_bounces, cycles.diffuse_bounces, cycles.glossy_bounces = 4, 2, 3
    scene.render.threads_mode, scene.render.threads = "FIXED", 6
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = round(w * k), round(h * k), 100
    camera = bpy.data.cameras.new("Eye")
    camera.type, camera.ortho_scale, camera.clip_end = "ORTHO", max(w, h), 1000
    eye = bpy.data.objects.new("Eye", camera)
    eye.location = (w / 2, -h / 2, 300)
    bpy.context.collection.objects.link(eye)
    scene.camera = eye
    sun("Key", (-0.62, 0.95, 0.80), 4.4 * key, (1.0, 0.84, 0.64), 0.10)
    sun("Rim", (0.95, -0.75, 0.22), 1.5 * key, (0.62, 0.30, 0.85), 0.3)
    sun("Front", (0.2, 0.2, 1.0), 0.55 * key, (0.72, 0.82, 1.0), 1.0)
    for i, (x, y, z, r, *colour) in enumerate(lights):
        lamp = bpy.data.lights.new(f"Flame{i}", "POINT")
        lamp.energy, lamp.color, lamp.shadow_soft_size = float(420 * r * r), [float(c) for c in colour], float(r * 0.9)
        item = bpy.data.objects.new(f"Flame{i}", lamp)
        item.location = (float(x), float(-y), float(z + r))
        item.visible_camera = False
        bpy.context.collection.objects.link(item)
    # What metal mirrors: dark in front, a warm band above, violet below.
    world = bpy.data.worlds.new("Night")
    scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    ground = next(n for n in nodes if n.type == "BACKGROUND")
    where, parts, band = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    links.new(where.outputs["Generated"], parts.inputs["Vector"])
    shift = nodes.new("ShaderNodeMapRange")
    shift.inputs["From Min"].default_value, shift.inputs["From Max"].default_value = -1, 1
    links.new(parts.outputs["Y"], shift.inputs["Value"])
    links.new(shift.outputs["Result"], band.inputs["Fac"])
    stops = ((0.0, (0.10, 0.03, 0.12)), (0.30, (0.20, 0.07, 0.24)), (0.48, (0.05, 0.05, 0.08)), (0.60, (0.14, 0.14, 0.20)), (0.74, (1.5, 1.15, 0.8)), (0.86, (0.9, 0.85, 0.85)), (1.0, (0.25, 0.32, 0.55)))
    ramp = band.color_ramp
    while len(ramp.elements) < len(stops):
        ramp.elements.new(0.5)
    for element, (at, colour) in zip(ramp.elements, stops):
        element.position, element.color = at, (*colour, 1)
    links.new(band.outputs["Color"], ground.inputs["Color"])
    ground.inputs["Strength"].default_value = 0.55


def render(folder, name, samples, key):
    begun = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    data = np.load(folder / f"{name}.npz")
    w, h = surface(data)
    stage(w, h, float(data["detail"]), data["lights"], samples, key)
    settings = bpy.context.scene.render.image_settings
    settings.file_format, settings.color_mode, settings.compression = "PNG", "RGBA", 20
    bpy.context.scene.render.filepath = str(folder / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print(f"File {name}: {time.time() - begun:.0f} s")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("names", nargs="+")
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--key", type=float, default=1.0)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    for name in args.names:
        render(args.folder, name, args.samples, args.key)


main()
