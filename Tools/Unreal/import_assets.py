"""Imports the output of Tools/Blender/build_all.py into the asset paths of docs/CONTRACTS.md. Safe to run again.

In the editor's Python console, or headless:

    UnrealEditor-Cmd.exe <full path>/RPG.uproject -run=pythonscript -AllowCommandletRendering -script="<full path>/Tools/Unreal/import_assets.py"

Options: --source <dir> (default Tools/Blender/out in the project), --only Mage,Forest,Snow_Pine
"""

import argparse
import json
import sys
from pathlib import Path

import unreal

MATERIALS = "/Game/Materials"
MASTER = f"{MATERIALS}/M_RPG_Master"
OUTLINE = f"{MATERIALS}/M_RPG_Outline"

# Name: (roughness, emissive strength, normal strength). A normal strength of 0 also compiles the surface detail out.
INSTANCES = {
    "MI_Character": (0.75, 0.0, 0.0),
    "MI_CharacterGlow": (0.4, 5.0, 0.0),
    "MI_Prop": (0.85, 0.0, 0.25),
    "MI_PropGlow": (0.4, 4.0, 0.0),
}

assets = unreal.EditorAssetLibrary
materials = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


# Materials

def connect(source, target, pin):
    require(materials.connect_material_expressions(source, "", target, pin), f"Cannot connect to pin '{pin}' of {target.get_name()}")


def connect_output(source, output):
    require(materials.connect_material_property(source, "", output), f"Cannot connect material output {output}")


def start_material(path):
    """Existing material without its nodes, or a new one, and a function that adds nodes to it."""
    if assets.does_asset_exist(path):
        material = assets.load_asset(path)
        materials.delete_all_material_expressions(material)
    else:
        material = tools.create_asset(path.rsplit("/", 1)[1], MATERIALS, unreal.Material, unreal.MaterialFactoryNew())
    require(material, f"Cannot create {path}")

    def node(kind, x, y, **properties):
        expression = materials.create_material_expression(material, kind, x, y)
        require(expression, f"Cannot create {kind}")
        for name, value in properties.items():
            expression.set_editor_property(name, value)
        return expression

    return material, node


def finish_material(material, *usages):
    # The game runs with -game, where missing usage flags are not added automatically.
    for usage in usages:
        materials.set_base_material_usage(material, usage, True)
    errors = materials.recompile_material(material)
    require(not errors, f"{material.get_name()} does not compile: {errors}")
    require(assets.save_loaded_asset(material, False), f"Cannot save {material.get_name()}")
    return material


