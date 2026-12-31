"""Pictures of everything in Items.json that is not a wand, painted after the models in Tools/Blender/loot.py.

Each painter works on a square of 32 units with the light from the top left, like icons.py. The names are the ids of the items.
"""

import numpy as np

import pixel as px
from pixel import Art, box, circle, curve, ellipse, noise, polygon, polyline, segment

for name_, colours_ in {
        "felt": "120c0c 2b1f1b 47352b 65503f 857058 a89374", "band": "1c060a 460d12 741a1b 9c2c26 c4523c", "linen": "1c1512 45372b 77634c a68f6d ccb78f e8dab6 fbf3dc",
        "violet": "0e0718 231138 3f2060 5e3490 8452bd ab80dc d6b6f6", "patina": "071615 0f332f 1c5c53 2f8b7b 55b8a2 96dfc6", "worm": "24090f 5a1c28 953c46 c4676c e4969a f8c6c2 ffe8e0",
        "slime": "08140a 14380e 236612 3c9a18 66cc26 9cf04a d8ff9a", "fur": "140b08 301b10 55331b 7d4f29 a4723c c99b5c ead09a", "coal": "08070c 131019 201b28 30293a 453b50 62566c 8a7d92",
        "sky": "081022 13254a 214580 3569b0 5b93d6 90bef0 cfe6ff", "brass": "1a0d0a 45260f 7c4b14 b57a1e e0a834 f8d468 fff3b4", "amber": "1c1006 5a3608 a86c0c e4a41c fcd444 fff08c fffcdc"}.items():
    px.RAMPS[name_] = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in colours_.split() if len(c) >= 6], np.uint8)
    if name_ not in px.NAMES:
        px.NAMES.append(name_)


class Paint(Art):
    """Shapes with a dark line around each, so that parts stay apart at this size."""

    def part(self, d, ramp, bevel=2.0, base=0.56, gain=0.7, extra=0.0, line=0.8):
        if line:
            self.put(d - line, ramp, 0.0)
        return self.put(d, ramp, self.lit(d, bevel, base, gain) + extra)

    def flat(self, d, ramp, value, inside=None):
        return self.put(d if inside is None else np.maximum(d, inside), ramp, value)

    def ball(self, x, y, r, ramp, base=0.6, line=0.8):
        return self.part(circle(self.X, self.Y, x, y, r), ramp, r, base, 0.75, line=line)

    def spot(self, x, y, r, ramp, value):
        return self.put(circle(self.X, self.Y, x, y, r), ramp, value)

    def tube(self, points, r0, r1, ramp, base=0.56, line=0.8, **more):
        return self.part(polyline(self.X, self.Y, points, r0, r1), ramp, max(r0, r1), base, 0.75, line=line, **more)

    def poly(self, points, ramp, bevel=2.0, base=0.56, gain=0.7, line=0.8, extra=0.0):
        return self.part(polygon(self.X, self.Y, points), ramp, bevel, base, gain, extra, line)

    def facet(self, points, ramp, line=0.8, light=0.0):
        """A cut crystal: bright towards the light, dark behind its ridge."""
        d = polygon(self.X, self.Y, points)
        (x0, y0), (x1, y1) = np.mean(points, axis=0), max(points, key=lambda p: np.hypot(p[0] - np.mean(points, 0)[0], p[1] - np.mean(points, 0)[1]))
        side = (self.X - x0) * (y1 - y0) - (self.Y - y0) * (x1 - x0)
        side = side if (y1 - y0) < 0 or ((y1 - y0) == 0 and x1 > x0) else -side
        if line:
            self.put(d - line, ramp, 0.0)
        self.put(d, ramp, np.where(side > 0, 0.86, 0.56) + light)
        self.put(np.maximum(d + 0.2, np.abs(side) / max(np.hypot(x1 - x0, y1 - y0), 0.1) - 0.32), ramp, 0.99)

    def eye(self, x, y, r, ramp, look=(0.0, 0.0)):
        self.ball(x, y, r, "bone", 0.82)
        self.spot(x + look[0], y + look[1], r * 0.62, ramp, 0.62)
        self.spot(x + look[0], y + look[1], r * 0.3, "dark", 0.0)
        self.spot(x + look[0] - r * 0.3, y + look[1] - r * 0.34, r * 0.2, "bone", 1.0)

    def skull(self, x, y, k, eyes="arcane", ramp="bone", teeth=True):
        X, Y = (self.X - x) / k, (self.Y - y) / k
        M = np.abs(X)
        d = np.minimum(ellipse(X, Y, 0, -1.6, 5.4, 5.0), polygon(X, Y, [(-3.8, 0), (3.8, 0), (2.9, 6.2), (-2.9, 6.2)])) * k
        self.part(d, ramp, 3.4 * k, 0.66, 0.7)
        self.put(ellipse(M, Y, 2.45, -0.2, 1.85, 1.95), "dark", 0.0)
        if eyes:
            self.put(ellipse(M, Y, 2.35, 0.1, 0.72, 0.8), eyes, 0.72)
        self.put(polygon(M, Y, [(-0.1, 1.6), (0.95, 3.3), (-0.1, 3.0)]), "dark", 0.0)
        if teeth:
            for t in (0, 1.35, 2.6):
                self.put((np.abs(M - t) < 0.3) & (Y > 4.0) & (Y < 6.1), ramp, 0.12)


# --- potions and gold -----------------------------------------------------------------------------------------------

def liquid(a, d, ramp, top, seed):
    """Glass that is full of something."""
    a.put(d - 0.8, "glass", 0.0)
    a.put(d, "glass", a.lit(d, 1.6, 0.44, 0.8))
    deep = 0.6 + 0.022 * (18 - a.Y) - 0.02 * (a.X - 16) + 0.12 * (noise(a.X, a.Y, seed, 4) - 0.5)
    a.flat(d + 1.5, ramp, deep + 0.22 * np.clip((a.Y - 23) / 6, 0, 1))
    a.put((d < -1.5) & (np.abs(a.Y - top) < 0.7), ramp, 0.9)
    a.put((d < -1.5) & (a.Y < top - 0.7), "glass", 0.3)


def cork(a, x, y, w, h):
    a.part(box(a.X, a.Y, x - w / 2, y, x + w / 2, y + h, 0.8), "cork", 1.4, 0.56, 0.7, 0.24 * (noise(a.X, a.Y, 3, 1.4) - 0.5))


def potion_small(ramp):
    def paint(a):
        body = np.minimum(box(a.X, a.Y, 9.2, 14, 22.8, 29, 3.2), polygon(a.X, a.Y, [(12.6, 9), (19.4, 9), (20.4, 15), (11.6, 15)]))
        liquid(a, body, ramp, 15.8, 6)
        a.part(box(a.X, a.Y, 11.4, 8.4, 20.6, 11, 1.2), "steel", 1.2, 0.6)
        cork(a, 16, 3.2, 6.4, 5.6)
        a.part(np.maximum(np.abs(a.Y - 28.4) - 0.6, np.abs(a.X - 16) - 5.8), "brass", 0.8, 0.6, line=0.4)
        a.put(segment(a.X, a.Y, (12.2, 18.6), (12.2, 23.4), 0.95), "glass", 1.0)
        for x, y, r in ((18, 25, 0.8), (19.4, 20, 0.7), (15.4, 21.6, 0.6)):
            a.spot(x, y, r, ramp, 0.98)
    return paint


