"""What is come across in the open land and seen from far over it: weeping willows, a chapel in the river, a ferry that waits, boats
that became graves, a beacon that still burns. Plain Python, no bpy. Props first, then the scenes that openwood.py places with them.

A scene takes an openwood.Scene. Puddles are still water on flat ground, ankle deep, where nothing grows.
"""

import math
import random

import growth
import kit
import kit_altar as holy
import kit_forest as forest
import kit_ground
import kit_river as river
import kit_ruins as ruins
import kit_siege as siege
import kit_wilds as wilds
import openwood
import rpg_mesh as shapes
from courtyard import window
from kit import Part
from openwood import FIRE, LAMP, MOON, SPORE

CRIMSON, BROOD = (1.0, 0.16, 0.1), (1.0, 0.3, 0.16)


# Props

def willow(seed, height=620):
    """A short, thick trunk, limbs that arch out of it, and curtains of hanging twigs almost to the ground."""
    p, rng = Part(f"Willow{seed}"), random.Random(seed * 37 + 11)
    wood, thick = (0.6, 0.52, 0.5), height * 0.058
    fork = height * 0.42
    lean = rng.choice((-1, 1)) * height * 0.05
    feet = [math.tau * (i + rng.uniform(-0.25, 0.25)) / 6 for i in range(6)]
    growth.bole(p, growth.path([(0, 0, -14), (4, lean * 0.5, fork * 0.5), (0, lean, fork)], 5), [thick, thick * 0.8, thick * 0.72, thick * 0.8], 14, 0.16, rng, tint=wood, flare=(height * 0.1, 0.8, feet), moss=0.5)
    for a in feet:
        growth.root(p, (math.cos(a) * thick * 0.8, math.sin(a) * thick * 0.8, 0), a, height * rng.uniform(0.12, 0.2), thick * 0.4, rng, wood, thick * 0.8, 7, 3, False)
    anchors = []
    for i in range(7):
        a = math.tau * (i + rng.uniform(-0.25, 0.25)) / 7
        out, top = height * rng.uniform(0.3, 0.42), height * rng.uniform(0.86, 1.0)
        line = growth.path([(0, lean, fork - 12), (math.cos(a) * out * 0.35, lean + math.sin(a) * out * 0.35, fork + (top - fork) * 0.7), (math.cos(a) * out * 0.75, lean + math.sin(a) * out * 0.75, top),
                            (math.cos(a) * out * 1.1, lean + math.sin(a) * out * 1.1, top - height * 0.1)], 4)
        growth.bole(p, line, [thick * 0.46, thick * 0.34, thick * 0.2, 2.5], 8, 0.12, rng, tint=wood)
        anchors += line[3:]
    # The dark heart of the crown, so that no sky shows through it
    growth.solid(p, shapes.ball(height * 0.3, height * 0.34, height * 0.13, 12, 7), "bark_leaves", (0, lean, height * 0.84), tint=(0.16, 0.22, 0.24), sharp=None, rng=rng)
    for ring, (count, reach, high, long, light) in enumerate(((11, 0.13, 1.03, 0.34, 1.0), (19, 0.27, 0.99, 0.5, 0.95), (27, 0.39, 0.91, 0.66, 0.85), (23, 0.33, 0.82, 0.62, 0.45))):
        for i in range(count):
            a = math.tau * (i + rng.uniform(-0.35, 0.35)) / count
            r, top = height * reach * rng.uniform(0.86, 1.14), height * high * rng.uniform(0.95, 1.04)
            drop = min(height * long * rng.uniform(0.75, 1.15), top - rng.uniform(26, 80))
            at = (math.cos(a) * r, lean + math.sin(a) * r, top)
            # First over the crown and out, then straight down in two lengths
            growth.bough(p, (at[0] * 0.55, lean + (at[1] - lean) * 0.55, top + height * 0.02), a, r * 0.75, height * 0.13, height * 0.06, light, rng, 2, 0.25, 0.1)
            for k in range(2):
                growth.bough(p, (at[0] + math.cos(a) * 10 * k, at[1] + math.sin(a) * 10 * k, top - drop * 0.46 * k), a, height * 0.045, height * rng.uniform(0.11, 0.15), drop * 0.56, light * (1.0 - 0.2 * k) * rng.uniform(0.85, 1.05), rng, 3, 0.05, 0.04)
    return p


def juniper(seed, height=85):
    """A low green bush of the same needles as the pines."""
    p, rng = Part(f"Juniper{seed}"), random.Random(seed * 53 + 9)
    growth.solid(p, shapes.ball(height * 0.52, height * 0.6, height * 0.3, 10, 6), "bark_leaves", (0, 0, height * 0.24), tint=(0.3, 0.34, 0.34), sharp=None, rng=rng)
    for ring, (count, lift, long, light) in enumerate(((8, 0.3, 0.95, 0.6), (7, 0.52, 0.78, 0.85), (5, 0.72, 0.52, 1.0))):
        for i in range(count):
            a = math.tau * (i + 0.5 * (ring % 2) + rng.uniform(-0.2, 0.2)) / count
            growth.bough(p, (math.cos(a) * 4, math.sin(a) * 4, height * lift), a, height * long * rng.uniform(0.85, 1.15), height * 0.5, height * lift * 0.7, light, rng, 3, 0.25, 0.3)
    return p


