"""Imports the output of Tools/Audio/build_sounds.py into /Game/Audio with its sound classes, concurrency and attenuation.

    UnrealEditor-Cmd.exe <full path>/RPG.uproject -run=pythonscript -script="<full path>/Tools/Audio/import_audio.py"

Safe to run again: existing assets are updated. Options go inside the quotes, after the path:

    --only Boss,Music   beginnings of names
    --new               only sounds that are missing or whose file has changed, and only settings that differ
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mix_rules import GROUPS, PRIORITIES, SPACES

FOLDER = "/Game/Audio"
SOURCE = Path(__file__).resolve().parent / "out"
FINGERPRINT = "RPGSource"

assets = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

# Everything hangs under Master. The game sets its volumes itself, so these stay at 1 for the engine's own tools.
CLASSES = ("Music", "Effects", "Ambience")

def require(ok, message):
    if not ok:
        raise RuntimeError(message)
    return ok


def asset(name, kind, factory):
    path = f"{FOLDER}/{name}"
    found = assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(name, FOLDER, kind, factory())
    return require(found, f"Cannot create {path}")


def save(item):
    require(assets.save_loaded_asset(item, False), f"Cannot save {item.get_name()}")


def exists(name):
    return assets.does_asset_exist(f"{FOLDER}/{name}")


def fingerprint(entry):
    return hashlib.sha1((SOURCE / f"{entry['file']}.wav").read_bytes()).hexdigest()


def is_new(entry):
    """Missing, or made from another file. Waves without a fingerprint are from the time when the sounds were synthesised."""
    name = f"SW_{entry['file']}"
    source = SOURCE / f"{entry['file']}.wav"
    if not exists(name):
        return True
    if not source.exists():
        return False
    return assets.get_metadata_tag(assets.load_asset(f"{FOLDER}/{name}"), FINGERPRINT) != fingerprint(entry)


def build_classes(only_new):
    if only_new and all(exists(f"SC_{name}") for name in ("Master", *CLASSES)):
        return {name: assets.load_asset(f"{FOLDER}/SC_{name}") for name in CLASSES}
    master = asset("SC_Master", unreal.SoundClass, unreal.SoundClassFactory)
    children = {name: asset(f"SC_{name}", unreal.SoundClass, unreal.SoundClassFactory) for name in CLASSES}
    # The editor sets the parent of each child when this list changes.
    master.set_editor_property("child_classes", list(children.values()))
    for item in (master, *children.values()):
        save(item)
    return children


def build_groups(only_new):
    built = {}
    for name, (count, rule_name) in GROUPS.items():
        rule = getattr(unreal.MaxConcurrentResolutionRule, rule_name)
        known = exists(f"CON_{name}")
        item = asset(f"CON_{name}", unreal.SoundConcurrency, unreal.SoundConcurrencyFactory)
        built[name] = item
        # Structs arrive as copies, so they are changed and put back.
        settings = item.get_editor_property("concurrency")
        if only_new and known and settings.get_editor_property("max_count") == count and settings.get_editor_property("resolution_rule") == rule:
            continue
        settings.set_editor_property("max_count", count)
        settings.set_editor_property("resolution_rule", rule)
        settings.set_editor_property("voice_steal_release_time", 0.04)
        item.set_editor_property("concurrency", settings)
        save(item)
    return built


def build_spaces(only_new):
    built = {}
    for name, (radius, falloff) in SPACES.items():
        if only_new and exists(f"ATT_{name}"):
            built[name] = assets.load_asset(f"{FOLDER}/ATT_{name}")
            continue
        item = asset(f"ATT_{name}", unreal.SoundAttenuation, unreal.SoundAttenuationFactory)
        settings = item.get_editor_property("attenuation")
        for key, value in {
            "attenuate": True,
            "spatialize": True,
            "distance_algorithm": unreal.AttenuationDistanceModel.NATURAL_SOUND,
            "d_b_attenuation_at_max": -40.0,
            "falloff_mode": unreal.NaturalSoundFalloffMode.SILENT,
            "attenuation_shape": unreal.AttenuationShape.SPHERE,
            "attenuation_shape_extents": unreal.Vector(radius, 0.0, 0.0),
            "falloff_distance": falloff,
            # Far away the air takes the top off.
            "attenuate_with_lpf": True,
            "lpf_radius_min": radius,
            "lpf_radius_max": radius + falloff,
            "lpf_frequency_at_min": 20000.0,
            "lpf_frequency_at_max": 1800.0,
        }.items():
            settings.set_editor_property(key, value)
        item.set_editor_property("attenuation", settings)
        save(item)
        built[name] = item
    return built


def import_waves(entries):
    tasks = []
    for entry in entries:
        source = SOURCE / f"{entry['file']}.wav"
        require(source.exists(), f"{source} is missing. Run build_sounds.py first.")
        task = unreal.AssetImportTask()
        for key, value in dict(filename=str(source), destination_path=FOLDER, destination_name=f"SW_{entry['file']}", automated=True, replace_existing=True, replace_existing_settings=False, save=False).items():
            task.set_editor_property(key, value)
        # The classic importer, so that the result does not depend on the Interchange settings.
        task.set_editor_property("factory", unreal.SoundFactory())
        tasks.append(task)
    tools.import_asset_tasks(tasks)


def configure(entry, classes, groups, spaces):
    path = f"{FOLDER}/SW_{entry['file']}"
    sound = require(assets.load_asset(path), f"{path} was not imported")
    require(isinstance(sound, unreal.SoundWave), f"{path} is a {type(sound).__name__}, not a sound wave")
    sound.set_editor_property("looping", entry["loop"])
    sound.set_editor_property("sound_class_object", classes[entry["sound_class"]])
    sound.set_editor_property("concurrency_set", {groups[entry["group"]]})
    sound.set_editor_property("attenuation_settings", spaces[entry["space"]] if entry["space"] else None)
    sound.set_editor_property("priority", PRIORITIES.get(entry["group"], 1.0))
    if entry["loop"]:
        # Both pieces of music run all the time. A silent one that stopped would come back out of step.
        sound.set_editor_property("virtualization_mode", unreal.VirtualizationMode.PLAY_WHEN_SILENT)
        # Otherwise its silence would make it the first one to be dropped when channels run out.
        sound.set_editor_property("bypass_volume_scale_for_priority", entry["sound_class"] == "Music")
    assets.set_metadata_tag(sound, FINGERPRINT, fingerprint(entry))
    save(sound)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default="")
    parser.add_argument("--new", action="store_true")
    options = parser.parse_args(sys.argv[1:])
    wanted = tuple(filter(None, options.only.split(",")))

    manifest = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))
    entries = [entry for entry in manifest if not wanted or entry["file"].startswith(wanted)]
    if options.new:
        entries = [entry for entry in entries if is_new(entry)]
    classes, groups, spaces = build_classes(options.new), build_groups(options.new), build_spaces(options.new)
    if entries:
        import_waves(entries)
    for entry in entries:
        configure(entry, classes, groups, spaces)

    # Waves that are not in the table any more. The game does not play them, but they would still be cooked into it.
    known = {f"SW_{entry['file']}" for entry in manifest}
    names = [path.rsplit("/", 1)[1].split(".")[0] for path in assets.list_assets(FOLDER, recursive=False)]
    unused = sorted(name for name in names if name.startswith("SW_") and name not in known)
    if unused:
        unreal.log_warning(f"{len(unused)} old sounds in {FOLDER} are not used any more. Delete them by hand before packaging: {' '.join(unused)}")
    unreal.log(f"Imported {len(entries)} sounds into {FOLDER}: {', '.join(entry['file'] for entry in entries)}")


main()
