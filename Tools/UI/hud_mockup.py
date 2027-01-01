"""Shows the HUD of every class over pictures of the game, without the engine.

    python Tools/UI/hud_mockup.py <folder with pictures of the game> [--out folder] [--sheet]

The pictures are <Class>-1-idle.png and so on from Tools/Test. They already have the HUD of their day, which is covered from a place nearby.
Draws with the packed files and the layout of SRPGHudOverlay.cpp and RPGHudPaint.cpp: change both together.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

import font
import hud
import mockup  # the packed atlas and its letters
import pixel as px

REPO = Path(__file__).resolve().parents[2]
CREAM, MUTED, RED, GOLD, FROST = (255, 241, 208), (178, 164, 148), (255, 92, 72), (255, 205, 92), (168, 232, 240)
COLOURS = {"Mana": (120, 186, 255), "Fury": (255, 150, 54), "Resolve": (238, 206, 128), "Energy": (190, 240, 96)}
OATHS = {r["Id"]: r for r in json.loads((REPO / "Content/Data/Oaths.json").read_text(encoding="utf-8-sig"))}
SPELL_ROWS = {r["Id"]: r for r in json.loads((REPO / "Content/Data/Spells.json").read_text(encoding="utf-8-sig"))}
MARGIN = 8


def wrap(fonts, text, width, cut):
    """FRPGArtPainter::WrapText."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and font.measure(fonts, cut, trial) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


