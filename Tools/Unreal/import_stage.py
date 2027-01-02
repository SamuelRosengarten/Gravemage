"""Imports a stage that Tools/Blender/build_stage.py has built. Safe to run again. Without --stage it is the courtyard.

    python Tools/Textures/draw.py ; python Tools/Textures/process.py ; python Tools/Textures/plants.py ; python Tools/Textures/creatures.py
    blender --background --python Tools/Blender/build_stage.py -- --stage Blackwood --out Tools/Blender/out/Blackwood
    UnrealEditor-Cmd.exe <full path>/RPG.uproject -run=pythonscript -AllowCommandletRendering -script="<full path>/Tools/Unreal/import_stage.py --stage Blackwood"

All stages share the painted textures and materials in /Game/Environment/Courtyard. The courtyard imports all of them, together
with the gore. Another stage only adds its own surfaces, which it lists as MATERIALS (see build_layout.py).

The dead that lie and hang in all of them are painted by Tools/Blender/corpses.py. --dead-only brings in that painting and its
material MI_the_dead. It has to be done once before the models, and again when the painting has changed.

Options: --materials-only, --meshes-only, --dead-only. The pieces of gore come from Tools/Blender/armoury.py and import_assets.py
"""

import json
import sys
from pathlib import Path

import unreal

PROJECT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
sys.path.insert(0, str(PROJECT / "Tools" / "Unreal"))
sys.dont_write_bytecode = True

from graph import Graph, Output, assets, editing, tools

TEXTURES, MATERIALS = "/Game/Environment/Courtyard/Textures", "/Game/Environment/Courtyard/Materials"
Compression, Blend = unreal.TextureCompressionSettings, unreal.BlendMode

# Painted surfaces: (roughness scale, normal strength, glow)
PAINTED = {
    "floor_flagstone": (0.8, 1.2, 0.0), "wall_brick": (1.0, 1.3, 0.0), "wall_trim": (1.0, 1.1, 0.0), "roof_tiles": (0.9, 1.3, 0.0),
    "wood_planks": (1.0, 1.0, 0.0), "cliff_rock": (1.0, 1.4, 0.0), "ground_grass": (1.0, 1.0, 0.0), "bark_leaves": (1.0, 1.0, 0.0),
    "built_stone": (1.0, 1.1, 0.0), "built_timber": (1.0, 1.0, 0.0), "built_iron": (1.0, 1.0, 0.0), "built_canvas": (1.0, 0.9, 0.0), "built_moss": (1.0, 1.0, 0.0),
}
CUTOUTS = {"decal_ivy": 0.0, "window_stained": 1.8, "door_wood": 0.0, "plants": 0.0, "plants_glow": 0.55, "pine_bough": 0.0}
# Surfaces that use the painting of another one
SAME_PAINTING = {"plants_glow": "plants"}
# Flat colours: (colour, roughness, metal, glow colour, glow strength)
PLAIN = {
    "flesh": ((0.3, 0.012, 0.018), 0.2, 0.0, (0, 0, 0), 0.0),
    "fat": ((0.62, 0.4, 0.22), 0.3, 0.0, (0, 0, 0), 0.0),
    "guts": ((0.5, 0.13, 0.13), 0.16, 0.0, (0, 0, 0), 0.0),
    "skin": ((0.3, 0.27, 0.24), 0.6, 0.0, (0, 0, 0), 0.0),
    "bone": ((0.62, 0.55, 0.42), 0.7, 0.0, (0, 0, 0), 0.0),
    "cloth": ((0.5, 0.03, 0.05), 0.9, 0.0, (0, 0, 0), 0.0),
    "wax": ((0.75, 0.66, 0.5), 0.45, 0.0, (1.0, 0.5, 0.2), 0.12),
    "iron": ((0.5, 0.5, 0.55), 0.42, 0.7, (0, 0, 0), 0.0),
    "crystal": ((0.55, 0.02, 0.04), 0.12, 0.0, (1.0, 0.03, 0.05), 1.6),
    "lamp": ((1.0, 0.7, 0.4), 0.5, 0.0, (1.0, 0.5, 0.16), 6.0),
    "ember": ((0.3, 0.08, 0.2), 0.8, 0.0, (1.0, 0.1, 0.55), 1.3),
}

# What the wind does to a surface. Everything that is not listed stands still and keeps the cheaper master without movement.
# Bend: how far (cm) something 620 high leans over in a gust. All parts of a tree need the same value, or it comes apart.
# Flutter: how far tips and canvas shiver. Lay: how far a gust lays the tips over. Yield: how far they make way for the player.
# Hang: the picture hangs from its upper edge. HangBelow: what is below the origin of the model swings from it, as banners do.
TREE = {"Bend": 9.0}
PLANT = {"Flutter": 3.0, "Lay": 13.0, "Yield": 38.0, "ByHeight": 1.0, "Upward": 0.78, "Through": 0.9}
WIND = {
    "bark_dead": TREE, "leaves_red": {**TREE, "Flutter": 2.6}, "bark_leaves": {**TREE, "Flutter": 2.6}, "tent_cloth": {**TREE, "Flutter": 2.6},
    "pine_bough": {**TREE, "Flutter": 5.0, "Lay": 4.0, "Yield": 20.0},
    "leaf_spray": {**TREE, "Flutter": 7.0, "Lay": 5.0, "Yield": 26.0}, "decal_ivy": {"Flutter": 4.0, "Lay": 2.5, "Hang": 1.0},
    "flesh": TREE, "fat": TREE, "guts": TREE, "skin": TREE, "bone": TREE, "iron": TREE, "the_dead": TREE, "cloth": {**TREE, "HangBelow": 1.0},
    "plants": PLANT, "plants_glow": PLANT, "reeds": {**TREE, "Flutter": 7.0, "Lay": 12.0, "Yield": 40.0}, "fish_net": {"Flutter": 3.0, "Lay": 2.0, "Hang": 1.0}, "web": {"Flutter": 1.5, "Lay": 1.0, "Hang": 1.0},
    "banner_cloth": {"Flutter": 5.0, "Lay": 6.0, "Hang": 1.0},
    "woven_blood": TREE, "blood_thread": TREE,
    "old_bark": TREE, "cap_skin": {"Bend": 4.0}, "leaf_mass": {**TREE, "Flutter": 3.5, "Lay": 3.0, "Yield": 0.0}, "undergrowth": PLANT,
    "grove_leaf": {"Flutter": 3.0, "Lay": 2.0}, "grove_herb": PLANT,
}
# How wet a surface is. Damp: darkness and sheen in changing patches. Puddles: the share of level ground that is under water.
# Follow: how closely the water keeps to the joints of the painting. Pool: the colour of the water. Patch: how much the ground shifts between cold and warm. Shade: how much its hollows darken.
WATER, RED_WATER = (0.02, 0.026, 0.038), (0.065, 0.006, 0.010)
WET = {
    "built_stone": {"Damp": 0.5, "Patch": 0.25, "Shade": 0.3},
    "floor_flagstone": {"Calm": 0.35, "NormalStrength": 0.7, "Specular": 0.3, "Damp": 0.62, "Puddles": 0.05, "Follow": 0.3, "Patch": 0.5, "Shade": 0.5, "Pool": WATER}, "forest_road": {"Calm": 0.35, "NormalStrength": 0.5, "Specular": 0.2, "Damp": 0.4, "Puddles": 0.02, "Follow": 0.28, "Patch": 0.18, "Shade": 0.35, "Pool": RED_WATER},
    "forest_floor": {"Calm": 0.3, "NormalStrength": 0.45, "Specular": 0.2, "Damp": 0.35, "Puddles": 0.025, "Patch": 0.22, "Shade": 0.4, "Pool": WATER}, "ground_grass": {"Calm": 0.45, "Specular": 0.25, "Damp": 0.4, "Puddles": 0.04, "Patch": 0.8, "Shade": 0.5, "Pool": WATER},
    "swamp_mud": {"Calm": 0.66, "Specular": 0.3, "Damp": 0.7, "Puddles": 0.1, "Patch": 0.25, "Shade": 0.45, "Pool": RED_WATER}, "wet_planks": {"Calm": 0.25, "Specular": 0.3, "Damp": 0.8, "Puddles": 0.04, "Follow": 0.25, "Patch": 0.3, "Shade": 0.3, "Pool": RED_WATER},
    "wall_brick": {"Damp": 0.5, "Patch": 0.35, "Shade": 0.4}, "wall_trim": {"Damp": 0.5, "Patch": 0.35, "Shade": 0.3}, "cliff_rock": {"Damp": 0.7, "Patch": 0.6, "Shade": 0.4}, "roof_tiles": {"Damp": 0.75, "Patch": 0.3, "Shade": 0.3},
    "rutted_mud": {"Calm": 0.66, "NormalStrength": 0.5, "Specular": 0.25, "Damp": 0.6, "Puddles": 0.04, "Patch": 0.2, "Shade": 0.4, "Pool": (0.03, 0.026, 0.028)}, "rusted_iron": {"Damp": 0.6, "Patch": 0.3, "Shade": 0.3},
    "altar_marble": {"Damp": 0.85, "Puddles": 0.11, "Follow": 0.2, "Patch": 0.25, "Shade": 0.3, "Pool": RED_WATER}, "soaked_carpet": {"Damp": 0.8, "Puddles": 0.06, "Patch": 0.2, "Shade": 0.3, "Pool": RED_WATER},
    "bone_wall": {"Damp": 0.4, "Patch": 0.3, "Shade": 0.4}, "quiet_marble": {"Damp": 0.5, "Patch": 0.1, "Shade": 0.15}, "quiet_slabs": {"Damp": 0.45, "Patch": 0.12, "Shade": 0.2},
}
# The painting of all the dead lies in Tools/Blender/baked
DEAD = "TheDead"
# Differs from the defaults of the masters
EXTRA = {"decal_blood": {"Roughness": 0.13}, "glow_cap": {"Painted": 1.0}, "leaf_spray": {"Upward": 0.62, "Through": 1.1}, "pine_bough": {"Upward": 0.6, "Through": 1.0},
         "leaf_mass": {"Upward": 0.5, "Through": 1.0, "Calm": 0.0, "Roughness": 0.7}, "undergrowth": {"Upward": 0.7, "Through": 0.8, "Calm": 0.0, "Roughness": 0.75},
         "grove_leaf": {"Upward": 0.35, "Through": 1.0, "Calm": 0.0, "Roughness": 0.75}, "grove_herb": {"Upward": 0.5, "Through": 0.8, "Calm": 0.0, "Roughness": 0.75}}


