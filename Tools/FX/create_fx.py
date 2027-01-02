"""Imports the effect textures and creates the effect materials and the ice crystal. Safe to run again.

Run Tools/FX/make_textures.py first. Then:

    UnrealEditor-Cmd.exe <full path>/RPG.uproject -run=pythonscript -AllowCommandletRendering -script="<full path>/Tools/FX/create_fx.py"

Everything goes to /Game/FX. Source/RPG/FX finds it there and keeps the plain engine shapes while it is missing.
"""

import json
import math
from pathlib import Path

import unreal

FOLDER = "/Game/FX"
TEXTURES = f"{FOLDER}/Textures"
# Seen small and from any distance, so these are filtered and have mipmaps. All other sheets are smoothed when they are seen large.
SMOOTH = ("Runes", "Fog")

assets = unreal.EditorAssetLibrary
editing = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
Output = unreal.MaterialProperty


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


# Textures

def import_texture(path, srgb, smooth):
    require(path.is_file(), f"Missing {path}. Run Tools/FX/make_textures.py first.")
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(path))
    task.set_editor_property("destination_path", TEXTURES)
    task.set_editor_property("destination_name", path.stem)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    tools.import_asset_tasks([task])
    texture = assets.load_asset(f"{TEXTURES}/{path.stem}") if assets.does_asset_exist(f"{TEXTURES}/{path.stem}") else None
    require(isinstance(texture, unreal.Texture2D), f"{path.name} did not become a texture")
    # RGBA8. Block compression would smear the shades of the ramp into each other.
    texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)
    texture.set_editor_property("srgb", srgb)
    texture.set_editor_property("filter", unreal.TextureFilter.TF_TRILINEAR if smooth else unreal.TextureFilter.TF_BILINEAR)
    texture.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE if smooth else unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    texture.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_EFFECTS)
    texture.set_editor_property("never_stream", True)
    texture.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
    texture.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    require(assets.save_loaded_asset(texture, False), f"Cannot save {path.stem}")
    return texture


# Materials

class Graph:
    """One material being rebuilt from nothing around a single block of shader code."""

    def __init__(self, name, **properties):
        self.path = f"{FOLDER}/{name}"
        if assets.does_asset_exist(self.path):
            self.material = assets.load_asset(self.path)
            editing.delete_all_material_expressions(self.material)
        else:
            self.material = tools.create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
        require(self.material, f"Cannot create {self.path}")
        for key, value in properties.items():
            self.material.set_editor_property(key, value)
        self.count = 0

    def node(self, kind, inputs=None, **properties):
        self.count += 1
        item = editing.create_material_expression(self.material, getattr(unreal, "MaterialExpression" + kind), -200 * self.count, 0)
        require(item, f"{self.path}: cannot create {kind}")
        for name, value in properties.items():
            item.set_editor_property(name, value)
        for pin, source in (inputs or {}).items():
            require(editing.connect_material_expressions(source, "", item, pin), f"{self.path}: no pin '{pin}' on {kind}")
        return item

    def scalar(self, name, value):
        return self.node("ScalarParameter", parameter_name=name, default_value=value)

    def vector(self, name, value):
        # The first output of a vector parameter has no alpha, so alpha is not used.
        return self.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*value, 1.0))

    def texture(self, name, value, sampler):
        item = self.node("TextureObjectParameter", parameter_name=name, texture=value)
        item.set_editor_property("sampler_type", sampler)
        return item

    def instance_data(self, default, index):
        return self.node("PerInstanceCustomData", const_default_value=default, data_index=index)

    def local(self):
        """Position on the shape, from -50 to 50 for engine shapes, whatever the instance's scale."""
        return self.node("LocalPosition", local_origin=unreal.LocalPositionOrigin.INSTANCE)

    def code(self, code, inputs, kind=unreal.CustomMaterialOutputType.CMOT_FLOAT4):
        item = self.node("Custom", code=code, output_type=kind, description=self.path.rsplit("/", 1)[1])
        pins = []
        for name in inputs:
            pin = unreal.CustomInput()
            pin.set_editor_property("input_name", name)
            pins.append(pin)
        item.set_editor_property("inputs", pins)
        for name, source in inputs.items():
            require(editing.connect_material_expressions(source, "", item, name), f"{self.path}: no pin {name} on the code")
        return item

    def split(self, source):
        """Colour and alpha of a float4."""
        return (self.node("ComponentMask", {"": source}, r=True, g=True, b=True, a=False),
                self.node("ComponentMask", {"": source}, r=False, g=False, b=False, a=True))

    def finish(self, outputs):
        for output, source in outputs.items():
            require(editing.connect_material_property(source, "", output), f"{self.path}: cannot connect {output}")
        # The game runs with -game, where missing usage flags are not added automatically.
        for usage in (unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, unreal.MaterialUsage.MATUSAGE_STATIC_MESH):
            editing.set_base_material_usage(self.material, usage, True)
        errors = editing.recompile_material(self.material)
        require(not errors, f"{self.path} does not compile: {errors}")
        require(assets.save_loaded_asset(self.material, False), f"Cannot save {self.path}")
        unreal.log(f"Created {self.path}")


