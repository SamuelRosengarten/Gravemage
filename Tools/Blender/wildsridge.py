"""The ridge, with the way to the Red Courtyard and the land behind the castle. Plain Python, no bpy.

+X is up the screen, +Y is right, and that is where the wind blows. Nobody gave the order: the watch sits beside a signal fire that is
ready and was never lit, men who were sent up on kites were never wound in again, others are still tied to theirs on the floor of the
workshop, and at the spring of the creek they wait in line behind one who has been drinking for years.
Hidden: in the nook beside the courtyard sits the messenger with the order in his hand, and behind the castle is the garden of the one
whose rope broke, the only one in this land who died of being old.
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
import terrain
from courtyard import Stage
from openwood import FIRE, LAMP, smooth

NAME = "wildsridge"
CAMERA = dict(wilds.CAMERA)
MATERIALS = {"steps": ["BoulderOld"]}
ENCOUNTER = {}
CLEARINGS = wilds.PLACES[NAME]["floors"]


def __getattr__(name):
    """FLOORS are the clearings and the open land around them, made when asked for."""
    if name == "FLOORS":
        return CLEARINGS + openwood.floors(NAME)
    raise AttributeError(name)


FIELD = wilds.Field(NAME)
edge, ground = FIELD.edge, FIELD.ground

LOOK = {**openwood.CALM, "CanopySize": 1100.0, "CanopyOpen": 0.17, "Moon": 28.0, "Haze": 0.008, "Motes": 1.2, "MoteColor": [0.8, 0.88, 1.0],
        "Lamps": 1.9, "Crows": 2.0, "Wind": [30.0, 88.0, 0.0], "Life": [{"Kind": "Mist", "Count": 10}, {"Kind": "Ash", "Count": 12}, {"Kind": "Leaves", "Count": 18}]}


def rock(x, y):
    """Below 0 where the ground is worn down to the rock: along the edges of the terraces."""
    return (terrain.rock(x + openwood.AT[NAME][0], y + openwood.AT[NAME][1]) - 130) / 300 + 0.5 * openwood._wave(x, y, 420, 0.4)


def tone(x, y, second):
    return (0.5, 0.52, 0.6) if second else (0.94, 0.95, 1.0)


def turf(x, y):
    """Short grass, only where the wind does not get at it."""
    lee = openwood._wave(x * 1.6, y * 0.6, 1250, 0.2) + 0.3 * openwood._wave(x, y, 380, 1.0)
    return 0.05 + 0.5 * smooth(0.0, 0.55, lee) * (rock(x, y) > 0.05)


def paint(x, y):
    """Pale gravel that the wind has swept, green only in the lee, and rain that stands on the bare rock."""
    X, Y = x + openwood.AT[NAME][0], y + openwood.AT[NAME][1]
    lee = smooth(0.0, 0.6, openwood._wave(x * 1.6, y * 0.6, 1250, 0.2) + 0.3 * openwood._wave(x, y, 380, 1.0))
    light = (1.0 + 0.08 * openwood._wave(X, Y, 700)) * (1 - 0.35 * smooth(-60, 420, FIELD.walk(x, y)))
    rain = smooth(0.66, 0.74, openwood._rough(X + 700, Y, 480)) * (1 - lee)
    return 0.3 * smooth(0.3, 0.8, openwood._wave(X, Y, 900, 2.2)) * (1 - lee), 0.8 * lee, min(1.0, light), 0.9 * rain


def stone_men(c, x, y, light):
    for k, (dx, dy, size) in enumerate(((40, -110, 1.35), (70, 90, 1.15), (-60, 10, 0.9))):
        c.put(moor.stone_man(1 + (k + c.rng.randint(0, 3)) % 4), x + dx, y + dy, c.rng.uniform(-16, 16), size, 38)
    c.put(kit.candles(3), x - 120, y + 60, 0, 1.6)
    if light:
        c.light(x - 150, y + 20, 110, LAMP, 34, 1150, 0.12)


def wind_tree(c, x, y, light):
    c.put(moor.bent_tree(1 + c.rng.randint(0, 2), 470), x, y, c.rng.uniform(-9, 9), 1.15, 30)
    c.put(props.boulders(1 + c.rng.randint(0, 2)), x - 30, y - 190, c.rng.uniform(0, 360), 1.3, 64)
    c.put(moor.lamp(), x - 40, y + 110, 0, 1.6, z=190)
    if light:
        c.light(x - 90, y + 110, 190, LAMP, 38, 1250, 0.1)


def fallen_kite(c, x, y, light):
    """This one came down as well."""
    c.put(moor.kite(c.rng.randint(0, 2)), x, y, c.rng.uniform(-16, 16), 0.9, (80, 130), z=106)
    c.put(moor.peg(1 + c.rng.randint(0, 3)), x - 120, y + 200, c.rng.uniform(-9, 9), 1.0, 12)
    c.put(props.boulders(2), x + 90, y - 210, 30, 0.9, 46)
    c.put(moor.lamp(False), x - 190, y - 60, 40, 1.5)
    if light:
        c.light(x - 190, y - 50, 120, (1.0, 0.42, 0.2), 32, 1100, 0.12)


def bare_rock(c, x, y, light):
    moor.puddle(c.s, x - 90, y + 20, c.rng.uniform(170, 230), c.rng)
    c.put(moor.rib(1 + c.rng.randint(0, 2)), x + 60, y, c.rng.uniform(-10, 10), 1.5, (40, 120))
    for dx, dy, kind, size in ((40, -210, 1, 1.5), (-60, 230, 3, 1.1)):
        c.put(props.boulders(kind), x + dx, y + dy, c.rng.uniform(0, 360), size, 50 * size)
    c.put(moor.lamp(False), x - 20, y + 110, 0, 1.4)
    if light:
        c.light(x - 50, y + 110, 120, LAMP, 30, 1100, 0.12)


def post_of_the_watch(c, x, y, light):
    c.put(siege.banner_pole(2, siege.HELD, 400), x + 50, y - 120, 0, 1.0, 16)
    c.put(forest.cairn(1), x + 20, y + 110, 20, 1.15, 46)
    c.put(kit.crate(), x - 60, y - 30, 30, 1.0, 42)
    if light:
        c.put(siege.torch(), x - 90, y + 30, 20, 1.0, 20)
        c.s.effect("flame", (x - 94, y + 30, 150), 100, (1.0, 0.5, 0.12))
        c.light(x - 140, y + 30, 210, FIRE, 36, 1200, 0.28)


def fly(c, kind, x, y, high, start):
    """A kite over ground where nobody walks, its rope, and the lantern of whoever is up there."""
    c.put(moor.kite(kind), x, y, c.rng.uniform(-5, 5), 1.2, z=high)
    z0, z1 = openwood.high(NAME, *start), openwood.high(NAME, x, y)
    moor.tether(c.s, (*start, 130), (x, y, high), 40 + 0.0 * (z1 - z0))
    c.put(moor.lamp(), x - 10, y - 30, 0, 1.7, z=high - 110)
    c.light(x - 60, y - 40, high - 30, LAMP, 62, 1900, 0.1)


def the_watch(c):
    """They look down over the land. The torch is still warm. They only need to be told."""
    c.stand(moor.last_watch(), 620, 3000, -4, 1.0, 300, (46, 275), 0.01)
    c.stand(moor.pyre(), 1180, 3120, 0, 1.0, 280, 205, 0.01)
    c.s.effect("flame", (576, 2840, 198), 40, (1.0, 0.45, 0.14))
    c.light(540, 2830, 210, FIRE, 30, 1050, 0.25)
    c.light(900, 3150, 420, moor.PALE, 20, 1200)
    c.put(kit.barrel(), 720, 3390, 0, 1.0, 36)
    c.put(kit.crate(), 700, 2590, 24, 1.0, 40)


def the_spring(c):
    """Everybody in his turn."""
    c.put(props.boulders(1), 4720, -1230, 20, 1.5)
    c.put(props.boulders(3), 4560, -1480, 130, 1.3)
    c.put(props.boulders(2), 4760, -900, 200, 1.2)
    c.put(river.bank_stone(1), 4440, -960, 0, 1.0)
    for i, (x, y, turn) in enumerate(((4150, -850, 88), (4170, -600, 92), (4130, -410, 84), (4190, -220, 97), (4150, 40, 86))):
        c.stand(moor.thirsty(i), x, y, turn, 1.0, 90, 0, far=True)
        if i:
            c.s.block(x - 34, x + 34, y - 34, y + 34)
    c.put(moor.lamp(False), 4260, -500, 0, 1.3)
    c.light(4230, -480, 90, LAMP, 24, 900, 0.1)
    c.light(4300, -950, 200, moor.PALE, 34, 1200)


def first_kite(c):
    """Seen from the pass: somebody is up there, and he has a light."""
    c.stand(moor.winch(1), 3350, 6650, 6, 1.0, 190, (100, 100), 0.01)
    c.put(moor.lamp(False), 3180, 6560, 0, 1.3)
    c.light(3180, 6600, 90, LAMP, 20, 820, 0.12)
    fly(c, 0, 3980, 7800, 330, (3350, 6680))
    c.stand(siege.banner_pole(2, siege.HELD, 400), 3560, 6180, 0, 1.0, 70, 16)
    wilds.moon(c.s, 2600, 7000, 18, 1250)


def courtyard_way(c):
    """Before the gate of the courtyard. One of them came down."""
    for y in (4130, 2250):
        c.stand(siege.banner_pole(3 if y > 3000 else 2, siege.HELD, 430), 6120, y, 0, 1.0, 70, 16)
    c.stand(siege.torch(), 6180, 3960, 30, 1.0, 45, 20)
    c.s.effect("flame", (6176, 3960, 150), 100, (1.0, 0.5, 0.12))
    c.light(6130, 3960, 210, FIRE, 24, 900, 0.3)
    c.stand(moor.bent_tree(5, 520), 7900, 2700, 0, 1.15, 200, 34)
    c.put(moor.kite(1), 7800, 2960, 150, 1.05, z=250)
    c.put(moor.lamp(False), 7690, 2900, 70, 1.5)
    c.light(7640, 2900, 80, LAMP, 26, 950, 0.1)
    for x, y, kind in ((6450, 2560, 1), (7350, 2350, 2)):
        c.stand(moor.stone_man(kind), x, y, 0, 1.1, 60, 36)
    wilds.moon(c.s, 7000, 3400, 18, 1200)


def the_nook(c):
    """Hidden behind the last corner before the gate."""
    c.stand(moor.messenger(), 8560, 640, 6, 1.0, 130, 62, far=True)
    c.light(8450, 560, 90, LAMP, 20, 820, 0.12)


def workshop(c):
    """First they took the banners, then their shirts, and then there was no cloth left. All three are ready to go up."""
    for kind, x, y, turn in ((0, 5180, 11850, -4), (1, 5330, 12480, 5), (2, 5300, 13080, -3)):
        c.stand(moor.kite(kind), x, y, turn, 1.0, 250, (110, 170), 118)
        for dx, dy in ((90, -130), (90, 120), (-60, -130), (-60, 130)):
            c.put(kit.spike(1), x + dx, y + dy, 20, 0.55)
    c.stand(moor.sewing(), 4560, 12260, -6, 1.0, 180, (50, 130), 0.01)
    c.put(forest.flayed_rack(), 4880, 11560, 10, 1.0, 60)
    for x, y, prop in ((4760, 12500, kit.crate()), (4640, 12620, kit.barrel())):
        c.stand(prop, x, y, x % 50, 0.95, 50, 38)
    c.lamp(4420, 12040, 20, 2)
    c.light(5080, 12150, 190, LAMP, 26, 1000, 0.12)
    c.light(5050, 13050, 200, (1.0, 0.24, 0.14), 26, 1000)
    wilds.moon(c.s, 4300, 12900, 18, 1250)


def second_kite(c):
    """He died with his hand on the crank. It would have been eleven turns."""
    c.stand(moor.winch(2), 9760, 17150, -4, 1.0, 190, (100, 100), 0.01)
    fly(c, 1, 11150, 17780, 330, (9760, 17180))
    c.light(9600, 17080, 120, LAMP, 18, 800, 0.12)
    c.put(moor.lamp(False), 9600, 17040, 0, 1.3)
    wilds.moon(c.s, 9700, 17900, 18, 1250)


def graves_of_the_watch(c):
    """Their names are on stones, and one grave is still open."""
    for i, y in enumerate((20000, 20250, 20500, 20750)):
        c.stand(forest.cairn(1 + i % 2), 9560 + 24 * (i % 2), y, c.rng.uniform(-9, 9), 1.0, 90, 40)
        if i % 2:
            c.put(siege.litter(1 + i), 9450, y + 30, 40 * i, 0.8)
    c.stand(wilds.grave_earth(1), 9640, 21050, 8, 1.0, 190, (60, 150))
    c.put(kit.candles(3), 9460, 20400, 0, 1.3)
    c.light(9420, 20420, 90, LAMP, 18, 820, 0.14)
    wilds.moon(c.s, 9400, 20600, 18, 1200)


def field_of_ropes(c):
    """All of these are still up."""
    for i, (x, y) in enumerate(((10780, 24500), (11240, 24700), (10900, 25500), (11300, 25300), (11150, 25980), (10700, 26060), (11560, 26100), (10960, 26560), (11380, 26700), (10560, 26700), (9700, 26300), (9250, 25900))):
        c.stand(moor.peg((1, 3, 2, 4)[i % 4]), x, y, c.rng.uniform(-9, 9), c.rng.uniform(0.95, 1.1), 50, 12)
    for x, y in ((10740, 24620), (10860, 25620), (10660, 26180)):
        c.put(moor.lamp(False), x, y, 40, 1.3)
        c.light(x - 50, y, 90, LAMP, 15, 750, 0.14)
    c.light(11050, 25700, 400, moor.PALE, 40, 1600)
    c.light(10900, 26500, 420, moor.PALE, 24, 1400)


def the_garden(c):
    """Hidden behind the castle: his rope broke, and he came down here. He stayed."""
    for kind, x, y, turn in ((1, 11090, 32800, 0), (2, 11350, 32800, 0), (3, 11230, 33130, 90)):
        c.stand(wonders.flower_bed(kind), x, y, turn, 0.95, 150, (62, 140) if not turn else (140, 62), 0.01)
    c.stand(moor.scarecrow(), 11310, 32560, 8, 1.0, 50, 20)
    c.stand(moor.old_age(), 10900, 32480, 14, 1.0, 90, 40, 0.01)
    # His kite keeps the rain off
    c.put(moor.kite(0), 11620, 32360, 20, 1.0, z=150)
    for dx, dy in ((-60, -140), (-60, 140), (100, -110), (100, 120)):
        river.pole(moor.part(c.s, "GardenPoles"), (11620 + dx, 32360 + dy, -10), (11620 + dx * 0.95, 32360 + dy, 170 + 0.3 * dx), 5, tint=forest.OLD_WOOD)
    for i in range(5):
        c.put(river.wattle(1 + i % 2), 10700 + 10 * math.sin(i * 2), 32330 + 215 * i, c.rng.uniform(-5, 5), 1.0)
    c.stand(forest.cairn(1), 11600, 33330, 10, 0.7, 70, 30)
    c.put(moor.lamp(False), 10880, 32620, 0, 1.3)
    c.light(10840, 32600, 110, LAMP, 30, 1000, 0.08)
    c.light(11300, 32800, 380, (0.9, 0.82, 0.6), 26, 1200)


def company(c):
    """Stone men along the way. All of them wait as well."""
    for i, (x, y) in enumerate(((1100, 4300), (2950, 5250), (700, 7350), (3250, 9300), (1250, 9100), (3250, 10650), (2900, 14600), (5900, 14900), (6150, 12100), (8900, 15200), (7150, 17300), (10900, 20300), (9000, 23000), (10800, 22900), (10200, 28300), (11300, 29300), (9500, 30100), (10900, 34700), (9500, 35000))):
        if c.calm(x, y) < 320:
            print(f"PROBLEM a stone man at {x}, {y} stands in a camp")
        c.stand(moor.stone_man(1 + i % 4), x, y, c.rng.uniform(-12, 12), c.rng.uniform(0.95, 1.25), 60, 36)


def build():
    random.seed(2800)
    s = Stage()
    planter = wilds.Planter(s, FIELD, 28)
    moor.land(s, NAME, FIELD, rock, ("forest_floor", "cliff_rock"), tone)
    kit_heath.reground(s, NAME, paint)
    openwood.walls(s, NAME)
    moor.water(s, NAME, [], planter)
    c = moor.Place(s, NAME, planter, 2801)
    for scene in (the_watch, the_spring, first_kite, courtyard_way, the_nook, workshop, second_kite, graves_of_the_watch, field_of_ropes, the_garden, company):
        scene(c)
    openwood.evening_sun(openwood.Scene(s, planter, 3000, 2500, c.rng), falls=(-900, 395, 0))
    openwood.evening_sun(openwood.Scene(s, planter, 11300, 27300, c.rng), falls=(-900, 395, 0))
    moor.fill(c, (stone_men, wind_tree, bare_rock, fallen_kite, wind_tree, post_of_the_watch), 860, 2807, calm=400)
    s.finds = [(3350, 6650), (9760, 17150), (8560, 640)]
    moor.scatter(s, NAME, planter, 2803, [
        (0.14, [moor.bent_tree(1, 400), moor.bent_tree(2, 470), moor.bent_tree(3, 340)], 210, 24, 430, 430, 4, 9),
        (0.44, [moor.rib(1), moor.rib(2), moor.rib(3)], 170, 0, 40, 330, 4, 10),
        (0.24, [forest.boulder(1, 78), forest.boulder(2, 55)], 130, 42, 80, 330, 10, None),
        (0.18, [wonders.juniper(3, 55), wonders.juniper(4, 70)], 90, 0, 80, 300, 4, 22)], 16000)
    for x, y in ((2000, 800), (2400, 9500), (6500, 15500), (10500, 21500), (10500, 29000), (10300, 35500)):
        s.effect("mist", (x, y, 120), 800, (0.4, 0.46, 0.62))
    wilds.thin_lights(s, CLEARINGS + openwood.floors(NAME), (6, 7))
    moor.warm(s, 36)
    moor.grow(s, NAME, FIELD, 2805, ("thistle2",), 0.6, turf, grass="murk")
    openwood.lift(s, NAME)
    return s
