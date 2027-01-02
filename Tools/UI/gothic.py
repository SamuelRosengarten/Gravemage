"""Blackletter-flavoured capitals for the name of the game: heavy stems, thin joints and wedge feet, cast in old gold."""

import numpy as np

import pixel as px
from pixel import Art, box, curve, ellipse, noise, polygon, polyline, segment

TOP, FOOT, MID, W = 8.0, 54.0, 31.0, 4.3
CELL = 64
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ'-"


def stem(X, Y, cx, t=TOP, b=FOOT, w=W):
    spur = w * 0.95
    return np.minimum.reduce([box(X, Y, cx - w, t + 2, cx + w, b - 2),
                              polygon(X, Y, [(cx - w - spur, t + 1.4), (cx + 1, t - 1.6), (cx + w + 2.4, t + 3.2), (cx + w, t + 8), (cx - w, t + 8.6)]),
                              polygon(X, Y, [(cx - w, b - 8.6), (cx + w, b - 8), (cx + w + spur, b - 1.6), (cx - 1, b + 1.8), (cx - w - 2.4, b - 3.2)])])


def arm(X, Y, x0, x1, y):
    return polygon(X, Y, [(x0, y - 2.4), (x1 - 4, y - 2.6), (x1, y - 5.4), (x1 - 0.6, y + 5.4), (x1 - 5, y + 2.4), (x0, y + 2.6)])


def foot(X, Y, cx, y, up=False):
    s = -1 if up else 1
    return polygon(X, Y, [(cx - 7, y - s * 1), (cx + 7.4, y - s * 2.4), (cx + 3, y - s * 6), (cx - 3, y - s * 6)])


def bowl(X, Y, cx, cy, rx, ry, w=W * 2.1):
    return np.maximum(ellipse(X, Y, cx, cy, rx, ry), -ellipse(X, Y, cx, cy, rx - w, ry - 5.2))