# Colour is premultiplied and opacity only says how much of the background it hides, so one material covers everything from pure
# light to solid smoke. Translucent, so no scene depth is written and the pixel pass draws no outline around effects.
GLOWING = {
    "blend_mode": unreal.BlendMode.BLEND_ALPHA_COMPOSITE,
    "shading_model": unreal.MaterialShadingModel.MSM_UNLIT,
    "two_sided": True,
}

# Per instance data. Must match ERPGFXData in Source/RPG/FX/RPGFXField.cpp.
DATA = {"Frame": (0.0, 0), "RampA": (0.0, 1), "RampB": (0.0, 2), "Opacity": (1.0, 3), "Glow": (1.0, 4), "Cover": (1.0, 5),
        "Progress": (1.0, 6), "SizeX": (100.0, 7), "SizeY": (100.0, 8), "TintR": (1.0, 9), "TintG": (1.0, 10), "TintB": (1.0, 11)}

RAMP = """
#define RAMP(Heat, Row) Ramps.SampleLevel(RampsSampler, float2((saturate(Heat) * 15.0 + 0.5) / 16.0, (Row + 0.5) / 16.0), 0).rgb
float2 Local = saturate(P.xy * 0.01 + 0.5);
float3 Tint = float3(TintR, TintG, TintB);
"""

SPRITE = RAMP + """
float Index = floor(Frame + 0.5);
float2 Cell = float2(fmod(Index, Columns), floor(Index / Columns));
float2 UV = (Cell + clamp(Local, 0.002, 0.998)) / float2(Columns, Rows);
float4 Texel = Sheet.SampleLevel(SheetSampler, UV, 0);
float3 Color = lerp(RAMP(Texel.r, RampA), RAMP(Texel.r, RampB), step(0.5, Texel.g));
// Hot shades shine brighter than the ramp can store, which makes only the cores bloom.
Color *= Tint * Glow * Brightness * (1.0 + 1.1 * pow(Texel.r, 4.0));
float Alpha = Texel.a * saturate(Opacity) * Fade;
return float4(Color * Alpha, Alpha * saturate(Cover));
"""

GROUND = RAMP + """
float Index = floor(Frame + 0.5);
float2 Cell = float2(fmod(Index, Columns), floor(Index / Columns));
float2 UV = (Cell + clamp(Local, 0.002, 0.998)) / float2(Columns, Rows);
// Local is continuous, so its derivatives pick the mipmap without a seam between frames.
float2 Scale = 1.0 / float2(Columns, Rows);
float4 Texel = Sheet.SampleGrad(SheetSampler, UV, DDX(Local) * Scale, DDY(Local) * Scale);
float3 Color = lerp(RAMP(Texel.r / max(Texel.a, 0.1), RampA), RAMP(Texel.r / max(Texel.a, 0.1), RampB), step(0.5, Texel.g / max(Texel.a, 0.1)));
Color *= Tint * Glow * Brightness * (1.0 + 0.6 * pow(Texel.r, 4.0));
// Marks are written from the top clockwise until Progress reaches 1, with a bright pen.
float2 Out = Local - 0.5;
float Turn = frac(atan2(Out.x, -Out.y) / 6.2831853 + 1.0);
float Written = Progress >= 1.0 ? 1.0 : step(Turn, Progress);
float Pen = Progress >= 1.0 ? 0.0 : Written * saturate(1.0 - (Progress - Turn) * 9.0);
float Alpha = Texel.a * saturate(Opacity) * Written;
return float4(Color * (1.0 + Pen * 1.5) * Alpha, Alpha * saturate(Cover));
"""

