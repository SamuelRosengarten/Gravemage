"""The small things that stand everywhere, built from built_parts.py: barrels and crates, braziers and lanterns, candles, rubble, the gibbet and the
wheel, heads on stakes. Plain Python, no bpy. kit.py gives them out under their old names, in their old sizes."""

import math
import random

import built_camp as camp
import built_parts as built
import deadkit
import growth
import rpg_mesh as shapes
from built_parts import CASTLE, DARK, GREY, IRON, METAL, OAK, TIMBER, block, board, scaled, shown, timber, wound
from growth import mix
from kit import Part


def barrel():
    """Sixteen staves with joints between them, four hoops, a lid of five boards and a bung. About 900 triangles."""
    p, rng = Part("Barrel"), random.Random(213)
    staves, rows = 16, ((29, 0), (36, 17), (40.5, 34), (41.4, 48), (40.5, 62), (36, 80), (30, 97))
    for i in range(staves):
        a, b = math.tau * i / staves, math.tau * (i + 1) / staves
        tone, lane, lift, out = scaled(tuple(mix(c, d, rng.random()) for c, d in zip(OAK, GREY)), rng.uniform(0.78, 1.08)), rng.uniform(0, 0.68), rng.uniform(-1.6, 1.6), rng.choice((0, 0, 0, 0.9, -0.8))
        # A stave is a flat board whose two edges are rubbed
        cuts = ((a + 0.02, -1.0, 0.45), (a + 0.08, 0, 1.18), (b - 0.08, 0, 1.0), (b - 0.02, -1.0, 0.4))
        at = lambda c, k: (math.cos(c[0]) * (rows[k][0] + c[1] + out), math.sin(c[0]) * (rows[k][0] + c[1] + out), rows[k][1] + lift * (k == len(rows) - 1))
        for k in range(len(rows) - 1):
            low, high = 0.55 + 0.45 * min(1, rows[k][1] / 30), 0.55 + 0.45 * min(1, rows[k + 1][1] / 30)
            for m in (0, 1, 2):
                c, d = cuts[m], cuts[m + 1]
                u0, u1 = lane + m * 0.014, lane + m * 0.014 + 0.014
                p.face([at(c, k), at(d, k), at(d, k + 1), at(c, k + 1)], [(u0, rows[k][1] / 300), (u1, rows[k][1] / 300), (u1, rows[k + 1][1] / 300), (u0, rows[k + 1][1] / 300)], TIMBER,
                       [scaled(tone, c[2] * low), scaled(tone, d[2] * low), scaled(tone, d[2] * high), scaled(tone, c[2] * high)])
        # Its head, pale where it was sawn, and its inside above the lid
        r, z = rows[-1][0] + out, 97 + lift
        q = [(math.cos(t) * s, math.sin(t) * s, h) for t, s, h in ((a + 0.03, r, z), (b - 0.03, r, z), (b - 0.03, r - 4, z), (a + 0.03, r - 4, z))]
        p.face(q, [(0.8 + 0.01 * k, 0.5) for k in range(4)], TIMBER, [built.PALE] * 4)
        p.face([q[3], q[2], (q[2][0], q[2][1], 90), (q[3][0], q[3][1], 90)], [(lane, 0), (lane + 0.02, 0), (lane + 0.02, 0.03), (lane, 0.03)], TIMBER, [scaled(tone, 0.6)] * 4)
    edges = [-27, -17, -5.5, 6, 17, 27]
    for y0, y1 in zip(edges, edges[1:]):
        half = lambda y: math.sqrt(max(0, 27.4 ** 2 - y * y))
        q = [(-half(y0 + 0.4), y0 + 0.4), (half(y0 + 0.4), y0 + 0.4), (half(y1 - 0.4), y1 - 0.4), (-half(y1 - 0.4), y1 - 0.4)]
        u, z, tone = rng.uniform(0, 0.6), 92 + rng.uniform(-0.8, 0.8), scaled(GREY, rng.uniform(0.84, 1.1))
        p.face([(x, y, z) for x, y in q], [(u + y / 300 + 0.1, x / 300) for x, y in q], TIMBER, [tone] * 4)
    p.face([(math.cos(math.tau * k / 12) * 27, math.sin(math.tau * k / 12) * 27, 90.4) for k in range(12)], [(0, 0)] * 12, TIMBER, [shown(0.1, 0.09, 0.08)] * 12)
    for z in (9, 25, 71, 87):
        r = 41.8 - ((z - 48) / 48) ** 2 * 11.4
        slope = -2 * (z - 48) / 48 ** 2 * 11.4 * 3.4
        hoop = [(r - slope, z - 3.4), (r + 1.7 - slope, z - 3.1), (r + 1.7 + slope, z + 3.1), (r + slope, z + 3.4)]
        ring = [[(math.cos(math.tau * k / 20) * s, math.sin(math.tau * k / 20) * s, h) for s, h in hoop] for k in range(20)]
        for k in range(20):
            for m, light in ((0, 0.6), (1, 1.0), (2, 1.6)):
                c, d = ring[k], ring[(k + 1) % 20]
                p.face([c[m], d[m], d[m + 1], c[m + 1]], [(k * 0.08, 0.02 * m), (k * 0.08 + 0.08, 0.02 * m), (k * 0.08 + 0.08, 0.02 * m + 0.03), (k * 0.08, 0.02 * m + 0.03)], IRON, [scaled(METAL, light)] * 4)
        a = 2.6 + z * 0.03
        for d in (-0.05, 0.05):
            built.rivet(p, (math.cos(a + d) * (r + 1.7), math.sin(a + d) * (r + 1.7), z), (math.cos(a), math.sin(a), 0), 1.9)
    return p


