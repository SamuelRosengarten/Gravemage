"""The screens of the altarpiece over pictures of the game, without the engine. Called by mock.py:

    python Tools/UI/mock.py D:/Games/Gravemage/Saved/Test <out folder> character map tree altarhud --height 2160

Repeats the layouts of SRPGAltar.cpp, SRPGInventoryPanel.cpp, SRPGWorldMapScreen.cpp, SRPGUpgradeScreen.cpp and RPGHudPaint.cpp with the
sheets of make_altar.py: change both together.
"""

import json
from functools import lru_cache

import numpy as np
from PIL import Image, ImageFilter

import altar
import letters
import mock

CREAM, MUTED, OFF, GOLD, RED, GREEN = mock.CREAM, mock.MUTED, mock.OFF, mock.GOLD, (255, 110, 88), (158, 222, 108)
RARITY = mock.RARITY
K = 4


@lru_cache(None)
def sheets():
    data = json.loads((mock.UI / "altar.json").read_text())
    return [Image.open(mock.UI / f"altar_{i}.png").convert("RGBA") for i in range(data["Sheets"])], {r[0]: r[1:] for r in data["Sprites"]}


class Altar(mock.Screen):
    """Draws like FRPGAltarPainter."""

    def part_of(self, name):
        pictures, places = sheets()
        at, x, y, w, h = places[name]
        return pictures[at], x, y, w, h

    def wood(self, name, x, y, scale=1.0, tint=mock.WHITE, alpha=1.0, cut=None):
        """cut: a part of the sprite in units, as x0, y0, x1, y1."""
        picture, px, py, pw, ph = self.part_of(name)
        x0, y0, x1, y1 = cut or (0, 0, pw / K, ph / K)
        self.put(picture, (px + x0 * K, py + y0 * K, px + x1 * K, py + y1 * K), x + x0 * scale, y + y0 * scale, (x1 - x0) * scale, (y1 - y0) * scale, tint, alpha)

    def nine_of(self, name, x, y, w, h, b, tint=mock.WHITE, alpha=1.0, pad=0, scale=1.0):
        """Cut into nine. pad is room around the sprite that lies outside of the area."""
        picture, px, py, pw, ph = self.part_of(name)
        uw, uh = pw / K, ph / K
        b_ = b * scale
        x, y, w, h = x - pad * scale, y - pad * scale, w + 2 * pad * scale, h + 2 * pad * scale
        for (a0, a1), (c0, c1) in zip(((0, b), (b, uh - b), (uh - b, uh)), ((0, b_), (b_, h - b_), (h - b_, h))):
            for (b0, b1), (d0, d1) in zip(((0, b), (b, uw - b), (uw - b, uw)), ((0, b_), (b_, w - b_), (w - b_, w))):
                self.put(picture, (px + b0 * K, py + a0 * K, px + b1 * K, py + a1 * K), x + d0, y + c0, d1 - d0, c1 - c0, tint, alpha)

    def boards(self, x0, y0, x1, y1, dark=1.0):
        """The wood behind words, where it lies on the whole screen."""
        picture = Image.open(mock.UI / "altar_boards.jpg").convert("RGBA")
        k = picture.width / self.w
        self.put(picture, (x0 * k, y0 * k, x1 * k, y1 * k), x0, y0, x1 - x0, y1 - y0, tuple(round(255 * dark) for _ in range(3)))

    def light(self, x, y, size, colour, alpha):
        picture, px, py, pw, ph = self.part_of("halo")
        x0, y0, n = round((x - size) * self.k), round((y - size) * self.k), round(2 * size * self.k)
        glow = np.asarray(picture.crop((px, py, px + pw, py + ph)).resize((n, n), Image.Resampling.BILINEAR)).astype(np.float32)[..., 3] / 255 * alpha
        a, b, c, d = max(0, x0), max(0, y0), min(self.c.width, x0 + n), min(self.c.height, y0 + n)
        if c <= a or d <= b:
            return
        ground = np.asarray(self.c.crop((a, b, c, d))).astype(np.float32)
        m = np.clip(glow[b - y0:d - y0, a - x0:c - x0, None], 0, 1)
        ground[..., :3] = ground[..., :3] * (1 - m) + m * np.array(colour, np.float32)
        self.c.paste(Image.fromarray(np.uint8(ground)), (a, b))

    def soot(self, x, y, w, alpha=1.0):
        """Behind a line of letters whose middle is at y + 4."""
        picture, px, py, pw, ph = self.part_of("soot")
        self.put(picture, (px, py, px + pw, py + ph), x - w / 2, y - 8, w, 24, mock.WHITE, alpha)

    # Parts

    def frame(self, chosen, hints):
        for name, x, y in (("wing_left", 0, 60), ("wing_right", 916, 60), ("foot_left", 44, 506), ("foot_right", 480, 506), ("lintel_left", 0, 0), ("lintel_tabs", 236, 0), ("lintel_right", 724, 0)):
            self.wood(name, x, y)
        for i, name in enumerate(altar.TABS):
            x = altar.tab_middle(i)
            if name == chosen:
                self.wood(f"tab_{name}", x - 51, 0)
                self.light(x, 36, 60, (255, 110, 30), 0.16)
            self.text(name, x, 27.5, "Title", CREAM if name == chosen else (168, 150, 134), "centre")
        self.key("Tab", 741, 15)
        for x, high, r in ((5, 40, 4.1), (14, 27, 3.6), (23, 15, 3.0), (955, 40, 4.1), (946, 27, 3.6), (937, 15, 3.0)):
            foot = altar.FOOT + 12 + (2 if high == 27 else 0)
            top = foot - high - r * 0.4
            self.wood(f"flame_{int(x) % 8}", x - 5.0 * r / 4, top - 17.5 * r / 4, r / 4 * 0.95)
            self.light(x, top - 5, 26 * r / 4, (255, 130, 40), 0.20)
        self.hints(hints)

    def hints(self, entries, y=522):
        """In the middle of the foot."""
        cut, gap, room = "Text", 5, 22
        width = lambda key: 11 if key.startswith("mouse") else max(15, int(np.ceil(self.measure(key, "Bold"))) + 9)
        whole = sum(width(k) + gap + self.measure(t, cut) + room for k, t in entries) - room
        x = self.w / 2 - whole / 2
        for key, text in entries:
            self.key(key, x + width(key) / 2, y)
            x += width(key) + gap
            self.text(text, x, y + 3, cut, MUTED)
            x += self.measure(text, cut) + room

    def slot_at(self, x, y, rarity="Empty", item=None, size=46, hover=False, chosen=False, count=0, weapon=None, emblem=None, ghost=None):
        """x and y are the corner of the slot itself."""
        big = size > 46
        whole = altar.SLOT if big else altar.CELL
        scale = size / whole
        self.wood(("slot_" if big else "cell_") + rarity, x - altar.ROOM / 2 * scale, y - altar.ROOM / 2 * scale, scale)
        room = size * 0.12
        if ghost:
            self.sprite("ghost_" + ghost, x + room, y + room, size - 2 * room, size - 2 * room, on="panel_atlas", alpha=0.8)
        if item:
            self.sprite("loot_" + item, x + room, y + room, size - 2 * room, size - 2 * room)
        if weapon:
            self.sprite("wand_" + weapon, x + room * 0.8, y + room * 0.8, size - 1.6 * room, size - 1.6 * room)
        if emblem:
            self.sprite(emblem, x + 2, y + 2, 13, 13)
        if count > 1:
            self.text(str(count), x + size - 7, y + size - 16, "Bold", CREAM, "right")
        if hover or chosen:
            s = (size + 10) / 40
            self.wood("claws_gold" if chosen else "claws", x + size / 2 - 24 * s, y + size / 2 - 24 * s, s)

    def press(self, x, y, w, h, label, state="button"):
        picture, px, py, pw, ph = self.part_of(state)
        scale = h / altar.BUTTON[1]
        uw, uh, b = pw / K, ph / K, 26
        for (b0, b1), (d0, d1) in zip(((0, b), (b, uw - b), (uw - b, uw)), ((0, b * scale), (b * scale, w + 12 * scale - b * scale), (w + 12 * scale - b * scale, w + 12 * scale))):
            self.put(picture, (px + b0 * K, py, px + b1 * K, py + ph), x - 6 * scale + d0, y - 6 * scale, d1 - d0, uh * scale)
        self.text(label, x + w / 2, y + h / 2 - 5, "Name", OFF if state == "button_off" else CREAM, "centre")

    def card(self, x, y, w, h, colour=None):
        self.nine_of("shade", x - 14, y - 10, w + 28, h + 30, 24)
        self.nine_of("card", x, y, w, h, 22)

    def slip(self, x, y, w, h):
        """Parchment. What stands on it is written with ink()."""
        self.nine_of("shade", x - 12, y - 8, w + 24, h + 26, 24)
        self.nine_of("slip", x, y, w, h, 34)

    def ink(self, text, x, y, cut="Text", colour=(44, 24, 18), align="left", alpha=1.0):
        letters.write(self.c, text, x, y, cut, colour, self.k, align, alpha, edged=False)

    def inked(self, text, x, y, width, cut="Text", colour=(70, 44, 32), align="left"):
        for line in letters.wrap(text, cut, width, self.k):
            self.ink(line, x, y, cut, colour, align)
            y += letters.CUTS[cut][4]
        return y

    def divide(self, x, y, w=200):
        s = w / 200
        self.wood("divider", x - w / 2, y - 10 * s, s)

    def tie(self, a, b, colour=(188, 184, 196), alpha=0.8):
        """A silver thread from a slot to where a thing is worn."""
        self.line([a, b], (8, 6, 10), 7, 0.55)
        self.line([a, b], colour, 3, alpha)
        for (x, y), n in ((b, 2.2), (a, 1.4)):
            self.light(x, y, n * 4, colour, 0.5)
            self.line([(x - n, y), (x, y - n), (x + n, y), (x, y + n), (x - n, y)], colour, 3)