def import_textures(names=None):
    """All textures, or only those of the named surfaces."""
    result = {}
    for path in [*sorted((PROJECT / "Tools" / "Textures" / "out").glob("T_*.png")), *sorted((PROJECT / "Tools" / "Blender" / "baked").glob(f"T_{DEAD}_*.png"))]:
        if names is not None and path.stem[2:].rsplit("_", 1)[0] not in names:
            continue
        task = unreal.AssetImportTask()
        for name, value in (("filename", str(path)), ("destination_path", TEXTURES), ("automated", True), ("replace_existing", True), ("save", False)):
            task.set_editor_property(name, value)
        tools.import_asset_tasks([task])
        texture = assets.load_asset(f"{TEXTURES}/{path.stem}")
        if not texture:
            raise RuntimeError(f"{path.name} was not imported")
        kind = path.stem.rsplit("_", 1)[1]
        texture.set_editor_property("srgb", kind == "D")
        texture.set_editor_property("compression_settings", {"D": Compression.TC_BC7, "N": Compression.TC_NORMALMAP, "M": Compression.TC_MASKS}[kind])
        texture.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP if kind == "N" else unreal.TextureGroup.TEXTUREGROUP_WORLD)
        if path.stem.startswith("T_fx"):
            # Mips would mix neighbouring frames
            texture.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        if path.stem == "T_plants_D":
            # Blades one texel wide would vanish from the smaller mipmaps.
            texture.set_editor_property("do_scale_mips_for_alpha_coverage", True)
            texture.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(0.0, 0.0, 0.0, 0.3333))
        assets.save_loaded_asset(texture, False)
        result[path.stem] = texture
    unreal.log(f"Imported {len(result)} textures")
    return result


