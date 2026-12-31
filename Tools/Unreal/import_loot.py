"""Imports the loot models and creates their materials. Safe to run again. Needs the courtyard materials.

    blender --background --python Tools/Blender/build_loot.py -- --out Tools/Blender/out/Loot
    UnrealEditor-Cmd.exe <full path>/RPG.uproject -run=pythonscript -AllowCommandletRendering -script="<full path>/Tools/Unreal/import_loot.py"

Options: --materials-only
"""

import json
import sys
from pathlib import Path

import unreal

PROJECT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
sys.path.insert(0, str(PROJECT / "Tools" / "Unreal"))
sys.dont_write_bytecode = True

from graph import Graph, Output, assets, editing, tools

# import_courtyard.py runs when it is imported. With both options it loads its materials and changes nothing.
arguments, sys.argv = sys.argv, ["import_courtyard.py", "--meshes-only", "--materials-only"]
import import_courtyard as courtyard
sys.argv = arguments

MESHES, MATERIALS = "/Game/Loot", "/Game/Loot/Materials"
SOURCE = PROJECT / "Tools" / "Blender" / "out" / "Loot"


def light():
    """Light without substance. Additive, so it is not in the depth buffer and gets no outline. The vertices hold its shape."""
    g = Graph("M_LootLight", MATERIALS)
    g.material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    g.material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    g.material.set_editor_property("two_sided", True)
    g.finish({Output.MP_EMISSIVE_COLOR: g.times(g.times(courtyard.grime(g), g.color((1, 1, 1))), g.scalar("Glow", 1.0))})
    return g.material


def solids():
    """Instances of the courtyard's flat material, in the colours that Tools/Blender/loot.py asks for."""
    master = assets.load_asset(f"{courtyard.MATERIALS}/M_Plain")
    if not master:
        raise RuntimeError("Run import_courtyard.py first: M_Plain is missing")
    made = {}
    for name, (color, roughness, metal, glow_color, glow) in json.loads((SOURCE / "materials.json").read_text()).items():
        path = f"{MATERIALS}/MI_{name}"
        item = assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(f"MI_{name}", MATERIALS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        editing.set_material_instance_parent(item, master)
        for key, value in (("Roughness", roughness), ("Metallic", metal), ("Glow", glow)):
            editing.set_material_instance_scalar_parameter_value(item, key, value)
        for key, value in (("Color", color), ("GlowColor", glow_color)):
            editing.set_material_instance_vector_parameter_value(item, key, unreal.LinearColor(*value, 1.0))
        editing.update_material_instance(item)
        assets.save_loaded_asset(item, False)
        made[name] = item
    unreal.log(f"Created {len(made)} loot materials")
    return made


def main():
    instances = {**solids(), "loot_light": light()}
    if "--materials-only" in sys.argv:
        return
    # The rest are the courtyard's own
    for entry in json.loads((SOURCE / "manifest.json").read_text()):
        for name in entry["materials"]:
            if name not in instances:
                instances[name] = assets.load_asset(f"{courtyard.MATERIALS}/MI_{name}")
                if not instances[name]:
                    raise RuntimeError(f"MI_{name} is missing: run import_courtyard.py first")
    courtyard.import_meshes(instances, "Loot", MESHES)


main()