def potion_medium(ramp):
    def paint(a):
        body = np.minimum(circle(a.X, a.Y, 15.4, 20, 9.8), box(a.X, a.Y, 11.8, 8, 19, 14, 0.4))
        liquid(a, body, ramp, 14.8, 7)
        a.part(box(a.X, a.Y, 10.4, 8.2, 20.4, 10.8, 1.2), "steel", 1.2, 0.62)
        cork(a, 15.4, 2.4, 6.6, 6.2)
        a.put(polyline(a.X, a.Y, curve([(20, 10.4), (24, 13), (23.6, 19)]), 0.55), "leather", 0.72)
        a.poly([(21, 19.4), (23.6, 17.6), (26.4, 19.2), (26.8, 27), (21.4, 27.4)], "linen", 1.2, 0.56, line=0.8)
        a.put(segment(a.X, a.Y, (23, 22.4), (25, 22.2), 0.4), "linen", 0.2)
        a.put(segment(a.X, a.Y, (23, 24.6), (25.2, 24.4), 0.4), "linen", 0.2)
        a.put(ellipse(a.X, a.Y, 10.6, 17.6, 1.4, 3.2, 0.5), "glass", 1.0)
        for x, y, r in ((13, 25, 1.0), (17.6, 22, 0.8), (15.6, 18, 0.6)):
            a.spot(x, y, r, ramp, 0.98)
    return paint


def potion_large(ramp):
    def paint(a):
        body = np.minimum(circle(a.X, a.Y, 16, 21, 10.2), box(a.X, a.Y, 12.4, 9, 19.6, 15, 0.4))
        liquid(a, body, ramp, 15.2, 8)
        for x, y, r in ((12.4, 27, 0.9), (20, 19, 0.8), (17.4, 25, 0.7)):
            a.spot(x, y, r, ramp, 0.98)
        a.put(ellipse(a.X, a.Y, 9.8, 18.6, 1.3, 2.8, 0.5), "glass", 1.0)
        # The cage.
        for points in (curve([(13, 11), (6.4, 20), (11.4, 30.4)]), curve([(19, 11), (25.6, 20), (20.6, 30.4)]), curve([(5.6, 21.4), (16, 26), (26.4, 21.4)])):
            a.tube(points, 0.75, 0.75, "iron", 0.7, 0.55)
        a.part(box(a.X, a.Y, 11, 9.4, 21, 12, 1.2), "brass", 1.2, 0.6)
        a.skull(16, 5.6, 0.92, None)
    return paint


def gold(a):
    def coin(x, y, edge=1.7):
        a.part(np.minimum(ellipse(a.X, a.Y, x, y, 5.6, 2.7), np.maximum(np.abs(a.X - x) - 5.6, np.maximum(y - a.Y, a.Y - y - edge))), "brass", 1.0, 0.36, 0.5)
        a.part(ellipse(a.X, a.Y, x, y + edge, 5.6, 2.7), "brass", 1.0, 0.36, 0.5, line=0)
        a.part(ellipse(a.X, a.Y, x, y, 5.6, 2.7), "brass", 1.2, 0.72, 0.4, line=0.35)
        a.put(np.abs(ellipse(a.X, a.Y, x, y, 3.6, 1.5)) - 0.35, "brass", 0.46)
    for x, y in ((21, 20.6), (21, 17.6), (20.4, 14.6), (9.4, 21.6), (10, 18.6), (9.6, 15.6), (10.2, 12.6), (9.8, 9.6), (15.2, 26), (15.6, 23), (25, 26.4)):
        coin(x, y)
    a.put(ellipse(a.X, a.Y, 7.4, 8.8, 1.2, 0.6), "brass", 1.0)


# --- hats -----------------------------------------------------------------------------------------------------------

def hat_felt(a):
    a.part(ellipse(a.X, a.Y, 16, 25.4, 14.6, 4.6), "felt", 3, 0.56, 0.8)
    a.put(ellipse(a.X, a.Y, 16, 23.8, 9.6, 2.6), "felt", 0.12)
    cone = polygon(a.X, a.Y, curve([(7.4, 24), (10, 15), (13, 7), (20, 3)], 12) + curve([(20, 3), (25, 1.6), (28.6, 5.4)], 6) + curve([(28.6, 5.4), (22, 6.6), (22.6, 15), (24.8, 24)], 12))
    a.part(cone, "felt", 6, 0.6, 0.75, -0.13 * np.abs(np.sin(a.X * 0.6 + a.Y * 0.42)) ** 4 + 0.1 * (noise(a.X, a.Y, 5, 2) - 0.5))
    a.poly([(8, 21.4), (8.8, 17.4), (16, 19), (23.2, 17.4), (24.2, 21.4), (16, 23.8)], "band", 1.4, 0.6)
    a.part(box(a.X, a.Y, 12.8, 17.4, 18.8, 23, 0.6), "brass", 1.1, 0.66)
    a.flat(box(a.X, a.Y, 14.5, 19, 17.1, 21.4), "band", 0.2)
    a.poly([(10.6, 11.4), (14, 10), (15.2, 14), (11.6, 15.4)], "leather", 1, 0.64, line=0.5)
    for p in ((10.6, 12.6), (12.6, 10.6), (14.6, 12), (13.4, 14.8)):
        a.spot(*p, 0.45, "linen", 0.85)


def hat_bucket(a):
    a.tube(curve([(4.6, 11.4), (5, -2.4), (27, -2.4), (27.4, 11.4)], 22), 0.9, 0.9, "steel", 0.66)
    a.part(box(a.X, a.Y, 12.6, 1.6, 19.4, 4.4, 1), "leather", 1.2, 0.62)
    body = polygon(a.X, a.Y, [(4.4, 11), (27.6, 11), (24.4, 28.4), (16, 30.4), (7.6, 28.4)])
    a.part(body, "steel", 5, 0.52, 0.75, 0.1 * (np.sin(a.X * 1.5) > 0.7) - 0.05)
    for y in (17.4, 25):
        a.part(np.maximum(np.abs(a.Y - y - 0.012 * (16 - a.X) ** 2 * -1 - 1) - 0.9, body + 0.2), "steel", 0.9, 0.62, line=0.5)
    a.part(ellipse(a.X, a.Y, 16, 11, 12.2, 4.2), "steel", 1.4, 0.7)
    a.flat(ellipse(a.X, a.Y, 16, 11.2, 10.4, 3.0), "blood", 0.3 + 0.05 * (a.X - 16) / 4)
    a.flat(ellipse(a.X, a.Y, 13, 10.4, 4, 0.8), "blood", 0.72)
    for x, y, r in ((9.4, 22, 1.1), (13.4, 25, 1.2), (22.4, 19, 1.0)):  # what did not stay inside
        a.part(np.minimum(segment(a.X, a.Y, (x, 13.6), (x, y), r * 0.8), circle(a.X, a.Y, x, y, r)), "blood", 1.2, 0.56, line=0.4)
    a.put(circle(a.X, a.Y, 19, 22.4, 1.8) + 1.2 * (noise(a.X, a.Y, 4, 2) - 0.5), "copper", 0.4)


