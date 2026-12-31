"""Frames, bars, medallion, crest, lettering and blood of the interface."""

import numpy as np

import pixel as px
from pixel import Art, box, circle, curve, ellipse, grid, noise, polygon, polyline, relief, segment

px.RAMPS["bright"] = np.array([[42, 18, 10], [100, 48, 18], [160, 92, 28], [214, 146, 46], [250, 200, 88], [255, 236, 160], [255, 252, 226]], np.uint8)
px.RAMPS["dull"] = np.array([[14, 11, 16], [32, 26, 31], [54, 44, 45], [80, 67, 61], [108, 92, 78], [138, 122, 101]], np.uint8)

SLOT = 42
ICON_INSET = 5

CORNER = grid("""
..2333.....
.355543333.
2554355443.
3543.3543..
3535.35....
3454353....
.334543....
.34.33.....
.343.......
.33........
...........
""")


def corners(size_w, size_h, motif):
    """The motif in all four corners. Mirrored as a height map, so that the light still comes from the top left."""
    h = np.zeros((size_h, size_w))
    m = np.maximum(motif, motif.T)
    n = len(m)
    h[:n, :n] = m
    h[:n, -n:] = np.maximum(h[:n, -n:], m[:, ::-1])
    h[-n:, :n] = np.maximum(h[-n:, :n], m[::-1])
    h[-n:, -n:] = np.maximum(h[-n:, -n:], m[::-1, ::-1])
    return h


def ring(w, h, inset, level):
    y, x = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([x, y, w - 1 - x, h - 1 - y])
    return np.where(edge == inset, level, 0)


def stain(rgba, seed, amount=0.3, centre=None, reach=12, ramp="gore"):
    """Dried blood on whatever is already painted."""
    h, w = rgba.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(float)
    n = noise(x, y, seed, 5, 3)
    if centre:
        n = n + 0.3 - np.hypot(x - centre[0], y - centre[1]) / reach * 0.5
    here = (n > 1 - amount) & (rgba[..., 3] == 255)
    light = rgba[..., :3].mean(axis=2) / 255
    colours = px.RAMPS[ramp]
    index = np.clip((light * 5.2 + 1.2).astype(int), 0, len(colours) - 1)
    rgba[here, :3] = colours[index][here]
    return rgba


