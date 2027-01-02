"""The low meadow, where the red falls come down and the creek ends. Plain Python, no bpy.

It is the gentlest place of the land. The great hart came down here to die, and lies in the grass and breathes. Those who came to see it sat
down for a moment, because the flowers smell so good, took off their boots, and are still asleep. The flowers grow out of them, and the more
there are, the better one sleeps. Boots stand in pairs at the end of every bed. Near the last fire there is a bed that is made and empty.
Above the drowned hay, in a bay that leads nowhere, lies the fawn that nobody could find. Somebody has tucked it in.

+X is up the screen, +Y is right.
"""

import math
import random

import kit_clearing as old
import kit_forest as forest
import kit_ground
import kit_heath as heath
import kit_river as river
import kit_wilds as wilds
import kit_wonders as wonders
import openwood
from kit_wilds import LAMP, MOON

CAMERA = dict(wilds.CAMERA)
MATERIALS = {"steps": heath.STEPS}  # All of its surfaces are those of the Blackwood, the Red Ford and the castle
ENCOUNTER = {}
CLEARINGS = wilds.PLACES["wildsmeadow"]["floors"]


def __getattr__(name):
    """FLOORS are the clearings and the open land around them, made when asked for."""
    if name == "FLOORS":
        return CLEARINGS + openwood.floors("wildsmeadow")
    raise AttributeError(name)


WAYS = [("path", 620, [(1100, 15700), (1150, 18000)]), ("path", 620, [(1500, 19100), (1450, 22300)])]
FIELD = wilds.Field("wildsmeadow", WAYS, [(600, [(5600, 16900), (3200, 16850), (1000, 16700), (-1500, 16300)]), (680, [(5300, 20500), (3000, 20500), (1000, 20650), (-1500, 21000)])])
edge, ground = FIELD.edge, FIELD.ground
smooth, wave = openwood.smooth, openwood._wave
AT = openwood.AT["wildsmeadow"]
BELL = (0.55, 0.5, 1.0)

LOOK = {**openwood.CALM, "MoonColor": [1.0, 0.74, 0.44], "CanopyOpen": 0.17, "CanopySize": 1000.0, "Moon": 28.0, "Saturation": 0.78, "Haze": 0.015, "MoteColor": [0.75, 0.72, 1.0], "Motes": 4.0,
        "Life": [{"Kind": "Mist", "Count": 26}, {"Kind": "Fireflies", "Count": 70, "Color": [0.72, 0.68, 1.0]}]}

HART = (5650, 4800)
# The narrow way that the mowers left through the grass
WAYS_CUT = [(130, [(800, 800), (2900, 2500), (3100, 4300), (1900, 7200), (1200, 9200), (1000, 13500), (1100, 15700)]), (130, [(1400, 22300), (2000, 24000), (4200, 26000), (5900, 27700), (6800, 31000), (7000, 34200)]),
            (110, [(3100, 4300), (4700, 4700)])]


def cut(x, y):
    return max(1 - smooth(half * 0.4, half * 1.4, wilds._line(x, y, points) + 80 * wave(x, y, 460)) for half, points in WAYS_CUT)


PONDS = [(1820, 13640, 400), (780, 14320, 330), (1920, 14660, 330)]  # Around the drowned hay


def wet(x, y):
    """Water stands in the low places, never deeper than a hand."""
    pond = max(smooth(r * 1.15, r * 0.7, math.hypot(x - a, y - b) + 90 * wave(x, y, 240)) for a, b, r in PONDS)
    return pond if pond > 0.02 else smooth(0.42, 0.72, wave(x + AT[0], y + AT[1], 1500, 1.7) + 0.16 * wave(x, y, 260)) * (1 - 0.9 * cut(x, y))