def causeway(seed):
    """A stretch of the drowned road over the river, along X."""
    return wilds.span(10 + seed, 400, 370, True, (-1, 1, 0)[seed % 3])


def nave():
    """A chapel that the river took. Its long side with three lit windows looks to -X, half of its roof is left, and the bell tower stands at
    +Y. It reaches down to the bed of the river. About 900 long and 900 high."""
    p, rng = Part("DrownedChapel"), random.Random(417)
    ragged = growth.noise(rng, 120)
    front = lambda y: 250 + 16 * ragged((0, y, 0)) if y > -60 else max(20.0, 250 + 0.5 * (y + 60) + 60 * ragged((0, y, 0)))
    arches = ((-250, 46, 90), (-20, 46, 90), (210, 46, 90))
    ruins._wall(p, rng, -430, 330, front, 64, arches, -190, -210)
    for y, half, spring in arches:
        ruins._arch(p, rng, y, half, spring, 70, 7, 26, -190)
        window(p, (-176, y, 2), 96, 150)
    back = lambda y: 330 - 0.35 * max(0.0, -y - 100) + 40 * ragged((90, y, 0))
    ruins._wall(p, rng, -430, 330, back, 64, ((-140, 60, 150),), 190, -210)
    ruins._arch(p, rng, -140, 60, 150, 70, 9, 28, 190)
    # The gable at the near end came down, and its stones are the bank now
    ruins._fallen(p, rng, ((-90, -470), (60, -520), (150, -450), (-230, -380)), 60)
    kit.gable_roof(p, (0, 190, 262), 250, 400, 250, 90)
    for i in range(4):
        y = 30 - i * 100
        for side in (-1, 1):
            if (i, side) not in ((2, -1), (3, 1)):
                growth.timber(p, (side * 205, y, 246), (side * 14, y + rng.uniform(-8, 8), 490 - 26 * i), 17, rng, (0.5, 0.44, 0.44))
    growth.timber(p, (0, 90, 498), (0, -300, 420), 18, rng, (0.5, 0.44, 0.44))
    # The tower, with a bell and a light under its steep cap
    for side, x in ((0, -120), (1, 120)):
        ruins._wall(p, rng, 340, 560, lambda y: 640, 56, ((450, 42, 510),), x, -210)
        ruins._arch(p, rng, 450, 42, 510, 60, 7, 24, x)
    for y in (352, 548):
        kit.wall(p, (-120, y), (120, y), 850, 48, -210)
    window(p, (-144, 450, 190), 74, 150)
    growth.turned(p, shapes.cone(190, 330, 4), "roof_tiles", (0, 450, 636), (0, 0, 45), (0.8, 0.8, 0.9))
    growth.turned(p, shapes.lathe([(0, 2), (40, -4), (46, -3), (48, 1), (40, 7), (34, 14), (31, 26), (28, 44), (24, 60), (18, 69), (0, 74)], 18), "rusted_iron", (-60, 450, 530), (9, 0, 0), (0.9, 0.75, 0.5))
    growth.timber(p, (0, 450, 940), (0, 450, 1060), 12, rng, (0.5, 0.44, 0.44))
    growth.timber(p, (0, 420, 1022), (0, 480, 1022), 11, rng, (0.5, 0.44, 0.44))
    return p


def ferry_guests():
    """Three who took their seats, and the lamp at the bow. For a boat along Y whose origin is the water."""
    p, rng = Part("FerryGuests"), random.Random(72)
    for y, yaw, cloth in ((-70, 86, 0), (30, 94, 1), (110, -90, 2)):
        forest.corpse_into(p, (4, y, 16), rng, yaw, seat=True, cloth=forest.RAGS[cloth % len(forest.RAGS)])
    river.pole(p, (0, 196, 30), (6, 214, 236), 6, rng=rng)
    forest.merge(p, kit.lantern(), (-6, 214, 228))
    river.pole(p, (-34, -190, -40), (-62, -226, 330), 5, rng=rng)
    return p


def boat_grave(seed):
    """A boat that was stood on its stern for a headstone, half in the earth, with its dead in it."""
    p, rng = Part(f"BoatGrave{seed}"), random.Random(seed + 90)
    river.join(p, river.boat(30 + seed, "afloat", 420, 130), (0, 0, 62), (90, 0, 0))
    river.turn(p, (0, 0, -90))  # Open towards the camera
    forest.corpse_into(p, (-34, 0, 20), rng, 0, seat=True, cloth=forest.RAGS[seed % len(forest.RAGS)])
    river.turn(p, (rng.uniform(-5, 5), rng.uniform(3, 8), 0))
    return p


