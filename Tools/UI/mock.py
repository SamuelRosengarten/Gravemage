"""Shows the interface over pictures of the game, without the engine.

    python Tools/UI/mock.py <folder with Saved/Test> <out folder> [forge character map tree altarhud altarfire altarclass] [--height 2160 1080]

The screens of the altarpiece are in mock_altar.py. hud, bag and fire show what the game draws when the carved sheets are missing.

Draws with the packed sheets and fonts of Content/UI and repeats the layouts of SRPGHudOverlay.cpp with RPGHudPaint.cpp, SRPGInventoryPanel.cpp,
SRPGForgePanel.cpp and SRPGWatchfireScreen.cpp: change both together. The pictures still have the interface of their day; what of it would
be seen is covered from a place nearby.
"""

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hud_layout as at  # noqa: E402
import letters  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
UI = REPO / "Content" / "UI"
CREAM, MUTED, OFF, KEY, GOLD, RED, GREEN, WHITE = (255, 241, 208), (178, 164, 148), (116, 104, 104), (236, 210, 150), (255, 205, 92), (255, 92, 72), (150, 226, 96), (255, 255, 255)
DIM, TITLE, BLOOD = (166, 160, 164), (236, 212, 164), (240, 150, 136)
RARITY = {"Common": (214, 208, 198), "Uncommon": (128, 220, 122), "Rare": (128, 178, 255), "Epic": (208, 142, 255), "Legendary": (255, 176, 84)}
ITEMS = {r["Id"]: r for r in json.loads((REPO / "Content/Data/Items.json").read_text(encoding="utf-8-sig"))}
PARTS = {r["Id"]: r for f in ("Trophies", "Parts") for r in json.loads((REPO / f"Content/Data/{f}.json").read_text(encoding="utf-8-sig"))}


@lru_cache(None)
def sheet(name):
    picture = Image.open(UI / f"{name}.png").convert("RGBA")
    data = json.loads((UI / f"{name}.json").read_text())
    return picture, {r[0]: r[1:] for r in data["Sprites"]}, data.get("Detail", 1)


def tinted(picture, colour, alpha):
    if colour == WHITE and alpha >= 1:
        return picture
    a = np.asarray(picture).astype(np.float32) * np.array([*(c / 255 for c in colour), alpha], np.float32)
    return Image.fromarray(np.uint8(np.clip(a, 0, 255) + 0.5), "RGBA")


