"""Imports a stage that Tools/Blender/build_stage.py has built. Safe to run again. Without --stage it is the courtyard.

    python Tools/Textures/draw.py ; python Tools/Textures/process.py
    blender --background --python Tools/Blender/build_stage.py -- --stage Blackwood --out Tools/Blender/out/Blackwood
    UnrealEditor-Cmd.exe <full path>/RPG.uproject -run=pythonscript -AllowCommandletRendering -script="<full path>/Tools/Unreal/import_stage.py --stage Blackwood"

All stages share the painted textures and materials in /Game/Environment/Courtyard. The courtyard imports all of them, together
with the gore. Another stage only adds its own surfaces, which it lists as MATERIALS (see build_layout.py).

Options: --materials-only, --meshes-only, and for the courtyard --gore-only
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
}
CUTOUTS = {"decal_ivy": 0.0, "window_stained": 1.8, "door_wood": 0.0}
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


def import_textures(names=None):
    """All textures, or only those of the named surfaces."""
    result = {}
    for path in sorted((PROJECT / "Tools" / "Textures" / "out").glob("T_*.png")):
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
        assets.save_loaded_asset(texture, False)
        result[path.stem] = texture
    unreal.log(f"Imported {len(result)} textures")
    return result


def sampler(g, name, texture, uvs=None):
    kind = {"D": unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, "N": unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, "M": unreal.MaterialSamplerType.SAMPLERTYPE_MASKS}[name]
    return g.node("TextureSampleParameter2D", {"UVs": uvs} if uvs else None, parameter_name=name, texture=texture, sampler_type=kind)


def grime(g):
    """The brightness painted into the vertices. It arrives as sRGB, so the power brings it back to linear."""
    return g.node("Power", {"Base": g.node("VertexColor")}, const_exponent=2.2)


def painted(t):
    g = Graph("M_Painted", MATERIALS)
    base = g.times(g.times((sampler(g, "D", t["T_wall_brick_D"]), "RGB"), grime(g)), g.color((1, 1, 1)))
    masks = sampler(g, "M", t["T_wall_brick_M"])
    normal = sampler(g, "N", t["T_wall_brick_N"])
    strength = g.scalar("NormalStrength", 1.0)
    flat = g.times(g.node("ComponentMask", {"": (normal, "RGB")}, r=True, g=True, b=False, a=False), strength)
    up = g.node("ComponentMask", {"": (normal, "RGB")}, r=False, g=False, b=True, a=False)
    g.finish({
        Output.MP_BASE_COLOR: base,
        Output.MP_ROUGHNESS: g.node("Saturate", {"": g.times((masks, "G"), g.scalar("RoughnessScale", 1.0))}),
        Output.MP_AMBIENT_OCCLUSION: (masks, "R"),
        Output.MP_SPECULAR: g.scalar("Specular", 0.45),
        Output.MP_NORMAL: g.node("Normalize", {"VectorInput": g.node("AppendVector", {"A": flat, "B": up})}),
        Output.MP_EMISSIVE_COLOR: g.times(base, g.scalar("Glow", 0.0)),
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


def plain():
    g = Graph("M_Plain", MATERIALS)
    base = g.times(grime(g), g.color((0.5, 0.5, 0.5)))
    glow = g.node("VectorParameter", parameter_name="GlowColor", default_value=unreal.LinearColor(0, 0, 0, 1))
    # Edges seen at a slant glow more, which makes crystals look filled with light.
    rim = g.plus(g.times(g.node("Fresnel", exponent=2.0), 1.4), 0.5)
    g.finish({
        Output.MP_BASE_COLOR: base,
        Output.MP_ROUGHNESS: g.scalar("Roughness", 0.5),
        Output.MP_METALLIC: g.scalar("Metallic", 0.0),
        Output.MP_EMISSIVE_COLOR: g.times(g.times(glow, g.scalar("Glow", 0.0)), rim),
    })
    return g.material


def river(t):
    g = Graph("M_BloodRiver", MATERIALS)
    moving = lambda tiling, x, y: g.node("Panner", {"Coordinate": g.node("TextureCoordinate", u_tiling=tiling, v_tiling=tiling)}, speed_x=x, speed_y=y)
    one, two = sampler(g, "D", t["T_blood_water_D"], moving(1.0, 0.004, 0.035)), sampler(g, "D", t["T_blood_water_D"], moving(0.63, -0.006, 0.022))
    base = g.times((one, "RGB"), g.plus(g.times((two, "RGB"), 2.2), 0.45))
    slope = g.node("Add", {"A": (sampler(g, "N", t["T_blood_water_N"], moving(1.0, 0.004, 0.035)), "RGB"), "B": (sampler(g, "N", t["T_blood_water_N"], moving(0.63, -0.006, 0.022)), "RGB")})
    g.finish({
        Output.MP_BASE_COLOR: base,
        Output.MP_ROUGHNESS: g.scalar("Roughness", 0.1),
        Output.MP_SPECULAR: g.scalar("Specular", 0.7),
        Output.MP_NORMAL: g.node("Normalize", {"VectorInput": slope}),
        # A little light of its own, so that the river stays red in the shadows
        Output.MP_EMISSIVE_COLOR: g.times(base, g.scalar("Glow", 0.5)),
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
    for name, (roughness, normal, glow) in painted.items():
        instance(made, name, masters["painted"], {k: t[f"T_{name}_{k}"] for k in "DNM"}, {"RoughnessScale": roughness, "NormalStrength": normal, "Glow": glow})
    for name, glow in cutouts.items():
        instance(made, name, masters["cutout"], {"D": t[f"T_{name}_D"]}, {"Glow": glow})
    for name, (color, roughness, metal, glow_color, glow) in plain.items():
        instance(made, name, masters["plain"], None, {"Roughness": roughness, "Metallic": metal, "Glow": glow}, {"Color": color, "GlowColor": glow_color})


def make_instances(masters, t):
    made = {}
    make_surfaces(made, masters, t, PAINTED, CUTOUTS, PLAIN)
    instance(made, "decal_rune_circle", masters["decal"], {"D": t["T_decal_rune_circle_D"]}, {"Glow": 2.0})
    instance(made, "blood_water", masters["river"])
    instance(made, "fx_flame", masters["flipbook"], {"D": t["T_fx_flame_D"]}, {"Glow": 3.2, "Rate": 15.0, "Core": 0.55})
    instance(made, "fx_smoke", masters["flipbook"], {"D": t["T_fx_smoke_D"]}, {"Glow": 0.5, "Rate": 5.0, "Opacity": 0.3, "Core": 0.0})
    unreal.log(f"Created {len(made)} material instances")
    return made


def import_meshes(instances, kind, destination):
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
                mesh.set_material(index, instances[str(slot.get_editor_property("material_slot_name"))])
            assets.save_loaded_asset(mesh, False)
            count += 1
    finally:
        unreal.SystemLibrary.execute_console_command(None, f"Interchange.FeatureFlags.Import.FBX {previous}")
    unreal.log(f"Imported {count} meshes for {kind}")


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
        masters = {key: assets.load_asset(f"{MATERIALS}/{name}") for key, name in (("painted", "M_Painted"), ("cutout", "M_PaintedCutout"), ("plain", "M_Plain"))}
        if not all(masters.values()):
            raise RuntimeError("Run import_stage.py for the courtyard first: its materials are missing")
        make_surfaces(instances, masters, import_textures({*groups[0], *groups[1]}), *groups)
        unreal.log(f"Created {len(instances)} material instances for {stage}")
    if "--materials-only" in sys.argv:
        return
    for name in sorted({n for entry in json.loads((source / "manifest.json").read_text()) for n in entry["materials"]} - set(instances)):
        path = f"{MATERIALS}/MI_{name}"
        if not assets.does_asset_exist(path):
            raise RuntimeError(f"MI_{name} is missing. A surface that only {stage} has belongs into its MATERIALS")
        instances[name] = assets.load_asset(path)
    import_meshes(instances, stage, f"/Game/Environment/{stage}")


def main():
    stage = sys.argv[sys.argv.index("--stage") + 1] if "--stage" in sys.argv else "Courtyard"
    if stage != "Courtyard":
        import_other_stage(stage)
        return
    if "--meshes-only" in sys.argv:
        names = [*PAINTED, *CUTOUTS, *PLAIN, "decal_rune_circle", "blood_water"]
        instances = {n: assets.load_asset(f"{MATERIALS}/MI_{n}") for n in names}
    else:
        t = import_textures()
        instances = make_instances({"painted": painted(t), "cutout": cutout(t), "decal": glowing_decal(t), "plain": plain(), "river": river(t), "flipbook": flipbook(t)}, t)
    if "--materials-only" not in sys.argv:
        if "--gore-only" not in sys.argv:
            import_meshes(instances, "Courtyard", "/Game/Environment/Courtyard")
        import_meshes(instances, "Gore", "/Game/Gore")


main()
