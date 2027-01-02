"""The windy heath, above the Gallows Gate. Plain Python, no bpy.

An army lay here and waited for the order to go home. They cut the days into a stone, then the weeks. They tied the horses up and forgot them,
ground what bones there were in the mill at the tarn and baked bread of it, and moved into the graves of the old kings when the tents tore.
When too few were left to stand watch they dressed up posts, and the last one wears a bucket. Only one who stands there is no post: he has shot
at somebody. Whoever goes where he aims, behind the barrow at the end of the castle's road, finds the man who brought the order.

+X is up the screen, +Y is right. The mill stands below the tarn, so that it hides nothing but water.
"""

import random

import kit
import kit_clearing as old
import kit_forest as forest
import kit_ground
import kit_heath as heath
import kit_siege as siege
import kit_wilds as wilds
import openwood
from kit_wilds import FIRE, LAMP, MOON

CAMERA = dict(wilds.CAMERA)
MATERIALS = {"steps": heath.STEPS}  # All of its surfaces are those of the Blackwood, the Gallows Gate and the castle
ENCOUNTER = {}
CLEARINGS = wilds.PLACES["wildsheath"]["floors"]


def __getattr__(name):
    """FLOORS are the clearings and the open land around them, made when asked for."""
    if name == "FLOORS":
        return CLEARINGS + openwood.floors("wildsheath")
    raise AttributeError(name)


FIELD = wilds.Field("wildsheath", pools=[("round", 9800, 5400, 1250)])
edge, ground = FIELD.edge, FIELD.ground
smooth, wave = openwood.smooth, openwood._wave

LOOK = {**openwood.CALM, "MoonColor": [1.0, 0.6, 0.3], "Sky": 2.5, "Fill": 0.33, "Exposure": 0.36, "CanopyOpen": 0.3, "MoteColor": [1.0, 0.7, 0.45],
        "Life": [{"Kind": "Mist", "Count": 14}, {"Kind": "Leaves", "Count": 40, "Color": [0.9, 0.5, 0.36]}, {"Kind": "Ash", "Count": 18}]}

MILL, TABLE = (7950, 5400), (6250, 2550)
# Where the army wore the heather away: between its tents, to the mill, to the gate and to the stone
TRODDEN = [(210, [(-900, 8300), (600, 6900), (1400, 3900), (1500, 1900)]), (170, [(1500, 1900), (3600, 1750), (5800, 1900), (6250, 2900), (7150, 4700)]), (150, [(7150, 5900), (6400, 7200), (3000, 7900), (300, 8000)]),
           (150, [(5900, 1400), (8600, -300), (10300, -900), (10300, -9500)]), (150, [(7000, 7900), (9800, 8300), (12600, 7000), (14800, 6000), (15100, 1700), (20300, 1700)])]


def trodden(x, y):
    """1 on the paths of the camp."""
    return max(1 - smooth(half * 0.45, half * 1.25, wilds._line(x, y, points) + 70 * wave(x, y, 420)) for half, points in TRODDEN)


def heather(x, y):
    """How thick it grows, from 0 to 1, in drifts as wide as a house."""
    X, Y = x + FIELD_AT[0], y + FIELD_AT[1]
    return smooth(-0.5, 0.35, wave(X, Y, 1500, 0.4) + 0.35 * wave(X, Y, 480, 1.2)) * (1 - 0.9 * trodden(x, y))


FIELD_AT = openwood.AT["wildsheath"]


def paint(x, y):
    X, Y = x + FIELD_AT[0], y + FIELD_AT[1]
    red, out = heather(x, y), FIELD.walk(x, y)
    shore = FIELD.pool(x, y)
    light = (0.74 + 0.12 * wave(X, Y, 900) + 0.12 * trodden(x, y)) * (1 - 0.45 * smooth(-60, 420, out))
    return 0.16 + 0.66 * red, 0.24 * smooth(0.1, 0.7, wave(X, Y, 760, 2.0)) * (1 - red) + 0.4 * (shore < 330), light, 0.9 * smooth(150, -40, shore)


def mood(x, y):
    red = heather(x, y)
    return kit_ground.Mood(ash=0.0, wine=1.0, murk=0.0, accents=("fern3", "berries") if red > 0.5 else ("fern3", "thistle1"), tone=0.8, trodden=0.95 * trodden(x, y), lush=0.08 + 0.5 * red ** 2)


# The camp of the army