def crate():
    """Boards on a frame, a brace across every side, iron on its corners. One board of its lid has come up. About 1,400 triangles."""
    p, rng = Part("Crate"), random.Random(222)
    p.add(shapes.box(68, 68, 64, 0.0), TIMBER, (0, 0, 38), shift=(0, 0), tint=shown(0.1, 0.09, 0.08))
    hue = lambda: tuple(mix(a, b, rng.random()) for a, b in zip(OAK, GREY))
    for yaw in (0, 90, 180, 270):
        turn = built.turned((0, 0, 0), (0, 0, yaw))
        for i in range(4):
            board(p, (4, 73, 16.8), (37 + rng.uniform(-0.8, 0.6), rng.uniform(-0.8, 0.8), 12.5 + i * 17.6), (rng.uniform(-0.7, 0.7), 0, 0), rng, hue(), place=turn, wear=0.8)
        for side in (-1, 1):
            board(p, (5, 11, 80), (41, side * 35, 40), rng=rng, tint=DARK, place=turn)
        for z in (6, 74):
            board(p, (4.4, 60, 11), (41, 0, z), rng=rng, tint=OAK, place=turn)
        timber(p, turn((41.4, -28, 13)), turn((41.4, 28, 67)) if yaw % 180 else turn((41.4, 28, 67)), 10, rng, OAK, 0.4, steps=1, up=built.sub(turn((1, 0, 0)), (0, 0, 0)))
        for y in (-35, 35):
            for z in (9, 71):
                built.rivet(p, turn((43.9, y, z)), turn((1, 0, 0)), 2.3)
    for x in (-1, 1):
        for y in (-1, 1):
            # Plates around the upper corners
            block(p, (13, 13, 9), (x * 38.6, y * 38.6, 76), (0, 0, 0), rng, METAL, 0, False, None, IRON, 0.4, rim=1.2, foot=False)
    for i in range(4):
        up = 5 if i == 2 else 0
        board(p, (78, 18.4, 4.4), (rng.uniform(-1, 1) + up, -28.5 + i * 19, 79 + rng.uniform(-0.4, 0.4) + up * 0.6), (0, -up * 0.9, rng.uniform(-0.8, 0.8) + up * 0.6), rng, hue())
    for x in (-27, 27):
        board(p, (10, 74, 4.4), (x, 0, 83.4), rng=rng, tint=DARK)
        for y in (-28, -9, 29):
            built.rivet(p, (x, y, 85.8), (0, 0, 1), 2)
    return p