def lit_pane():
    """A window with a light behind it, for the front of a hut. Origin at the ground below it."""
    p = Part("LitPane")
    window(p, (0, 0, 92), 62, 74)
    for dy in (-38, 38):
        growth.cut(p, (10, 9, 88), "wood_planks", (-8, dy, 128), tint=forest.OLD_WOOD)
    growth.cut(p, (12, 92, 9), "wood_planks", (-9, 0, 172), tint=forest.OLD_WOOD)
    return p


def hanged_crown():
    """A wheel on a mast as high as a tower, from which the last court of the old king hangs."""
    p = siege.gallows_mast(7, 860, 260)
    p.name = "HangedCrown"
    return p


def silk_bed():
    """A line of silk between two trees that stand 520 apart along Y, and somebody who sleeps in it."""
    p, rng = Part("SilkBed"), random.Random(505)
    for dx, dz in ((-10, 0), (8, 14), (0, -26)):
        river.rope(p, (dx, -270, 300 + dz), (dx, 270, 320 + dz), 84, 2.6, (0.9, 0.86, 0.92))
    river.cocoon(p, (-26, 104, 238), 205, rng, (90, 0, 0))
    for i in range(4):
        a, b = -230 + i * 120, -130 + i * 120
        river.hanging(p, "web", [(16, b, 262), (16, a, 262), (22, a + 20, 262 - rng.uniform(90, 170)), (22, b - 12, 262 - rng.uniform(70, 150))], rng, 4, 4, 10)
    return p


def beacon(height=620):
    """A watchtower of the old kings. One side has come down, and on top of the rest the fire basket still burns."""
    random.seed(1207)
    p, rng = Part("Beacon"), random.Random(1207)
    siege.round_wall(p, (0, 0), 170, height, 16, lambda a: 1.0 if 70 < a < 300 else 0.66 + 0.2 * math.sin(math.radians(a * 3)), -20)
    siege.slit(p, (-170, 20, height * 0.42), 0, 84)
    for y in (-34, 62):
        growth.cut(p, (40, 26, 130), "wall_trim", (-166, y, 62))
    growth.cut(p, (44, 130, 30), "wall_trim", (-166, 14, 142))
    p.add(shapes.box(14, 78, 128, 0.0), "iron", (-166, 14, 62), tint=(0.03, 0.02, 0.03))
    forest.merge(p, kit.brazier(), (-60, 0, height + 20))
    ruins._fallen(p, rng, ((60, 250), (190, 170), (230, -60)), 60)
    return p


def king_sword():
    """A sword as high as a house, left in the ground by nobody knows whom."""
    p, rng = Part("KingSword"), random.Random(66)
    blade = [(0, 46, -40), (0, 46, 420), (0, -46, 420), (0, -46, -40)]
    for side in (-1, 1):
        for a, b in (((0, 46), (side * 15, 0)), ((side * 15, 0), (0, -46))):
            quad = [(a[0], a[1], -40), (a[0] * 1.1, a[1] * 1.15, 470), (b[0] * 1.1, b[1] * 1.15, 470), (b[0], b[1], -40)]
            holy.facing(p, quad, [(q[1] / 240, q[2] / 240) for q in quad], "iron", (side, 0.1 * (a[1] + b[1]), 0), [(0.5, 0.54, 0.64) if a[1] > 0 else (0.34, 0.37, 0.46)] * 4)
    growth.cut(p, (44, 250, 36), "rusted_iron", (0, 0, 486), (rng.uniform(-2, 2), 0, 0), (0.8, 0.66, 0.4))
    for y in (-132, 132):
        growth.turned(p, shapes.ball(28, 24, 28, 10, 7), "rusted_iron", (0, y, 486), tint=(0.8, 0.66, 0.4), smooth=True)
    growth.round_wood(p, [(0, 0, 500), (0, 0, 585), (0, 0, 650)], [17, 15, 17], 9, rng, (0.5, 0.36, 0.34))
    growth.turned(p, shapes.ball(32, 32, 32, 12, 8), "rusted_iron", (0, 0, 668), tint=(0.8, 0.66, 0.4), smooth=True)
    return river.turn(p, (7, -5, 0))


def fallen_saint():
    """One of the statues of the forecourt, off its foot and broken over the stones. Lies along Y."""
    p, rng = Part("FallenSaint"), random.Random(315)
    river.join(p, wilds.saint(2, 430), (40, 190, 52), (86, 0, 14))
    growth.ashlar(p, (128, 128, 70), (20, -150, 30), (4, 0, 12), rng, tint=ruins.STONE, chips=4)
    growth.ashlar(p, (96, 96, 34), (16, -146, 80), (7, 5, 20), rng, tint=ruins.STONE, chips=5)
    ruins._fallen(p, rng, ((-90, 60), (110, -40)), 50)
    return p