def tents(s, planter):
    """Two straight rows, as the rules ask for. The further from the fire, the longer nobody has slept in them."""
    put = planter.stand
    for i, (x, y, state) in enumerate(((2350, 750, "torn"), (2420, 1250, "torn"), (2380, 2300, "torn"), (2330, 2800, "fallen"), (350, 620, "fallen"), (3350, 3300, "torn"), (4050, 820, "fallen"))):
        put(forest.tent(2 + i % 3, state), x, y, (-4, 5, 2, -8, 20, -12, 9)[i], radius=190, block=(110, 110))
    s.light((2230, 2330, 90), LAMP, 20, 900, 0.1)
    put(heath.tally_stone(), 2500, 1780, 4, radius=110, block=(40, 80))
    for dx, dy in ((-70, -50), (-76, 30)):
        s.put(kit.candles(1), (2500 + dx, 1780 + dy, 0), 30, 1.1)
    put(siege.banner_pole(1, siege.CAME, 460), 2120, 1020, 0, radius=60, block=16)
    put(heath.picket_line(1), 1180, 3180, 4, radius=330, block=(60, 350))
    put(siege.litter(1), 700, 1150, 30)
    for x, y, yaw in ((1750, 560, 20), (1830, 660, 50)):
        put(kit.crate(), x, y, yaw, radius=50, block=38)


def table(s, planter):
    """Supper."""
    put = planter.stand
    put(heath.long_table(), *TABLE, -6, radius=330, block=(120, 290))
    planter.clear(*TABLE, 300, 500)
    s.light((TABLE[0] - 60, TABLE[1] + 40, 190), LAMP, 34, 1150, 0.12, True)
    put(forest.campfire(), 5700, 1700, 0, radius=90, block=42)
    s.effect("flame", (5700, 1700, 16), 120, (1.0, 0.5, 0.12))
    s.effect("smoke", (5710, 1700, 190), 170, (0.4, 0.37, 0.42))
    s.light((5660, 1700, 100), FIRE, 26, 1000, 0.25)
    put(forest.tent(5, "torn", 330, 300, 250), 7150, 2050, 6, radius=230, block=(140, 130))
    put(siege.banner_pole(2, siege.CAME, 480), 7020, 2420, 0, radius=60, block=16)
    put(siege.wagon(2, "covered"), 6650, 3500, 70, radius=210, block=(150, 90))
    for x, y in ((5350, 3200), (5450, 3330)):
        put(kit.barrel(), x, y, 0, radius=50, block=34)


def mill(s, planter):
    """It still turns when nobody looks. Its sails are seen from the gate, and its window from the other side of the tarn."""
    x, y = MILL
    planter.stand(heath.bone_mill(), x, y, 0, 0.82, radius=290, z=0.0)
    s.block(x - 215, x + 215, y - 215, y + 215)
    s.block(x - 484, x - 215, y - 16, y + 238)
    planter.clear(x, y, 420, 1500)
    s.light((x - 360, y - 20, 300), LAMP, 75, 2100, 0.06, True)
    s.light((x - 560, y + 130, 720), MOON, 60, 1700)
    s.effect("mist", (x + 700, y, 30), 900, (0.3, 0.34, 0.5))
    planter.stand(forest.cart(), 7080, 6320, 24, radius=190, block=(80, 130))
    for dx, dy, yaw in ((-130, 30, 10), (-60, 90, 70), (-150, 120, 140)):
        s.put(kit.gore_bone(), (7080 + dx, 6320 + dy, 4), yaw, 1.2)
    planter.stand(forest.corpse(3), 7250, 4900, 130)


def guards(s, planter):
    """The watch towards the gate. Left to right it gets worse."""
    for i, (x, y) in enumerate(((2600, 5150), (2640, 5650), (2560, 6150), (2620, 6650), (2590, 7150))):
        planter.stand(heath.straw_guard((1, 2, 2, 3, 4)[i]), x, y, (-3, 5, -8, 12, -4)[i], radius=70, block=18)
    s.light((2380, 6050, 420), MOON, 40, 1500)
    for i, y in enumerate((5400, 6400)):
        planter.stand(siege.stakes(1 + i, 240), 2750, y, 0, radius=130, block=(40, 120))


def shore(s, planter):
    """Somebody carried the banner into the water. Shields of those who followed lie along the edge."""
    s.put(siege.banner_pole(3, siege.CAME, 430), (9000, 4700, -60), 9)
    s.put(heath.straw_guard(3), (9250, 6150, -95), -14, 1.0)
    reeds = [heath.river.reeds(1, 140, 130), heath.river.reeds(2, 110, 95), heath.river.reeds(3, 90, 60)]
    rng = random.Random(6311)
    for _ in range(900):
        x, y = rng.uniform(8300, 11300), rng.uniform(3900, 6900)
        w = FIELD.pool(x, y)
        if -60 < w < 50 and (x > 9700 or abs(y - MILL[1]) > 420) and wave(x, y, 420) > -0.15:
            planter.put(rng.choice(reeds), x, y, 52, rng.uniform(-18, 18), rng.uniform(0.7, 1.05), z=max(ground(x, y), -18) - 10)
    for x, y, yaw in ((8250, 4150, 20), (8180, 6750, 80), (8420, 3900, 130)):
        planter.stand(siege.litter(1 + yaw % 3), x, y, yaw, radius=70)


