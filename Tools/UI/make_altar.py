"""Cuts the carvings of altar.py into the sheets of the game: Content/UI/altar_0.png, altar_1.png, ... and altar.json.

    python Tools/UI/make_altar.py

Four pixels for each unit, sheets of 2048 at most. FRPGAltarArt loads them. Scenes that are not forged yet are left out.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import altar  # noqa: E402
import altar_paint  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "Content" / "UI"
DETAIL, SIDE, GAP = 4, 2048, 6


def cuts():
    """Name of the sprite, scene, and the part of it in units: x, y, width, height."""
    w, h = altar.W, altar.H
    lit = altar.TABS
    out = [("lintel_left", "frame", 0, 0, 236, 60), ("lintel_tabs", "frame", 236, 0, 488, 60), ("lintel_right", "frame", 724, 0, 236, 60),
           ("wing_left", "frame", 0, 60, 44, 480), ("wing_right", "frame", w - 44, 60, 44, 480), ("foot_left", "frame", 44, 506, 436, 34), ("foot_right", "frame", 480, 506, 436, 34)]
    for i, name in enumerate(lit):
        out.append((f"tab_{name}", "lit", altar.tab_middle(i) - 51, 0, 102, 60))
    aw, ah = altar.ARCH
    out += [("arch_top", "arch", 0, 0, aw, 222), ("arch_left", "arch", 0, 222, 34, ah - 222), ("arch_right", "arch", aw - 34, 222, 34, ah - 222)]
    pitch = altar.SLOT + altar.ROOM
    for i, name in enumerate(altar.RARITIES):
        out += [(f"slot_{name}", "slots", i * pitch, 0, pitch, pitch), (f"cell_{name}", "slots", i * pitch, pitch, altar.CELL + altar.ROOM, altar.CELL + altar.ROOM)]
    bw, bh = altar.BUTTON
    out += [(name, "buttons", 0, i * (bh + 12), bw + 12, bh + 12) for i, name in enumerate(altar.BUTTONS)]
    out += [("page", "page", 0, 0, 160, 160), ("card", "card", 0, 0, 120, 120), ("divider", "signs", 4, 62, 200, 20), ("claws_gold", "signs", 0, 96, 48, 48), ("claws", "signs", 48, 96, 48, 48)]
    out += [(f"sign_{name}", "signs", i * 48, 0, 48, 48) for i, name in enumerate(altar.TABS)]
    for scene, parts in altar.PARTS.items():
        out += [(name, scene, *box) for name, box in parts.items()]
    return out


def pack(parts):
    """Shelves on as many sheets as are needed, tallest first."""
    sheets, places = [], {}
    shelves = []   # sheet, y, height, x
    for name in sorted(parts, key=lambda n: (-parts[n].shape[0], -parts[n].shape[1], n)):
        h, w = parts[name].shape[:2]
        for shelf in shelves:
            if shelf[2] >= h and shelf[3] + w <= SIDE:
                break
        else:
            need = h + GAP
            at = next((i for i, used in enumerate(sheets) if used + h <= SIDE), None)
            if at is None:
                sheets.append(0)
                at = len(sheets) - 1
            shelf = [at, sheets[at], h, 0]
            sheets[at] += need + -need % 4
            shelves.append(shelf)
        places[name] = (shelf[0], shelf[3], shelf[1], w, h)
        shelf[3] += w + GAP + -(w + GAP) % 4
    out = [np.zeros((min(SIDE, used + -used % 16), SIDE, 4), np.uint8) for used in sheets]
    for name, (at, x, y, w, h) in places.items():
        out[at][y:y + h, x:x + w] = parts[name]
    return out, places


def main():
    scenes, parts = {}, {}
    for name, scene, x, y, w, h in cuts():
        path = altar.FORGED / f"{scene}.webp"
        if not path.exists():
            continue
        if scene not in scenes:
            scenes[scene] = np.asarray(Image.open(path).convert("RGBA"))
        k = DETAIL
        parts[name] = scenes[scene][round(y * k):round((y + h) * k), round(x * k):round((x + w) * k)]
    if "page" in parts:   # calm and dark where words stand, whatever the light did
        page = parts["page"].astype(np.float32)
        b = 12 * DETAIL
        page[b:-b, b:-b, :3] *= np.array((0.58, 0.52, 0.54), np.float32)
        parts["page"] = np.uint8(page)
    parts.update(altar_paint.sprites())
    # Small signs that the older sheet has
    old, rows = Image.open(OUT / "panel_atlas.png").convert("RGBA"), json.loads((OUT / "panel_atlas.json").read_text())["Sprites"]
    for name, x, y, w, h, uw, uh, *_ in rows:
        if name in ("up", "down", "check", "plus") or name.startswith("ghost_"):
            parts[name] = np.asarray(old.crop((x, y, x + w, y + h)).resize((uw * DETAIL, uh * DETAIL), Image.Resampling.LANCZOS))
    # One for each value of ERPGStat and a star: RPGTreeArt.h counts them
    atlas = Image.open(OUT / "tree_atlas_x4.png").convert("RGBA")
    for i in range((atlas.height // 160 - 5) * 8):
        x, y = i % 8 * 160 + 56, (5 + i // 8) * 160 + 56
        icon = np.asarray(atlas.crop((x, y, x + 48, y + 48)))
        if icon[..., 3].any():
            parts[f"stat_{i}"] = icon
    emblems = Image.open(OUT / "class_emblems_x4.png").convert("RGBA")
    for i, row in enumerate(json.loads((OUT.parent / "Data" / "Classes.json").read_text(encoding="utf-8-sig"))):
        n = emblems.height
        if (i + 1) * n <= emblems.width:
            parts[f"emblem_{row['Id']}"] = np.asarray(emblems.crop((i * n, 0, (i + 1) * n, n)).resize((46 * DETAIL, 46 * DETAIL), Image.Resampling.LANCZOS))
    for face in sorted(altar.FORGED.glob("face_*.webp")):
        picture = np.asarray(Image.open(face).convert("RGBA").resize((40 * DETAIL, 40 * DETAIL), Image.Resampling.LANCZOS))
        x, y = np.meshgrid(*[np.linspace(-1, 1, 40 * DETAIL)] * 2)
        round_ = np.clip((0.99 - np.hypot(x, y)) * 40, 0, 1)
        if face.stem[5:] in ("Mage", "Warrior", "Guardian", "Assassin", "Summoner", "Reaper", "Ranger", "Alchemist"):   # the choice of a class shows them large
            parts["saint_" + face.stem[5:]] = np.asarray(Image.open(face).convert("RGBA"))
        parts[face.stem] = np.dstack([picture[..., :3], np.uint8(picture[..., 3] * round_)])
    sheets, places = pack(parts)
    for old in OUT.glob("altar_[0-9].png"):
        old.unlink()
    for i, sheet in enumerate(sheets):
        Image.fromarray(sheet, "RGBA").save(OUT / f"altar_{i}.png", optimize=True)
    rows = [[name, *places[name]] for name in sorted(places)]
    text = json.dumps({"Detail": DETAIL, "Sheets": len(sheets), "Sprites": rows}, separators=(",", ":")).replace("],[", "],\n[")
    (OUT / "altar.json").write_text(text + "\n", encoding="ascii", newline="\n")
    boards = altar.FORGED / "boards.webp"
    if boards.exists():
        wood = np.asarray(Image.open(boards).convert("RGB")).astype(np.float32) * np.array((0.60, 0.54, 0.56), np.float32)
        Image.fromarray(np.uint8(wood)).save(OUT / "altar_boards.jpg", quality=92)
    import altar_tree
    tree, full = altar.FORGED / "tree.webp", altar.FORGED / "blood.webp"
    if tree.exists() and full.exists():
        w, h = (n * 3 for n in altar_tree.FIELD)
        # Three pixels for each unit, so that it stays under 2K in height; in two halves it would be four
        dry = np.asarray(Image.open(tree).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)).astype(np.float32)
        # The boards as dark as everywhere, the bones as they are
        bone = np.clip((dry.max(-1, keepdims=True) - 62) / 50, 0, 1)
        dry *= bone + (1 - bone) * np.array((0.60, 0.54, 0.56), np.float32)
        Image.fromarray(np.uint8(dry)).save(OUT / "altar_tree.jpg", quality=90)
        rgb = np.asarray(Image.open(full).convert("RGB").resize((w // 2, h // 2), Image.Resampling.LANCZOS))
        # Blood, not pink: its light and dark keep, its colour is ours
        light = rgb.astype(np.float32).mean(-1, keepdims=True) / 255
        rgb = np.uint8(np.clip(np.array((120, 6, 10), np.float32) + (light - 0.25) * np.array((330, 90, 70), np.float32), 0, 255))
        bed = altar_tree.bed(rgb.shape[1], rgb.shape[0])
        Image.fromarray(np.dstack([rgb, np.uint8(bed * 255)])).save(OUT / "altar_sap.png", optimize=True)
        (OUT / "altar_tree.json").write_text(altar_tree.tell() + "\n", encoding="ascii", newline="\n")
    size = sum(p.stat().st_size for p in OUT.glob("altar*")) / 1e6
    print(f"{len(rows)} sprites on {len(sheets)} sheets, {size:.1f} MB")


if __name__ == "__main__":
    main()