def flower_bed(seed, length=300, width=130):
    """A bed with a kerb of cut stone, along Y. Nobody has weeded it for a hundred years."""
    p, rng = Part(f"FlowerBed{seed}"), random.Random(seed * 41 + 5)
    growth.cut(p, (width, length, 26), "cliff_rock", (0, 0, 8), tint=(0.34, 0.3, 0.3))
    for side in (-1, 1):
        for i in range(5):
            if rng.random() < 0.86:
                growth.ashlar(p, (24, length / 5 - 3, 42), (side * width / 2, -length / 2 + length * (i + 0.5) / 5, 14), (rng.uniform(-4, 4), rng.uniform(-3, 3), rng.uniform(-3, 3)), rng, tint=ruins.STONE, chips=2)
        for i in range(2):
            growth.ashlar(p, (width / 2 - 8, 24, 42), (-width / 4 + i * width / 2, side * length / 2, 14), (0, rng.uniform(-3, 3), rng.uniform(-3, 3)), rng, tint=ruins.STONE, chips=2)
    for i in range(20):
        name = rng.choice(("aster3", "aster3", "fern1", "murk_tall1", "murk_mid1"))
        forest.merge(p, kit_ground.plant(name), (rng.uniform(-0.38, 0.38) * width, rng.uniform(-0.44, 0.44) * length, 20), rng.uniform(-24, 24))
    return p


# What scenes share

def puddle(c, dx, dy, radius, reeds=True):
    """Still water, and what stands around it. The camera's side stays open."""
    pools = c.s.__dict__.setdefault("puddles", [])
    part = c.s.part(f"Still{len(pools)}")
    holy.pool(part, (c.x + dx, c.y + dy), radius, c.rng, 1.6, "blood_water", 0.09, 30)
    pools.append((c.x + dx, c.y + dy, radius * 0.97))
    stones, thicket = [river.bank_stone(1), river.bank_stone(2, 45)], [river.reeds(1, 140, 130), river.reeds(2, 110, 95), river.reeds(3, 90, 60)]
    for i in range(round(radius / 13)):
        a = math.tau * (i + c.rng.uniform(-0.4, 0.4)) / round(radius / 13)
        r = radius * c.rng.uniform(0.96, 1.05)
        x, y = dx + math.cos(a) * r, dy + math.sin(a) * r
        if c.rng.random() < 0.34:
            c.put(c.rng.choice(stones), x, y, c.rng.uniform(0, 360), c.rng.uniform(0.6, 1.0), z=-8)
        elif reeds and math.cos(a) > -0.35 and c.rng.random() < 0.75:
            c.put(c.rng.choice(thicket), x, y, c.rng.uniform(-18, 18), c.rng.uniform(0.7, 1.05), z=-8)


def wisps(c, *spots):
    for dx, dy in spots:
        c.put(river.wisp(), dx, dy, 0, 1.25, z=c.rng.uniform(60, 130))


# Scenes of the wet land

def willow_pool(c):
    """Willows over still water. Nothing happened here."""
    puddle(c, -40, 0, 330)
    for dx, dy, kind, size in ((300, -250, 1, 0.95), (350, 230, 2, 1.1), (60, 470, 1, 0.75)):
        c.put(willow(kind, 620 if kind == 1 else 520), dx, dy, c.rng.uniform(-30, 30), size, 38)
        c.planter.taken.append((c.x + dx, c.y + dy, 210))
    wisps(c, (-60, -80), (40, 120), (-140, 60))
    c.put(forest.mushrooms(2, 30), 190, 20, 0, 1.5)
    c.put(forest.mushrooms(1), 150, -60, 40, 1.4)
    c.light(40, 0, 110, SPORE, 40, 1000)
    c.light(-120, 0, 440, MOON, 26, 1050)
    c.s.effect("mist", (c.x, c.y, 40), 520, (0.2, 0.5, 0.44))


def waiting_ferry(c):
    """A ferry on a pond that leads nowhere. Its guests are still waiting to be taken over."""
    puddle(c, 0, 0, 390)
    c.put(river.boat(8, "afloat", 430, 150), 40, 20, 16, z=-4)
    c.put(ferry_guests(), 40, 20, 16, z=-4)
    c.s.block(c.x - 50, c.x + 130, c.y - 170, c.y + 210)
    for dx, dy, yaw in ((-250, -60, 84), (-420, -80, 88)):
        c.put(river.duckboard(1), dx, dy, yaw)
    c.put(river.mooring(1, 110), -140, -110, 30, block=20)
    c.lamp(-480, 110, 20, 2)
    c.light(-30, 210, 210, LAMP, 26, 950, 0.12)
    c.light(-60, -60, 420, MOON, 20, 1000)
    wisps(c, (230, -160),)