def build_outline():
    """Black line around characters. The shell encloses the body, so ray tracing and shadows must not see it."""
    material, node = start_material(OUTLINE)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", False)
    connect_output(node(unreal.MaterialExpressionConstant3Vector, -300, 0, constant=unreal.LinearColor(0.004, 0.003, 0.008, 1)), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    visible = node(unreal.MaterialExpressionConstant, -800, 200, r=1.0)
    hidden = node(unreal.MaterialExpressionConstant, -800, 300, r=0.0)
    traced = node(unreal.MaterialExpressionRayTracingQualitySwitch, -550, 200)
    connect(visible, traced, "Normal")
    connect(hidden, traced, "RayTraced")
    shadow = node(unreal.MaterialExpressionShadowReplace, -300, 200)
    connect(traced, shadow, "Default")
    connect(hidden, shadow, "Shadow")
    connect_output(shadow, unreal.MaterialProperty.MP_OPACITY_MASK)
    return finish_material(material, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)


def build_master():
    """Base colour from vertex colours, with parameters for tint, roughness, glow and surface detail."""
    material, node = start_material(MASTER)

    # Vertex colours reach the shader as sRGB bytes without decoding, so the power brings them back to linear.
    linear = node(unreal.MaterialExpressionPower, -900, 0, const_exponent=2.2)
    connect(node(unreal.MaterialExpressionVertexColor, -1150, 0), linear, "Base")
    color = node(unreal.MaterialExpressionMultiply, -650, 0)
    connect(linear, color, "A")
    connect(node(unreal.MaterialExpressionVectorParameter, -900, 180, parameter_name="Tint", default_value=unreal.LinearColor(1, 1, 1, 1)), color, "B")
    connect_output(color, unreal.MaterialProperty.MP_BASE_COLOR)

    connect_output(node(unreal.MaterialExpressionScalarParameter, -300, 150, parameter_name="Roughness", default_value=0.8), unreal.MaterialProperty.MP_ROUGHNESS)

    glow = node(unreal.MaterialExpressionMultiply, -300, 300)
    connect(color, glow, "A")
    connect(node(unreal.MaterialExpressionScalarParameter, -650, 350, parameter_name="EmissiveStrength", default_value=0.0), glow, "B")
    connect_output(glow, unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    # Two world-space noises tilt the normal a little, so that large flat faces catch the light like hand-made clay.
    strength = node(unreal.MaterialExpressionScalarParameter, -1150, 800, parameter_name="NormalStrength", default_value=0.0)
    slopes = []
    for row, scale in enumerate((0.031, 0.047)):
        noise = node(unreal.MaterialExpressionNoise, -1150, 550 + row * 120, scale=scale, levels=2, output_min=-1.0, output_max=1.0)
        slope = node(unreal.MaterialExpressionMultiply, -900, 550 + row * 120)
        connect(noise, slope, "A")
        connect(strength, slope, "B")
        slopes.append(slope)
    flat = node(unreal.MaterialExpressionAppendVector, -700, 580)
    connect(slopes[0], flat, "A")
    connect(slopes[1], flat, "B")
    tilted = node(unreal.MaterialExpressionAppendVector, -550, 600)
    connect(flat, tilted, "A")
    connect(node(unreal.MaterialExpressionConstant, -700, 700, r=1.0), tilted, "B")
    normal = node(unreal.MaterialExpressionNormalize, -400, 600)
    connect(tilted, normal, "VectorInput")
    detail = node(unreal.MaterialExpressionStaticSwitchParameter, -220, 600, parameter_name="UseSurfaceDetail", default_value=False)
    connect(normal, detail, "True")
    connect(node(unreal.MaterialExpressionConstant3Vector, -400, 720, constant=unreal.LinearColor(0, 0, 1, 0)), detail, "False")
    connect_output(detail, unreal.MaterialProperty.MP_NORMAL)

    usages = unreal.MaterialUsage
    return finish_material(material, usages.MATUSAGE_SKELETAL_MESH, usages.MATUSAGE_INSTANCED_STATIC_MESHES, usages.MATUSAGE_STATIC_MESH, usages.MATUSAGE_NANITE)


def build_instances(master):
    result = {}
    for name, (roughness, emissive, normal) in INSTANCES.items():
        path = f"{MATERIALS}/{name}"
        if assets.does_asset_exist(path):
            instance = assets.load_asset(path)
        else:
            instance = tools.create_asset(name, MATERIALS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        require(instance, f"Cannot create {path}")
        materials.set_material_instance_parent(instance, master)
        for parameter, value in (("Roughness", roughness), ("EmissiveStrength", emissive), ("NormalStrength", normal)):
            materials.set_material_instance_scalar_parameter_value(instance, parameter, value)
        materials.set_material_instance_static_switch_parameter_value(instance, "UseSurfaceDetail", normal > 0.0)
        materials.update_material_instance(instance)
        require(assets.save_loaded_asset(instance, False), f"Cannot save {path}")
        result[name] = instance
    return result


# Meshes and animations

def set_shared(data):
    data.set_editor_property("import_uniform_scale", 1.0)
    data.set_editor_property("convert_scene", True)
    data.set_editor_property("force_front_x_axis", False)
    data.set_editor_property("convert_scene_unit", True)


def import_options(kind, skeleton=None):
    options = unreal.FbxImportUI()
    options.set_editor_property("automated_import_should_detect_type", False)
    options.set_editor_property("mesh_type_to_import", kind)
    options.set_editor_property("original_import_type", kind)
    options.set_editor_property("import_materials", False)
    options.set_editor_property("import_textures", False)
    options.set_editor_property("create_physics_asset", False)
    options.set_editor_property("import_as_skeletal", kind != unreal.FBXImportType.FBXIT_STATIC_MESH)
    options.set_editor_property("import_mesh", kind != unreal.FBXImportType.FBXIT_ANIMATION)
    options.set_editor_property("import_animations", kind == unreal.FBXImportType.FBXIT_ANIMATION)
    if kind == unreal.FBXImportType.FBXIT_ANIMATION:
        options.set_editor_property("skeleton", skeleton)
        data = options.get_editor_property("anim_sequence_import_data")
        data.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
        data.set_editor_property("remove_redundant_keys", True)
    else:
        static = kind == unreal.FBXImportType.FBXIT_STATIC_MESH
        data = options.get_editor_property("static_mesh_import_data" if static else "skeletal_mesh_import_data")
        data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        if static:
            data.set_editor_property("combine_meshes", True)
            # Collision comes only from the UCX_ boxes that build_all.py adds to blocking props.
            data.set_editor_property("auto_generate_collision", False)
            data.set_editor_property("one_convex_hull_per_ucx", True)
            data.set_editor_property("generate_lightmap_u_vs", False)
            data.set_editor_property("build_nanite", False)
        else:
            data.set_editor_property("import_morph_targets", False)
            data.set_editor_property("use_t0_as_ref_pose", False)
            # Joints move when a character is redesigned
            data.set_editor_property("update_skeleton_reference_pose", True)
    set_shared(data)
    return options


def import_file(path, folder, options, expected):
    require(path.is_file(), f"Missing file {path}")
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(path))
    task.set_editor_property("destination_path", folder)
    task.set_editor_property("destination_name", path.stem)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("save", False)
    task.set_editor_property("factory", unreal.FbxFactory())
    task.set_editor_property("options", options)
    tools.import_asset_tasks([task])

    asset = assets.load_asset(f"{folder}/{path.stem}") if assets.does_asset_exist(f"{folder}/{path.stem}") else None
    require(isinstance(asset, expected), f"{path.name} did not become a {expected.__name__} at {folder}")
    return asset


def import_prop(name, entry, source, instances):
    theme = name.split("_", 1)[0]
    mesh = import_file(source / entry["mesh"], f"/Game/Environment/{theme}", import_options(unreal.FBXImportType.FBXIT_STATIC_MESH), unreal.StaticMesh)
    for index, slot in enumerate(mesh.get_editor_property("static_materials")):
        glow = "glow" in str(slot.get_editor_property("material_slot_name")).lower()
        mesh.set_material(index, instances["MI_PropGlow" if glow else "MI_Prop"])
    count = collision_count(mesh)
    require(bool(count) == entry["blocks"], f"SM_{name} has {count} collision shapes, blocking is {entry['blocks']}")
    require(assets.save_loaded_asset(mesh, False), f"Cannot save SM_{name}")


def collision_count(mesh):
    # The subsystem does not exist when this runs as a commandlet, the older library always does.
    editor = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) or unreal.EditorStaticMeshLibrary
    # UCX_ boxes arrive as convex shapes, or as simple boxes when the importer recognises them.
    # Both answer -1 for a mesh without any collision data.
    return max(0, editor.get_simple_collision_count(mesh)) + max(0, editor.get_convex_collision_count(mesh))


def import_character(name, entry, source, instances):
    folder = f"/Game/Characters/{name}"
    mesh = import_file(source / entry["mesh"], folder, import_options(unreal.FBXImportType.FBXIT_SKELETAL_MESH), unreal.SkeletalMesh)
    slots = mesh.get_editor_property("materials")
    for index in range(len(slots)):
        # Array items are copies, so each one is written back.
        slot = slots[index]
        slot_name = str(slot.get_editor_property("material_slot_name")).lower()
        kind = "Outline" if "outline" in slot_name else "MI_CharacterGlow" if "glow" in slot_name else "MI_Character"
        slot.set_editor_property("material_interface", instances[kind])
        slots[index] = slot
    mesh.set_editor_property("materials", slots)
    skeleton = mesh.get_editor_property("skeleton")
    require(skeleton, f"SK_{name} has no skeleton")
    require(assets.save_loaded_asset(skeleton, False) and assets.save_loaded_asset(mesh, False), f"Cannot save SK_{name}")

    for path in entry["animations"].values():
        sequence = import_file(source / path, folder, import_options(unreal.FBXImportType.FBXIT_ANIMATION, skeleton), unreal.AnimSequence)
        require(assets.save_loaded_asset(sequence, False), f"Cannot save {path}")
    # Importing animations can add to the skeleton.
    assets.save_loaded_asset(skeleton)


def main():
    project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
    parser = argparse.ArgumentParser(prog="import_assets.py")
    parser.add_argument("--source", type=Path, default=Path("Tools/Blender/out"))
    parser.add_argument("--only", default="")
    args = parser.parse_args(sys.argv[1:])
    source = args.source if args.source.is_absolute() else project / args.source
    manifest_path = source / "manifest.json"
    require(manifest_path.is_file(), f"{manifest_path} does not exist. Run Tools/Blender/build_all.py first.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    wanted = {name.strip().lower() for name in args.only.split(",") if name.strip()}
    jobs = [(import_character, n, e) for n, e in manifest["characters"].items() if not wanted or n.lower() in wanted]
    jobs += [(import_prop, n, e) for n, e in manifest["props"].items() if not wanted or n.lower() in wanted or n.split("_")[0].lower() in wanted]
    require(jobs, "Nothing to import. Check --only and the manifest.")

    # These options belong to the classic FBX importer. Interchange would ignore some of them.
    previous = unreal.SystemLibrary.get_console_variable_int_value("Interchange.FeatureFlags.Import.FBX")
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    failed = []
    try:
        instances = build_instances(build_master())
        instances["Outline"] = build_outline()
        with unreal.ScopedSlowTask(len(jobs), "Importing RPG art") as progress:
            progress.make_dialog(True)
            for run, name, entry in jobs:
                if progress.should_cancel():
                    failed.append("cancelled by the user")
                    break
                progress.enter_progress_frame(1, name)
                try:
                    run(name, entry, source, instances)
                except Exception as error:  # One broken file must not stop the others.
                    unreal.log_error(f"{name}: {error}")
                    failed.append(name)
    finally:
        unreal.SystemLibrary.execute_console_command(None, f"Interchange.FeatureFlags.Import.FBX {previous}")

    unreal.log(f"Imported {len(jobs) - len(failed)} of {len(jobs)} models from {source}")
    if failed:
        raise RuntimeError(f"Import problems: {', '.join(failed)}")


main()