def brazier():
    """A basket of forged iron on three bent legs, full of coals. About 1,300 triangles."""
    p, rng = Part("Brazier"), random.Random(267)
    for i in range(3):
        a = math.radians(120 * i + 30)
        c, s = math.cos(a), math.sin(a)
        built.bar(p, [(c * r, s * r, z) for r, z in ((45, 2), (37, 5), (24, 24), (15, 42), (24, 60), (33, 74))], [3.6, 3.9, 3.9, 3.6, 3.2], 6, 2, rng=rng)
        block(p, (17, 14, 5), (c * 44, s * 44, 2.5), (0, 0, math.degrees(a)), rng, METAL, 0, False, None, IRON, 0.5, rim=1.4)
        built.rivet(p, (c * 30, s * 30, 66), (c, s, 0), 3)
    built.iron(p, shapes.lathe([(0, 33), (4, 34), (6, 39), (4, 44), (9, 48), (21, 51), (32, 61), (33, 65), (30, 65), (19, 55), (0, 53)], 14), rng=rng)
    for i in range(12):
        a = math.radians(30 * i)
        c, s = math.cos(a), math.sin(a)
        built.bar(p, [(c * 27, s * 27, 57), (c * 38, s * 38, 72), (c * 43, s * 43, 92), (c * 50, s * 50, 108 + 3 * (i % 2))], [2.8, 2.7, 2.4, 0.3], 4, 1, rng=rng)
        built.rivet(p, (c * 45.6, s * 45.6, 92), (c, s, 0), 2)
    for r, z, high in ((38.6, 71, 8), (43.4, 92, 10)):
        # Hollow: one looks into the basket
        growth.hoop(p, (0, 0, z), r - 1.4, 3.6, high, rng, IRON, METAL, 18)
    growth.solid(p, shapes.dome(36, 36, 14, 10, 3), IRON, (0, 0, 64), tint=shown(0.3, 0.2, 0.17), sharp=None, rng=rng)
    for i in range(17):
        a, r = i * 2.4, 32 * math.sqrt((i + 0.5) / 17)
        s = rng.uniform(8, 12)
        growth.solid(p, shapes.rock(s * 1.15, s, s * 0.8, i, 0.24, 6, 4), "ember" if i % 4 else IRON, (math.cos(a) * r, math.sin(a) * r, 76 - r * 0.16 + rng.uniform(-2, 5)), (rng.uniform(-30, 30), 0, rng.uniform(0, 360)), (1, 1, 1) if i % 4 else shown(0.3, 0.26, 0.24), sharp=25, rng=rng)
    return p


def lantern():
    """Hangs from a bracket that points towards -X, away from a wall behind it. Origin at the wall. About 500 triangles."""
    p, rng = Part("Lantern"), random.Random(285)
    block(p, (4, 12, 48), (0, 0, -8), (0, 0, 0), rng, METAL, 0, False, None, IRON, 0.5, rim=1.2)
    for z in (9, -25):
        built.rivet(p, (-2.2, 0, z), (-1, 0, 0), 2.8)
    built.bar(p, [(0, 0, 4), (-16, 0, 11), (-34, 0, 12), (-45, 0, 8), (-47, 0, 1), (-42, 0, -1)], [2.9, 2.7, 2.4, 2.0, 1.2], 5, 2, rng=rng)
    built.bar(p, [(0, 0, -24), (-10, 0, -16), (-15, 0, -4), (-22, 0, 4), (-27, 0, 11)], [2.4, 2.2, 1.9, 1.6], 5, 1, rng=rng)
    camp.lamp(p, (-40, 0, -21), rng, 0.86)
    return p