def hat_mushroom(a):
    a.poly([(11, 19), (21, 19), (22.4, 29), (16, 30.6), (9.6, 29)], "linen", 3, 0.6, extra=-0.12 * (np.sin(a.X * 2.2) > 0.4))
    a.part(ellipse(a.X, a.Y, 16, 21, 12.6, 3.4), "linen", 2, 0.4, extra=-0.14 * (np.sin(np.arctan2(a.Y - 18, a.X - 16) * 26) > 0.2))
    cap = polygon(a.X, a.Y, curve([(1.6, 20), (1.6, 3), (30.4, 3), (30.4, 20)], 24) + curve([(30.4, 20), (24, 22.6), (16, 20.4), (8, 22.6), (1.6, 20)], 16))
    a.part(cap, "blood", 9, 0.56, 0.7)
    for x, y, rx, ry in ((14.6, 14.4, 3.0, 2.8), (8.4, 11, 1.9, 2.3), (21.6, 9.6, 2.4, 2.0), (26, 15.6, 1.6, 2.1), (13.4, 7.6, 2.0, 1.2), (6, 17.4, 1.3, 1.4), (20.4, 18, 1.5, 1.2)):
        a.part(ellipse(a.X, a.Y, x, y, rx, ry), "bone", 1.4, 0.82, 0.5, line=0.5)
    for x, y in ((7, 24.4), (16, 25.6), (24.6, 24.2)):
        a.ball(x, y, 1.5, "slime", 0.74, 0.7)


def hat_skull(a):
    a.skull(16, 18.6, 1.95, "arcane")
    # Rag of a hat that was nailed on.
    a.poly(curve([(5.4, 14), (9, 9), (12.6, 6)], 6) + curve([(12.6, 6), (10, 1.4), (5.8, 1.6)], 6) + curve([(5.8, 1.6), (13, -0.6), (19.4, 5)], 6)
           + [(24, 7.6), (26.8, 13), (23, 11), (20.6, 13), (17.6, 10.4), (14, 12.8), (11.4, 10.2), (8.4, 13.4)], "violet", 3, 0.5, 0.8)
    a.put(segment(a.X, a.Y, (9.6, 10.4), (22, 9.4), 0.45), "violet", 0.16)
    a.ball(22.4, 9.6, 1.3, "steel", 0.7, 0.5)
    a.put(polyline(a.X, a.Y, [(21, 15.4), (22.4, 18), (21.6, 19.6)], 0.4), "bone", 0.12)


def hat_eyes(a):
    a.part(ellipse(a.X, a.Y, 16, 25.6, 14.6, 4.8), "violet", 3, 0.5, 0.85)
    a.part(np.maximum(np.abs(ellipse(a.X, a.Y, 16, 24, 10.6, 3.1)) - 0.4, 23.4 - a.Y), "brass", 0.8, 0.7, line=0.4)
    cone = polygon(a.X, a.Y, curve([(6.6, 24), (9.4, 14), (15, 8.4), (9, 5.4)], 12) + curve([(9, 5.4), (18, 2.4), (24.6, 10), (25.4, 24)], 12))
    a.part(cone, "violet", 6, 0.5, 0.8)
    a.tube([(10.4, 6), (7, 4.8)], 0.9, 0.8, "worm", 0.5)
    a.eye(5.4, 4.6, 2.9, "blood", (-0.5, 0.4))
    for x, y, r, ramp, look in ((11.6, 13.6, 2.4, "mana", (0.3, 0)), (18.4, 11, 2.2, "amber", (0, 0.3)), (15.8, 19.6, 3.5, "amber", (0, 0.4)), (8.8, 20.6, 2.5, "patina", (-0.3, 0.2)),
                                (22.8, 20.4, 2.6, "blood", (0.4, 0)), (21.8, 15, 1.7, "mana", (0.2, 0.2))):
        a.eye(x, y, r, ramp, look)


def hat_maw(a):
    # The far teeth, the hollow, the lips, then the near teeth and the tongue.
    for x, h in ((7.6, 7.4), (11, 9.6), (14.4, 11), (17.8, 11), (21.2, 9.8), (24.6, 7.6)):
        a.poly([(x - 1.9, 13), (x + 1.9, 13), (x + 0.3, 13 - h)], "bone", 1.6, 0.6, line=0.7)
    a.part(ellipse(a.X, a.Y, 16, 14.4, 12, 4.4), "flesh", 2, 0.5)
    a.flat(ellipse(a.X, a.Y, 16, 14.8, 9.6, 2.9), "gore", 0.08)
    lip = polygon(a.X, a.Y, curve([(3.4, 14.4), (6, 20.4), (26, 20.4), (28.6, 14.4)], 18) + curve([(28.6, 14.4), (30, 29), (2, 29), (3.4, 14.4)], 18))
    a.part(lip, "blood", 5, 0.48, 0.8, 0.14 * (noise(a.X, a.Y, 8, 3) - 0.5))
    for x, y in ((6.2, 15.6), (9.6, 17.4), (13, 18.4), (19.2, 18.4), (22.6, 17.4), (25.8, 15.6)):
        a.poly([(x - 1.7, y + 0.8), (x + 1.7, y + 0.8), (x, y - 4.6)], "bone", 1.4, 0.76, line=0.7)
    tongue = polygon(a.X, a.Y, curve([(12.6, 16.8), (12, 25), (16, 31.4)], 10) + curve([(16, 31.4), (20.6, 25), (19.6, 16.8)], 10))
    a.part(tongue, "worm", 2.6, 0.46, 0.8)
    a.put(segment(a.X, a.Y, (16, 18), (16.2, 28), 0.4), "worm", 0.2)
    for x, y in ((4.6, 21), (27.4, 21)):
        a.eye(x, y, 2.5, "amber", (0.0, 0.3))
    for x, y in ((8.6, 28), (23.4, 27.4)):
        a.part(np.minimum(segment(a.X, a.Y, (x, 24), (x, y), 0.8), circle(a.X, a.Y, x, y, 1.1)), "blood", 1, 0.62, line=0.4)


def hat_halo(a):
    ringd = np.abs(ellipse(a.X, a.Y, 16, 18, 9.6, 6.4)) - 1.3
    for x, y, tip, r, ramp in ((9, 12.4, (4.4, 5.4), 1.9, "arcane"), (23, 12.4, (27.6, 5.4), 1.9, "arcane"), (16, 11.4, (16, 0.8), 2.5, "frost"), (6.4, 17, (0.8, 12), 2.2, "frost"), (25.6, 17, (31.2, 12), 2.2, "frost")):
        dx, dy = tip[0] - x, tip[1] - y
        n = np.hypot(dx, dy)
        u, v = dx / n, dy / n
        a.facet([(x - v * r, y + u * r), (x + u * n * 0.5 - v * r * 1.1, y + v * n * 0.5 + u * r * 1.1), tip, (x + u * n * 0.5 + v * r * 1.1, y + v * n * 0.5 - u * r * 1.1), (x + v * r, y - u * r)], ramp)
    a.part(ringd, "brass", 1.3, 0.66, 0.8)
    for x, y, h, r, ramp in ((9, 23, 5.4, 2.2, "frost"), (23, 23, 5.4, 2.2, "frost"), (16, 24.6, 6.4, 2.4, "arcane"), (12.6, 14.4, 3.2, 1.4, "arcane"), (19.4, 14.4, 3.2, 1.4, "arcane")):
        a.facet([(x, y - h * 0.55), (x + r, y), (x, y + h * 0.7), (x - r, y)], ramp)


# --- robes ----------------------------------------------------------------------------------------------------------

def folded(a, ramp, top=10.0, layers=3, seed=1, base=0.56):
    """A folded garment seen from above and in front."""
    step = (29.0 - 18.4) / layers
    for i in reversed(range(layers)):
        y = 18.4 + i * step
        a.part(box(a.X, a.Y, 2.6 - 0.4 * (i % 2), y - 1.4, 29.4 + 0.4 * (i % 2), y + step + 0.2, 1.8), ramp, 1.8, base - 0.05, 0.8, 0.12 * (noise(a.X, a.Y, seed + i, 4) - 0.5))
    lid = polygon(a.X, a.Y, [(5.6, top), (26.4, top), (29.6, 19.6), (16, 21), (2.4, 19.6)])
    a.part(lid, ramp, 3, base + 0.08, 0.7, 0.14 * (noise(a.X, a.Y, seed + 9, 5) - 0.5))
    return lid


