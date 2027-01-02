"""Shows the clearing as the camera of the game sees it at a zoom of 1.35, with the light that it is made for. For judging, not for the game.

    quiet.ps1 clearing_view.py --out Saved/Test/clearing/view.png [--width 3840] [--samples 64] [--at 2700,6950] [--part GreatArchOld1]
    quiet.ps1 clearing_view.py --stage WildsMoor --out Saved/Test/moor.png --at 4700,1500/11600,10500     any place, raised onto the land, one picture for each point

It renders with Cycles on the graphics card. M_Clearing is rebuilt here from the same formulas as in Tools/Unreal/import_stage.py.
--part shows one prop alone. The glow is laid on afterwards by clearing_sheet.py, as the game does it in its finish.
"""

import argparse
import math
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import bpy
import numpy as np

import blackwood
import build_layout
import clearing
import deadkit
import kit_ground
import openwood
import rpg_blender
import sleepers
from courtyard import Stage
from sculpted import BAKED

TEXTURES = HERE.parent / "Textures" / "out"
CUTOUTS = {"leaf_mass": 0.55, "undergrowth": 0.5, "leaf_spray": 0.4, "plants": 0.4, "decal_blood": 0.0, "plants_glow": 0.4}
PLAIN = {"flesh": (0.3, 0.012, 0.018), "bone": (0.62, 0.55, 0.42), "cloth": (0.5, 0.03, 0.05), "iron": (0.35, 0.35, 0.38), "lamp": (1.0, 0.7, 0.4)}
METRE = 0.01
GROWN = ("cap_skin",)  # Their alpha is something else than a hole


class Nodes:
    def __init__(self, name):
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self.tree = self.material.node_tree
        self.shader = next(n for n in self.tree.nodes if n.type == "BSDF_PRINCIPLED")

    def new(self, kind, **values):
        node = self.tree.nodes.new("ShaderNode" + kind)
        for key, value in values.items():
            setattr(node, key, value)
        return node

    def link(self, source, pin):
        if isinstance(source, (int, float)):
            pin.default_value = source
        elif isinstance(source, tuple):
            pin.default_value = (*source, 1)[:len(pin.default_value)]
        else:
            self.tree.links.new(source, pin)

    def math(self, op, a, b=0.0, c=0.0):
        node = self.new("Math", operation=op)
        for pin, value in zip(node.inputs, (a, b, c)):
            self.link(value, pin)
        return node.outputs[0]

    def mix(self, a, b, t, kind="MIX"):
        node = self.new("Mix", data_type="RGBA", blend_type=kind)
        for pin, value in ((node.inputs["Factor"], t), (node.inputs[6], a), (node.inputs[7], b)):
            self.link(value, pin)
        return node.outputs[2]

    def blend(self, a, b, t):
        return self.math("ADD", self.math("MULTIPLY", a, self.math("SUBTRACT", 1.0, t)), self.math("MULTIPLY", b, t))

    def smooth(self, a, b, t):
        node = self.new("MapRange", interpolation_type="SMOOTHSTEP")
        for pin, value in zip(node.inputs, (t, a, b, 0.0, 1.0)):
            self.link(value, pin)
        return node.outputs[0]

    def picture(self, path, data, uv=None):
        node = self.new("TexImage", interpolation="Linear")
        node.image = bpy.data.images.load(str(path), check_existing=True)
        node.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        if uv:
            self.link(uv, node.inputs[0])
        return node

    def split(self, color):
        node = self.new("SeparateColor")
        self.link(color, node.inputs[0])
        return node.outputs

    def bumps(self, color, strength):
        """Blender's green channel points the other way."""
        r, g, b = self.split(color)
        join, normal = self.new("CombineColor"), self.new("NormalMap")
        for pin, value in zip(join.inputs, (r, self.math("SUBTRACT", 1.0, g), b)):
            self.link(value, pin)
        self.link(join.outputs[0], normal.inputs["Color"])
        self.link(strength, normal.inputs["Strength"])
        self.link(normal.outputs[0], self.shader.inputs["Normal"])

    def corners(self):
        return self.new("VertexColor", layer_name="Color")