class Screen:
    """A picture of the game at its own size. Places are art pixels."""

    def __init__(self, atlas, picture, k):
        self.a, self.k = atlas, k
        self.c = np.dstack([np.asarray(picture.convert("RGB")), np.full(picture.size[::-1], 255, np.uint8)]).copy()
        self.w, self.h = picture.size[0] // k, picture.size[1] // k
        source = 2 if k == 4 else k
        self.up = k // source
        self.sheet = np.asarray(Image.open(REPO / f"Content/UI/hud_x{source}.png").convert("RGBA"))
        self.places = {r[0]: r[1:] for r in json.loads((REPO / "Content/UI/hud.json").read_text())[f"x{source}"]}

    def part(self, name, x, y, x0=0.0, x1=None, y0=0.0, y1=None, tint=(255, 255, 255), alpha=1.0):
        """A sprite of the HUD, or what lies between x0 and x1 and between y0 and y1 of its full picture, in art pixels."""
        if alpha <= 0.01:
            return
        px_, py, w, h, left, top = self.places[name]
        s = self.sheet[py:py + h, px_:px_ + w]
        n = self.k // self.up
        a, b = max(0, round(x0 * n) - left), w if x1 is None else max(0, min(w, round(x1 * n) - left))
        c, d = max(0, round(y0 * n) - top), h if y1 is None else max(0, min(h, round(y1 * n) - top))
        if b > a and d > c:
            s = px.enlarge(px.tint(s[c:d, a:b], tint, alpha), self.up)
            px.paste(self.c, s, round(x * self.k) + (left + a) * self.up, round(y * self.k) + (top + c) * self.up)

    def loop(self, name, x, y, time, count=hud.FRAMES, rate=7.0, alpha=1.0, **cut):
        """A moving sprite: one picture, and the next one over it as it comes."""
        at = time * rate % count
        self.part(f"{name}_{int(at)}", x, y, alpha=alpha, **cut)
        self.part(f"{name}_{(int(at) + 1) % count}", x, y, alpha=alpha * (at - int(at)), **cut)

    def old(self, name, x, y, tint=(255, 255, 255), alpha=1.0):
        ox, oy = self.a.offsets.get(name, (0, 0))
        px.paste(self.c, px.enlarge(px.tint(self.a[name], tint, alpha), self.k), (x + ox) * self.k, (y + oy) * self.k)

    def text(self, text, x, y, cut="Bold", colour=CREAM, align="left", alpha=1.0):
        w = font.measure(self.a.fonts, cut, text)
        small = px.blank(w + 8, 40)
        font.write(small, self.a.fonts, cut, text, 4, 8, colour, "left", alpha)
        px.paste(self.c, px.enlarge(small, self.k), (x - {"left": 0, "centre": w // 2, "right": w}[align] - 4) * self.k, (y - 8) * self.k)
        return w

    def key(self, name, cx, y):
        if name.startswith("mouse"):
            self.old(name, cx - 5, y + 1)
        else:
            self.old("key_plate", cx - 7, y)
            self.text(name, cx, y + 3, colour=(236, 210, 150), align="centre")

    def wand(self, look, x, y, size, glow=0.9, tint=(255, 255, 255)):
        design, element = look
        g, core = self.a.places[f"glow_{element}_{size}"][2], f"core_{design}_{element}_{size}"
        (w, h), (ox, oy) = self.a.places[core][2:4], self.a.offsets[core]
        if glow > 0:
            self.old(f"glow_{element}_{size}", x + ox + w // 2 - g // 2, y + oy + h // 2 - g // 2, alpha=glow)
        self.old(f"wand_{design}_{size}", x, y, tint)
        self.old(core, x, y, tuple(int(c * (0.4 + 0.6 * glow)) for c in tint))

    # --- RPGHudPaint.cpp ------------------------------------------------------------------------------------------

    def player(self, s):
        """RPGHudPaint::DrawPlayer."""
        x, y, t = MARGIN, MARGIN, s["time"]
        kind, share, whole = s["kind"], s["pool"], s["most"]
        rx, ry, rw, rh = hud.RESOURCE
        px0, py0 = x + hud.PART[0], y + hud.PART[1]
        name, cx, cy = kind.lower(), x + rx, y + ry
        low, pulse = s["health"] < 0.35, s.get("pulse", 0.0)
        # The resource lies behind the medallion and the vessel.
        if share >= 0.999 or s.get("short"):
            self.part(f"{name}_glow", px0, py0, tint=RED if s.get("short") else COLOURS[kind], alpha=0.55)
        self.part(f"{name}_back", px0, py0)
        end = rw * share
        if kind == "Mana":
            self.loop("mana_fill", cx, cy - 2, t, x1=end)
            if 0 < share < 0.97:
                self.loop("mana_front", cx + end - 5, cy, t)
        elif kind == "Fury":
            hot = min(1.0, max(0.0, (share - 0.3) / 0.6))
            self.loop("fury_ember", cx, cy - 2, t, x1=end)
            self.loop("fury_hot", cx, cy - 2, t, x1=end, alpha=hot)
            if 0 < share < 0.9:
                self.loop("fury_front", cx + end, cy - 2, t, x1=min(16, rw - 14 - end), alpha=0.55 + 0.45 * hot)
            self.loop("fury_flame", cx, cy - 13, t, rate=9, x1=end, alpha=min(1.0, max(0.0, (share - 0.5) / 0.4)))
        elif kind == "Resolve":
            for i in range(hud.PLATES):
                part = min(1.0, max(0.0, share * hud.PLATES - i))
                self.part(f"plate_{5 if part >= 0.999 else min(4, int(part * 5))}", cx + i * 21, cy)
        else:
            snap = s.get("snap", 0.0)
            self.loop("energy_fill", cx, cy - 2, t, rate=14, x1=end, alpha=1 - 0.7 * snap)
            self.loop("energy_snap", cx, cy - 2, t, rate=22, x1=end, alpha=snap)
            if 0 < share < 0.995:
                self.loop("energy_front", cx + end - 8, cy - 2, t)
        self.part(f"{name}_frame", px0, py0)

        if low or s.get("healed"):
            self.part("player_glow", x - 8, y - 8, tint=(150, 226, 96) if s.get("healed") else RED, alpha=0.45 + 0.55 * pulse)
        self.part("player_back", x, y)
        hx, hy, hw, hh = hud.HEALTH
        fill, trail = hw * s["health"], hw * max(s["health"], s.get("trail", 0))
        if trail > fill:
            self.loop("health_trail", x + hx, y + hy, t, 4, 3.5, x0=fill, x1=trail)
        self.loop("health_fill", x + hx, y + hy, t, rate=10 if low else 6, x1=fill)
        if 0 < s["health"] < 0.985:
            self.loop("health_front", x + hx + fill - 5, y + hy, t)
        if low:
            self.part("health_cracks", x + hx, y + hy, alpha=0.4 + 0.6 * (1 - s["health"] / 0.35))
        ox, oy, ow, oh = hud.ORB
        self.loop("xp_fill", x + ox, y + oy, t, rate=5, y0=oh * (1 - s["xp"]))
        self.part("player_frame", x, y)

        mid = x + hx + hw // 2
        now = str(round(s["hp"] * s["health"]))
        left = mid - (font.measure(self.a.fonts, "Bold", now) + 5 + font.measure(self.a.fonts, "Text", f"/ {s['hp']}")) // 2
        w = self.text(now, left, y + hy + 4, colour=(255, 186, 160) if low else (255, 250, 236))
        self.text(f"/ {s['hp']}", left + w + 5, y + hy + 4, "Text", (236, 196, 180))
        self.text(str(round(share * whole)), cx + rw // 2, cy + 3, colour=(255, 150, 130) if s.get("short") else (255, 250, 236), align="centre")
        self.text(str(s["level"]), x + hud.CENTRE[0] + 1, y + hud.CENTRE[1] - 8, "Title", align="centre")
        gx, gy = x + 211, y + 35
        self.part("gold_back", gx - 2, gy - 1)
        self.old("item_Gold_16", gx, gy)
        self.text(s["gold"], gx + 18, gy + 4, colour=(240, 200, 116))

    def slot(self, x, y, state, rarity="Common", look=None, spell=None, cost=0, kind="Mana", level=0, remaining=0.0):
        self.old("wandslot_back", x + 5, y + 5)
        if state in ("locked", "empty"):
            self.old("wandslot_lock" if state == "locked" else "wand_ghost", x + 5, y + 5)
            self.part("slot_Locked" if state == "locked" else "slot_Empty", x, y)
            if level:
                self.text(f"Lv {level}", x + 25, y + 33, "Text", MUTED, "centre")
            return
        weak = state in ("plain", "short")
        self.wand(look, x + 5, y + 5, 40, 0.0 if weak else 0.9, (150, 140, 146) if weak else (255, 255, 255))
        if remaining:
            self.old(f"sweep40_{int(np.ceil(remaining * 32))}", x + 5, y + 5)
        self.part(f"slot_{rarity}", x, y)
        icon = f"spell_{spell}_16"
        self.old(icon if icon in self.a.places else "generic_{Element}_{Shape}_16".format(**SPELL_ROWS[spell]), x + 1, y + 1)
        self.price(x + 44, y + 32, state, cost, kind)

    def price(self, right, y, state, cost, kind):
        if state == "plain":
            self.text("plain", right, y, "Text", (214, 190, 172), "right")
        elif cost:
            self.text(str(cost), right, y, colour=RED if state == "short" else COLOURS[kind], align="right")

    def sworn(self, x, y, s):
        """RPGHudPaint::DrawSworn. The first place, 78 by 78."""
        oath, state, fervour, danger = s.get("oath"), s.get("state", "None"), s.get("fervour", 0), s.get("danger", 0.0)
        colour = tuple(int(c) for c in np.clip(np.array(hud.to_srgb_ints(OATHS[oath]["Color"])), 0, 255)) if oath else (255, 255, 255)
        broken = state == "Broken"
        steps = 0 if broken or not oath else fervour
        if state == "Warning":
            self.part("seal_glow", x - 10, y - 10, tint=(255, 70, 40), alpha=0.35 + 0.6 * danger)
        elif steps >= 1:
            self.part("seal_glow", x - 10, y - 10, tint=colour, alpha=(0.0, 0.25, 0.5, 0.95)[int(steps)])
        self.part("seal_back", x + 13, y + 13)
        if steps >= 1:
            self.part("seal_light", x + 13, y + 13, tint=colour, alpha=(0.0, 0.35, 0.6, 1.0)[int(steps)])
        self.part("seal_broken" if broken else "seal", x, y)
        if not broken and oath:
            for i in range(hud.BEADS):
                if i < round(steps * 10):
                    a = hud.bead_angle(i)
                    bx, by = x + round(hud.SEAL_CENTRE + 30.6 * np.cos(a)) - 5, y + round(hud.SEAL_CENTRE + 30.6 * np.sin(a)) - 5
                    self.part(f"bead_{i}", bx, by, tint=colour)
                    self.part(f"ember_{i}", bx, by, alpha=0.55 + 0.4 * np.sin(i * 1.3 + s["time"] * 5))
        if state == "Warning":
            self.part("seal_cracks", x, y, alpha=0.35 + 0.65 * danger)
        weak = s.get("pay") in ("plain", "short")
        self.wand(s["look"], x + 11, y + 11, 56, 0.0 if weak else 0.9, (150, 140, 146) if weak else (255, 255, 255))
        if oath:
            self.part(f"oath_{oath}{'_broken' if broken else ''}", x - 1, y - 1)
        self.price(x + 66, y + 57, s.get("pay", "ready"), s.get("cost", 0), s["kind"])
        if oath and s.get("words", True):
            row = OATHS[oath]
            self.part("words_back", x - 204, y + 19)
            tone = (176, 160, 156) if broken else RED if state == "Warning" else tuple(int(0.5 * c + 127) for c in colour)
            width = min(196, x - 16)
            line = "Broken until the next fight" if broken else row["RuleText"] if state == "Warning" or not steps else row["PowerText"] if steps >= 3 else f"Kept in {s.get('kept', 1)} of 3 fights"
            lines = [(t, "Bold", tone) for t in wrap(self.a.fonts, row["Words"], width, "Bold")]
            lines += [(t, "Text", (255, 190, 170) if state == "Warning" else MUTED) for t in wrap(self.a.fonts, line, width, "Text")]
            for i, (t, cut, colour) in enumerate(lines):
                self.text(t, x - 8, y + 41 - len(lines) * 7 + i * 14, cut, colour, "right")

    def toolbar(self, s):
        """The sworn weapon, five more, and the two potions at the right end."""
        whole = hud.SEAL + 4 + 5 * 53 - 3 + 12 + 36 + 4 + 36
        left, top = self.w // 2 - whole // 2, self.h - 90
        for i, slot in enumerate(s["belt"]):
            sx = left + hud.SEAL + 4 + i * 53
            self.slot(sx, top + 26, kind=s["kind"], **slot)
            self.key(("mouse_right", "Q", "E", "R", "F")[i], sx + 25, top + 68)
        px1 = left + hud.SEAL + 4 + 5 * 53 - 3 + 12
        for i, (icon, count, key) in enumerate((("HealthPotion", "x5", "H"), (s["kind"] + "Potion", "x3", "G"))):
            sx = px1 + i * 40
            self.old("slot_back", sx + 2, top + 42), self.old(f"item_{icon}_32", sx + 2, top + 42)
            self.part("potion_on", sx, top + 40)
            self.text(count, sx + 33, top + 57, align="right")
            self.key(key, sx + 18, top + 68)
        self.sworn(left, top, s)
        self.key("mouse_left", left + 39, top + 70)

    def boss(self, t, share=0.62, trail=0.7):
        length = min(17, max(6, (self.w - 640) // 16)) * 16
        x, y, mid = self.w // 2 - length // 2, 30, self.w // 2
        self.part("boss_left", x - hud.BOSS_CAP, y), self.part("boss_right", x + length, y)
        for i in range(0, length, 16):
            self.part("boss_mid", x + i, y)
        back = np.full((hud.BOSS_HIGH * self.k, length * self.k, 4), (16, 5, 9, 255), np.uint8)
        px.paste(self.c, back, x * self.k, (y + 8) * self.k)
        self.part("boss_trail", x, y + 8, x0=length * share, x1=length * trail)
        self.loop("boss_fill", x, y + 8, t, 4, 3, x1=length * share)
        self.loop("boss_front", x + length * share - 5, y + 8, t, 4, 3.5)
        self.part("boss_glass", x, y + 8, x1=length)
        self.part("boss_crest", mid - 46, y - 27)
        self.text("Malgrave, the Red Revenant", mid, y + 30, align="centre")

    def foe(self, name, x, y, share, trail):
        w, h = hud.FOES[name]
        self.part(f"{name}_back", x + 7, y + 3), self.part(f"{name}_trail", x + 7, y + 3, x0=w * share, x1=w * trail)
        self.part(f"{name}_fill", x + 7, y + 3, x1=w * share), self.part(f"{name}_frame", x, y)


SPELLS = {"Mage": [("StaffTwig", "Arcane", "ArcaneBolt", 2), ("WandCandle", "Fire", "Fireball", 18), ("StaffIcicle", "Frost", "FrostNova", 21), ("WandThurible", "Fire", "MeteorStorm", 55), ("StaffSpine", "Lightning", "ChainLightning", 20)],
          "Warrior": [("SwordDoorstop", "Physical", "WideCleave", 0), ("SwordHeadstone", "Physical", "Gravestone", 16), ("SwordWeathervane", "Lightning", "StormVane", 24), ("SwordPoker", "Fire", "CrematorsSweep", 12), ("SwordHeirloom", "Void", "ReturnedHeirloom", 14)],
          "Guardian": [("ShieldPotlid", "Physical", "CarvingLesson", 0), ("ShieldTombdoor", "Physical", "NobodyHome", 0), ("ShieldDoorman", "Arcane", "FirmRefusal", 8), ("ShieldCellar", "Frost", "IceCellar", 14), ("ShieldRam", "Fire", "BurningHearse", 14)],
          "Assassin": [("DaggerSpoons", "Physical", "SpoonFlurry", 6), ("DaggerLetters", "Physical", "SpecialDelivery", 18), ("DaggerNeedles", "Physical", "EmbalmersStitch", 22), ("DaggerIcicles", "Frost", "MeltingEvidence", 22), ("DaggerRegret", "Nature", "ApothecarysDose", 14)]}
CLASSES = {"Mage": ("Mana", 118, 166), "Warrior": ("Fury", 104, 206), "Guardian": ("Resolve", 104, 196), "Assassin": ("Energy", 130, 152)}
STATES = [dict(health=1.0, pool=1.0, xp=0.62), dict(health=0.55, trail=0.74, pool=0.5, xp=0.3), dict(health=0.16, pool=0.0, xp=0.85, pulse=0.8)]


def state_of(hero, at, **more):
    kind, most, hp = CLASSES[hero]
    s = dict(kind=kind, most=most, hp=hp, level=(7, 4, 2)[at], gold=("12,540", "1,285", "28")[at], time=0.9 + at * 1.37, **STATES[at]) | more
    plain = kind in ("Fury", "Resolve")
    pay = lambda cost: "ready" if s["pool"] * most >= cost else "plain" if plain else "short"
    first, *rest = SPELLS[hero]
    s["look"], s["cost"], s["pay"] = first[:2], first[3], pay(first[3])
    rarities = ("Uncommon", "Rare", "Epic", "Legendary")
    s["belt"] = [dict(state=pay(c), rarity=rarities[i], look=(d, e), spell=sp, cost=c, remaining=0.45 if i == 2 and at == 1 else 0.0) for i, (d, e, sp, c) in enumerate(rest)] + [dict(state="locked", level=5)]
    return s


def clean(picture):
    """The HUD of the old pictures is painted over with what lies next to it."""
    a = np.asarray(picture.convert("RGB")).copy()
    h, w = a.shape[:2]
    u = h / 1080
    block = lambda x0, y0, x1, y1, dx, dy: a.__setitem__((slice(int(y0 * u), int(y1 * u)), slice(int(x0 * u), int(x1 * u))), a[int((y0 + dy) * u):int((y1 + dy) * u), int((x0 + dx) * u):int((x1 + dx) * u)][:int(y1 * u) - int(y0 * u), :int(x1 * u) - int(x0 * u)])
    block(0, 10, 520, 125, 0, 130)
    block(530, 940, 1400, 1080, 0, -150)
    return Image.fromarray(a)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pictures", type=Path)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "preview")
    parser.add_argument("--sheet", action="store_true", help="only the sheet of all classes and states")
    args = parser.parse_args()
    atlas = mockup.Atlas()
    load = lambda hero, pose="3-attack": clean(Image.open(args.pictures / f"{hero}-{pose}.png"))

    # Every class in a row: full, half and empty, each cut out of a whole screen at its real size.
    oaths = [[dict(), dict(), dict()], [dict(oath="NoRetreat", state="Kept", fervour=3, kept=2), dict(oath="StrongestFirst", state="Warning", fervour=1.6, danger=0.8), dict(oath="NoHealing", state="Broken")],
             [dict(), dict(oath="NoRest", state="Kept", fervour=1.4), dict()], [dict(oath="ThreeWounds", state="Waiting"), dict(), dict()]]
    tile_w, tile_h = 1300, 148 + 200
    sheet = Image.new("RGB", (tile_w * 3, tile_h * 4))
    for row, hero in enumerate(CLASSES):
        picture = load(hero)
        for column in range(3):
            screen = Screen(atlas, picture, 2)
            s = state_of(hero, column, **oaths[row][column])
            screen.player(s), screen.toolbar(s)
            whole = Image.fromarray(screen.c[..., :3])
            sheet.paste(whole.crop((0, 0, tile_w, 148)), (column * tile_w, row * tile_h))
            sheet.paste(whole.crop((120, 880, 120 + tile_w, 1080)), (column * tile_w, row * tile_h + 148))
    args.out.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out / "hud_classes.png")
    if args.sheet:
        return
    for name, size in (("1080", (1920, 1080)), ("1440", (2560, 1440))):
        picture = load("Warrior").resize(size, Image.LANCZOS)
        screen = Screen(atlas, picture, {1080: 2, 1440: 3}[size[1]])
        s = state_of("Warrior", 1, oath="NoRetreat", state="Kept", fervour=2.4, kept=2)
        screen.player(s), screen.toolbar(s), screen.boss(1.0)
        for kind, x, y, share, trail in (("foe", 0.2, 0.55, 0.6, 0.8), ("elite", 0.4, 0.31, 0.35, 0.35), ("foe", 0.66, 0.66, 0.2, 0.5)):
            screen.foe(kind, int(screen.w * x), int(screen.h * y), share, trail)
        Image.fromarray(screen.c[..., :3]).save(args.out / f"hud_fight_{name}.png")


if __name__ == "__main__":
    main()
