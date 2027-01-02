"""The forge, the title screen, the settings and what the night says, in the altarpiece. Called by mock.py like mock_altar.py, and repeats the
layouts of SRPGForgePanel.cpp, RPGMergeBoard.cpp, SRPGMenuScreens.cpp, SRPGSettingsScreen.cpp and SRPGHudOverlay.cpp.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import altar
import mock
from mock_altar import BAD, GOLD, GOOD, GREEN, INK, INKS, MUTED, CREAM, OFF, PALE, RED, Altar, big_part, plain_frame

OUT = Path(__file__).resolve().parent / "out"


def title_picture(name):
    """The pictures of the title, or their drafts."""
    final, draft = mock.UI / name, OUT / name
    return Image.open(final if final.exists() and not (draft.exists() and draft.stat().st_mtime > final.stat().st_mtime) else draft).convert("RGBA")


def logo(s, x, y, scale):
    try:
        s.wood("logo", x, y, scale)
    except KeyError:
        picture = Image.open(OUT / "logo_look.png").convert("RGBA")
        s.put(picture, (0, 0, *picture.size), x, y, picture.width / 2 * scale, picture.height / 2 * scale)


def title(shots, height):
    k = height / 540
    s = Altar(title_picture("title_sky.jpg").convert("RGB").resize((height * 16 // 9, height), Image.Resampling.LANCZOS), k)
    s.light(640, 176, 330, (255, 60, 30), 0.08)
    lady = title_picture("title_lady.png")
    s.put(lady, (0, 0, *lady.size), 320, 14, 640, 500)
    s.light(640, 430, 330, (92, 18, 14), 0.80)
    far = title_picture("title_castle.png")
    s.put(far, (0, 0, *far.size), 0, 262, 960, 260)
    s.light(600, 500, 420, (44, 8, 12), 0.45)
    near = title_picture("title_front.png")
    s.put(near, (0, 0, *near.size), 0, 110, 960, 440)
    s.light(150, 250, 480, (4, 3, 8), 0.85)
    logo(s, 16, 40, 0.80)
    s.text("Everything here used to be somebody.", 216, 168, "Text", mock.TITLE, "centre")
    for i, (label, state) in enumerate((("New game", "button"), ("Continue", "button_hover"), ("Settings", "button"), ("Credits", "button"), ("Quit", "button"))):
        s.press(121, 200 + i * 40, 190, 29, label, state)
    s.text("Version 0.9", 952, 525, "Text", MUTED, "right")
    return s.c


# --- the forge ----------------------------------------------------------------------------------------------------------------

LINK = (190, 70, 8)
TOLD = {r["Name"]: r["Text"] for r in mock.PARTS.values()}


def anvil(shots, height, dx=0, dy=0):
    """The weapon on the bench without the old interface, moved as the camera would."""
    ground = Image.open(shots / "fourk/4-forge.png").convert("RGB")
    mock.hide(ground, (720, 14, 226, 442), (14, 440, 692, 86), (718, 458, 232, 66), (0, 4, 190, 40), (288, 52, 290, 16), (134, 410, 52, 14), (246, 410, 50, 14), (562, 410, 50, 14))
    k = ground.width / 960
    for x, y, px, py in ((134, 356, 160, 226), (245, 356, 270, 220), (295, 70, 320, 222), (393, 70, 417, 205), (492, 70, 516, 200), (562, 356, 587, 312)):
        mock.hide(ground, (x - 3, y - 3, 56, 56))
    moved = Image.new("RGB", ground.size, (7, 5, 9))
    moved.paste(ground, (round(dx * k), round(dy * k)))
    return Altar(moved.resize((height * 16 // 9, height), Image.Resampling.LANCZOS), height / 540)


def part(s, x, y, size, name, rarity, **more):
    s.slot_at(x, y, rarity, size=size, **more)
    room = size * 0.12
    s.sprite(name, x + room, y + room, size - 2 * room, size - 2 * room, on="panel_atlas")


def weapon(s, x, y, size, name, rarity, **more):
    s.slot_at(x, y, rarity, size=size, weapon=name, **more)


def page(s, x, y, w, h):
    s.nine_of("shade", x - 14, y - 10, w + 28, h + 30, 24), s.nine_of("page", x, y, w, h, 32, scale=0.62)


def forge_parts(shots, height):
    """EPage::Parts."""
    s = anvil(shots, height, 0, 8)
    s.light(820, 300, 330, (4, 3, 8), 0.8), s.light(360, 520, 420, (4, 3, 8), 0.7)
    sockets = {"Grip": (134, 338, 160, 234), "Heart": (245, 338, 270, 228), "Head": (562, 338, 587, 312), "First blow": (295, 78, 320, 228), "Second blow": (393, 78, 417, 213), "Third blow": (492, 78, 516, 208)}
    worn = {"Grip": ("grip_Rope", "Uncommon"), "Heart": ("heart_Rime", "Uncommon"), "First blow": ("piece_Cap", "Uncommon"), "Second blow": ("piece_Door", "Uncommon"), "Third blow": ("piece_Clapper", "Legendary")}
    for name, (x, y, px, py) in sockets.items():
        start = y + 52 if "blow" in name else y - 3
        s.tie((x + 24, start), (px, py), (255, 196, 96) if name == "Heart" else (188, 184, 196))
    for name, (x, y, _, _) in sockets.items():
        chosen = name == "Heart"
        if name in worn:
            part(s, x, y, 48, *worn[name], chosen=chosen)
        else:
            weapon(s, x, y, 48, "SwordHeadstone", "Common")
        ly = y - 17 if "blow" in name else y + 53
        s.soot(x + 24, ly, 84), s.text(name, x + 24, ly, "Text", GOLD if chosen else CREAM, "centre")
    page(s, 28, 408, 664, 102)
    s.text("Rime heart", 46, 419, "Name", GOLD), s.text(TOLD["Rime heart"], 56 + s.measure("Rime heart", "Name"), 421, "Text", CREAM)
    for i, name in enumerate(("Ember", "Rime", "Spark", "Hollow", "Sap", "Moon", "Blood")):
        part(s, 46 + i * 56, 444, 48, f"heart_{name}", "Uncommon", hover=name == "Spark", chosen=name == "Rime")
    # The words
    x, y, w, h = 704, 58, 228, 386
    s.slip(x, y, w, h)
    s.ink("Somebody's Headstone", x + w / 2, y + 16, "Name", INKS["Common"], "centre"), s.ink("Here Lies Everyone", x + w / 2, y + 33, "Text", INK, "centre")
    s.ink("Rank I of I", x + 20, y + 50, "Small", PALE), s.ink("Strain 2 of 5", x + w - 20, y + 50, "Small", PALE, "right")
    s.divide(x + w / 2, y + 66, 180)
    ly, row = y + 76, 60
    for name, picture, kind in (("Rope grip", "grip_Rope", "Uncommon"), ("Rime heart", "heart_Rime", "Uncommon"), ("Cap", "piece_Cap", "Uncommon"), ("Door", "piece_Door", "Uncommon"), ("Clapper", "piece_Clapper", "Legendary")):
        if name == "Rime heart":
            s.rect(x + 10, ly - 3, w - 20, row - 4, (150, 92, 30), 0.20)
        s.sprite(picture, x + 16, ly + 4, 36, 36, on="panel_atlas")
        s.ink(name, x + 60, ly, "Bold", INKS[kind] if kind != "Legendary" else INKS[kind])
        s.inked(TOLD.get(name, ""), x + 60, ly + 14, w - 78, "Small", PALE)
        ly += row
        if name in ("Cap", "Door"):
            s.light(x + w / 2, ly - 6, 70, (255, 120, 20), 0.30)
            s.ink("Firedamp" if name == "Cap" else "Something stirs. Try it", x + w / 2, ly - 16, "Bold", LINK, "centre")
    s.press(704, 451, 228, 25, "Try it   T", "button_hover"), s.press(704, 482, 228, 25, "Merge")
    s.soot(650, 62, 90), s.text("12 marrow", 650, 62, "Text", MUTED, "centre")
    s.frame("Forge", [("mouse_left", "Press it in, or turn the weapon"), ("mouse_right", "Take it out"), ("K", "Close")])
    return s.c


TRAITS = (("Keen", True, 1), ("Frenzy", False, 2), ("Leech", True, 2))


def forge_merge(shots, height):
    """EPage::Merge with two weapons."""
    s = anvil(shots, height, 252, -18)
    s.light(606, 60, 330, (4, 3, 8), 0.75), s.light(606, 480, 460, (4, 3, 8), 0.8), s.light(100, 300, 400, (4, 3, 8), 0.9)
    # The choices
    x, y, w, h = 28, 56, 248, 454
    page(s, x, y, w, h)
    ix, iw = x + 15, w - 30
    half = (iw - 6) / 2
    s.text("How are they bound?", x + w / 2, y + 12, "Name", GOLD, "centre")
    for i, name in enumerate(("Fused", "Chained", "Grafted", "Twinned")):
        s.press(ix + (i % 2) * (half + 6), y + 34 + (i // 2) * 27, half, 22, name, "button_hover" if i == 0 else "button")
    ty = s.paragraph("One attack that is both: the one goes off inside of the other.", ix, y + 92, iw, "Small", CREAM)
    s.paragraph("Dearer, and it waits as long as the slower one.", ix, ty, iw, "Small", RED)
    s.text("Heads. Click the one that leads", ix, y + 168, "Small", MUTED)
    weapon(s, ix, y + 182, 38, "WandCandle", "Common", chosen=True), weapon(s, ix + 43, y + 182, 38, "StaffIcicle", "Common")
    s.text("1", ix + 34, y + 207, "Bold", GOLD, "right"), s.text("2", ix + 77, y + 207, "Bold", GOLD, "right")
    s.text("Traits that come along, three at most", ix, y + 230, "Small", MUTED)
    for i, (name, on, dots) in enumerate(TRAITS):
        tx, cy = ix + (i % 2) * (half + 6), y + 244 + (i // 2) * 19
        s.rect(tx, cy, half, 17, (110, 62, 18) if on else (14, 11, 16), 0.75)
        s.text(name, tx + 8, cy + 3, "Text", GOLD if on else MUTED)
        for d in range(dots):
            s.wood("node_Small_own" if on else "node_Small_far", tx + half - 12 - d * 9, cy + 3.5, 0.10) if False else s.rect(tx + half - 9 - d * 7, cy + 5, 4, 7, RED if on else OFF)
    s.text("Heart", ix, y + 306, "Small", MUTED), s.text("Grip", ix + iw, y + 306, "Small", MUTED, "right")
    part(s, ix, y + 320, 38, "heart_Blood", "Epic", chosen=True), part(s, ix + 43, y + 320, 38, "heart_Ember", "Uncommon")
    part(s, ix + iw - 81, y + 320, 38, "grip_Thorn", "Uncommon", chosen=True), part(s, ix + iw - 38, y + 320, 38, "grip_Root", "Uncommon")
    s.text("Blows. Click for another", ix, y + 368, "Small", MUTED), s.text("Catalyst", ix + iw, y + 368, "Small", MUTED, "right")
    part(s, ix, y + 382, 38, "piece_Cap", "Uncommon"), part(s, ix + 43, y + 382, 38, "piece_Clapper", "Legendary"), s.slot_at(ix + 86, y + 382, "Empty", size=38)
    s.slot_at(ix + iw - 38, y + 382, "Rare", "MatBeatingHeart", 38)
    # What it becomes
    mid = 606
    for ly, n in ((60, 260), (80, 220), (96, 420), (108, 420)):
        s.soot(mid, ly, n)
    s.text("Guttering Drumstick I", mid, 58, "Title", mock.RARITY["Rare"], "centre"), s.text("Cinder Winter", mid, 80, "Name", GOLD, "centre")
    s.paragraph("Throws a heavy ball of fire, which bursts into a ring of ice where it hits.", mid, 97, 440, "Text", CREAM, "centre")
    # Parents left and right, the new one between them
    x, y, w, h = 284, 276, 648, 156
    s.slip(x, y, w, h)
    a, n, b = x + 176, x + 262, x + 348
    s.nine_of("shade", n - 42, y + 8, 84, h - 14, 20, (255, 180, 80), 0.0)
    s.rect(n - 36, y + 9, 72, h - 18, (150, 92, 30), 0.20)
    weapon(s, a - 17, y + 16, 34, "WandCandle", "Common"), weapon(s, n - 20, y + 11, 40, "WandCandle", "Rare", chosen=True), weapon(s, b - 17, y + 16, 34, "StaffIcicle", "Common")
    rows = (("Harm, one", "26", "17", "5", -1), ("Harm, many", "89", "112", "27", 1), ("Mana", "18", "39", "21", -1), ("Wait", "2.2 s", "2.2 s", "7.0 s", 0), ("Strain", "0", "3", "1", -1))
    for i, (label, one, new, two, way) in enumerate(rows):
        ly = y + 60 + i * 17
        if i:
            s.rect(x + 20, ly - 3.5, 374, 0.5, (90, 60, 40), 0.35)
        s.ink(label, x + 22, ly, "Text", PALE), s.ink(one, a, ly, "Text", INK, "centre"), s.ink(two, b, ly, "Text", INK, "centre")
        s.ink(new, n, ly - 1.5, "Name", GOOD if way > 0 else BAD if way < 0 else INK, "centre")
        if way:
            s.wood("up" if way > 0 else "down", n + 21, ly, 1.0, GOOD if way > 0 else BAD)
    rx = x + 410
    s.rect(rx - 10, y + 16, 0.6, h - 32, (90, 60, 40), 0.5)
    for i in range(5):
        s.wood("node_Small_own" if i < 3 else "node_Small_far", rx + 6 + i * 15 - 8.3, y + 19 - 8.3, 0.26)
    s.ink("It bears 5, and carries 3.", rx, y + 31, "Small", PALE)
    s.ink("Gained: Frost Nova, Keen", rx, y + 45, "Small", GOOD), s.ink("Lost: Leech", rx, y + 56, "Small", BAD), s.ink("4 marrow is left over", rx, y + 67, "Small", (134, 78, 10))
    # The others
    page(s, 284, 436, 412, 74)
    s.text("Which one goes into it?", 300, 446, "Text", MUTED)
    for i, name in enumerate(("WandFlies", "WandCandle", "StaffIcicle")):
        weapon(s, 300 + i * 47, 461, 40, name, "Common", chosen=i == 2)
    s.press(704, 438, 228, 30, "Into the fire", "button_hover"), s.press(704, 480, 111, 25, "Try it   T"), s.press(821, 480, 111, 25, "Back")
    s.soot(888, 62, 90), s.text("12 marrow", 888, 62, "Text", MUTED, "centre")
    s.frame("Forge", [("mouse_left", "Choose"), ("mouse_right", "Melt"), ("K", "Close")])
    return s.c


def carved(s, name, x, y, scale=1.0, alpha=1.0, cut=None, scene="heat", tint=mock.WHITE):
    """A part of a scene that lies in the sheets, or only in a quick look yet."""
    try:
        s.wood(name, x, y, scale, tint, alpha, cut)
    except KeyError:
        px, py, w, h = altar.PARTS[scene][name]
        x0, y0, x1, y1 = cut or (0, 0, w, h)
        picture = Image.open(OUT / f"{scene}_look.png").convert("RGBA")
        s.put(picture, ((px + x0) * 2, (py + y0) * 2, (px + x1) * 2, (py + y1) * 2), x + x0 * scale, y + y0 * scale, (x1 - x0) * scale, (y1 - y0) * scale, tint, alpha)


def working(shots, height):
    s = anvil(shots, height, 120, 14)
    for x, y in ((0, 270), (960, 270), (480, 600)):
        s.light(x, y, 330, (4, 3, 8), 0.85)
    return s


def word(s, text, y, colour, n=300):
    s.soot(480, y + 2, n), s.soot(480, y + 8, n), s.text(text, 480, y, "Title", colour, "centre")


def heat(shots, height, hot=0.80):
    s = working(shots, height)
    s.light(480, 250, 300, (255, 90, 20), 0.22)
    word(s, "Hold it in the coals, and let go when it glows", 388, CREAM, 480)
    x, y = 480 - 240, 420
    carved(s, "heat_trough", x, y, 1.5)
    wide = 280 * hot / 1.1
    carved(s, "heat_coals", x + 30, y + 24, 1.5, cut=(0, 0, wide, 14))
    s.light(x + 30 + wide * 1.5, y + 34, 46, (255, 170, 70), 0.7)
    s.press(821, 480, 111, 25, "Back")
    s.frame("Forge", [("mouse_left", "Hold"), ("K", "Stop")])
    return s.c


def strike(shots, height, ring=0.52):
    s = working(shots, height)
    cx, cy = 612, 222
    s.light(cx, cy, 120, (255, 130, 30), 0.35)
    word(s, "Good", 62, GOLD, 200)
    carved(s, "ring_goal", cx - 36, cy - 36, 1.0, scene="rings")
    n = 104 * ring
    carved(s, "ring_hot", cx - 48 * n / 44, cy - 48 * n / 44, n / 44, scene="rings")
    word(s, "Strike when the rings meet", 400, CREAM, 360)
    for i in range(3):
        s.wood("node_Small_own" if i < 1 else "node_Small_near" if i == 1 else "node_Small_far", 480 + (i - 1) * 44 - 24, 428, 0.75)
    s.press(821, 480, 111, 25, "Back")
    s.frame("Forge", [("mouse_left", "Strike"), ("K", "Stop")])
    return s.c


def quench(shots, height):
    s = working(shots, height)
    word(s, "What does it hiss in?", 356, CREAM, 300)
    for i, (name, told, colour) in enumerate((("Water", "Ready sooner", (90, 158, 255)), ("Blood", "Its own attack is harder", (255, 50, 40)), ("Oil", "Its own attack is cheaper", (216, 153, 51)))):
        x = 480 + (i - 1) * 190 - 84
        page(s, x, 392, 168, 92)
        s.light(x + 84, 408, 60, colour, 0.35 if i == 1 else 0.14)
        s.press(x + 14, 404, 140, 28, name, "button_hover" if i == 1 else "button")
        s.text(told, x + 84, 442, "Text", CREAM, "centre"), s.text("by 4.2%", x + 84, 458, "Name", GOLD if i == 1 else MUTED, "centre")
    s.frame("Forge", [("mouse_left", "Choose"), ("K", "Stop")])
    return s.c


REACTIONS = (("Shatter", "Shatter", "Whoever is chilled bursts into splinters that cut the others.", "Frost, then heavy or toll"), ("Firedamp", "Firedamp", "The cloud of spores explodes.", "Spore, then fire"),
             ("LiveWater", "Live water", "Lightning runs through the puddle and everyone in it.", "Wet, then lightning"), None, ("Feast", "Feast", "You are healed by what you tear out of them.", "Bleed, then bite"),
             ("Quartered", "Quartered", "Whoever is held is torn apart: a third more harm.", "Bind, then heavy"), None, ("LastBell", "Last bell", "Your ward bursts outwards.", "Guard, then toll"), None, None)


def book(shots, height):
    """EPage::Book, the wing of its own."""
    s = Altar(Image.new("RGB", (height * 16 // 9, height), (6, 6, 10)), height / 540)
    s.boards(24, 50, 936, 514)
    for side, x in enumerate((34, 482)):
        s.slip(x, 58, 444, 450)
    s.nine_of("shade", 462, 62, 36, 440, 16, alpha=0.75)
    s.ink("What blows say", 256, 72, "Title", INK, "centre"), s.ink("to each other", 704, 72, "Title", INK, "centre")
    s.divide(256, 104, 200), s.divide(704, 104, 200)
    for i, row in enumerate(REACTIONS):
        x, y = 56 + (i // 5) * 448, 114 + (i % 5) * 76
        if not row:
            s.slot_at(x, y, "Empty", size=58)
            s.text("?", x + 29, y + 18, "Title", OFF, "centre"), s.ink("Not seen yet", x + 74, y + 22, "Text", PALE, alpha=0.7)
            continue
        part(s, x, y, 58, "reaction_" + row[0], "Epic")
        s.ink(row[1], x + 74, y + 2, "Name", INKS["Epic"])
        ly = s.inked(row[2], x + 74, y + 21, 318, "Text", INK)
        s.ink(row[3], x + 74, ly + 1, "Text", (120, 50, 20))
    s.ink("6 of 10 seen", 890, 488, "Text", PALE, "right")
    s.frame("Book", [("K", "Close")])
    return s.c


# --- settings, and what the night says ------------------------------------------------------------------------------------------

def slider(s, x, y, w, share, on):
    """FRPGArtPainter::Slider."""
    s.rect(x, y + 3.5, w, 6, (6, 4, 7)), s.rect(x, y + 3.5, w, 0.6, (120, 116, 128), 0.6), s.rect(x, y + 9, w, 0.6, (120, 116, 128), 0.9)
    s.rect(x + 1, y + 4.6, (w - 2) * share, 3.8, (190, 30, 26) if on else (112, 26, 26)), s.rect(x + 1, y + 4.6, (w - 2) * share, 1.1, (255, 120, 90), 0.6 if on else 0.25)
    if on:
        s.light(x + w * share, y + 6.5, 16, (255, 120, 50), 0.5)
    s.wood("node_Small_own", x + w * share - 32 * 0.55, y + 6.5 - 32 * 0.55, 0.55)


def settings(shots, height):
    s = Altar(title(shots, height), height / 540)
    s.rect(0, 0, 960, 540, (8, 5, 12), 0.55)
    x, y, w, h = 180, 84, 600, 380
    s.nine_of("shade", x - 18, y - 12, w + 36, h + 36, 24), s.nine_of("page", x, y, w, h, 32, scale=0.62)
    s.press(x + w / 2 - 80, y - 14, 160, 30, ""), s.text("Settings", x + w / 2, y - 7, "Title", mock.TITLE, "centre")
    for i, name in enumerate(("Sound", "Picture", "Screen", "Game", "Controls")):
        s.press(x + 24 + i * 112, y + 30, 104, 24, name, "button_hover" if i == 1 else "button")
    s.divide(x + w / 2, y + 72, 300)
    for i, (label, value, share) in enumerate((("Quality", "Ultra", None), ("Upscaler", "FSR", None), ("Brightness of effects", "85%", 0.46))):
        ry, on = y + 92 + i * 38, i == 1
        if on:
            s.rect(x + 24, ry, w - 48, 32, (110, 62, 18), 0.35), s.rect(x + 24, ry + 31.2, w - 48, 0.8, (255, 205, 92), 0.7)
        s.text(label, x + 42, ry + 11, "Name", CREAM if on else MUTED)
        cx, cw = x + w - 24 - 18 - 250, 250
        if share is None:
            s.text(value, cx + cw / 2, ry + 11, "Name", GOLD if on else CREAM, "centre")
            for side, turn in ((cx + 12, 90), (cx + cw - 12, -90)):
                picture, px, py, pw, ph = s.part_of("up")
                turned = picture.crop((px, py, px + pw, py + ph)).rotate(turn, expand=True)
                s.put(turned, (0, 0, *turned.size), side - 4.5, ry + 16 - 6.5, 9, 13, GOLD if on else MUTED)
        else:
            slider(s, cx, ry + 9.5, cw - 50, share, on), s.text(value, cx + cw, ry + 11, "Name", GOLD if on else CREAM, "right")
    for i, name in enumerate(("Defaults", "Apply", "Back")):
        s.press(x + w / 2 - 223 + i * 152, y + h - 48, 142, 26, name, "button_off" if i == 1 else "button")
    return s.c


def keys(shots, height):
    """The Controls page."""
    s = Altar(settings(shots, height), height / 540)
    x, y, w, h = 180, 84, 600, 380
    s.nine_of("page", x, y, w, h, 32, scale=0.62)
    s.press(x + w / 2 - 80, y - 14, 160, 30, ""), s.text("Settings", x + w / 2, y - 7, "Title", mock.TITLE, "centre")
    for i, name in enumerate(("Sound", "Picture", "Screen", "Game", "Controls")):
        s.press(x + 24 + i * 112, y + 30, 104, 24, name, "button_hover" if i == 4 else "button")
    names = ("Walk up", "Walk down", "Walk left", "Walk right", "Strike", "Own attack", "Art", "Dodge", "Sprint", "Blood", "Breath", "Bag", "Forge", "Map", "Upgrades", "Photo", "Zoom in", "Zoom out", "Menu")
    for c in range(2):
        cx = x + 24 + c * 280
        s.text("Key", cx + 172, y + 66, "Small", MUTED, "centre"), s.text("Pad", cx + 236, y + 66, "Small", MUTED, "centre")
    for i, (name, key) in enumerate(zip(names, "W S A D LMB RMB Q Space Shift 1 2 I K M U P + - Esc".split())):
        cx, cy = x + 24 + (i // 10) * 280, y + 79 + (i % 10) * 21
        if i == 6:
            s.rect(cx, cy, 272, 19, (110, 62, 18), 0.35), s.rect(cx, cy + 18.4, 272, 0.6, (255, 205, 92), 0.7)
        s.text(name, cx + 10, cy + 5.5, "Bold", CREAM if i == 6 else MUTED)
        s.key({"LMB": "mouse_left", "RMB": "mouse_right"}.get(key, key), cx + 172, cy + 2.5)
        s.text("--", cx + 236, cy + 5.5, "Bold", OFF, "centre")
    s.text("Choose an action to give it another key.", x + w / 2, y + 304, "Text", CREAM, "centre")
    for i, name in enumerate(("Defaults", "Apply", "Back")):
        s.press(x + w / 2 - 223 + i * 152, y + h - 48, 142, 26, name, "button_off" if i == 1 else "button")
    return s.c


def night(shots, height):
    """What was picked up, a hint, a message and the name of a place."""
    ground = Image.open(shots / "ui4k/2-fight.png").convert("RGB").resize((height * 16 // 9, height), Image.Resampling.LANCZOS)
    s = Altar(ground, height / 540)
    y = 540 - 44
    for name, item, kind in (("Judge's Last Verdict", "SwordVerdict", "Legendary"), ("Hat of Many Eyes", "HatEyes", "Epic"), ("Beating heart", "MatBeatingHeart", "Rare"), ("Ring of a Finger", "RingFinger", "Uncommon"), ("48 gold", "Gold", "Gold")):
        colour = GOLD if kind == "Gold" else mock.RARITY[kind]
        w = max(150, s.measure(name, "Name") + 62)
        x = 960 - 10 - w
        s.soot(x + w * 0.62, y + 13, w * 1.5, 0.9), s.light(x + 18, y + 17, 34, colour, 0.35)
        try:
            s.slot_at(x + 2, y + 1, "Common" if kind == "Gold" else kind, item, 32)
        except KeyError:
            s.slot_at(x + 2, y + 1, "Common", None, 32)
        s.text(name, x + 44, y + 12, "Name", colour)
        s.rect(x + 44, y + 27, w - 54, 0.6, colour, 0.55)
        y -= 38
    words = "Roll away before the red circle closes"
    wide = s.measure(words, "Name") + 46
    s.soot(480, 502, wide * 1.5), s.soot(480, 502, wide * 1.5, 0.6)
    s.key("Space", 480 - wide / 2 + 19, 500), s.text(words, 480 + wide / 2, 502, "Name", CREAM, "right")
    for i, line in enumerate(("The door of the castle has one seal less.",)):
        s.soot(480, 104 + i * 15, s.measure(line, "Name") * 1.5 + 40), s.text(line, 480, 103 + i * 15, "Name", CREAM, "centre")
    s.soot(480, 150, 420), s.soot(480, 158, 420), s.text("Gallows Field", 480, 146, "Title", CREAM, "centre"), s.divide(480, 176, 240)
    return s.c


SCREENS = {"title": title, "forgeparts": forge_parts, "forgemerge": forge_merge, "forgeheat": heat, "forgestrike": strike, "forgequench": quench, "book": book, "settings": settings, "keys": keys, "night": night}