def paint(x, y):
    X, Y = x + AT[0], y + AT[1]
    path, out, pool = cut(x, y), FIELD.walk(x, y), wet(x, y)
    light = (0.74 + 0.12 * wave(X, Y, 1000) + 0.12 * path) * (1 - 0.45 * smooth(-60, 420, out))
    bank = smooth(330, 120, FIELD.water(x, y))
    return 0.16 * smooth(0.2, 0.7, wave(X, Y, 700, 2.6)), (0.84 - 0.55 * path) * (1 - 0.6 * pool), light, max(0.8 * pool, 0) if bank < 0.1 else -0.55 * bank


def mood(x, y):
    return kit_ground.Mood(ash=0.0, wine=0.0, murk=1.0, accents=("ghost1", "aster1") if wave(x + AT[0], y + AT[1], 2600) > -0.1 else ("aster1", "aster2"), tone=0.85, trodden=0.9 * cut(x, y), lush=(0.28 + 0.42 * smooth(-0.3, 0.5, wave(x + AT[0], y + AT[1], 900, 1.1))) * (1 - 0.7 * wet(x, y)))


def bells(s, planter, rng, x, y, spots, size=1.0):
    """Flowers around something, as [(dx, dy, height)]."""
    for dx, dy, high in spots:
        planter.stand(heath.moonbell(rng.randint(1, 3), high), x + dx, y + dy, rng.uniform(0, 360), size * rng.uniform(0.85, 1.15), radius=34, block=9 if high > 150 else 0)


def hart(s, planter):
    """Its antlers stand over the meadow like two trees, with the lights that were hung into them for it."""
    rng, (x, y) = random.Random(6511), HART
    planter.stand(heath.great_hart(), x, y, 0, 1.08, radius=620, z=0.0)
    s.block(x - 220, x + 260, y - 580, y + 540)
    s.block(x - 440, x - 220, y - 690, y + 350)
    planter.clear(x - 300, y, 560, 2500)
    s.light((x - 560, y + 120, 420), BELL, 80, 1900)
    s.light((x - 560, y - 560, 520), LAMP, 70, 1700, 0.08, True)
    s.light((x - 500, y + 200, 900), MOON, 90, 2200)
    s.effect("mist", (x - 780, y - 420, 40), 230, (0.6, 0.62, 0.8))  # It breathes
    bells(s, planter, rng, x, y, ((-420, 560, 200), (-330, 700, 150), (-640, 90, 120), (-560, 300, 170), (-760, -860, 190), (-560, -980, 140), (200, -820, 210), (120, 820, 190), (-860, -240, 90), (-700, 520, 100)))


def sleepers(s, planter):
    """Their beds lie in rows around it, heads towards it, as if around a stove."""
    rng, count = random.Random(6512), 0
    for far, number in ((1180, 4), (1620, 5), (2080, 5)):
        for i in range(number):
            a = (i - (number - 1) / 2) * (0.34 if far < 1500 else 0.28) + rng.uniform(-0.03, 0.03)
            x, y = HART[0] - 150 - far * (1 - 0.35 * abs(a)), HART[1] - 250 + far * a * 1.35
            if wilds._line(x, y, WAYS_CUT[2][1]) < 150:
                y += 260
            planter.stand(heath.sleeper(1 + count % 4), x, y, a * 34 + rng.uniform(-5, 5), radius=130)
            if i % 2:
                bells(s, planter, rng, x, y, ((60, 105, 100), (-20, 128, 60)))
            count += 1
    s.light((3700, 3500, 300), BELL, 44, 1400)
    s.light((3600, 6000, 300), BELL, 44, 1400)
    planter.stand(heath.shoe_row(1), 2700, 3300, 6, radius=200)
    planter.stand(heath.shoe_row(2, 5), 2680, 5350, -8, radius=130)


