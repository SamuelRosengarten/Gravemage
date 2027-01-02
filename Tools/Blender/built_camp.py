"""The camp of an army, and what stands at every road, built from built_parts.py: tents, palisades, barricades, wheels and carts, fires, lamp posts,
wells, signs, duckboards and hewn steps. Plain Python, no bpy.

Every one of them has the name, the size and the place of an older model in another kit, which it replaces: REPLACES says where. A stage that puts
the older one puts this one instead, without a change. Three sizes of form: a silhouette one knows from above, its parts, and their wear.
Canvas is pale, timber silver brown, iron nearly black: nothing here is red or blue, so that blood, banners and spells are.
"""

import functools
import math
import random

import built_parts as built
import deadkit
import growth
import kit
import rpg_mesh as shapes
from built_parts import ABBEY, CASTLE, DARK, GREY, HEMP, METAL, OAK, PALE, board, block, pole, rope, shown, timber, wound
from growth import clamp, mix, smooth
from kit import Part

# In which file a function of this name makes the older model
REPLACES = {"kit_forest": ("tent", "palisade", "barricade", "wagon_wheel", "cart", "campfire", "well", "lantern_post", "signpost"),
            "kit_clearing": ("fence",), "kit_river": ("duckboard",), "kit_heath": ("hewn_step",)}
# Models that get two simpler steps for the distance, by the beginning of their name, for MATERIALS of a stage
STEPS = ["Tent", "Wagon", "Cart", "Catapult", "Trebuchet", "SiegeTower", "GallowsTriple", "GallowsMast", "Scaffold", "Ram"]
LINEN = (shown(1.0, 0.98, 0.94), shown(0.84, 0.86, 0.88), shown(0.98, 0.84, 0.7), shown(0.82, 0.8, 0.7))


def forest():
    import kit_forest  # It may take its models from here

    return kit_forest


# Tents