def robe_apprentice(a):
    lid = folded(a, "linen", 9.6, 2, 3, 0.62)
    for x, y, r, k in ((8.4, 13, 2.2, 5), (23.4, 16.6, 2.8, 6), (24.4, 25.6, 2.0, 7), (7.4, 24.6, 1.6, 8)):
        a.flat(ellipse(a.X, a.Y, x, y, r * 1.3, r) + 1.6 * (noise(a.X, a.Y, k, 1.6) - 0.5), "band", 0.46)
    a.poly([(13.6, 19), (18.6, 19), (19, 30), (13.2, 30)], "leather", 1.6, 0.6)
    for s in (-1, 1):
        a.tube(curve([(16, 14.6), (16 + s * 5, 8), (16 + s * 10, 11), (16 + s * 2, 15)], 16), 1.25, 1.1, "leather", 0.72)
        a.tube(curve([(16, 15), (16 + s * 4, 17), (16 + s * 5, 21)], 8), 1.2, 0.9, "leather", 0.68)
    a.ball(16, 14.8, 2.0, "leather", 0.74)


def robe_quilt(a):
    folded(a, "band", 12, 2, 4)
    colours = ("mana", "nature", "blood", "amber", "arcane", "patina", "copper", "sky")
    for row in range(3):
        for i in range(6):
            y = 15.4 + row * 4.6
            w = 4.5 if row else 4.1
            x = 16 + (i - 2.5) * w + (0.8 if row % 2 else -0.4)
            a.part(box(a.X, a.Y, x - w / 2 + 0.35, y - 2.0, x + w / 2 - 0.35, y + 2.0, 1.5), colours[(i * 3 + row * 5) % 8], 1.7, 0.56, 0.7, line=0.5)
    for i in range(5):
        a.put(segment(a.X, a.Y, (4.6 + i * 5.6, 28.6), (7.4 + i * 5.6, 28.6), 0.5), "linen", 0.8)
    roll = np.abs(ellipse(a.X, a.Y, 16, 8.4, 6.0, 3.6)) - 2.3
    a.part(roll, "linen", 2.3, 0.66, 0.7, 0.12 * (np.sin(np.arctan2(a.Y - 8.4, a.X - 16) * 9) > 0.5) - 0.04)
    a.flat(ellipse(a.X, a.Y, 16, 8.6, 3.4, 1.2), "band", 0.1)


def robe_bandage(a):
    for y, r in ((22.6, 6.0), (12.4, 5.6)):
        d = box(a.X, a.Y, 2.6, y - r, 29.4, y + r, 4.4)
        a.part(d, "linen", 5, 0.6, 0.75, -0.2 * (np.abs(((a.X + (a.Y - y) * 0.55) % 4.6) - 2.3) < 0.4))
        a.part(ellipse(a.X, a.Y, 28, y, 2.3, r * 0.9), "linen", 1.5, 0.5, line=0.6)
        a.put(np.abs(ellipse(a.X, a.Y, 28, y, 1.2, r * 0.5)) - 0.3, "linen", 0.16)
    for x in (8.2, 20.6):
        a.part(np.maximum(np.abs(a.X - x) - 1.0, np.abs(a.Y - 17.6) - 11.6), "band" if x < 10 else "leather", 1, 0.62, line=0.6)
    a.flat(ellipse(a.X, a.Y, 13.4, 23.4, 3.2, 2.4) + 1.8 * (noise(a.X, a.Y, 7, 1.8) - 0.5), "band", 0.42)
    a.poly([(11, 26), (15.4, 26), (16.4, 31.4), (13.6, 29.8), (11.4, 31.2)], "linen", 1, 0.72)
    a.ball(20.6, 13.4, 3.0, "blood", 0.5)
    a.put(np.abs(circle(a.X, a.Y, 20.4, 13.2, 1.7)) - 0.35, "blood", 0.2)


def robe_hide(a):
    folded(a, "fur", 13, 2, 6, 0.46)
    # Mane.
    for i in range(22):
        t = np.pi * (1.02 + 0.96 * i / 21)
        r = 13.6 if i % 2 else 11.8
        a.poly([(16 + 8 * np.cos(t - 0.16), 18 + 8 * np.sin(t - 0.16)), (16 + r * np.cos(t), 17.6 + r * np.sin(t) * 1.06), (16 + 8 * np.cos(t + 0.16), 18 + 8 * np.sin(t + 0.16))], "fur", 1.6, 0.44 + 0.06 * (i % 3), line=0.5)
    for s in (-1, 1):
        a.poly([(16 + s * 5, 9), (16 + s * 10.6, 5.4), (16 + s * 9.4, 12)], "fur", 1.6, 0.5)
    a.part(ellipse(a.X, a.Y, 16, 16.6, 9.0, 8.0), "fur", 5, 0.56, 0.75, 0.3 * (noise(a.X * 0.7, a.Y * 1.8, 9, 1.8) - 0.5))
    a.part(ellipse(a.X, a.Y, 16, 20.6, 4.8, 3.9), "fur", 2.4, 0.74, 0.6, line=0.5)
    a.part(polygon(a.X, a.Y, [(13.8, 17.4), (18.2, 17.4), (16, 20.2)]), "coal", 1, 0.5, line=0.4)
    a.put(segment(a.X, a.Y, (16, 20), (16, 22.2), 0.4), "fur", 0.05)
    a.put(polyline(a.X, a.Y, [(12.4, 23.4), (16, 22), (19.6, 23.4)], 0.55), "fur", 0.05)
    for s in (-1, 1):
        a.poly([(16 + s * 2.0, 22.4), (16 + s * 3.8, 22.8), (16 + s * 3.0, 26.2)], "bone", 1, 0.86, line=0.6)
        a.part(ellipse(a.X, a.Y, 16 + s * 4.4, 14.2, 1.9, 1.3, s * 0.35), "amber", 1.4, 0.82, line=0.9)
        a.put(ellipse(a.X, a.Y, 16 + s * 4.2, 14.2, 0.4, 1.1), "dark", 0.0)


def robe_executioner(a):
    folded(a, "coal", 15, 3, 7, 0.44)
    for y in (22.2, 25.8):
        a.put(np.maximum(np.abs(a.Y - y - 0.5 * np.sin(a.X * 0.5)) - 0.5, np.abs(a.X - 16) - 12.6), "blood", 0.6)
    hood = polygon(a.X, a.Y, curve([(4.8, 20), (6, 11), (13, 6), (16, 0.8)], 12) + curve([(16, 0.8), (19, 6), (26, 11), (27.2, 20)], 12) + [(16, 22.6)])
    a.part(hood, "coal", 6, 0.5, 0.85)
    a.flat(polygon(a.X, a.Y, curve([(8.8, 19.4), (9.4, 10.6), (16, 9.4)], 8) + curve([(16, 9.4), (22.6, 10.6), (23.2, 19.4)], 8) + [(16, 21.6)]), "coal", 0.05)
    for s in (-1, 1):
        d = ellipse(a.X, a.Y, 16 + s * 3.1, 14, 2.0, 1.15, s * 0.3)
        a.flat(d - 0.9, "blood", 0.24)
        a.flat(d, "blood", 0.72)
        a.spot(16 + s * 2.9, 14, 0.6, "blood", 1.0)
        a.tube(curve([(16, 17.4), (16 + s * 3.4, 17.6), (16 + s * 4.2, 21.6)], 8), 1.0, 0.8, "blood", 0.56, 0.6)
    a.poly([(16, 21), (18.9, 24), (16, 27), (13.1, 24)], "brass", 1.4, 0.68)


