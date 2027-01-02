"""The high moor above the Blackwood. Plain Python, no bpy.

+X is up the screen, +Y is right. People were sunk here, and they live on below: whatever stands on the moor is what sticks out of their
village. Chimneys smoke in the peat, windows shine up through black water, a table goes down with its guests, boots stand neatly at the
shore, and in the lake is the tree that was planted for them, upside down. Those who cut the peat hung up to dry whatever they found.
Hidden: the door of the village beside the fall, and in the western corner the one who dug himself out again.
"""

import math
import random

import kit
import kit_clearing as props
import kit_forest as forest
import kit_heath
import kit_moor as moor
import kit_river as river
import kit_siege as siege
import kit_wilds as wilds
import kit_wonders as wonders
import openwood
from courtyard import Stage
from openwood import LAMP, MOON, smooth

NAME = "wildsmoor"
CAMERA = dict(wilds.CAMERA)
MATERIALS = {"steps": ["BoulderOld"]}
ENCOUNTER = {}
CLEARINGS = wilds.PLACES[NAME]["floors"]
# Pools that run into each other. The first is the lake that the brook runs through
POOLS = [[(15000, 6200, 1150), (14850, 5150, 700), (15100, 7350, 650)], [(14250, 9900, 420), (14520, 10260, 260)], [(16900, 10950, 470), (17230, 11320, 300)],
         [(13900, 14000, 420)], [(2450, 2500, 330)], [(7300, 11650, 400)], [(11900, 1500, 340)]]


def __getattr__(name):
    """FLOORS are the clearings and the open land around them, made when asked for."""
    if name == "FLOORS":
        return CLEARINGS + openwood.floors(NAME)
    raise AttributeError(name)


FIELD = wilds.Field(NAME, pools=[("round", *p) for group in POOLS for p in group])
edge, ground = FIELD.edge, FIELD.ground

LOOK = {**openwood.CALM, "MoonColor": [1.0, 0.7, 0.42], "CanopyOpen": 0.17, "CanopySize": 1000.0, "Moon": 29.0, "Motes": 1.4, "MoteColor": [0.7, 0.9, 1.0], "Lamps": 1.9, "Wind": [34.0, 20.0, 0.0],
        "Life": [{"Kind": "Mist", "Count": 24}, {"Kind": "Leaves", "Count": 4}]}


def peat(x, y):
    """Below 0 where the black earth lies open: along the water, where it was cut, and in long tongues."""
    fine = 0.3 * openwood._wave(x, y, 520, 0.4) + 0.14 * openwood._wave(x, y, 210, 1.9)
    cut = math.hypot((x - 5750) / 700, (y - 10000) / 1000) - 1
    return min((FIELD.pool(x, y) - 210) / 420, 0.9 * cut, 0.5 - openwood._wave(x * 0.7, y, 1500, 0.5)) + fine


def tone(x, y, second):
    return (0.5, 0.49, 0.53) if second else (0.9, 0.97, 0.9)


def heath(x, y):
    """Pale grass in wide drifts that all run with the wind. Between them the ground lies open and dark."""
    drift = openwood._wave(x * 1.5, y * 0.8, 1500, 0.35) + 0.35 * openwood._wave(x, y, 420, 1.2)
    return (0.1 + 0.62 * smooth(-0.05, 0.6, drift)) * (1.0 if peat(x, y) > 0.05 else 0.2)


def paint(x, y):
    """Russet and green turf, black peat where it lies open, and water that stands in every hollow and mirrors what shines."""
    X, Y = x + openwood.AT[NAME][0], y + openwood.AT[NAME][1]
    black, shore = smooth(0.14, -0.14, peat(x, y)), FIELD.pool(x, y)
    red = smooth(-0.1, 0.55, openwood._wave(X, Y, 1300, 0.7) + 0.35 * openwood._wave(X, Y, 420, 2.0)) * (1 - 0.8 * black)
    green = smooth(-0.15, 0.5, openwood._wave(X, Y, 1500, 2.4)) * (1 - red) * (1 - 0.7 * black)
    hollow = smooth(0.61, 0.7, openwood._rough(X, Y + 900, 520))
    light = (0.94 + 0.1 * openwood._wave(X, Y, 800) - 0.2 * black) * (1 - 0.4 * smooth(-60, 420, FIELD.walk(x, y)))
    return 0.9 * red, 0.85 * green + 0.3 * (shore < 330), light, max(0.95 * smooth(150, -40, shore), 0.92 * hollow)


