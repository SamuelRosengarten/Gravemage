"""Writes the tests of docs/LOOK.md: what a frame costs in six heavy places, and what each way to save brings. Run alone, one after the other:

    python Tools/Test/speed.py
    .\\Tools\\Test\\run.ps1 speed_places -Width 3840 -Height 2160       then  python Tools/Test/speed.py read speed_places
    .\\Tools\\Test\\run.ps1 speed_ways -Width 3840 -Height 2160

Every way is measured between two rounds without it, because the card gets warmer and slower.
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLACES = {"clearing": (2700, 6900), "watchfire": (3760, 8300), "ford": (9140, 33260), "siege": (11690, 50820), "heath": (17300, 45700), "ridge": (31700, 7900)}
# Name: (on, off)
WAYS = {
    "hzb": ("r.HZBOcclusion 1", "r.HZBOcclusion 0"),
    "no_dof": ("r.DepthOfFieldQuality 0", "r.DepthOfFieldQuality 2"),
    "no_outline": ("ShowFlag.PostProcessMaterial 0", "ShowFlag.PostProcessMaterial 1"),
    "no_megalights": ("r.MegaLights.Allowed 0", "r.MegaLights.Allowed 1"),
    "megalights_1_sample": ("r.MegaLights.NumSamplesPerPixel 1", "r.MegaLights.NumSamplesPerPixel 2"),
    "no_fog": ("r.VolumetricFog 0", "r.VolumetricFog 1"),
    "lumen_software": ("r.Lumen.HardwareRayTracing 0", "r.Lumen.HardwareRayTracing 1"),
    "no_lumen": ("r.Lumen.DiffuseIndirect.Allow 0", "r.Lumen.DiffuseIndirect.Allow 1"),
    "no_moon_shadow": ("r.Shadow.Virtual.SMRT.RayCountDirectional 0", "r.Shadow.Virtual.SMRT.RayCountDirectional 3"),
    "no_translucency": ("ShowFlag.Translucency 0", "ShowFlag.Translucency 1"),
}
START = ["0 fresh", "1 rpg.Peace 1", "1.5 rpg.God", "2 rpg.Seed 7"]


def measure(lines, at, name):
    lines += [f"{at:g} rpg.Frames 1", f"{at + 2:g} rpg.Frames 0"]
    return at + 2.1


def places():
    lines, at, order = list(START), 8.0, []
    for name, (x, y) in PLACES.items():
        lines += [f"{at:g} rpg.Teleport {x} {y}", f"{at + 8:g} ProfileGPU"]
        at = measure(lines, at + 9.5, name)
        order.append(name)
    return order, lines + [f"{at + 1:g} quit"]


def ways(place="clearing"):
    x, y = PLACES[place]
    lines, order = [*START, f"8 rpg.Teleport {x} {y}"], ["base"]
    at = measure(lines, 18.0, "base")
    for name, (on, off) in WAYS.items():
        lines.append(f"{at:g} {on}")
        at = measure(lines, at + 1.2, name)
        lines.append(f"{at:g} {off}")
        at = measure(lines, at + 1.2, "base")
        order += [name, "base"]
    # F8 goes to the next upscaler: the log says which
    for _ in range(3):
        lines.append(f"{at:g} rpg.Key F8")
        at = measure(lines, at + 2.5, "upscaler")
        order.append("upscaler")
    return order, lines + [f"{at + 1:g} quit"]


def sizes(place="clearing"):
    """Each upscaler with the inner picture of Balanced with DLSS (50), Balanced (59) and Quality (67)."""
    x, y = PLACES[place]
    lines, order, at = [*START, f"8 rpg.Teleport {x} {y}"], [], 17.0
    for upscaler in ("DLSS", "FSR", "TSR"):
        if upscaler != "DLSS":
            lines.append(f"{at:g} rpg.Key F8")
            at += 1.5
        for size in (50, 59, 67):
            lines.append(f"{at:g} r.ScreenPercentage {size}")
            lines.append(f"{at + 2.6:g} shot filename=\"@OUT@/{upscaler}-{size}.png\"")
            at = measure(lines, at + 3.6, "")
            order.append(f"{upscaler} {size}")
    return order, lines + [f"{at + 1:g} quit"]


def proof():
    """The piece of docs/LOOK.md that the user judges: pictures, and the times standing and on foot."""
    lines, at, order = list(START), 8.0, []
    for name in ("watchfire", "clearing"):
        x, y = PLACES[name]
        lines += [f"{at:g} rpg.Teleport {x} {y}", f"{at + 8:g} shot filename=\"@OUT@/{name}.png\"", f"{at + 8.6:g} ProfileGPU"]
        at = measure(lines, at + 9.5, name)
        order.append(name)
    lines += [f"{at:g} rpg.Teleport 3760 8300", f"{at + 3:g} rpg.Walk 2700 6900", f"{at + 3.2:g} rpg.Frames 1", f"{at + 8:g} rpg.Frames 0"]
    return [*order, "on foot"], lines + [f"{at + 9:g} quit"]


TESTS = {"speed_proof": proof, "speed_places": places, "speed_ways": ways, "speed_sizes": sizes}


def read(name):
    log = (HERE.parents[1] / "Saved" / "Test" / name / "log.txt").read_text(encoding="utf-8", errors="ignore")
    order, _ = TESTS[name]()
    found = [float(v) for v in re.findall(r"Frames: \d+, median ([\d.]+) ms", log)]
    print(*re.findall(r"Graphics preset: [^\n]+", log)[-1:], "| upscalers:", *re.findall(r"Upscaler: \w+", log)[-4:])
    for k, (what, ms) in enumerate(zip(order, found)):
        if what == "base" and name == "speed_ways":
            continue
        near = [found[j] for j in (k - 1, k + 1) if 0 <= j < len(found) and order[j] == "base"]
        print(f"{what:22} {ms:5.1f} ms" + (f"   saves {sum(near) / len(near) - ms:+.1f}" if near else ""))
    print("base", [v for w, v in zip(order, found) if w == "base"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["read"]:
        read(sys.argv[2])
    else:
        for name, make in TESTS.items():
            order, lines = make()
            (HERE / f"{name}.txt").write_text("\n".join([f"# Written by speed.py, in this order: {' '.join(order)}", *lines]) + "\n", encoding="ascii", newline="\n")
            print(name, lines[-1].split()[0], "s")