def robe_winter(a):
    for x, y, tip, r in ((9, 12, (5.4, 1.6), 2.3), (23, 12, (26.6, 1.6), 2.3), (13.4, 11, (12.4, 0.6), 2.1), (18.6, 11, (20, 0.8), 2.1)):
        a.facet([(x - r, y), ((x + tip[0]) / 2 - r, (y + tip[1]) / 2), tip, ((x + tip[0]) / 2 + r, (y + tip[1]) / 2), (x + r, y)], "frost")
    folded(a, "sky", 11, 3, 8, 0.52)
    for y in (20.6, 24.2):
        a.put(np.maximum(np.abs(a.Y - y - 0.6 * np.sin(a.X * 0.45)) - 0.55, np.abs(a.X - 16) - 12.8), "frost", 0.84)
    a.part(np.abs(ellipse(a.X, a.Y, 16, 12.6, 5.6, 2.5)) - 1.3, "frost", 1.2, 0.72)
    a.flat(ellipse(a.X, a.Y, 16, 12.8, 4.0, 1.2), "sky", 0.06)
    for s in (-1, 1):
        a.tube(curve([(16, 15.6), (16 + s * 2.4, 17.4), (16 + s * 4.6, 21)], 8), 0.95, 0.6, "frost", 0.7, 0.6)
    a.ball(16, 15.8, 1.5, "frost", 0.8)
    for i, x in enumerate((5.2, 9.6, 14, 18.4, 22.8, 27)):
        h = (4.0, 3.0, 4.4, 3.2, 4.2, 3.0)[i]
        a.poly([(x - 1.4, 27), (x + 1.4, 27), (x, 27 + h)], "frost", 1.2, 0.8, line=0.7)


# --- rings ----------------------------------------------------------------------------------------------------------

def ring_copper(a):
    # The bone of the last owner still sticks through it.
    a.part(ellipse(a.X, a.Y, 16, 28.2, 6.4, 2.6), "band", 1.8, 0.46)
    back = np.maximum(np.abs(ellipse(a.X, a.Y, 16, 15, 11, 9.4)) - 2.4, a.Y - 15)
    a.part(back, "copper", 2.4, 0.42, 0.8)
    a.part(np.minimum.reduce([segment(a.X, a.Y, (16, 10), (16, 26), 2.3), circle(a.X, a.Y, 14.2, 7.6, 2.5), circle(a.X, a.Y, 17.8, 7.6, 2.5), circle(a.X, a.Y, 16, 27, 3.1)]), "bone", 2.4, 0.64)
    front = np.maximum(np.abs(ellipse(a.X, a.Y, 16, 15, 11, 9.4)) - 2.4, 15 - a.Y)
    a.part(front, "copper", 2.4, 0.6, 0.85)
    whole = np.abs(ellipse(a.X, a.Y, 16, 15, 11, 9.4)) - 2.4
    a.flat(np.maximum(whole + 0.3, 1.0 - 9 * (noise(a.X, a.Y, 14, 3.6, 2) - 0.56)), "patina", 0.62)
    for x, y in ((5.4, 17), (16.4, 24.2), (26.2, 12.6)):
        a.flat(np.maximum(ellipse(a.X, a.Y, x, y, 2.6, 2.0), whole + 0.2), "patina", 0.7)
    a.put(ellipse(a.X, a.Y, 8.4, 20.6, 1.8, 0.6, 0.7), "copper", 1.0)


def band_ring(a, y, ramp, rx=8.6, ry=7.6, w=2.1, base=0.58):
    a.part(np.abs(ellipse(a.X, a.Y, 16, y, rx, ry)) - w, ramp, w, base, 0.85)


def ring_tooth(a):
    a.part(np.abs(ellipse(a.X, a.Y, 16, 28, 9, 2.6)) - 0.7, "brass", 0.9, 0.6)
    band_ring(a, 20.4, "steel")
    d = np.minimum.reduce([polygon(a.X, a.Y, [(9.4, 5), (22.6, 5), (22, 11), (20.8, 16.4), (18, 16.4), (16, 12.6), (14, 16.4), (11.2, 16.4), (10, 11)]),
                           circle(a.X, a.Y, 12, 5, 3.0), circle(a.X, a.Y, 20, 5, 3.0), circle(a.X, a.Y, 16, 4.6, 2.6)])
    a.part(d, "bone", 3.4, 0.7, 0.7)
    a.put(polyline(a.X, a.Y, [(16, 3.4), (15.4, 5.8), (16.4, 7.6)], 0.4), "bone", 0.24)
    a.flat(np.maximum(ellipse(a.X, a.Y, 16, 13.6, 3, 1.8), -(d + 6)), "blood", 0.5)
    for s in (-1, 1):
        a.part(circle(a.X, a.Y, 16 + s * 5.6, 14.4, 1.5), "steel", 1.2, 0.72)


def ring_worm(a):
    a.part(ellipse(a.X, a.Y, 16, 28.4, 5.6, 2.2), "band", 1.6, 0.46)
    segments = lambda angle: -0.17 * (np.sin(angle) > 0.62)
    t = np.arctan2(a.Y - 18, a.X - 16)
    a.part(np.maximum(np.abs(ellipse(a.X, a.Y, 16, 17, 11.4, 6.6)) - 2.3, a.Y - 17), "worm", 2.3, 0.42, 0.8, segments(t * 20))
    a.part(np.minimum(segment(a.X, a.Y, (16, 13), (16, 26), 2.0), circle(a.X, a.Y, 16, 12, 2.7)), "bone", 2, 0.6)
    a.part(np.maximum(np.abs(ellipse(a.X, a.Y, 16, 17, 11.4, 6.6)) - 2.5, 17 - a.Y), "worm", 2.5, 0.58, 0.85, segments(t * 20))
    neck = curve([(5.2, 18), (3, 6), (13, 2.4), (20.4, 5.6)], 20)
    a.tube(neck, 2.4, 2.9, "worm", 0.58, extra=-0.15 * (np.sin(a.X * 2.0 - a.Y * 1.1) > 0.7))
    a.ball(22, 6.6, 4.3, "worm", 0.62)
    a.flat(ellipse(a.X, a.Y, 23.6, 7.6, 2.7, 2.9), "gore", 0.1)
    for q in range(7):
        t0 = q * 2 * np.pi / 7
        c, s = np.cos(t0), np.sin(t0)
        a.flat(polygon(a.X, a.Y, [(23.6 + 2.9 * np.cos(t0 - 0.34), 7.6 + 3.1 * np.sin(t0 - 0.34)), (23.6 + 1.1 * c, 7.6 + 1.2 * s), (23.6 + 2.9 * np.cos(t0 + 0.34), 7.6 + 3.1 * np.sin(t0 + 0.34))]), "bone", 0.92)
    a.put(ellipse(a.X, a.Y, 19.4, 4.2, 1.3, 0.7, -0.4), "worm", 1.0)