def between_trees(c):
    """Silk between two trees, and somebody in it."""
    for dy, kind in ((-290, 1), (290, 2)):
        c.put(river.silk_tree(kind, 600 if kind == 1 else 520), 40, dy, 0, 1.0, 30)
        c.planter.taken.append((c.x + 40, c.y + dy, 170))
    c.put(silk_bed(), 20, 0)
    for i, (dx, dy, size) in enumerate(((150, -60, 0.8), (110, 120, 0.55), (-110, -230, 0.45))):
        c.put(river.eggs(i, 5, 40), dx, dy, c.rng.uniform(-25, 25), size, 40 * size + 10)
    c.put(forest.corpse(1), -170, 130, 200)
    c.light(-90, 0, 200, BROOD, 20, 850, 0.12)
    c.light(-60, -40, 440, MOON, 24, 1050)
    c.s.effect("mist", (c.x, c.y, 60), 480, (0.5, 0.36, 0.42))


def lit_window(c):
    """A hut on its own small island, with one lit window."""
    puddle(c, 60, 0, 420)
    c.put(river.hut(9, (3, -2), length=310, span=250), 130, 30, 0, 1.0, (150, 175), z=-24)
    c.put(lit_pane(), -4, -52, z=-10)
    for i, (dx, dy) in enumerate(((-90, 60), (-280, 40), (-460, -10))):
        c.put(river.duckboard(1 + i % 3), dx, dy, 84 + 5 * i)
    c.put(river.boat(1), 20, -270, 62, z=-4)
    c.s.block(c.x - 130, c.x + 170, c.y - 330, c.y - 210)
    c.put(river.drying_rack(2), 250, 330, -20, 0.9, (30, 90))
    c.light(-90, -50, 120, LAMP, 34, 1000, 0.16)
    c.light(-130, -160, 400, MOON, 20, 1000)
    wisps(c, (-60, -250), (210, -240))


def boat_graves(c):
    """The fishers bury their own in what fed them."""
    for i, (dx, dy, size) in enumerate(((190, -250, 0.95), (230, 20, 1.1), (160, 270, 0.9), (-30, -140, 0.75), (-20, 150, 0.8))):
        c.put(boat_grave(1 + i % 3), dx, dy, c.rng.uniform(-14, 14), size, 40)
        if i % 2 == 0:
            c.put(kit.candles(1 + i % 3), dx - 95, dy + 10, i * 50, 1.2)
    c.put(forest.mushrooms(1), 90, -20, 0, 1.2)
    c.light(60, 30, 100, LAMP, 20, 850, 0.14)
    c.light(-80, 0, 430, MOON, 24, 1050)
    wisps(c, (120, -130),)


def brood_cart(c):
    """Somebody tried to carry the eggs away."""
    c.put(forest.cart(), 80, 0, c.rng.uniform(-30, 10), 1.0, (90, 140))
    for i, (dx, dy, size) in enumerate(((60, 30, 0.7), (-60, 150, 0.9), (-90, -120, 0.6), (210, -150, 1.1), (180, 190, 0.8))):
        c.put(river.eggs(i, 5, 40), dx, dy, c.rng.uniform(-25, 25), size, 0 if i == 0 else 42 * size, z=70 if i == 0 else 0)
    c.put(forest.corpse(2), -190, -10, 80)
    c.put(forest.corpse(0), 20, -270, 170)
    c.put(river.web_wall(3, 300, 230), 270, 20, 6, 1.0, (30, 150))
    c.light(-90, 40, 130, BROOD, 24, 900, 0.16)
    c.light(-60, 0, 420, MOON, 20, 1000)


# What is seen from far

def drowned_chapel(c):
    """Stands in the river itself, beside the drowned road."""
    c.put(nave(), 0, 0, -6)
    for dy in (-250, -20, 210):
        c.light(-270, dy, 60, LAMP, 20, 760, 0.08)
    c.light(-250, 440, 560, LAMP, 46, 1500, 0.1)
    c.light(-320, 0, 330, MOON, 30, 1300)
    c.s.effect("mist", (c.x - 200, c.y, -10), 700, (0.5, 0.3, 0.36))


def lantern_willow(c):
    """The oldest willow. Whoever goes into the wet land hangs a light into it."""
    puddle(c, -60, 60, 430)
    c.put(willow(3, 980), 210, 0, 20, 1.0, 66)
    for dx, dy, z in ((-90, -330, 330), (-190, -120, 260), (-200, 130, 360), (-80, 340, 290), (-130, 20, 470), (20, -210, 520), (0, 250, 540)):
        c.put(kit.lantern(), dx + 30, dy, c.rng.uniform(-30, 30), 1.2, z=z)
    for i, (dx, dy) in enumerate(((60, -130), (40, 90), (120, 190), (150, -230))):
        c.put(kit.candles(1 + i % 3), dx, dy, i * 40, 1.4)
    c.light(-210, -130, 300, LAMP, 46, 1500, 0.08)
    c.light(-210, 200, 380, LAMP, 46, 1500, 0.08)
    c.light(60, 0, 90, SPORE, 34, 1000)
    wisps(c, (-120, -40), (-30, 210), (-240, 180))


