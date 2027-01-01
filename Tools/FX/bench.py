"""Plays attacks with the real code of Source/RPG/FX outside of the engine and draws them as strips of frames.

    python Tools/FX/bench.py "<name>=<source folder>|<sheets folder>" ... -- <out.png> <scene>[@t,t,t...] ...

Every scene becomes one row per source, in the order they are given, so old and new stand one above the other. The source folder holds
Source/RPG, the sheets folder holds the pictures of make_textures.py. A name with "old" in it is compiled without the newest functions.
The strips have the size of the game: 1080 rows, a man is 110 pixels tall. The scenes are in bench/bench.cpp.

It compiles a handful of files with cl.exe in a few seconds, against the small stand-in for the engine in bench/stub. That does not replace
the real build, but it finds most mistakes. The floor and the lights are only an impression.
"""

import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import fxlib as fx
from make_textures import SHEETS

HERE = Path(__file__).resolve().parent
WORK = Path(tempfile.gettempdir()) / "gravemage_fx_bench"
FILES = ("FX/RPGFXField.cpp", "FX/RPGFXTypes.cpp", "FX/RPGFXEffects.cpp", "FX/RPGFXBlades.cpp", "Magic/RPGMeleeFX.cpp", "Magic/RPGSpellFXManager.cpp",
         "Magic/RPGSpellFXManagerBasic.cpp", "Crafting/RPGWandFX.cpp")
MOMENTS = {"": (0.03, 0.1, 0.18, 0.28, 0.45, 0.8)}
# Half of the game's pixels: one of these is one cell of the pixel pass
WIDE, HIGH = 250, 190
PEOPLE = ((0, 0, 0), (55, 210, 0), (-95, 300, 1), (150, 330, 1), (20, 420, 1))


def compiler():
    found = sorted(Path("C:/Program Files (x86)/Microsoft Visual Studio").glob("*/*/VC/Auxiliary/Build/vcvars64.bat")) + sorted(Path("C:/Program Files/Microsoft Visual Studio").glob("*/*/VC/Auxiliary/Build/vcvars64.bat"))
    if not found:
        raise SystemExit("No Visual C++ tools found")
    return found[-1]


def build(name, source):
    """One program per source folder. Headers that the stand-in does not have on its own all lead to Engine.h."""
    root = Path(source).resolve() / "Source" / "RPG"
    place = WORK / name
    place.mkdir(parents=True, exist_ok=True)
    forward = place / "forward"
    wanted = set()
    for path in [root / f for f in FILES] + [*root.glob("FX/*.h"), *root.glob("Magic/*.h"), root / "Core/RPGTypes.h", root / "Crafting/RPGWandFX.h"]:
        wanted |= set(re.findall(r'#include "([^"]+)"', path.read_text(encoding="utf-8-sig")))
    for include in wanted:
        if (root / include).is_file() or (HERE / "bench/stub" / include).is_file():
            continue
        target = forward / include
        target.parent.mkdir(parents=True, exist_ok=True)
        extra = "#undef BENCH_SUPER\n#define BENCH_SUPER AActor\n" if include.endswith(".generated.h") else ""
        target.write_text(f'#pragma once\n#include "Engine.h"\n{extra}')
    (forward / "RPG.h").write_text('#pragma once\n#include "Engine.h"\n')
    flags = ["/nologo", "/std:c++20", "/EHsc", "/O1", "/MP4", "/W3", "/wd4244", "/wd4305", "/wd4267", "/we4456", "/we4457", "/we4458", "/we4459", "/permissive-", "/utf-8", "/D_CRT_SECURE_NO_WARNINGS"]
    if "old" in name:
        flags.append("/DBENCH_OLD")
    lines = [*flags, f'/I"{HERE / "bench/stub"}"', f'/I"{forward}"', f'/I"{root}"', f'"{HERE / "bench/bench.cpp"}"', *(f'"{root / f}"' for f in FILES), "/Febench.exe"]
    (place / "args.rsp").write_text("\n".join(lines).replace("\\", "/"))
    batch = place / "build.bat"
    batch.write_text(f'@call "{compiler()}" >nul\n@cd /d "{place}"\n@cl @args.rsp\n')
    done = subprocess.run(["cmd", "/c", str(batch)], capture_output=True, text=True, errors="replace")
    if done.returncode:
        problems = [line for line in done.stdout.splitlines() if "error" in line]
        raise SystemExit("\n".join(problems[:25]) or done.stdout[-2000:] + done.stderr)
    return place / "bench.exe"


