"""Unpacks the DLSS and FSR upscaler plugins into Plugins/ and ports FSR to Unreal 5.9.

Usage: python Tools/Upscalers/install.py --dlss dlss.zip --fsr fsr.zip --engine "C:/.../UE_5.9"
See docs/UPSCALERS.md for the downloads.
"""
import argparse
import json
import re
import shutil
import zipfile
from pathlib import Path

PLUGINS = Path(__file__).resolve().parents[2] / "Plugins"
SKIP_FOLDERS = ("intermediate/", "binaries/win64/", "binaries/thirdparty/winarm64/", "source/fidelityfx-sdk/kits/fidelityfx/docs/")
TOKEN = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])+\'|[{}]', re.S)


def unpack(archive, prefix, name):
    """Copies one plugin without its prebuilt binaries, which do not match the released engine."""
    with zipfile.ZipFile(archive) as source:
        members = [m for m in source.infolist() if m.filename.startswith(prefix) and not m.is_dir()]
        if not members:
            raise SystemExit(f"{archive} does not contain {prefix}")
        for member in members:
            relative = member.filename[len(prefix):]
            if relative.lower().startswith(SKIP_FOLDERS) or relative.lower().endswith(".pdb"):
                continue
            target = PLUGINS / name / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open(member) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
    print("Unpacked", name)


def class_body(header, name):
    """Returns the full declaration of a class from an engine header."""
    text = header.read_text(encoding="utf-8-sig")
    start = re.search(r"^class (?:\w+_API )?" + name + r"\b(?!;)[^;{]*\{", text, re.M)
    depth = 1
    for token in TOKEN.finditer(text, start.end()):
        depth += {"{": 1, "}": -1}.get(token.group(), 0)
        if depth == 0:
            return text[start.start():token.end()] + ";\n"
    raise SystemExit(f"Could not read {name} from {header}")


def guard(text, first, last):
    """Leaves out methods that touch members the copy cannot access, as AMD does. Methods do not change the layout."""
    start = text.rfind("\n", 0, text.index(first)) + 1
    end = text.index(last, start) + len(last)
    return f"{text[:start]}#ifdef FFXRDGBUILDER_DELETE\n{text[start:end]}\n#endif // FFXRDGBUILDER_DELETE{text[end:]}"


def port_fsr(engine):
    """FSR reads private engine state through copies of two classes. AMD ships none for 5.9, so copy them from the engine.

    static_asserts in the plugin compare the sizes and stop the build if a copy is wrong.
    """
    shared = PLUGINS / "FSR/Source/FFXShared/Public"
    runtime = Path(engine) / "Engine/Source/Runtime"
    notice = (shared / "FRDGBuilderVersions/FRDGBuilder_5_8_0.h").read_text().split("class FRDGBuilder")[0]

    builder = class_body(runtime / "RenderCore/Public/RenderGraphBuilder.h", "FRDGBuilder").replace("UE_API", "RENDERCORE_API")
    builder = guard(builder, "FRDGPassHandle GetEpilogueBarrierPassHandle(FRDGPassHandle Handle)", "FRDGSubresourceState* AllocSubresource();")
    builder = guard(builder, "FRDGBufferReservedCommitHandle AcquireReservedCommitHandle(FRDGBuffer* Buffer)", "return Handle;\n\t}")
    (shared / "FRDGBuilderVersions/FRDGBuilder_5_9_0.h").write_text(notice + builder)

    slate = class_body(runtime / "Slate/Public/Framework/Application/SlateApplication.h", "FSlateApplication").replace("UE_API", "SLATE_API")
    (shared / "FSlateApplicationVersions/FSlateApplication_5_9_0.h").write_text(notice + slate)

    for name in ("FFXSlateApplicationBase.h", "FFXRDGBuilderBase.h"):
        path = shared / name
        path.write_text(path.read_text().replace("UE_VERSION_AT_LEAST(5, 9, 0)", "UE_VERSION_AT_LEAST(5, 10, 0)"))
    plugin = PLUGINS / "FSR/FSR.uplugin"
    description = json.loads(plugin.read_text())
    description["EngineVersion"] = "5.9.0"
    # Frame generation is not used, and its module stops the engine when there is no window, as in Tools/Test/run.ps1.
    description["Modules"] = [m for m in description["Modules"] if m["Name"] != "FFXFrameInterpolation"]
    plugin.write_text(json.dumps(description, indent="\t"))
    print("Ported FSR to 5.9")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dlss")
    parser.add_argument("--fsr")
    parser.add_argument("--engine", help="folder that contains Engine/, needed for FSR")
    args = parser.parse_args()
    if args.dlss:
        unpack(args.dlss, "Plugins/DLSS/", "DLSS")
        unpack(args.dlss, "Plugins/StreamlineNGXCommon/", "StreamlineNGXCommon")
    if args.fsr:
        if not args.engine:
            parser.error("--fsr needs --engine")
        unpack(args.fsr, "UE-FSR-4_1_2/FSR-580/FSR/", "FSR")
        port_fsr(args.engine)


if __name__ == "__main__":
    main()