def great_mother(c):
    """The mother of all the glowing ones, as high as a house."""
    c.put(forest.great_mushroom(1), 120, 0, 0, 3.3, 90)
    for dx, dy, size in ((260, -400, 1.9), (330, 330, 1.5), (-60, 430, 1.1), (-20, -330, 1.0), (430, -60, 2.2)):
        c.put(forest.great_mushroom(1 + int(size * 10) % 2), dx, dy, c.rng.uniform(-30, 30), size, 30 * size)
    for i, (dx, dy, _) in enumerate(c.around(14, 330)):
        c.put(forest.mushrooms(1 + i % 2, 22 + 8 * (i % 2)), dx + 60, dy, i * 70, c.rng.uniform(1.2, 2.0))
    c.light(-150, 0, 330, SPORE, 150, 2000)
    c.light(160, -300, 130, SPORE, 50, 1100)
    c.light(180, 320, 130, SPORE, 50, 1100)
    c.s.effect("mist", (c.x, c.y, 60), 760, (0.16, 0.5, 0.42))


def burning_beacon(c):
    """A tower whose fire somebody still feeds."""
    c.put(beacon(), 60, 0, 0, 1.0, 190)
    c.s.effect("flame", (c.x - 4, c.y, 728), 260, (1.0, 0.5, 0.12))
    c.light(-90, 0, 830, FIRE, 130, 2200, 0.2)
    c.light(-190, 20, 160, LAMP, 22, 900, 0.14)
    for dx, dy in ((-170, -150), (-160, 190)):
        c.put(kit.barrel() if dy > 0 else kit.crate(), dx, dy, dy, 0.95, 36)
    c.put(forest.corpse(0), -260, -40, 120)


def sword_of_the_king(c):
    """Nobody has ever drawn it. Some have knelt."""
    c.put(king_sword(), 60, 0, 0, 1.25, 60)
    for i, (dx, dy) in enumerate(((-170, -190), (-210, 40), (-120, 230))):
        c.put(holy.mourner(1 + i, 210), dx + 110, dy * 1.5, (20, 0, -20)[i], 1.0, 50)
    for i, (dx, dy, _) in enumerate(c.around(9, 170)):
        c.put(kit.candles(1 + i % 3), dx, dy, i * 47, 1.3)
    c.light(-60, 0, 110, LAMP, 34, 1100, 0.12)
    c.light(-110, 0, 620, (0.6, 0.76, 1.0), 60, 1600)


def crown_of_the_hanged(c):
    """The mast of the wheel, with a red light under it. The crows have not finished."""
    c.put(hanged_crown(), 60, 0, 0, 1.0, 60)
    for dx, dy, kind in ((60, -430, 1), (110, 410, 2)):
        c.put(forest.body_heap(kind), dx, dy, 30, 1.1, 70)
    for i, (dx, dy, _) in enumerate(c.around(8, 300)):
        if dx < 210:
            c.put(kit.spike(1 + i % 3), dx, dy, c.rng.uniform(-30, 30), 0.9, 14)
    c.light(-200, 0, 330, CRIMSON, 90, 1800, 0.1)
    c.light(-120, 0, 900, MOON, 70, 1700)
    c.s.effect("mist", (c.x, c.y, 70), 620, (0.5, 0.24, 0.26))


# Scenes between the walls of the castle. Each fits into a circle of 250, so that there is a way around it.

def dry_well(c):
    """No water has been in it for years. Something else shines down there."""
    c.put(forest.well(), 20, 0, 0, 1.0, 84)
    for i, (dx, dy) in enumerate(((-110, -70), (-90, 90), (60, 150))):
        c.put(kit.candles(1 + i % 3), dx, dy, i * 50, 1.2)
    c.put(forest.corpse(1), -170, 20, 90)
    c.light(-10, 0, 130, SPORE, 40, 950, 0.06)


def broken_saint(c):
    c.put(fallen_saint(), 0, 0, c.rng.uniform(-14, 14), 0.95, (80, 210))
    c.put(kit.candles(2), -130, 110, 20, 1.3)
    c.put(kit.candles(3), -120, -60, 70, 1.2)
    c.light(-150, 60, 80, LAMP, 20, 850, 0.14)