# Drawn in centimetres instead of from a texture, so that lines are equally thick at every size and the outline is
# exactly the area that hurts. Frame selects the shape. Same steps as Scene.telegraph in preview.py.
TELEGRAPH = RAMP + """
#define INK(Mask, Value, Strength) if ((Mask) && (Strength) > Alpha) { Heat = Value; Alpha = Strength; }
static const float Bayer[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
const float Texel = 3.0;
float2 Size = float2(SizeX, SizeY);
float2 Q = (floor(P.xy * 0.01 * Size / Texel) + 0.5) * Texel;
uint2 Grid = uint2(int2(floor(Q / Texel)) + 4096) & 3;
float Noise = (Bayer[Grid.y * 4 + Grid.x] + 0.5) / 16.0;
float Heat = 0.0;
float Alpha = 0.0;
int Shape = int(Frame + 0.5);

if (Shape == 1)
{
	// Lane: runs along +X
	float Along = Q.x + Size.x * 0.5;
	float Side = abs(Q.y);
	float Edge = min(min(Along, Size.x - Along), Size.y * 0.5 - Side);
	float Front = Progress * Size.x;
	INK(Edge > 0.0, 0.3, 0.16)
	INK(Edge > 0.0 && Along < Front && Noise < 0.42 + 0.3 * Along / max(Front, 1.0), 0.42, 0.42)
	INK(Edge > 9.0 && frac((Along + Side * 0.9 - Progress * 160.0) / 66.0 + 8.0) * 66.0 < 9.0, 0.58, 0.7)
	INK(Edge > 0.0 && abs(Along - Front) < 6.0, 0.8, 1.0)
	INK(Edge > 0.0 && Edge < 5.0, 0.64, 1.0)
}
else if (Shape == 2)
{
	// Shock front: the crest is where it hurts, flames are torn off behind it. Progress is the radius in cm.
	float Distance = length(Q);
	float Angle = atan2(Q.y, Q.x);
	float Behind = Progress - Distance;
	float Licks = 0.5 + 0.28 * sin(Angle * 23.0 + Progress * 0.021) + 0.22 * sin(Angle * 41.0 - Progress * 0.034);
	float Deep = 26.0 + 95.0 * Licks * Licks;
	INK(Behind > 0.0 && Behind < Deep * 1.7 && Noise > 0.35 + 0.6 * Behind / (Deep * 1.7), 0.3, 0.45)
	INK(Behind > 0.0 && Behind < Deep, 0.62 - 0.3 * Behind / Deep, 0.85)
	INK(abs(Behind) < 21.0, 0.75, 0.95)
	INK(abs(Behind) < 10.0, 0.98, 1.0)
}
else
{
	// Circle
	float Radius = Size.x * 0.5;
	float Distance = length(Q);
	float Edge = Radius - Distance;
	float Front = Progress * Radius;
	float Band = min(26.0, Radius * 0.2);
	float Count = max(8.0, round(Radius * 6.2831853 / 46.0));
	float Sector = frac((atan2(Q.y, Q.x) / 6.2831853 + Progress * 0.1) * Count + Count);
	INK(Edge > 0.0, 0.3, 0.14)
	INK(Edge > 0.0 && Distance < Front && Noise < 0.25 + 0.5 * pow(Distance / max(Front, 1.0), 2.0), 0.42, 0.42)
	INK(Edge > 0.0 && abs(Distance - Front) < 4.5, 0.8, 1.0)
	INK(Edge > Band * 0.45 && Edge < Band * 1.35 && abs(Sector - 0.5) * 46.0 < (Band * 1.35 - Edge) * 0.55, 0.62, 0.9)
	INK(Edge > 0.0 && abs(Edge - Band * 1.6) < 2.5, 0.55, 0.7)
	INK(Edge > 0.0 && Edge < 6.0, 0.66, 1.0)
}
float3 Color = lerp(RAMP(Heat, RampA), RAMP(Heat, RampB), step(0.9, Heat)) * Tint * Glow * Brightness * 1.15;
Alpha *= saturate(Opacity);
return float4(Color * Alpha, Alpha * saturate(Cover));
"""

