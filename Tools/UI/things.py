"""Finishes the renders of Tools/Blender/icons_things.py: pictures of 256 pixels with a painted look, and the dark shapes of empty places.

    python Tools/UI/things.py [sheet.png]       all of Tools/Blender/out/things to Tools/UI/forged/things, and a sheet of them

make_ui.py and make_panels.py only read forged/things, so the renders are not needed again unless a model changes.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fine  # noqa: E402
import pixel as px  # noqa: E402
from forge import blur as soft  # noqa: E402

ROOT = Path(__file__).resolve().parent
RAW = ROOT.parent / "Blender" / "out" / "things"
FINISHED = ROOT / "forged" / "things"
SIZE = 256
# Models of a few plain colours, made to be twenty pixels tall. They get the dirt that the sculpted ones have in their textures.
PLAIN = ("Mat", "HealthPotion", "ManaPotion", "Gold", "HatMotherMaw", "HatPrismHalo", "RobeLastWinter", "RingCopper", "RingFinger", "RingHourglass", "RingRevenant", "RingTooth", "RingWorm")
SHINY = ("HealthPotion", "ManaPotion")
LONG = ("Staff", "Sword")


def finish(rgba, name):
    """Deeper shadows, strokes instead of smooth shading, and a thin dark line around it."""
    a = fine.resized(rgba, SIZE - 12, SIZE - 12).astype(float) / 255
    a = np.pad(a, ((6, 6), (6, 6), (0, 0)))
    rgb, alpha = a[..., :3], a[..., 3]
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(float)
    if name.startswith(PLAIN):
        dirt = px.noise(x, y, 31, 60, 4)
        stroke = px.noise(x * 0.9 + y * 0.4, (y - x * 0.4) * 2.2, 7, 26, 3)
        rim = np.clip(1 - soft(alpha, 9) * 1.15, 0, 1)
        shade = 0.80 + 0.42 * (stroke - 0.5) - 0.62 * np.clip(dirt - 0.5, 0, 1) - 0.45 * rim - 0.20 * y / SIZE
        shade = np.clip(shade, 0.12, 1.1) ** (0.8 if name.startswith(SHINY) else 1.0)
        rgb = np.clip(rgb, 0, 1) ** 1.32 * shade[..., None]
        grey = rgb.mean(-1, keepdims=True)
        rgb = grey + (rgb - grey) * 0.86 + 0.02 * np.array([1.0, 0.75, 0.9])
    # A little sharper, more so in the middle tones, as a brush would set its last strokes.
    blurred = np.dstack([soft(rgb[..., c] * alpha, 2) for c in range(3)]) / np.maximum(soft(alpha, 2), 0.05)[..., None]
    rgb = np.clip(rgb + 0.38 * (rgb - blurred), 0, 1)
    rgb = np.clip(rgb * 1.06 - 0.30 * rgb * (1 - rgb) ** 2, 0, 1)
    # Darker towards the lower right, where the key light does not reach.
    rgb = rgb * (1.04 - 0.20 * np.clip((x + y) / SIZE - 0.9, 0, 1))[..., None]
    if name.startswith(LONG):
        # They run out of the picture at the lower left
        alpha = alpha * np.clip(((x - 8) + (SIZE - 8 - y)) / 62, 0, 1) ** 1.2
    out = np.uint8(np.clip(np.dstack([rgb, alpha]), 0, 1) * 255 + 0.5)
    return fine.add_outline(out, (8, 5, 10), alpha=235, width=0.42)


def work(path):
    picture = finish(np.asarray(Image.open(path).convert("RGBA")), path.stem)
    Image.fromarray(picture, "RGBA").save(FINISHED / f"{path.stem}.webp", quality=92, method=6)
    return path.stem


def load(name):
    return np.asarray(Image.open(FINISHED / f"{name}.webp").convert("RGBA"))


def shadow(name, colour=(62, 56, 74)):
    """Only the shape, for a place that is still empty."""
    a = load(name)
    light = soft(a[..., :3].max(-1).astype(float), 3) / 255
    out = np.zeros_like(a)
    out[..., :3] = np.uint8(np.clip(np.array(colour) * (0.55 + 0.7 * light)[..., None], 0, 255))
    out[..., 3] = np.uint8(a[..., 3] * 0.8)
    return out


def names():
    return sorted(p.stem for p in FINISHED.glob("*.webp"))


def sheet(path, columns=12, size=150):
    found = names()
    out = Image.new("RGB", (columns * size, -(-len(found) // columns) * size), (30, 27, 38))
    for i, name in enumerate(found):
        part = Image.fromarray(fine.resized(load(name), size - 8, size - 8), "RGBA")
        out.paste(part, (i % columns * size + 4, i // columns * size + 4), part)
    out.save(path)


def main():
    FINISHED.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        done = list(pool.map(work, sorted(RAW.glob("*.png"))))
    items = {r["Id"] for r in json.loads((ROOT.parents[1] / "Content/Data/Items.json").read_text(encoding="utf-8"))}
    print(len(done), "pictures,", sum(p.stat().st_size for p in FINISHED.glob("*.webp")) // 1024, "KB. Without one:", sorted(items - set(names())) or "none")
    if len(sys.argv) > 1:
        sheet(sys.argv[1])


if __name__ == "__main__":
    main()