def mowers(s, planter):
    """They stopped in the middle of a row."""
    planter.stand(heath.scythes(1), 2250, 9900, 6, radius=210)
    planter.stand(heath.scythes(2), 2180, 8350, -5, radius=210)
    for i, (x, y, yaw) in enumerate(((1950, 9750, 12), (1900, 10080, -10), (1880, 8300, 4))):
        planter.stand(heath.sleeper(2 + i % 3), x, y, yaw, radius=130)
    planter.stand(heath.haystack(1), 2150, 7600, 30, radius=170, block=110)
    planter.stand(heath.haystack(2), 350, 10250, 80, 0.9, radius=170, block=100)
    s.light((1900, 9100, 380), MOON, 46, 1600)


def drowned_hay(s, planter):
    """The flood took the harvest, and one who was asleep in it."""
    c = openwood.Scene(s, planter, 1400, 13900, random.Random(6513))
    for dx, dy, r in [(a - c.x, b - c.y, r) for a, b, r in PONDS]:
        s.__dict__.setdefault("puddles", []).append((c.x + dx, c.y + dy, r * 0.8))
        planter.taken.append((c.x + dx, c.y + dy, r + 20))
    for dx, dy, kind, state, size in ((470, -300, 1, "drowned", 1.15), (560, 720, 2, "drowned", 1.0), (880, 200, 3, "whole", 1.1), (-620, 460, 3, "drowned", 0.9)):
        planter.stand(heath.haystack(kind, state), c.x + dx, c.y + dy, (-14, 16, 40, 8)[kind % 4], size, radius=150, block=105 * size, z=-10 if state == "drowned" else 0)
    c.light(420, -420, 290, BELL, 40, 1300)
    bells(s, planter, c.rng, c.x, c.y, ((280, 90, 130), (330, 150, 90), (760, -560, 170), (820, -480, 110), (-300, 620, 100)))


def crossings(s, planter):
    """Two ways over what comes down the red falls, on barn doors and hay. Everything that floats was tied to them."""
    rng = random.Random(6514)
    for middle, lanes in (((1120, 16720), 4), ((1480, 20610), 4)):
        for i in range(lanes):
            for j in range(-2, 3):
                s.put(heath.raft(1 + rng.randrange(3)), (middle[0] + (i - (lanes - 1) / 2) * 306, middle[1] + j * 414 + rng.uniform(-6, 6), rng.uniform(-3, 0)), rng.choice((0, 180)) + rng.uniform(-1, 1))
        planter.taken += [(middle[0], middle[1] + dy, 700) for dy in (-800, 0, 800)]
        for dy in (-1060, 1060):
            planter.lamp(middle[0] + 560, middle[1] + dy, 20, 1, candelas=22)
        s.effect("mist", (middle[0] + 1500, middle[1], 60), 900, (0.5, 0.3, 0.34))


def wreck(s, planter):
    """A river boat came down with the flood and was set down in the grass as if on purpose. Its crew lies beside it, in order of rank."""
    planter.stand(river.boat(4, "wreck", 620, 200), 8050, 33500, 14, radius=330, block=(110, 290))
    planter.stand(river.wreckage(1), 7800, 34100, 40, radius=150)
    for i, y in enumerate((32950, 33250, 33560, 33880)):
        planter.stand(heath.sleeper(1 + i), 7350 - 40 * i, y, (-6, 3, 8, -3)[i], 1.0, radius=130)
    planter.stand(heath.shoe_row(3, 3), 8150, 32650, 4, radius=90)
    s.light((7450, 33300, 300), BELL, 46, 1500)
    bells(s, planter, random.Random(6515), 8050, 33500, ((-60, -380, 190), (40, 420, 160), (-180, 380, 110), (-240, -330, 90)))


def your_bed(s, planter):
    """Made, warm and empty."""
    planter.stand(heath.empty_bed(), 6600, 28500, -5, radius=150)
    planter.stand(heath.sleeper(3), 6560, 28850, 4, radius=130)
    planter.stand(heath.sleeper(1), 6650, 28140, -12, radius=130)
    planter.lamp(6780, 28360, 16, 2, candelas=24)
    bells(s, planter, random.Random(6516), 6600, 28500, ((190, 230, 180), (220, 300, 120), (160, -560, 150)))


