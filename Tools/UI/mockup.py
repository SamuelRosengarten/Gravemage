"""Shows the screens of the interface without the engine, from the packed atlas and with the layout of the C++.

The bars and the toolbar in these pictures are the ones of before the forged HUD: hud_mockup.py shows those of today.

    python Tools/UI/mockup.py

Writes to Tools/UI/preview: a fight at 1920x1080, 1600x900 and 2560x1440, the messages, the death screen, and the sheet.
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image

import font
import icons
import pixel as px
import player
import wands

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
CREAM, GOLD, RED, GREEN, BLUE, FROST = (255, 241, 208), (255, 205, 92), (255, 92, 72), (150, 226, 96), (120, 186, 255), (168, 232, 240)


TINTS = {"Common": (196, 188, 172), "Uncommon": (112, 214, 112), "Rare": (110, 164, 255), "Epic": (198, 118, 250), "Legendary": (255, 160, 62)}
ELEMENT = {"Arcane": (206, 126, 246), "Fire": (255, 150, 58), "Frost": (140, 226, 236), "Lightning": (128, 185, 255), "Nature": (176, 220, 84), "Void": (238, 104, 172),
           "Physical": (255, 98, 76)}


class Atlas:
    def __init__(self):
        self.pixels = np.asarray(Image.open(REPO / "Content/UI/ui_atlas.png").convert("RGBA"))
        self.data = json.loads((REPO / "Content/UI/ui_atlas.json").read_text())
        self.places = {r[0]: r[1:5] for r in self.data["Sprites"]}
        self.offsets = {r[0]: r[5:7] for r in self.data["Sprites"] if len(r) > 5}
        self.fonts = {}
        for cut, table in self.data["Fonts"].items():
            self.fonts[cut] = {chr(c): (self.cut(x, y, w, h) if w else None, a) for c, x, y, w, h, a in table["Glyphs"]}

    def cut(self, x, y, w, h):
        return self.pixels[y:y + h, x:x + w]

    def __getitem__(self, name):
        return self.cut(*self.places[name])


class Hud:
    def __init__(self, atlas, width, height):
        self.a = atlas
        self.scale = max(1, min(max(int(height / 500 + 0.5), 2 if height >= 720 else 1), max(1, width // 640)))
        self.w, self.h = width // self.scale, height // self.scale
        self.size = (width, height)
        self.c = px.blank(self.w, self.h)

    def sprite(self, name, x, y, alpha=1.0, w=None, h=None):
        s = self.a[name]
        if w or h:
            w, h = w or s.shape[1], h or s.shape[0]
            s = s[np.arange(h) * s.shape[0] // h][:, np.arange(w) * s.shape[1] // w]
        px.paste(self.c, px.tint(s, (255, 255, 255), alpha), int(x), int(y))

    def text(self, text, x, y, cut="Bold", colour=CREAM, align="left", alpha=1.0):
        font.write(self.c, self.a.fonts, cut, text, int(x), int(y), colour, align, alpha)

    def rect(self, x, y, w, h, rgba):
        px.paste(self.c, np.full((h, w, 4), rgba, np.uint8), x, y)

    def player(self, state=None):
        """SRPGHudOverlay::DrawPlayer."""
        s = dict(hp=460, most=460, mp=284, mana=284, level=7, xp=0.62, trail=0.0, gain=0.0, shield=0, cost=0, flash=None, glow=None, pulse=0.0, gold="1,540") | (state or {})
        x, y = 8, 8
        hx, hy, hw, hh = player.HEALTH
        mx, my, mw, mh = player.MANA
        vx, vy, vw, vh = player.XP

        def strip(name, cell, start, end, alpha=1.0):
            a, b = round(cell[2] * start), round(cell[2] * end)
            if b > a:
                self.sprite("player_" + name, x + cell[0] + a, y + cell[1], alpha, b - a)
            return b

        def edge(cell, n):
            if 1 < n < cell[2]:
                self.rect(x + cell[0] + n - 1, y + cell[1], 1, cell[3], (255, 236, 214, 170))

        if s["glow"]:
            px.paste(self.c, px.tint(self.a["player_glow"], s["glow"], 1.0), x - 4, y - 4)
        self.sprite("player_back", x, y)
        health, low = s["hp"] / s["most"], s["hp"] / s["most"] < 0.35
        strip("trail", player.HEALTH, health, s["trail"])
        strip("gain", player.HEALTH, health, s["gain"])
        n = strip("health", player.HEALTH, 0, health)
        strip("health_low", player.HEALTH, 0, health, s["pulse"])
        if s["flash"] and n:
            self.rect(x + hx, y + hy, n, hh, s["flash"])
        edge(player.HEALTH, n)
        if s["shield"]:
            m = strip("shield", player.HEALTH, 0, s["shield"] / s["most"])
            self.sprite("player_shield", x + hx, y + hy + hh - 2, 1.0, m)
            self.rect(x + hx + m - 2, y + hy, 2, hh, (190, 238, 246, 255))
        short = s["cost"] > s["mp"]
        if short:
            strip("missing", player.MANA, s["mp"] / s["mana"], s["cost"] / s["mana"])
            self.rect(x + mx + round(mw * s["cost"] / s["mana"]) - 2, y + my, 2, mh, (255, 214, 190, 255))
        edge(player.MANA, strip("mana", player.MANA, 0, s["mp"] / s["mana"]))
        full = round(vh * s["xp"])
        if full:
            self.sprite("player_xp", x + vx, y + vy + vh - full, 1.0, vw, full)
        if s.get("level_up"):
            self.rect(x + vx, y + vy, vw, vh, (255, 250, 230, 120))
            self.sprite("player_sweep", x + 130, y + hy, 0.8)
        self.sprite("player_frame", x, y)

        label = f"{s['hp']} / {s['most']}"
        self.text(label, x + hx + hw // 2, y + hy + 4, colour=(255, 176, 148) if low else CREAM, align="centre")
        if s["shield"]:
            self.text(f"+{s['shield']}", x + hx + hw // 2 + font.measure(self.a.fonts, "Bold", label) // 2 + 7, y + hy + 4, colour=FROST)
        self.text(f"{s['mp']} / {s['mana']}", x + mx + mw // 2, y + my + 1, colour=(255, 160, 140) if short else (222, 236, 255), align="centre")
        self.text(str(s["level"]), x + player.CENTRE + 1, y + player.CENTRE - 7, "Title", GOLD if s.get("level_up") else CREAM, "centre")
        left = x + mx + mw + 18
        self.rect(left, y + my + 1, 22 + font.measure(self.a.fonts, "Bold", s["gold"]), 14, (12, 9, 16, 150))
        self.sprite("item_Gold_16", left, y + my)
        self.text(s["gold"], left + 18, y + my + 4, colour=(224, 184, 104))

    def halo(self, x, y, w, h, colour):
        yy, xx = np.mgrid[0:h, 0:w]
        ring, out = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]), px.blank(w, h)
        for k, alpha in ((0, 36), (1, 84), (2, 150)):
            out[ring == k] = (*colour, alpha)
        px.paste(self.c, out, x, y)

    def part(self, name, x, y, k=1, tint=(255, 255, 255), alpha=1.0):
        ox, oy = self.a.offsets.get(name, (0, 0))
        px.paste(self.c, px.tint(px.enlarge(self.a[name], k), tint, alpha), int(x + ox * k), int(y + oy * k))

    def wand(self, first, x, y, size, glow=1.0, second=None, tint=(255, 255, 255)):
        """RPGWandArt::DrawWand. A wand is its design and its element."""
        n = max(wands.SIZES, key=lambda s: (size // s * s, s))
        k = size // n
        x, y = x + (size - n * k) // 2, y + (size - n * k) // 2
        light = 0.4 + 0.6 * glow
        dim = tuple(int(c * light) for c in tint)
        parts = [("wand", "core", first)] if not second else [("wandB", "coreB", second), ("wandA", "coreA", first)]
        for _, core, (design, element) in parts:
            name, halo = f"{core}_{design}_{element}_{n}", f"glow_{element}_{n}"
            if halo in self.a.places and glow > 0:
                (w, h), (ox, oy), g = self.a.places[name][2:4], self.a.offsets[name], self.a.places[halo][2]
                self.part(halo, x + (ox + w // 2 - g // 2) * k, y + (oy + h // 2 - g // 2) * k, k, alpha=glow)
        for body, core, (design, element) in parts:
            self.part(f"{body}_{design}_{n}", x, y, k, tint), self.part(f"{core}_{design}_{element}_{n}", x, y, k, dim)
        if second:
            self.part(f"wire_{n}", x, y, k, tint)

    def wand_slot(self, x, y, state, rarity="Common", first=None, second=None, spell=None, remaining=0.0, seconds=0, level=0):
        """RPGWandArt::DrawSlot. State is ready, cooling, flare, mana, empty or locked."""
        self.sprite("wandslot_back", x + 5, y + 5)
        if state == "locked":
            self.sprite("wandslot_lock", x + 5, y + 5), self.sprite("wandslot_Locked", x, y)
            self.text(f"Lv {level}", x + 25, y + 33, "Text", (178, 164, 148), "centre")
            return
        if state == "empty":
            self.sprite("wand_ghost", x + 5, y + 5), self.sprite("wandslot_Empty", x, y)
            return
        tint = (118, 142, 214) if state == "mana" else (255, 255, 255)
        self.wand(first, x + 5, y + 5, 40, {"ready": 0.9, "flare": 1.0, "mana": 0.0, "cooling": 0.3 * (1 - remaining) ** 2}[state], second, tint)
        if state == "cooling":
            self.sprite(f"sweep40_{int(np.ceil(remaining * 32))}", x + 5, y + 5)
        self.sprite("wandslot_" + rarity, x, y)
        if state == "flare":
            core = f"core{'A' if second else ''}_{first[0]}_{first[1]}_40"
            (w, h), (ox, oy) = self.a.places[core][2:4], self.a.offsets[core]
            self.part("wandslot_glow", x - 3, y - 3, tint=ELEMENT[first[1]], alpha=0.7)
            self.part("flare_1", x + 5 + ox + w // 2 - 20, y + 5 + oy + h // 2 - 20)
        if spell:
            if isinstance(spell, tuple):
                px.paste(self.c, icons.merge_icons(*(self.a[f"spell_{s}_16"] for s in spell)), x + 1, y + 1)
            else:
                self.part(f"spell_{spell}_16", x + 1, y + 1, tint=tint)
        if seconds:
            self.text(str(seconds), x + 26, y + 17, "Title", align="centre")

    def key(self, name, cx, y):
        if name.startswith("mouse"):
            self.sprite(name, cx - 5, y + 1)
        else:
            self.sprite("key_plate", cx - 7, y)
            self.text(name, cx, y + 3, colour=(236, 210, 150), align="centre")

    def slots(self):
        """The toolbar: the wands in the middle of the screen, a potion on either side."""
        left, top = self.w // 2 - 157, self.h - 62
        bar = [dict(state="ready", rarity="Common", first=("WandCandle", "Fire"), spell="Fireball"),
               dict(state="flare", rarity="Epic", first=("WandRedVow", "Physical"), spell="CrimsonOath"),
               dict(state="cooling", rarity="Uncommon", first=("StaffIcicle", "Frost"), spell="FrostNova", remaining=0.62, seconds=5),
               dict(state="ready", rarity="Legendary", first=("StaffSpine", "Lightning"), second=("WandFlies", "Nature"), spell=("ChainLightning", "CorpseFlies")),
               dict(state="mana", rarity="Rare", first=("StaffLantern", "Arcane"), spell="ArcaneShield"),
               dict(state="locked", level=5)]
        for i, (slot, key) in enumerate(zip(bar, ("mouse_left", "mouse_right", "Q", "E", "R", "F"))):
            self.wand_slot(left + i * 53, top, **slot)
            self.key(key, left + i * 53 + 25, top + 42)
        for i, (item, count, key) in enumerate((("HealthPotion", "x5", "H"), ("ManaPotion", "x12", "G"))):
            x, y = (left - 14 - 36, left + 315 + 14)[i], top + 14
            self.sprite("slot_back", x + 2, y + 2), self.sprite(f"item_{item}_32", x + 2, y + 2), self.sprite("cell_hover", x, y)
            self.text(count, x + 33, y + 17, align="right")
            self.key(key, x + 18, y + 28)

    def card(self, x, y, first, second, rarity, name, attack, text, spell, numbers, traits):
        """RPGWandArt::DrawCard."""
        fonts = self.a.fonts
        def wrap(t, width, cut="Text"):
            lines, line = [], ""
            for word in t.split():
                trial = f"{line} {word}".strip()
                if line and font.measure(fonts, cut, trial) > width:
                    lines.append(line)
                    line = word
                else:
                    line = trial
            return lines + [line]
        names, body = wrap(name, 128, "Bold"), wrap(text, 138)
        notes = [wrap(t, 165) for t in traits]
        header, act, tail = max(44, (len(names) + 1) * 14 + 4), max(36, (len(body) + 1) * 14 + 2), sum(map(len, notes)) * 14
        w, h = 204, 26 + header + 12 + act + 6 + 32 + (tail + 6 if tail else 0)
        x, y = min(x, self.w - w - 4), min(y, self.h - h - 4)
        self.nine("tooltip", x, y, w, h, 10)
        lx, ly, colour = x + 13, y + 13, TINTS[rarity]
        self.sprite("rarity_" + rarity, lx, ly, w=42, h=42)
        self.wand(first, lx + 1, ly + 1, 40, 1.0, second)
        self.nine_tint("cell_rim", lx - 1, ly - 1, 44, 44, 4, colour)
        for i, line in enumerate(names):
            self.text(line, lx + 50, ly + 3 + i * 14, colour=colour)
        self.text(rarity + (" merged wand" if second else " wand"), lx + 50, ly + 4 + len(names) * 14, "Text", (178, 164, 148))
        ly += header
        self.sprite("divider", x + w // 2 - 48, ly + 2)
        ly += 12
        self.sprite(f"spell_{spell}_32", lx, ly)
        self.text(attack, lx + 40, ly + 2, colour=ELEMENT[first[1]])
        for i, line in enumerate(body):
            self.text(line, lx + 40, ly + 16 + i * 14, "Text")
        ly += act + 6
        for i, (value, label, c) in enumerate(zip(numbers, ("Damage", "Mana", "Cooldown"), (RED, BLUE, GOLD))):
            cx = lx + 178 * (2 * i + 1) // 6
            self.text(value, cx, ly + 2, colour=c, align="centre"), self.text(label, cx, ly + 15, "Text", (178, 164, 148), "centre")
        ly += 38
        for lines in notes:
            self.sprite("bullet", lx, ly - 2)
            for line in lines:
                self.text(line, lx + 13, ly, "Text", (236, 210, 150))
                ly += 14

    def nine_tint(self, name, x, y, w, h, b, colour):
        whole = self.a.places[name]
        keep, self.a.pixels = self.a.pixels, self.a.pixels.copy()
        px_, py, pw, ph = whole
        self.a.pixels[py:py + ph, px_:px_ + pw] = px.tint(self.a.pixels[py:py + ph, px_:px_ + pw], colour)
        self.nine(name, x, y, w, h, b, False)
        self.a.pixels = keep

    def table(self, x, y, first, second, result):
        """RPGWandArt::DrawTable."""
        for i, (sx, look) in enumerate(((x, first), (x + 300, second))):
            self.sprite("socket", sx, y + 34)
            self.wand(look, sx + 12, y + 46, 40) if look else self.sprite("wand_ghost", sx + 12, y + 46)
            self.sprite(("arrow_right", "arrow_left")[i], sx + 73 if i == 0 else sx - 43, y + 57)
        cx = x + 182
        self.sprite("ritual_circle", cx - 66, y)
        if first and second:
            mix = tuple((np.array(ELEMENT[first[1]]) + np.array(ELEMENT[second[1]])) // 2)
            self.part("ritual_glow", cx - 66, y, tint=mix, alpha=0.6)
            if result:
                self.sprite("ritual_flame_1", cx - 54, y + 50, 0.6), self.sprite("ritual_flame_3", cx + 14, y + 50, 0.6)
                self.wand(first, cx - 40, y + 26, 80, 1.0, second)
            else:
                self.sprite("ritual_flame_0", cx - 20, y + 36)

    def crafting(self):
        w, h = 412, 300
        x, y = (self.w - w) // 2, (self.h - h) // 2 - 24
        self.panel(x, y, w, h)
        self.plate(self.w // 2, y - 11, "Wandcraft")
        self.table(x + 24, y + 24, ("WandCandle", "Fire"), ("StaffIcicle", "Frost"), True)
        self.text("Altar Candle", x + 56, y + 128, "Text", TINTS["Common"], "centre"), self.text("Everfrozen", x + 356, y + 128, "Text", TINTS["Uncommon"], "centre"), self.text("Drumstick", x + 356, y + 142, "Text", TINTS["Uncommon"], "centre")
        self.text("Guttering Drumstick", self.w // 2, y + 164, colour=TINTS["Uncommon"], align="centre")
        self.text("Frostfire Nova: ice that burns when it breaks", self.w // 2, y + 178, "Text", align="centre")
        self.button(self.w // 2 - 60, y + 194, 120, 24, "Merge", "button_hover")
        self.sprite("divider", self.w // 2 - 48, y + 224)
        bag = [("WandNail", "Physical", "Uncommon"), ("WandSpade", "Nature", "Uncommon"), ("StaffSpine", "Void", "Rare"), ("WandThurible", "Fire", "Rare"), ("WandSceptre", "Lightning", "Rare"),
               ("StaffMeatHook", "Physical", "Epic"), ("WandRedVow", "Physical", "Epic"), ("StaffRotroot", "Nature", "Legendary"), ("StaffTyrantFemur", "Fire", "Legendary")]
        for i, (design, element, rarity) in enumerate(bag):
            cx, cy = x + 22 + i * 41, y + 242
            self.sprite("rarity_" + rarity, cx + 2, cy + 2)
            self.wand((design, element), cx + 2, cy + 2, 32)
            self.sprite("cell", cx, cy), self.part("cell_rim", cx, cy, tint=TINTS[rarity], alpha=0.85)

    def boss(self):
        tiles = min(17, max(6, (self.w - 240) // 16))
        x = self.w // 2 - (tiles * 16 + 48) // 2
        frame, length = self.a["bar_boss"], tiles * 16
        px.paste(self.c, frame[:, :24], x, 31)
        for i in range(tiles):
            px.paste(self.c, frame[:, 24:40], x + 24 + i * 16, 31)
        px.paste(self.c, frame[:, 40:], x + 24 + length, 31)
        self.rect(x + 24, 35, round(length * 0.7), 9, (246, 214, 160, 255))
        self.sprite("player_boss", x + 24, 35, 1.0, round(length * 0.62))
        self.sprite("crest", self.w // 2 - 38, 3)
        self.text("Malgrave, the Red Revenant", self.w // 2, 52, align="centre")

    def feed(self):
        rows = [("Gold", "Gold x35", (255, 205, 92)), ("MatStaringEye", "Staring Eyeball x2", (110, 214, 120)), ("Ring_Rare", "Ring, Finger Included", (110, 160, 255)),
                ("StaffRotroot", "Rotroot, the Weeping Bough", (255, 160, 70))]
        y = self.h - (108 if self.w < 900 else 30)
        for icon, label, colour in rows:
            w = max(150, font.measure(self.a.fonts, "Text", label) + 34)
            self.sprite("shade_right", self.w - 6 - w, y, w=w)
            self.rect(self.w - 8, y, 2, 20, (*colour, 255))
            tw = font.measure(self.a.fonts, "Text", label)
            self.text(label, self.w - 13, y + 6, "Text", colour, "right")
            if icon in wands.DESIGNS:
                self.wand((icon, wands.DESIGNS[icon][1]), self.w - 13 - tw - 21, y + 2, 16)
            else:
                self.sprite(f"item_{icon}_16", self.w - 13 - tw - 21, y + 2)
            y -= 22

    def numbers(self, spots):
        for text, x, y, cut, colour in spots:
            self.text(text, x * self.w, y * self.h, cut, colour, "centre")
            if cut == "Title":
                self.text("CRIT", x * self.w + font.measure(self.a.fonts, cut, text) // 2 + 5, y * self.h + 8, "Text", RED)

    def zone(self):
        cx, y = self.w // 2, self.h // 4
        self.sprite("shade", cx - 240, y - 26, w=480, h=88)
        self.sprite("splat_a", cx + 70, y - 14, 0.9)
        self.text("Castle Courtyard", cx, y, "Title", align="centre")
        self.sprite("flourish_left", cx - 107, y + 24)
        self.sprite("flourish_right", cx + 11, y + 24)
        self.sprite("flourish_centre", cx - 11, y + 22)

    def messages(self):
        self.zone()
        cx, y = self.w // 2, 28
        for line in ("Their blood runs towards the circle.", "Your bag is full. Something is already leaking."):
            self.text(line, cx, y, "Text", align="centre")
            y += 14
        y = self.h // 4 + 58
        self.text("LEVEL 7", cx, y, "Title", GOLD, "centre")
        self.text("Your wounds close. Your robe stays ruined.", cx, y + 24, "Text", align="centre")

    def vignette(self, alpha):
        w, h = self.w, self.h
        for n, x, y in (("tl", 0, 0), ("tr", w - 112, 0), ("bl", 0, h - 80), ("br", w - 112, h - 80)):
            self.sprite("vignette_" + n, x, y, alpha)
        for x in range(112, w - 112, 64):
            n = min(64, w - 112 - x)
            for name, y in (("t", 0), ("b", h - 28)):
                px.paste(self.c, px.tint(self.a["vignette_" + name][:, :n], (255, 255, 255), alpha), x, y)
        for y in range(80, h - 80, 64):
            n = min(64, h - 80 - y)
            for name, x in (("l", 0), ("r", w - 28)):
                px.paste(self.c, px.tint(self.a["vignette_" + name][:n], (255, 255, 255), alpha), x, y)

    def death(self):
        self.rect(0, 0, self.w, self.h, (6, 0, 2, 184))
        rng = np.random.default_rng(5)
        level = int(self.h * 0.04)
        for i in range(self.w // 22 + 1):
            k = rng.integers(4)
            x, length = i * 22 + rng.integers(12) - 6, level + 12 + int(self.h * 0.3 * rng.random() ** 2)
            self.sprite(f"drip_body_{k}", x, 0, h=length)
            self.sprite(f"drip_tip_{k}", x, length)
        self.rect(0, 0, self.w, level, (*self.a["curtain"][0, 0, :3], 255))
        for x in range(0, self.w, 128):
            self.sprite("curtain", x, level)
        y = int(self.h * 0.36)
        for i, n in enumerate("abca"):
            self.sprite("splat_" + n, self.w // 2 - 170 + i * 82, y + 26 + (i % 2) * 22)
        self.sprite("you_died", self.w // 2 - 139, y)
        self.text("That was load-bearing blood.", self.w // 2, y + 98, "Text", align="centre")

    def nine(self, name, x, y, w, h, b, middle=True):
        s = self.a[name]
        sh, sw = s.shape[:2]
        def tile(part, x0, y0, tw, th):
            if tw > 0 and th > 0 and part.size:
                reps = np.tile(part, (th // part.shape[0] + 1, tw // part.shape[1] + 1, 1))[:th, :tw]
                px.paste(self.c, reps, x0, y0)
        if middle:
            tile(s[b:b + 1, b:b + 1], x + b, y + b, w - 2 * b, h - 2 * b) if sh - 2 * b < 2 else self._stretch(s[b:sh - b, b:sw - b], x + b, y + b, w - 2 * b, h - 2 * b)
        tile(s[:b, b:sw - b], x + b, y, w - 2 * b, b), tile(s[sh - b:, b:sw - b], x + b, y + h - b, w - 2 * b, b)
        tile(s[b:sh - b, :b], x, y + b, b, h - 2 * b), tile(s[b:sh - b, sw - b:], x + w - b, y + b, b, h - 2 * b)
        for sy, dy in ((slice(0, b), y), (slice(sh - b, sh), y + h - b)):
            px.paste(self.c, s[sy, :b], x, dy), px.paste(self.c, s[sy, sw - b:], x + w - b, dy)

    def _stretch(self, s, x, y, w, h):
        if w > 0 and h > 0:
            px.paste(self.c, s[np.arange(h) * s.shape[0] // h][:, np.arange(w) * s.shape[1] // w], x, y)

    def panel(self, x, y, w, h):
        fill = self.a["panel_fill"]
        px.paste(self.c, np.tile(fill, (h // 64 + 1, w // 64 + 1, 1))[:h - 14, :w - 14], x + 7, y + 7)
        self.nine("panel", x, y, w, h, 16, False)

    def plate(self, cx, y, text):
        w = max(96, font.measure(self.a.fonts, "Bold", text) + 56)
        s, x = self.a["title_plate"], cx - w // 2
        for i in range(0, w - 52, 16):
            px.paste(self.c, s[:, 26:26 + min(16, w - 52 - i)], x + 26 + i, y)
        px.paste(self.c, s[:, :26], x, y), px.paste(self.c, s[:, 42:], x + w - 26, y)
        self.text(text, cx, y + 9, align="centre")

    def button(self, x, y, w, h, text, state="button"):
        self.nine(state, x, y, w, h, 7)
        self.text(text, x + w // 2, y + (h - 8) // 2, colour={"button": (236, 210, 150), "button_off": (116, 104, 104)}.get(state, CREAM), align="centre")

    def flourish(self, cx, y):
        self.sprite("flourish_left", cx - 107, y + 2), self.sprite("flourish_right", cx + 11, y + 2), self.sprite("flourish_centre", cx - 11, y)

    def window(self):
        """What the kit gives an inventory."""
        w, h = 440, 268
        x, y = (self.w - w) // 2, (self.h - h) // 2 - 14
        for i, (label, on) in enumerate((("Bag", True), ("Wandcraft", False), ("Spells", False))):
            tx = x + 24 + i * 84
            self.nine("tab_on" if on else "tab_off", tx, y - 18, 80, 20, 7)
            self.text(label, tx + 40, y - 12 + (not on), colour=CREAM if on else (178, 164, 148), align="centre")
        self.panel(x, y, w, h)
        self.plate(x + w - 110, y - 11, "Belongings")
        items = [("StaffTyrantFemur", "Legendary"), ("WandRedVow", "Epic"), ("StaffLantern", "Rare"), ("Hat_Epic", "Epic"), ("Robe_Uncommon", "Uncommon"), ("Ring_Rare", "Rare"),
                 ("WandNail", "Uncommon"), ("StaffBroom", "Common"), ("Hat_Legendary", "Legendary"), ("Ring_Epic", "Epic"), ("HealthPotion", "Common"), ("ManaPotion", "Uncommon"),
                 ("MatStaringEye", "Uncommon"), ("MatBeatingHeart", "Rare"), ("MatWarmLiver", "Uncommon"), ("MatBottledLastWords", "Epic"), ("MatKnuckleBones", "Common"), ("MatScreamingTooth", "Rare")]
        tints = {"Common": (196, 188, 172), "Uncommon": (112, 214, 112), "Rare": (110, 164, 255), "Epic": (198, 118, 250), "Legendary": (255, 160, 62)}
        def cell(cx, cy, item, state="cell", count=0):
            if item:
                name, rarity = item
                self.sprite("rarity_" + rarity, cx + 2, cy + 2)
                self.wand((name, wands.DESIGNS[name][1]), cx + 2, cy + 2, 32) if name in wands.DESIGNS else self.sprite(f"item_{name}_32", cx + 2, cy + 2)
                self.sprite("cell", cx, cy)
                px.paste(self.c, px.tint(self.a["cell_rim"], tints[rarity], 0.35 if rarity == "Common" else 0.85), cx, cy)
            else:
                self.sprite("slot_back", cx + 2, cy + 2)
            if state != "cell" or not item:
                self.sprite(state, cx, cy)
            if count:
                self.text(str(count), cx + 33, cy + 25, align="right")
        for i, item in enumerate((("StaffRotroot", "Legendary"), ("Hat_Rare", "Rare"), ("Robe_Epic", "Epic"), None)):
            cell(x + 22, y + 28 + i * 40, item)
        for i in range(30):
            cell(x + 78 + i % 6 * 38, y + 28 + i // 6 * 38, items[i] if i < len(items) else None, "cell_selected" if i == 1 else "cell", {10: 5, 11: 12, 16: 34}.get(i, 0))
        self._stretch(self.a["scroll_track"], x + 310, y + 28, 10, 188)
        thumb = self.a["scroll_thumb"]
        px.paste(self.c, np.concatenate([thumb[:7], np.repeat(thumb[7:11], 20, 0), thumb[11:]]), x + 310, y + 28)
        self.text("Spell power", x + 332, y + 34, "Text", (178, 164, 148)), self.text("+42%", x + w - 20, y + 34, colour=GOLD, align="right")
        self.text("Armor", x + 332, y + 50, "Text", (178, 164, 148)), self.text("28", x + w - 20, y + 50, colour=GOLD, align="right")
        self.sprite("divider", x + 330, y + 66)
        self.text("Gold", x + 332, y + 80, "Text", (178, 164, 148)), self.text("14,820", x + w - 20, y + 80, colour=GOLD, align="right")
        self.button(x + 78, y + 230, 96, 22, "Equip", "button_hover"), self.button(x + 180, y + 230, 96, 22, "Sell"), self.button(x + 324, y + 230, 96, 22, "Merge", "button_off")
        self.card(x + 140, y + 66, ("WandRedVow", "Physical"), None, "Epic", "The Red Vow", "Crimson Oath", "A blade of blood that returns to your hand.", "VoidRift",
                  ("64", "18", "2.4 s"), ("Spells cost health instead of mana", "Signed in red. Countersigned in redder."))
        px.paste(self.c, np.asarray(Image.open(REPO / "Content/UI/cursor_x1.png").convert("RGBA")), x + 124, y + 40)

    def heading(self, text, cx, y):
        self.text(text, cx, y, "Gothic", (255, 255, 255), "centre")

    def fog(self, name, y, shift, alpha):
        for x in range(shift % 256 - 256, self.w, 256):
            self.sprite(name, x, y, alpha)

    def layer(self, name):
        """A layer of the title, focused on the right half like SRPGTitleScreen. Returns where its corner is."""
        picture = np.asarray(Image.open(REPO / "Content/UI" / name).convert("RGBA"))
        x, y = round((picture.shape[1] - self.w) * 0.6), (picture.shape[0] - self.h) // 2
        px.paste(self.c, picture[y:y + self.h, x:x + self.w], 0, 0)
        return 12 - x, 6 - y

    def title(self, covered=False):
        """SRPGTitleScreen::DrawScene at one moment."""
        ox, oy = self.layer("title_sky.png")
        for i, (x, y) in enumerate(((548, 118), (590, 176), (668, 98), (716, 150), (520, 160))):
            self.sprite(f"title_bat_{i % 3}", x + ox, y + oy)
        self.fog("fog_b", 338 + oy, 60, 0.5)
        self.layer("title_castle.png")
        for x, y in ((352, 378), (412, 372), (492, 370), (552, 374)):
            self.sprite("glow_Fire_32", x + ox - 13, y + oy - 13, 0.5)
        self.sprite("glow_Frost_40", 462 + ox - 17, 357 + oy - 17, 0.6)
        rng = np.random.default_rng(4)
        for _ in range(18):
            depth = rng.random()
            self.rect(int(652 + ox + rng.uniform(-1, 1) * (30 + 64 * depth)), int(466 + oy + depth * 68), int(rng.integers(2, 7)), 1, (255, 168, 128, int(rng.uniform(60, 200))))
        self.fog("fog_a", 424 + oy, 130, 0.8)
        self.layer("title_front.png")
        for side, (x, y) in (("l", (44, 476)), ("r", (902, 474))):
            flame = self.a[f"title_fire_{side}_1"]
            self.sprite("glow_Void_80", x + ox - 33, y + oy - 55, 0.65)
            px.paste(self.c, flame, x + ox - flame.shape[1] // 2, y + oy - flame.shape[0])
            for _ in range(9):
                k = rng.random()
                self.rect(int(x + ox + rng.uniform(-1, 1) * (8 + 26 * k)), int(y + oy - 20 - 130 * k), 1, 1, (255, 160, 195, int(240 * (1 - k))))
        self.fog("fog_b", 500 + oy, 200, 0.55)
        if covered:
            return
        logo = self.a["logo"]
        cx = min(max(16, self.w // 24) + logo.shape[1] // 2, self.w // 2)
        top = max(8, (self.h - 248) * 2 // 5)
        self.sprite("logo", cx - logo.shape[1] // 2, top)
        self.text("Every wand is a mistake worth merging.", cx, top + 102, "Text", (178, 164, 148), "centre")
        for i, (label, state) in enumerate((("New game", "button"), ("Continue", "button_hover"), ("Settings", "button"), ("Quit", "button"))):
            self.button(cx - 84, top + 128 + i * 30, 168, 24, label, state)
            if i == 1:
                self.sprite("arrow", cx - 84 + 9, top + 128 + 30 + 7)
        self.text("Demo 0.1", self.w - 8, self.h - 15, "Text", (178, 164, 148), "right")

    def pause(self):
        self.rect(0, 0, self.w, self.h, (8, 5, 12, 158))
        x, y = (self.w - 232) // 2, (self.h - 168) // 2
        self.panel(x, y, 232, 168)
        self.plate(self.w // 2, y - 11, "Paused")
        for i, label in enumerate(("Resume", "Settings", "Title screen", "Quit")):
            self.button(self.w // 2 - 84, y + 30 + i * 30, 168, 24, label, "button_hover" if i == 0 else "button")
        self.sprite("arrow", self.w // 2 - 84 + 9, y + 30 + 7)

    def settings(self):
        """SRPGSettingsScreen, second page."""
        w, h = 440, 226
        x, y = (self.w - w) // 2, (self.h - h) // 2 + 8
        for i, name in enumerate(("Sound", "Picture", "Screen", "Game")):
            on = i == 1
            self.nine("tab_on" if on else "tab_off", x + 38 + i * 92, y - 18, 88, 20, 7)
            self.text(name, x + 38 + i * 92 + 44, y - 12 + (not on), colour=CREAM if on else (178, 164, 148), align="centre")
        self.panel(x, y, w, h)
        rows = (("Quality", "Balanced", None), ("Upscaler", "DLSS", None), ("Pixel look", "Fine pixels", None), ("Brightness of effects", "100%", 0.58))
        for i, (label, value, fraction) in enumerate(rows):
            ry, active, right = y + 38 + i * 27, i == 3, x + w - 28
            if active:
                self.rect(x + 20, ry, w - 40, 24, (94, 34, 48, 140)), self.rect(x + 20, ry, 2, 24, (*GOLD, 255))
            self.text(label, x + 32, ry + 8, colour=CREAM if active else (178, 164, 148))
            colour = GOLD if active else (236, 210, 150)
            if fraction is None:
                for name, ax in (("arrow_back", right - 190 + 11), ("arrow", right - 11)):
                    s = self.a[name]
                    px.paste(self.c, px.tint(s, (255, 255, 255) if active else (160, 160, 160)), ax - s.shape[1] // 2, ry + 12 - s.shape[0] // 2)
                self.text(value, right - 95, ry + 8, colour=colour, align="centre")
            else:
                sx, sw = right - 190, 150
                self.nine("slider_track", sx, ry + 8, sw, 9, 4)
                n = int((sw - 6) * fraction)
                for k in range(0, n, 16):
                    px.paste(self.c, self.a["slider_fill"][:, :min(16, n - k)], sx + 3 + k, ry + 10)
                knob = self.a["slider_knob"]
                px.paste(self.c, knob, sx + 3 + n - knob.shape[1] // 2, ry + 12 - knob.shape[0] // 2)
                self.text(value, right, ry + 8, colour=colour, align="right")
        for i, (label, state) in enumerate((("Defaults", "button"), ("Apply", "button_off"), ("Back", "button"))):
            self.button(self.w // 2 - 193 + i * 132, y + h - 42, 122, 24, label, state)

    def hint(self, keys, text, y=None, done=False):
        """SRPGHudOverlay::DrawHint."""
        fonts = self.a.fonts
        def size(key):
            name = "pad_" + key[3:] if key.startswith("Pad") else {"LMB": "mouse_left", "Mouse": "mouse_aim"}.get(key)
            return (name, self.a[name].shape[1]) if name else (None, max(15, font.measure(fonts, "Bold", key) + 9))
        wide = sum(size(k)[1] + 3 for k in keys) + (5 if keys else 0) + font.measure(fonts, "Bold", text)
        y = self.h - 141 if y is None else y
        x = self.w // 2 - wide // 2
        self.sprite("shade", self.w // 2 - 160, y - 6, w=320, h=26)
        for key in keys:
            name, w = size(key)
            if name:
                self.sprite(name, x, y + 7 - self.a[name].shape[0] // 2)
            else:
                self.nine("key_plate", x, y, w, 14, 4)
                self.text(key, x + w // 2, y + 3, colour=(236, 210, 150), align="centre")
            x += w + 3
        self.text(text, self.w // 2 + wide // 2, y + 3, colour=GREEN if done else CREAM, align="right")

    def ending(self):
        self.rect(0, 0, self.w, self.h, (8, 5, 12, 76))
        stats = [("Time in the castle", "41:07"), ("Level", "12"), ("Enemies taken apart", "318"), ("Wands merged", "9"), ("Times you died", "4"), ("Blood spilled", "1,140 litres")]
        height = len(stats) * 16 + 30
        cx, top = self.w // 2, max(12, (self.h - 122 - height - 40) * 2 // 5)
        self.heading("The demo ends", cx, top)
        self.flourish(cx, top + 58)
        self.text("The castle is quiet. Most of its owner is still in the courtyard.", cx, top + 88, "Text", align="centre")
        self.panel(cx - 150, top + 122, 300, height)
        for i, (label, value) in enumerate(stats):
            self.text(label, cx - 130, top + 141 + i * 16, "Text", (178, 164, 148)), self.text(value, cx + 130, top + 141 + i * 16, colour=GOLD, align="right")
        for i, (label, state) in enumerate((("Keep playing", "button_hover"), ("Title screen", "button"), ("Quit", "button"))):
            self.button(cx - 214 + i * 146, top + 136 + height, 136, 24, label, state)

    def over(self, picture):
        """Game picture on the same pixel grid as the pixel look, then the HUD on top."""
        w, h = self.size
        k = max(w / picture.width, h / picture.height)
        big = picture.resize((round(picture.width * k), round(picture.height * k)), Image.LANCZOS)
        left, top = (big.width - w) // 2, (big.height - h) // 2
        ground = big.crop((left, top, left + w, top + h)).resize((w * 540 // h, 540), Image.BOX).resize((w, h), Image.NEAREST).convert("RGBA")
        hud = Image.fromarray(px.enlarge(self.c, self.scale))
        ground.alpha_composite(hud)
        return ground.convert("RGB")


def scene():
    """The game as it looks now, without its first interface. See pictures.py."""
    return Image.open(ROOT / "source" / "court.png").convert("RGB")


FIGHT = [("2850", .645, .46, "Title", GOLD), ("980", .60, .40, "Bold", CREAM), ("412", .22, .55, "Bold", CREAM), ("-24", .46, .57, "Bold", RED),
         ("+80", .505, .555, "Bold", GREEN), ("+40 MP", .545, .59, "Bold", BLUE)]


STATES = (("full health", dict(gold="1,540")),
          ("half health, a shield, too little mana", dict(hp=212, mp=62, trail=0.62, shield=60, cost=110, xp=0.8)),
          ("low health", dict(hp=70, mp=150, trail=0.24, xp=0.88, pulse=0.8, glow=(255, 60, 40), gold="14,820")),
          ("hit", dict(hp=300, trail=0.86, xp=0.88, flash=(255, 226, 200, 110))),
          ("healed", dict(hp=300, gain=0.92, xp=0.88, flash=(255, 255, 220, 30), glow=(120, 220, 90))),
          ("next level", dict(level=8, xp=1.0, level_up=True, glow=(255, 205, 92))))


def player_sheet(atlas):
    """The player's block in every state, twice as large as at 1080p, over a piece of a real fight."""
    ground = Image.open(ROOT / "source" / "fight.jpg").convert("RGB")
    w, h = 560, 140
    out = Image.new("RGB", (w * 4, h * 6))
    for i, (_, state) in enumerate(STATES):
        hud = Hud(atlas, 1920, 1080)
        hud.player(state)
        whole = Image.new("RGB", (1920, 1080))
        whole.paste(ground, (0, -80 * (i % 2)))
        out.paste(hud.over(whole).crop((0, 0, w, h)).resize((w * 2, h * 2), Image.NEAREST), (i % 2 * w * 2, i // 2 * h * 2))
    return out


def wand_sheet(atlas):
    """Every design, in a slot and large, then merged wands."""
    hud = Hud(atlas, 1920, 1080)
    hud.c = px.blank(720, 530)
    hud.c[:] = (24, 22, 32, 255)
    rarity = (["Common"] * 3 + ["Uncommon"] * 4 + ["Rare"] * 5 + ["Epic"] * 2 + ["Legendary"] * 2 + ["Common"] * 2 + ["Uncommon"])
    for i, (name, (_, element)) in enumerate(wands.DESIGNS.items()):
        hud.wand((name, element), 8 + i % 8 * 89, 6 + i // 8 * 88, 80)
        hud.wand_slot(8 + i % 13 * 54, 274 + i // 13 * 56, "ready", rarity[i], (name, element))
    names = list(wands.DESIGNS)
    for i, (a, b) in enumerate(((0, 2), (5, 9), (13, 10), (7, 14), (3, 11), (16, 18), (1, 17), (8, 8))):
        pair = [(names[k], wands.DESIGNS[names[k]][1]) for k in (a, b)]
        hud.wand(pair[0], 8 + i * 89, 394, 80, 1.0, pair[1])
        hud.wand_slot(23 + i * 89, 474, "ready", ("Rare", "Epic", "Legendary")[i % 3], *pair)
    for i, state in enumerate(("cooling", "flare", "mana", "empty", "locked")):
        hud.wand_slot(344 + i * 54, 330, state, "Rare", ("WandSceptre", "Lightning"), None, "ChainLightning", 0.4, 3 if state == "cooling" else 0, 8)
    return Image.fromarray(px.enlarge(hud.c, 2)).convert("RGB")


def sheet(atlas):
    names = [f"spell_{n}_48" for n in icons.SPELLS] + [f"element_{n}_48" for n in icons.ELEMENTS]
    names += [f"generic_{e}_{s}_32" for e in icons.ELEMENTS for s in icons.SHAPES] + [f"item_{n}_32" for n in icons.ITEMS] + [f"status_{n}" for n in icons.STATUSES]
    sprites = [atlas[n] for n in names]
    pair = [icons.merge_icons(atlas[f"spell_{a}_32"], atlas[f"spell_{b}_32"]) for a, b in
            (("Fireball", "FrostNova"), ("ChainLightning", "VoidRift"), ("MeteorStorm", "ArcaneShield"), ("ArcaneBolt", "Fireball"))]
    sprites += pair + [atlas["crest"], atlas["slot_selected"], atlas["slot_a"], atlas["slot_locked"], atlas["slot_cooling"], atlas["panel"]]
    c = px.blank(640, 560)
    c[:] = (30, 31, 40, 255)
    x = y = 4
    row = 0
    for s in sprites:
        h, w = s.shape[:2]
        if x + w > 636:
            x, y, row = 4, y + row + 4, 0
        px.paste(c, s, x, y)
        x, row = x + w + 4, max(row, h)
    return Image.fromarray(px.enlarge(c[:y + row + 4], 2)).convert("RGB")


def main():
    atlas, picture = Atlas(), scene()
    low = STATES[2][1]
    out = ROOT / "preview"
    out.mkdir(exist_ok=True)
    for w, h in ((1920, 1080), (1600, 900), (2560, 1440)):
        hud = Hud(atlas, w, h)
        hud.numbers(FIGHT)
        hud.slots(), hud.player(), hud.boss(), hud.feed(), hud.hint(["K"], "Open the joining table")
        hud.over(picture).save(out / f"hud_{h}.png", optimize=True)
    hud = Hud(atlas, 1920, 1080)
    hud.vignette(0.8)
    hud.slots(), hud.player(low), hud.messages()
    hud.over(picture).save(out / "hud_messages.png", optimize=True)
    hud = Hud(atlas, 1920, 1080)
    hud.slots(), hud.player(dict(low, hp=0, trail=0.0, glow=None)), hud.death()
    hud.over(picture).save(out / "hud_death.png", optimize=True)
    hud = Hud(atlas, 1920, 1080)
    hud.slots(), hud.player(), hud.window()
    hud.over(picture).save(out / "window.png", optimize=True)
    hud = Hud(atlas, 1920, 1080)
    hud.slots(), hud.player(), hud.crafting()
    hud.over(picture).save(out / "crafting.png", optimize=True)
    player_sheet(atlas).save(out / "player.png", optimize=True)
    wand_sheet(atlas).save(out / "wands.png", optimize=True)
    blank = Image.new("RGB", (960, 540))
    for name, draw, ground in (("title", lambda h: h.title(), blank), ("ending", lambda h: h.ending(), Image.open(REPO / "Content/UI/end_back.png").convert("RGB")),
                               ("settings", lambda h: (h.title(True), h.settings()), blank), ("pause", lambda h: (h.slots(), h.player(), h.pause()), picture)):
        hud = Hud(atlas, 1920, 1080)
        draw(hud)
        hud.over(ground).save(out / f"{name}.png", optimize=True)
    hud = Hud(atlas, 1920, 1080)
    hud.slots(), hud.player(), hud.hint(["Mouse", "LMB"], "Aim and cast")
    for i, (keys, text, done) in enumerate(((["W", "A", "S", "D"], "Walk", False), (["Space"], "Dash through the blow", False), (["K"], "Open the joining table", True), (["H"], "Drink", False),
                                            (["PadLS"], "Walk", False), (["PadRS", "PadRT"], "Aim and cast", False), (["PadA"], "Dash through the blow", False),
                                            (["PadB", "PadX", "PadY", "PadLB", "PadRB", "PadLT", "PadMenu"], "All others", False))):
        hud.hint(keys, text, 120 + i * 30, done)
    hud.over(picture).save(out / "hints.png", optimize=True)
    sheet(atlas).save(out / "sheet.png", optimize=True)


if __name__ == "__main__":
    main()