def tent(seed, state="torn", length=270, width=250, height=205):
    """A ridge tent, open towards -X. state is torn, burnt or fallen. About 3,500 triangles."""
    p, rng = Part(f"Tent{state.title()}{seed}"), random.Random(seed + 700)
    burnt, fallen = state == "burnt", state == "fallen"
    wood, tint = (DARK if burnt else OAK), LINEN[seed % 4]
    half, back = width / 2, length
    top0, top1 = (0, 0, height), (back, rng.uniform(-10, 10), height * (0.34 if fallen else 0.95))
    ridge = lambda t: tuple(mix(a, b, t) for a, b in zip(top0, top1))
    gaps, fray, slack, turn = growth.noise(rng, 60), growth.noise(rng, 17), growth.noise(rng, 90), rng.uniform(0, 6)
    hole = {"torn": 1.02, "burnt": 0.34, "fallen": 0.95}[state]
    wound_at = (rng.uniform(0.35, 0.8), rng.uniform(0.3, 0.6), rng.choice((-1, 1)))

    def roof(side):
        def point(u, v):
            x, y, z = ridge(u)
            # Between the rafters it hangs, towards the pegs it is pulled, and its hem rises between them
            bay = math.sin(math.pi * (u * 3 % 1)) ** 2
            peg = 1 - bay
            hang = math.sin(math.pi * min(1, v * 1.08)) * (9 + 7 * bay + 4 * slack((u * 200, side * 50, v * 90)))
            pleat = math.sin(u * 21 + 1.6 * math.sin(v * 4 + turn)) * (1.2 + 5.5 * v ** 3)
            out = (half + 7) * v + pleat * 0.6 + 7 * peg * v ** 6
            down = (z + 5) * (1 - v) + (3 + 11 * bay) * v
            return (x + (u - 0.5) * 16 * (0.5 + v), y * (1 - v) + side * (out - hang * 0.5), down - hang * (1 - 0.4 * v) * 0.8 + pleat * 0.35 + 1.5)

        def left(u, v):
            spot = (u * back, side * 70, v * 190)
            d = math.hypot((u - wound_at[0]) / 0.13, (v - wound_at[1]) / 0.2) if side == wound_at[2] else 9
            edge = 0.25 if v < 0.06 else 0
            return min(hole + edge - gaps(spot) - 0.3 * fray(spot), d - 0.8 - 0.25 * fray(spot), (1.05 - v) * 6 + 0.35 * gaps((u * 300, 5, side)))

        def light(u, v):
            k = (0.8 + 0.3 * (1 - v)) * (0.9 + 0.1 * math.sin(u * 21 + 1.6 * math.sin(v * 4 + turn) + 0.9)) * (1 - 0.2 * math.sin(math.pi * (u * 3 % 1)) ** 2 * smooth(v * 1.6))
            mud = smooth((v - 0.8) * 5 + 0.3 * gaps((u * 260, 0, side * 9)))
            c = tuple(k * mix(1, m, 0.75 * mud) for m in (0.5, 0.43, 0.37))
            char = clamp(1.1 - left(u, v) / (0.75 if burnt else 0.07))
            return tuple(a * mix(0.4 if burnt else 1, 0.05 if burnt else 0.5, char) for a in c)

        return point, left, light

    for side in (-1, 1):
        point, left, light = roof(side)
        built.cloth(p, point, 18, 9, rng, tint, left=left, light=light, flip=side < 0)
    for x, top in ((0, top0), (back, top1)):
        if fallen and x:
            continue
        for side in (-1, 1):
            foot = (x - (3 if not x else -3), side * (half - 6), -3)
            over = 1.1 + rng.uniform(0, 0.08)
            end = tuple(a + (b - a) * over for a, b in zip(foot, (top[0] - (3 if not x else -3), top[1], top[2])))
            pole(p, [foot, tuple((a + b) / 2 + rng.uniform(-2, 2) for a, b in zip(foot, end)), end], [5.4, 4.8, 3.8], rng, wood, 6, 1)
        wound(p, (x - (3 if not x else -3), top[1], top[2] + 2), 7, (1, 0, 0), rng, 3, 1.8)
    pole(p, [ridge(-0.1), ridge(0.5), ridge(1.07)], [5.4, 5.2, 4.6], rng, wood, 6, 2)
    if not burnt:
        # The back, and the two halves of the door: one is tied aside, the other hangs as it was left
        behind = lambda u, v: tuple(mix(a, b, c) for a, b, c in zip(top1, (back - 4 + 6 * math.sin(u * 9), (u - 0.5) * 2 * (half - 4), 4), (v, v, v)))
        built.cloth(p, behind, 6, 4, rng, built.scaled(tint, 0.6), both=False, flip=True)
        built.cloth(p, lambda u, v: (-6 - 14 * v - 7 * math.sin(u * 8 + 2), -3 - (half * 0.94) * v * (0.5 + 0.5 * u) + 3 * math.sin(v * 7), height - 8 - (height - 12) * v), 5, 7, rng, built.scaled(tint, 0.94), light=lambda u, v: 0.78 + 0.22 * math.sin(u * 8 + 2))
        knot = height * 0.42
        built.cloth(p, lambda u, v: (-5 - 3 * math.sin(u * 7), 3 + (half * mix(0.9 * v, 0.9, 0) if v < 0.01 else half * v * (0.94 - 0.24 * (1 - u) * math.exp(-((v - 0.55) / 0.2) ** 2))) - 15 * (1 - u) * v * (1 - v), height - 8 - (height - 12) * v), 3, 7, rng, built.scaled(tint, 0.98), light=lambda u, v: 0.8 + 0.2 * math.sin(u * 7))
        wound(p, (-6, half * 0.5, knot), 6, (0.1, 0.4, -1), rng, 2, 1.5, sides=6)
    for side in (-1, 1):
        for x in (0, back):
            peg = (x + (-46 if x == 0 else 46), side * (half + 46), 0)
            if rng.random() < 0.85 and not (fallen and x):
                rope(p, (x, side * half * 0.5, height * 0.5), (peg[0], peg[1], 10), 7, 1.5, rng, sides=4, steps=5)
            built.wood(p, shapes.lathe([(0, -6), (2.4, -6), (3.4, 15), (4.3, 18), (3.6, 22), (0, 23)], 6), (peg[0], peg[1], -3), (0, 16 if x else -16, 0), OAK, rng=rng)
    if burnt:
        # Ribs of it have come down among the ashes
        for _ in range(4):
            a, r = rng.uniform(0, math.tau), rng.uniform(40, 110)
            q = (back * rng.uniform(0.2, 0.8), rng.uniform(-0.5, 0.5) * half, 4)
            timber(p, q, (q[0] + math.cos(a) * r, q[1] + math.sin(a) * r, rng.uniform(3, 30)), 7, rng, (1, 1, 1), material="scorched_wood", ends="broken")
    bed(p, (74, half * 0.36, 0), rng)
    return p


def bed(p, at, rng):
    """Straw, a blanket that somebody slept under, and a rolled one for the head."""
    fold, c = growth.noise(rng, 30), rng.choice((shown(0.72, 0.5, 0.4), shown(0.55, 0.58, 0.64), shown(0.58, 0.54, 0.45)))
    flat = lambda q, e: math.copysign(abs(q) ** e, q)
    verts, faces = shapes.ball(1, 1, 1, 14, 6)
    verts = [(flat(x, 0.45) * 66, flat(y, 0.5) * 29, flat(z, 0.7) * (6 + 3.4 * fold((x * 65, y * 28, 0)))) for x, y, z in verts]
    growth.solid(p, (verts, faces), built.CANVAS, (at[0], at[1], 5), (0, 0, rng.uniform(-14, 14)), c, None, None, rng)
    growth.solid(p, shapes.lathe([(0, -25), (9, -25), (12, -22), (13, -12), (11, -10), (13, 0), (11, 10), (13, 12), (12, 22), (9, 25), (0, 25)], 9), built.CANVAS, (at[0] + 58, at[1], 13), (90, 0, 0), built.scaled(c, 1.25), None, 50, rng)