def slot_frame(ramp="gold", seed=1, blood=None, n=SLOT):
    """Blood is the point the stain spreads from, if there is one."""
    h = ring(n, n, 1, 3) + ring(n, n, 2, 2)
    h[1, 1] = h[1, -2] = h[-2, 1] = h[-2, -2] = 0
    motif = corners(n, n, CORNER)
    # The motif may not cover the picture by more than its tips.
    h = np.maximum(h, motif)
    out = px.blank(n, n)
    y, x = np.mgrid[0:n, 0:n]
    edge = np.minimum.reduce([x, y, n - 1 - x, n - 1 - y])
    out[(edge == 3) | (edge == 4)] = (13, 9, 15, 255)
    out[edge == 4] = (24, 18, 28, 255)
    metal = relief(h, ramp, 0.3, 0.08, 0.13)
    px.paste(out, metal, 0, 0)
    out = px.add_outline(out)
    # Shadow of the frame on the picture.
    for k, alpha in ((5, 110), (6, 45)):
        shadow = (edge == k) & (out[..., 3] == 0) & ((x < n // 2) | (y < n // 2))
        out[shadow] = (8, 5, 10, alpha)
    for i in range(6, n - 6):  # studs along the rails
        if i % 10 == 0:
            for a, b in ((1, i), (n - 2, i), (i, 1), (i, n - 2)):
                out[a, b, :3] = px.RAMPS[ramp][-2]
    return stain(out, seed, 0.3, blood, 13) if blood else out


def slot_glow(n):
    """Light around a frame of n pixels, 3 wide. White, for tinting."""
    glow = px.blank(n + 6, n + 6)
    y, x = np.mgrid[0:n + 6, 0:n + 6]
    edge = np.minimum.reduce([x, y, n + 5 - x, n + 5 - y])
    for k, alpha in ((0, 36), (1, 84), (2, 150)):
        glow[edge == k] = (255, 255, 255, alpha)
    for a in ((0, 0), (0, -1), (-1, 0), (-1, -1)):
        glow[a] = 0
    return glow


def slot_selected():
    return px.paste(px.tint(slot_glow(SLOT), (255, 176, 64)), slot_frame("bright"), 3, 3)


def slot_back(size=32):
    """Empty slot, where the picture would be."""
    a = Art(size, units=32)
    r = np.hypot(a.X - 16, a.Y - 16) / 22
    a.put(np.ones(a.X.shape, bool), "dark", 0.52 - 0.35 * r + 0.25 * (noise(a.X, a.Y, 4, 6) - 0.5))
    return a.resolve(0.9)


def lock_overlay(size=32):
    """Two chains and a padlock over a dark slot."""
    a = Art(size, units=32)
    for flip in (False, True):
        X = 32 - a.X if flip else a.X
        for i in range(9):
            c = 0.6 + i * 3.9
            if i % 2:
                d = np.abs(ellipse(X, a.Y, c, c, 2.7, 1.5, np.pi / 4)) - 0.55
            else:
                d = segment(X, a.Y, (c - 1.7, c - 1.7), (c + 1.7, c + 1.7), 0.75)
            a.put(d - 0.8, "iron", 0.0)
            a.put(d, "iron", a.lit(d, 0.8, 0.5, 0.6))
    shackle = np.maximum(np.abs(ellipse(a.X, a.Y, 16, 11, 4.2, 4.8)) - 0.95, a.Y - 13)
    a.put(shackle - 0.9, "iron", 0.0)
    a.put(shackle, "iron", a.lit(shackle, 1, 0.72, 0.6))
    body = box(a.X, a.Y, 9.6, 12, 22.4, 21.6, 1.4)
    a.put(body - 0.9, "iron", 0.0)
    a.solid(body, "gold", 1.6, 0.56, 0.7)
    a.put(np.minimum(circle(a.X, a.Y, 16, 15.6, 1.5), box(a.X, a.Y, 15.2, 16, 16.8, 19.4)), "gold", 0.02)
    return a.resolve(0.4)


def cooldown_frame(remaining, n=32, dark=196):
    """Clock sweep over a picture. The covered part shrinks clockwise, with a bright edge."""
    out = px.blank(n, n)
    y, x = np.mgrid[0:n, 0:n] + 0.5
    c = n / 2
    turn = (np.arctan2(x - c, c - y) / (2 * np.pi)) % 1.0
    start = 1 - remaining
    covered = turn >= start
    out[covered] = (7, 5, 14, dark)
    grid_ = (np.arange(n)[:, None] + np.arange(n)[None, :]) % 2 == 0
    out[covered & (turn < start + 0.03) & grid_] = (7, 5, 14, 120)
    if 0 < remaining < 1:
        angle = start * 2 * np.pi
        dx, dy = np.sin(angle), -np.cos(angle)
        along, off = (x - c) * dx + (y - c) * dy, np.abs((x - c) * dy - (y - c) * dx)
        out[(along > 0) & (off < 0.6)] = (255, 226, 150, 255)
        out[(along > 0) & (off >= 0.6) & (off < 1.5)] = (226, 126, 48, 130)
    return out


def key_plate():
    """Nine-slice with 4 pixel borders."""
    n, m = 15, 14
    y, x = np.mgrid[0:m, 0:n]
    edge = np.minimum.reduce([x, y, n - 1 - x, m - 1 - y])
    out = px.blank(n, m)
    out[edge >= 2] = (*px.RAMPS["dark"][2], 255)
    out[(edge >= 2) & (y < 5)] = (*px.RAMPS["dark"][3], 255)
    h = ring(n, m, 1, 2)
    for c in ((1, 1), (1, -2), (-2, 1), (-2, -2)):
        h[c] = 0
    for c in ((2, 2), (2, -3), (-3, 2), (-3, -3)):
        h[c] = 3
    px.paste(out, relief(h, "gold", 0.38, 0.08, 0.12), 0, 0)
    out[(edge == 0)] = 0
    return px.add_outline(out)


def panel(blood=True):
    """Nine-slice with 16 pixel corners. The middle is panel_fill, drawn as a tile."""
    n = 48
    h = np.maximum(ring(n, n, 1, 3), ring(n, n, 2, 2))
    h[1, 1] = h[1, -2] = h[-2, 1] = h[-2, -2] = 0
    h = np.maximum(h, ring(n, n, 5, 1))
    big = np.zeros((16, 16))
    big[:11, :11] = np.maximum(CORNER, CORNER.T)
    tail = grid("""
...........33...
............343.
..........34453.
...........33...
""")
    big[1:5] = np.maximum(big[1:5], tail)
    h = np.maximum(h, corners(n, n, big))
    out = px.blank(n, n)
    y, x = np.mgrid[0:n, 0:n]
    edge = np.minimum.reduce([x, y, n - 1 - x, n - 1 - y])
    out[edge >= 2] = (*px.RAMPS["dark"][2], 250)
    out[(edge == 3) | (edge == 4) | (edge == 6)] = (*px.RAMPS["dark"][0], 255)
    px.paste(out, relief(h, "gold", 0.28, 0.08, 0.12), 0, 0)
    out[16:32, 16:32] = 0
    out[edge == 0] = 0
    out = px.add_outline(out)
    out[16:32, 16:32] = 0
    if blood:
        stain(out, 5, 0.36, (n - 5, 6), 15)
        stain(out, 9, 0.3, (4, n - 8), 11)
    return out


def panel_fill():
    """64 pixel tile of dark hammered iron and leather."""
    y, x = np.mgrid[0:64, 0:64].astype(float)
    wave = sum(np.cos(2 * np.pi * (a * x + b * y) / 64 + p) * w for a, b, p, w in
               ((1, 2, .3, 1), (3, -1, 1.9, .8), (-2, 5, 4.1, .6), (6, 3, 2.2, .5), (5, -7, .7, .5), (11, 4, 3.3, .35), (-9, 12, 5.0, .35)))
    speck = np.random.default_rng(3).random((64, 64))
    value = 0.36 + 0.045 * wave + 0.09 * (speck - 0.5)
    colours = px.RAMPS["dark"]
    index = np.clip(np.floor(value * 6 + np.tile(px.BAYER, (16, 16)) * 0.8), 1, 3).astype(int)
    out = px.blank(64, 64)
    out[..., :3] = colours[index]
    out[..., 3] = 250
    return out


# --- bars -----------------------------------------------------------------------------------------------------------

def bar_frame(inner_height, left, right, mid=16, crown=False):
    """Three-slice: left cap, tile of 16 pixels, right cap. The hole starts at x = left and y = 4."""
    w, h = left + mid + right, inner_height + 8
    a = Art(w, h)
    cy = h / 2
    x1 = left + mid
    rail = box(a.X, a.Y, 1.2 if left < 8 else left - 3.2, 1.2, x1 + 3, h - 1.2, 0.5)
    parts = [rail]
    for tip, base, direction in ((w - 1.2, x1, 1), (1.2, left, -1)):
        if (direction == 1 and right < 10) or (direction == -1 and left < 10):
            continue
        reach = abs(tip - base)
        parts.append(polygon(a.X, a.Y, [(base + direction * 0.5, 0.9), (base + direction * reach * 0.45, 1.2), (base + direction * reach * 0.62, cy - 2.6),
                                        (tip, cy), (base + direction * reach * 0.62, cy + 2.6), (base + direction * reach * 0.45, h - 1.2), (base + direction * 0.5, h - 0.9)]))
    outer = np.minimum.reduce(parts)
    hole = box(a.X, a.Y, left, 4, x1, 4 + inner_height)
    metal = np.maximum(outer, -(hole - 1))
    a.put(outer, "gold", 0.02)
    a.put(metal, "gold", a.lit(metal, 1.1, 0.5, 0.75))
    a.put(hole - 1, "gold", 0.0)
    a.put(hole, "dark", 0.18 + 0.4 * np.clip((a.Y - 4) / inner_height, 0, 1))
    for tip, base, direction in ((w - 1.2, x1, 1), (1.2, left, -1)):
        reach = abs(tip - base)
        if reach < 10:
            continue
        cx = base + direction * reach * 0.42
        gem = np.abs(a.X - cx) + np.abs(a.Y - cy) * 0.9 - min(3.4, reach * 0.24)
        a.put(gem - 1.1, "gold", 0.0)
        if crown:
            a.put(gem, "blood", np.where(a.Y < cy, 0.72, 0.45) - 0.04 * (a.X - cx))
        else:
            a.put(gem, "gold", np.where((a.X - cx) + (a.Y - cy) < 0, 0.95, 0.5))
        for s in (-1, 1):
            a.put(segment(a.X, a.Y, (base + direction * 2.4, cy + s * (inner_height / 2 - 0.6)), (base + direction * reach * 0.4, cy + s * (inner_height / 2 + 0.4)), 0.45), "gold", 0.05)
    out = px.add_outline(np.pad(a.resolve(0.25), ((0, 0), (0, 0), (0, 0))))
    return out


# --- boss ---------------------------------------------------------------------------------------------------------

def boss_crest():
    """Horned skull between two gold wings. 76 by 34 pixels, sits on the upper rail of the boss bar."""
    a = Art(76, 34)
    X, Y = a.X, a.Y
    c = 38
    M = np.abs(X - c)
    for i, (tip, w) in enumerate((((36, 25.6), 2.6), ((29, 20), 2.3), ((22, 15.4), 2.0))):
        d = polygon(M, Y, curve([(6, 28), (18, 28 - 3 * i), tip], 10) + curve([tip, (16, 23.4 - 4.4 * i), (6, 20 - 2 * i)], 10))
        a.put(d - 0.9, "gold", 0.0)
        a.put(d, "gold", a.lit(d, w, 0.5, 0.85))
    horn = curve([(6.5, 13), (15, 12), (18, 7), (14.6, 1.2)], 16)
    d = polyline(M, Y, horn, 3.0, 0.5)
    a.put(d - 0.9, "bone", 0.0)
    a.put(d, "leather", a.lit(d, 2.6, 0.55, 0.8) - 0.2 * (np.sin(Y * 2.1 + M * 0.8) > 0.55))
    skull = np.minimum.reduce([ellipse(X, Y, c, 14.4, 9.4, 9.2), polygon(X, Y, [(c - 7.4, 17), (c + 7.4, 17), (c + 5, 24), (c + 4.4, 30), (c - 4.4, 30), (c - 5, 24)])])
    a.put(skull - 1.0, "bone", 0.0)
    a.put(skull, "bone", a.lit(skull, 5, 0.64, 0.75))
    a.put((ellipse(M, Y, 6.6, 21.6, 1.8, 2.6) < 0), "bone", 0.3)
    socket = polygon(M, Y, [(1.6, 16.6), (6.4, 13.2), (8, 16.4), (5.6, 20), (2.6, 19.4)])
    a.put(socket - 0.5, "bone", 0.0)
    a.put(ellipse(M, Y, 4.6, 16.9, 1.7, 1.2), "fire", 0.72)
    a.put(ellipse(M, Y, 4.5, 16.8, 0.8, 0.7), "fire", 1.0)
    a.put(polygon(M, Y, [(-0.1, 19.4), (1.9, 23.2), (-0.1, 22.6)]), "bone", 0.02)
    for x in (0, 2.1, 4.1):
        a.put((np.abs(M - x) < 0.42) & (Y > 25) & (Y < 31), "bone", 0.12)
    a.put((np.abs(Y - 27.4) < 0.4) & (M < 4.6), "bone", 0.18)
    a.put(polyline(X, Y, [(40, 5.6), (41.4, 8.4), (39.8, 10), (42, 12.4)], 0.4), "bone", 0.1)
    for side in (-1, 1):
        a.put(segment(X, Y, (c + side * 1.6, 13), (c + side * 7.6, 11), 0.6), "bone", 0.12)
    out = px.add_outline(a.resolve(0.4))
    return stain(out, 16, 0.32, (44, 24), 11, "blood")


# --- lettering and ornaments ----------------------------------------------------------------------------------------

def flourish(side):
    """Tapering line with a curl, 96 by 15 pixels. Side is where the centre piece is: 1 right, -1 left."""
    a = Art(96, 15)
    X = a.X if side == 1 else 96 - a.X
    Y = a.Y
    parts = [polygon(X, Y, [(2, 7.5), (70, 6.2), (96, 6.0), (96, 9.0), (70, 8.8)])]
    parts.append(polyline(X, Y, curve([(94, 7.5), (84, 0.5), (72, 0.5), (70, 4.6), (76, 5)], 20), 1.1, 0.7))
    parts.append(polyline(X, Y, curve([(80, 7.8), (70, 14.5), (58, 14.4), (57, 10.4), (62, 10.4)], 20), 1.0, 0.6))
    parts.append(np.abs(X - 46) * 0.55 + np.abs(Y - 7.5) - 2.6)
    parts.append(np.abs(X - 28) * 0.6 + np.abs(Y - 7.5) - 1.7)
    d = np.minimum.reduce(parts)
    a.put(d, "gold", a.lit(d, 1.2, 0.62, 0.8))
    return px.add_outline(a.resolve(0.25))


def flourish_centre():
    a = Art(23, 19)
    gem = np.abs(a.X - 11.5) * 0.9 + np.abs(a.Y - 9.5) - 7.6
    a.put(gem, "gold", a.lit(gem, 1.8, 0.56, 0.8))
    a.put(gem + 2.6, "gold", 0.0)
    a.put(gem + 3.4, "blood", np.where(a.X + a.Y < 21, 0.78, 0.45))
    a.put(circle(a.X, a.Y, 10, 7.6, 0.8), "blood", 1.0)
    return px.add_outline(a.resolve(0.3))


def letter(X, Y, char, x):
    """Condensed gothic capitals, 46 units high from y = 8 to y = 54. Returns the distance and the advance."""
    top, foot, mid = 8.0, 54.0, 31.0
    w = 4.3

    def stem(cx, t=top, b=foot):
        spur = 4.0
        return np.minimum.reduce([box(X, Y, cx - w, t + 2, cx + w, b - 2),
                                  polygon(X, Y, [(cx - w - spur, t + 1.4), (cx + 1, t - 1.6), (cx + w + 2.4, t + 3.2), (cx + w, t + 8), (cx - w, t + 8.6)]),
                                  polygon(X, Y, [(cx - w, b - 8.6), (cx + w, b - 8), (cx + w + spur, b - 1.6), (cx - 1, b + 1.8), (cx - w - 2.4, b - 3.2)])])

    def arm(points):
        return polygon(X, Y, points)

    if char == "I":
        return stem(x + 9), 20
    if char == "Y":
        parts = [polyline(X, Y, [(x + 6, top + 3), (x + 9, 22), (x + 18, 32)], w * 0.95), polyline(X, Y, [(x + 31, top + 3), (x + 27, 23), (x + 18, 33)], w * 0.62),
                 box(X, Y, x + 18 - w, 29, x + 18 + w, foot - 2), stem(x + 18, 33),
                 arm([(x - 1.6, top + 2), (x + 6, top - 2.4), (x + 12, top + 3), (x + 9, top + 7)]), arm([(x + 25, top + 3), (x + 31, top - 2.4), (x + 37.6, top + 2), (x + 30, top + 7)])]
        return np.minimum.reduce(parts), 37
    if char in "OD":
        bowl = np.maximum(ellipse(X, Y, x + 17, mid, 17.2, 24), -ellipse(X, Y, x + 17, mid, 8.0, 18.6))
        slit = polygon(X, Y, [(x + 15.8, top + 5), (x + 17.4, top + 5), (x + 17.4, foot - 6), (x + 15.8, foot - 6)]) if char == "O" else np.full(X.shape, 9.0)
        d = np.minimum(bowl, slit - 0.2)
        if char == "D":
            d = np.minimum(np.where(X > x + 11, bowl, 9.0), stem(x + 8))
            d = np.minimum(d, polygon(X, Y, [(x + 6, top + 0.5), (x + 18, top - 1), (x + 18, top + 5.4), (x + 6, top + 6)]))
            d = np.minimum(d, polygon(X, Y, [(x + 6, foot - 6), (x + 18, foot - 5.4), (x + 18, foot + 1), (x + 6, foot - 0.5)]))
        return d, 37
    if char == "U":
        return np.minimum.reduce([stem(x + 7, top, foot - 6), stem(x + 27), polygon(X, Y, [(x + 3, 44), (x + 11, 43), (x + 18, 49), (x + 27, 44), (x + 27, 50), (x + 14, 56.4)])]), 37
    if char == "E":
        parts = [stem(x + 8)]
        for y, r in ((top + 3, 27), (mid - 1, 21), (foot - 4, 28)):
            parts.append(polygon(X, Y, [(x + 8, y - 2.4), (x + r - 4, y - 2.6), (x + r, y - 5.4), (x + r - 0.6, y + 5.4), (x + r - 5, y + 2.4), (x + 8, y + 2.6)]))
        return np.minimum.reduce(parts), 31
    return np.full(X.shape, 9.0), 17


def you_died():
    """YOU DIED in wet red letters with drips. 278 by 86 pixels."""
    a = Art(278, 86)
    d, x = np.full(a.X.shape, 99.0), 10
    edges = []
    for char in "YOU DIED":
        near = slice(max(0, (x - 14) * px.SS), (x + 52) * px.SS)  # only around the letter, which is much faster
        part, advance = letter(a.X[:, near], a.Y[:, near], char, x)
        d[:, near] = np.minimum(d[:, near], part)
        edges.append((char, x, advance))
        x += advance + 2
    rough = d + 0.9 * (noise(a.X, a.Y, 8, 3.2) - 0.5)
    rng = np.random.default_rng(6)
    drips = np.full(a.X.shape, 99.0)
    for char, left, advance in edges:
        for k in range(0 if char == " " else 3):
            dx = left + advance * (0.2 + 0.27 * k) + rng.uniform(-2, 2)
            length = rng.uniform(4, 24) * (0.5 if k == 1 else 1)
            if d[int(50 * px.SS), min(int(dx * px.SS), d.shape[1] - 1)] < 0.5:  # hangs from a letter
                near = slice(max(0, int(dx - 9) * px.SS), int(dx + 9) * px.SS)
                X, Y = a.X[:, near], a.Y[:, near]
                run = np.minimum(segment(X, Y, (dx, 47), (dx, 55 + length), 1.7, 0.7), circle(X, Y, dx, 55 + length, 1.7))
                drips[:, near] = np.minimum(drips[:, near], run)
    whole = np.minimum(rough, drips)
    a.put(whole - 2.2, "blood", 0.0)
    shade = 0.13 * (54 - a.Y) / 46 + 0.2 * (noise(a.X, a.Y * 0.6, 14, 6) - 0.5)
    a.put(whole, "blood", a.lit(whole, 3.0, 0.47, 0.8) + shade)
    out = px.add_outline(a.resolve(0.6))
    return out


DRIPS = (6, 8, 11, 7)


def drip(index):
    """A finger of blood: a body that may be stretched downward, and its rounded end with a heavy drop."""
    r = DRIPS[index] / 2
    width = DRIPS[index] + 4
    a = Art(width, 20)
    c = width / 2
    neck = np.where(a.Y < 8, r - 0.12 * r * np.sin(a.Y / 8 * np.pi), r)
    column = np.where(a.Y < 14, np.abs(a.X - c) - neck, 99)
    d = np.minimum(column, ellipse(a.X, a.Y, c, 13.4, r * 1.12, 5.2))
    light = 0.37 - 0.27 * (a.X - c) / r + 0.12 * np.clip((a.Y - 7) / 4, 0, 1) - 0.25 * np.clip((a.Y - 13) / 5, 0, 1)
    a.put(d, "blood", light)
    a.put(ellipse(a.X, a.Y, c - r * 0.42, 12.4, max(r * 0.2, 0.55), 2.0), "blood", 0.97)
    tip = px.add_outline(a.resolve(0.35), (24, 3, 9))
    return np.repeat(tip[:1], 4, 0), tip


def curtain():
    """Upper edge of the death screen, a tile of 128 by 30."""
    a = Art(128, 30)
    w = 2 * np.pi / 128
    edge = 17 + 4.5 * np.sin(3 * w * a.X + 1) + 3 * np.sin(7 * w * a.X) + 1.6 * np.sin(13 * w * a.X + 2)
    d = a.Y - edge
    slope = np.gradient(edge, axis=1) * px.SS
    a.put(d, "blood", 0.36 + 0.3 * np.clip(slope, -1, 1) * np.clip(1 + d / 9, 0, 1) - 0.2 * np.clip(1 + d / 3, 0, 1) + 0.02 * np.sin(5 * w * a.X))
    return px.add_outline(a.resolve(0.5), (24, 3, 9))


def splat(seed, w, h, drops=26):
    """A pool with thick arms of different lengths and drops flung further out."""
    a = Art(w, h)
    rng = np.random.default_rng(seed)
    cx, cy, k = w * 0.5, h * 0.5, w / h
    d = np.full(a.X.shape, 99.0)
    for _ in range(7):
        q, r = rng.uniform(0, 2 * np.pi), h * rng.uniform(0.0, 0.13)
        d = np.minimum(d, circle(a.X, a.Y, cx + np.cos(q) * r * k, cy + np.sin(q) * r, h * rng.uniform(0.08, 0.17)))
    for _ in range(drops):
        q, reach = rng.uniform(0, 2 * np.pi), rng.uniform(0.16, 0.46)
        x, y = cx + np.cos(q) * reach * w, cy + np.sin(q) * reach * h
        size = h * rng.uniform(0.012, 0.05) * (1.35 - reach)
        d = np.minimum(d, ellipse(a.X, a.Y, x, y, size * 1.9, size, np.arctan2(np.sin(q) * h, np.cos(q) * w)))
        if reach < 0.3:
            d = np.minimum(d, segment(a.X, a.Y, (cx, cy), (x, y), h * 0.05, size * 0.5))
    d = d + 1.1 * (noise(a.X, a.Y, seed, 4) - 0.5)
    a.put(d, "gore", a.lit(d, 2.2, 0.5, 0.8) + 0.2 * (noise(a.X, a.Y, seed + 1, 6) - 0.5))
    return a.resolve(0.4)


def dithered(alpha, colours):
    """Few levels of opacity with ordered dithering. Colours follow the opacity."""
    h, w = alpha.shape
    y, x = np.mgrid[0:h, 0:w]
    level = np.clip(np.floor(alpha * 6 + px.BAYER[y % 4, x % 4] * 1.0 + 0.5), 0, 6) / 6
    out = px.blank(w, h)
    index = np.clip((level * len(colours)).astype(int), 0, len(colours) - 1)
    out[..., :3] = np.array(colours, np.uint8)[index]
    out[..., 3] = np.uint8(level * 232)
    return out


GORE = [(40, 2, 8), (62, 4, 10), (96, 8, 14), (126, 12, 18)]


def vignette():
    """Blood closing in from the edges: four corners of 112 by 80, and tiles of 64 for the sides, 28 deep."""
    out = {}
    w, h, depth = 112, 80, 28
    for name, flip_x, flip_y, seed in (("tl", 0, 0, 1), ("tr", 1, 0, 2), ("bl", 0, 1, 3), ("br", 1, 1, 4)):
        y, x = np.mgrid[0:h, 0:w].astype(float) + 0.5
        fringe = 1 + 0.42 * (noise(x, y, seed, 9, 3) - 0.5) * 2 * np.clip(np.minimum((w - x) / 24, 1), 0, 1) * np.clip((h - y) / 24, 0, 1)
        edge = np.minimum(1 - x / depth, 1.0), np.minimum(1 - y / depth, 1.0)
        corner = 1 - np.hypot(np.clip(w - x, 0, None) / w * 0 + x / w, y / h) * 0.98
        value = np.maximum.reduce([np.clip(edge[0], 0, 1), np.clip(edge[1], 0, 1), np.clip(corner, 0, 1) * 0.95]) * fringe
        # Branching veins that crawl inward.
        vein = 1 - np.abs(noise(x, y, seed + 20, 15, 2) - 0.5) * 22
        value += np.clip(vein, 0, 1) * np.clip(corner * 1.4, 0, 1) * 0.45 * np.clip((w - x) / 20, 0, 1) * np.clip((h - y) / 20, 0, 1)
        sprite = dithered(np.clip(value, 0, 1) ** 1.15, GORE)
        # Keep the dither grid of the tiles next to it.
        sprite = sprite[:, ::-1] if flip_x else sprite
        out["vignette_" + name] = sprite[::-1] if flip_y else sprite
    ramp = np.clip(1 - (np.arange(depth) + 0.5) / depth, 0, 1) ** 1.15
    side = np.tile(ramp[:, None], (1, 64))
    top = dithered(side, GORE)
    out["vignette_t"], out["vignette_b"] = top, top[::-1]
    out["vignette_l"], out["vignette_r"] = top.transpose(1, 0, 2), top.transpose(1, 0, 2)[:, ::-1]
    return out


def shade(w, h, side="both", strength=0.8):
    """Dark dithered strip behind text."""
    x = (np.arange(w) + 0.5) / w
    y = np.abs((np.arange(h) + 0.5) / h * 2 - 1)
    across = {"both": np.clip((1 - np.abs(x * 2 - 1)) * 1.7, 0, 1), "left": np.clip(x * 1.8, 0, 1), "right": np.clip((1 - x) * 1.8, 0, 1)}[side]
    alpha = across[None, :] * (np.clip((1 - y) * 3.2, 0, 1)[:, None] if side == "both" else np.ones((h, 1))) * strength
    return dithered(alpha, [(9, 7, 14)])


def cursor():
    """Aiming mark, 25 by 25, centred on pixel 12."""
    a = Art(25)
    X, Y = np.abs(a.X - 12.5), np.abs(a.Y - 12.5)
    claw = np.minimum(polygon(X, Y, [(5.2, 0), (9, 2.0), (12, 0), (9, -2.0)]), polygon(X, Y, [(0, 5.2), (2.0, 9), (0, 12), (-2.0, 9)]))
    r = np.hypot(X, Y)
    arc = np.maximum(np.abs(r - 8.2) - 0.55, np.minimum(4.0 - X, 4.0 - Y) + 0.0)
    a.put(arc, "gold", 0.62 - 0.025 * (a.X + a.Y - 25))
    a.put(claw, "gold", 0.72 - 0.03 * (a.X + a.Y - 25))
    a.put(np.maximum(X, Y) < 0.6, "mana", 0.99)
    return px.add_outline(a.resolve(0))


MOUSE = """
..XXXXXXX..
.XbbbXpppX.
XhbbbXqpppX
XhbbXWXppqX
XhbbXWXppqX
XhbbbXpppqX
XXXXXXXXXXX
XlcccccccdX
XlcccccccdX
XlcccccccdX
XlccccccddX
.XccccdddX.
..XXXXXXX..
"""


def mouse(left):
    """A mouse with one button lit, instead of a letter on the key plate."""
    hot, cold = ((255, 232, 150), (240, 180, 70), (196, 120, 40)), ((110, 104, 112), (84, 78, 88), (60, 55, 66))
    a, b = (hot, cold) if left else (cold, hot)
    colours = {"X": (14, 9, 15), "h": a[0], "b": a[1], "p": b[1], "q": b[2], "W": (214, 190, 140), "l": (176, 166, 156), "c": (138, 128, 126), "d": (98, 89, 94)}
    rows = MOUSE.split()
    out = px.blank(11, len(rows))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c in colours:
                out[y, x] = (*colours[c], 255)
    return out


def small_coin():
    import icons
    return icons.item_icon("Gold", 14)


# --- kit for windows ------------------------------------------------------------------------------------------------

def bevel_plate(w, h, metal, fill, level=2, pressed=False, knobs=True):
    """Dark plate in a thin metal rim, for nine-slices."""
    y, x = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([x, y, w - 1 - x, h - 1 - y])
    out = px.blank(w, h)
    colours = px.RAMPS[fill]
    out[edge >= 2] = (*colours[level], 255)
    top, foot = (h - 4, 3) if pressed else (3, h - 4)
    out[(edge >= 3) & (y == top)] = (*colours[min(level + 1, len(colours) - 1)], 255)
    out[(edge >= 3) & (y == foot)] = (*colours[max(level - 1, 0)], 255)
    out[edge == 2] = (*colours[0], 255)
    rim = ring(w, h, 1, 2)
    for c in ((1, 1), (1, -2), (-2, 1), (-2, -2)):
        rim[c] = 0
        if knobs:
            for dy, dx, v in ((1, 1, 4), (0, 2, 3), (2, 0, 3), (1, 2, 2), (2, 1, 2)):
                rim[c[0] + dy * (1 if c[0] > 0 else -1), c[1] + dx * (1 if c[1] > 0 else -1)] = v
    px.paste(out, relief(rim, metal, 0.36, 0.08, 0.13), 0, 0)
    out[edge == 0] = 0
    for c in ((1, 1), (1, -2), (-2, 1), (-2, -2)):
        out[c] = 0
    return px.add_outline(out)


def buttons():
    """Nine-slices of 24 by 20 with borders of 7."""
    px.RAMPS["plum"] = np.array([[12, 8, 14], [30, 18, 30], [47, 27, 41], [70, 38, 52], [98, 52, 60]], np.uint8)
    out = {"button": bevel_plate(24, 20, "gold", "dark", 3), "button_hover": bevel_plate(24, 20, "bright", "plum", 2),
           "button_press": bevel_plate(24, 20, "gold", "plum", 1, pressed=True), "button_off": bevel_plate(24, 20, "dull", "dark", 1)}
    tab = bevel_plate(24, 20, "gold", "plum", 2)
    out["tab_on"] = np.concatenate([tab[:13], np.repeat(tab[9:10], 7, 0)])  # open toward the page below
    off = bevel_plate(24, 20, "dull", "dark", 2)
    out["tab_off"] = np.concatenate([off[:13], np.repeat(off[9:10], 7, 0)])
    return out


def tooltip():
    """Nine-slice of 32 with borders of 10, almost opaque."""
    n = 32
    out = bevel_plate(n, n, "gold", "dark", 1, knobs=False)
    out[(out[..., 3] == 255) & (np.minimum.reduce([*np.mgrid[0:n, 0:n], n - 1 - np.mgrid[0:n, 0:n][0], n - 1 - np.mgrid[0:n, 0:n][1]]) >= 3), 3] = 244
    leaf = grid("""
    .334...
    3553332
    354.42.
    43.....
    .34....
    .32....
    .2.....
    """)
    px.paste(out, relief(corners(n, n, leaf), "gold", 0.3, 0.08, 0.13), 0, 0)
    return px.add_outline(out)


def title_plate():
    """Three-slice for the name of a window: caps of 26, a tile of 16, 27 high. It hangs over the upper rail."""
    w, h = 68, 27
    a = Art(w, h)
    X, Y = a.X, a.Y
    M = np.where(X < w / 2, X, w - X)
    cy = h / 2
    body = polygon(M, Y, [(9, 2.4), (w, 2.4), (w, h - 2.4), (9, h - 2.4), (4.6, cy)])
    a.put(body, "gold", a.lit(body, 1.6, 0.52, 0.8))
    inner = body + 2.4
    a.put(inner, "gold", 0.0)
    a.put(inner + 0.9, "blood", 0.2 + 0.1 * (1 - Y / h) + 0.07 * (noise(X % 16, Y, 4, 8) - 0.5) * 0)
    for points in ([(12, 1.2), (3, 0.8), (3.6, 7.4), (8, 7.0)], [(12, h - 1.2), (3, h - 0.8), (3.6, h - 7.4), (8, h - 7.0)]):
        curl = polyline(M, Y, curve(points), 1.35, 0.8)
        a.put(curl - 0.8, "gold", 0.0)
        a.put(curl, "gold", a.lit(curl, 1.3, 0.6, 0.8))
    gem = np.abs(M - 13.6) + np.abs(Y - cy) - 3.8
    a.put(gem - 1.2, "gold", 0.0)
    a.put(gem, "gold", a.lit(gem, 1.6, 0.6, 0.8))
    a.put(gem + 1.9, "blood", np.where(Y < cy, 0.85, 0.55))
    return px.add_outline(a.resolve(0.3))


def scroll_parts():
    """Track: tile of 10 by 16. Thumb: three-slice, 10 wide, ends of 7 around a tile of 4."""
    track = px.blank(10, 16)
    track[:, 2:8] = (*px.RAMPS["dark"][0], 235)
    track[:, 2] = track[:, 7] = (*px.RAMPS["gold"][2], 255)
    track[:, 1] = track[:, 8] = (*px.OUTLINE, 255)
    thumb = bevel_plate(10, 18, "gold", "plum", 3, knobs=False)
    thumb[8:10, 4:6] = (*px.RAMPS["gold"][5], 255)
    return {"scroll_track": track, "scroll_thumb": thumb}


def cells():
    """Plain slot for grids in windows: 36 by 36, the picture is 32 and starts at 2."""
    out = {}
    for name, metal, shade_ in (("cell", "dull", 1), ("cell_hover", "gold", 1), ("cell_selected", "bright", 1)):
        n = 36
        rim = ring(n, n, 1, 2)
        for c in ((1, 1), (1, -2), (-2, 1), (-2, -2)):
            rim[c] = 0
        for c in ((2, 2), (2, -3), (-3, 2), (-3, -3)):
            rim[c] = 3
        out[name] = px.add_outline(relief(rim, metal, 0.36, 0.08, 0.13))
        y, x = np.mgrid[0:n, 0:n]
        edge = np.minimum.reduce([x, y, n - 1 - x, n - 1 - y])
        out[name][(edge == 2) & ((x < n // 2) | (y < n // 2)) & (out[name][..., 3] == 0)] = (8, 5, 10, 120)
    rim = px.blank(36, 36)
    y, x = np.mgrid[0:36, 0:36]
    edge = np.minimum.reduce([x, y, 35 - x, 35 - y])
    rim[edge == 1] = (255, 255, 255, 255)
    rim[edge == 2] = (180, 180, 180, 130)
    for c in ((1, 1), (1, -2), (-2, 1), (-2, -2)):
        rim[c] = 0
    out["cell_rim"] = rim  # white: tint it with the colour of the rarity
    return out


def divider():
    """96 by 7, fades at both ends."""
    a = Art(96, 7)
    M = np.minimum(a.X, 96 - a.X)
    d = np.minimum(np.abs(a.Y - 3.5) - np.clip(M / 40, 0, 0.8), np.abs(a.X - 48) * 0.7 + np.abs(a.Y - 3.5) - 2.8)
    a.put(d, "gold", a.lit(d, 1, 0.55, 0.7) - 0.2 * (M < 14))
    return px.add_outline(a.resolve(0.2))


def arrow(ramp):
    a = Art(9, 11)
    d = polygon(a.X, a.Y, [(1.4, 1), (7.8, 5.5), (1.4, 10), (3, 5.5)])
    a.solid(d, ramp, 1.4, 0.62, 0.7)
    return px.add_outline(a.resolve(0.2))


def kit_sprites():
    out = {**buttons(), **scroll_parts(), **cells()}
    out["tooltip"], out["title_plate"], out["divider"] = tooltip(), title_plate(), divider()
    out["arrow"], out["check_off"], out["check_on"] = arrow("gold"), bevel_plate(13, 13, "gold", "dark", 1, knobs=False), None
    on = out["check_off"].copy()
    gem = px.blank(13, 13)
    y, x = np.mgrid[0:13, 0:13]
    d = np.abs(x - 6) + np.abs(y - 6)
    gem[d <= 3] = (*px.RAMPS["blood"][5], 255)
    gem[(d <= 3) & (x + y < 12)] = (*px.RAMPS["blood"][6], 255)
    out["check_on"] = px.paste(on, gem, 0, 0)
    return out


# --- wand slots and the crafting table ------------------------------------------------------------------------------

for name_, colours_ in {"Common": "100d12 2a2529 463f42 6a6160 938879 bdb29c e4dcc4", "Uncommon": "08110d 14301c 24552b 3b7d38 63a84a 9bd06a dcf5a8",
                        "Rare": "080c1c 14234e 203f86 2f63c0 4f90ec 8cc0ff dcf0ff", "Epic": "120720 2c1050 4e1d86 7a34bc a75ce6 d29aff f6e2ff",
                        "Legendary": "1c0a08 4a1c0c 86400f c26e18 f0a236 ffd070 fff4c4"}.items():
    px.RAMPS["rarity" + name_] = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in colours_.split()], np.uint8)
    px.NAMES.append("rarity" + name_)

WAND_SLOT = 50
px.RAMPS["night_slot"] = np.array([[14, 12, 22], [22, 20, 34], [32, 30, 48], [44, 41, 62], [56, 53, 77]], np.uint8)
px.NAMES.append("night_slot")


def wand_slots():
    n = WAND_SLOT
    out = {f"wandslot_{r}": slot_frame("rarity" + r, 3 + i, [None, (6, n - 8), None, (n - 6, 7), (n - 6, n - 6)][i], n)
           for i, r in enumerate(("Common", "Uncommon", "Rare", "Epic", "Legendary"))}
    out["wandslot_Empty"] = slot_frame("dull", 5, None, n)
    out["wandslot_Locked"] = slot_frame("iron", 7, (n - 5, 6), n)
    out["wandslot_glow"] = slot_glow(n)
    # Lighter than other slots, because most wands are dark wood and iron.
    a = Art(40)
    r = np.hypot(a.X - 22, a.Y - 18) / 28
    a.put(np.ones(a.X.shape, bool), "night_slot", 0.86 - 0.62 * r + 0.22 * (noise(a.X, a.Y, 4, 7) - 0.5))
    out["wandslot_back"], out["wandslot_lock"] = a.resolve(0.8), lock_overlay(40)
    return out


def ritual_circle():
    """Stone disc with a glowing ring, 132 wide, under the finished wand on the crafting table."""
    n = 132
    a = Art(n)
    c = n / 2
    r, t = np.hypot(a.X - c, a.Y - c), np.arctan2(a.Y - c, a.X - c)
    a.put(r - 64, "gold", 0.0)
    ringd = np.abs(r - 60) - 3.4
    a.put(ringd, "gold", a.lit(ringd, 2.4, 0.46, 0.8))
    a.put(r < 56.4, "dark", 0.42 - 0.2 * (r / 56) + 0.4 * (noise(a.X, a.Y, 5, 12) - 0.5))
    lines = (np.abs(r - 52) < 0.9) | (np.abs(r - 42) < 0.8)
    for i in range(3):
        for flip in (0, np.pi):
            p, q = 2 * np.pi * i / 3 - np.pi / 2 + flip, 2 * np.pi * (i + 1) / 3 - np.pi / 2 + flip
            lines |= segment(a.X, a.Y, (c + 42 * np.cos(p), c + 42 * np.sin(p)), (c + 42 * np.cos(q), c + 42 * np.sin(q))) < 0.7
    runes = (r > 44) & (r < 50) & (np.abs(np.sin(t * 9)) < 0.5) & (noise(a.X, a.Y, 61, 3.2, 1) > 0.52)
    a.put((lines | runes) & (r < 55), "blood", 0.52 + 0.22 * noise(a.X, a.Y, 7, 16))
    for i in range(6):
        q = i * np.pi / 3
        x, y = c + 60 * np.cos(q), c + 60 * np.sin(q)
        d = np.abs(a.X - x) + np.abs(a.Y - y) - 5.6
        a.put(d - 1, "gold", 0.0)
        a.put(d, "gold", a.lit(d, 2, 0.58, 0.8))
        a.put(d + 2.6, "blood", np.where(a.X + a.Y < x + y, 0.85, 0.5))
    out = px.add_outline(a.resolve(0.6))
    return stain(out, 23, 0.26, (100, 104), 22)


def ritual_glow():
    """Light on the disc while a merge is possible or runs. White, for tinting."""
    n = 132
    y, x = np.mgrid[0:n, 0:n] + 0.5
    r, t = np.hypot(x - n / 2, y - n / 2), np.arctan2(y - n / 2, x - n / 2)
    alpha = np.clip(1 - r / 58, 0, 1) ** 1.2 * 0.75 + 0.25 * np.exp(-((r - 47) / 5) ** 2) + 0.1 * np.clip(np.cos(t * 12), 0, 1) * np.clip(1 - r / 60, 0, 1)
    return dithered(np.clip(alpha, 0, 0.9), [(255, 255, 255)])


def socket():
    """Holder for one wand of 40, 64 by 64, with four claws. The wand starts at 12."""
    n = 64
    a = Art(n)
    c = n / 2
    plate = box(a.X, a.Y, 7, 7, n - 7, n - 7, 6)
    a.put(plate - 1, "gold", 0.0)
    a.put(plate, "gold", a.lit(plate, 2.4, 0.44, 0.8))
    a.put(plate + 3.4, "dark", 0.0)
    a.put(plate + 4.6, "dark", 0.46 - 0.3 * np.hypot(a.X - c, a.Y - c) / 30 + 0.25 * (noise(a.X, a.Y, 9, 7) - 0.5))
    for sx in (-1, 1):
        for sy in (-1, 1):
            at = lambda u, v: (c + sx * u, c + sy * v)
            d = polygon(a.X, a.Y, [at(30, 22), at(30, 30), at(22, 30), at(24, 25), at(15.5, 15.5), at(25, 24)])
            a.put(d - 1, "gold", 0.0)
            a.put(d, "gold", a.lit(d, 2, 0.58, 0.85))
            x, y = at(26.4, 26.4)
            a.solid(circle(a.X, a.Y, x, y, 1.9), "blood", 1.6, 0.66, 0.6)
    return px.add_outline(a.resolve(0.4))


def ritual_flame(step):
    """Magenta fire that eats two wands, 40 by 52, four steps."""
    a = Art(40, 52)
    X, Y = a.X - 20, a.Y - 50
    phase = step * np.pi / 2
    for i, (height, width, value) in enumerate(((47, 15, 0.5), (34, 10.5, 0.72), (20, 6, 0.95))):
        k = np.clip(-Y / height, 0, 1.05)
        sway = 2.6 * k * np.sin(k * 5 + phase + i)
        half = width * np.sin(np.clip(k * 0.84 + 0.16, 0, 1) * np.pi) ** 0.75 * (1 - 0.25 * k)
        lick = (noise(a.X, a.Y + step * 9, 31 + i, 6, 2) - 0.5) * 9 * k
        a.put((np.abs(X - sway) - half + lick * 0.6 < 0) & (k < 1) & (Y < 0), "void", value + 0.1 * (noise(a.X, a.Y + step * 9, 41, 5) - 0.5))
    rng = np.random.default_rng(step)
    for _ in range(6):
        a.put(circle(a.X, a.Y, 20 + rng.uniform(-13, 13), rng.uniform(4, 34), rng.uniform(0.5, 1.0)), "void", 0.85)
    return a.resolve(0.6)


def rune_arrow(direction):
    """Three chevrons that lead from a socket to the circle, 34 by 18."""
    a = Art(34, 18)
    X = a.X if direction > 0 else 34 - a.X
    for i in range(3):
        x = 3 + i * 9.6
        d = polygon(X, a.Y, [(x, 2.4), (x + 5, 2.4), (x + 10.4, 9), (x + 5, 15.6), (x, 15.6), (x + 5.2, 9)])
        a.put(d - 0.9, "gold", 0.0)
        a.put(d, "gold", a.lit(d, 1.5, 0.42 + 0.1 * i, 0.8))
    return px.add_outline(a.resolve(0.3))


def table_sprites():
    out = {"ritual_circle": ritual_circle(), "ritual_glow": ritual_glow(), "socket": socket(), "arrow_right": rune_arrow(1), "arrow_left": rune_arrow(-1)}
    out.update({f"ritual_flame_{i}": ritual_flame(i) for i in range(4)})
    out["bullet"] = arrow("ember")
    return out


# --- title screen in motion, settings and gamepad --------------------------------------------------------------------

def title_bats():
    """Three wing beats, 21 by 11."""
    out = {}
    for i, flap in enumerate((3.0, 0.0, -2.6)):
        a = Art(21, 11)
        for side in (-1, 1):
            wing = [(0, 0), (3.6, -2.4 - flap * 0.7), (9.4, -1.6 - flap), (8.2, 1.4 - flap * 0.6), (6, 0.4 - flap * 0.4), (4, 2.2), (2, 0.8), (0, 2.4)]
            a.put(polygon(a.X, a.Y, [(10.5 + side * u, 5 + v) for u, v in wing]), "dark", 0.1)
        a.put(ellipse(a.X, a.Y, 10.5, 5.6, 1.3, 2.4), "dark", 0.0)
        out[f"title_bat_{i}"] = a.resolve(0)
    return out


def fog_strip(seed):
    """Drifting fog, 256 by 44, that repeats sideways."""
    y, x = np.mgrid[0:44, 0:256].astype(float)
    rng = np.random.default_rng(seed)
    wave = np.zeros_like(x)
    for k in range(1, 9):
        wave += np.cos(2 * np.pi * k * x / 256 + rng.uniform(0, 6.28) + y * rng.uniform(-0.12, 0.12)) / k ** 0.8 * rng.uniform(0.5, 1)
    body = np.clip(0.42 + 0.24 * wave, 0, 1) * np.sin(np.pi * np.clip((y + 0.5) / 44, 0, 1)) ** 1.4
    level = np.clip(np.floor(body * 5 + px.BAYER[y.astype(int) % 4, x.astype(int) % 4] + 0.35), 0, 5) / 5
    out = px.blank(256, 44)
    out[..., :3] = (96, 122, 150)
    out[..., 3] = np.uint8(level * 120)
    return out


def slider():
    """Track as a three-slice with caps of 4, its filling, and the knob."""
    track = bevel_plate(16, 9, "dull", "dark", 0, knobs=False)
    fill = px.blank(16, 5)
    colours = px.RAMPS["blood"]
    for row, step in enumerate((5, 5, 4, 4, 3)):
        fill[row] = (*colours[step], 255)
    a = Art(11, 15)
    d = np.abs(a.X - 5.5) * 1.3 + np.abs(a.Y - 7.5) - 6.4
    a.put(d, "gold", a.lit(d, 1.6, 0.6, 0.8))
    a.put(d + 3.2, "blood", np.where(a.X + a.Y < 13, 0.85, 0.55))
    knob = px.add_outline(a.resolve(0.2))
    return {"slider_track": track, "slider_fill": fill, "slider_knob": knob}


def pad_glyphs():
    """Buttons of a gamepad, and the mouse without a lit button for aiming."""
    import font
    fonts = font.build()
    out = {}
    for name, colour in (("A", (126, 196, 92)), ("B", (226, 84, 70)), ("X", (92, 152, 236)), ("Y", (240, 190, 74))):
        n = 15
        y, x = np.mgrid[0:n, 0:n] - 7.0
        r = np.hypot(x, y)
        s = px.blank(n, n)
        s[r <= 6.6] = (*px.RAMPS["dark"][3], 255)
        s[(r > 5.2) & (r <= 6.6)] = (*[int(c * 0.75) for c in colour], 255)
        s[(r > 5.2) & (r <= 6.6) & (x + y < 0)] = (*colour, 255)
        s = px.add_outline(s)
        font.write(s, fonts, "Text", name, 5, 4, colour)
        out["pad_" + name] = s
    for name in ("LB", "RB", "LT", "RT"):
        s = bevel_plate(20, 14, "gold", "dark", 2, knobs=False)
        font.write(s, fonts, "Text", name, 10, 3, (236, 210, 150), "centre")
        out["pad_" + name] = s
    for name, letter in (("LS", "L"), ("RS", "R")):
        a = Art(17)
        a.solid(circle(a.X, a.Y, 8.5, 8.5, 7.2), "iron", 2, 0.42, 0.7)
        a.solid(circle(a.X, a.Y, 8.5, 8.5, 5.2), "iron", 3, 0.3, 0.5)
        for q in range(4):
            c, k = np.cos(q * np.pi / 2), np.sin(q * np.pi / 2)
            a.put(polygon(a.X, a.Y, [(8.5 + 8.4 * c, 8.5 + 8.4 * k), (8.5 + 6 * c - 1.8 * k, 8.5 + 6 * k + 1.8 * c), (8.5 + 6 * c + 1.8 * k, 8.5 + 6 * k - 1.8 * c)]), "gold", 0.85)
        s = px.add_outline(a.resolve(0.2))
        font.write(s, fonts, "Text", letter, 9, 5, (236, 210, 150), "centre")
        out["pad_" + name] = s
    s = bevel_plate(20, 14, "gold", "dark", 2, knobs=False)
    for row in (4, 6, 8):
        s[row, 6:14] = (236, 210, 150, 255)
    out["pad_Menu"] = s
    aim = mouse(True)
    lit = (aim[..., 0] > 180) & (aim[..., 2] < 160)
    aim[lit] = (84, 78, 88, 255)
    out["mouse_aim"] = aim
    return out


def motion_sprites():
    out = {**title_bats(), **slider(), **pad_glyphs(), "fog_a": fog_strip(3), "fog_b": fog_strip(8)}
    left = arrow("gold")[:, ::-1].copy()
    out["arrow_back"] = left
    return out