def oak_pool(c, x, y, light):
    """A trunk that the peat gave back, over water that mirrors a lantern."""
    moor.puddle(c.s, x - 70, y, c.rng.uniform(190, 260), c.rng)
    c.put(moor.bog_oak(1 + c.rng.randint(0, 2)), x, y, c.rng.uniform(-22, 22), c.rng.uniform(1.0, 1.3), (44, 210))
    c.put(moor.split_post(1 + c.rng.randint(0, 2)), x - 130, y + c.rng.choice((-1, 1)) * 170, 0, 0.7, 22)
    c.put(moor.lamp(False), x - 130, y - 40, 0, 1.5)
    if light:
        c.light(x - 150, y - 40, 120, LAMP, 34, 1150, 0.1)


def hearth(c, x, y, light):
    """One more house below."""
    c.put(moor.chimney(1 + c.rng.randint(0, 2)), x, y, c.rng.uniform(-20, 20), c.rng.uniform(1.1, 1.4), 54)
    c.put(props.boulders(1 + c.rng.randint(0, 2)), x + 60, y + c.rng.choice((-1, 1)) * 190, c.rng.uniform(0, 360), 1.2, 60)
    c.put(moor.boots(0), x - 120, y - 50, c.rng.uniform(-20, 20), 1.5)
    c.smoke(x, y, 210)
    if light:
        c.light(x - 90, y, 220, moor.GLIMMER, 36, 1150, 0.18)


def sunk_saint(c, x, y, light):
    moor.puddle(c.s, x - 40, y, 170, c.rng)
    c.put(wilds.saint(1 + c.rng.randint(0, 1), 430), x, y, c.rng.uniform(-9, 9), 1.0, 56, z=-c.rng.uniform(110, 220))
    c.put(kit.candles(3), x - 130, y + 50, 20, 1.6)
    c.put(kit.candles(2), x - 110, y - 70, 50, 1.5)
    if light:
        c.light(x - 150, y, 90, LAMP, 32, 1100, 0.14)


def old_stones(c, x, y, light):
    for dx, dy, kind, size in ((40, -130, 1, 0.9), (70, 60, 2, 1.05), (-50, 190, 1, 0.7)):
        c.put(river.menhir(kind, 300, victim=False), x + dx, y + dy, c.rng.uniform(-14, 14), size, 38)
    c.put(props.boulders(2), x - 60, y - 40, c.rng.uniform(0, 360), 0.8, 40)
    c.put(river.wisp(), x - 110, y + 40, z=110, scale=1.3)
    if light:
        c.light(x - 120, y + 40, 130, openwood.SPORE, 34, 1100)


def lantern_tree(c, x, y, light):
    c.put(forest.bare_tree(4, 520), x, y, c.rng.uniform(0, 360), 1.05, 30)
    c.put(props.boulders(3), x - 40, y + c.rng.choice((-1, 1)) * 170, c.rng.uniform(0, 360), 1.25, 62)
    for dy, z in ((-90, 210), (70, 250)):
        c.put(moor.lamp(), x - 50, y + dy, 0, 1.5, z=z)
    if light:
        c.light(x - 90, y, 210, LAMP, 38, 1250, 0.1)


def sinking(c):
    """Where the way comes up from the Blackwood: three saints, and what the ground does here."""
    for x, y, z in ((1680, 6250, 0), (1780, 7050, -165), (1640, 7820, -292)):
        c.stand(wilds.saint(1, 430), x, y, c.rng.uniform(-7, 7), 1.0, 130, 56, z or 0.01)
        moor.puddle(c.s, x - 30, y, 120 - z * 0.12, c.rng)
    c.light(1590, 6250, 210, LAMP, 16, 800, 0.1)
    c.light(1690, 7050, 70, LAMP, 14, 760, 0.1)
    c.light(1540, 7830, 90, moor.GLIMMER, 8, 560)
    c.put(kit.candles(3), 1570, 6330, 20, 1.3)
    wilds.moon(c.s, 1300, 7100, 16, 1200)