def ring_finger(a):
    t = 0.3
    c, s = np.cos(t), np.sin(t)
    U, V = (a.X - 16) * c + (a.Y - 16) * s, -(a.X - 16) * s + (a.Y - 16) * c
    for x, y0, y1 in ((-3.4, 9, 14.6), (0.4, 9, 16.0), (3.6, 9, 13.2)):  # what is left of the hand
        a.part(np.minimum(segment(U, V, (x, y0), (x, y1), 1.0), circle(U, V, x, y1, 1.3)), "blood", 1.2, 0.56, line=0.6)
    finger = np.minimum(box(U, V, -4.8, -14.6, 4.8, 10.4, 4.6), ellipse(U, V, 0, -4.4, 5.2, 2.6))
    a.part(finger, "flesh", 4.8, 0.7, 0.62, 0.05 * (noise(a.X, a.Y, 3, 3) - 0.5))
    a.part(box(U, V, -5.0, 7.4, 5.0, 10.6, 1.8), "gore", 1.6, 0.52, line=0.4)
    a.part(ellipse(U, V, -0.6, -11, 2.9, 3.3), "bone", 2.2, 0.72, 0.5, line=0.4)
    for y in (-5.6, -4.2):
        a.flat(np.maximum(np.abs(V - y - 0.05 * U * U) - 0.35, np.abs(U) - 3.2), "flesh", 0.34)
    a.part(np.maximum(np.abs(V - 3.0 - 0.06 * U * U * -1) - 1.7, np.abs(U) - 6.0), "brass", 1.6, 0.66, 0.85)
    gem = np.abs(U + 0.2) * 0.86 + np.abs(V - 3.0)
    a.put(gem - 4.8, "brass", 0.0)
    a.put(gem - 4.2, "brass", 0.62)
    a.put(gem - 3.2, "blood", np.where(U + V < 2.6, 0.9, 0.56))
    a.put(circle(U, V, -1.2, 1.8, 0.6), "blood", 1.0)


def ring_hourglass(a):
    a.part(ellipse(a.X, a.Y, 16, 28.4, 8.6, 2.5), "violet", 1.8, 0.5)
    band_ring(a, 21.8, "brass", 7.4, 5.8, 1.9)
    glass = np.minimum(polygon(a.X, a.Y, [(10.6, 3.4), (21.4, 3.4), (20.6, 7.4), (17, 10), (15, 10), (11.4, 7.4)]), polygon(a.X, a.Y, [(15, 9.4), (17, 9.4), (20.6, 12.4), (21.4, 16.4), (10.6, 16.4), (11.4, 12.4)]))
    a.part(glass, "glass", 1.8, 0.56, 0.8)
    a.flat(np.maximum(glass + 1.0, np.minimum(6.0 - a.Y, 99)) + 99 * (a.Y > 10), "arcane", 0.66)
    a.flat(np.maximum(glass + 1.0, 13.4 + 0.2 * np.abs(a.X - 16) - a.Y), "arcane", 0.74)
    a.put(segment(a.X, a.Y, (16, 8), (16, 14), 0.4), "arcane", 0.9)
    for y in (2.8, 17.0):
        a.part(ellipse(a.X, a.Y, 16, y, 7.4, 2.1), "brass", 1.5, 0.66)
    for x in (9.8, 22.2):
        a.part(segment(a.X, a.Y, (x, 4), (x, 16), 0.85), "bone", 0.9, 0.7, line=0.6)
    a.put(segment(a.X, a.Y, (12.8, 5.4), (12.8, 6.4), 0.5), "glass", 1.0)


def ring_revenant(a):
    for s in (-1, 1):
        for y, x1, y1 in ((12.4, 2.4, 9.4), (16, 0.6, 16.4), (19.4, 3.4, 23.4)):
            a.poly([(16 + s * 6, y - 1.8), (16 + s * (16 - x1), y1), (16 + s * 6, y + 1.8)], "steel", 1.6, 0.58)
    a.facet([(12.4, 10), (11.8, 5), (16, 0.4), (20.2, 5), (19.6, 10)], "amber")
    band_ring(a, 25.2, "iron", 5.6, 4.4, 1.6, 0.62)
    a.skull(16, 15.8, 1.55, "amber", "steel")


# --- things that were inside someone --------------------------------------------------------------------------------

def mat_gland(a):
    a.part(ellipse(a.X, a.Y, 16, 26.8, 11.6, 3.8), "slime", 2.4, 0.32)
    a.tube(curve([(21, 9.6), (22.4, 3.4), (27.6, 3.8)], 10), 2.0, 2.4, "violet", 0.54)
    a.part(ellipse(a.X, a.Y, 28.2, 4.2, 1.4, 2.2), "violet", 1, 0.3, line=0.4)
    d = polygon(a.X, a.Y, curve([(3.4, 21), (3, 9), (14, 5.4), (22, 8.6)], 14) + curve([(22, 8.6), (30, 11), (30, 27), (16, 27.6)], 14) + curve([(16, 27.6), (4.6, 28), (3.4, 21)], 8))
    a.part(d, "slime", 7, 0.6, 0.7, 0.14 * (noise(a.X, a.Y, 3, 4) - 0.5))
    for p in ([(10, 11), (12, 17), (9.6, 23)], [(17, 8), (18.6, 15), (17, 24)], [(18.6, 15), (23, 17), (24.6, 22)]):
        a.flat(polyline(a.X, a.Y, curve(p), 0.95, 0.6), "violet", 0.52, d + 0.6)
    a.put(ellipse(a.X, a.Y, 8.2, 13.6, 1.5, 2.8, 0.6), "slime", 1.0)
    a.put(ellipse(a.X, a.Y, 25.4, 15, 0.8, 1.6), "slime", 1.0)


def mat_knuckles(a):
    for p, q, r in (((5, 25.4), (13, 21), 2.2), ((13.6, 26.6), (25.4, 24.6), 2.2), ((7.4, 14), (17, 19), 2.4), ((14.6, 9.4), (24.4, 14.4), 2.5), ((20, 19.6), (27.4, 19), 2.1), ((13.4, 17), (15.6, 7.8), 2.1)):
        d = np.minimum.reduce([segment(a.X, a.Y, p, q, r * 0.78), circle(a.X, a.Y, p[0], p[1] - r * 0.5, r), circle(a.X, a.Y, p[0], p[1] + r * 0.6, r), circle(a.X, a.Y, *q, r * 1.3)])
        a.part(d, "bone", 2.2, 0.62, 0.75, 0.08 * (noise(a.X, a.Y, 5, 2) - 0.5))
    for x, y, r in ((17.4, 13, 2.2), (27.4, 19, 2.3), (15.4, 6.4, 1.7)):
        a.part(circle(a.X, a.Y, x, y, r) + 0.9 * (noise(a.X, a.Y, 6, 1.4) - 0.5), "blood", 1.8, 0.5, line=0.4)


def mat_cube(a):
    a.part(ellipse(a.X, a.Y, 16, 27, 14, 4), "gore", 2, 0.5, 0.8)
    a.flat(ellipse(a.X, a.Y, 16, 26.8, 10.8, 2.4), "gore", 0.24)
    top, left, right = [(15, 2.6), (27.4, 7.6), (17.6, 13.4), (4.8, 8.2)], [(4.8, 8.2), (17.6, 13.4), (17.4, 28.4), (6, 23.6)], [(17.6, 13.4), (27.4, 7.6), (26.4, 22.6), (17.4, 28.4)]
    a.put(polygon(a.X, a.Y, [(15, 2.6), (27.4, 7.6), (26.4, 22.6), (17.4, 28.4), (6, 23.6), (4.8, 8.2)]) - 0.9, "blood", 0.0)
    swirl = 0.18 * (noise(a.X, a.Y, 13, 3) - 0.5)
    a.put(polygon(a.X, a.Y, left), "blood", 0.5 + swirl)
    a.put(polygon(a.X, a.Y, right), "blood", 0.3 + swirl)
    a.put(polygon(a.X, a.Y, top), "blood", 0.78 + swirl)
    a.put(polyline(a.X, a.Y, [(5.4, 8.4), (17.6, 13.4), (27, 7.8)], 0.42), "blood", 0.97)
    for x, y0, y1, r in ((8.4, 10, 17, 1.0), (12.4, 11.6, 21.4, 1.2), (21.4, 11.4, 19.4, 1.1), (25, 9.4, 14, 0.9)):  # it still runs
        a.put(np.minimum(segment(a.X, a.Y, (x, y0), (x, y1), r * 0.75), circle(a.X, a.Y, x, y1, r)), "blood", 0.68 if x < 17 else 0.5)
        a.spot(x - 0.3, y1 - 0.2, 0.42, "blood", 1.0)
    a.put(ellipse(a.X, a.Y, 13, 6.6, 3.0, 0.9, 0.1), "blood", 1.0)
    a.put(ellipse(a.X, a.Y, 8.4, 20.6, 0.9, 1.7), "blood", 0.95)