def wild_garden(c):
    """A garden of the castle that has gone wild. It is the only thing here that lives."""
    for dx, dy, kind in ((-90, -110, 1), (120, -80, 2), (20, 170, 3)):
        yaw = 0 if kind != 3 else 90
        c.put(flower_bed(kind), dx, dy, yaw, 0.9, (62, 138) if yaw == 0 else (138, 62))
    c.put(juniper(2, 105), 120, -150, 0, 1.2, z=18)
    c.put(juniper(1), 70, 180, 0, 1.1, z=18)
    c.put(ruins.broken_pillar(3, 210), 190, 110, 10, 0.8, 46)
    c.put(forest.mushrooms(2, 30), -20, 20, 0, 1.3)
    c.light(-30, 30, 120, SPORE, 24, 850)
    c.light(-60, 0, 420, MOON, 24, 1000)


def kneeling_stones(c):
    """Women of stone kneel around a fire that is not theirs."""
    c.put(kit.brazier(), 0, 0, 20, 1.15, 44)
    c.s.effect("flame", (c.x - 4, c.y, 88), 160, (1.0, 0.5, 0.12))
    for i, a in enumerate((-100, -50, 0, 50, 100)):
        r = math.radians(a)
        c.put(holy.mourner(4 + i % 3, 250), math.cos(r) * 200, math.sin(r) * 200, a * 0.5, 0.58, 34)
    c.light(-50, 0, 200, FIRE, 32, 1100, 0.22)


def cart_market(c):
    """What was to be sold on the last morning."""
    c.put(wilds.stall(5), 110, -90, -6, 1.0, (90, 140))
    c.put(forest.cart(), 60, 190, 74, 0.9, (130, 70))
    for dx, dy, prop in ((-90, -160, kit.barrel()), (-60, -40, kit.crate()), (-130, -100, kit.crate())):
        c.put(prop, dx, dy, dy % 90, 0.95, 36)
    c.put(forest.corpse(3), -140, 80, 30)
    c.light(-40, -70, 170, LAMP, 24, 950, 0.14)


def pillars(c):
    for i, (dx, dy, high) in enumerate(((140, -190, 330), (160, 10, 250), (130, 200, 370))):
        c.put(ruins.broken_pillar(4 + i, high), dx, dy, 10 * i, 1.0, 58)
    c.put(kit.candles(1), 40, -60, 0, 1.3)
    c.put(forest.corpse(0), -60, 60, 200)
    c.light(-30, 0, 130, LAMP, 20, 900, 0.1)
    c.light(-80, 0, 420, MOON, 22, 1000)


CASTLE = (wild_garden, kneeling_stones, broken_saint, dry_well, cart_market, pillars)


# Scenes of the siege

def sunlit_banners(c):
    """The banners of the army that came, in the last sun. Whoever planted them lies under them."""
    openwood.evening_sun(c, falls=(60, -30, 0), cone=19.0)
    for i, (dx, dy, high) in enumerate(((240, -260, 460), (290, -60, 520), (250, 170, 480), (40, 330, 420), (60, -400, 420))):
        c.put(siege.banner_pole(1 + i % 3, siege.CAME, high), dx, dy, c.rng.uniform(-9, 9), 1.0, 16)
    c.put(forest.body_heap(1), 160, 40, 20, 1.1, 76)
    for dx, dy, seed in ((-120, -150, 1), (-190, 120, 2), (20, 190, 3)):
        c.put(siege.litter(seed), dx, dy, c.rng.uniform(0, 360))
    for dx, dy, kind in ((-60, -260, 0), (-240, 20, 1)):
        c.put(forest.corpse(kind), dx, dy, c.rng.uniform(0, 360))
    c.planter.taken += [(c.x + 2700 * t, c.y - 1520 * t, 260) for t in (0.1, 0.2, 0.3, 0.4, 0.5)]
    c.light(-80, 0, 130, openwood.SUN, 18, 900)


sunlit_banners.sun = True


def lost_tower(c):
    """The second siege tower. It burnt before it reached the ditch, and it has not stopped."""
    c.put(siege.siege_tower(), 90, 0, -8, 1.1, 205)
    for x, y, z, size in siege.TOWER["flames"]:
        c.s.effect("flame", (c.x + 90 + x * 1.1, c.y + y * 1.1, z * 1.1), size * 1.1, (1.0, 0.5, 0.12))
    c.s.effect("smoke", (c.x + 130, c.y + 20, 720), 420, (0.34, 0.28, 0.28))
    c.light(-170, 0, 560, FIRE, 130, 2200, 0.25)
    c.light(-210, 0, 130, FIRE, 26, 950, 0.25)
    for dx, dy, yaw in ((-150, -290, 30), (40, 360, 200)):
        c.put(siege.mantlet(1 + (dy > 0)), dx, dy, yaw, 1.0, (70, 100))
    for dx, dy, kind in ((-260, -90, 2), (-200, 190, 0), (-330, 60, 3)):
        c.put(forest.corpse(kind), dx, dy, c.rng.uniform(0, 360))