def sunk_house(c):
    """Somebody is at home."""
    c.stand(moor.sunk_roof(), 4700, 3900, -5, 1.0, 330, (190, 285), 0.01)
    c.smoke(4740, 4075, 330, 230)
    c.light(4480, 3830, 190, moor.GLIMMER, 34, 1050, 0.1)
    for i, y in enumerate((3985, 4035, 4090)):
        c.put(moor.boots(i % 2), 4390 + 9 * i, y, (-5, 8, 14)[i], 1.25)
    c.stand(moor.chimney(1), 5480, 4760, 10, 1.0, 90, 46)
    c.smoke(5480, 4760, 170)
    c.stand(moor.washing(2), 4700, 4800, -12, 0.95, 240, (40, 215))
    c.put(kit.barrel(), 4560, 3500, 0, 0.95, 36)
    c.put(moor.lamp(False), 4420, 3590, 0, 1.2)
    wilds.moon(c.s, 4100, 4300, 18, 1250)


def cutting(c):
    """They came up here to cut peat."""
    c.stand(moor.peat_bank(), 6250, 9900, 0, 1.0, 560, z=0.01, clear=10)
    c.s.cleared += [(x, y, 130) for y in range(9450, 10400, 150) for x in (6180, 6330)]
    c.s.block(6250, 6620, 9440, 10360)
    for x, y, kind, size in ((5790, 9470, 2, 1.1), (5620, 9780, 1, 1.0), (5930, 10590, 3, 1.15), (5380, 9620, 1, 1.05), (5560, 9360, 1, 0.9)):
        c.stand(moor.peat_stack(kind), x, y, c.rng.uniform(-14, 14), size, 95, 58)
    c.stand(moor.washing(1), 6030, 11620, 6, 1.0, 250, (40, 220))
    c.stand(forest.cart(), 5650, 8780, 58, 0.9, 190, (110, 80))
    c.lamp(6090, 10780, 20, 1)
    c.lamp(5900, 9200, -10, 2)
    c.light(5930, 9900, 130, LAMP, 22, 950, 0.12)
    wilds.moon(c.s, 5500, 10300, 18, 1250)


def supper(c):
    c.stand(moor.supper(), 11750, 3700, 0, 1.0, 470, z=0.01, clear=120)
    c.s.cleared += [(11700, y, 130) for y in range(3260, 4200, 150)]
    c.s.block(11620, 11790, 3230, 4020)
    for x, y, r in ((11700, 4170, 250), (11760, 4480, 190), (11560, 3930, 120)):
        moor.puddle(c.s, x, y, r, c.rng)
    c.light(11590, 3360, 190, LAMP, 30, 950, 0.14)
    c.light(11560, 3860, 260, moor.PALE, 16, 900)
    c.put(kit.barrel(), 11900, 3140, 0, 1.0, 36)
    wilds.moon(c.s, 11500, 3800, 20, 1250)


def shore(c, level):
    """They took their boots off. Nobody has come back for them yet."""
    for i in range(9):
        y = 9390 + i * 122
        c.put(moor.boots(2 if i == 8 else i % 2), 13660 - 26 * math.sin(i * 0.5), y, c.rng.uniform(-7, 7), 1.55)
        c.planter.taken.append((13640, y, 130))
        if i % 4 == 1:
            c.put(moor.lamp(False), 13560, y + 60, 0, 1.2)
            c.light(13530, y + 60, 90, LAMP, 15, 700, 0.12)
    c.put(siege.ladder(2, 330), 13960, 9980, 0, 1.0, z=-170)
    c.lamp(13690, 10600, 20, 1)
    for x, y, size, turn in ((14280, 9840, 1.4, 0.2), (14500, 10220, 1.1, -0.3)):
        moor.glow_below(c.s, NAME, level, x, y, c.rng, size, turn)
    c.light(14230, 9880, 60, moor.GLIMMER, 24, 900, 0.06)