SHIELD = """
// Facing is 0 in the middle of the bubble and 1 at its rim.
float Edge = sqrt(saturate(1.0 - (1.0 - Facing) * (1.0 - Facing)));
float Rim = pow(Edge, 7.0);
float Peak = max(max(Color.r, Color.g), max(Color.b, 0.001));
float3 Hue = Color / Peak;
float3 Other = max(max(Second.r, Second.g), Second.b) > 0.001 ? Second / max(max(Second.r, Second.g), Second.b) : Hue;
// The spell sends about 0.35 at rest and ten times that when it is hit. This keeps both readable.
float Power = pow(Peak / 0.35, 0.35);
float Lit = saturate(0.55 + 0.5 * dot(Normal, normalize(float3(0.3, 0.75, 0.5))));
float3 Q = P * 0.02;
float Threads = min(abs(sin(Q.x * 3.1 + sin(Q.y * 4.3 + Time * 0.7) * 1.7 + Q.z * 2.0)), abs(sin(Q.y * 3.7 + sin(Q.z * 3.9 - Time * 0.9) * 1.5)));
float Thread = step(Threads, 0.035);
float Gloss = step(0.965, dot(Normal, normalize(float3(-0.35, -0.42, 0.84))));
float Amount = 0.06 + 1.1 * Rim * (0.3 + 0.7 * Lit) + Thread * 0.3 * Edge + Gloss * 0.6;
Amount = floor(saturate(Amount) * 8.0 + 0.5) / 8.0;
float3 Body = lerp(Hue * 0.5, lerp(Hue, 1.0, 0.65), saturate(Rim * Lit + Gloss));
Body = lerp(Body, Other, saturate(Thread + Rim * (1.0 - Lit)) * 0.8);
return float4(Body * Amount * 1.6 * Power * Brightness, Amount * 0.35);
"""

FACETS = """
// One flat normal per face, whatever the mesh stores.
float3 Across = DDX(Parameters.WorldPosition_CamRelative);
float3 Down = DDY(Parameters.WorldPosition_CamRelative);
float3 Facet = normalize(cross(Across, Down) + float3(0.0, 0.0, 1e-6));
return dot(Facet, View3) < 0.0 ? -Facet : Facet;
"""

ICE = """
// Deep in the middle, white at the tip and on the faces that look up to the left.
float Height = saturate(P.z * 0.01 + 0.5);
float Light = saturate(0.5 + 0.5 * dot(Facet, normalize(float3(-0.35, -0.6, 0.72))));
float Streak = frac(sin(dot(floor(P * 0.11), float3(12.99, 78.23, 37.72))) * 43758.55);
float Heat = 0.25 + 0.45 * Light + 0.3 * smoothstep(0.7, 1.0, Height) + (Streak - 0.5) * 0.12;
Heat = floor(saturate(Heat) * 8.0 + 0.5) / 8.0;
return float4(lerp(Color * 0.12, lerp(Color, 1.0, 0.5), Heat), Heat);
"""