def shape(X, Y, c):
    """Distance field of a letter whose left side is near x = 6, and its width."""
    x = 5
    s = lambda cx, *a, **k: stem(X, Y, x + cx, *a, **k)
    line = lambda a, b, r, q=None: segment(X, Y, (x + a[0], a[1]), (x + b[0], b[1]), r, q)
    least = lambda *parts: np.minimum.reduce(parts)
    right_of = lambda d, cut: np.where(X > x + cut, d, 9.0)
    if c == "A":
        return least(line((18, TOP + 1), (5, FOOT - 3), 2.2), line((17, TOP + 2), (29, FOOT - 3), W), line((9, 39), (26, 38), 1.9), foot(X, Y, x + 5, FOOT), foot(X, Y, x + 30, FOOT),
                     polygon(X, Y, [(x + 11, TOP + 1), (x + 18, TOP - 5), (x + 22, TOP + 8)])), 36
    if c == "B":
        return least(s(8), right_of(bowl(X, Y, x + 14, 20, 14, 13), 9), right_of(bowl(X, Y, x + 15, 42, 17, 13.4), 9)), 34
    if c in "CG":
        ring = np.maximum(bowl(X, Y, x + 18, MID, 17.6, 24), -polygon(X, Y, [(x + 24, 19), (x + 44, 14), (x + 44, 46), (x + 24, 43)]))
        parts = [ring, polygon(X, Y, [(x + 24, TOP + 1), (x + 31.5, TOP), (x + 30.6, TOP + 14), (x + 25, TOP + 8)])]
        parts.append(s(28, 32, 53) if c == "G" else polygon(X, Y, [(x + 23, FOOT - 7), (x + 32, FOOT - 13), (x + 29, FOOT - 2)]))
        return least(*parts), 37 if c == "G" else 34
    if c == "D":
        return least(right_of(bowl(X, Y, x + 17, MID, 17.2, 24), 11), s(8), box(X, Y, x + 6, TOP, x + 17, TOP + 5), box(X, Y, x + 6, FOOT - 5, x + 17, FOOT)), 36
    if c in "EF":
        parts = [s(8), arm(X, Y, x + 8, x + 28, TOP + 3), arm(X, Y, x + 8, x + 22, MID - 1)]
        return least(*parts, *([arm(X, Y, x + 8, x + 29, FOOT - 4)] if c == "E" else [])), 31 if c == "E" else 30
    if c == "H":
        return least(s(8), s(28), line((8, MID), (28, MID - 1), 2.2)), 37
    if c == "I":
        return s(9), 19
    if c == "J":
        return least(s(17, TOP, 46), polyline(X, Y, [(x + px_, y) for px_, y in curve([(17, 40), (17, 56), (3, 52)])], W, 1.8)), 27
    if c == "K":
        return least(s(8), line((12, 33), (27, TOP + 4), 2.2), line((15, 28), (28, FOOT - 4), W), foot(X, Y, x + 30, FOOT), foot(X, Y, x + 27, TOP, True)), 36
    if c == "L":
        return least(s(8), arm(X, Y, x + 8, x + 29, FOOT - 4)), 30
    if c == "M":
        return least(s(7, w=2.6), s(37), line((8, TOP + 2), (22, 42), W * 0.95), line((36, TOP + 3), (22, 42), 2.0)), 46
    if c == "N":
        return least(s(7, w=2.6), s(31, w=2.6), line((7, TOP + 2), (31, FOOT - 3), W)), 39
    if c in "OQ":
        d = least(bowl(X, Y, x + 18, MID, 17.4, 24), box(X, Y, x + 17.2, TOP + 5, x + 18.6, FOOT - 5))
        return (least(d, line((19, 44), (34, 58), W * 0.9, 1.0)) if c == "Q" else d), 37
    if c in "PR":
        parts = [s(8), right_of(bowl(X, Y, x + 14, 22, 16, 14.6), 9)]
        return least(*parts, *([line((16, 34), (28, FOOT - 4), W), foot(X, Y, x + 30, FOOT)] if c == "R" else [])), 35 if c == "R" else 32
    if c == "S":
        spine = [(x + a, b) for a, b in curve([(27, 15), (20, 4), (-2, 10), (7, 27), (30, 32), (31, 52), (14, 55), (4, 46)], 30)]
        body = polyline(X, Y, spine, 3.0)
        middle = polyline(X, Y, spine[9:22], 4.8)
        return least(body, middle, polygon(X, Y, [(x + 21, 8), (x + 29.5, 7), (x + 28.4, 20)]), polygon(X, Y, [(x + 3, 42), (x + 11, 54), (x + 2, 55)])), 32
    if c == "T":
        return least(s(17), arm(X, Y, x + 17, x + 34, TOP + 3), polygon(X, Y, [(x + 17, TOP + 0.6), (x + 4, TOP + 0.4), (x, TOP - 2.4), (x + 0.6, TOP + 8.4), (x + 5, TOP + 5.4), (x + 17, TOP + 5.6)])), 35
    if c == "U":
        return least(s(8, TOP, 48), s(28), polygon(X, Y, [(x + 4, 44), (x + 12, 43), (x + 19, 49), (x + 28, 44), (x + 28, 50), (x + 15, 56.4)])), 37
    if c == "V":
        return least(line((6, TOP + 3), (18, FOOT - 1), W, 2.4), line((30, TOP + 3), (18, FOOT - 1), 2.0), foot(X, Y, x + 6, TOP, True), foot(X, Y, x + 30, TOP, True)), 35
    if c == "W":
        return least(line((6, TOP + 3), (15, FOOT - 1), W, 2.4), line((25, TOP + 8), (15, FOOT - 1), 1.9), line((24, TOP + 3), (34, FOOT - 1), W, 2.4), line((44, TOP + 3), (34, FOOT - 1), 1.9),
                     foot(X, Y, x + 6, TOP, True), foot(X, Y, x + 24, TOP, True), foot(X, Y, x + 44, TOP, True)), 49
    if c == "X":
        return least(line((7, TOP + 3), (28, FOOT - 3), W), line((28, TOP + 3), (7, FOOT - 3), 2.0), *(foot(X, Y, x + a, b, u) for a, b, u in ((7, TOP, True), (28, TOP, True), (7, FOOT, False), (29, FOOT, False)))), 35
    if c == "Y":
        return least(line((6, TOP + 3), (17, 32), W), line((30, TOP + 3), (18, 33), 2.1), s(18, 31), foot(X, Y, x + 6, TOP, True), foot(X, Y, x + 30, TOP, True)), 35
    if c == "Z":
        return least(arm(X, Y, x + 4, x + 29, TOP + 3), arm(X, Y, x + 6, x + 32, FOOT - 4), line((26, TOP + 4), (8, FOOT - 6), W * 0.8)), 34
    if c == "'":
        return polygon(X, Y, [(x + 1, TOP - 1), (x + 9, TOP - 1), (x + 4, TOP + 13)]), 11
    return polygon(X, Y, [(x, MID - 1), (x + 14, MID - 3), (x + 14, MID + 2), (x, MID + 4)]), 17


def glyph(c):
    """Sprite and advance. The left 4 pixels and the top 5 are room for the outline."""
    a = Art(CELL, CELL)
    d, advance = shape(a.X, a.Y, c)
    d = d + 0.5 * (noise(a.X, a.Y, 8 + ord(c), 4) - 0.5)
    a.put(d - 2.4, "gold", 0.0)
    a.put(d - 1.2, "blood", 0.22)
    fade = 0.15 * (MID - a.Y) / 23
    a.put(d, "gold", a.lit(d, 2.8, 0.55, 0.85) + fade + 0.12 * (noise(a.X, a.Y, 5, 5) - 0.5))
    out = a.resolve(0.5)[:, :min(CELL, advance + 9)]
    # Old blood on the feet.
    y, x = np.mgrid[0:out.shape[0], 0:out.shape[1]].astype(float)
    low = (noise(x + 40 * ord(c), y, 77, 6) + (y - 52) / 24 > 0.66) & (out[..., 3] > 0) & (out[..., :3].sum(axis=2) > 120)
    shade = np.clip((out[..., :3].mean(axis=2) / 255 * 6 + 1).astype(int), 0, 6)
    out[low, :3] = px.RAMPS["blood"][shade][low]
    return out, advance