class Screen:
    def __init__(self, ground, k, zoom=1.0):
        self.c = ground if ground.mode == "RGBA" else ground.convert("RGBA")
        self.k = k * zoom
        self.w, self.h = self.c.width / self.k, self.c.height / self.k

    def put(self, picture, box, x, y, w, h, tint=WHITE, alpha=1.0):
        """A part of a sheet, scaled as the game does it with its smaller copies. The corners land on whole pixels of the screen."""
        x0, y0, x1, y1 = (round(v * self.k) for v in (x, y, x + w, y + h))
        if x1 <= x0 or y1 <= y0 or alpha <= 0.01:
            return
        part = picture.resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR, box=box)
        part = tinted(part, tint, alpha)
        left, top = max(0, -x0), max(0, -y0)
        if left < part.width and top < part.height and x0 < self.c.width and y0 < self.c.height:
            self.c.alpha_composite(part, (x0 + left, y0 + top), (left, top))

    def sprite(self, name, x, y, w=None, h=None, tint=WHITE, alpha=1.0, on="ui_atlas", mirror=False):
        picture, places, _ = sheet(on)
        px, py, pw, ph, uw, uh = places[name][:6]
        if mirror:
            picture = picture.crop((px, py, px + pw, py + ph)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            px = py = 0
        self.put(picture, (px, py, px + pw, py + ph), x, y, w or uw, h or uh, tint, alpha)

    def centred(self, name, x, y, **more):
        _, places, _ = sheet("ui_atlas")
        self.sprite(name, x - places[name][4] / 2, y - places[name][5] / 2, **more)

    def nine(self, name, x, y, w, h, b, on="panel_atlas", tint=WHITE, alpha=1.0):
        picture, places, _ = sheet(on)
        px, py, pw, ph, uw, uh = places[name][:6]
        d = pw / uw
        fx, fy = ((0, b), (b, uw - b), (uw - b, uw)), ((0, b), (b, uh - b), (uh - b, uh))
        tx, ty = ((0, b), (b, w - b), (w - b, w)), ((0, b), (b, h - b), (h - b, h))
        for (a0, a1), (c0, c1) in zip(fy, ty):
            for (b0, b1), (d0, d1) in zip(fx, tx):
                self.put(picture, (px + b0 * d, py + a0 * d, px + b1 * d, py + a1 * d), x + d0, y + c0, d1 - d0, c1 - c0, tint, alpha)

    def rect(self, x, y, w, h, colour, alpha=1.0):
        x0, y0, x1, y1 = (round(v * self.k) for v in (x, y, x + w, y + h))
        if x1 > x0 and y1 > y0:
            self.c.alpha_composite(Image.new("RGBA", (x1 - x0, y1 - y0), (*colour, round(alpha * 255))), (max(0, x0), max(0, y0)))

    def line(self, points, colour, width=1.0, alpha=1.0):
        layer = Image.new("RGBA", self.c.size)
        ImageDraw.Draw(layer).line([(round(x * self.k), round(y * self.k)) for x, y in points], fill=(*colour, round(alpha * 255)), width=max(1, round(width)))
        self.c.alpha_composite(layer)

    def text(self, text, x, y, cut="Text", colour=CREAM, align="left", alpha=1.0):
        letters.write(self.c, text, x, y, cut, colour, self.k, align, alpha)

    def measure(self, text, cut="Text"):
        return letters.measure(text, cut, self.k)

    def paragraph(self, text, x, y, width, cut="Text", colour=CREAM, align="left"):
        for line in letters.wrap(text, cut, width, self.k):
            self.text(line, x, y, cut, colour, align)
            y += letters.CUTS[cut][4]
        return y

    def part(self, name, x, y, x0=0.0, x1=1e4, y0=0.0, y1=1e4, tint=WHITE, alpha=1.0):
        """FRPGArtPainter::Forged."""
        picture, places, d = sheet("hud")
        px, py, w, h, left, top = places[name]
        a, b, c, e = max(0, x0 * d - left), min(w, x1 * d - left), max(0, y0 * d - top), min(h, y1 * d - top)
        if b > a and e > c:
            self.put(picture, (px + a, py + c, px + b, py + e), x + (left + a) / d, y + (top + c) / d, (b - a) / d, (e - c) / d, tint, alpha)

    def key(self, name, cx, y):
        if name.startswith("mouse"):
            self.centred(name, cx, y + 7)
            return 11
        w = max(15, int(np.ceil(self.measure(name, "Bold"))) + 9)
        self.nine("key_plate", cx - w / 2, y, w, 14, 5, "ui_atlas")
        self.text(name, cx, y + 3, "Bold", KEY, "centre")
        return w

    def smear(self, middle, y, width):
        half = width / 2
        self.part("smear", middle - half, y, x1=half)
        self.part("smear", middle + half - 400, y, x0=400 - half)

    # --- RPGPanelSkin.cpp ---------------------------------------------------------------------------------------------

    def window(self, x, y, w, h, title=None):
        self.nine("shadow", x - 12, y - 8, w + 24, h + 24, 24)
        self.nine("window", x, y, w, h, 24)
        if title:
            self.text(title, x + 20, y + 12, "Title", TITLE)
            self.rule(x + 20, y + 34, w - 40)

    def rule(self, x, y, w):
        self.sprite("rule", x, y - 1, w, 3, on="panel_atlas")

    def plate(self, x, y, w, h):
        self.nine("plate", x, y, w, h, 12)

    def slot(self, x, y, n=36, kind="Empty", hovered=False, marked=False, target=False):
        self.sprite({36: "cell_", 50: "slot_"}[n] + kind, x, y, n, n, on="panel_atlas")
        for wanted, name, out in ((marked, "selected", 4), (hovered, "hover", 4), (target, "target", 5 if n == 50 else 2)):
            if wanted:
                self.nine(name, x - out, y - out, n + 2 * out, n + 2 * out, 14, tint=CREAM if name == "target" else WHITE)

    def button(self, x, y, w, h, label, state="button"):
        self.nine(state, x, y, w, h, 10)
        self.text(label, x + w / 2, y + (h - 8) / 2, "Bold", OFF if state == "button_off" else CREAM, "centre")

    def item(self, x, y, name, size=36, alpha=1.0):
        inset = size * 0.055
        self.sprite("loot_" + name, x + inset, y + inset, size - 2 * inset, size - 2 * inset, alpha=alpha)

    def weapon(self, x, y, name, n=50, emblem=None, second=None):
        inset = 3.5 if n >= 50 else 1.5
        if second:
            self.sprite("wand_" + second, x + inset, y + inset, n - 2 * inset, n - 2 * inset, mirror=True)
        self.sprite("wand_" + name, x + inset, y + inset, n - 2 * inset, n - 2 * inset)
        if emblem:
            corner, size = (1, 16) if n >= 50 else (-1, 13)
            self.sprite(emblem, x + corner, y + corner, size, size)

    def tooltip(self, x, y, w, h, colour):
        self.nine("shadow", x - 12, y - 8, w + 24, h + 24, 24)
        self.nine("tooltip", x, y, w, h, 8)
        self.sprite("glint", x + 2, y - 2, w - 4, 6, on="panel_atlas", tint=colour)

    def piece(self, name, x, y, size, alpha=1.0, dark=1.0):
        inset = 5 if size >= 50 else 1
        self.sprite(name, x + inset, y + inset, size - 2 * inset, size - 2 * inset, on="panel_atlas", tint=tuple(round(255 * dark) for _ in range(3)), alpha=alpha)


# --- the heads-up display ---------------------------------------------------------------------------------------------

LOOKS = {"Mage": ("mana", (120, 186, 255)), "Warrior": ("fury", (255, 150, 54)), "Guardian": ("resolve", (238, 206, 128)), "Assassin": ("energy", (190, 240, 96))}


def player(s, x, y, hero="Mage", health=0.72, trail=0.84, pool=0.6, stamina=0.55, breath=0.72, xp=0.45, level=7, sips=((2, 3), (1, 2)), blood=1522, points=(180, 250)):
    """RPGHudPaint::DrawPlayer."""
    name, colour = LOOKS[hero]
    cx, cy = x + at.CREST[0], y + at.CREST[1]
    s.part("block_back", x, y)
    s.part("xp_fill_0", cx - 40, cy - 40, y0=40 + 36.8 * (1 - 2 * xp), y1=80)
    rx, ry, rw, rh = at.RESOURCE
    s.part(f"{name}_back", x + 74, y + 32)
    end = rw * pool
    if name == "mana":
        s.part("mana_fill_2", x + rx, y + ry - 2, x1=end), s.part("mana_front_2", x + rx + end - 5, y + ry), s.part("mana_glass", x + rx, y + ry)
    elif name == "fury":
        s.part("fury_ember_1", x + rx, y + ry - 2, x1=end), s.part("fury_hot_1", x + rx, y + ry - 2, x1=end, alpha=max(0, min(1, (pool - 0.3) / 0.6)))
        s.part("fury_front_1", x + rx + end, y + ry - 2, x1=min(16, rw - 14 - end)), s.part("fury_flame_1", x + rx, y + ry - 13, x1=end, alpha=max(0, min(1, (pool - 0.5) / 0.4)))
    elif name == "resolve":
        for i in range(6):
            p = min(1, max(0, pool * 6 - i))
            s.part(f"plate_{5 if p >= 0.995 else min(4, int(p * 5))}", x + rx + i * 21, y + ry)
    else:
        s.part("energy_fill_1", x + rx, y + ry - 2, x1=end), s.part("energy_front_1", x + rx + end - 8, y + ry - 2)
    hx, hy, hw, hh = at.HEALTH
    s.part("health_trail_1", x + hx, y + hy, x0=hw * health, x1=hw * trail)
    s.part("health_fill_3", x + hx, y + hy, x1=hw * health)
    s.part("health_front_3", x + hx + hw * health - 5, y + hy)
    sx, sy = at.STONE
    s.part("stone_dead", x + sx - 8, y + sy - 8), s.part(f"stone_{name}", x + sx - 8, y + sy - 8)
    s.part("block_glass", x, y), s.part(f"frame_{hero}", x, y)
    s.part("stone_glow", x + sx - 20, y + sy - 20, tint=colour, alpha=0.6), s.part(f"eyes_{hero}", x, y, alpha=0.9)
    s.part("price_mark", x + rx + rw * 0.25 - 4.5, y + ry - 3)
    bx, by, bw, _ = at.STAMINA
    s.part("stamina_back", x + bx, y + by), s.part("stamina_fill_0", x + bx, y + by, x0=bw * stamina, x1=bw * breath, tint=(255, 230, 140), alpha=0.8)
    s.part("stamina_fill_2", x + bx, y + by, x1=bw * stamina), s.part("stamina_frame", x + bx - 8, y + by - 4)
    for (fx, fy), (have, full), liquid in zip(at.FLASKS, sips, ("Health", {"mana": "Mana", "fury": "Fury", "resolve": "Resolve", "energy": "Energy"}[name])):
        fx, fy = x + fx, y + fy
        if have:
            s.part("flask_back", fx, fy), s.part(f"flask_{liquid}_1", fx, fy, y0=14 + 19 * (1 - have / full), y1=36), s.part("flask_front", fx, fy)
        else:
            s.part("flask_empty", fx, fy)
    s.part("blood_drop", x + at.DROP_AT[0], y + at.DROP_AT[1])
    now, full = str(points[0]), f"/ {points[1]}"
    a, b = s.measure(now, "Bold"), s.measure(full)
    left = x + hx + hw / 2 - (a + 5 + b) / 2
    s.text(now, left, y + hy + 5, "Bold", (255, 250, 236)), s.text(full, left + a + 5, y + hy + 5, "Text", (236, 196, 180))
    s.text(str(round(pool * 140)), x + rx + rw / 2, y + ry + 3, "Bold", (255, 250, 236), "centre")
    s.text(str(level), x + at.LEVEL[0] + 1, y + at.LEVEL[1] - 8, "Title", CREAM, "centre")
    s.text(f"{blood:,}", x + at.BLOOD_AT[0], y + at.BLOOD_AT[1], "Bold", (240, 190, 176))
    for (fx, fy), (have, _), key in zip(at.FLASKS, sips, "HG"):
        s.text(str(have), x + fx + at.SIPS[0], y + fy + at.SIPS[1], "Bold", CREAM if have else OFF, "centre"), s.key(key, x + fx + at.FLASK_KEY[0], y + fy + at.FLASK_KEY[1])
    s.key("mouse_right", x + at.STONE_KEY[0], y + at.STONE_KEY[1])


def strain(s, back, line, wide, middle, y, width, value):
    """RPGHudPaint DrawStrain."""
    half, whole = width / 2 + 2, wide + (0 if wide > 100 else 4)
    s.part(back, middle - half, y - 1, x1=half), s.part(back, middle + half - whole, y - 1, x0=whole - half, x1=whole)
    heat = max(0.0, min(1.0, (value - 0.6) / 0.4))
    colour = tuple(round(a + (b - a) * heat) for a, b in zip((226, 190, 122), (255, 118, 40)))
    reach = width / 2 * value
    s.part(line, middle - wide / 2, y, x0=wide / 2 - reach, x1=wide / 2 + reach, tint=colour)


def foe(s, middle, y, elite, health, trail, worn):
    name, wide = ("elite", 64) if elite else ("foe", 40)
    x = middle - wide / 2 - 7
    s.part(f"{name}_back", x + 7, y + 3), s.part(f"{name}_trail", x + 7, y + 3, x0=wide * health, x1=wide * trail), s.part(f"{name}_fill", x + 7, y + 3, x1=wide * health), s.part(f"{name}_frame", x, y)
    if worn:
        strain(s, "posture_back", "posture", 64, middle, y + (12 if elite else 11), wide, worn)


def boss(s, name, middle, y, length, health, trail, worn):
    left = middle - length / 2
    s.part("boss_back", left, y + 8, x1=length), s.part("boss_trail", left, y + 10, x0=length * health, x1=length * trail), s.part("boss_fill_1", left, y + 10, x1=length * health)
    s.part("boss_front_1", left + length * health - 5, y + 10), s.part("boss_glass", left, y + 10, x1=length), s.part("boss_rail", left - 44, y, x0=40, x1=48 + length)
    s.part("boss_left", left - 44, y), s.part("boss_right", left + length - 8, y), s.part("boss_crest", middle - 52, y - 23)
    strain(s, "boss_posture_back", "boss_posture", 288, middle, y + 28, length * 0.8, worn)
    s.smear(middle, y + 27, s.measure(name, "Bold") + 90)
    s.text(name, middle, y + 36, "Bold", CREAM, "centre")


def patch(picture, box, source, soft):
    """Covers a part of the old interface with what is next to it."""
    x0, y0, x1, y1 = box
    piece = picture.crop((source[0], source[1], source[0] + x1 - x0, source[1] + y1 - y0))
    mask = Image.new("L", piece.size)
    ImageDraw.Draw(mask).rectangle((0 if x0 <= 0 else soft, 0 if y0 <= 0 else soft, piece.width - soft, piece.height - soft), fill=255)
    picture.paste(piece, (x0, y0), mask.filter(ImageFilter.GaussianBlur(soft / 2)))


def hide(picture, *boxes):
    """Nothing of the old interface may shine through the new one. Places in units of a picture of 4K."""
    k = picture.width / 960
    for x, y, w, h in boxes:
        box = tuple(round(v * k) for v in (x, y, x + w, y + h))
        small = picture.crop(box).resize((6, 5), Image.Resampling.BOX).filter(ImageFilter.GaussianBlur(1))
        picture.paste(small.resize((box[2] - box[0], box[3] - box[1]), Image.Resampling.BICUBIC), box[:2])


def feed(s, name, label, rarity, y):
    w = s.measure(label)
    right = s.w - 6
    s.part("strap", right - 220, y, x0=max(0, 220 - max(150, w + 46)), x1=220), s.part("strap_stone", right - 10.4, y + 6, tint=RARITY[rarity])
    s.text(label, right - 18, y + 6, "Text", RARITY[rarity], "right")
    s.sprite(name, right - 38 - w, y + 2, 16, 16)


def hud(shots, height, hero="Mage"):
    ground = Image.open(shots / "fourk/2-fight.png").convert("RGB")
    patch(ground, (0, 0, 1260, 480), (1290, 40), 60)
    ground = ground.resize((height * 16 // 9, height), Image.Resampling.LANCZOS)
    k = height / 540
    s = Screen(ground, k)
    for x, y, elite, health, trail, worn in ((487, 212, False, 0.55, 0.7, 0.35), (404, 262, False, 0.9, 0.9, 0.0), (572, 272, True, 0.42, 0.55, 0.88), (556, 226, False, 0.3, 0.45, 0.6)):
        foe(s, x, y, elite, health, trail, worn)
    for text, x, y, colour in (("48", 508, 196, CREAM), ("-31", 462, 254, RED)):
        s.text(text, x, y, "Bold", colour, "centre")
    s.part("splat", 592 - 30, 252 - 23), s.text("126", 592, 236, "Title", GOLD, "centre"), s.text("CRIT", 592 + s.measure("126", "Title") / 2 + 5, 244, "Text", RED)
    player(Screen(s.c, k, 0.8), 6, 6, hero)
    boss(s, "Malgrave, the Red Revenant", s.w / 2, 26, 288, 0.64, 0.72, 0.55)
    feed(s, "loot_RobeHide", "Somebody's Hide", "Rare", s.h - 30), feed(s, "loot_RingTooth", "Ring of a Loose Tooth", "Uncommon", s.h - 52)
    text = "Roll through the blow"
    w = 24 + s.measure(text, "Bold")
    s.smear(s.w / 2, s.h - 40, w + 110), s.key("Space", s.w / 2 - w / 2 - 4, s.h - 34), s.text(text, s.w / 2 + w / 2, s.h - 31, "Bold", CREAM, "right")
    return s.c


# --- the bag ------------------------------------------------------------------------------------------------------------

def bag(shots, height):
    ground = Image.open(shots / "bag/17-warrior.png").convert("RGB")
    hide(ground, (411, 75, 535, 390))
    ground = ground.resize((height * 16 // 9, height), Image.Resampling.LANCZOS)
    k = height / 540
    s = Screen(ground, k)
    x0, y0 = s.w - 536 - 14, (s.h - 392) / 2
    s.window(x0, y0, 536, 392, "Bag of Regrettable Things")
    s.text("1,522 gold", x0 + 516, y0 + 20, "Text", GOLD, "right")
    s.text("Worn", x0 + 20, y0 + 45, "Bold", DIM)
    worn = (("HatSkull", "Rare"), ("RobeQuilt", "Uncommon"), (None, "Empty"), ("SwordHeadstone", "Common"))
    for i, (name, kind) in enumerate(worn):
        x, y = x0 + 20 + i * 126, y0 + 61
        s.slot(x, y, 50, kind, hovered=i == 1)
        if i == 3:
            s.weapon(x, y, name, 50, "generic_Physical_Slam")
        elif name:
            s.item(x, y, name, 50)
        else:
            s.sprite("ghost_Ring", x + 8, y + 8, 34, 34, on="panel_atlas")
        lines = letters.wrap(ITEMS[name]["DisplayName"] if name else "No ring", "Small", 66, k)
        for j, line in enumerate(lines[:4]):
            s.text(line, x + 57, y + (50 - len(lines) * 11) / 2 + j * 11 + 2, "Small", RARITY[kind] if name else OFF)
    s.text("Carried", x0 + 20, y0 + 125, "Bold", DIM), s.text("17 of 40", x0 + 336, y0 + 125, "Text", DIM, "right")
    carried = ["SwordVerdict", "HatEyes", "RobeApprentice", "HatMushroom", "RingHourglass", "RobeExecutioner", "SwordHeadsman", "HealthPotionMedium", "MatBeatingHeart", "RingFinger", "RobeHide", "SwordToll",
               "HatBucket", "MatBottledLastWords", "HatPrismHalo", "RobeBandage", "MatKnuckleBones"]
    for i in range(40):
        x, y = x0 + 20 + i % 8 * 40, y0 + 141 + i // 8 * 40
        row = ITEMS[carried[i]] if i < len(carried) else None
        s.slot(x, y, 36, row["Rarity"] if row else "Empty")
        if row and row["Type"] == "Staff":
            s.weapon(x, y, carried[i], 36, ("spell_ArcaneBolt", "generic_Fire_Slam", "generic_Void_Whirl")[i % 3])
        elif row:
            s.item(x, y, carried[i])
            if row["Type"] in ("Material", "Potion"):
                s.text(str(2 + i % 5), x + 33, y + 25, "Bold", CREAM, "right")
    s.text("Without it", x0 + 358, y0 + 125, "Bold", DIM)
    stats = (("Health", "165", "-25"), ("Fury", "110", ""), ("Regen", "8", ""), ("Power", "100%", ""), ("Armor", "27", "-6"), ("Crit", "9%", ""), ("Crit dmg", "175%", ""), ("Haste", "0%", ""), ("Speed", "550", ""), ("Luck", "0%", ""))
    for i, (name, value, change) in enumerate(stats):
        y = y0 + 146 + i * 19.5
        s.text(name, x0 + 358, y, "Small", DIM), s.text(value, x0 + 466, y, "Bold", CREAM, "right")
        if change:
            s.text(change, x0 + 505, y, "Bold", (255, 112, 92), "right"), s.sprite("down", x0 + 508, y + 1, on="panel_atlas", tint=(255, 112, 92))
    x = x0 + 20
    for key, what in (("mouse_left", "Wear or drink"), ("Drag", "Onto yourself"), ("Shift + RMB", "Sell"), ("K", "Forge"), ("I", "Close")):
        if key.startswith("mouse") or len(key) == 1:
            w = 11 if key.startswith("mouse") else 15
            s.key(key, x + w / 2, y0 + 365)
        else:
            w = s.measure(key, "Small")
            s.text(key, x, y0 + 368.5, "Small")
        x += w + 5
        s.text(what, x, y0 + 368.5, "Small", DIM)
        x += s.measure(what, "Small") + 16
    row = ITEMS["RobeQuilt"]
    lines = [(row["DisplayName"], "Bold", RARITY["Uncommon"], 0), ("Uncommon robe", "Small", DIM, 0)]
    lines += [(t, "Text", DIM, 5 * (i == 0)) for i, t in enumerate(letters.wrap(row["Description"], "Text", 192, k))]
    lines += [("+25 Health", "Text", CREAM, 5), ("+6 Armor", "Text", CREAM, 0), ("Sells for 30 gold", "Small", GOLD, 5)]
    step = {"Bold": 14, "Text": 13, "Small": 11}
    h = 19 + sum(step[c] + g for _, c, _, g in lines)
    tx, ty = 212, 249
    s.tooltip(tx, ty, 212, max(h, 122), RARITY["Uncommon"])
    y = ty + 11
    for text, cut, colour, gap in lines:
        y += gap
        s.text(text, tx + 10, y, cut, colour)
        y += step[cut]
    return s.c


# --- the forge ----------------------------------------------------------------------------------------------------------

def forge(shots, height):
    ground = Image.open(shots / "fourk/4-forge.png").convert("RGB")
    hide(ground, (720, 14, 226, 442), (14, 440, 692, 86), (0, 4, 190, 40), (288, 52, 290, 16), (134, 410, 52, 14), (246, 410, 50, 14), (562, 410, 50, 14))
    ground = ground.resize((height * 16 // 9, height), Image.Resampling.LANCZOS)
    k = height / 540
    s = Screen(ground, k)
    words = (720, 14, 226, 442)
    tray = (14, 440, 692, 86)
    s.text("The Forge", 14, 14, "Title"), s.text("K closes", 26 + s.measure("The Forge", "Title"), 20, "Small", OFF)
    sockets = {"Head": (562, 356, 587, 312), "Grip": (134, 356, 160, 226), "Heart": (245, 356, 270, 220), "First blow": (295, 70, 320, 222), "Second blow": (393, 70, 417, 205), "Third blow": (492, 70, 516, 200)}
    worn = {"Head": None, "Grip": ("grip_Rope", "Uncommon"), "Heart": ("heart_Rime", "Uncommon"), "First blow": ("piece_Cap", "Uncommon"), "Second blow": ("piece_Door", "Uncommon"), "Third blow": ("piece_Clapper", "Legendary")}
    for name, (x, y, px, py) in sockets.items():
        chosen, blow = name == "Heart", "blow" in name
        start = y + 52 if blow else y - 2
        colour, alpha = (GOLD, 1) if chosen else ((172, 148, 114), 0.75)
        s.line([(x + 25, start), (x + 25, py)], colour, 1.5 if chosen else 1, alpha)
        s.rect(x + 23.5, py - 1.5, 3, 3, colour)
    for name, (x, y, _, _) in sockets.items():
        chosen, blow = name == "Heart", "blow" in name
        part = worn[name]
        s.slot(x, y, 50, part[1] if part else "Common", marked=chosen)
        s.piece(part[0], x, y, 50) if part else s.weapon(x, y, "SwordHeadstone")
        s.text(name, x + 25, y - 14 if blow else y + 56, "Small", GOLD if chosen else DIM, "centre")
    # The words
    x, y, w, h = words
    s.plate(*words)
    s.text("Somebody's Headstone", x + 10, y + 11, "Bold", RARITY["Common"]), s.text("Here Lies Everyone", x + 10, y + 25, "Small", DIM), s.rule(x + 10, y + 40, w - 20)
    row, ly = int((y + h - 6 - (y + 46) - 30) / 5), y + 46
    told = {r["Name"]: r["Text"] for r in PARTS.values()}
    for name, picture in (("Rope grip", "grip_Rope"), ("Rime heart", "heart_Rime"), ("Cap", "piece_Cap"), ("Door", "piece_Door"), ("Clapper", "piece_Clapper")):
        if name == "Rime heart":
            s.rect(x + 4, ly - 2, w - 8, row, (158, 122, 70), 0.28)
        s.piece(picture, x + 8, ly, 34), s.text(name, x + 48, ly + 3, "Bold", GOLD)
        for i, line in enumerate(letters.wrap(told.get(name, "Blows reach further."), "Small", w - 58, k)):
            s.text(line, x + 48, ly + 17 + i * 11, "Small")
        ly += row
        if name in ("Cap", "Door"):
            s.rect(x + 24, ly - 6, 1, 24, (255, 138, 52)), s.rect(x + 44, ly + 1, w - 54, 11, (112, 62, 20), 0.8), s.text("SOMETHING STIRS. TRY IT", x + 48, ly + 3, "Small", (255, 150, 70))
            ly += 15
    # The tray
    x, y, w, h = tray
    s.plate(*tray)
    s.text("Rime heart", x + 8, y + 10, "Bold", GOLD), s.text(told.get("Rime heart", ""), x + 18 + s.measure("Rime heart", "Bold"), y + 10)
    s.slot(x + 8, y + 28, 50)
    s.line([(x + 23, y + 43), (x + 43, y + 63)], DIM, 2), s.line([(x + 43, y + 43), (x + 23, y + 63)], DIM, 2)
    for i, name in enumerate(("Ember", "Rime", "Spark", "Hollow", "Sap", "Moon", "Blood")):
        cx = x + 8 + (i + 1) * 56
        known = i != 5
        s.slot(cx, y + 28, 50, "Uncommon" if known else "Empty", marked=name == "Rime", hovered=name == "Spark")
        s.piece(f"heart_{name}", cx, y + 28, 50, *((1, 1) if known else (0.31, 0.16)))
    x, y = words[0], words[1] + words[3] + 7
    s.button(x, y, 226, 28, "Try it   [T]"), s.button(x, y + 35, 110, 28, "Merge", "button_hover"), s.button(x + 116, y + 35, 110, 28, "Book")
    return s.c


# --- the watchfire ------------------------------------------------------------------------------------------------------

def fire(shots, height, chosen="Grow stronger"):
    """SRPGWatchfireScreen::OnPaint."""
    ground = Image.open(shots / "fourk/3-siege.png").convert("RGB")
    patch(ground, (0, 0, 1260, 480), (1290, 1200), 60)
    ground = ground.resize((height * 16 // 9, height), Image.Resampling.LANCZOS)
    s = Screen(ground, height / 540)
    s.rect(0, 0, s.w, s.h, (8, 5, 12), 0.5)
    rng = np.random.default_rng(7)
    for i in range(26):
        size = 6 if i % 4 == 0 else 3.5
        s.sprite("halo", rng.random() * s.w, rng.random() * s.h, size, size, tint=(255, 96, 150) if i % 3 == 0 else (255, 150, 60), alpha=rng.random())
    w, h = 560, 340
    x, y = (s.w - w) / 2, (s.h - h) / 2 + 14
    middle = x + w / 2
    s.part("moment_glow", middle - 160, y - 92, tint=(255, 160, 80), alpha=0.34)
    s.nine("panel", x, y, w, h, 24, "ui_atlas")
    s.part("lock_glow", middle - 45, y - 62, tint=(255, 168, 89), alpha=0.6)
    s.part("flame_2", middle - 22, y - 38), s.part("brazier", middle - 22, y - 38)
    s.text("The Besiegers' Fire", middle, y + 28, "Title", TITLE, "centre")
    s.part("flourish", middle - 120, y + 46)
    for i, (name, sign) in enumerate((("Grow stronger", "level"), ("Upgrades", "tree"), ("Art", ""), ("Rest", "rest"), ("Travel", "travel"))):
        rx, ry = x + 28, y + 74 + i * 42
        can = name != "Travel"
        s.nine("button_hover" if name == chosen else "button" if can else "button_off", rx, ry, 228, 38, 10, "ui_atlas")
        if sign:
            s.sprite(f"sign_{sign}", rx + 9, ry + 3, tint=WHITE if can else (115, 107, 117))
        s.text(name, rx + 50, ry + 11, "Title", WHITE if name == chosen else CREAM if can else OFF)
        if sign in ("level", "tree"):
            s.text("276" if sign == "level" else "1 point", rx + 216, ry + 15, "Bold", BLOOD if sign == "level" else GOLD, "right")
    dx, dy, dw, dh = x + 286, y + 74, 246, 204
    centre = dx + dw / 2
    if chosen == "Grow stronger":
        s.text("7", centre - 34, dy + 4, "Title", CREAM, "centre"), s.centred("arrow", centre, dy + 12), s.text("8", centre + 34, dy + 4, "Title", GOLD, "centre")
        for i, (name, now, more) in enumerate((("Health", "250", "+10"), ("Mana", "136", "+6"), ("Spell power", "118%", "+3%"), ("Critical chance", "6.8%", "+0.3%"), ("Armor", "14", "+1"))):
            gy = dy + 38 + i * 18
            s.text(name, dx + 16, gy, "Text", MUTED), s.text(now, dx + dw - 62, gy, "Bold", CREAM, "right"), s.text(more, dx + dw - 16, gy, "Bold", GREEN, "right")
        s.paragraph("And one point for the upgrades.", centre, dy + 136, dw - 24, align="centre")
        s.text("The fire drinks", dx + 16, dy + dh - 18, "Text", MUTED), s.part("blood_drop", dx + dw - 32, dy + dh - 25), s.text("276", dx + dw - 38, dy + dh - 18, "Bold", BLOOD, "right")
    else:
        for i in range(3):
            s.part("blood_drop", centre - 28.5 + i * 19 + 1.5, dy + 34, tint=WHITE if i < 1 else (26, 20, 28), alpha=1 if i < 1 else 0.9)
        below = s.paragraph("Stand still by the flames. Your wounds close and both flasks are filled.", centre, dy + 74, dw - 24, align="centre")
        s.paragraph("Everything you killed gets up again.", centre, below + 10, dw - 24, colour=RED, align="centre")
    s.part("blood_drop", x + 32, y + 298), s.text("1,522", x + 56, y + 305, "Bold", BLOOD)
    s.nine("button", x + w - 132, y + 296, 104, 26, 10, "ui_atlas"), s.text("Leave", x + w - 80, y + 305, "Bold", KEY, "centre")
    return s.c




def rest(shots, height):
    return fire(shots, height, "Rest")


SCREENS = {"hud": hud, "bag": bag, "forge": forge, "fire": fire}
MORE = {"rest": rest}


def work(job):
    import mock_altar
    import mock_work
    name, shots, out, height = job
    picture = {**SCREENS, **MORE, **mock_altar.SCREENS, **mock_work.SCREENS}[name](shots, height).convert("RGB")
    path = out / f"{name}_{height}.png"
    picture.save(path)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("shots", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("names", nargs="*", default=list(SCREENS))
    parser.add_argument("--height", nargs="*", type=int, default=[2160, 1080])
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        for path in pool.map(work, [(n, args.shots, args.out, h) for n in args.names for h in args.height]):
            print(path)


if __name__ == "__main__":
    main()