def candles(seed):
    """Candles of many nights in one puddle of wax."""
    p = Part(f"Candles{seed}")
    rng, own = random.Random(seed + 40), random.Random(seed + 4490)
    spots = []
    for i in range(rng.randint(5, 8)):
        a, r, h = rng.uniform(0, math.tau), rng.uniform(3, 24), rng.uniform(9, 30)
        x, y = math.cos(a) * r, math.sin(a) * r
        spots.append((x, y))
        candle(p, (x, y, 0), h, 3.8, own)
    # Where two burned next to each other, their wax ran together, and over the last night's
    n = 16
    for grow, low, high, light in ((1.25, -0.6, 1.3, 0.62), (0.9, 0.6, 3.0, 0.9)):
        verts = []
        for r, z in ((1.0, low), (0.9, high * 0.7), (0.62, high)):
            for i in range(n):
                a = math.tau * i / n
                far = max(max(0.0, x * math.cos(a) + y * math.sin(a)) * math.exp(-((x * math.sin(a) - y * math.cos(a)) / 9) ** 2) for x, y in spots) + 8 + 2.4 * math.sin(a * 3 + seed + grow * 9)
                verts.append((math.cos(a) * far * r * grow, math.sin(a) * far * r * grow, z))
        growth.put(p, verts, [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(2) for i in range(n)] + [tuple(range(2 * n, 3 * n))], "wax", None, [light * 0.7] * n + [light] * 2 * n, None, rng=own)
    return p


def candle(p, at, height, radius, rng):
    """Burnt down unevenly, with a hollow around the wick and what ran down its side."""
    sides, turn, x, y, z = 7, rng.uniform(0, math.tau), *at
    lean = rng.uniform(1.0, 4.0)
    top = lambda a: height + lean * math.cos(a - turn)
    ring = lambda r, h: [(x + math.cos(math.tau * k / sides) * r, y + math.sin(math.tau * k / sides) * r, z + (top(math.tau * k / sides) + h if h > -50 else 0)) for k in range(sides)]
    rows = [ring(radius * 1.15, -99), ring(radius * 0.94, 0), ring(radius * 0.6, -2.2)]
    growth.put(p, [v for r in rows for v in r], [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i) for k in range(2) for i in range(sides)] + [tuple(range(2 * sides, 3 * sides))], "wax", None,
               [0.6] * sides + [1.0] * sides + [0.8] * sides, 50, rng=rng)
    for _ in range(2):
        a = turn + math.pi + rng.uniform(-1.2, 1.2)
        c, s, h = math.cos(a) * radius, math.sin(a) * radius, top(a)
        growth.solid(p, shapes.tube([(x + c, y + s, z + h), (x + c * 1.16, y + s * 1.16, z + h * 0.6), (x + c * 1.1, y + s * 1.1, z + h * rng.uniform(0.1, 0.4))], [1.0, 1.1, 1.4], 4), "wax", tint=(0.95, 0.93, 0.9), sharp=None, rng=rng)
    growth.solid(p, shapes.lathe([(0, 0), (1.9, 3.2), (0, 10)], 6), "lamp", (x, y, z + height - 0.5), sharp=None, rng=rng)


def rubble(seed):
    """Broken blocks of a wall, the big ones below, with splinters around them. About 1,000 triangles."""
    p = Part(f"Rubble{seed}")
    rng, own = random.Random(seed), random.Random(seed + 3130)
    for i in range(15):
        a, r = rng.uniform(0, 6.28), rng.uniform(0, 75) * rng.uniform(0.4, 1)
        s = rng.uniform(0.5, 1.25) * (1.3 - r / 90)
        at = (math.cos(a) * r, math.sin(a) * r, 9 * s + max(0, 20 - r * 0.5) * rng.random())
        size, rot = (48 * s, 36 * s, 27 * s), (rng.uniform(-25, 25), rng.uniform(-25, 25), rng.uniform(0, 360))
        block(p, size, at, rot, own, CASTLE, 3, s > 0.9, foot=False)
        if s > 0.95 and own.random() < 0.5:
            built.cushion(p, lambda x, y, h, at=at, s=s: (at[0] - 14 * s + x, at[1] + y, at[2] + 13 * s + h), 30 * s, 26 * s, own, 4)
    for i in range(12):
        a, r, s = own.uniform(0, 6.28), own.uniform(30, 92), own.uniform(5, 10)
        block(p, (s * 1.5, s, s * 0.7), (math.cos(a) * r, math.sin(a) * r, s * 0.2), (own.uniform(-20, 20), own.uniform(-20, 20), a * 90), own, CASTLE, 2, False, foot=False)
    return p


