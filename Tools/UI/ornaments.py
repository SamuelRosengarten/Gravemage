"""The frames of the interface: windows, plates, slots, buttons, tabs, keys and small signs.

Metal comes from forge.py, everything flat is painted here as distance fields. Lengths are units, each function returns a picture of
fine.DETAIL pixels for a unit. Nine-slices say how wide their border is; RPGPanelSkin.cpp and RPGArtPainter.cpp have the same numbers.
What lies between the borders is the same all along, so that it can be stretched.

The look: night-dark leather, a rail of black iron with a hair of old gold in it, and thorns of gold at the corners. Colour means something:
the rarity of a thing, gold for what is chosen, cream for the mouse, blood red for what can be done.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import fine
import pixel as px
from forge import Piece, grid_of, ring, smooth, still, to_linear
from pixel import box, circle, curve, ellipse, polygon, polyline, segment

K = fine.DETAIL
FONTS = Path(__file__).resolve().parents[2] / "Content" / "UI" / "Fonts"
RARITY = {"Common": (150, 144, 138), "Uncommon": (86, 190, 84), "Rare": (76, 138, 246), "Epic": (172, 92, 236), "Legendary": (255, 150, 44)}
NIGHT, DEEP, GOLD, CREAM, IRON = (23, 19, 29), (11, 9, 15), (255, 205, 92), (255, 241, 208), (70, 68, 84)


def flat(rgb, alpha):
    """Colours of the screen and how much they cover, both as arrays or single values."""
    h, w = alpha.shape
    colour = np.broadcast_to(np.asarray(rgb, float) / 255, (h, w, 3))
    return still(to_linear(colour), alpha, K)


def over(below, *layers):
    for layer in layers:
        below = px.paste(below, layer, 0, 0)
    return below


def grown(d, reach):
    """Light outside of a shape."""
    return np.exp(-np.maximum(d, 0) / reach) * (d > -0.4)


def mix(a, b, t):
    t = np.asarray(t)[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def even(rgba, border, across=True, down=True):
    """Makes the middle of a nine-slice the same all along, because the game stretches it: no rust that gets smeared."""
    b, near = border * K, 4 * K
    for axis, wanted in ((1, across), (0, down)):
        n = rgba.shape[axis]
        if not wanted or n <= 2 * b:
            continue
        a = np.moveaxis(rgba, axis, 0).astype(float)
        solid = a[b:n - b, :, 3:] / 255
        colour = (a[b:n - b, :, :3] * solid).sum(0) / np.maximum(solid.sum(0), 1e-3)
        middle = np.concatenate([colour, a[b:n - b, :, 3:].mean(0)], -1)
        at = np.arange(n)
        share = np.clip(np.minimum(at - (b - near), (n - b + near) - 1 - at) / near, 0, 1)[:, None, None]
        rgba = np.uint8(np.moveaxis(a * (1 - share) + middle * share, 0, axis) + 0.5)
    return rgba


OLD = dict(tint=(214, 184, 158))


def mirrored(X, Y, w, h):
    """Distances from the nearest corner, across and down."""
    return np.minimum(X, w - X), np.minimum(Y, h - Y)


# --- windows --------------------------------------------------------------------------------------------------------

def thorns(p, x, y, size=1.0):
    """A corner: a lozenge, two long thorns along the rails and a leaf that points inwards. x and y count from the corner."""
    s = size
    spear = lambda a, b: polygon(a, b, [(4 * s, 1.1 * s), (10 * s, 0.9 * s), (22 * s, 2.35 * s), (10 * s, 3.9 * s), (4 * s, 4.1 * s)])
    p.add(np.minimum(spear(x, y), spear(y, x)), "gold", 1.1, 1.0 * s, 0.7, **OLD)
    hook = lambda a, b: polyline(a, b, curve([(5 * s, 4 * s), (10 * s, 4.4 * s), (12.6 * s, 7.6 * s), (9.6 * s, 9.6 * s)], 14), 0.85 * s, 0.35 * s)
    p.add(np.minimum(hook(x, y), hook(y, x)), "gold", 1.0, 0.8 * s, **OLD)
    leaf = polygon(x, y, [(3 * s, 3 * s), (8.6 * s, 5.2 * s), (11.5 * s, 11.5 * s), (5.2 * s, 8.6 * s)])
    p.add(leaf, "gold", 1.2, 1.5 * s, 0.5, **OLD)
    p.carve(np.abs(x - y) - 0.28 * s - 9 * (np.minimum(x, y) < 4.6 * s), 0.7, 0.3)
    p.add(np.abs(x - 3.4 * s) + np.abs(y - 3.4 * s) - 3.3 * s, "gold", 1.8, 1.3 * s, 0.4, **OLD)
    p.add(np.hypot(x - 3.4 * s, y - 3.4 * s) - 1.25 * s, "wax", 2.4, 1.0 * s, tint=(190, 18, 30))


def window():
    """Nine-slice of 72 with borders of 24."""
    n = 72
    X, Y = grid_of(n, n, K)
    x, y = mirrored(X, Y, n, n)
    edge = np.minimum(x, y)
    body = box(X, Y, 1, 1, n - 1, n - 1, 1.5)
    shade = smooth(2, 17, edge)
    ground = flat(mix(DEEP, NIGHT, shade), smooth(0.2, -0.2, body) * 0.965)
    p = Piece(n, n, K, 3)
    p.add(np.maximum(body, edge - 3.3), "iron", 0, 1.2)
    p.raise_(np.abs(edge - 2.35) - 0.28, 0.5, 0.25)
    p.tint[np.abs(edge - 2.35) < 0.3] = (4.2, 2.3, 0.9)
    thorns(p, x, y)
    hair = flat(GOLD, np.exp(-((edge - 5.4) / 0.16) ** 2) * 0.20 * (np.maximum(x, y) > 14))
    return even(over(ground, hair, p.render()), 24)


def plate():
    """Nine-slice of 36 with borders of 12, for words over the world: smoke with a hair of bronze."""
    n = 36
    X, Y = grid_of(n, n, K)
    x, y = mirrored(X, Y, n, n)
    notch = np.maximum(box(X, Y, 0.6, 0.6, n - 0.6, n - 0.6, 0.4), 4.0 - (x + y))
    ground = flat((13, 9, 14), smooth(0.25, -0.25, notch) * 0.88)
    line = flat((172, 124, 70), np.exp(-((notch + 0.55) / 0.22) ** 2) * 0.85)
    inner = flat((172, 124, 70), np.exp(-((notch + 2.0) / 0.13) ** 2) * 0.24)
    stud = flat((226, 178, 104), smooth(0.3, -0.1, np.abs(x - 4.1) + np.abs(y - 4.1) - 1.0) * 0.9)
    return over(ground, line, inner, stud)


def tooltip():
    """Nine-slice of 24 with borders of 8."""
    X, Y = grid_of(24, 24, K)
    d = box(X, Y, 0.5, 0.5, 23.5, 23.5, 1.0)
    return over(flat((15, 12, 20), smooth(0.25, -0.25, d) * 0.975), flat((118, 96, 78), np.exp(-((d + 0.5) / 0.22) ** 2) * 0.9), flat((118, 96, 78), np.exp(-((d + 1.9) / 0.12) ** 2) * 0.25))


def shadow():
    """Nine-slice of 72 with borders of 24, black and soft. What throws it begins 12 from its edge."""
    X, Y = grid_of(72, 72, K)
    d = box(X, Y, 14, 14, 58, 58, 6)
    return flat((0, 0, 0), 0.62 * smooth(12, -6, d))


def glint():
    """A line of light, 64 by 6, white for tinting: the colour of a rarity on the edge of a tooltip."""
    X, Y = grid_of(64, 6, K)
    across = smooth(0, 20, np.minimum(X, 64 - X))
    return flat((255, 255, 255), np.clip(np.exp(-((Y - 3) / 0.42) ** 2) + 0.35 * np.exp(-np.abs(Y - 3) / 1.0), 0, 1) * (0.25 + 0.75 * across) * smooth(0, 1.2, np.minimum(Y, 6 - Y)))


def rule():
    """A thin line that fades at both ends, 96 by 3."""
    X, Y = grid_of(96, 3, K)
    return flat((168, 128, 82), np.exp(-((Y - 1.5) / 0.26) ** 2) * (0.12 + 0.68 * smooth(0, 30, np.minimum(X, 96 - X))))


# --- slots ----------------------------------------------------------------------------------------------------------

def well(n, kind, inset):
    """What a picture lies in: dark at the upper edge, with the colour of the rarity glowing from below."""
    X, Y = grid_of(n, n, K)
    d = box(X, Y, inset, inset, n - inset, n - inset, 1.2)
    far = np.hypot((X - n / 2) / (n * 0.5), (Y - n * 0.56) / (n * 0.5))
    ground = mix((25, 21, 31), (11, 9, 15), np.clip(far, 0, 1))
    if kind in RARITY:
        strength = (0.16 if kind == "Common" else 0.40) * np.exp(-(far / 0.72) ** 2) + (0.03 if kind == "Common" else 0.10)
        ground = mix(ground, np.array(RARITY[kind]) * 0.72, strength)
    if kind == "Locked":
        ground = ground * 0.6
    ground = ground * (1 - 0.55 * np.exp(-np.maximum(Y - inset, 0) / 2.2) - 0.32 * np.exp(-np.maximum(np.minimum(X, n - X) - inset, 0) / 1.8))[..., None]
    return flat(np.clip(ground, 0, 255), smooth(0.25, -0.25, d) * (0.94 if kind in RARITY else 0.84))


def slot(n, kind):
    """A frame around something that matters: a rail in the colour of its rarity, with thorns at the corners. 36 is for grids and plainer."""
    X, Y = grid_of(n, n, K)
    x, y = mirrored(X, Y, n, n)
    edge = np.minimum(x, y)
    known = kind in RARITY
    small = n == 36
    wide = 1.35 if small else 2.1 if n < 90 else 2.7
    p = Piece(n, n, K, n + 2)
    rail = np.maximum(box(X, Y, 0.6, 0.6, n - 0.6, n - 0.6, 1.0), edge - 0.6 - wide)
    tint = np.clip(np.array(RARITY.get(kind, (60, 56, 70))) * 1.25, 0, 255) if known else None
    if small and not known:
        line = flat((96, 86, 92) if kind == "Empty" else (60, 55, 64), np.exp(-((edge - 1.0) / 0.26) ** 2) * 0.55)
        return over(well(n, kind, 1.0), line)
    p.add(rail, "steel" if known else "iron", 0, wide * 0.5, tint=tint)
    if known:
        p.light(0.055 * np.exp(-((edge - 0.6 - wide * 0.45) / (wide * 0.35)) ** 2) * (1 if kind != "Common" else 0.2), to_linear(np.array(RARITY[kind]) / 255) * 1.6)
    if not small:
        s = 0.62 if n < 90 else 0.86
        metal = dict(tint=tint) if known else {}
        spear = lambda a, b: polygon(a, b, [(0.6, 0.6), (5 * s, 0.4), (15 * s, 1.0 + wide * 0.5), (5 * s, 1.2 + wide + 0.8 * s), (0.6, 4.6 * s)])
        p.add(np.minimum(spear(x, y), spear(y, x)), "steel" if known else "iron", 0.9, 1.0, 0.7, **metal)
        p.add(np.abs(x - 3.1 * s) + np.abs(y - 3.1 * s) - 3.6 * s, "gold" if known else "iron", 1.5, 1.2 * s, 0.4)
        p.add(np.hypot(x - 3.1 * s, y - 3.1 * s) - 1.15 * s, "black", 1.7, 0.7)
    if kind in ("Empty", "Locked"):
        p.tint *= 0.62 if kind == "Empty" else 0.36
    return over(well(n, kind, 1.4), p.render())


def light_ring(colour, crisp=0.9, glow=0.5):
    """Nine-slice of 44 with borders of 14: a line around something that begins 4 from its edge, and its light."""
    X, Y = grid_of(44, 44, K)
    d = box(X, Y, 3.4, 3.4, 40.6, 40.6, 1.6)
    outside = grown(d, 1.5) * glow * smooth(0, 1.6, np.minimum.reduce([X, Y, 44 - X, 44 - Y]))
    inside = np.exp(-np.maximum(-d, 0) / 2.2) * 0.16 * (d < 0)
    return flat(colour, np.clip(np.maximum(np.exp(-(d / 0.5) ** 2) * crisp, np.maximum(outside, inside)), 0, 1))


def hooks():
    """Nine-slice of 44 with borders of 14: four corners that say, drop it here. White, for tinting."""
    X, Y = grid_of(44, 44, K)
    x, y = mirrored(X, Y, 44, 44)
    d = np.minimum(segment(x, y, (1.6, 1.6), (9.5, 1.6), 0.72, 0.3), segment(x, y, (1.6, 1.6), (1.6, 9.5), 0.72, 0.3))
    d = np.minimum(d, np.abs(x - 1.9) + np.abs(y - 1.9) - 1.7)
    return ring(flat((255, 255, 255), smooth(0.2, -0.2, d)), 3)


# --- what can be pressed ----------------------------------------------------------------------------------------------

def button(body, low, metal, tint=None, pressed=False):
    """Nine-slice of 30 with borders of 10: enamel in a frame of metal with pointed corners. Lit from above, a pressed one from below."""
    n = 30
    X, Y = grid_of(n, n, K)
    x, y = mirrored(X, Y, n, n)
    shape = np.maximum(box(X, Y, 0.8, 0.8, n - 0.8, n - 0.8, 0.6), 3.4 - (x + y))
    down = smooth(0, 10, Y) * 0.5 + smooth(n - 10, n, Y) * 0.5
    colour = mix(body, low, 1 - down if pressed else down)
    colour = colour * (1 - 0.42 * np.exp(-np.maximum(-shape - 1.4, 0) / 1.3))[..., None]
    shine = flat((255, 220, 200), np.exp(-((Y - (n - 3.0 if pressed else 3.0)) / 0.5) ** 2) * 0.13 * (x > 4))
    p = Piece(n, n, K, 5)
    p.add(np.maximum(shape, -shape - 1.5), metal, 0, 0.75, tint=tint)
    p.add(np.abs(x - 2.9) + np.abs(y - 2.9) - 1.7, metal, 0.7, 0.8, tint=tint)
    return even(over(flat(colour, smooth(0.2, -0.2, shape) * 0.98), shine, p.render()), 10)


def buttons():
    return {"button": button((112, 20, 30), (62, 8, 17), "bronze", (255, 226, 196)), "button_hover": button((168, 34, 42), (100, 13, 23), "gold", (255, 226, 190)),
            "button_press": button((74, 10, 19), (110, 20, 28), "gold", (214, 184, 158), True), "button_off": button((38, 34, 44), (26, 23, 31), "iron")}


def tab(on, hover=False):
    """Nine-slice of 24 with borders of 8. The active one is open towards the page below it."""
    X, Y = grid_of(24, 24, K)
    shape = np.maximum(box(X, Y, 0.6, 0.6, 23.4, 30 if on else 23.4, 1.2), 3.0 - (np.minimum(X, 24 - X) + Y))
    fill = flat(mix((58, 44, 56) if on or hover else (30, 26, 36), (36, 29, 41) if on or hover else (23, 20, 28), smooth(0, 9, Y)), smooth(0.2, -0.2, shape) * 0.97)
    line = flat(GOLD if on else (150, 134, 128) if hover else (82, 74, 84), np.exp(-((shape + 0.5) / 0.3) ** 2) * (0.95 if on else 0.8) * (smooth(24, 14, Y) if on else 1))
    top = flat(GOLD, np.exp(-((Y - 1.2) / 0.5) ** 2) * 0.9 * (X > 2.4) * (X < 21.6)) if on else fill * 0
    return over(fill, line, top)


def scroll_track(w=6):
    X, Y = grid_of(w, 16, K)
    d = box(X, Y, 0.4, 0.4, w - 0.4, 15.6, w / 2 - 0.5)
    return over(flat((9, 7, 12), smooth(0.2, -0.2, d) * 0.9), flat((92, 78, 72), np.exp(-((d + 0.35) / 0.2) ** 2) * 0.5))


def scroll_thumb(w=6):
    p = Piece(w, 16, K, 8)
    p.add(box(p.X, p.Y, 1.0, 0.7, w - 1.0, 15.3, w / 2 - 1.1), "bronze", 0, w / 2 - 1.2)
    return p.render()


def key_plate():
    """Nine-slice of 16 by 14 with borders of 5: a key of horn in black iron."""
    X, Y = grid_of(16, 14, K)
    d = box(X, Y, 0.6, 0.6, 15.4, 13.4, 2.0)
    top = box(X, Y, 1.9, 1.5, 14.1, 11.4, 1.4)
    side = flat(mix((74, 62, 58), (30, 24, 26), smooth(3, 13, Y)), smooth(0.2, -0.2, d))
    face = flat(mix((56, 47, 54), (38, 31, 38), smooth(1, 11, Y)), smooth(0.2, -0.2, top))
    rim = flat((196, 158, 108), np.exp(-((top + 0.1) / 0.22) ** 2) * 0.75 * (0.45 + 0.55 * smooth(11, 2, Y)))
    return ring(over(side, face, rim), 3)


def mouse(which):
    """11 by 13. The button that is meant is red, or for aiming the wheel."""
    X, Y = grid_of(11, 13, K)
    d = np.minimum(ellipse(X, Y, 5.5, 5.4, 4.6, 4.8), ellipse(X, Y, 5.5, 7.6, 4.6, 4.9))
    body = flat(mix((206, 192, 174), (122, 108, 108), np.clip((X + Y) / 20, 0, 1)), smooth(0.15, -0.15, d))
    side = {"left": X < 5.5, "right": X > 5.5}.get(which)
    lit = flat((206, 34, 40), smooth(0.15, -0.15, np.maximum(d + 0.5, Y - 5.6)) * side) if side is not None else flat((206, 34, 40), smooth(0.2, -0.2, box(X, Y, 4.5, 2.6, 6.5, 6.0, 0.9)))
    lines = np.minimum(np.abs(X - 5.5) - 0.24 + 9 * (Y > 5.7), np.abs(Y - 5.9) - 0.24)
    return ring(over(body, lit, flat((26, 18, 24), smooth(0.15, -0.15, np.maximum(lines, d + 0.1)))), 3)


def pad(name):
    """The buttons of a gamepad: round with a letter, shoulders, sticks and the menu button."""
    w, h = {"A": (15, 15), "B": (15, 15), "X": (15, 15), "Y": (15, 15), "LS": (17, 17), "RS": (17, 17)}.get(name, (20, 14))
    X, Y = grid_of(w, h, K)
    letter = {"A": (122, 196, 92), "B": (222, 76, 66), "X": (92, 150, 232), "Y": (236, 190, 72)}.get(name, (236, 220, 190))
    if h == 14:
        shoulder = 5.0 if name[0] in "LR" else 2.5
        d = box(X, Y, 0.9, 0.9, w - 0.9, h - 0.9, shoulder)
    else:
        d = circle(X, Y, w / 2, h / 2, w / 2 - 0.9)
    out = over(flat(mix((62, 54, 64), (26, 22, 30), np.clip(Y / h, 0, 1)), smooth(0.15, -0.15, d)), flat(letter if h == 15 else (190, 164, 128), np.exp(-((d + 0.8) / 0.3) ** 2) * 0.85))
    if name in ("LS", "RS"):
        out = over(out, flat((120, 106, 108), np.exp(-((d + 2.9) / 0.25) ** 2) * 0.6))
    if name == "Menu":
        bars = np.minimum.reduce([box(X, Y, 6.4, y - 0.5, 13.6, y + 0.5, 0.4) for y in (4.6, 7, 9.4)])
        return ring(over(out, flat(letter, smooth(0.15, -0.15, bars))), 3)
    return write(ring(out, 3), name, w / 2, h / 2, 9.5 if len(name) == 1 else 8.0, letter)


def write(rgba, text, x, y, em, colour):
    """Letters of the interface on a picture, centred."""
    font = ImageFont.truetype(str(FONTS / "CrimsonText-Bold.ttf"), round(em * K))
    picture = Image.fromarray(rgba, "RGBA")
    ImageDraw.Draw(picture).text((x * K, (y + em * 0.32) * K), text, font=font, fill=(*(int(c) for c in colour), 255), anchor="ms")
    return np.asarray(picture).copy()


# --- signs ------------------------------------------------------------------------------------------------------------

def sign(w, h, d, colour=(255, 255, 255)):
    return ring(flat(colour, smooth(0.16, -0.16, d)), 3)


def signs():
    X, Y = grid_of(9, 6, K)
    U, V = grid_of(12, 12, K)
    S, T = grid_of(14, 14, K)
    up = polygon(X, Y, [(4.5, 0.9), (8.1, 5.1), (4.5, 4.1), (0.9, 5.1)])
    down = polygon(X, 6 - Y, [(4.5, 0.9), (8.1, 5.1), (4.5, 4.1), (0.9, 5.1)])
    plus = np.minimum(np.maximum(np.abs(U - 6) - 0.62, np.abs(V - 6) - 4.6), np.maximum(np.abs(V - 6) - 0.62, np.abs(U - 6) - 4.6))
    plus = np.minimum(plus, np.abs(U - 6) + np.abs(V - 6) - 1.9)
    becomes = np.minimum(polygon(S, T, [(1.2, 6.3), (8, 6.3), (7.2, 2.6), (13, 7), (7.2, 11.4), (8, 7.7), (1.2, 7.7)]), 99)
    P, Q = grid_of(13, 13, K)
    disc = circle(P, Q, 6.5, 6.5, 5.3)
    tick = polyline(P, Q, [(3.9, 6.6), (5.8, 8.8), (9.3, 4.2)], 0.72)
    check = over(flat(mix((255, 222, 130), (206, 138, 44), np.clip((P + Q) / 18 - 0.2, 0, 1)), smooth(0.15, -0.15, disc)), flat((34, 18, 12), smooth(0.15, -0.15, tick)))
    return {"up": sign(9, 6, up), "down": sign(9, 6, down), "plus": sign(12, 12, plus), "becomes": sign(14, 14, becomes), "check": ring(check, 3)}


def padlock():
    """13 by 15."""
    p = Piece(13, 15, K, 9)
    X, Y = p.X, p.Y
    p.add(np.maximum(np.abs(ellipse(X, Y, 6.5, 5.6, 3.1, 3.8)) - 0.85, Y - 7.5), "steel", 0, 0.9)
    p.add(box(X, Y, 1.7, 6.6, 11.3, 13.6, 1.2), "bronze", 0.6, 1.4)
    p.carve(np.minimum(circle(X, Y, 6.5, 9.2, 1.2), box(X, Y, 5.9, 9.4, 7.1, 12)), 2.0, 0.3)
    return p.render()


def checkbox(on):
    p = Piece(13, 13, K, 12)
    X, Y = p.X, p.Y
    edge = np.minimum.reduce([X, Y, 13 - X, 13 - Y])
    p.add(np.maximum(box(X, Y, 0.8, 0.8, 12.2, 12.2, 1), edge - 2.3), "bronze", 0, 0.8)
    out = over(flat((14, 11, 18), smooth(0.2, -0.2, box(X, Y, 1.4, 1.4, 11.6, 11.6, 0.6))), p.render())
    if on:
        gem = np.abs(X - 6.5) + np.abs(Y - 6.5) - 3.6
        out = over(out, flat(mix((255, 92, 76), (136, 10, 22), np.clip((X + Y) / 9 - 0.9, 0, 1)), smooth(0.15, -0.15, gem)))
    return out


def slider():
    X, Y = grid_of(16, 9, K)
    d = box(X, Y, 0.5, 1.2, 15.5, 7.8, 2.6)
    track = over(flat((10, 8, 13), smooth(0.2, -0.2, d) * 0.95), flat((150, 116, 78), np.exp(-((d + 0.35) / 0.25) ** 2) * 0.8))
    U, V = grid_of(8, 5, K)
    fill = flat(mix((226, 52, 46), (120, 8, 18), np.clip(V / 5, 0, 1)), np.ones(U.shape))
    p = Piece(11, 15, K, 14)
    p.add(polygon(p.X, p.Y, [(5.5, 0.8), (10, 5), (10, 10), (5.5, 14.2), (1, 10), (1, 5)]), "gold", 0, 1.6, 0.5)
    p.add(np.abs(p.X - 5.5) * 1.2 + np.abs(p.Y - 7.5) - 2.6, "wax", 1.5, 1.0, tint=(190, 18, 30))
    return {"slider_track": track, "slider_fill": fill, "slider_knob": p.render()}


def title_plate():
    """Three-slice of 76 by 27 with caps of 26: a banner of dark leather between two points of gold."""
    w, h = 76, 27
    p = Piece(w, h, K, 16)
    X, Y = p.X, p.Y
    x, mid = np.minimum(X, w - X), h / 2
    body = polygon(x, Y, [(6, mid), (15, 3.2), (60, 3.2), (60, h - 3.2), (15, h - 3.2)])
    ground = flat(mix((54, 20, 28), (28, 11, 18), np.clip(Y / h, 0, 1)), smooth(0.2, -0.2, body))
    p.add(np.maximum(body, -body - 1.5), "gold", 0, 0.75, **OLD)
    p.add(np.abs(x - 7.4) + np.abs(Y - mid) * 0.9 - 4.4, "gold", 1.0, 1.5, 0.4, **OLD)
    p.add(np.abs(x - 7.4) + np.abs(Y - mid) * 0.9 - 1.8, "wax", 2.0, 1.0, tint=(190, 18, 30))
    p.add(polygon(x, Y, [(0.5, mid), (4, mid - 1.1), (4, mid + 1.1)]), "gold", 0.4, 0.6)
    return even(over(ground, p.render()), 26, down=False)


def halo():
    """Round light, 64, white for tinting."""
    X, Y = grid_of(64, 64, K // 2)
    r = np.hypot(X - 32, Y - 32) / 32
    return fine.resized(still(np.ones((*X.shape, 3)), np.clip(np.exp(-(r / 0.42) ** 2) * smooth(1, 0.7, r), 0, 1), K // 2), 64 * K // 2, 64 * K // 2)


def vignette():
    """Blood at the edges of the whole screen, stretched over it: 160 by 90 at 2 pixels for a unit."""
    w, h, k = 320, 180, 2
    X, Y = grid_of(w, h, k)
    side = np.minimum.reduce([X / 1.15, Y, (w - X) / 1.15, h - Y])
    corner = np.hypot(np.maximum(0, 52 - np.minimum(X, w - X)), np.maximum(0, 46 - np.minimum(Y, h - Y)))
    veins = px.noise(X, Y, 3, 15, 4) - 0.5
    reach = 15 + 0.20 * corner + 20 * veins
    d = side - reach
    alpha = np.clip(0.92 * smooth(9, -15, d), 0, 1)
    value = mix((116, 4, 14), (34, 0, 6), smooth(0, -16, d))
    return still(to_linear(value / 255), alpha, k)


def blank_white():
    return np.full((4 * K, 4 * K, 4), 255, np.uint8)


# --- by name ------------------------------------------------------------------------------------------------------------

def _named(table, key):
    return lambda: table()[key]


def panel_jobs():
    """For panel_atlas.png."""
    out = {"white": (blank_white,), "window": (window,), "plate": (plate,), "tooltip": (tooltip,), "shadow": (shadow,), "glint": (glint,), "rule": (rule,),
           "selected": (light_ring, GOLD, 1.0, 0.62), "hover": (light_ring, CREAM, 0.85, 0.42), "target": (hooks,), "padlock": (padlock,),
           "tab_on": (tab, True), "tab_hover": (tab, False, True), "tab_off": (tab, False), "scroll_track": (scroll_track,), "scroll_thumb": (scroll_thumb,)}
    for n, shape in ((36, "cell_"), (50, "slot_")):
        for kind in (*RARITY, "Empty", "Locked"):
            out[shape + kind] = (slot, n, kind)
    return out


def kit_jobs():
    """For ui_atlas.png. Some are on both sheets, because every sheet is a layer of its own."""
    out = {"white": (blank_white,), "panel": (window,), "tooltip": (tooltip,), "title_plate": (title_plate,), "key_plate": (key_plate,), "check_on": (checkbox, True), "check_off": (checkbox, False),
           "tab_on": (tab, True), "tab_off": (tab, False), "scroll_track": (scroll_track, 10), "scroll_thumb": (scroll_thumb, 10), "cell": (slot, 36, "Empty"), "cell_hover": (slot, 36, "Common"),
           "cell_selected": (slot, 36, "Legendary"), "halo": (halo,)}
    for which in ("left", "right", "aim"):
        out[f"mouse_{which}"] = (mouse, which)
    for name in ("A", "B", "X", "Y", "LB", "RB", "LT", "RT", "LS", "RS", "Menu"):
        out[f"pad_{name}"] = (pad, name)
    return out