def mat_sinew(a):
    for s in (-1, 1):
        a.part(circle(a.X, a.Y, 16 + s * 11.6, 18.4, 3.4) + 1.2 * (noise(a.X, a.Y, 7, 1.6) - 0.5), "blood", 2.4, 0.46)
    for i, (y0, y1, ramp) in enumerate(((7.4, 9.6, "worm"), (10.8, 26.8, "linen"), (14, 12, "linen"), (17.4, 22.6, "worm"), (20.6, 15.4, "linen"), (24, 19.6, "worm"), (26.6, 24.6, "linen"))):
        a.tube(curve([(5, 18.4 + (y0 - 17) * 0.42), (10, y0), (15, 16.6 + (i - 3) * 0.9)], 12) + curve([(17, 16.6 + (i - 3) * 0.9), (22, y1), (27, 18.4 + (y1 - 17) * 0.42)], 12), 1.0, 1.0, ramp, 0.66, 0.6)
    a.part(box(a.X, a.Y, 13.6, 11, 18.4, 22.4, 1.6), "band", 1.6, 0.6)
    for y in (13.6, 16.6, 19.6):
        a.put(segment(a.X, a.Y, (14, y + 0.5), (18, y - 0.4), 0.38), "band", 0.2)


def mat_eye(a):
    for p, r in (([(8, 23), (5, 29), (1.8, 26.6)], 1.5), ([(9.6, 25), (9.4, 31), (4.8, 30.6)], 1.2), ([(6.4, 20), (3, 21.6), (2, 18.4)], 1.1)):
        a.tube(curve(p), r, r * 0.6, "blood", 0.56, 0.7)
    d = circle(a.X, a.Y, 17, 15.4, 11.6)
    a.part(d, "bone", 10, 0.8, 0.5)
    for i in range(10):
        t = i * 0.63 + 0.2
        points = [(17 + 11.2 * np.cos(t), 15.4 + 11.2 * np.sin(t)), (17 + 9 * np.cos(t + 0.12), 15.4 + 9 * np.sin(t + 0.12)), (17 + 7 * np.cos(t - 0.1), 15.4 + 7 * np.sin(t - 0.1))]
        a.flat(polyline(a.X, a.Y, points, 0.5, 0.2), "blood", 0.62, d + 0.3)
    a.tube(curve([(18, 4.4), (20.6, 5), (21.4, 8)]), 0.9, 0.6, "blood", 0.56, 0)
    x, y = 14.6, 16.4
    a.spot(x, y, 6.0, "patina", 0.14)
    a.put(circle(a.X, a.Y, x, y, 5.2), "patina", 0.62 + 0.16 * np.sin(np.arctan2(a.Y - y, a.X - x) * 11) - 0.02 * (a.Y - y))
    a.spot(x, y, 2.6, "dark", 0.0)
    a.put(ellipse(a.X, a.Y, x - 2.8, y - 3.4, 1.6, 1.3), "bone", 1.0)
    a.spot(x + 2.4, y + 2.8, 0.7, "patina", 1.0)


def mat_tongue(a):
    d = box(a.X, a.Y, 5.6, 8, 26.4, 30, 3.4)
    a.put(d - 0.8, "glass", 0.0)
    a.put(d, "glass", a.lit(d, 1.8, 0.5, 0.85))
    a.flat(d + 1.7, "slime", 0.62 - 0.02 * (a.X - 16) + 0.14 * (noise(a.X, a.Y, 9, 4) - 0.5))
    a.put((d < -1.7) & (np.abs(a.Y - 11.6) < 0.6), "slime", 0.95)
    tongue = polygon(a.X, a.Y, curve([(11.4, 7), (10.4, 19), (16, 28.6)], 12) + curve([(16, 28.6), (22.4, 19), (20.6, 7)], 12))
    a.part(tongue, "worm", 3.6, 0.5, 0.8, 0.12 * (noise(a.X, a.Y, 5, 1.2, 1) - 0.5))
    a.put(segment(a.X, a.Y, (16, 9), (16.2, 24), 0.5), "worm", 0.2)
    a.part(box(a.X, a.Y, 5.4, 5.6, 26.6, 9, 1.4), "steel", 1.6, 0.62)
    a.part(ellipse(a.X, a.Y, 16, 3.6, 10, 2.6), "brass", 2, 0.58)
    a.put(segment(a.X, a.Y, (8.4, 14), (8.4, 22), 0.75), "glass", 1.0)
    for x, y, r in ((23.6, 24, 1.0), (24, 18.4, 0.7), (9.6, 26, 0.8)):
        a.spot(x, y, r, "slime", 1.0)


def mat_liver(a):
    for p in ([(14, 13), (12.6, 7), (9, 4.6)], [(18, 13), (19.4, 7.4), (24, 5.6)]):
        a.tube(curve(p), 1.7, 1.9, "band", 0.62)
        a.part(ellipse(a.X, a.Y, *p[-1], 1.8, 1.4, 0.4), "gore", 1, 0.2, line=0.5)
    d = polygon(a.X, a.Y, curve([(1.8, 18), (2, 8.6), (13, 9.4), (17, 13)], 14) + curve([(17, 13), (24, 8.4), (31, 13), (30, 20)], 14) + curve([(30, 20), (28, 27.6), (20, 27), (17.4, 23.4)], 12)
                + curve([(17.4, 23.4), (12, 29), (2.4, 27), (1.8, 18)], 14))
    a.part(d, "gore", 6, 0.62, 0.85, 0.14 * (noise(a.X, a.Y, 8, 4) - 0.5))
    a.put(polyline(a.X, a.Y, curve([(17, 13.6), (15.6, 18), (17.4, 23)]), 0.55), "gore", 0.12)
    a.put(ellipse(a.X, a.Y, 7.6, 14.2, 3.2, 1.4, -0.4), "worm", 0.86)
    a.put(ellipse(a.X, a.Y, 24.6, 14, 2.2, 0.9, 0.2), "worm", 0.74)
    a.tube(curve([(20, 20), (18.4, 22)]), 0.9, 1.2, "slime", 0.5, 0.6)
    a.ball(19, 25.4, 3.6, "slime", 0.62)
    a.spot(17.8, 24.2, 0.8, "slime", 1.0)
    for x, y in ((10.6, 13), (11.4, 14.6)):  # still warm
        a.spot(x, y, 0.4, "worm", 0.9)