def lost_fawn(s, planter):
    """Hidden: above the chest, behind the reeds and under the twigs of a willow, where the land ends at the rock."""
    x, y = 2930, 18980
    planter.stand(heath.fawn(), x, y, 0, 1.15, radius=130, block=(46, 70))
    planter.stand(heath.sleeper(4), x - 30, y + 190, -16, radius=110)
    s.light((x - 90, y, 120), BELL, 36, 950)
    rng = random.Random(6517)
    bells(s, planter, rng, x, y, ((110, -60, 130), (130, 40, 90), (60, 150, 70), (20, -160, 80)))
    reeds = [river.reeds(1, 140, 130), river.reeds(2, 110, 95), river.reeds(3, 90, 60)]
    planter.stand(wonders.willow(2, 520), x + 90, y - 420, 20, 0.85, radius=200, block=30)
    planter.clear(x - 420, y, 200, 500)
    for dy in (-300, -210, -120, -30, 70):
        planter.stand(rng.choice(reeds), x - 330 + rng.uniform(-40, 40), y + dy, rng.uniform(-14, 14), radius=50)


def shrine(s, planter):
    """A ring of flowers around the shrine. They turned towards it."""
    rng = random.Random(6518)
    c = openwood.Scene(s, planter, 800, 23500, rng)
    bells(s, planter, rng, 800, 23500, [(dx, dy, rng.choice((90, 130, 170)) if dx > 0 else 60) for dx, dy, _ in c.around(13, 360)])
    s.light((950, 23500, 280), BELL, 46, 1400)


# What is found between them

def two_beds(c):
    """They held hands until one of them turned over."""
    c.put(heath.sleeper(2), 40, -75, 4)
    c.put(heath.sleeper(1), 30, 80, -5)
    for dx, dy, high in ((130, 10, 170), (110, -170, 110), (150, 150, 90)):
        c.put(heath.moonbell(c.rng.randint(1, 3), high), dx, dy, c.rng.uniform(0, 360))
    c.light(20, 0, 130, BELL, 34, 1100)


def bell_pool(c):
    wonders.puddle(c, 0, 0, 290)
    for i, (dx, dy, _) in enumerate(c.around(9, 330)):
        if dx > -130:
            c.put(heath.moonbell(1 + i % 3, (200, 120, 150)[i % 3]), dx, dy, i * 40)
    c.light(40, 0, 130, BELL, 42, 1250)


def hay_in_water(c):
    wonders.puddle(c, 30, 20, 260)
    c.put(heath.haystack(1, "drowned"), 60, 30, -12, 1.0, 100, -10)
    c.light(-160, 0, 340, MOON, 32, 1300)


def last_shoes(c):
    """A row of shoes in the grass, and nobody."""
    c.put(heath.shoe_row(2, 5), 0, 0, c.rng.uniform(-14, 14))
    c.put(heath.moonbell(2, 200), 120, 40, 70, 1.0, 9)
    c.put(heath.moonbell(1, 120), 100, -30, 10)
    c.light(60, 0, 150, BELL, 30, 1050)


SCENES = (bell_pool, two_beds, hay_in_water, last_shoes)


def build():
    rng = random.Random(6501)
    willows, trees = [wonders.willow(1, 620), wonders.willow(2, 520)], [old.old_tree(3, 620, 40, 15, 0.6, old.WINE)]

    def kinds(x, y, dice):
        return (rng.choice(willows), 210, 620, 240, 60) if dice < 0.75 else (trees[0], 190, 620, 240, 180)

    return heath.compose(FIELD, 6501, kinds, paint, mood, (hart, sleepers, mowers, drowned_hay, crossings, wreck, your_bed, lost_fawn, shrine), scenes=SCENES, apart=2300, hedge=5000, clumps=("blue", "fern", "clover"))