def drowned_tree(c, level):
    """The tree that grows for those below. Whoever lost somebody rows out and hangs a light into its roots."""
    x0, y0 = 14330, 6200
    c.put(moor.up_oak(), x0, y0, 0, 1.0, z=-20)
    for i, (dx, dy, z) in enumerate(moor.OAK_LIGHTS):
        c.put(moor.lamp(), x0 + dx, y0 + dy, 50 * i, 1.6, z=z - 40)
    for i in range(15):
        a = math.tau * i / 15
        if i != 7:
            c.put(moor.split_post(1 + i % 3), x0 + (440 if math.cos(a) < 0 else 600) * math.cos(a), y0 + 680 * math.sin(a), c.rng.uniform(0, 360), 1.0)
    # The way out to it, which stops too soon
    for i, x in enumerate((13560, 13770, 13975)):
        c.put(river.duckboard(1 + i), x, y0 + 330 - i * 26, 90 + (4, -7, 12)[i], 1.0, z=(0, -6, -18)[i])
    c.put(river.boat(1), 13900, 5600, 64, z=-12)
    for x, y, size, turn in ((14250, 6720, 1.7, 0.2), (14120, 5930, 1.3, -0.2), (14780, 5080, 1.6, 0.1), (14420, 4880, 1.1, 0.5), (15000, 7420, 1.7, -0.1), (15500, 6500, 1.9, 0.0), (15150, 5700, 1.3, 0.3)):
        moor.glow_below(c.s, NAME, level, x, y, c.rng, size, turn)
    c.light(x0 - 260, y0 - 260, 330, LAMP, 78, 2000, 0.07)
    c.light(x0 - 230, y0 + 290, 340, LAMP, 70, 1900, 0.07)
    c.light(14200, 6450, 50, moor.GLIMMER, 34, 1100)
    c.light(15100, 7350, 50, moor.GLIMMER, 24, 1000)
    for dx, dy in ((-760, -420), (-520, 760), (300, -980), (620, 820)):
        c.put(river.wisp(), x0 + dx, y0 + dy, 0, 1.5, z=c.rng.uniform(50, 130))
    c.s.effect("mist", (14300, 6200, 20), 900, (0.36, 0.5, 0.6))


def door_at_the_fall(c):
    """Hidden beside the water that comes down: whoever lives below has a door like everybody else."""
    y = 7920
    x = moor.foot(NAME, 7000, y)
    c.stand(moor.back_door(), x - 40, y, 0, 1.0, 190, (70, 120), far=True)
    c.light(x - 150, y - 60, 170, LAMP, 16, 720, 0.1)
    print(f"The door at the fall is at {x - 40}, {y}")


def the_one_who_got_out(c):
    """Hidden in the corner: somebody has dug himself out. It took him so long that he wanted nothing more but to sit in the sun."""
    c.stand(moor.burrow(), 5150, 2330, 0, 1.0, 190, 95)
    for i in range(6):
        t = (i + 0.9) / 6.5
        moor.puddle(c.s, 5150 + (6180 - 5150) * t + 40 * math.sin(i * 2), 2330 + (1420 - 2330) * t + 46 * math.cos(i * 2.2), 27 - 2 * i, c.rng)
    c.stand(moor.dry_at_last(), 6260, 1400, 14, 1.0, 130, 60)
    c.stand(moor.bog_oak(4), 4760, 1740, 64, 1.0, 230, far=True)
    c.stand(moor.bog_oak(2), 6560, 2050, 20, 1.1, 260, (60, 240), far=True)
    c.light(6060, 1330, 130, (1.0, 0.7, 0.42), 20, 850)
    c.put(moor.lamp(False), 4990, 2180, 0, 1.2)
    c.light(4980, 2200, 90, LAMP, 11, 620, 0.12)


def chimneys(c):
    """The rest of the village."""
    for x, y, kind in ((9650, 2900, 2), (9250, 3350, 1), (16700, 9520, 3), (17050, 9200, 1), (2150, 11700, 2), (2850, 11950, 3), (12100, 7950, 2), (15900, 13300, 2)):
        if c.calm(x, y) < 420:
            print(f"PROBLEM a chimney at {x}, {y} stands in a camp")
        c.stand(moor.chimney(kind), x, y, c.rng.uniform(-20, 20), c.rng.uniform(0.9, 1.15), 100, 46)
        c.smoke(x, y, 180)
        c.light(x - 60, y, 190, moor.GLIMMER, 7, 480, 0.2)