def spike(seed):
    """A sharpened stake with a head on it, and what dripped down."""
    p = Part(f"Spike{seed}")
    rng, own = random.Random(seed), random.Random(seed + 3850)
    height = rng.uniform(120, 175)
    bend = own.uniform(-3, 3)
    centre, radius = (lambda z: (bend * math.sin(z / height * 3), 0)), (lambda z: 7.2 - 3.2 * z / height)
    built.pole(p, [(0, 0, -8)] + [(*centre(z), z) for z in (height * k / 4 for k in range(1, 5))], [7.6, 6.6, 5.4, 4.2], own, DARK, 8, 1)
    wound(p, (*centre(height * 0.4), height * 0.4), 6.2, (0, 0, 1), own, 3, 1.6)
    deadkit.head(p, seed, (0, 0, height - 12), rng.uniform(-25, 25), rng.uniform(-6, 14), 1.05)
    growth.drip(p, centre, radius, height - 9, height * 0.36, own, tint=(0.24, 0.1, 0.1), sides=10)
    for i in range(7):
        a, s = math.tau * i / 7 + own.uniform(-0.3, 0.3), own.uniform(12, 17)
        block(p, (s * 1.6, s * 1.3, s), (math.cos(a) * 15, math.sin(a) * 15, 4), (own.uniform(-15, 15), own.uniform(-15, 15), math.degrees(a)), own, built.ABBEY, 3, False, foot=False)
    return p


def post(p, rng, top, size, braces=4):
    """A post that is wedged between stones and braced on its sides."""
    timber(p, (0, 0, -8), top, size, rng, OAK, steps=4)
    for i in range(braces):
        a = math.tau * i / braces
        c, s = math.cos(a), math.sin(a)
        timber(p, (c * 57, s * 57, 0), (c * 8, s * 8, 43), size * 0.58, rng, DARK)
        k = rng.uniform(13, 18)
        block(p, (k * 1.6, k * 1.4, k), (c * 26 - s * 23, s * 26 + c * 23, 3), (rng.uniform(-12, 12), rng.uniform(-12, 12), rng.uniform(0, 90)), rng, built.ABBEY, 3, False, foot=False)


def gibbet():
    """A post with an arm, and a cage in which somebody was forgotten."""
    p, rng = Part("Gibbet"), random.Random(360)
    post(p, rng, (4, 0, 336), 24)
    for a, b, size in (((6, -20, 318), (6, 138, 318), 19), ((5, 6, 250), (5, 74, 311), 14), ((5, 1, 268), (5, -14, 310), 11)):
        timber(p, a, b, size, rng, OAK)
    for z in (52, 246, 300):
        built.strap(p, (0, 0, -8), (4, 0, 336), (z + 8) / 344, 24, rng=rng)
    built.strap(p, (6, -20, 318), (6, 138, 318), 0.77, 19, rng=rng)
    x, y, top = 6, 116, 268
    # What hangs moves with the wind, and only the older iron does
    dark = (0.1, 0.09, 0.11)
    growth.links(p, (x, y, 312), (x, y, top + 6), rng, 13)
    profile = ((3, top + 6), (9, top + 1), (21, top - 9), (28, top - 24), (30, top - 66), (29, top - 104), (25, top - 120), (16, top - 129))
    for r, z, high in ((9, top + 1, 2.4), (28, top - 24, 3.4), (30.4, top - 66, 3.4), (28.6, top - 106, 3.4)):
        growth.hoop(p, (x, y, z), r - 0.8, 3, 2 * high, rng, tint=dark, sides=14)
    growth.solid(p, shapes.lathe([(0, -3), (17, -3), (18, 0), (17, 2), (0, 2)], 12), "iron", (x, y, top - 129), tint=dark, rng=rng)
    for i in range(10):
        a = math.tau * i / 10
        growth.solid(p, shapes.tube([(x + math.cos(a) * r, y + math.sin(a) * r, z) for r, z in profile], [1.8] * len(profile), 4), "iron", tint=dark, sharp=None, rng=rng)
    # His legs went through the bars, and then he went
    at = lambda a, b, c: (x + a, y + b, top - 126 + c)
    deadkit.lay(p, {"head": at(-13, 8, 80), "neck": at(-4, 2, 66), "hip": at(6, 0, 10), "elbowL": at(-10, -23, 40), "elbowR": at(-2, 24, 40), "handL": at(-34, -20, 30), "handR": at(-18, 20, 12),
                    "kneeL": at(-34, -12, 15), "kneeR": at(-33, 13, 20), "footL": at(-38, -13, -24), "footR": at(-41, 15, -18)}, 2, deadkit.HEAP, (0.5, 0.42, 0.42), yaw=12, droop=40)
    return p