def read(text):
    frames, totals = [], (0, 0)
    for line in text.splitlines():
        word, *rest = line.split()
        if word == "frame":
            frames.append({"at": float(rest[0]), "quads": [], "lights": []})
        elif word == "quad":
            sheet = rest[1].rsplit("T_FX_", 1)[-1] if "T_FX_" in rest[1] else "-"
            frames[-1]["quads"].append((int(rest[2]), sheet, "Ground" in rest[0], [float(v) for v in rest[3:]]))
        elif word == "light":
            frames[-1]["lights"].append([float(v) for v in rest])
        elif word == "most":
            totals = tuple(int(v) for v in rest)
    return frames, totals


PITCH = np.radians(33)
FORWARD, UP, RIGHT = np.array([np.cos(PITCH), 0, -np.sin(PITCH)]), np.array([np.sin(PITCH), 0, np.cos(PITCH)]), np.array([0, 1.0, 0])
EYE = np.array([70.0, 170.0, 50.0]) - FORWARD * 2960
FOCAL = 480 / np.tan(np.radians(24))


def project(p):
    d = np.asarray(p, float) - EYE
    depth = d @ FORWARD
    return WIDE / 2 + FOCAL * (d @ RIGHT) / depth, HIGH / 2 - FOCAL * (d @ UP) / depth, depth


def floor_texture():
    path = HERE.parent / "Textures" / "out" / "T_floor_flagstone_D.png"
    return np.asarray(Image.open(path).convert("RGB"), np.float32) / 255


def draw(job):
    frame, folder = job
    table = fx.ramp_table() ** 2.2
    px, py = np.meshgrid(np.arange(WIDE) + 0.5, np.arange(HIGH) + 0.5)
    ray = FORWARD + ((px - WIDE / 2) / FOCAL)[..., None] * RIGHT + ((HIGH / 2 - py) / FOCAL)[..., None] * UP
    reach = -EYE[2] / ray[..., 2]
    world = EYE + ray * reach[..., None]
    depth = world @ FORWARD - EYE @ FORWARD
    tile = floor_texture()
    n = tile.shape[0]
    albedo = tile[np.int32(np.floor(-world[..., 0] / 620 * n)) % n, np.int32(np.floor(world[..., 1] / 620 * n)) % n] ** 2.2
    normal = np.zeros_like(world) + np.array([0, 0, 1.0])
    # People as upright shapes: the player and some of the Oathbroken
    for x, y, foe in sorted(PEOPLE, reverse=True):
        cx, cy, far = project((x, y, 90))
        scale = FOCAL / far
        u, v = (px - cx) / scale, (py - cy) / scale / np.cos(PITCH)
        head = np.hypot(u, v + 72) < 15
        body = (np.abs(u) < 17 + 9 * np.clip(v + 52, 0, 140) / 140) & (v > -58) & (v < 88)
        mask = head | body
        albedo = np.where(mask[..., None], np.array([0.3, 0.1, 0.1]) * (1 + 0.5 * (v < -58))[..., None] if foe else np.array([0.2, 0.15, 0.34]), albedo)
        depth = np.where(mask, far, depth)
        side = np.stack([np.full_like(u, -0.8), np.clip(u / 26, -1, 1), np.full_like(u, 0.35)], -1)
        normal = np.where(mask[..., None], side, normal)
        world = np.where(mask[..., None], np.stack([np.full_like(u, x), y + u, 90 - v], -1), world)
    light = np.zeros_like(world) + np.array([0.13, 0.165, 0.27])
    for x, y, z, r, g, b, power, radius, _ in frame["lights"]:
        to = np.array([x, y, z]) - world
        far = np.linalg.norm(to, axis=-1)
        facing = np.clip((to * normal).sum(-1) / np.maximum(far, 1), 0.05, 1)
        fall = np.clip(1 - (far / radius) ** 4, 0, 1) ** 2 / (np.maximum(far, 25) / 100) ** 2
        light += (power * 0.11 * facing * fall)[..., None] * np.array([r, g, b]) ** 2.2
    image = albedo * light

    sheets = {}
    for _, sheet, flat, v in sorted(frame["quads"], key=lambda q: q[0]):
        if sheet == "-" or sheet not in SHEETS:
            continue
        if sheet not in sheets:
            sheets[sheet] = np.asarray(Image.open(Path(folder) / f"T_FX_{sheet}.png"))
        picture = sheets[sheet]
        columns = SHEETS[sheet][2]
        size = picture.shape[1] // columns
        at, ax, ay, data = np.array(v[:3]), np.array(v[3:6]), np.array(v[6:9]), v[9:]
        corners = np.array([project(at + ax * i + ay * j)[:2] for i in (-0.5, 0.5) for j in (-0.5, 0.5)])
        x0, y0 = np.floor(corners.min(0)).astype(int).clip(0)
        x1, y1 = np.ceil(corners.max(0)).astype(int) + 1
        x1, y1 = min(x1, WIDE), min(y1, HIGH)
        if x0 >= x1 or y0 >= y1:
            continue
        box = np.s_[y0:y1, x0:x1]
        across = np.cross(ax, ay)
        facing = ray[box] @ across
        if np.abs(facing).max() < 1e-6:
            continue
        t = ((at - EYE) @ across) / np.where(np.abs(facing) < 1e-9, 1e-9, facing)
        spot = EYE + ray[box] * t[..., None] - at
        u, w = spot @ ax / (ax @ ax) + 0.5, spot @ ay / (ay @ ay) + 0.5
        inside = (u >= 0) & (u < 1) & (w >= 0) & (w < 1) & (t > 0)
        gap = depth[box] - t
        number = int(data[0] + 0.5)
        col, row = number % columns, number // columns
        tx = np.int32(np.clip(u, 0, 0.999) * size) + col * size
        ty = np.int32(np.clip(w, 0, 0.999) * size) + row * size
        texel = picture[np.clip(ty, 0, picture.shape[0] - 1), np.clip(tx, 0, picture.shape[1] - 1)] / 255.0
        heat = np.int32(texel[..., 0] * 15 + 0.5)
        ramp = np.where(texel[..., 1:2] > 0.5, table[int(data[2] + 0.5)][heat], table[int(data[1] + 0.5)][heat])
        colour = ramp * np.array(data[9:12]) * data[4] * (1 + (0.6 if flat else 1.1) * texel[..., :1] ** 4)
        alpha = texel[..., 3] * min(1, data[3]) * inside * (gap > 0 if flat else np.clip(gap / 14, 0, 1))
        if flat and data[6] < 1:
            turn = np.mod(np.arctan2(u - 0.5, -(w - 0.5)) / 6.2831853 + 1, 1)
            alpha = alpha * (turn <= data[6])
        alpha = alpha[..., None]
        image[box] = image[box] * (1 - alpha * min(1, data[5])) + colour * alpha
    over = np.clip(image - 0.95, 0, 3)
    for radius, share in ((2, 0.16), (8, 0.2)):
        small = Image.fromarray(np.uint8(np.clip(over / 3, 0, 1) * 255)).filter(ImageFilter.GaussianBlur(radius))
        image = image + np.asarray(small, np.float32) / 255 * 3 * share
    return np.uint8(np.clip(image, 0, 1) ** (1 / 2.2) * 255)