def logo():
    """GRAVETOLL for the title screen: a tall G that holds the word, violet fire in the cracks and fresh blood on the feet."""
    w, h, base = 400, 122, 88  # base is the line the letters stand on
    a = Art(w, h)
    d = np.full(a.X.shape, 99.0)
    cracks = np.full(a.X.shape, 99.0)
    x, feet = 4.0, []
    kerning = {"RA": -3, "AV": -7, "VE": -2, "ET": 4, "TO": -4, "OL": -1}
    word = "GRAVETOLL"
    for i, c in enumerate(word):
        k = 1.62 if i == 0 else 1.18
        top = base - (FOOT - TOP) * k + (15 if i == 0 else 0)
        near = slice(max(0, int((x - 8) * px.SS)), int((x + 66 * k) * px.SS))
        X, Y = (a.X[:, near] - x) / k, (a.Y[:, near] - top) / k + TOP
        part, advance = shape(X, Y, c)
        d[:, near] = np.minimum(d[:, near], part * k)
        feet.append((x, advance * k, top + (FOOT - TOP) * k, i))
        x += advance * k + kerning.get(word[i:i + 2], 0) + (-10 if i == 0 else 1)
    d = d + 1.0 * (noise(a.X, a.Y, 8, 4) - 0.5)

    # The bar of the G runs on below the word and ends in a blade.
    y = base + 11
    blade = polygon(a.X, a.Y, [(58, y - 3.4), (300, y - 2.4), (372, y + 1.5), (300, y + 4.2), (58, y + 4.6)])
    a.put(blade - 2.0, "gold", 0.0)
    a.put(blade, "steel", a.lit(blade, 2.6, 0.5, 0.85) + 0.12 * (noise(a.X, a.Y, 9, 6) - 0.5))
    a.put((blade < -0.6) & (np.abs(a.Y - y - 0.5) < 0.5) & (a.X < 320), "steel", 0.12)

    a.put(d - 3.2, "gold", 0.0)
    a.put(d - 1.7, "blood", 0.24)
    fade = 0.2 * (base - 26 - a.Y) / 30
    a.put(d, "gold", a.lit(d, 3.6, 0.56, 0.9) + fade + 0.13 * (noise(a.X, a.Y, 5, 6) - 0.5))
    # Old cracks.
    vein = np.abs(noise(a.X, a.Y * 0.8, 23, 24, 2) - 0.5)
    a.put((d < -0.4) & (vein < 0.016) & (noise(a.X, a.Y, 29, 40, 1) > 0.45), "gold", 0.06)

    # Blood that ran down the feet.
    rng = np.random.default_rng(12)
    run = np.full(a.X.shape, 99.0)
    for left, width, foot_y, i in feet:
        for u in (0.24, 0.5, 0.78):
            cx, length = left + width * u + rng.uniform(-3, 3) + 4, rng.uniform(4, 17)
            column = min(int(cx * px.SS), d.shape[1] - 1)
            rows = np.flatnonzero(d[:, column] < -1)
            if rows.size and rng.random() < 0.72:
                y0 = rows[-1] / px.SS
                near = slice(max(0, int((cx - 5) * px.SS)), int((cx + 5) * px.SS))
                X, Y = a.X[:, near], a.Y[:, near]
                drop = np.minimum(segment(X, Y, (cx, y0 - 5), (cx, y0 + length), 1.7, 0.8), px.circle(X, Y, cx, y0 + length, 1.7))
                run[:, near] = np.minimum(run[:, near], drop)
    stained = (noise(a.X, a.Y, 77, 7) + (a.Y - base) / 40 > 0.44) & (d < 0) & (a.Y < base + 16)
    light = a.lit(np.minimum(d, run), 3.0, 0.52, 0.8)
    a.put(run - 1.3, "blood", 0.0)
    a.put(stained | (run < 0), "blood", light)
    # The spark of the mage, in the second A.
    left, width, _, _ = feet[6]
    cx, cy = left + width * 0.5 + 2.5, base - 27.0
    dx, dy = np.abs(a.X - cx), np.abs(a.Y - cy)
    u, v = np.abs(a.X - cx + a.Y - cy) * 0.707, np.abs(a.X - cx - a.Y + cy) * 0.707
    star = np.minimum.reduce([dx + dy * 5 - 15, dy + dx * 5 - 17, u + v * 5 - 8, v + u * 5 - 8, np.hypot(dx, dy) - 3.6])
    a.put(star - 2.0, "arcane", 0.12)
    a.put(star - 0.9, "arcane", 0.5)
    a.put(star, "arcane", np.clip(1.0 - np.hypot(dx, dy) / 26, 0.6, 1))
    out = px.add_outline(a.resolve(0.5))
    solid = out[..., 3] > 0
    rows, columns = np.flatnonzero(solid.any(1)), np.flatnonzero(solid.any(0))
    return out[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]