def mat_tooth(a):
    d = np.minimum.reduce([polygon(a.X, a.Y, [(6, 7), (26, 7), (26.4, 16), (24.6, 22), (23.6, 30.6), (19.8, 30.6), (18.6, 23.6), (13.4, 23.6), (12.2, 30.6), (8.4, 30.6), (7.4, 22), (5.6, 16)]),
                           circle(a.X, a.Y, 9.8, 6.8, 4.2), circle(a.X, a.Y, 22.2, 6.8, 4.2), circle(a.X, a.Y, 16, 7, 3.8)])
    a.part(d, "bone", 5, 0.72, 0.65, -0.16 * np.clip((a.Y - 22) / 8, 0, 1))
    a.put(polyline(a.X, a.Y, curve([(12, 3.6), (16, 9), (20, 3.6)]), 0.5), "bone", 0.36)
    for x, r in ((11, 0.2), (21, -0.2)):
        a.put(ellipse(a.X, a.Y, x, 12, 2.2, 2.7, r) - 0.4, "bone", 0.3)
        a.put(ellipse(a.X, a.Y, x, 12, 2.0, 2.5, r), "dark", 0.0)
    a.put(ellipse(a.X, a.Y, 16, 18.8, 3.0, 4.0) - 0.6, "bone", 0.3)
    a.put(ellipse(a.X, a.Y, 16, 18.8, 3.0, 4.0), "gore", 0.1)
    a.part(np.minimum(ellipse(a.X, a.Y, 16.2, 22.4, 1.9, 2.4), segment(a.X, a.Y, (16.8, 23), (17, 28), 0.8)), "blood", 1.4, 0.6, line=0.3)
    a.put(ellipse(a.X, a.Y, 8.4, 5.4, 1.5, 1.0, -0.5), "bone", 1.0)


def mat_heart(a):
    a.tube(curve([(12, 11), (10, 1), (3, 5.4), (4, 9.6)], 16), 2.9, 2.2, "worm", 0.56)
    a.part(ellipse(a.X, a.Y, 4.2, 10, 2.2, 1.3), "gore", 1, 0.2, line=0.5)
    a.tube(curve([(19, 10), (19.6, 5), (23.6, 2.8)], 10), 2.5, 2.3, "violet", 0.58)
    a.part(ellipse(a.X, a.Y, 24, 2.6, 2.1, 1.3, -0.5), "violet", 1, 0.16, line=0.5)
    d = np.minimum.reduce([circle(a.X, a.Y, 11.4, 15.4, 7.8), circle(a.X, a.Y, 21, 15, 7.4), polygon(a.X, a.Y, [(3.8, 17), (28.2, 16.4), (24, 24.4), (15.4, 31), (8, 25)])])
    a.part(d, "blood", 7, 0.52, 0.75, 0.12 * (noise(a.X, a.Y, 7, 4) - 0.5))
    a.part(ellipse(a.X, a.Y, 16.4, 10.4, 3.6, 2.4, 0.2), "fur", 1.8, 0.72, line=0.5)
    for p in ([(17, 12), (12, 18), (15.6, 28)], [(14, 18), (9, 20), (8.6, 24)], [(14.4, 21), (20, 21.4), (22.4, 17)], [(24, 11), (26, 15), (25, 19)]):
        a.flat(polyline(a.X, a.Y, curve(p), 0.75, 0.35), "violet", 0.4, d + 0.4)
    a.part(ellipse(a.X, a.Y, 19.8, 24.4, 3.4, 2.4, -0.5), "blood", 1.6, 0.76, line=0.3)
    a.put(ellipse(a.X, a.Y, 7.4, 13, 1.6, 2.6, 0.5), "blood", 1.0)


def mat_bottle(a):
    body = polygon(a.X, a.Y, [(12.8, 9.4), (19.2, 9.4), (20.4, 12.6), (26.4, 19), (25.2, 30), (6.8, 30), (5.6, 19), (11.6, 12.6)])
    a.put(body - 0.8, "arcane", 0.0)
    a.put(body, "arcane", a.lit(body, 1.8, 0.62, 0.8))
    mist = 0.5 + 0.5 * np.sin(2 * np.arctan2(a.Y - 22, a.X - 16) + np.hypot(a.X - 16, a.Y - 22) * 0.9)
    a.flat(body + 1.6, "arcane", 0.34 + 0.26 * mist)
    a.flat(polygon(a.X, a.Y, [(7.6, 19.6), (12.4, 14), (13, 28.4), (8.4, 28.4)]), "arcane", 0.68, body + 1.6)
    a.flat(ellipse(a.X, a.Y, 16.4, 21.6, 5.0, 5.4), "frost", 0.4)
    a.flat(np.minimum(ellipse(a.X, a.Y, 16.4, 21, 4.4, 4.3), box(a.X, a.Y, 14.2, 22, 18.6, 26.8, 0.8)), "frost", 0.8)
    for x in (14.6, 18.2):
        a.put(ellipse(a.X, a.Y, x, 21, 1.15, 1.4), "frost", 0.0)
    a.put(ellipse(a.X, a.Y, 16.4, 24.8, 0.9, 1.2), "frost", 0.0)
    a.part(box(a.X, a.Y, 11.4, 7.6, 20.6, 10.6, 1), "brass", 1.2, 0.62)
    a.part(np.minimum(ellipse(a.X, a.Y, 16, 4.6, 4.6, 3.8), circle(a.X, a.Y, 12.6, 7.6, 1.3)) + 0.7 * (noise(a.X, a.Y, 4, 2) - 0.5), "blood", 2.6, 0.5)
    a.put(ellipse(a.X, a.Y, 14, 3.4, 1.2, 0.8, -0.4), "blood", 1.0)
    a.put(segment(a.X, a.Y, (8.8, 20), (9.4, 26), 0.55), "bone", 1.0)


ITEMS = {
    "Gold": gold,
    "HealthPotionSmall": potion_small("blood"), "HealthPotionMedium": potion_medium("blood"), "HealthPotionLarge": potion_large("blood"),
    "ManaPotionSmall": potion_small("mana"), "ManaPotionMedium": potion_medium("mana"), "ManaPotionLarge": potion_large("mana"),
    "HatFelt": hat_felt, "HatBucket": hat_bucket, "HatMushroom": hat_mushroom, "HatSkull": hat_skull, "HatEyes": hat_eyes, "HatMotherMaw": hat_maw, "HatPrismHalo": hat_halo,
    "RobeApprentice": robe_apprentice, "RobeQuilt": robe_quilt, "RobeBandage": robe_bandage, "RobeHide": robe_hide, "RobeExecutioner": robe_executioner, "RobeLastWinter": robe_winter,
    "RingCopper": ring_copper, "RingTooth": ring_tooth, "RingWorm": ring_worm, "RingFinger": ring_finger, "RingHourglass": ring_hourglass, "RingRevenantKnuckle": ring_revenant,
    "MatSlimeGland": mat_gland, "MatKnuckleBones": mat_knuckles, "MatBloodThimble": mat_cube, "MatStringySinew": mat_sinew, "MatStaringEye": mat_eye,
    "MatPickledTongue": mat_tongue, "MatWarmLiver": mat_liver, "MatScreamingTooth": mat_tooth, "MatBeatingHeart": mat_heart, "MatBottledLastWords": mat_bottle,
}


def icon(name, size=32):
    a = Paint(size, units=32)
    ITEMS[name](a)
    return a.resolve(0.16, outline=True)  # hardly any dithering, so that the shapes stay clean


def empty_ring():
    """A plain ring with a stone, only for its outline."""
    a = Paint(32)
    a.part(np.abs(ellipse(a.X, a.Y, 16, 19.6, 8.6, 8.2)) - 2.0, "steel")
    a.poly([(11.6, 4), (20.4, 4), (22.6, 8), (16, 14.6), (9.4, 8)], "steel")
    return a.resolve(0, outline=True)