def ground():
    n = Nodes(clearing.GROUND)
    uv = n.new("UVMap").outputs[0]

    def scaled(k, turn=0.0):
        node = n.new("Mapping")
        n.link(uv, node.inputs["Vector"])
        node.inputs["Scale"].default_value = (k, k, 1)
        return node.outputs[0]

    layers = []
    for name, k in (("clearing_earth", 1.0), ("clearing_litter", 720 / 340), ("clearing_moss", 720 / 340)):
        at = scaled(k)
        d, m, b = (n.picture(TEXTURES / f"T_{name}_{key}.png", key != "D", at).outputs["Color"] for key in "DMN")
        layers.append((d, n.split(m), b))
    weather = n.split(n.picture(TEXTURES / "T_weather_M.png", True, scaled(720 / 1500)).outputs["Color"])
    corner = n.corners()
    r, g, light = n.split(corner.outputs["Color"])
    wet = corner.outputs["Alpha"]
    M = n.math
    (color, mask, bump), (color2, mask2, bump2), (color3, mask3, bump3) = layers
    high, rough = mask[2], mask[1]
    for weight, (c, m, b) in ((r, layers[1]), (g, layers[2])):
        over = M("ADD", M("SUBTRACT", M("MULTIPLY", weight, 1.7), 0.5), M("SUBTRACT", M("MULTIPLY", M("SUBTRACT", m[2], 0.5), 0.5), M("MULTIPLY", M("SUBTRACT", high, 0.5), 0.6)))
        t = n.smooth(0.0, 0.12, over)
        color, bump, high, rough = n.mix(color, c, t), n.mix(bump, b, t), n.blend(high, m[2], t), n.blend(rough, m[1], t)
    water, blood = M("SUBTRACT", M("MULTIPLY", wet, 2.0), 1.0), M("SUBTRACT", 1.0, M("MULTIPLY", wet, 2.0))
    level = M("MAXIMUM", M("MAXIMUM", water, blood), 0.0)
    depth = M("SUBTRACT", M("SUBTRACT", M("MULTIPLY", level, 1.5), M("MULTIPLY", high, 1.35)), 0.1)
    pool = n.smooth(0.0, 0.05, depth)
    damp = M("MULTIPLY", n.smooth(-0.34, 0.0, depth), M("GREATER_THAN", level, 0.03))
    red = M("GREATER_THAN", blood, 0.0)
    tone = n.mix((0.84, 0.88, 1.1), (1.16, 1.0, 0.84), n.smooth(0.25, 0.75, weather[2]))
    color = n.mix(color, tone, 0.55, "MULTIPLY")
    color = n.mix(color, n.mix((0.5, 0.5, 0.54), (0.62, 0.075, 0.07), red), damp, "MULTIPLY")
    liquid = n.mix((0.016, 0.024, 0.034), n.mix((0.22, 0.008, 0.008), (0.075, 0.002, 0.004), n.smooth(0.0, 0.4, depth)), red)
    color = n.mix(color, liquid, pool)
    shade = n.new("CombineColor")
    for pin in shade.inputs:
        n.link(light, pin)
    n.link(n.mix(color, shade.outputs[0], 1.0, "MULTIPLY"), n.shader.inputs["Base Color"])
    n.link(n.blend(n.blend(rough, 0.42, M("MULTIPLY", damp, 0.7)), 0.07, pool), n.shader.inputs["Roughness"])
    n.bumps(bump, M("MULTIPLY", 1.0, M("SUBTRACT", 1.0, pool)))
    return n.material


def painting(name, kind):
    name = "plants" if name == "plants_glow" else name
    if name == deadkit.MATERIAL:
        return BAKED / f"T_{deadkit.NAME}_{kind}.png"
    if name.startswith(sleepers.PREFIX):
        return BAKED / f"T_{name.removeprefix(sleepers.PREFIX)}_{kind}.png"
    return TEXTURES / f"T_{name}_{kind}.png"