def rim(c):
    """Reeds on the far side of the water, where they hide nobody, and white tufts all around it."""
    reeds = [river.reeds(1, 140, 130), river.reeds(2, 110, 95), river.reeds(3, 90, 60)]
    bed = moor.kit_ground.Bed()
    for group in POOLS:
        for x, y, r in group:
            for i in range(round(r / 24)):
                a = math.tau * (i + c.rng.uniform(-0.4, 0.4)) / round(r / 24)
                px, py = x + math.cos(a) * r * c.rng.uniform(0.97, 1.06), y + math.sin(a) * r * c.rng.uniform(0.97, 1.06)
                if math.cos(a) > -0.1 and c.rng.random() < 0.62 and -60 < FIELD.pool(px, py) < 70:
                    c.put(c.rng.choice(reeds), px, py, c.rng.uniform(-18, 18), c.rng.uniform(0.7, 1.1), z=-24)
            for i in range(round(r / 7)):
                a, out = c.rng.uniform(0, math.tau), r + 60 + 330 * c.rng.random() ** 1.6
                px, py = x + math.cos(a) * out, y + math.sin(a) * out
                if FIELD.pool(px, py) > 45 and FIELD.mine(px, py) and openwood._wave(px, py, 420) > -0.15 and c.calm(px, py) > 260 and c.planter.free(px, py, 10):
                    bed.put(moor.cotton_grass(1 + i % 3), px, py, ground(px, py), c.rng.uniform(0, 360), c.rng.uniform(0.8, 1.25), 1.0)
    bed.hand_over(c.s)


def build():
    random.seed(2700)
    s = Stage()
    planter = wilds.Planter(s, FIELD, 27)
    moor.land(s, NAME, FIELD, peat, ("forest_floor", "rutted_mud"), tone)
    kit_heath.reground(s, NAME, paint)
    openwood.walls(s, NAME)
    levels = moor.water(s, NAME, POOLS, planter)
    c = moor.Place(s, NAME, planter, 2701)
    for scene in (sinking, sunk_house, cutting, supper, door_at_the_fall, the_one_who_got_out, chimneys):
        scene(c)
    shore(c, levels[1])
    drowned_tree(c, levels[0])
    for group, x, y in ((2, 16850, 10900), (3, 13900, 14050), (5, 7290, 11600), (6, 11900, 1480)):
        moor.glow_below(s, NAME, levels[group], x, y, c.rng, c.rng.uniform(1.1, 1.6), c.rng.uniform(-0.4, 0.4))
        c.light(x - 40, y, 50, moor.GLIMMER, 20, 850)
    # The last sun lies over the edge of the moor, through the arms of the first trees
    openwood.evening_sun(openwood.Scene(s, planter, 1900, 8300, c.rng), falls=(-900, 395, 0))
    openwood.evening_sun(openwood.Scene(s, planter, 12700, 11600, c.rng), falls=(-900, 395, 0))
    moor.fill(c, (oak_pool, lantern_tree, hearth, old_stones, oak_pool, sunk_saint), 940, 2707, calm=400)
    rim(c)
    s.finds = [(6250, 9900), (4700, 3900), (11750, 3700)]
    moor.scatter(s, NAME, planter, 2703, [
        (0.1, [forest.bare_tree(3, 460), forest.bare_tree(4, 520)], 230, 24, 480, 460, 4, None),
        (0.14, [moor.bog_oak(1), moor.bog_oak(2), moor.bog_oak(3, 380)], 300, 0, 110, 380, 8, None),
        (0.3, [forest.boulder(1, 78), forest.boulder(2, 55)], 120, 42, 80, 330, 10, None),
        (0.46, [wonders.juniper(1), wonders.juniper(3, 55), wonders.juniper(4, 70)], 90, 0, 80, 300, 4, 22)], 15000)
    for x, y in ((1500, 4500), (3000, 9000), (8600, 5600), (11500, 9000), (16000, 4200), (12500, 12800), (18500, 7600)):
        s.effect("mist", (x, y, 110), 800, (0.34, 0.44, 0.58))
    wilds.thin_lights(s, CLEARINGS + openwood.floors(NAME), (6, 7))
    moor.warm(s, 36)
    moor.grow(s, NAME, FIELD, 2705, ("umbel",), 0.5, heath)
    openwood.lift(s, NAME)
    return s