def long_grave(c):
    """A grave for a hundred, that was never closed. Every night somebody puts a light at its edge. The pit is in the ground of the stage."""
    for i in range(13):
        dx, dy = c.rng.uniform(-170, 170), c.rng.uniform(-290, 290)
        c.put(forest.body_heap(1 + i % 2) if i % 4 == 0 else forest.corpse(i % 4), dx, dy, c.rng.uniform(0, 360), z=-104 + (0 if i % 4 == 0 else 8 * (i % 3)))
    for i in range(18):
        a = math.tau * (i + c.rng.uniform(-0.2, 0.2)) / 18
        dx, dy = max(-340, min(340, math.cos(a) * 430)), max(-440, min(440, math.sin(a) * 560))
        if i % 3 != 2:
            c.put(kit.candles(1 + i % 3), dx, dy, i * 40, 1.35)
        else:
            c.put(forest.cairn(1 + i % 2), dx * 1.06, dy * 1.04, c.rng.uniform(-14, 14), 0.9, 34)
    c.put(forest.cart(), 120, 640, 70, 1.0, (140, 80))
    c.light(-330, -240, 110, LAMP, 32, 1050, 0.12)
    c.light(-330, 260, 110, LAMP, 32, 1050, 0.12)
    c.light(40, 0, -20, CRIMSON, 24, 800)
    c.planter.taken.append((c.x, c.y, 640))


def broken_engine(c):
    c.put(siege.catapult(3, "broken"), 90, 0, c.rng.uniform(150, 210), 1.0, (150, 110))
    c.put(siege.shot_pile(), -40, 260, 10, 1.0, 74)
    c.put(siege.shot(2), -60, -230, 30, 1.0, 46)
    c.put(siege.torch(), -130, 130, 0, 1.0, 18)
    c.s.effect("flame", (c.x - 134, c.y + 130, 146), 92, (1.0, 0.5, 0.12))
    c.light(-180, 130, 205, FIRE, 24, 950, 0.25)
    for dx, dy, kind in ((-160, -60, 1), (40, -190, 3)):
        c.put(forest.corpse(kind), dx, dy, c.rng.uniform(0, 360))


def shield_wall(c):
    """They stood here until the last one."""
    for i, dy in enumerate((-330, -110, 110, 330)):
        c.put(siege.mantlet(1 + i % 2), 160 + 30 * (i % 2), dy, c.rng.uniform(-9, 9), 1.0, (50, 105))
        c.put(siege.arrows(1 + i % 3), 250, dy + 40, c.rng.uniform(-20, 20))
        c.put(forest.corpse(i % 4), 10 + 40 * (i % 2), dy, c.rng.uniform(0, 360))
    c.put(siege.banner_pole(2, siege.CAME, 440), 90, 0, 4, 1.0, 16)
    c.put(siege.litter(2), -120, 60, 40)
    c.lamp(-60, -200, 20, 1)
    c.light(-60, 0, 430, MOON, 24, 1050)


def soldiers_graves(c):
    """Those who were buried by friends: a sword for a cross, and a light."""
    sword = Part("GraveSword")
    siege.sword(sword, (0, 0, 34), (0, 0, 0), 118)
    for i, (dx, dy) in enumerate(((180, -240), (200, -60), (190, 120), (180, 300), (20, -150), (30, 40), (20, 220))):
        c.put(forest.cairn(1 + i % 2) if i % 3 == 0 else sword, dx, dy, c.rng.uniform(-12, 12), 1.0, 34 if i % 3 == 0 else 0)
        if i % 2:
            c.put(kit.candles(1 + i % 3), dx - 60, dy, i * 50, 1.2)
    c.put(forest.bare_tree(3, 560), 330, 60, 40, 1.0, 26)
    c.light(40, 30, 90, LAMP, 22, 950, 0.14)
    c.light(-60, 0, 430, MOON, 24, 1050)


def supply_wagon(c):
    c.put(siege.wagon(2, "covered"), 120, -20, c.rng.uniform(-20, 20), 1.0, (90, 150))
    c.put(forest.campfire(False), -120, 40, 0, 1.0, 44)
    c.s.effect("flame", (c.x - 124, c.y + 40, 14), 100, (1.0, 0.5, 0.12))
    for dx, dy, prop in ((20, 200, kit.barrel()), (90, 250, kit.crate()), (-10, 270, kit.barrel())):
        c.put(prop, dx, dy, dy % 90, 0.95, 36)
    c.put(siege.litter(3), -200, -130, 60)
    c.put(forest.corpse(0), -80, -170, 130)
    c.light(-160, 40, 100, FIRE, 26, 950, 0.25)


SIEGE = (shield_wall, broken_engine, sunlit_banners, soldiers_graves, supply_wagon, openwood.last_camp, openwood.silent_saint)
WET = (willow_pool, openwood.evening_gate, waiting_ferry, between_trees, lit_window, boat_graves, openwood.mushroom_ring, brood_cart, willow_pool, openwood.silent_saint)