# Stakes

def palisade(seed, width=210):
    """Sharpened stakes along Y, tied to two rails. Some are broken. About 1,300 triangles."""
    p, rng = Part(f"Palisade{seed}"), random.Random(seed + 730)
    count = round(width / 27)
    for i in range(count):
        y, r = -width / 2 + width * (i + 0.5) / count, rng.uniform(11, 14)
        gone = rng.random() < 0.16
        h = rng.uniform(146, 190) * (0.45 if gone else 1)
        hue = tuple(mix(a, b, rng.random()) for a, b in zip(OAK, GREY))
        line = [(0, y, -8), (rng.uniform(-3, 3), y + rng.uniform(-2, 2), h * 0.5), (rng.uniform(-4, 4), y + rng.uniform(-4, 4), h)]
        if gone:
            timber(p, line[0], line[2], r * 1.9, rng, hue, 1, ends="broken")
            continue
        pole(p, line, [r * 1.06, r, r * 0.92], rng, hue, 7, 1, point=True)
        for z in (52, 116):
            wound(p, (-7, y, z + rng.uniform(-2, 2)), r + 3, (rng.uniform(-0.15, 0.15), 0.12, 1), rng, 1, 1.9, sides=6)
    for z in (52, 116):
        pole(p, [(-15, -width / 2 - 5, z), (-14, 0, z + rng.uniform(-4, 4)), (-15, width / 2 + 5, z + rng.uniform(-3, 3))], [5.8, 5.4, 4.8], rng, OAK, 6, 2)
    foot(p, rng, [(rng.choice((-20, 19)), -width / 2 + width * (k + 0.5) / 5) for k in range(5)])
    return p


def foot(p, rng, spots, size=(8, 15), tint=ABBEY):
    """Stones that were kicked against the foot of something."""
    for x, y in spots:
        s = rng.uniform(*size)
        block(p, (s * 1.5, s * 1.2, s), (x, y, s * 0.2), (rng.uniform(-20, 20), rng.uniform(-20, 20), rng.uniform(0, 90)), rng, tint, 3, False, foot=False)


def barricade(seed):
    """Crossed stakes on a beam along Y. Stops horses, and stopped somebody."""
    p, rng = Part(f"Barricade{seed}"), random.Random(seed + 740)
    pole(p, [(0, -114, 46), (0, 0, 48), (0, 114, 44)], [10, 9.4, 8.4], rng, OAK, 7, 2)
    for i in range(6):
        y, lean = -95 + i * 38, 1 if i % 2 else -1
        pole(p, [(-lean * 46, y, -4), (0, y + 3, 50), (lean * 50, y + 6, 104)], [7.4, 7, 6.2], rng, tuple(mix(a, b, rng.random()) for a, b in zip(OAK, GREY)), 7, 1, point=True)
        wound(p, (0, y + 2, 48), 11.5, (0.2 * lean, 1, 0.1), rng, 2, 1.9, sides=7)
    if seed % 2:
        forest().corpse_into(p, (-52, 20, 84), rng, 100, drape=True)
    return p


# Wheels

