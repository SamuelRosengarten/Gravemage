"""The whole screen of the bag without the engine: a place, dark and soft, the figure of wardrobe_sheet.py and the window over it.

    python Tools/Blender/bag_mockup.py --figure figure.png --behind shot.png --out bag.png --worn HatEyes,RobeHide,RingFinger [--drag HatBucket]

The window repeats SRPGInventoryPanel.cpp, with the painter of Tools/UI/panel_mockup.py. --behind is any screenshot of the game.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/UI"))
sys.dont_write_bytecode = True

import mockup
import panel_mockup as ui

WIDTH, HEIGHT, LEFT, WORN_TOP, WORN_STEP, BAG_TOP, STATS_X, STATS_VALUE, STATS_RIGHT = 536, 392, 20, 61, 126, 141, 358, 466, 516
STATS = (("MaxHealth", "Health", 180, False), ("MaxMana", "Mana", 145, False), ("ManaRegen", "Regen", 6.5, False), ("SpellPower", "Power", 0.42, True), ("Armor", "Armor", 28, False),
         ("CritChance", "Crit", 0.18, True), ("CritDamage", "Crit dmg", 1.5, True), ("CooldownReduction", "Haste", 0.12, True), ("MoveSpeed", "Speed", 620, False), ("Luck", "Luck", 0.07, True))


def number(value, percent, signed=False):
    shown = round(value * (100 if percent else 1), 1)
    text = f"{int(shown)}" if shown == int(shown) else f"{shown}"
    return ("+" if signed and shown > 0 else "") + text + ("%" if percent else "")


def window(s, items, worn, hover, drag, place):
    ox, oy = s.w - WIDTH - 14, (s.h - HEIGHT) // 2
    s.window(ox, oy, WIDTH, HEIGHT, "Bag of Regrettable Things")
    s.text("1,540 gold", ox + STATS_RIGHT, oy + 20, "body", "accent", "right")
    s.text("Worn", ox + LEFT, oy + WORN_TOP - 16, "heading", "dim")
    weapon = dict(ui.WANDS[1])
    for i, kind in enumerate(("Hat", "Robe", "Ring", "Wand")):
        x, y = ox + LEFT + i * WORN_STEP, oy + WORN_TOP
        name = next((w for w in worn if w.startswith(kind)), None)
        rarity = weapon["rarity"] if kind == "Wand" else items[name]["Rarity"] if name else "Empty"
        s.slot(x, y, 50, rarity, target=bool(drag) and drag.startswith(kind))
        if kind == "Wand":
            s.wand(x, y, 50, weapon)
        elif name:
            s.item(x + 7, y + 7, name)
        else:
            s.ghost(x, y, 50, kind)
        text = weapon["name"] if kind == "Wand" else items[name]["DisplayName"] if name else "No " + kind.lower()
        lines = s.wrap(text, "small", 66)[:4]
        for k, line in enumerate(lines):
            s.text(line, x + 57, int(y + (50 - len(lines) * 11) / 2 + k * 11 + 2), "small", ui.RARITY.get(rarity, "off"), room=68)
    bag = [n for n in ("HatFelt", "HatBucket", "HatMushroom", "HatSkull", "HatEyes", "RobeApprentice", "RobeQuilt", "RobeBandage", "RobeHide", "RobeExecutioner", "RingCopper", "RingTooth", "RingWorm", "RingFinger", "RingHourglass",
                         "HealthPotionSmall", "HealthPotionMedium", "ManaPotionSmall") if n not in worn]
    s.text("Carried", ox + LEFT, oy + BAG_TOP - 16, "heading", "dim"), s.text(f"{len(bag)} of 40", ox + LEFT + 316, oy + BAG_TOP - 16, "body", "dim", "right")
    at = None
    for i in range(40):
        x, y, name = ox + LEFT + i % 8 * 40, oy + BAG_TOP + i // 8 * 40, bag[i] if i < len(bag) else None
        s.slot(x, y, 36, items[name]["Rarity"] if name else "Empty", hovered=name == hover and name is not None)
        if name == hover:
            at = (x + 24, y + 22)
        if name:
            if name == drag:
                s.sprite("loot_" + name, x + 2, y + 2, alpha=0.3)
            else:
                s.item(x, y, name)
            if "Potion" in name:
                s.count(x, y, 7)
    shown = items.get(drag or hover)
    other = shown and next((items[w] for w in worn if w.startswith(shown["Type"])), None)
    s.text("With it" if shown else "You", ox + STATS_X, oy + BAG_TOP - 16, "heading", "dim")
    for i, (key, label, value, percent) in enumerate(STATS):
        y = int(oy + BAG_TOP + 5 + i * 19.5)
        s.text(label, ox + STATS_X, y, "small", "dim"), s.text(number(value, percent), ox + STATS_VALUE, y, "value", align="right")
        change = (shown["Stats"].get(key, 0) - (other or {"Stats": {}})["Stats"].get(key, 0)) if shown else 0
        if change:
            tone = "good" if change > 0 else "bad"
            s.text(number(change, percent, True), ox + STATS_RIGHT - 11, y, "value", tone, "right"), s.sprite("up" if change > 0 else "down", ox + STATS_RIGHT - 8, y + 1, ui.TONES[tone])
    s.hints((("LMB", "Wear or drink"), ("Drag", "Onto yourself"), ("Shift + RMB", "Sell"), ("K", "Anvil"), ("I", "Close")), ox + LEFT, oy + 365)
    if drag:
        s.raise_()
        (mx, my), (hx, hy) = place, {"Hat": (46, 40), "Robe": (62, 81), "Ring": (19, 19)}[items[drag]["Type"]]
        left, top, right, bottom = mx - hx, my - hy, mx + hx, my + hy
        arm = min(max((right - left) // 5, 5), 14)
        for x in (left, right - arm):
            s.rect(x, top, arm, 1, ui.GOLD), s.rect(x, bottom - 1, arm, 1, ui.GOLD)
        for y in (top, bottom - arm):
            s.rect(left, y, 1, arm, ui.GOLD), s.rect(right - 1, y, 1, arm, ui.GOLD)
        s.text({"Hat": "Head", "Robe": "Body", "Ring": "Finger"}[items[drag]["Type"]], mx, bottom + 5, "small", "accent", "centre")
        s.item(mx - 18 + 12, my - 18 + 8, drag)
        ui.cursor(s, mx + 12, my + 8)
    elif at:
        row = items[hover]
        lines = [(row["DisplayName"], "heading", ui.RARITY[row["Rarity"]]), (f"{row['Rarity']} {row['Type'].lower()}", "small", "dim"), None, *[(t, "body", "dim") for t in s.wrap(row["Description"], "body", 192)], None]
        for key, label, _, percent in STATS:
            value, old = row["Stats"].get(key, 0), (other or {"Stats": {}})["Stats"].get(key, 0)
            if value:
                change = value - old
                lines.append((f"{number(value, percent, True)} {label}", "body", "normal", *((number(change, percent, True), "good" if change > 0 else "bad") if change else ())))
        lines += [None, (f"Compared with {other['DisplayName']}", "small", "dim")] if other else []
        ui.tip(s, *at, 212, row["Rarity"], [*lines, (f"Sells for {row['GoldValue']} gold", "small", "accent")])
        ui.cursor(s, *at)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--figure", required=True)
    parser.add_argument("--behind", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--worn", default="")
    parser.add_argument("--hover", default="")
    parser.add_argument("--drag", default="")
    parser.add_argument("--place", default="206,95", help="middle of the place that lights up, in pixels of the art")
    args = parser.parse_args()
    items = {r["Id"]: {"Stats": {}, **r} for r in json.loads((ROOT / "Content/Data/Items.json").read_text(encoding="utf-8"))}
    back = Image.open(args.behind).convert("RGB").resize((1920, 1080), Image.LANCZOS)
    # As close as the camera would be, as soft as its lens, and 1.9 stops darker
    back = back.crop((560, 250, 1360, 700)).resize((1920, 1080), Image.LANCZOS).filter(ImageFilter.GaussianBlur(20))
    pixels = np.asarray(back, np.float32) / 255
    y, x = np.mgrid[-1:1:1080j, -1:1:1920j]
    pixels = (pixels ** 2.2 * 0.27 * (1 - 0.55 * np.clip(x ** 2 * 0.5 + y ** 2 * 0.5, 0, 1))[..., None]) ** (1 / 2.2)
    figure = np.asarray(Image.open(args.figure).convert("RGBA"), np.float32) / 255
    pixels = pixels * (1 - figure[..., 3:]) + figure[..., :3] * figure[..., 3:]
    s = ui.Skin(ui.Atlas(), mockup.Hud(mockup.Atlas(), 960, 540))
    window(s, items, [w for w in args.worn.split(",") if w], args.hover, args.drag, tuple(int(v) for v in args.place.split(",")))
    s.raise_()
    layer = np.asarray(Image.fromarray(s.done).resize((s.w * 2, s.h * 2), Image.NEAREST), np.float32) / 255
    pixels = pixels * (1 - layer[..., 3:]) + layer[..., :3] * layer[..., 3:]
    Image.fromarray(np.uint8(np.clip(pixels, 0, 1) * 255 + 0.5)).save(args.out)
    for text, wide, room in s.wide:
        print(f"too wide: {text} ({wide} of {room})")


if __name__ == "__main__":
    main()