def surface(name):
    if name == clearing.GROUND:
        return ground()
    n = Nodes(name)
    if name in ("brook_water", "blood_water"):
        n.shader.inputs["Base Color"].default_value = (0.02, 0.04, 0.06, 1) if name == "brook_water" else (0.16, 0.006, 0.008, 1)
        n.shader.inputs["Roughness"].default_value = 0.12
        return n.material
    paint = painting(name, "D")
    corner = n.corners().outputs["Color"]
    if not paint.is_file():
        own = blackwood.MATERIALS["plain"].get(name)
        n.link(n.mix(corner, own[0] if own else PLAIN.get(name, (0.25, 0.25, 0.3)), 1.0, "MULTIPLY"), n.shader.inputs["Base Color"])
        if own or name == "lamp":
            n.shader.inputs["Emission Color"].default_value = (*(own[3] if own else (1, 0.5, 0.16)), 1)
            if own and name == "glow_cap":
                n.link(corner, n.shader.inputs["Emission Color"])
            n.shader.inputs["Emission Strength"].default_value = own[4] if own else 6
        return n.material
    base = n.picture(paint, False)
    if name.startswith((sleepers.PREFIX, deadkit.MATERIAL)):
        base.image.alpha_mode = "CHANNEL_PACKED"
    color = n.mix(base.outputs["Color"], corner, 1.0, "MULTIPLY")
    n.link(color, n.shader.inputs["Base Color"])
    if name not in CUTOUTS and name not in GROWN and not name.startswith((sleepers.PREFIX, deadkit.MATERIAL)) and base.image.depth == 32 and min(base.image.pixels[3::4096]) < 0.1:
        CUTOUTS[name] = 0.2
    if name in CUTOUTS:
        # Light shines through leaves
        through, add, clear, out = n.new("BsdfTranslucent"), n.new("MixShader"), n.new("BsdfTransparent"), n.new("MixShader")
        n.link(color, through.inputs["Color"])
        add.inputs[0].default_value = CUTOUTS[name] * 0.6
        n.link(n.shader.outputs[0], add.inputs[1])
        n.link(through.outputs[0], add.inputs[2])
        n.link(n.math("GREATER_THAN", base.outputs["Alpha"], 0.4), out.inputs[0])
        n.link(clear.outputs[0], out.inputs[1])
        n.link(add.outputs[0], out.inputs[2])
        n.link(out.outputs[0], next(x for x in n.tree.nodes if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
        n.shader.inputs["Roughness"].default_value = 0.7
        n.shader.inputs["Specular IOR Level"].default_value = 0.2
        return n.material
    if painting(name, "N").is_file():
        n.bumps(n.picture(painting(name, "N"), True).outputs["Color"], 1.0)
        masks = n.split(n.picture(painting(name, "M"), True).outputs["Color"])
        n.link(masks[1], n.shader.inputs["Roughness"])
    n.shader.inputs["Specular IOR Level"].default_value = 0.4
    if name == "cap_skin":
        n.link(color, n.shader.inputs["Emission Color"])
        n.shader.inputs["Emission Strength"].default_value = blackwood.MATERIALS["painted"][name][2]
    return n.material


def mesh_of(part, material_for):
    """As build_stage.make_mesh, but at once instead of corner by corner."""
    mesh = bpy.data.meshes.new(part.name)
    sizes = np.array([len(f) for f in part.faces], np.int32)
    loops = np.concatenate([np.array(f[::-1], np.int32) for f in part.faces])
    verts = np.array(part.verts, np.float32) * (METRE, -METRE, METRE)
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set("co", verts.ravel())
    mesh.loops.add(len(loops))
    mesh.loops.foreach_set("vertex_index", loops)
    mesh.polygons.add(len(sizes))
    mesh.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
    slots = sorted(set(part.materials))
    for slot in slots:
        mesh.materials.append(material_for(slot))
    mesh.polygons.foreach_set("material_index", np.array([slots.index(m) for m in part.materials], np.int32))
    mesh.polygons.foreach_set("use_smooth", np.array(part.smooth, bool))
    colors = np.array([(*c, kit_ground.held(part, i, len(row) - 1 - k)) for i, row in enumerate(part.colors) for k, c in enumerate(row[::-1])], np.float32)
    mesh.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="CORNER").data.foreach_set("color", colors.ravel())
    mesh.uv_layers.new(name="UVMap").uv.foreach_set("vector", np.array([uv for row in part.uvs for uv in row[::-1]], np.float32).ravel())
    mesh.update(calc_edges=True)
    mesh.validate()
    return mesh


def put(mesh, name, at=(0, 0, 0), yaw=0.0, scale=1.0):
    item = bpy.data.objects.new(name, mesh)
    item.location = (at[0] * METRE, -at[1] * METRE, at[2] * METRE)
    item.rotation_euler, item.scale = (0, 0, -math.radians(yaw)), (scale,) * 3
    bpy.context.collection.objects.link(item)
    return item


def lamp(kind, energy, color, at, toward=None, **more):
    data = bpy.data.lights.new(kind, kind)
    data.energy, data.color = energy, color
    for key, value in more.items():
        setattr(data, key, value)
    item = bpy.data.objects.new(kind, data)
    item.location = (at[0] * METRE, -at[1] * METRE, at[2] * METRE)
    if toward:
        from mathutils import Vector
        item.rotation_euler = (Vector((toward[0], -toward[1], toward[2])) - Vector((at[0], -at[1], at[2]))).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(item)


def evening(points):
    """The light of CALM in openwood.py: a low, warm sun from the upper left, and leaves far above that let it through in patches."""
    lamp("SUN", 7.0, (1.0, 0.64, 0.34), (516, -661, 545), (0, 0, 0), angle=0.02)
    n = Nodes("Canopy")
    place, grain = n.new("TexCoord"), n.new("TexNoise")
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value, grain.inputs["Roughness"].default_value = 0.16, 5.0, 0.62
    n.link(place.outputs["Object"], grain.inputs["Vector"])
    shade, clear, mix_, out = n.new("BsdfDiffuse"), n.new("BsdfTransparent"), n.new("MixShader"), next(x for x in n.tree.nodes if x.type == "OUTPUT_MATERIAL")
    shade.inputs["Color"].default_value = (0, 0, 0, 1)
    n.link(n.smooth(0.47, 0.55, grain.outputs[0]), mix_.inputs[0])
    n.link(shade.outputs[0], mix_.inputs[1])
    n.link(clear.outputs[0], mix_.inputs[2])
    n.link(mix_.outputs[0], out.inputs["Surface"])
    for k, (x, y) in enumerate(points):
        bpy.ops.mesh.primitive_plane_add(size=120, location=(x * METRE + 47.4, -y * METRE + 60.6, 50))
        leaves = bpy.context.object
        leaves.data.materials.append(n.material)
        # Only the light of the sun knows it
        leaves.visible_camera = leaves.visible_diffuse = leaves.visible_glossy = leaves.visible_transmission = False


def crop(s, points, back=900, ahead=6200, side=3900):
    """Leaves only what a picture from one of the points can show, or the shadow of."""
    here = lambda x, y: any(a - back < x < a + ahead and abs(y - b) < side for a, b in points)
    for part in s.parts:
        keep = [i for i, f in enumerate(part.faces) if here(*part.verts[f[0]][:2])]
        if hasattr(part, "sway"):
            part.sway = {n: part.sway[i] for n, i in enumerate(keep) if i in part.sway}
        for key in ("faces", "uvs", "colors", "materials", "smooth"):
            values = getattr(part, key)
            setattr(part, key, [values[i] for i in keep])
    s.parts = [p for p in s.parts if p.faces]
    kept = []
    for thing in s.instances:
        if thing.get("many"):
            rows = [thing["many"][k:k + 6] for k in range(0, len(thing["many"]), 6)]
            rows = [r for r in rows if here(r[0], r[1])]
            if rows:
                kept.append({**thing, "many": [c for r in rows for c in r]})
        elif here(*thing["at"][:2]):
            kept.append(thing)
    s.instances = kept
    s.props = {t["mesh"]: s.props[t["mesh"]] for t in kept}
    s.lights = [l for l in s.lights if l["tag"] == "sun" or here(*l["at"][:2])]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--at", default="2700,6950")
    parser.add_argument("--zoom", type=float, default=1.35)
    parser.add_argument("--part")
    parser.add_argument("--stage")
    parser.add_argument("--exposure", type=float, default=0.0)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    begin = time.time()
    rpg_blender.reset_scene()
    bpy.context.scene.unit_settings.scale_length = 1.0
    points = [tuple(float(c) for c in at.split(",")) for at in args.at.split("/")]
    if args.stage:
        module = build_layout.load(args.stage)
        for other in ("redford", "gallowsgate", "bloodaltar", args.stage.lower()):
            blackwood.MATERIALS["plain"].update(getattr(build_layout.load(other), "MATERIALS", {}).get("plain", {}))
            CUTOUTS.update({name: 0.4 for name in getattr(build_layout.load(other), "MATERIALS", {}).get("cutout", {})})
        s = module.build()
        raised = lambda x, y: openwood.high(args.stage.lower(), x, y)
        crop(s, points)
    else:
        raised = lambda x, y: 0.0
        random.seed(77)
        s = Stage()
        planter = type("Free", (), {"taken": [], "rng": random.Random(5), "free": lambda *_: True})()
        blackwood.red_lane(s, planter)
        blackwood.passage(s, planter)
        s.clearing = clearing.compose(s, planter)
        clearing.lay(s, lambda x, y: 0.0)
    made = {}
    material_for = lambda name: made.get(name) or made.setdefault(name, surface(name))
    x, y = points[0]
    library = {name: prop for name, prop in s.props.items() if not args.part or name == args.part}
    meshes = {name: mesh_of(prop, material_for) for name, prop in library.items()}
    count = 0
    if args.part:
        put(meshes[args.part], args.part, (x, y, 0))
    else:
        for part in s.parts:
            put(mesh_of(part, material_for), part.name)
            count += part.triangles()
        for place in s.instances:
            rows = place.get("many") or [*place["at"], place["yaw"], place["scale"], 1.0]
            for k in range(0, len(rows), 6):
                put(meshes[place["mesh"]], place["mesh"], rows[k:k + 3], rows[k + 3], rows[k + 4])
                count += library[place["mesh"]].triangles()
        # Somebody to judge the floor by, on their feet
        sleepers.posed.__defaults__ = ("Idle", 0.0)
        for who, a, b in (("Mage", x, y), ("CursedKnight", x - 250, y - 420), ("CursedKnight", x + 130, y + 330), ("CarrionHound", x - 190, y + 270)):
            part = sleepers.sleeper(f"{who}{int(a)}", who, (a, b))[0]
            put(mesh_of(part, material_for), part.name, (0, 0, raised(a, b)))
    print(f"in all {count} triangles, {len(made)} materials: {', '.join(sorted(made))}")

    for l in s.lights:
        if l["tag"] == "sun":
            lamp("SPOT", 620000, (1.0, 0.60, 0.25), l["at"], l["toward"], spot_size=math.radians(2 * l["cone"]), spot_blend=0.35, shadow_soft_size=0.35)
        else:
            lamp("POINT", l["candelas"] * 6, l["color"], l["at"], shadow_soft_size=0.25)
    evening(points)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    sky = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = (0.6, 0.78, 1.0, 1), 0.34

    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = "CYCLES"
    devices = bpy.context.preferences.addons["cycles"].preferences
    devices.compute_device_type = "OPTIX"
    devices.get_devices()
    for device in devices.devices:
        device.use = device.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.denoiser = args.samples, True, "OPTIX"
    scene.cycles.max_bounces, scene.cycles.transparent_max_bounces, scene.cycles.sample_clamp_indirect = 4, 24, 4
    scene.view_settings.view_transform, scene.view_settings.exposure = "AgX", args.exposure
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.resolution_x, scene.render.resolution_y = args.width, args.width * 9 // 16
    print(f"in all {time.time() - begin:.0f} s to build")
    look = blackwood.CAMERA
    for index, (x, y) in enumerate(points):
        camera.data.sensor_fit, camera.data.angle, camera.data.clip_end = "HORIZONTAL", math.radians(look["fov"]), 500
        pitch, arm = math.radians(look["pitch"] + max(0, args.zoom - 1) * 8), look["arm"] * args.zoom * METRE
        camera.location = ((x + look["ahead"]) * METRE - math.cos(pitch) * arm, -y * METRE, 0.7 + raised(x, y) * METRE + math.sin(pitch) * arm)
        camera.rotation_euler = (math.pi / 2 - pitch, 0, -math.pi / 2)
        out = Path(args.out).resolve()
        scene.render.filepath = str(out if len(points) == 1 else out.with_stem(f"{out.stem}{index + 1}"))
        bpy.ops.render.render(write_still=True)
    print(f"in all {time.time() - begin:.0f} s")


if __name__ == "__main__":
    main()