def import_sprites():
    """The leaves, moths and crows of the sprite field, with the same settings as its other sheets in Tools/FX/create_fx.py."""
    folder = "/Game/FX/Textures"
    task = unreal.AssetImportTask()
    for name, value in (("filename", str(PROJECT / "Tools" / "Textures" / "out" / "FX_Nature.png")), ("destination_path", folder), ("destination_name", "T_FX_Nature"), ("automated", True), ("replace_existing", True), ("save", False)):
        task.set_editor_property(name, value)
    tools.import_asset_tasks([task])
    texture = assets.load_asset(f"{folder}/T_FX_Nature")
    if not texture:
        raise RuntimeError("FX_Nature.png was not imported")
    for name, value in (("compression_settings", Compression.TC_VECTOR_DISPLACEMENTMAP), ("srgb", False), ("filter", unreal.TextureFilter.TF_NEAREST), ("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS),
                        ("lod_group", unreal.TextureGroup.TEXTUREGROUP_EFFECTS), ("never_stream", True), ("address_x", unreal.TextureAddress.TA_CLAMP), ("address_y", unreal.TextureAddress.TA_CLAMP)):
        texture.set_editor_property(name, value)
    assets.save_loaded_asset(texture, False)


def sampler(g, name, texture, uvs=None):
    kind = {"D": unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, "N": unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, "M": unreal.MaterialSamplerType.SAMPLERTYPE_MASKS}[name]
    return g.node("TextureSampleParameter2D", {"UVs": uvs} if uvs else None, parameter_name=name, texture=texture, sampler_type=kind)


def grime(g):
    """The brightness painted into the vertices. It arrives as sRGB, so the power brings it back to linear."""
    return g.node("Power", {"Base": g.node("VertexColor")}, const_exponent=2.2)


def code_node(g, name, code, inputs, kind=unreal.CustomMaterialOutputType.CMOT_FLOAT3):
    """A block of shader code. Its pins are the names of the inputs, each a node or a node and one of its outputs."""
    item = g.node("Custom", code=code, output_type=kind, description=name)
    pins = []
    for key in inputs:
        pin = unreal.CustomInput()
        pin.set_editor_property("input_name", key)
        pins.append(pin)
    item.set_editor_property("inputs", pins)
    for key, source in inputs.items():
        source, output = source if isinstance(source, tuple) else (source, "")
        if not editing.connect_material_expressions(source, output, item, key):
            raise RuntimeError(f"{g.path}: no pin {key} on {name}")
    return item


ONE = unreal.CustomMaterialOutputType.CMOT_FLOAT1


def world(g):
    """The place in the world, before the wind moves it."""
    return g.node("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)


def local(g):
    """The place on the model, whatever the instance's scale and turn. Z is the height above its foot."""
    return g.node("LocalPosition", local_origin=unreal.LocalPositionOrigin.INSTANCE)


def stage_values():
    """What the game tells all materials. Player is the place of the player, and its fourth number how near plants make way.

    Weather is how wet it is, how much snow lies, and above which height."""
    path = f"{MATERIALS}/MPC_Stage"
    item = assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset("MPC_Stage", MATERIALS, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    known = list(item.get_editor_property("vector_parameters"))
    names = [str(p.get_editor_property("parameter_name")) for p in known]
    for name, value in (("Player", (0, 0, -100000, 0)), ("Weather", (0, 0, 1500, 0))):
        if name not in names:
            entry = unreal.CollectionVectorParameter()
            entry.set_editor_property("parameter_name", name)
            entry.set_editor_property("default_value", unreal.LinearColor(*value))
            known.append(entry)
    item.set_editor_property("vector_parameters", known)
    assets.save_loaded_asset(item, False)
    return item


# Time comes in as a pin: the engine then knows where everything was in the last frame, and the picture does not smear.
WIND_CODE = """
// Held for a moment and then moved on, eleven times a second, like frames drawn by hand.
float Beat = Time * 11.0;
float T = (floor(Beat) + smoothstep(0.3, 1.0, frac(Beat))) / 11.0;
float2 Blow = float2(0.33, 0.94);
float Along = dot(P.xy, Blow);
float Side = dot(P.xy, float2(-0.94, 0.33));
// Fronts of about 15 metres travel through the area with 4 metres a second. Between them it is almost calm.
float Front = sin(Along * 0.0042 - T * 1.7 + 0.9 * sin(Side * 0.0023 + T * 0.21));
float Gust = 0.22 + 0.78 * smoothstep(-0.15, 0.95, Front) * (0.75 + 0.25 * sin(T * 0.37 + Side * 0.0011));
float Swing = sin(T * 1.9 + Along * 0.006 + Side * 0.005);
float Shiver = 0.62 * sin(T * 6.3 + Along * 0.031 + Side * 0.047) + 0.38 * sin(T * 9.1 - Along * 0.053 + Side * 0.029);

// What stands leans over with the square of its height. This depends only on the place, so that all parts of a tree agree.
float Stand = saturate(L.z / 620.0);
float3 Offset = float3(Blow * (Stand * Stand * Bend * (Gust + 0.22 * Swing)), 0.0);
// What hangs swings. The alpha of the vertices is 1 where something is held, and less the deeper it hangs.
float Depth = 260.0 * max(1.0 - Held, HangBelow * saturate(-L.z / 260.0));
float Angle = 0.05 * Swing + 0.085 * Gust;
Offset += float3(Blow * (Depth * Angle), 0.5 * Depth * Angle * Angle);
// Tips shiver, and are laid over by a gust.
Offset += float3(Blow * 0.8, 0.45) * (Flutter * Tip * Shiver * (0.3 + 0.7 * Gust));
Offset += float3(Blow, -0.3) * (Lay * Tip * Gust);
// They make way for the player.
float2 Away = P.xy - Player.xy;
float Far = length(Away);
float Push = saturate(1.0 - Far / max(Player.w, 1.0)) * step(abs(P.z - Player.z), 220.0) * Yield * Tip;
Offset += float3(Away / max(Far, 1.0), -0.5) * Push;
return Offset;
"""


def wind(g, tip):
    """tip is 1 at the loose ends of leaves and canvas, and 0 where they are fixed."""
    return code_node(g, "Wind", WIND_CODE, {
        "P": world(g), "L": local(g), "Time": g.node("Time"), "Tip": tip, "Held": (g.node("VertexColor"), "A"),
        "Player": g.node("CollectionParameter", collection=stage_values(), parameter_name="Player"),
        **{key: g.scalar(key, 0.0) for key in ("Bend", "Flutter", "Lay", "Yield", "HangBelow")},
    })


SEE_THROUGH = """
// A round window in whatever stands high between the camera and the player. Its edge is sharp, so that the drawn outlines stay clean.
float3 Axis = Player.xyz - Eye;
float Long = max(length(Axis), 1.0);
Axis /= Long;
float Near = dot(P - Eye, Axis);
float Beside = length(P - Eye - Axis * Near) * Long / max(Near, 1.0);
return Near > 0.0 && Near < Long - 70.0 && Beside < Window && P.z > Player.z - 52.0 ? 0.0 : 1.0;
"""


def see_through(g):
    """1 where the surface is, 0 where it would hide the player. Shadows do not get a hole."""
    open_ = code_node(g, "SeeThrough", SEE_THROUGH, {
        "P": world(g), "Eye": g.node("CameraPositionWS"), "Window": g.scalar("Window", 285.0),
        "Player": g.node("CollectionParameter", collection=stage_values(), parameter_name="Player"),
    }, ONE)
    return g.node("ShadowReplace", {"Default": open_, "Shadow": g.node("Constant", r=1.0)})


def height_tip(g):
    """For models without cards: the higher, the looser."""
    return code_node(g, "Tip", "return saturate(L.z / 150.0);", {"L": local(g)}, ONE)


WORLD_UV = "return P.xy / Size;"

WET_CODE = """
// Large.r says where water gathers. Hollows of the painting fill first, and small noise makes the shore ragged.
float Level = saturate((Up - 0.965) * 60.0);
float Basin = Large.r - (1.0 - Puddles) - (Height - 0.5) * Follow - (Small.g - 0.5) * 0.07;
float Pool = saturate(Basin * 34.0) * Level * step(0.001, Puddles);
// Around the water the ground is dark, and elsewhere it dries in patches.
float Rim = saturate(1.0 + Basin * 6.5) * Level * step(0.001, Puddles);
float Moist = saturate(Damp * smoothstep(0.25, 0.8, Small.g * 0.45 + Large.b * 0.55) + Rim * 0.9);

// Drops fall into the water: one ring at a time in every cell of 90 cm.
float2 Place = P.xy / 90.0;
float2 Cell = floor(Place);
float Chance = frac(sin(dot(Cell, float2(12.9898, 78.233))) * 43758.5453);
float Age = frac(Time * (0.22 + 0.2 * Chance) + Chance * 7.0);
float2 Out = (frac(Place) - 0.5 - (float2(Chance, frac(Chance * 91.7)) - 0.5) * 0.4) * 90.0;
float Far = length(Out);
float Wave = Far - Age * 36.0;
float Ring = sin(Wave * 0.8) * exp(-abs(Wave) * 0.17) * (1.0 - Age) * saturate((40.0 - Far) * 0.1);
float2 Ripple = Out / max(Far, 1.0) * Ring * 0.3 + 0.018 * float2(sin(P.x * 0.09 + Time * 1.3), sin(P.y * 0.08 - Time * 1.1));
return float4(Pool, Moist, Ripple);
"""

WET_COLOR = """
// Hollows are darker, and the earth shifts from cold violet to warm brown and back.
float3 Paint = Base * lerp(1.0, 0.62 + 0.55 * Height, Shade);
float3 Earth = lerp(float3(0.8, 0.86, 1.1), float3(1.2, 1.0, 0.8), smoothstep(0.25, 0.75, Large.b));
Paint *= lerp(float3(1.0, 1.0, 1.0), Earth, Patch);
Paint *= lerp(1.0, 0.52, Water.y);
return lerp(Paint, Pool, Water.x);
"""

WET_NORMAL = """
// Water is flat. Damp stone looks smoother than dry stone.
float2 Slope = lerp(Painted.xy * Strength * (1.0 - 0.3 * Water.y), Water.zw, Water.x);
return normalize(float3(Slope, lerp(Painted.z, 1.0, Water.x)));
"""

# Lumen follows its own reflections only up to a roughness of 0.4. Damp ground stays above that, so only the water pays for them.
WET_ROUGHNESS = "return lerp(lerp(Rough, min(Rough, max(0.42, Rough * 0.62)), Water.y), 0.035, Water.x);"


# Weather.x is how wet it is, y how much snow lies, z the height above which it stays. Up is how much a face looks up.
WEATHER = """
float2 Q = P.xy * 0.011;
float Patches = 0.5 + 0.25 * sin(Q.x + 1.7 * sin(Q.y * 0.83)) + 0.25 * sin(Q.y * 1.31 + 1.3 * sin(Q.x * 0.71 + 2.0));
float Fine = 0.0;
for (int Octave = 0; Octave < 2; ++Octave)
{
    float2 R = P.xy / (Octave == 0 ? 62.0 : 19.0);
    float2 I = floor(R), F = R - I;
    F = F * F * (3.0 - 2.0 * F);
    float4 H = frac(sin(float4(dot(I, float2(12.99, 78.23)), dot(I + float2(1, 0), float2(12.99, 78.23)), dot(I + float2(0, 1), float2(12.99, 78.23)), dot(I + 1.0, float2(12.99, 78.23)))) * 4375.85);
    Fine += lerp(lerp(H.x, H.y, F.x), lerp(H.z, H.w, F.x), F.y) * (Octave == 0 ? 0.65 : 0.35);
}
float Lies = Weather.y * smoothstep(Weather.z - 250.0, Weather.z + 350.0, P.z + Patches * 260.0);
float Snow = smoothstep(0.70, 0.90, saturate(Up) * 0.55 + Patches * 0.36 + Fine * 0.26 + (Lies - 1.0) * 0.9) * step(0.01, Lies);
float Wet = Weather.x * (1.0 - Snow) * saturate(Up * 0.55 + 0.45);
"""
WEATHER_COLOR = WEATHER + """
float3 Soaked = Base * lerp(1.0, 0.66, Wet * Takes);
return lerp(Soaked, float3(0.20, 0.235, 0.29) * (0.82 + 0.36 * Fine * Patches), Snow * Takes);
"""
# Above 0.4, as all damp ground: only real water pays for reflections
WEATHER_ROUGHNESS = WEATHER + "return lerp(lerp(Rough, min(Rough, 0.41), Wet * Takes), 0.78, Snow * Takes);"


def weather(g):
    return g.node("CollectionParameter", collection=stage_values(), parameter_name="Weather")


def out_of_doors(g, base, rough, takes=1.0):
    """Colour and roughness in the weather of the moment."""
    shared = {"P": world(g), "Up": g.node("ComponentMask", {"": g.node("VertexNormalWS")}, r=False, g=False, b=True, a=False), "Weather": weather(g), "Takes": g.scalar("TakesWeather", takes)}
    return code_node(g, "WeatherColor", WEATHER_COLOR, {"Base": base, **shared}), code_node(g, "WeatherRoughness", WEATHER_ROUGHNESS, {"Rough": rough, **shared}, ONE)


def soaked(t):
    """A painted surface out in this weather: puddles that mirror fires and the moon, damp rims, and rough stone where it has dried."""
    g = Graph("M_PaintedWet", MATERIALS)
    masks, normal = sampler(g, "M", t["T_wall_brick_M"]), sampler(g, "N", t["T_wall_brick_N"])
    picture = sampler(g, "D", t["T_wall_brick_D"])
    # Calm pulls every stone towards the colour of the whole floor, so that what lies and stands on it can be told from it.
    mean = sampler(g, "D", t["T_wall_brick_D"])
    mean.set_editor_property("mip_value_mode", unreal.TextureMipValueMode.TMVM_MIP_LEVEL)
    mean.set_editor_property("const_mip_value", 6)
    quiet = g.node("LinearInterpolate", {"A": (picture, "RGB"), "B": (mean, "RGB"), "Alpha": g.scalar("Calm", 0.0)})
    base = g.times(g.times(quiet, grime(g)), g.color((1, 1, 1)))
    place, clock, two = world(g), g.node("Time"), unreal.CustomMaterialOutputType.CMOT_FLOAT2

    def noise(size):
        uv = code_node(g, "WorldUV", WORLD_UV, {"P": place, "Size": g.node("Constant", r=size)}, two)
        return g.node("TextureSample", {"UVs": uv}, texture=t["T_weather_M"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)

    large, small = noise(1500.0), noise(330.0)
    up = g.node("ComponentMask", {"": g.node("VertexNormalWS")}, r=False, g=False, b=True, a=False)
    water = code_node(g, "Wet", WET_CODE, {"P": place, "Up": up, "Height": (masks, "B"), "Large": (large, "RGB"), "Small": (small, "RGB"), "Time": clock,
                                           "Damp": g.scalar("Damp", 0.5), "Puddles": g.node("Add", {"A": g.scalar("Puddles", 0.0), "B": g.times(g.node("ComponentMask", {"": weather(g)}, r=True, g=False, b=False, a=False), 0.07)}), "Follow": g.scalar("Follow", 0.09)}, unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    pool = g.node("ComponentMask", {"": water}, r=True, g=False, b=False, a=False)
    color = code_node(g, "WetColor", WET_COLOR, {"Base": base, "Height": (masks, "B"), "Large": (large, "RGB"), "Water": water, "Shade": g.scalar("Shade", 0.4), "Patch": g.scalar("Patch", 0.4),
                                                 "Pool": g.node("VectorParameter", parameter_name="Pool", default_value=unreal.LinearColor(*WATER, 1.0))})
    dry = g.node("Saturate", {"": g.times((masks, "G"), g.scalar("RoughnessScale", 1.0))})
    color, rough = out_of_doors(g, color, code_node(g, "WetRoughness", WET_ROUGHNESS, {"Rough": dry, "Water": water}, ONE))
    g.finish({
        Output.MP_BASE_COLOR: color,
        Output.MP_ROUGHNESS: rough,
        # Real water mirrors so little from here that nobody would see it at night. This is the painter's water.
        Output.MP_METALLIC: g.times(pool, g.scalar("Mirror", 0.06)),
        Output.MP_AMBIENT_OCCLUSION: g.node("Max", {"A": (masks, "R"), "B": pool}),
        Output.MP_SPECULAR: g.scalar("Specular", 0.45),
        Output.MP_NORMAL: code_node(g, "WetNormal", WET_NORMAL, {"Painted": (normal, "RGB"), "Strength": g.scalar("NormalStrength", 1.0), "Water": water}),
        Output.MP_EMISSIVE_COLOR: g.times(color, g.scalar("Glow", 0.0)),
    })
    return g.material


def painted(t, name="M_Painted", moving=False):
    g = Graph(name, MATERIALS)
    if moving:
        g.material.set_editor_property("blend_mode", Blend.BLEND_MASKED)
    base = g.times(g.times((sampler(g, "D", t["T_wall_brick_D"]), "RGB"), grime(g)), g.color((1, 1, 1)))
    masks = sampler(g, "M", t["T_wall_brick_M"])
    normal = sampler(g, "N", t["T_wall_brick_N"])
    strength = g.scalar("NormalStrength", 1.0)
    flat = g.times(g.node("ComponentMask", {"": (normal, "RGB")}, r=True, g=True, b=False, a=False), strength)
    up = g.node("ComponentMask", {"": (normal, "RGB")}, r=False, g=False, b=True, a=False)
    color, rough = out_of_doors(g, base, g.node("Saturate", {"": g.times((masks, "G"), g.scalar("RoughnessScale", 1.0))}))
    g.finish({
        Output.MP_BASE_COLOR: color,
        Output.MP_ROUGHNESS: rough,
        Output.MP_AMBIENT_OCCLUSION: (masks, "R"),
        Output.MP_SPECULAR: g.scalar("Specular", 0.45),
        Output.MP_NORMAL: g.node("Normalize", {"VectorInput": g.node("AppendVector", {"A": flat, "B": up})}),
        Output.MP_EMISSIVE_COLOR: g.times(base, g.scalar("Glow", 0.0)),
        **({Output.MP_WORLD_POSITION_OFFSET: wind(g, height_tip(g)), Output.MP_OPACITY_MASK: see_through(g)} if moving else {}),
    })
    return g.material


def cutout(t):
    g = Graph("M_PaintedCutout", MATERIALS)
    g.material.set_editor_property("blend_mode", Blend.BLEND_MASKED)
    g.material.set_editor_property("two_sided", True)
    picture = sampler(g, "D", t["T_window_stained_D"])
    base = g.times((picture, "RGB"), g.color((1, 1, 1)))
    # Only bright, colourful paint glows: glass does, its stone frame does not.
    channels = [g.node("ComponentMask", {"": (picture, "RGB")}, r=i == 0, g=i == 1, b=i == 2, a=False) for i in range(3)]
    top = g.node("Max", {"A": g.node("Max", {"A": channels[0], "B": channels[1]}), "B": channels[2]})
    low = g.node("Min", {"A": g.node("Min", {"A": channels[0], "B": channels[1]}), "B": channels[2]})
    vivid = g.node("Saturate", {"": g.times(g.node("Subtract", {"A": top, "B": low}), 2.5)})
    g.finish({
        Output.MP_BASE_COLOR: base,
        Output.MP_ROUGHNESS: g.scalar("Roughness", 0.75),
        Output.MP_OPACITY_MASK: (picture, "A"),
        Output.MP_EMISSIVE_COLOR: g.times(g.times(base, vivid), g.scalar("Glow", 0.0)),
    })
    return g.material


def glowing_decal(t):
    g = Graph("M_GlowDecal", MATERIALS)
    g.material.set_editor_property("blend_mode", Blend.BLEND_ADDITIVE)
    g.material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    picture = sampler(g, "D", t["T_decal_rune_circle_D"])
    pulse = g.plus(g.times(g.node("Sine", {"": g.node("Time")}, period=4.5), 0.22), 0.85)
    glow = g.times(g.times((picture, "RGB"), (picture, "A")), g.times(g.scalar("Glow", 3.5), pulse))
    g.finish({Output.MP_EMISSIVE_COLOR: glow})
    return g.material


def plain(name="M_Plain", moving=False):
    g = Graph(name, MATERIALS)
    if moving:
        g.material.set_editor_property("blend_mode", Blend.BLEND_MASKED)
    paint = grime(g)
    base = g.times(paint, g.color((0.5, 0.5, 0.5)))
    glow = g.node("VectorParameter", parameter_name="GlowColor", default_value=unreal.LinearColor(0, 0, 0, 1))
    # Edges seen at a slant glow more, which makes crystals look filled with light.
    rim = g.plus(g.times(g.node("Fresnel", exponent=2.0), 1.4), 0.5)
    g.finish({
        Output.MP_BASE_COLOR: base,
        Output.MP_ROUGHNESS: g.scalar("Roughness", 0.5),
        Output.MP_METALLIC: g.scalar("Metallic", 0.0),
        # Painted 1 glows in the colours of its vertices, 0 all over
        Output.MP_EMISSIVE_COLOR: g.times(g.times(g.times(glow, g.scalar("Glow", 0.0)), rim), g.node("LinearInterpolate", {"B": paint, "Alpha": g.scalar("Painted", 0.0)}, const_a=1.0)),
        **({Output.MP_WORLD_POSITION_OFFSET: wind(g, height_tip(g)), Output.MP_OPACITY_MASK: see_through(g)} if moving else {}),
    })
    return g.material


PLANT_NORMAL = """
// Leaves are lit almost like the ground they stand on, from both sides, so that a meadow is one soft surface and not a heap of cards.
return normalize(lerp(Face * Sign, float3(-0.25, 0.0, 0.97), Upward));
"""

PLANT_COLOR = """
// Tone runs from 0 over 1 (as painted) to 2, and every plant is a little lighter or darker than the next.
float3 Tint = Tone < 1.0 ? lerp(ToneLow, float3(1.0, 1.0, 1.0), saturate(Tone)) : lerp(float3(1.0, 1.0, 1.0), ToneHigh, saturate(Tone - 1.0));
// A blade differs little from the next one: a meadow is one quiet surface, and whoever stands in it is seen.
float Bright = max(dot(Paint, float3(0.3, 0.59, 0.11)), 0.004);
// Pale grass and single bright blades are taken down the most. Nothing that grows is ever as light as a figure.
float3 Quiet = Paint * ((0.040 + 0.068 * Bright / (Bright + 0.12)) / Bright);
return lerp(Paint, Quiet, Calm) * Grime * Color * Tint * (0.93 + 0.14 * Chance);
"""

PLANT_TIP = """
// Pictures that stand on their lower edge are loose at the top, hanging ones at the bottom. Models of plants go by height.
float Card = saturate(lerp(1.0 - UV.y, UV.y, Hang));
float Loose = lerp(Card, saturate(abs(L.z) / 70.0), ByHeight);
return Loose * Loose;
"""


def plant(t, name="M_Plant"):
    """Leaves, grass and flowers on cards. Light shines through them, the wind and the player move them.

    Calm is 1 where all that grows is one quiet surface. At 0 the painting keeps its own light and dark: for plants in clumps, and for crowns.
    """
    g = Graph(name, MATERIALS)
    for key, value in (("blend_mode", Blend.BLEND_MASKED), ("two_sided", True), ("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE), ("tangent_space_normal", False)):
        g.material.set_editor_property(key, value)
    picture = sampler(g, "D", t["T_leaf_spray_D"])
    vector = lambda name, value: g.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*value, 1.0))
    base = code_node(g, "PlantColor", PLANT_COLOR, {
        "Paint": (picture, "RGB"), "Grime": grime(g), "Color": g.color((0.72, 0.74, 0.78)), "Tone": g.node("PerInstanceCustomData", const_default_value=1.0, data_index=0),
        "ToneLow": vector("ToneLow", (0.62, 0.7, 0.86)), "ToneHigh": vector("ToneHigh", (1.35, 1.12, 0.9)), "Chance": g.node("PerInstanceRandom"), "Calm": g.scalar("Calm", 1.0),
    })
    tip = code_node(g, "Tip", PLANT_TIP, {"UV": g.node("TextureCoordinate"), "L": local(g), "Hang": g.scalar("Hang", 0.0), "ByHeight": g.scalar("ByHeight", 0.0)}, ONE)
    dry = base
    base, rough = out_of_doors(g, base, g.scalar("Roughness", 0.62), 0.85)
    normal = code_node(g, "PlantNormal", PLANT_NORMAL, {"Face": g.node("VertexNormalWS"), "Sign": g.node("TwoSidedSign"), "Upward": g.scalar("Upward", 0.35)})
    g.finish({
        Output.MP_BASE_COLOR: base,
        Output.MP_SUBSURFACE_COLOR: g.times(dry, g.scalar("Through", 0.7)),
        Output.MP_ROUGHNESS: rough,
        Output.MP_SPECULAR: g.scalar("Specular", 0.3),
        Output.MP_NORMAL: normal,
        Output.MP_OPACITY_MASK: g.node("Multiply", {"A": (picture, "A"), "B": see_through(g)}),
        Output.MP_EMISSIVE_COLOR: g.times(base, g.scalar("Glow", 0.0)),
        Output.MP_WORLD_POSITION_OFFSET: wind(g, tip),
    })
    return g.material


# What the corners carry is explained in Tools/Blender/clearing.py. Tools/Blender/clearing_view.py shows the same formulas in Blender.
CLEARING_BLEND = """
// Litter fills the hollows of the earth first, and moss lies on both: their heights decide, so that no edge is a soft circle.
float3 Weight = pow(saturate(Corner.rgb), 2.2);
float High = EarthM.b;
float OverL = smoothstep(0.0, 0.12, Weight.r * 1.7 - 0.5 + (LitterM.b - 0.5) * 0.5 - (High - 0.5) * 0.6);
High = lerp(High, LitterM.b, OverL);
float OverS = smoothstep(0.0, 0.12, Weight.g * 1.7 - 0.5 + (MossM.b - 0.5) * 0.5 - (High - 0.5) * 0.6);
High = lerp(High, MossM.b, OverS);
// Alpha is 0.5 where it is dry, and runs up to 1 under water and down to 0 under blood.
// In the rain every hollow fills a little.
float Level = max(abs(Corner.a * 2.0 - 1.0), Weather.x * 0.22);
float Depth = Level * 1.5 - High * 1.35 - 0.1;
return float4(OverL, OverS, Depth, Level);
"""

CLEARING_COLOR = """
float3 Weight = pow(saturate(Corner.rgb), 2.2);
float Blood = step(Corner.a, 0.499);
float Pool = smoothstep(0.0, 0.05, Blend.z);
float Damp = smoothstep(-0.34, 0.0, Blend.z) * step(0.03, Blend.w);
float3 Paint = lerp(lerp(Earth, Litter, Blend.x), Moss, Blend.y);
// From cold to warm in large patches, so that the eye finds no repeat.
Paint *= lerp(float3(1.0, 1.0, 1.0), lerp(float3(0.84, 0.88, 1.1), float3(1.16, 1.0, 0.84), smoothstep(0.25, 0.75, Large.b)), Patch);
Paint *= lerp(float3(1.0, 1.0, 1.0), lerp(float3(0.5, 0.5, 0.54), float3(0.62, 0.075, 0.07), Blood), Damp);
float3 Liquid = lerp(Water, lerp(Thin, Thick, smoothstep(0.0, 0.4, Blend.z)), Blood);
return lerp(Paint, Liquid, Pool) * Weight.b * Color;
"""

CLEARING_NORMAL = """
float Pool = smoothstep(0.0, 0.05, Blend.z);
float3 Slope = lerp(lerp(Earth, Litter, Blend.x), Moss, Blend.y);
return normalize(float3(Slope.xy * Strength * (1.0 - Pool), lerp(Slope.z, 1.0, Pool)));
"""

# Damp ground stays above 0.4, so that only real water and blood pay for reflections
CLEARING_SURFACE = """
float Pool = smoothstep(0.0, 0.05, Blend.z);
float Damp = smoothstep(-0.34, 0.0, Blend.z) * step(0.03, Blend.w);
float3 Masks = lerp(lerp(Earth, Litter, Blend.x), Moss, Blend.y);
return float2(lerp(lerp(Masks.g, min(Masks.g, 0.42), Damp * 0.7), 0.07, Pool), lerp(Masks.r, 1.0, Pool));
"""


def clearing_ground(t, layers, name="M_Clearing"):
    """Earth, litter and moss blended by height, with water and blood in the hollows. Ten pictures, no noise of its own."""
    g, two, four = Graph(name, MATERIALS), unreal.CustomMaterialOutputType.CMOT_FLOAT2, unreal.CustomMaterialOutputType.CMOT_FLOAT4
    kinds = {"D": unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, "N": unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, "M": unreal.MaterialSamplerType.SAMPLERTYPE_MASKS}
    first, pictures = layers["Sizes"][0], {}
    for layer, size in zip("ELS", layers["Sizes"]):
        uv = g.node("TextureCoordinate", u_tiling=first / size, v_tiling=first / size)
        for key, kind in kinds.items():
            pictures[layer + key] = (g.node("TextureSampleParameter2D", {"UVs": uv}, parameter_name=layer + key, texture=t[f"T_{layers[layer]}_{key}"], sampler_type=kind), "RGB")
    wide = g.node("TextureCoordinate", u_tiling=first / 1500.0, v_tiling=first / 1500.0)
    large = (g.node("TextureSample", {"UVs": wide}, texture=t["T_weather_M"], sampler_type=kinds["M"]), "RGB")
    corner = code_node(g, "Corner", "return float4(RGB, A);", {"RGB": g.node("VertexColor"), "A": (g.node("VertexColor"), "A")}, four)
    blend = code_node(g, "ClearingBlend", CLEARING_BLEND, {"Corner": corner, "EarthM": pictures["EM"], "LitterM": pictures["LM"], "MossM": pictures["SM"], "Weather": weather(g)}, four)
    vector = lambda key, value: g.node("VectorParameter", parameter_name=key, default_value=unreal.LinearColor(*value, 1.0))
    color = code_node(g, "ClearingColor", CLEARING_COLOR, {
        "Corner": corner, "Blend": blend, "Earth": pictures["ED"], "Litter": pictures["LD"], "Moss": pictures["SD"], "Large": large, "Patch": g.scalar("Patch", 0.55), "Color": g.color((1, 1, 1)),
        "Water": vector("Water", (0.016, 0.024, 0.034)), "Thin": vector("BloodThin", (0.22, 0.008, 0.008)), "Thick": vector("BloodThick", (0.075, 0.002, 0.004))})
    surface = code_node(g, "ClearingSurface", CLEARING_SURFACE, {"Blend": blend, "Earth": pictures["EM"], "Litter": pictures["LM"], "Moss": pictures["SM"]}, two)
    color, rough = out_of_doors(g, color, g.node("ComponentMask", {"": surface}, r=True, g=False, b=False, a=False))
    g.finish({
        Output.MP_BASE_COLOR: color,
        Output.MP_ROUGHNESS: rough,
        Output.MP_AMBIENT_OCCLUSION: g.node("ComponentMask", {"": surface}, r=False, g=True, b=False, a=False),
        Output.MP_SPECULAR: g.scalar("Specular", 0.35),
        Output.MP_NORMAL: code_node(g, "ClearingNormal", CLEARING_NORMAL, {"Blend": blend, "Earth": pictures["EN"], "Litter": pictures["LN"], "Moss": pictures["SN"], "Strength": g.scalar("NormalStrength", 1.0)}),
    })
    return g.material


RIVER_LOOK = """
// Near is the way to the closest shore, stone or body. Small bowls and grooves of blood, which lie higher, have neither depth nor foam.
// Level is how high it may lie: brooks run through land that has heights.
float Open = saturate((Level - P.z) * 0.2);
float Way = lerp(1000.0, max(Near, 0.0), Open);
float Shallow = exp(-Way / 105.0);
// Deep water is almost black, and towards the shore the bed shines through.
float3 Stuff = lerp(dot(One, float3(0.5, 0.3, 0.2)).xxx, One, Red);
float3 Body = Stuff * (Two * 2.2 + 0.45) * lerp(Deep, Shore, Shallow);
// Clear water has no clots in it: its own colour, and a little of what moves
Body = lerp(lerp(Deep, Shore, Shallow) * (0.75 + 0.7 * Two.r * One.r), Body, Red);

// Foam gathers in two lines that come and go, broken up into clots.
float Wash = 0.5 + 0.5 * sin(Way * 0.12 + Time * 1.3 + Small.g * 6.0);
float First = saturate(1.0 - Way / (20.0 + 30.0 * Small.g));
float Second = saturate(1.0 - abs(Way - 62.0 - 16.0 * sin(Time * 0.45 + Large.g * 9.0)) / 9.0) * 0.8;
float Froth = smoothstep(0.34, 0.5, max(First, Second * Wash) * (0.3 + 0.95 * Small.b)) * Open * Foaming;

// Leaves, twigs and clots drift in rafts, and run aground.
float Raft = ScumA * smoothstep(0.5, 0.62, Large.b + 0.4 * Shallow) * Open;
"""

RIVER_COLOR = RIVER_LOOK + """
float3 Bubbles = Foam * (0.45 + 1.1 * Small.r);
return lerp(lerp(Body, Bubbles, Froth * 0.85), Scum, step(0.4, Raft));
"""

RIVER_SURFACE = RIVER_LOOK + """
float Cover = max(Froth, step(0.4, Raft));
// Single texels flash where a crest turns to the moon.
float2 Cell = floor(P.xy / 3.0);
float Chance = frac(sin(dot(Cell, float2(12.9898, 78.233)) + floor(Time * 6.0) * 0.731) * 43758.5453);
float Glint = step(0.9955, Chance) * smoothstep(0.25, 0.6, Two.r + One.r) * (1.0 - Cover) * (0.35 + 0.65 * Open);
return float4(lerp(Roughness, 0.62, Cover), Cover, Glint, Shallow);
"""


def river(t):
    """Blood that flows slowly. Opaque, because nobody can see through blood, which keeps it cheap and lets Lumen mirror in it."""
    g = Graph("M_BloodRiver", MATERIALS)
    moving = lambda tiling, x, y: g.node("Panner", {"Coordinate": g.node("TextureCoordinate", u_tiling=tiling, v_tiling=tiling)}, speed_x=x, speed_y=y)
    place, clock = world(g), g.node("Time")
    first, second = moving(1.0, 0.004, 0.035), moving(0.63, -0.006, 0.022)
    one, two = sampler(g, "D", t["T_blood_water_D"], first), sampler(g, "D", t["T_blood_water_D"], second)
    scum = g.node("TextureSample", {"UVs": moving(0.9, 0.002, 0.026)}, texture=t["T_water_scum_D"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)

    def noise(size, drift):
        uv = code_node(g, "WorldUV", "return (P.xy + float2(Time * Drift, 0.0)) / Size;", {"P": place, "Size": g.node("Constant", r=size), "Time": clock, "Drift": g.node("Constant", r=drift)}, unreal.CustomMaterialOutputType.CMOT_FLOAT2)
        return g.node("TextureSample", {"UVs": uv}, texture=t["T_weather_M"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)

    color = lambda name, value: g.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*value, 1.0))
    inputs = {"Level": g.scalar("Level", -15.0), "Red": g.scalar("Red", 1.0), "Foaming": g.scalar("Foaming", 1.0), "P": place, "Near": g.node("DistanceToNearestSurface"), "Time": clock, "One": (one, "RGB"), "Two": (two, "RGB"), "Scum": (scum, "RGB"), "ScumA": (scum, "A"),
              "Large": (noise(1700.0, 14.0), "RGB"), "Small": (noise(260.0, 9.0), "RGB"),
              "Deep": color("Deep", (0.42, 0.38, 0.5)), "Shore": color("Shore", (1.9, 1.5, 1.3))}
    base = code_node(g, "RiverColor", RIVER_COLOR, {**inputs, "Foam": color("Foam", (0.34, 0.1, 0.1))})
    surface = code_node(g, "RiverSurface", RIVER_SURFACE, {**inputs, "Roughness": g.scalar("Roughness", 0.07)}, unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    slope = g.node("Add", {"A": (sampler(g, "N", t["T_blood_water_N"], first), "RGB"), "B": (sampler(g, "N", t["T_blood_water_N"], second), "RGB")})
    part = lambda i: g.node("ComponentMask", {"": surface}, r=i == 0, g=i == 1, b=i == 2, a=i == 3)
    light = code_node(g, "RiverLight", "return Base * Glow * (1.0 - 0.6 * Cover) + Moon * Glint;", {"Base": base, "Glow": g.scalar("Glow", 0.5), "Cover": part(1), "Moon": color("Glint", (1.1, 1.0, 1.5)), "Glint": part(2)})
    g.finish({
        Output.MP_BASE_COLOR: base,
        Output.MP_ROUGHNESS: part(0),
        Output.MP_METALLIC: code_node(g, "RiverMirror", "return Mirror * (1.0 - Cover);", {"Mirror": g.scalar("Mirror", 0.35), "Cover": part(1)}, ONE),
        Output.MP_SPECULAR: g.scalar("Specular", 0.8),
        Output.MP_NORMAL: g.node("Normalize", {"VectorInput": slope}),
        # A little light of its own, so that the river stays red in the shadows
        Output.MP_EMISSIVE_COLOR: light,
    })
    return g.material


FRAME = """
// One of sixteen frames of a 4x4 sheet. Every instance starts at another frame.
float Frame = floor(frac(Time * Rate / 16.0 + Offset) * 16.0);
return (saturate(UV) * 0.98 + 0.01 + float2(fmod(Frame, 4.0), floor(Frame / 4.0))) * 0.25;
"""


def flipbook(t):
    g = Graph("M_Flipbook", MATERIALS)
    g.material.set_editor_property("blend_mode", Blend.BLEND_TRANSLUCENT)
    g.material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    g.material.set_editor_property("two_sided", True)
    code = g.node("Custom", code=FRAME, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT2, description="Frame")
    inputs = {"UV": g.node("TextureCoordinate"), "Time": g.node("Time"), "Rate": g.scalar("Rate", 14.0), "Offset": g.scalar("Offset", 0.0)}
    pins = []
    for name in inputs:
        pin = unreal.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    code.set_editor_property("inputs", pins)
    for name, source in inputs.items():
        if not editing.connect_material_expressions(source, "", code, name):
            raise RuntimeError(f"No pin {name}")
    picture = sampler(g, "D", t["T_fx_flame_D"], code)
    tint = g.color((1, 1, 1))
    # Cold parts are a deep version of the tint, hot parts pale, as in painted fire.
    core = g.times(g.node("Power", {"Base": (picture, "R")}, const_exponent=3.0), g.scalar("Core", 0.0))
    heat = g.times(g.node("Power", {"Base": (picture, "R")}, const_exponent=1.4), g.scalar("Glow", 1.0))
    g.finish({
        Output.MP_EMISSIVE_COLOR: g.times(g.plus(g.times(tint, tint), core), heat),
        Output.MP_OPACITY: g.node("DepthFade", {"Opacity": g.times((picture, "A"), g.scalar("Opacity", 1.0))}, fade_distance_default=12.0),
    })
    return g.material


def instance(made, name, master, textures=None, scalars=None, vectors=None):
    path = f"{MATERIALS}/MI_{name}"
    item = assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(f"MI_{name}", MATERIALS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    editing.set_material_instance_parent(item, master)
    for key, value in (textures or {}).items():
        editing.set_material_instance_texture_parameter_value(item, key, value)
    for key, value in (scalars or {}).items():
        editing.set_material_instance_scalar_parameter_value(item, key, value)
    for key, value in (vectors or {}).items():
        editing.set_material_instance_vector_parameter_value(item, key, unreal.LinearColor(*value, 1.0))
    editing.update_material_instance(item)
    assets.save_loaded_asset(item, False)
    made[name] = item


def make_surfaces(made, masters, t, painted, cutouts, plain):
    more = lambda name: {**WIND.get(name, {}), **{k: v for k, v in WET.get(name, {}).items() if k != "Pool"}, **EXTRA.get(name, {})}
    pick = lambda name, still, moving: masters[moving if name in WIND else "wet" if name in WET else still]
    for name, (roughness, normal, glow) in painted.items():
        instance(made, name, pick(name, "painted", "painted_wind"), {k: t[f"T_{name}_{k}"] for k in "DNM"}, {"RoughnessScale": roughness, "NormalStrength": normal, "Glow": glow, **more(name)},
                 {"Pool": WET[name]["Pool"]} if "Pool" in WET.get(name, {}) else None)
    for name, glow in cutouts.items():
        instance(made, name, pick(name, "cutout", "plant"), {"D": t[f"T_{SAME_PAINTING.get(name, name)}_D"]}, {"Glow": glow, **more(name)})
    for name, (color, roughness, metal, glow_color, glow) in plain.items():
        instance(made, name, pick(name, "plain", "plain_wind"), None, {"Roughness": roughness, "Metallic": metal, "Glow": glow, **more(name)}, {"Color": color, "GlowColor": glow_color})


def make_dead(made, master, t):
    instance(made, "the_dead", master, {k: t[f"T_{DEAD}_{k}"] for k in "DNM"}, {"RoughnessScale": 1.0, "NormalStrength": 1.0, "Glow": 0.0, **WIND["the_dead"]})


def make_instances(masters, t):
    made = {}
    make_surfaces(made, masters, t, PAINTED, CUTOUTS, PLAIN)
    make_dead(made, masters["painted_wind"], t)
    instance(made, "decal_rune_circle", masters["decal"], {"D": t["T_decal_rune_circle_D"]}, {"Glow": 2.0})
    instance(made, "blood_water", masters["river"])
    # Dark, clear and cold, so that it does not look like the river of blood
    instance(made, "brook_water", masters["river"], None, {"Level": 1000000.0, "Red": 0.0, "Foaming": 0.1, "Glow": 0.03, "Mirror": 0.15, "Roughness": 0.05}, {"Deep": (0.008, 0.024, 0.032), "Shore": (0.03, 0.055, 0.05), "Foam": (0.16, 0.24, 0.27)})
    instance(made, "fx_flame", masters["flipbook"], {"D": t["T_fx_flame_D"]}, {"Glow": 3.2, "Rate": 15.0, "Core": 0.55})
    instance(made, "fx_smoke", masters["flipbook"], {"D": t["T_fx_smoke_D"]}, {"Glow": 0.5, "Rate": 5.0, "Opacity": 0.3, "Core": 0.0})
    unreal.log(f"Created {len(made)} material instances")
    return made


def add_steps(mesh):
    """Two simpler models for the distance: half the triangles on a third of the screen's height, a fifth of them on an eighth."""
    # The subsystem does not exist when this runs as a commandlet, the older library always does, with types of its own.
    editor, names = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem), ("StaticMeshReductionSettings", "StaticMeshReductionOptions")
    if not editor:
        editor = unreal.EditorStaticMeshLibrary
        names = [next((n for n in (f"EditorScriptingMeshReduction{kind}", f"EditorScriptingMeshReduction{kind}_Deprecated", f"StaticMeshReduction{kind}") if hasattr(unreal, n)), "") for kind in ("Settings", "Options")]
    steps = []
    for share, size in ((1.0, 1.0), (0.5, 0.32), (0.2, 0.12)):
        step = getattr(unreal, names[0])()
        step.set_editor_property("percent_triangles", share)
        step.set_editor_property("screen_size", size)
        steps.append(step)
    options = getattr(unreal, names[1])()
    options.set_editor_property("auto_compute_lod_screen_size", False)
    options.set_editor_property("reduction_settings", steps)
    if editor.set_lods(mesh, options) != len(steps):
        unreal.log_warning(f"{mesh.get_name()} got no steps for the distance")


def import_meshes(instances, kind, destination, stepped=()):
    source = PROJECT / "Tools" / "Blender" / "out" / kind
    # The same importer as the other models
    previous = unreal.SystemLibrary.get_console_variable_int_value("Interchange.FeatureFlags.Import.FBX")
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    count = 0
    try:
        for entry in json.loads((source / "manifest.json").read_text()):
            name = f"SM_{kind}_{entry['name']}"
            options = unreal.FbxImportUI()
            for key, value in (("automated_import_should_detect_type", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH), ("import_materials", False), ("import_textures", False), ("import_as_skeletal", False), ("import_mesh", True)):
                options.set_editor_property(key, value)
            data = options.get_editor_property("static_mesh_import_data")
            for key, value in (("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS), ("combine_meshes", True), ("auto_generate_collision", False),
                               ("generate_lightmap_u_vs", False), ("build_nanite", False), ("import_uniform_scale", 1.0), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True)):
                data.set_editor_property(key, value)
            task = unreal.AssetImportTask()
            for key, value in (("filename", str(source / f"{name}.fbx")), ("destination_path", destination), ("destination_name", name), ("automated", True), ("replace_existing", True), ("replace_existing_settings", True), ("save", False), ("factory", unreal.FbxFactory()), ("options", options)):
                task.set_editor_property(key, value)
            tools.import_asset_tasks([task])
            mesh = assets.load_asset(f"{destination}/{name}")
            if not mesh:
                raise RuntimeError(f"{name} was not imported")
            for index, slot in enumerate(mesh.get_editor_property("static_materials")):
                surface = str(slot.get_editor_property("material_slot_name"))
                # A model that was imported before keeps the slots of its old surfaces, although nothing uses them
                if len(entry["materials"]) == 1:
                    surface = entry["materials"][0]
                mesh.set_material(index, instances.get(surface) or assets.load_asset(f"{MATERIALS}/MI_{surface}"))
            if stepped and entry["name"].startswith(tuple(stepped)):
                add_steps(mesh)
            assets.save_loaded_asset(mesh, False)
            count += 1
    finally:
        unreal.SystemLibrary.execute_console_command(None, f"Interchange.FeatureFlags.Import.FBX {previous}")
    unreal.log(f"Imported {count} meshes for {kind}")


MASTERS = {"painted": "M_Painted", "painted_wind": "M_PaintedWind", "wet": "M_PaintedWet", "cutout": "M_PaintedCutout", "plant": "M_Plant", "plain": "M_Plain", "plain_wind": "M_PlainWind"}


def make_clearing(made, own):
    """Grounds that blend by height and foliage that keeps its painting. Their masters are made here, because the courtyard has neither."""
    grounds, foliage = own.get("ground", {}), own.get("foliage", {})
    if grounds:
        t = import_textures({layers[key] for layers in grounds.values() for key in "ELS"})
        t["T_weather_M"] = assets.load_asset(f"{TEXTURES}/T_weather_M")
        master = clearing_ground(t, next(iter(grounds.values())))
        for name, layers in grounds.items():
            instance(made, name, master, {layer + key: t[f"T_{layers[layer]}_{key}"] for layer in "ELS" for key in "DNM"})
    if foliage:
        t = import_textures(set(foliage))
        for name in foliage:
            # Thin leaves would vanish from the smaller pictures
            t[f"T_{name}_D"].set_editor_property("do_scale_mips_for_alpha_coverage", True)
            t[f"T_{name}_D"].set_editor_property("alpha_coverage_thresholds", unreal.Vector4(0.0, 0.0, 0.0, 0.3333))
            assets.save_loaded_asset(t[f"T_{name}_D"], False)
        master = plant({"T_leaf_spray_D": next(iter(t.values()))}, "M_Foliage")
        for name, glow in foliage.items():
            instance(made, name, master, {"D": t[f"T_{name}_D"]}, {"Glow": glow, **WIND.get(name, {}), **EXTRA.get(name, {})}, {"Color": (0.9, 0.9, 0.92)})


def import_other_stage(stage):
    """Leaves everything that is already there as it is, apart from the stage's own surfaces and models."""
    source = PROJECT / "Tools" / "Blender" / "out" / stage
    own = json.loads((source / "materials.json").read_text())
    groups = [own.get(key, {}) for key in ("painted", "cutout", "plain")]
    taken = sorted({n for group in groups for n in group} & {*PAINTED, *CUTOUTS, *PLAIN, "decal_rune_circle", "blood_water"})
    if taken:
        raise RuntimeError(f"{stage} would change surfaces that all stages share: {', '.join(taken)}")
    instances = {}
    if "--meshes-only" not in sys.argv and any(groups):
        masters = {key: assets.load_asset(f"{MATERIALS}/{name}") for key, name in MASTERS.items()}
        if not all(masters.values()):
            raise RuntimeError("Run import_stage.py for the courtyard first: its materials are missing")
        make_surfaces(instances, masters, import_textures({*groups[0], *groups[1]}), *groups)
        make_clearing(instances, own)
        unreal.log(f"Created {len(instances)} material instances for {stage}")
    if "--materials-only" in sys.argv:
        return
    for name in sorted({n for entry in json.loads((source / "manifest.json").read_text()) for n in entry["materials"]} | {*PLAIN} - set(instances)):
        path = f"{MATERIALS}/MI_{name}"
        if name.startswith("character_"):
            # A boss that sleeps in the stage wears its own paint, see Tools/Blender/sleepers.py
            boss = name.removeprefix("character_")
            path = f"/Game/Characters/{boss}/MI_{boss}"
            if not assets.does_asset_exist(path):
                raise RuntimeError(f"Import {boss} with import_assets.py first: {path} is missing")
            paint = assets.load_asset(path).get_base_material()
            editing.set_base_material_usage(paint, unreal.MaterialUsage.MATUSAGE_STATIC_MESH, True)
            editing.recompile_material(paint)
            assets.save_loaded_asset(paint, False)
        if name == "the_dead" and not assets.does_asset_exist(path):
            raise RuntimeError("Run import_stage.py --dead-only first: MI_the_dead is missing")
        if not assets.does_asset_exist(path):
            raise RuntimeError(f"MI_{name} is missing. A surface that only {stage} has belongs into its MATERIALS")
        instances[name] = assets.load_asset(path)
    import_meshes(instances, stage, f"/Game/Environment/{stage}", own.get("steps", ()))


def main():
    if "--dead-only" in sys.argv:
        master = assets.load_asset(f"{MATERIALS}/{MASTERS['painted_wind']}")
        if not master:
            raise RuntimeError("Run import_stage.py for the courtyard first: its materials are missing")
        make_dead({}, master, import_textures({DEAD}))
        unreal.log("Created MI_the_dead")
        return
    stage = sys.argv[sys.argv.index("--stage") + 1] if "--stage" in sys.argv else "Courtyard"
    if stage != "Courtyard":
        import_other_stage(stage)
        return
    if "--meshes-only" in sys.argv:
        names = [*PAINTED, *CUTOUTS, *PLAIN, "decal_rune_circle", "blood_water", "the_dead"]
        instances = {n: assets.load_asset(f"{MATERIALS}/MI_{n}") for n in names}
    else:
        t = import_textures()
        import_sprites()
        instances = make_instances({"painted": painted(t), "painted_wind": painted(t, "M_PaintedWind", True), "wet": soaked(t), "cutout": cutout(t), "plant": plant(t), "decal": glowing_decal(t),
                                    "plain": plain(), "plain_wind": plain("M_PlainWind", True), "river": river(t), "flipbook": flipbook(t)}, t)
    if "--materials-only" not in sys.argv:
        import_meshes(instances, "Courtyard", "/Game/Environment/Courtyard")


main()