def wheel():
    """A breaking wheel on its post, tilted towards the camera."""
    p, rng = Part("Wheel"), random.Random(398)
    post(p, rng, (0, 0, 212), 25)
    for z in (46, 190):
        built.strap(p, (0, 0, -8), (0, 0, 212), (z + 8) / 220, 25, rng=rng)
    centre, tilt = (-16, 0, 218), (0, -58, 0)
    place = built.turned(centre, tilt)
    sides, tone, lane = 24, [rng.uniform(0.8, 1.1) for _ in range(6)], rng.uniform(0, 0.5)
    for rows, material, hue in (((((79, 8.5), (79, -8.5), (94, -8.5), (94, 8.5))), TIMBER, OAK), (((93.6, 6.5), (93.6, -6.5), (97, -6), (97, 6)), IRON, METAL)):
        for i in range(sides):
            a, b = math.tau * i / sides + (0.016 if i % 4 == 0 and material == TIMBER else 0), math.tau * (i + 1) / sides
            for k in range(4):
                (r0, z0), (r1, z1) = rows[k], rows[(k + 1) % 4]
                q = [place((math.cos(t) * r, math.sin(t) * r, z)) for t, r, z in ((a, r0, z0), (b, r0, z0), (b, r1, z1), (a, r1, z1))]
                u = lane + 0.05 * k
                p.face(q[::-1] if built.dot(growth.normal_of(q), built.sub(built.mid(q), place((math.cos(a) * 87, math.sin(a) * 87, 0)))) < 0 else q, [(u, i * 0.07), (u, i * 0.07 + 0.07), (u + 0.05, i * 0.07 + 0.07), (u + 0.05, i * 0.07)], material, [scaled(hue, tone[i // 4])] * 4)
    up = built.sub(place((0, 0, 1)), place((0, 0, 0)))
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        built.rivet(p, place((math.cos(a) * 86.5, math.sin(a) * 86.5, 8.4)), up, 3)
        a = math.tau * i / 8
        timber(p, place((math.cos(a) * 9, math.sin(a) * 9, 0)), place((math.cos(a) * 81, math.sin(a) * 81, 0)), 10.5, rng, OAK, 0.8, up=up, steps=2)
    hub = shapes.lathe([(0, -15), (12, -15), (17, -9), (17, 8), (11, 15), (6, 17), (0, 17)], 12)
    built.iron(p, ([place(v) for v in hub[0]], hub[1]), rng=rng)
    # Every limb was broken first, and then braided through the spokes
    at = lambda *q: place(q)
    deadkit.lay(p, {"head": at(56, 9, 22), "neck": at(42, 0, 21), "hip": at(-16, 0, 20), "elbowL": at(44, -46, 13), "elbowR": at(22, 47, 14), "handL": at(70, -62, -8), "handR": at(46, 74, -6),
                    "kneeL": at(-38, -34, 20), "kneeR": at(-50, 26, 19), "footL": at(-66, -62, -4), "footR": at(-88, 40, -2)}, 1, tint=(0.56, 0.4, 0.38), lost=("handL",), yaw=-15, lean=-10)
    for q in ((30, 33, 9), (-44, -49, 7), (-62, 32, 7)):
        wound(p, at(*q), 6.5, built.sub(at(q[0] * 2, q[1] * 2, q[2]), at(*q)), rng, 3, 1.5)
    return p