# The graves of the kings

def barrows(s, planter):
    """They moved in when the tents tore. Light in a door means that somebody lives there, or did."""
    for x, y, yaw, kind, lit in ((6900, 7800, -6, 1, True), (1500, 5900, 5, 2, False), (15700, 7100, 8, 1, True), (17350, 3300, -4, 2, False), (21700, 2100, 3, 1, True)):
        planter.stand(heath.barrow(kind, lit), x, y, yaw, radius=620, z=0.0)
        s.block(x - 20, x + 430, y - 480, y + 480)
        for side in (-1, 1):
            s.block(x - 150, x + 20, y + side * 250 - 190, y + side * 250 + 190)
        planter.clear(x - 150, y, 260, 900)
        if lit:
            s.light((x - 210, y, 110), LAMP, 32, 1150, 0.14)
    # Their bed rolls lie before the first door, and a pair of boots
    p = s.part("Bedrolls")
    rng = random.Random(6312)
    for y in (7560, 8060):
        forest.bedroll(p, (6560, y, 0), rng)
    heath.boot(p, (6500, 7640, 0), 20, rng)
    heath.boot(p, (6506, 7662, 0), 4, rng)
    for x, y in ((18700, 2500), (18500, 900), (18900, 1700)):
        planter.stand(heath.river.menhir(1 + x % 2, 330, victim=False), x, y, rng.uniform(-12, 12), 0.9, radius=90, block=42)


def order(s, planter):
    """Hidden in the corner behind the barrow: nothing leads there but the line of his bolt."""
    x, y = 11950, -1230
    planter.stand(heath.barrow(2, False), 11750, 60, 4, radius=560, z=0.0)
    s.block(11730, 12180, -420, 540)
    planter.stand(heath.messenger(), x, y, 0, radius=170)
    planter.clear(x, y, 230, 1100)
    s.light((x - 60, y, 260), (1.0, 0.5, 0.42), 22, 850, 0.05)
    planter.stand(heath.last_guard(), 10950, -1050, 170, radius=90, block=(34, 90))
    planter.stand(siege.arrows(1, 7, 70), 11450, -1380, 20)


# What is found between them

def watch_post(c):
    """Three who never slept, never ate and never complained."""
    for i, (dx, dy) in enumerate(((40, -230), (90, 0), (30, 240))):
        c.put(heath.straw_guard((2, 4, 1)[i]), dx, dy, c.rng.uniform(-14, 14), 1.0, 18)
    c.put(siege.stakes(1, 240), 190, -120, 0, 1.0, (40, 120))
    c.light(-120, 0, 380, MOON, 34, 1300)


def dead_horses(c):
    c.put(heath.picket_line(1), 40, 0, c.rng.uniform(-12, 12), 1.0, (60, 340))
    c.light(-100, 0, 360, MOON, 30, 1300)


def small_barrow(c):
    c.put(heath.barrow(2, False), 60, 0, c.rng.uniform(-8, 8), 0.62)
    c.s.block(c.x + 30, c.x + 330, c.y - 300, c.y + 300)
    c.put(kit.candles(2), -70, 60, 20, 1.2)
    c.light(-90, 30, 90, LAMP, 20, 900, 0.14)


def soldiers_fire(c):
    """It is still warm. The pot is full of boots."""
    c.put(forest.campfire(), -20, 0, 0, 1.0, 38)
    c.s.effect("smoke", (c.x - 10, c.y, 170), 150, (0.4, 0.37, 0.42))
    c.light(-50, 0, 90, FIRE, 24, 1000, 0.25)
    for dx, dy, yaw in ((120, -150, 20), (150, 110, -24), (-60, 210, -80)):
        c.put(forest.corpse(3) if dx < 0 else old.boulders(1 + dx % 3), dx, dy, yaw, 0.8, 0 if dx < 0 else 44)
    c.put(siege.banner_pole(1, siege.CAME, 400), 230, 20, 0, 1.0, 16)


SCENES = (watch_post, small_barrow, soldiers_fire, dead_horses)


def build():
    rng = random.Random(6301)
    thorns, bare = [heath.wind_thorn(k, h) for k, h in ((1, 330), (2, 290), (3, 370))], forest.bare_tree(3, 560)

    def kinds(x, y, dice):
        # All of them lean away from the wind, and there are few
        return (rng.choice(thorns), 190, 330, 200, 60) if dice < 0.9 else (bare, 110, 620, 140, 200)

    return heath.compose(FIELD, 6301, kinds, paint, mood, (tents, table, mill, guards, shore, barrows, order), scenes=SCENES, apart=2300, hedge=3500, water=True, clumps=("red", "red", "stalk"))