def sheet_material(name, code, sheets, ramps, fade):
    g = Graph(name, **GLOWING)
    inputs = {"P": g.local()}
    for key, (default, index) in DATA.items():
        inputs[key] = g.instance_data(default, index)
    inputs["Ramps"] = g.texture("Ramps", ramps, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    inputs["Brightness"] = g.scalar("Brightness", 1.0)
    if sheets:
        inputs["Sheet"] = g.texture("Sheet", sheets, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        inputs["Columns"] = g.scalar("Columns", 4.0)
        inputs["Rows"] = g.scalar("Rows", 4.0)
    if fade:
        # Softens the line where a sprite meets a wall or the floor. Marks on the ground would fade themselves away.
        inputs["Fade"] = g.node("DepthFade", opacity_default=1.0, fade_distance_default=14.0)
    color, alpha = g.split(g.code(code, inputs))
    g.finish({Output.MP_EMISSIVE_COLOR: color, Output.MP_OPACITY: alpha})


def shield_material():
    g = Graph("M_FX_Shield", **{**GLOWING, "two_sided": False})
    color, alpha = g.split(g.code(SHIELD, {
        "P": g.local(),
        "Facing": g.node("Fresnel", exponent=1.0, base_reflect_fraction=0.0),
        "Normal": g.node("PixelNormalWS"),
        "Color": g.vector("Color", (0.06, 0.13, 0.35)),
        "Second": g.vector("SecondColor", (0.0, 0.0, 0.0)),
        "Brightness": g.scalar("Brightness", 1.0),
        "Time": g.node("Time"),
    }))
    g.finish({Output.MP_EMISSIVE_COLOR: color, Output.MP_OPACITY: alpha})


def ice_material():
    """Lit and opaque, so it writes depth and the pixel pass outlines it like any other solid thing."""
    g = Graph("M_FX_Ice", tangent_space_normal=False, two_sided=False, blend_mode=unreal.BlendMode.BLEND_OPAQUE,
              shading_model=unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    facet = g.code(FACETS, {"View3": g.node("CameraVectorWS")}, unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    color, heat = g.split(g.code(ICE, {"P": g.local(), "Facet": facet, "Color": g.vector("Color", (0.3, 0.7, 1.0))}))
    inner = g.node("Multiply", {"A": color, "B": g.scalar("InnerGlow", 0.45)})
    g.finish({
        Output.MP_BASE_COLOR: color,
        Output.MP_NORMAL: facet,
        Output.MP_ROUGHNESS: g.scalar("Roughness", 0.12),
        Output.MP_SPECULAR: g.scalar("Specular", 0.8),
        Output.MP_EMISSIVE_COLOR: g.node("Multiply", {"A": inner, "B": heat}),
    })


# Crystal

def crystal_mesh():
    """A six-sided crystal, 100 cm tall and centred like the engine's cone. The game uses that cone when this is missing."""
    path = f"{FOLDER}/SM_FX_Crystal"
    mesh = assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset("SM_FX_Crystal", FOLDER, unreal.StaticMesh, None)
    require(mesh, f"Cannot create {path}")
    shape = unreal.StaticMesh.create_static_mesh_description()
    group = shape.create_polygon_group()
    shape.set_polygon_group_material_slot_name(group, "Ice")

    def face(corners):
        ids = []
        for corner in corners:
            vertex = shape.create_vertex()
            shape.set_vertex_position(vertex, unreal.Vector(*corner))
            ids.append(shape.create_vertex_instance(vertex))
        shape.create_triangle(group, ids)

    def ring(radius, height, lift=0.0):
        return [(math.cos(math.tau * i / 6) * radius, math.sin(math.tau * i / 6) * radius, height + lift * math.sin(i * 2.4)) for i in range(6)]

    foot, low, high, tip = (0.0, 0.0, -50.0), ring(30, -38), ring(42, 8, 8), (6.0, -4.0, 50.0)
    for i in range(6):
        j = (i + 1) % 6
        face((foot, low[i], low[j]))
        face((low[i], high[i], high[j]))
        face((low[i], high[j], low[j]))
        face((high[i], tip, high[j]))
    mesh.build_from_static_mesh_descriptions([shape], False, False)
    slot = unreal.StaticMaterial()
    slot.set_editor_property("material_interface", assets.load_asset(f"{FOLDER}/M_FX_Ice"))
    slot.set_editor_property("material_slot_name", "Ice")
    mesh.set_editor_property("static_materials", [slot])
    require(assets.save_loaded_asset(mesh, False), f"Cannot save {path}")
    unreal.log(f"Created {path}")


def main():
    source = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())) / "Tools" / "FX" / "out"
    require((source / "sheets.json").is_file(), f"{source} is empty. Run Tools/FX/make_textures.py first.")
    layout = json.loads((source / "sheets.json").read_text(encoding="utf-8"))
    ramps = import_texture(source / "T_FX_Ramps.png", srgb=True, smooth=False)
    sheets = {name: import_texture(source / f"T_FX_{name}.png", srgb=False, smooth=name in SMOOTH) for name in layout["sheets"]}

    sheet_material("M_FX_Sprite", SPRITE, sheets["Comet"], ramps, fade=True)
    sheet_material("M_FX_Ground", GROUND, sheets["Runes"], ramps, fade=False)
    sheet_material("M_FX_Telegraph", TELEGRAPH, None, ramps, fade=False)
    shield_material()
    ice_material()
    try:
        crystal_mesh()
    except Exception as error:  # Optional: splinters of ice are cones without it.
        unreal.log_warning(f"SM_FX_Crystal was not created: {error}")
    unreal.log(f"Imported {len(sheets) + 1} effect textures from {source}")


main()