def main():
    cut = sys.argv.index("--")
    sources = [(name, *rest.rsplit("|", 1)) for name, rest in (a.split("=", 1) for a in sys.argv[1:cut])]
    out, *scenes = sys.argv[cut + 1:]
    with ThreadPoolExecutor(2) as pool:
        programs = list(pool.map(lambda s: build(s[0], s[1]), sources))
    plan = []
    for scene in scenes:
        name, _, moments = scene.partition("@")
        times = [float(t) for t in moments.split(",")] if moments else MOMENTS[""]
        for (label, _, sheets), program in zip(sources, programs):
            done = subprocess.run([str(program), name, *map(str, times)], capture_output=True, text=True)
            if done.returncode:
                raise SystemExit(f"{name}: {done.stderr}")
            frames, totals = read(done.stdout)
            plan.append((f"{label}  {name}  {totals[0]} sprites, {totals[1]} lights", frames, sheets))
            print(plan[-1][0])
    with ProcessPoolExecutor(6) as pool:
        pictures = iter(list(pool.map(draw, [(f, sheets) for _, frames, sheets in plan for f in frames], chunksize=2)))
    columns = max(len(frames) for _, frames, _ in plan)
    page = Image.new("RGB", (columns * (WIDE * 2 + 4), len(plan) * (HIGH * 2 + 4)))
    for row, (title, frames, _) in enumerate(plan):
        for column, frame in enumerate(frames):
            picture = Image.fromarray(next(pictures)).resize((WIDE * 2, HIGH * 2), Image.NEAREST)
            ImageDraw.Draw(picture).text((6, 4), (title + "   " if column == 0 else "") + f"{frame['at']:.2f} s", fill=(255, 255, 255))
            page.paste(picture, (column * (WIDE * 2 + 4), row * (HIGH * 2 + 4)))
    page.save(out)


if __name__ == "__main__":
    main()