def dimmed(path, height):
    picture = Image.open(path).convert("RGB").resize((height * 16 // 9, height), Image.Resampling.LANCZOS)
    return picture


# --- the character ----------------------------------------------------------------------------------------------------------

BAG = ["SwordVerdict", "HatEyes", "RobeApprentice", "HatMushroom", "RingHourglass", "RobeExecutioner", "SwordHeadsman", "HealthPotionMedium", "MatBeatingHeart", "RingFinger", "RobeHide", "SwordToll",
       "HatBucket", "MatBottledLastWords", "HatPrismHalo", "RobeBandage", "MatKnuckleBones"]
GROUPS = (("Lives", (("Health", "165", "+40"), ("Fury", "110", ""), ("Regeneration", "8", ""), ("Armor", "27", "+10"))),
          ("Strikes", (("Power", "100%", ""), ("Critical", "9%", ""), ("Critical harm", "175%", "+25%"), ("Haste", "0%", ""))),
          ("Moves", (("Speed", "550", ""), ("Luck", "0%", ""))))
# On parchment the colours of worth are inks
INKS = {"Common": (64, 52, 46), "Uncommon": (30, 82, 34), "Rare": (28, 56, 120), "Epic": (92, 30, 120), "Legendary": (150, 70, 10)}
GOOD, BAD, INK, PALE = (34, 92, 30), (150, 24, 18), (40, 22, 16), (84, 54, 38)


def character(shots, height):
    k = height / 540
    hero = Image.open(shots / "ui4k/6-bag.png").convert("RGB").crop((0, 0, 1560, 2160))
    n = 0.91 * height / 2160
    hero = hero.resize((round(hero.width * n), round(hero.height * n)), Image.Resampling.LANCZOS)
    ground = Image.new("RGB", (height * 16 // 9, height), (6, 6, 10))
    ground.paste(hero, (round(18 * k), round(60 * k)))
    s = Altar(ground, k)
    # A cold light from above and the warmth of the candles below
    s.light(216, 120, 210, (70, 84, 130), 0.20), s.light(38, 480, 120, (255, 120, 40), 0.20), s.light(394, 480, 120, (255, 120, 40), 0.20)
    s.boards(404, 50, 936, 514)
    s.nine_of("shade", 388, 30, 34, 500, 16, alpha=0.9)
    ax, ay = 24, 50
    s.wood("arch_left", ax, ay + 222), s.wood("arch_right", ax + 350, ay + 222), s.wood("arch_top", ax, ay)
    for x in (ax + 14, ax + 370):
        s.wood("flame_3", x - 5, ay + 464 - 24 - 13 - 19, 0.9), s.light(x, ay + 420, 34, (255, 130, 40), 0.3)
    # Where things are worn
    worn = (("HatSkull", "Rare", 318, 126, (246, 152)), ("RobeQuilt", "Uncommon", 318, 224, (292, 262)), (None, "Empty", 318, 322, (296, 340)), ("SwordHeadstone", "Common", 48, 300, (136, 318)))
    for name, kind, x, y, at in worn:
        s.tie((x if x > 200 else x + 56, y + 28), at, alpha=0.75 if name else 0.35)
    for name, kind, x, y, at in worn:
        weapon = name == "SwordHeadstone"
        s.slot_at(x, y, kind, item=None if weapon else name, weapon=name if weapon else None, size=56, emblem="generic_Physical_Slam" if weapon else None, ghost=None if name else "Ring")
        for i, line in enumerate(letters.wrap(mock.ITEMS[name]["DisplayName"] if name else "No ring", "Text", 76, k)):
            s.text(line, x + 28, y + 62 + i * 12, "Text", RARITY[kind] if name else OFF, "centre")
    s.soot(216, 482, 250)
    s.text("Warrior", 216, 474, "Title", CREAM, "centre"), s.text("Level 7", 216, 497, "Text", MUTED, "centre")
    # The bag
    x0, x1 = 420, 926
    s.text("Bag of Regrettable Things", x0, 65, "Title", mock.TITLE)
    s.text("1,522", x1, 71, "Name", GOLD, "right"), s.text("gold", x1 - 6 - s.measure("1,522", "Name"), 72, "Text", MUTED, "right")
    for i in range(40):
        x, y = x0 + i % 10 * 51, 90 + i // 10 * 50
        row = mock.ITEMS[BAG[i]] if i < len(BAG) else None
        if row and row["Type"] == "Staff":
            s.slot_at(x, y, row["Rarity"], weapon=BAG[i], emblem=("spell_ArcaneBolt", "generic_Fire_Slam", "generic_Void_Whirl")[i % 3])
        else:
            s.slot_at(x, y, row["Rarity"] if row else "Empty", item=BAG[i] if row else None, count=2 + i % 5 if row and row["Type"] in ("Material", "Potion") else 0, hover=i == 5)
    # What lies under the hand, on parchment, with both columns at once
    row = mock.ITEMS["RobeExecutioner"]
    x, y, w, h = x0 - 4, 292, 322, 216
    s.slip(x, y, w, h)
    s.slot_at(x + 20, y + 24, row["Rarity"], item="RobeExecutioner", size=78)
    s.ink(row["DisplayName"], x + 112, y + 26, "Title", INKS[row["Rarity"]])
    s.ink(f"{row['Rarity']} robe", x + 112, y + 50, "Text", PALE)
    s.inked(row["Description"], x + 112, y + 67, w - 136, "Text", INK)
    left, a, b, c = x + 24, x + 166, x + 226, x + 292
    top = y + 118
    s.ink("worn", a, top, "Text", PALE, "right"), s.ink("this", b, top, "Text", PALE, "right")
    s.line([(left, top + 13), (c, top + 13)], (92, 60, 42), 2, 0.7)
    for i, (what, now, new, change) in enumerate((("Health", "25", "65", "+40"), ("Armor", "6", "16", "+10"), ("Critical harm", "0%", "25%", "+25%"))):
        ry = top + 20 + i * 18
        good = change[0] == "+"
        s.ink(what, left, ry + 1, "Text", INK), s.ink(now, a, ry, "Name", PALE, "right"), s.ink(new, b, ry, "Name", INK, "right"), s.ink(change, c, ry, "Name", GOOD if good else BAD, "right")
        s.sprite("up" if good else "down", c - s.measure(change, "Name") - 13, ry + 3, on="panel_atlas", tint=GOOD if good else BAD)
    s.ink("Sells for 250 gold", left, y + h - 25, "Text", PALE)
    s.wood(f"seal_{row['Rarity']}", x + w - 38, y - 6)
    # The numbers of the hero, in one column
    x, y, w, h = 746, 296, 180, 208
    s.nine_of("page", x, y, w, h, 32, scale=0.62)
    ry = y + 15
    for g, (name, rows) in enumerate(GROUPS):
        if g:
            s.divide(x + w / 2, ry + 1, 140)
            ry += 11
        for what, value, new in rows:
            good = new[:1] == "+"
            s.text(what, x + 16, ry, "Text", MUTED), s.text(value, x + 126, ry - 1, "Name" if False else "Bold", CREAM, "right")
            if new:
                s.text(new, x + w - 16, ry, "Bold", GREEN if good else RED, "right")
            ry += 16.4
    s.frame("Character", (("mouse_left", "Wear, or drag onto yourself"), ("Del", "Sell"), ("K", "Forge"), ("Esc", "Close")))
    return s.c


# --- the map ----------------------------------------------------------------------------------------------------------------

# Where the sheet lies: a little larger than the window in the frame, so that it runs on behind the wood
MAP = (48, 39, 864, 486)
HOLDS = (("Blackwood", "HollowGrandfather", "The Hollow Grandfather", "The Blackwood", "freed"), ("RedFord", "Broodmother", "The Broodmother", "The Red Ford", "open"),
         ("GallowsGate", "Gatekeeper", "The Gatekeeper", "The Gallows Gate", "open"), ("Courtyard", "IronRevenant", "Malgrave, the Red Revenant", "The Red Courtyard", "open"),
         ("BloodAltar", "BloodWeaver", "Seraphine, the Blood Weaver", "The Blood Altar", "locked"))


@lru_cache(None)
def world_pictures():
    whole = Image.new("RGB", (3840, 2160))
    for i in (3, 2, 1, 0):
        tile = Image.open(mock.UI / f"map_BloodForest_{i}.jpg").convert("RGB")
        whole.paste(tile, (3840 - tile.width if i % 2 else 0, 2160 - tile.height if i // 2 else 0))
    return whole, Image.open(mock.UI / "map_BloodForest_wood.jpg").convert("RGB")


def seen_mask(places, size):
    """Cells of FRPGMapGrid that were seen, softened as the mesh of the game does it."""
    import make_world_map as world
    grid = np.zeros((36, 64), np.float32)
    for x, y, r in places:
        u, v = world.at(x, y)
        jj, ii = np.mgrid[0:36, 0:64]
        grid[np.hypot((ii + 0.5) * 15 - u, (jj + 0.5) * 15 - v) < r] = 1
    mask = np.asarray(Image.fromarray(np.uint8(grid * 255)).resize(size, Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(size[0] / 240))).astype(np.float32)
    # The paint ends before the sheet does
    u, v = np.minimum(np.arange(size[0]), np.arange(size[0])[::-1]) / size[0] * 64, np.minimum(np.arange(size[1]), np.arange(size[1])[::-1]) / size[1] * 36
    return Image.fromarray(np.uint8(mask * np.clip(u / 1.5, 0, 1)[None] * np.clip(v / 1.5, 0, 1)[:, None]))


WALKED = [(300, 200, 60), (1500, 3800, 62), (2600, 6800, 62), (4200, 8900, 66), (5490, 11800, 60), (6000, 14500, 70), (9500, 14900, 70), (12600, 15600, 60), (6900, 18000, 66), (5400, 20600, 66), (5600, 23800, 66),
          (8600, 21500, 60), (12500, 20500, 62), (13500, 24500, 66), (9500, 26500, 62), (8600, 30600, 70), (12600, 30000, 66), (11500, 35000, 62), (11500, 39500, 54)]


def spot_of(place):
    import make_world_map as world
    stage, origin = world.STAGES[place], world.PLACES[place]["At"]
    boss = stage["encounter"].get("boss", {}).get("at") or stage["ritual"][:2]
    return world.at(boss[0] + origin[0], boss[1] + origin[1])


def medal(s, x, y, who, kind, size=1.0, chosen=False):
    n = 28 * size
    s.nine_of("shade", x - n, y - n + 3 * size, 2 * n, 2 * n, 20 * size, alpha=0.9) if size > 0.5 else None
    s.wood("medal_" + ("big" if kind == "big" else "open"), x - n, y - n, size)
    if ("face_" + who) in sheets()[1]:
        m = 15.2 * size
        s.wood("face_" + who, x - m, y - m, m / 20, tint=(110, 104, 112) if kind == "freed" else (150, 140, 160) if kind == "locked" else mock.WHITE)
    if kind in ("locked", "freed"):
        s.wood("over_" + kind, x - n, y - n, size)
    if chosen:
        s.light(x, y, n * 1.5, (255, 170, 60), 0.35)


def map_(shots, height):
    import make_world_map as world
    k = height / 540
    painted, bare = world_pictures()
    size = (round(MAP[2] * k), round(MAP[3] * k))
    land = bare.resize(size, Image.Resampling.LANCZOS)
    land.paste(painted.resize(size, Image.Resampling.LANCZOS), (0, 0), seen_mask(WALKED, size))
    ground = Image.new("RGB", (height * 16 // 9, height), (6, 6, 10))
    s = Altar(ground, k)
    s.boards(0, 0, 960, 540)
    s.c.paste(land, (round(MAP[0] * k), round(MAP[1] * k)))
    for x in (20, 900):
        s.nine_of("shade", x, 40, 40, 490, 18, alpha=0.6)
    s.nine_of("shade", 0, 46, 960, 40, 18, alpha=0.9)
    to = lambda u, v: (MAP[0] + u * 0.9, MAP[1] + v * 0.9)
    # Fires that burn, and the one that is chosen
    for place in world.PLACES.values():
        for fire in place.get("Watchfires", []):
            x, y = to(*world.at(place["At"][0] + fire["At"][0], place["At"][1] + fire["At"][1]))
            if fire["Id"] in ("BlackwoodCamp", "BlackwoodGrove", "RedFordLanding") or (place["Id"] in ("RedFord", "WildsRoad") and fire is place["Watchfires"][0]):
                s.light(x, y, 20, (255, 130, 40), 0.55), s.wood("mark_fire", x - 11, y - 13, 0.68)
                if place["Id"] == "WildsRoad":
                    s.wood("claws_gold", x - 15, y - 16, 0.62)
    x, y = to(*world.at(6900, 21500))
    s.light(x, y, 15, (120, 190, 255), 0.4), s.wood("mark_grave", x - 10, y - 10, 0.62)
    x, y = to(*world.at(12600, 31500))
    s.light(x, y, 16, (255, 190, 80), 0.4), s.wood("mark_event", x - 11, y - 11, 0.7)
    for place, who, name, where, kind in HOLDS:
        x, y = to(*spot_of(place))
        big = place == "RedFord"
        medal(s, x, y, who, kind, 1.25 if big else 0.95)
        s.soot(x, y + (38 if big else 30), s.measure(where, "Name" if big else "Bold") + 50, 0.9)
        s.text(where, x, y + (37 if big else 29), "Name" if big else "Bold", CREAM if kind != "freed" else MUTED, "centre")
    x, y = to(*world.at(5600, 24200))
    s.light(x, y, 26, (255, 236, 200), 0.45)
    arrow, px, py, pw, ph = s.part_of("mark_here")
    turned = arrow.crop((px, py, px + pw, py + ph)).rotate(-52, Image.Resampling.BICUBIC)
    s.put(turned, (0, 0, pw, ph), x - 17, y - 17, 34, 34)
    # What was chosen, on a slip of parchment
    x, y, w, h = 664, 322, 250, 182
    s.slip(x, y, w, h)
    s.ink("The old road", x + w / 2, y + 22, "Title", INK, "centre"), s.ink("A watchfire burns here", x + w / 2, y + 45, "Text", PALE, "centre")
    s.line([(x + 30, y + 61), (x + w - 30, y + 61)], (92, 60, 42), 2, 0.7)
    for i, (kind, text) in enumerate((("own", "1 of 4 seals is broken"),)):
        for j in range(4):
            s.wood("seal_Common" if j else "seal_Legendary", x + w / 2 - 62 + j * 31 - 2, y + 64, 0.85, tint=(255, 90, 80) if j else (120, 110, 110), alpha=1)
    s.ink("1 of 4 seals is broken", x + w / 2, y + 102, "Bold", INK, "centre")
    s.press(x + 24, y + 128, 98, 26, "Travel", "button_hover"), s.press(x + 130, y + 128, 98, 26, "Close")
    s.text("The Blood Forest", 52, 72, "Title", mock.TITLE), s.text("You have seen a third of it.", 52, 94, "Text", MUTED)
    # Signs and what they mean
    x = 44
    s.soot(x + 110, 492, 330, 0.9)
    for name, text in (("mark_fire", "Watchfire"), ("mark_grave", "Your blood"), ("mark_event", "Tonight")):
        s.wood(name, x, 484, 0.62), s.text(text, x + 21, 490, "Text", CREAM)
        x += 30 + s.measure(text)
    s.frame("Map", (("mouse_left", "Choose, and make it your goal"), ("Enter", "Travel"), ("Esc", "Close")))
    return s.c


# --- the fight --------------------------------------------------------------------------------------------------------------

def zoomed(s, zoom):
    return Altar(s.c, s.k, zoom)


def block(s, x, y, hero="Warrior", health=0.72, trail=0.86, pool=0.62, breath=0.7, level=7, sips=((2, 3), (1, 2)), blood=1522, pips=(2, 3)):
    """RPGHudPaint::DrawPlayer. s has four fifths of the size."""
    name, colour = mock.LOOKS[hero]
    hx, hy, hw, hh = altar.HUD_HEALTH
    for bx, by, bw, bh in (altar.HUD_HEALTH, altar.HUD_POOL, altar.HUD_BREATH):
        s.rect(x + bx - 1, y + by - 1, bw + 2, bh + 2, (10, 5, 9), 0.94)
    s.part("health_trail_1", x + hx, y + hy, x0=hw * health, x1=hw * trail), s.part("health_fill_3", x + hx, y + hy, x1=hw * health), s.part("health_front_3", x + hx + hw * health - 5, y + hy)
    px, py, pw, ph = altar.HUD_POOL
    art = {"mana": "mana_fill_2", "fury": "fury_ember_1", "resolve": "mana_fill_2", "energy": "energy_fill_1"}[name]
    s.part(art, x + px, y + py - 4, x1=pw * pool, y0=4, y1=4 + ph)
    if name == "fury":
        s.part("fury_hot_1", x + px, y + py - 4, x1=pw * pool, y0=4, y1=4 + ph, alpha=0.6)
    bx, by, bw, bh = altar.HUD_BREATH
    s.part("stamina_fill_0", x + bx, y + by, x0=bw * breath, x1=bw * 0.85, tint=(255, 230, 140), alpha=0.8), s.part("stamina_fill_2", x + bx, y + by, x1=bw * breath)
    sx, sy = altar.HUD_STONE
    s.part("stone_dead", x + sx - 8, y + sy - 8), s.part(f"stone_{name}", x + sx - 8, y + sy - 8)
    # The seal of the art
    cx, cy = altar.HUD_SEAL
    emblems = Image.open(mock.UI / "class_emblems_x4.png").convert("RGBA")
    i, n = ("Mage", "Warrior", "Guardian", "Assassin", "Summoner", "Reaper", "Ranger", "Alchemist").index(hero), emblems.height
    s.rect(x + cx - 20, y + cy - 20, 40, 40, (16, 9, 14))
    m = 23
    s.put(emblems, (i * n, 0, i * n + n, n), x + cx - m, y + cy - m, 2 * m, 2 * m)
    s.wood("hud", x, y)
    s.part("stone_glow", x + sx - 20, y + sy - 20, tint=colour, alpha=0.5)
    for i in range(pips[1]):   # the charge of the art lies in its beds along the ring
        a = np.radians(altar.HUD_PIPS[i])
        u, v = x + cx + np.cos(a) * (altar.HUD_SEAL_R + 5.5), y + cy + np.sin(a) * (altar.HUD_SEAL_R + 5.5)
        full = i < pips[0]
        if full:
            s.light(u, v, 12, colour, 0.55)
        s.part("pip_on" if full else "pip_off", u - 4.75, v - 5.5, tint=colour if full else mock.WHITE)
    s.part("price_mark", x + px + pw * 0.25 - 4.5, y + py - 4.5)
    now = str(round(250 * health))
    s.text(now, x + hx + hw / 2 - 3, y + hy + 4.5, "Name", (255, 250, 236), "right"), s.text("/ 250", x + hx + hw / 2 + 2, y + hy + 5.5, "Text", (236, 196, 180))
    s.text(str(level), x + altar.HUD_LEVEL[0], y + altar.HUD_LEVEL[1] - 5, "Name", CREAM, "centre")
    s.key("mouse_right", x + sx + 17, y + sy - 7), s.key("Q", x + 56, y + 62)
    # What is carried: both flasks and the blood
    small = zoomed(s, 0.74 * s.k / s.k)
    small.k = s.k * 0.74
    for i, ((have, full), liquid) in enumerate(zip(sips, ("Health", {"mana": "Mana", "fury": "Fury", "resolve": "Resolve", "energy": "Energy"}[name]))):
        fx, fy = (x + 70 + i * 46) / 0.74, (y + 60) / 0.74
        small.part("flask_back", fx, fy), small.part(f"flask_{liquid}_1", fx, fy, y0=14 + 19 * (1 - have / full), y1=36), small.part("flask_front", fx, fy)
        s.text(str(have), x + 94 + i * 46, y + 65, "Name", CREAM, "centre"), s.key("HG"[i], x + 94 + i * 46, y + 77)
    s.soot(x + 190, y + 71, 84, 0.8)
    s.part("blood_drop", x + 166, y + 62), s.text(f"{blood:,}", x + 186, y + 67, "Name", (240, 190, 176))


def small_map(s, me=(6900, 20500), turn=-40, reach=5200):
    import make_world_map as world
    k, R = s.k, 47.5
    cx, cy = s.w - 8 - 65, 6 + 65
    painted, bare = world_pictures()
    mask = seen_mask(WALKED, painted.size)
    sheet = bare.resize(painted.size, Image.Resampling.BILINEAR)
    sheet.paste(painted, (0, 0), mask)
    u, v = world.at(*me)
    half = reach / (world.AREA[3] - world.AREA[1]) * 960
    f = painted.width / 960
    n = round(2 * R * k)
    part = sheet.resize((n, n), Image.Resampling.BICUBIC, box=((u - half) * f, (v - half) * f, (u + half) * f, (v + half) * f))
    a = np.linspace(-1, 1, n)
    d = np.hypot(*np.meshgrid(a, a))
    light = np.asarray(part).astype(np.float32) * (1.0 * (1 - 0.45 * np.clip(d, 0, 1) ** 4))[..., None]
    part = Image.fromarray(np.uint8(np.clip(light, 0, 255)))
    s.c.paste(part, (round((cx - R) * k), round((cy - R) * k)), Image.fromarray(np.uint8(np.clip((1 - d) * n / 2, 0, 1) * 255)))

    def find(x, y, rim=6.0):
        p, q = world.at(x, y)
        p, q = (p - u) / half * R, (q - v) / half * R
        far = np.hypot(p, q)
        inside = far <= R - rim
        return (cx + p, cy + q, True) if inside else (cx + p * (R + 2.5) / far, cy + q * (R + 2.5) / far, False)

    for name, (x, y) in (("mark_fire", (5600, 18400)), ("mark_grave", (8600, 22500)), ("mark_event", (9800, 18200))):
        p, q, _ = find(x, y)
        s.light(p, q, 9, (255, 150, 60) if name != "mark_grave" else (110, 170, 230), 0.5), s.wood(name, p - 8, q - 8.5, 0.5)
    s.wood("window", cx - 65, cy - 65)
    for place, who, name, where, kind in HOLDS:
        if kind == "freed":
            continue
        x, y = spot_of(place)
        origin = world.AREA
        p, q, inside = find(origin[2] - y / 540 * (origin[2] - origin[0]), origin[1] + x / 960 * (origin[3] - origin[1]))
        if not inside:
            turn_ = np.arctan2(q - cy, p - cx) + (0.42 if place == "GallowsGate" else -0.42 if place == "BloodAltar" else 0)
            p, q = cx + np.cos(turn_) * (R + 2.5), cy + np.sin(turn_) * (R + 2.5)
        medal(s, p, q, who, kind, 0.55 if place == "RedFord" else 0.42)
    arrow, px, py, pw, ph = s.part_of("mark_here")
    s.put(arrow.crop((px, py, px + pw, py + ph)).rotate(turn, Image.Resampling.BICUBIC), (0, 0, pw, ph), cx - 10, cy - 10, 20, 20)
    s.soot(cx - 2, cy + 73, 150, 0.9)
    s.text("The Red Ford", cx, cy + 71, "Name", CREAM, "centre"), s.text("60 m, level 5", cx, cy + 86, "Text", GOLD, "centre")


def boss_bar(s, name, who, health=0.64, trail=0.72, worn=0.55):
    left, y = s.w / 2 - altar.BOSS[0] / 2, 24
    bx, by, bw, bh = altar.BOSS_BAR
    s.rect(left + bx - 1, y + by - 1, bw + 2, bh + 2, (10, 5, 9), 0.94)
    s.part("boss_trail", left + bx, y + by + 1, x0=bw * health, x1=bw * trail), s.part("boss_fill_1", left + bx, y + by + 1, x1=bw * health), s.part("boss_front_1", left + bx + bw * health - 5, y + by + 1)
    s.wood("boss", left, y)
    medal(s, s.w / 2, y + 10, who, "big", 1.0)
    mock.strain(s, "boss_posture_back", "boss_posture", 288, s.w / 2, y + by + bh + 3, bw * 0.84, worn)
    s.soot(s.w / 2, y + 56, s.measure(name, "Name") + 110)
    s.text(name, s.w / 2, y + 54, "Name", CREAM, "centre")


def hud(shots, height):
    ground = Image.open(shots / "minimap/5-fight.png").convert("RGB")
    mock.patch(ground, (0, 0, 1260, 480), (1290, 40), 60), mock.patch(ground, (3260, 0, 3840, 620), (2600, 40), 60)
    ground = ground.resize((height * 16 // 9, height), Image.Resampling.LANCZOS)
    k = height / 540
    s = Altar(ground, k)
    block(zoomed(s, 0.8), 6, 6)
    small_map(s)
    boss_bar(s, "The Broodmother", "Broodmother")
    mock.feed(s, "loot_RobeHide", "Somebody's Hide", "Rare", s.h - 30), mock.feed(s, "loot_RingTooth", "Ring of a Loose Tooth", "Uncommon", s.h - 52)
    return s.c


# --- the tree ----------------------------------------------------------------------------------------------------------------

TREE_AT = (24, 50)
OWNED = {"Start", "LifeA1", "LifeA2", "DamageA1", "DamageA2", "DamageL1", "DamageN1", "ClassA1", "ClassA2", "ClassN2", "SpeedA1", "DamageR1"}
STATS = ["MaxHealth", "MaxMana", "ManaRegen", "SpellPower", "CritChance", "CritDamage", "CooldownReduction", "MoveSpeed", "Armor", "Luck", "AttackSpeed"]


def tree(shots, height, hero="Warrior"):
    import altar_tree
    k = height / 540
    ground = Image.new("RGB", (height * 16 // 9, height), (6, 6, 10))
    s = Altar(ground, k)
    s.boards(0, 0, 960, 540)
    dry = Image.open(mock.UI / "altar_tree.jpg").convert("RGBA")
    ox, oy = TREE_AT
    s.put(dry, (0, 0, dry.width, dry.height), ox, oy, 680, 464)
    data = json.loads((mock.UI / "altar_tree.json").read_text())
    rows = {r["Id"].split("_")[1]: r for r in json.loads((mock.REPO / "Content/Data/Upgrades.json").read_text(encoding="utf-8-sig")) if r["ClassId"] == hero}
    # Blood along every link between two nodes that are owned
    sap = Image.open(mock.UI / "altar_sap.png").convert("RGBA")
    mask = Image.new("L", (1360, 928))
    from PIL import ImageDraw
    pen = ImageDraw.Draw(mask)
    for link in data["Links"]:
        if link["From"] in OWNED and link["To"] in OWNED and link["To"] in rows and link["From"] in rows:
            pen.line([(v * 2, w * 2) for v, w in zip(link["Line"][::2], link["Line"][1::2])], fill=255, width=22, joint="curve")
    mask = np.asarray(mask.resize(sap.size, Image.Resampling.BILINEAR)).astype(np.float32) / 255
    wet = np.asarray(sap).copy()
    wet[..., 3] = np.uint8(wet[..., 3] * mask)
    s.put(Image.fromarray(wet), (0, 0, *sap.size), ox, oy, 680, 464)
    s.light(ox + 340, oy + 262, 130, (255, 40, 30), 0.14)
    for x, y, w, h in ((20, 40, 30, 490), (20, 46, 690, 26)):
        s.nine_of("shade", x, y, w, h, 14, alpha=0.6)
    atlas = Image.open(mock.UI / "tree_atlas_x4.png").convert("RGBA")

    def icon(index, x, y, size, tint, alpha=1.0):
        column, row = index % 8, 5 + index // 8
        s.put(atlas, (column * 160 + 56, row * 160 + 56, column * 160 + 104, row * 160 + 104), x - size / 2, y - size / 2, size, size, tint, alpha)

    near = set()
    for name, row in rows.items():
        if name not in OWNED and any(l.split("_")[1] in OWNED for l in row["Links"]):
            near.add(name)
    chosen = "DamageN2"
    for name, row in rows.items():
        x, y = data["Places"][name]
        x, y = x + ox, y + oy
        state = "own" if name in OWNED else "near" if name in near else "far"
        if state == "near":
            s.light(x, y, 26, (255, 170, 60), 0.28)
        if state == "own":
            s.light(x, y, 24, (255, 30, 24), 0.20)
        if name == "Start":
            emblems = Image.open(mock.UI / "class_emblems_x4.png").convert("RGBA")
            s.wood("node_Start_own", x - 32, y - 32)
            n = emblems.height
            s.put(emblems, (n, 0, 2 * n, n), x - 21, y - 21, 42, 42)
            continue
        big = row["Kind"] != "Small"
        s.wood(f"node_{row['Kind']}_{state}", x - 32, y - 32)
        tint = {"own": (255, 236, 214), "near": (255, 214, 130), "far": (150, 138, 134)}[state]
        if big or not row["Stats"]:
            n = (34 if row["Kind"] == "Keystone" else 25) if big else 16
            s.wood("bough_" + row["Branch"], x - n / 2, y - n / 2, n / 64, tint=mock.WHITE if state != "far" else (130, 122, 128))
        else:
            stat = list(row["Stats"])[0]
            icon(STATS.index(stat) if stat in STATS else 9, x, y, 13, tint)
        if name == chosen:
            s.wood("claws_gold", x - 27, y - 27, 27 / 24)
    # The three paths of the art
    for i, (x, y) in enumerate(data["Paths"]):
        x, y = x + ox, y + oy
        s.wood("node_Keystone_" + ("own" if i == 1 else "far"), x - 32 * 0.86, y - 32 * 0.86, 0.86)
        s.wood("bough_Class", x - 12, y - 12, 24 / 64, tint=mock.WHITE if i == 1 else (130, 122, 128))
    for branch, name, x, y, points in (("Damage", "Damage", 622, 384, 5), ("Speed", "Speed", 106, 384, 1), ("Class", "Blood Frenzy", 150, 112, 3), ("Life", "Life", 500, 440, 2)):
        s.soot(x, y + 34, 130, 0.7)
        s.wood("bough_" + branch, x - 26, y - 36, 52 / 64, tint=(214, 208, 220))
        s.text(name, x, y + 20, "Title", mock.TITLE, "centre"), s.text(f"{points} grown", x, y + 42, "Text", MUTED, "centre")
    # What is chosen, on parchment
    x, y, w = 712, 58, 218
    row = rows[chosen]
    s.slip(x, y, w, 250)
    s.wood("node_Notable_near", x + w / 2 - 32 * 1.3, y + 2, 1.3), s.wood("bough_Damage", x + w / 2 - 17, y + 26, 34 / 64)
    cy = y + 74
    for line in letters.wrap(row["DisplayName"], "Title", w - 50, k):
        s.ink(line, x + w / 2, cy, "Title", INK, "centre")
        cy += 24
    s.ink("A great node of Damage", x + w / 2, cy, "Text", PALE, "centre")
    s.line([(x + 30, cy + 15), (x + w - 30, cy + 15)], (92, 60, 42), 2, 0.7)
    cy = s.inked(row.get("Text") or "", x + w / 2, cy + 24, w - 54, "Text", INK, "centre")
    s.ink("1 point", x + w / 2, y + 190, "Name", (134, 78, 10), "centre")
    s.press(x + 50, y + 207, w - 100, 28, "Grow it", "button_hover")
    s.nine_of("page", x, 316, w, 188, 32, scale=0.62)
    s.text("3", x + 24, 331, "Title", GOLD), s.text("points to spend", x + 42, 337, "Text", CREAM)
    s.paragraph("One for each level, and one for each new boss.", x + 20, 356, w - 40, "Text", MUTED)
    s.divide(x + w / 2, 394, 150)
    s.text("Near", x + 20, 406, "Text", MUTED)
    for i, (name, cost) in enumerate((("Breaker", 2), ("Thick Blood", 3), ("Red Refill", 3))):
        s.text(name, x + 20, 422 + i * 17, "Bold", CREAM), s.text(f"{cost} points", x + w - 20, 422 + i * 17, "Text", MUTED, "right")
    s.press(x + 50, 474, w - 100, 22, "Cut it back")
    s.frame("Tree", (("mouse_left", "Grow"), ("R", "Cut it back"), ("Esc", "Close")))
    return s.c


SCREENS = {"character": character, "map": map_, "altarhud": hud, "tree": tree}


# --- screens that are no wing -------------------------------------------------------------------------------------------------

def plain_frame(s, title):
    for name, x, y in (("wing_left", 0, 60), ("wing_right", 916, 60), ("foot_left", 44, 506), ("foot_right", 480, 506), ("lintel_plain_left", 0, 0), ("lintel_plain_right", 480, 0)):
        s.wood(name, x, y)
    s.text(title, 480, 24, "Title", CREAM, "centre")
    for x, high, r in ((5, 40, 4.1), (14, 27, 3.6), (23, 15, 3.0), (955, 40, 4.1), (946, 27, 3.6), (937, 15, 3.0)):
        top = altar.FOOT + 12 + (2 if high == 27 else 0) - high - r * 0.4
        s.wood(f"flame_{int(x) % 8}", x - 5.0 * r / 4, top - 17.5 * r / 4, r / 4 * 0.95), s.light(x, top - 5, 26 * r / 4, (255, 130, 40), 0.20)


def door(s, x, y, kind, scale=1.0):
    s.wood("door_" + kind, x - 6 * scale, y - 10 * scale, scale)


def big_part(s, name, x, y, scale):
    z = zoomed(s, 1)
    z.k = s.k * scale
    z.part(name, x / scale, y / scale)


def fire(shots, height):
    """SRPGWatchfireScreen::OnPaint."""
    ground = Image.open(shots / "ui4k/2-fight.png").convert("RGB").resize((height * 16 // 9, height), Image.Resampling.LANCZOS)
    s = Altar(ground, height / 540)
    s.rect(0, 0, 960, 540, (8, 5, 12), 0.62)
    s.light(480, 82, 300, (255, 100, 24), 0.12), s.light(480, 82, 90, (255, 140, 50), 0.3)
    big_part(s, "flame_2", 480 - 27.5, 52, 1.25), big_part(s, "brazier", 480 - 27.5, 52, 1.25)
    for i, (name, sign, scale, note, colour) in enumerate((("Grow stronger", None, 2, "276 blood", mock.BLOOD), ("Tree", "sign_Tree", 1.35, "1 point", GOLD), ("Art", "bough_Class", 0.84, "a choice waits", GOLD), ("Rest", "mark_fire", 1.5, "", GOLD), ("Travel", "sign_Map", 1.35, "", GOLD))):
        x, m = 164 + i * 132, 216 + i * 132
        if i == 0:
            s.light(m, 218, 96, (255, 110, 30), 0.25)
        door(s, x, 128, "lit" if i == 0 else "shut" if i == 4 else "cold")
        if sign is None:
            s.light(m, 216, 34, (255, 92, 72), 0.3), big_part(s, "blood_drop", m - 16, 216 - 20, 2)
        else:
            _, _, _, pw, _ = s.part_of(sign)
            if sign == "mark_fire":
                s.light(m, 212, 36, (255, 130, 40), 0.35)
            s.wood(sign, m - pw / K / 2 * scale, 216 - pw / K / 2 * scale, scale, tint=(76, 71, 79) if i == 4 else mock.WHITE)
        s.soot(m, 289, 150, 0.9)
        s.text(name, m, 283, "Name", OFF if i == 4 else CREAM, "centre"), s.text(note, m, 299, "Bold", colour, "centre")
    s.nine_of("shade", 154, 326, 652, 190, 24), s.nine_of("page", 168, 336, 624, 164, 32, scale=0.62)
    s.text("Level 7", 460, 352, "Title", CREAM, "right"), s.centred("arrow", 480, 361), s.text("Level 8", 500, 352, "Title", GOLD)
    for i, (name, now, more) in enumerate((("Health", "250", "+10"), ("Fury", "136", "+6"), ("Spell power", "118%", "+3%"), ("Critical chance", "6.8%", "+0.3%"), ("Armor", "14", "+1"))):
        at = 188 + (i + 0.5) * 116.8
        s.text(name, at, 386, "Text", MUTED, "centre"), s.text(now, at - 3, 403, "Name", CREAM, "right"), s.text(more, at + 3, 404, "Bold", GREEN)
    s.text("And one point for your tree.", 480, 434, "Text", CREAM, "centre")
    s.part("blood_drop", 190, 464), s.text("1,522", 212, 470, "Name", mock.BLOOD), s.press(670, 462, 104, 26, "Leave")
    plain_frame(s, "The Besiegers' Fire")
    return s.c


def classes(shots, height):
    """SRPGClassScreen::OnPaint."""
    s = Altar(Image.new("RGB", (height * 16 // 9, height), (6, 6, 10)), height / 540)
    s.boards(0, 0, 960, 540)
    rows = json.loads((mock.REPO / "Content/Data/Classes.json").read_text(encoding="utf-8-sig"))
    for i, row in enumerate(rows):
        x, y = 44 + i % 4 * 134, 74 + i // 4 * 210
        m, on = x + 58, i == 2
        if on:
            s.light(m, y + 90, 104, (255, 120, 40), 0.26)
        door(s, x, y, "lit" if on else "cold", 1.12)
        n = 46 * (1.5 if on else 1.42)
        s.wood("emblem_" + row["Id"], m - n / 2, y + 92 - n / 2, n / 46, tint=mock.WHITE if on else (184, 184, 184))
        s.text(row["DisplayName"], m, y + 170, "Name", mock.TITLE if on else CREAM, "centre")
        if i in (1, 2):
            s.text("level 7" if on else "level 12", m, y + 185, "Text", GOLD, "centre")
    row = rows[2]
    s.light(770, 202, 210, tuple(round(255 * row["Color"][c]) for c in "RGB"), 0.22)
    door(s, 770 - 91, 62, "lit", 1.75)
    s.light(770, 212, 84, (255, 170, 90), 0.3)
    s.wood("saint_" + row["Id"], 770 - 48 * 1.3, 240 - 48 * 1.3, 1.3)
    s.slip(612, 312, 316, 196)
    s.ink(row["DisplayName"], 770, 336, "Title", INK, "centre"), s.ink("Hammer and shield" if row["Id"] == "Guardian" else row["Family"], 770, 359, "Bold", PALE, "centre")
    s.line([(652, 374), (888, 374)], (92, 60, 42), 2, 0.7)
    s.inked(row["Description"], 770, 384, 252, "Text", INK, "centre")
    s.press(680, 466, 180, 28, "Continue, level 7", "button_hover"), s.press(44, 484, 96, 24, "Back")
    s.text("Your class decides your weapons. Each class has a save of its own.", 306, 491, "Text", MUTED, "centre")
    plain_frame(s, "Choose your class")
    return s.c


def pause(shots, height):
    """SRPGPauseMenu::OnPaint with the kit."""
    ground = Image.open(shots / "minimap/5-fight.png").convert("RGB").resize((height * 16 // 9, height), Image.Resampling.LANCZOS)
    s = Altar(ground, height / 540)
    s.rect(0, 0, 960, 540, (8, 5, 12), 0.62)
    x, y, w, h = 480 - 115, 270 - 112, 230, 224
    s.nine_of("shade", x - 16, y - 12, w + 32, h + 34, 24), s.nine_of("page", x, y, w, h, 32, scale=0.62)
    s.press(410, y - 13, 140, 30, ""), s.text("Paused", 480, y - 6, "Title", mock.TITLE, "centre")
    for i, label in enumerate(("Resume", "Map", "Upgrades", "Settings", "Title screen", "Quit")):
        s.press(480 - 83, y + 30 + i * 30, 166, 22, label, "button_hover" if i == 0 else "button")
    return s.c


def death(shots, height):
    """SRPGHudOverlay::DrawDeathScreen."""
    ground = Image.open(shots / "minimap/5-fight.png").convert("RGB").resize((height * 16 // 9, height), Image.Resampling.LANCZOS)
    s = Altar(ground, height / 540)
    s.rect(0, 0, 960, 540, (6, 0, 2), 0.72)
    rng = np.random.default_rng(4)
    for x in range(0, 982, 22):
        look, n = rng.integers(4), 540 * (0.07 + 0.3 * rng.random() ** 2)
        s.sprite(f"drip_body_{look}", x, 0, None, n), s.sprite(f"drip_tip_{look}", x, n)
    s.rect(0, 0, 960, 22, (86, 10, 24))
    _, places, _ = mock.sheet("ui_atlas")
    for x in range(0, 960, places["curtain"][4]):
        s.sprite("curtain", x, 22)
    y = 194
    s.nine_of("shade", 230, y - 60, 500, 210, 24, alpha=0.9), s.light(480, y + 10, 190, (190, 10, 16), 0.22)
    s.wood("over_freed", 480 - 28 * 1.7, y - 14 - 28 * 1.7, 1.7), s.text("You died", 480, y + 22, "Gothic", (214, 34, 32), "centre")
    s.divide(480, y + 88, 260), s.text("That was load-bearing blood.", 480, y + 106, "Name", CREAM, "centre")
    return s.c


SCREENS.update(altarfire=fire, altarclass=classes, altarpause=pause, altardeath=death)