def wagon_wheel(p, at, radius, rot, tint=None, missing=0):
    """In the X-Z plane before it is turned: six felloes with their joints, ten spokes, a tyre and a hub of iron. About 560 triangles.
    missing is how many twelfths of its rim are gone. tint is left from the older wheel, and not used."""
    rng = random.Random(round(radius * 7 + at[0] + at[1] * 3) + missing)
    place, whole = built.turned(at, rot), math.tau * (12 - missing) / 12
    sides, tone = 18, [rng.uniform(0.8, 1.1) for _ in range(7)]
    count = round(sides * whole / math.tau)
    lane = rng.uniform(0, 0.6)

    def rim(rows, material, hue, size):
        for i in range(count):
            a, b = whole * i / count, whole * (i + 1) / count
            # The joint of two felloes is a dark line
            a_, c = (a + 0.03 if i % 3 == 0 and material == built.TIMBER else a), built.scaled(hue, tone[i // 3 % 7])
            ends = [[place((math.cos(t) * r, y, math.sin(t) * r)) for r, y in rows] for t in (a_, b)]
            for k in range(len(rows)):
                j = (k + 1) % len(rows)
                u = lane + 0.03 * k
                v0, v1 = a * radius / 300, b * radius / 300
                p.face([ends[0][k], ends[0][j], ends[1][j], ends[1][k]], [(u, v0), (u + 0.03, v0), (u + 0.03, v1), (u, v1)], material, [built.scaled(c, 1.25 if k in (0, 2) and material == built.TIMBER else 1.0)] * 4)
        if missing:
            for t, s in ((0, 1), (whole, -1)):
                p.face([place((math.cos(t) * r, y, math.sin(t) * r)) for r, y in rows][::s], [(0.85 + 0.02 * k, 0.1) for k in range(len(rows))], built.TIMBER, [PALE] * len(rows))

    lo, hi = radius - 7, radius + 4.6
    rim(((lo, -3.4), (hi, -5), (hi, 5), (lo, 3.4)), built.TIMBER, OAK, 300)
    rim(((hi - 1, -5.6), (radius + 6.6, -4.6), (radius + 6.6, 4.6), (hi - 1, 5.6)), built.IRON, METAL, 150)
    for i in range(10):
        a = math.tau * (i + 0.4) / 10
        if a < whole - 0.1:
            c, d = math.cos(a), math.sin(a)
            timber(p, place((c * 7, 0, d * 7)), place((c * (lo + 2), 0, d * (lo + 2))), 6.4, rng, OAK, 0.62, steps=1, up=built.sub(place((0, 1, 0)), place((0, 0, 0))))
    hub = shapes.lathe([(0, -14), (4, -14), (6, -11), (9.5, -6), (9.5, 6), (6, 11), (4, 14), (0, 14)], 9)
    built.iron(p, ([place(shapes.rotate(v, (90, 0, 0))) for v in hub[0]], hub[1]), rng=rng)


def cart():
    """Lost a wheel and came down on its corner. Along Y, about 330 long with its shafts."""
    p, rng = Part("Cart"), random.Random(71)
    place = built.turned((0, 0, 52), (11, -5, 0))

    def put(size, offset, tint=OAK, rot=(0, 0, 0), **more):
        board(p, size, offset, rot, rng, tint, place=place, **more)

    for i in range(6):
        put((20.5, 230 + rng.uniform(-10, 10), 6), (-55 + i * 22, rng.uniform(-3, 3), rng.uniform(-0.8, 0.8)), GREY, ends="broken" if i == 4 else "sawn")
    for x in (-66, 66):
        for z in (17, 38):
            whole = z < 20 or x > 0
            put((5, 230 if whole else 150, 18), (x, 0 if whole else 36, z), OAK, (rng.uniform(-1, 1), 0, 0), ends="sawn" if whole else "broken")
        for y in (-108, 0, 108):
            put((9, 9, 64), (x * 1.06, y, 23), DARK)
            a, b = place((x * 1.06, y, -8)), place((x * 1.06, y, 56))
            built.strap(p, a, b, 0.26, 9, 6, rng=rng)
    for z in (13, 35):
        put((126, 5, 20), (0, 114, z), OAK)
    for x in (-34, 34):
        pole(p, [place(q) for q in ((x, -60, -6), (x * 1.05, -190, -11), (x * 0.95, -282, -19))], [5.6, 5.0, 3.8], rng, OAK, 6, 2)
    put((170, 11, 11), (0, 20, -10), DARK)
    wagon_wheel(p, (84, 22, 46), 46, (0, 12, 90))
    wagon_wheel(p, (-128, 74, 9), 46, (90, 6, 20), missing=2)
    for x, y, s in ((-24, 70, 1.0), (22, 82, 0.9), (4, 40, 1.05)):
        sack(p, place((x, y, 4)), 22 * s, 30 * s, rng, (11, rng.uniform(-18, 18), rng.uniform(0, 360)))
    forest().corpse_into(p, (-30, -30, 62), rng, 74, seat=True)
    return p


def sack(p, at, radius, height, rng, rot=(0, 0, 0), tint=None):
    """Stands on its origin, slumped, and tied at its neck."""
    lump = growth.noise(rng, radius)
    rows = ((0, 0), (0.85, 0), (1.08, 0.14), (1.06, 0.4), (0.86, 0.68), (0.46, 0.86), (0.22, 0.95), (0.3, 1.06), (0.42, 1.18), (0, 1.08))
    verts, faces = shapes.lathe([(r * radius, z * height) for r, z in rows], 11)
    verts = [tuple(c * (1 + 0.13 * lump(v)) for c in v) for v in verts]
    growth.solid(p, (verts, faces), built.CANVAS, at, rot, tint or LINEN[rng.randrange(4)], lambda v: 0.55 + 0.45 * smooth(v[2] / height * 1.5), None, rng)


# Fires, water and ways

def campfire(pot=True):
    """A ring of stones, burning logs, and what is left of a meal on a spit. Flame and light come from the stage."""
    p, rng = Part("Campfire" if pot else "Firepit"), random.Random(72)
    for i in range(12):
        a, s = math.tau * (i + rng.uniform(-0.25, 0.25)) / 12, rng.uniform(12, 18)
        x, y = math.cos(a) * 50, math.sin(a) * 50
        # Black where the fire has licked them
        block(p, (s * 1.4, s * 1.7, s * 1.3), (x, y, s * 0.4), (rng.uniform(-12, 12), rng.uniform(-12, 12), math.degrees(a)), rng, ABBEY, 3, True, foot=False, shade=lambda q, s=s: 0.4 + 0.6 * smooth(q[0] / s + 0.6))
    ash = growth.noise(rng, 30)
    verts = [(0, 0, 9)] + [(math.cos(a) * r, math.sin(a) * r, z + 2 * ash((math.cos(a) * r, math.sin(a) * r, 0))) for r, z in ((24, 7), (46, 1)) for a in (math.tau * k / 14 for k in range(14))]
    faces = [(0, 1 + k, 1 + (k + 1) % 14) for k in range(14)] + [(1 + k, 15 + k, 15 + (k + 1) % 14, 1 + (k + 1) % 14) for k in range(14)]
    growth.put(p, verts, faces, built.STONE, None, [0.2] + [0.34] * 14 + [0.16] * 14, None, rng=rng)
    for i in range(6):
        a = math.tau * i / 6 + rng.uniform(-0.2, 0.2)
        c, s = math.cos(a), math.sin(a)
        timber(p, (c * 44, s * 44, 5), (-c * 4 - s * 5, -s * 4 + c * 5, 25 + 2 * (i % 2)), 10, rng, (1, 1, 1), material="scorched_wood", ends="broken")
    for i in range(7):
        a, r = rng.uniform(0, math.tau), rng.uniform(4, 24)
        p.add(shapes.rock(6, 5.4, 4.4, i, 0.25, 6, 4), "lamp", (math.cos(a) * r, math.sin(a) * r, 10), (0, 0, 0), (0, 0), tint=(0.9, 0.4, 0.14))
    if pot:
        for side in (-1, 1):
            for lean in (-1, 1):
                pole(p, [(lean * 22, side * 72, -3), (lean * 9, side * 72, 62), (-lean * 6, side * 72, 133)], [4.2, 3.8, 3], rng, OAK, 6, 1)
            wound(p, (0, side * 72, 119), 5.4, (0, 0, 1), rng, 3, 1.6, sides=6)
        built.bar(p, [(0, -90, 124), (0, 0, 122), (0, 90, 124)], 2.6, 6, 2, rng=rng)
        built.bar(p, [(0, -90, 124), (0, -94, 112), (0, -104, 112)], 2.0, 5, 1, rng=rng)
        # Nobody was cooking soup
        for y, r in ((-20, 13), (8, 15), (32, 12)):
            growth.lump(p, (0, y, 121), (r * 0.9, r * 1.15, r), rng, tint=(0.62, 0.42, 0.38))
        deadkit.arm(p, (4, 8, 118), (-12, 26, 122), (-17, 30, 98), 1)
        # A bowl, which was clean
        built.wood(p, shapes.lathe([(0, 0), (7, 0), (11, 7), (9.6, 7), (6, 2), (0, 2)], 10), (-52, 74, 0), (0, 0, 0), PALE, rng=rng)
    return p


def well():
    """A ring of hewn stones under a small roof, with a bucket that holds what was drawn up last."""
    p, rng = Part("Well"), random.Random(73)
    place = lambda u, v, o: (math.cos(u / 84) * (84 + o), math.sin(u / 84) * (84 + o), v)
    girth, rows, v = math.tau * 84, (20, 22, 21), -4.0
    for row, high in enumerate(rows):
        n = 12
        for i in range(n):
            a, b = girth * (i + 0.5 * (row % 2)) / n, girth * (i + 1 + 0.5 * (row % 2)) / n
            built.laid(p, place, a, b, v, v + high, rng, built.scaled(CASTLE, 0.66 + 0.14 * row) if rng.random() > 0.2 else built.times(CASTLE, (0.6, 0.72, 0.5)), rng.choice((0, 0, 2, -2)), built.sense(place), deep=14)
        v += high
    built.behind(p, place, 0, girth, 0, lambda u: v + 12, 16, 40)
    inner = [(math.cos(math.tau * i / 16) * 60, math.sin(math.tau * i / 16) * 60) for i in range(17)]
    for (a, b), (c, d) in zip(inner, inner[1:]):
        p.face([(a, b, 50), (a, b, 72), (c, d, 72), (c, d, 50)], [(0, 0), (0, 0.1), (0.1, 0.1), (0.1, 0)], built.STONE, [(0.1,) * 3, (0.36,) * 3, (0.36,) * 3, (0.1,) * 3])
    for i in range(11):
        a = math.tau * (i + rng.uniform(-0.05, 0.05)) / 11
        block(p, (32, 43, 15), (math.cos(a) * 75, math.sin(a) * 75, v + 6), (rng.uniform(-2, 2), rng.uniform(-3, 3), math.degrees(a) + rng.uniform(-3, 3)), rng, built.scaled(CASTLE, 1.06), 2, True, foot=False)
        if rng.random() < 0.35:
            built.cushion(p, lambda x, y, h, a=a: (math.cos(a) * (92 - x) - math.sin(a) * y, math.sin(a) * (92 - x) + math.cos(a) * y, v + 13 + h), 38, 26, rng, 3.4, 8)
    foot(p, rng, [(math.cos(a) * 101, math.sin(a) * 101) for a in (rng.uniform(0, math.tau) for _ in range(7))])
    p.add(shapes.cylinder(62, 2, 62, 20), "blood_water", (0, 0, 56))
    for side in (-1, 1):
        timber(p, (0, side * 84, -6), (0, side * 84, 214), 15, rng, OAK, steps=3)
        timber(p, (0, side * 84, 160), (0, side * 40, 214), 10, rng, OAK)
        timber(p, (-42, side * 84, 206), (42, side * 84, 206), 10, rng, DARK)
        built.strap(p, (0, side * 84, 0), (0, side * 84, 210), 0.8, 15, rng=rng)
        for s in (-1, 1):
            timber(p, (s * 76, side * 88, 196), (0, side * 88, 254), 9, rng, DARK)
    built.wood(p, shapes.lathe([(0, -98), (6.5, -98), (6.5, -24), (11, -23), (11, 23), (6.5, 24), (6.5, 98), (0, 98)], 10), (0, 0, 168), (90, 0, 0), OAK, rng=rng)
    wound(p, (0, 0, 168), 11, (0, 1, 0), rng, 7, 2.5, sides=9)
    built.bar(p, [(0, 96, 168), (0, 110, 168), (-6, 112, 150), (-11, 113, 138), (-11, 131, 138)], 2.4, 5, 1, rng=rng)
    for side in (-1, 1):
        for i in range(8):
            if (side, i) not in ((-1, 2), (1, 6)):
                y, d = -98 + i * 28, rng.uniform(-3, 3)
                for half in (0, 1):
                    # Two rows of shingles on either side, and two are gone
                    a = (side * (4 + 44 * half), y + d, 256 - 33 * half + 3 * (1 - half))
                    b = (side * (54 + 42 * half + rng.uniform(-4, 4)), y + d * 2, 219 - 31 * half + 3 * (1 - half))
                    timber(p, a, b, 27, rng, GREY, 0.16, steps=1, up=(side * 0.6, 0, 0.8))
    timber(p, (0, -112, 262), (0, 112, 262), 13, rng, DARK, 0.7, up=(0, 0, 1))
    rope(p, (0, 0, 158), (0, 0, 118), 0, 1.8, rng, steps=2)
    bucket(p, (0, 0, 88), rng)
    forest().severed_head(p, (0, 0, 112), rng, 0.9, 10)
    for y, reach in ((-30, 24), (18, 34)):
        deadkit.arm(p, (-58, y, 76), (-84, y + 2, 88), (-97, y + 4, 84 - reach), y > 0)
    return p


def bucket(p, at, rng, size=1.0):
    """Staves, two hoops and a handle."""
    rows, n = ((13.5, 0), (18.5, 27)), 10
    for i in range(n):
        a, b = math.tau * i / n + 0.03, math.tau * (i + 1) / n
        q = [(math.cos(t) * r * size + at[0], math.sin(t) * r * size + at[1], at[2] + z * size) for (r, z), ts in zip(rows, ((a, b), (b, a))) for t in ts]
        u, c = rng.uniform(0, 0.68), built.scaled(OAK, rng.uniform(0.8, 1.15))
        p.face(q, [(u, 0), (u + 0.03, 0), (u + 0.03, 0.1), (u, 0.1)], built.TIMBER, [built.scaled(c, 0.7)] * 2 + [c] * 2)
        p.face([(at[0] + (v[0] - at[0]) * 0.88, at[1] + (v[1] - at[1]) * 0.88, v[2]) for v in q][::-1], [(u, 0)] * 4, built.TIMBER, [built.scaled(c, 0.4)] * 4)
    for z, r in ((5, 14.8), (21, 17.7)):
        growth.hoop(p, (at[0], at[1], at[2] + z * size), (r - 0.4) * size, 1.4, 4, rng, built.IRON, METAL, 14)
    built.bar(p, [(at[0], at[1] - 18 * size, at[2] + 25 * size), (at[0], at[1] - 11 * size, at[2] + 38 * size), (at[0], at[1] + 11 * size, at[2] + 38 * size), (at[0], at[1] + 18 * size, at[2] + 25 * size)], 1.0, 4, 2, rng=rng)


def lamp(p, at, rng, size=1.0):
    """An iron lantern whose middle is at `at`: a stepped hat, four bars around the glass, and a ring. 180 triangles."""
    x, y, z = at
    s = size
    hat = shapes.lathe([(0, 21 * s), (3 * s, 20 * s), (5 * s, 15 * s), (13.5 * s, 10.5 * s), (14 * s, 8.4 * s), (0, 8.4 * s)][::-1], 8)
    built.iron(p, hat, (x, y, z), (0, 0, 22.5), rng=rng)
    block(p, (23 * s, 23 * s, 4 * s), (x, y, z - 14 * s), rng=rng, tint=METAL, chips=0, fine=False, material=built.IRON, wear=0.3, rim=1)
    for a in (-1, 1):
        for b in (-1, 1):
            block(p, (2.2 * s, 2.2 * s, 23 * s), (x + a * 8.8 * s, y + b * 8.8 * s, z - 2 * s), rng=rng, tint=METAL, chips=0, fine=False, material=built.IRON, wear=0.2, rim=0.5)
    p.add(shapes.box(13 * s, 13 * s, 20 * s, 0.1), "lamp", (x, y, z - 2 * s), (0, 0, 0), (0, 0))
    ring = [(x, y + math.cos(t) * 3.4 * s, z + (23.5 + math.sin(t) * 3.4) * s) for t in (math.tau * k / 7 for k in range(8))]
    built.iron(p, shapes.tube(ring, [0.9 * s] * 8, 4), sharp=None, rng=rng)


def lantern_post(seed=1):
    """A crooked trunk with a lamp. The lamp hangs 58 in front of the post (-X) at Z = 178."""
    p, rng = Part(f"LanternPost{seed}"), random.Random(seed + 750)
    pole(p, [(0, 0, -10), (5, 7, 62), (-2, -6, 128), (0, -2, 196), (5, 5, 238)], [10.4, 9, 7.8, 6.6, 3.4], rng, OAK, 8, 2)
    pole(p, [(-1, -6, 140), (3, -20, 160), (2, -24, 190)], [4.4, 3, 0.8], rng, DARK, 5, 2)
    timber(p, (10, 0, 222), (-70, 0, 222), 9, rng, OAK)
    timber(p, (0, -1, 150), (-44, 0, 217), 6.5, rng, DARK)
    wound(p, (0, 0, 220), 7.4, (1, 0.2, 0.9), rng, 3, 1.8)
    wound(p, (0, 1, 120), 8.8, (0, 0, 1), rng, 3, 1.8)
    for i in range(3):
        ring = [(-58 + (0 if i % 2 else math.cos(t) * 2), math.cos(t) * 2 if i % 2 else 0, 214 - i * 5 + math.sin(t) * 3.4) for t in (math.tau * k / 6 for k in range(7))]
        built.iron(p, shapes.tube(ring, [0.8] * 7, 4), sharp=None, rng=rng)
    lamp(p, (-58, 0, 179), rng, 1.05)
    foot(p, rng, [(math.cos(i * 1.1) * 17, math.sin(i * 1.1) * 17) for i in range(6)], (10, 15))
    built.cushion(p, lambda x, y, h: (x - 16, y, 3 + h), 30, 24, rng, 3)
    return p


def signpost():
    """Two boards with pointed ends on a crooked post. Nobody can read them any more, but the skull helps."""
    p, rng = Part("Signpost"), random.Random(76)
    pole(p, [(0, 0, -10), (3, 1, 60), (1, -1, 130), (0, 3, 212)], [11, 9.4, 8.6, 7.8], rng, OAK, 8, 2)
    for z, yaw, w, tilt in ((184, 10, 108, 4), (150, -14, 92, -5)):
        side = 1 if yaw > 0 else -1
        turn = built.turned((-12, 0, z), (tilt, 0, yaw))
        back, tip = -w * 0.28, w * 0.76
        for low, high in ((-14, 0.2), (1.2, 14)):
            # A board of two halves with a crack between them, and an arrowhead
            m = (low + high) / 2
            edge = [(back + rng.uniform(-4, 4), low), (tip - 19, low), (tip - (1 if low < 0 else 2), 0.1 if low < 0 else 1.3), (tip - 19, high), (back + rng.uniform(-4, 4), high)]
            if low < 0:
                edge = edge[:3] + edge[4:]
            else:
                edge = [edge[0], edge[2], edge[3], edge[4]]
            c, u = built.scaled(GREY, rng.uniform(0.9, 1.05)), rng.uniform(0, 0.6)
            for x, order, light in ((-3.4, side, 1.0), (3.4, -side, 0.6)):
                q = [turn((x, side * y, h)) for y, h in edge]
                n = growth.normal_of(q)
                q = q if (n[0] < 0) == (x < 0) else q[::-1]
                e = edge if (n[0] < 0) == (x < 0) else edge[::-1]
                p.face(q, [(u + (h + 14) / 300, y / 300) for y, h in e], built.TIMBER, [built.scaled(c, light)] * len(q))
            for (y0, h0), (y1, h1) in zip(edge, edge[1:] + edge[:1]):
                q = [turn((x, side * y, h)) for x, y, h in ((-3.4, y0, h0), (-3.4, y1, h1), (3.4, y1, h1), (3.4, y0, h0))]
                if built.dot(growth.normal_of(q), built.sub(built.mid(q), turn((0, side * (back + tip) / 2, m)))) < 0:
                    q = q[::-1]
                p.face(q, [(u, 0), (u + 0.1, 0), (u + 0.1, 0.02), (u, 0.02)], built.TIMBER, [built.scaled(c, 1.25)] * 4)
        for i in range(6):
            y, h = side * (back + 34 + i * w * 0.075), rng.uniform(9, 13)
            q = [turn((-3.9, y + a, b)) for a, b in ((-1.1, -h / 2), (-1.1, h / 2), (1.1, h / 2), (1.1, -h / 2))]
            p.face(q if growth.normal_of(q)[0] < 0 else q[::-1], [(0, 0)] * 4, built.TIMBER, [shown(0.14, 0.11, 0.1)] * 4)
        for h in (-8, 8):
            built.rivet(p, turn((-3.6, 0, h)), (-1, 0, 0), 2.4)
    wound(p, (1, 1, 167), 9, (0, 0, 1), rng, 4, 1.7)
    kit.skull(p, (0, 3, 208), 1.15, 12, 6)
    # A hand that was nailed up to point the way
    deadkit.arm(p, (-17, 40, 184), (-19, 43, 166), (-18, 41, 142), 1)
    built.rivet(p, (-22, 40, 182), (-1, 0, 0), 3)
    foot(p, rng, [(math.cos(i * 1.3) * 16, math.sin(i * 1.3) * 16) for i in range(5)])
    return p


@functools.lru_cache(maxsize=None)
def fence(seed, length=360, posts=4, lost=()):
    """Thick posts and split rails along Y, that somebody kept in order once. lost are rails that have come down, as (stretch, rail)."""
    p, rng = Part(f"FenceOld{seed}"), random.Random(seed * 11 + 2)
    built.rails(p, rng, length, posts, {i for i, _ in lost}, OAK, 122, (42, 84))
    for i, k in lost:
        y = -length / 2 + (i + 0.5) * length / (posts - 1)
        a = rng.uniform(-0.4, 0.4)
        timber(p, (-34 - 60 * a, y - 50, 8), (-34 + 60 * a, y + 50, 14), 14, rng, OAK, 0.5, up=(0, 0, 1), ends="broken")
        if not k:
            timber(p, (-10, y - length / (posts - 1) / 2 - 9, 84), (-10, y + length / (posts - 1) / 2 + 9, 82), 14, rng, OAK, 0.5, up=(1, 0, 0), steps=3)
    for i in range(posts):
        if rng.random() < 0.6:
            y = -length / 2 + i * length / (posts - 1)
            built.cushion(p, lambda x, b, h, y=y: (x - 9, y + b, 126 + h), 18, 18, rng, 2.5, 5, (3, 3))
    return p


def duckboard(seed, length=230, width=150):
    """Boards laid over the mud along Y, just above it, for the way through. About 800 triangles."""
    p, rng = Part(f"Duckboard{seed}"), random.Random(seed + 1390)
    for x in (-width * 0.34, width * 0.34):
        timber(p, (x, -length / 2 - 6, -3), (x + rng.uniform(-4, 4), length / 2 + 6, -3), 13, rng, DARK, steps=2)
    y = -length / 2
    while y < length / 2 - 8:
        w = rng.uniform(17, 25)
        m, skew = y + w / 2, rng.uniform(-3, 3)
        y += w + rng.uniform(0.6, 2.4)
        if rng.random() < 0.06:
            continue
        gone = rng.random() < 0.14
        a, b = -width / 2 - rng.uniform(-4, 8), width / 2 + rng.uniform(-4, 8)
        timber(p, (a, m - skew, 5 + rng.uniform(-1, 1)), (b * (0.3 if gone else 1), m + skew, 5 + rng.uniform(-1, 1)), w - 1, rng, rng.choice((GREY, GREY, OAK)), 0.26, steps=2, up=(0, 0, 1), ends="broken" if gone else "sawn")
        for x in (-width * 0.34, width * 0.34):
            if not (gone and x > 0):
                built.rivet(p, (x, m, 8.8), (0, 0, 1), 1.9)
    return p


@functools.lru_cache(maxsize=None)
def hewn_step(seed, width=430):
    """One of the steps of the pilgrims, along Y, flush with the ground in its middle. Each stone was cut by somebody else."""
    p, rng = Part(f"HewnStep{seed}"), random.Random(seed + 6240)
    y = -width / 2
    while y < width / 2 - 20:
        long = min(rng.uniform(64, 128), width / 2 - y)
        m = y + long / 2
        y += long
        if rng.random() > 0.94:
            continue
        deep = rng.uniform(44, 54)
        worn = lambda q, m=m: (q[0], q[1], q[2] - (3 * math.exp(-(q[1] / 90) ** 2) if q[2] > 2 else 0))
        block(p, (deep, long - 2.5, 34), (rng.uniform(-4, 4), m, -10 + rng.uniform(-2.5, 1.5)), (rng.uniform(-2, 2), rng.uniform(-3, 3), rng.uniform(-4, 4)), rng, ABBEY, 2, True, place=worn, foot=False)
        if rng.random() < 0.4:
            built.cushion(p, lambda x, b, h, m=m, d=deep: (d / 2 - x, m + b, 6.5 + h), long * 0.8, 16, rng, 3, 5)
    return p
