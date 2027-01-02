"""The old road, the wild land along the edge of the wood on the way to the gallows hill. Plain Python, no bpy.

+X is up the screen, +Y is right, and the road runs to the right. The pilgrims came this way: past the great cross, through
a field of stakes, to a chapel that was burnt with them in it, past their overturned carts and a farm, to the place where
those who were still alive were put to death.
"""

import math
import random

import blackwood as wood
import kit
import openwood
import kit_forest as forest
import kit_siege as siege
import kit_wilds as wilds
import kit_wonders as wonders
import redford
import rpg_mesh as shapes
from courtyard import Stage
from kit_wilds import CRIMSON, FIRE, FLAME, LAMP, blood, fire, moon

CAMERA = dict(wilds.CAMERA)
MATERIALS = {"steps": ["BoulderOld"]}  # All of its surfaces are those of the Blackwood, the Red Ford and the Gallows Gate
ENCOUNTER = {}
BOX = (0, -100, 3950, 16750)
CLEARINGS = wilds.PLACES["wildsroad"]["floors"]


def __getattr__(name):
    """FLOORS are the clearings and the open forest around them, made when asked for."""
    if name == "FLOORS":
        return CLEARINGS + openwood.floors("wildsroad")
    raise AttributeError(name)

ROAD = [([(800, -300), (850, 900), (800, 2200), (500, 2700), (450, 4700), (950, 5500), (750, 6700), (700, 8500), (1000, 9400), (650, 10300), (500, 11100), (700, 11900),
          (1000, 12700), (900, 13500), (800, 14500), (800, 15700), (800, 16900)], 150)]

FIELD = wilds.Field("wildsroad", others=[(wood, 12000, 17760), (redford, 8260, -800)])
edge, ground = FIELD.edge, FIELD.ground

LOOK = {"Exposure": 0.72, "Fill": 1.5, "Moon": 5.0, "MoonPitch": -51, "MoonYaw": 128, "MoonColor": [0.56, 0.72, 1.0], "Sky": 5.3,
        "Haze": 0.009, "HazeColor": [0.024, 0.02, 0.036], "MoonShafts": 2.8, "LightShafts": 5.0, "Lamps": 1.9,
        "Bloom": 1.7, "LensFlare": 0.2, "Vignette": 0.55, "Halos": 1.5, "Motes": 1.4, "MoteColor": [1.0, 0.75, 0.5],
        "Life": [{"Kind": "Mist", "Count": 16}, {"Kind": "Ash", "Count": 30}, {"Kind": "Leaves", "Count": 16}, {"Kind": "Drips", "Count": 3, "Blood": True}],
        **openwood.CALM}


def paved(x, y):
    return 1 - wilds.smooth(-30, 90, min(wilds._line(x, y, points) - half for points, half in ROAD))


def shrine(s, planter, x, y, yaw, seed=1):
    planter.stand(wilds.wayside(seed), x, y, yaw, radius=100, block=46)
    s.light((x - 70, y - 10, ground(x, y) + 110), LAMP, 6, 430, 0.25)


def milestone(s, planter, x, y, yaw=0.0):
    planter.stand(forest.milestone(), x, y, yaw, 1.35, radius=70, block=40)


def dead(s, planter, *rows):
    for x, y, yaw, kind in rows:
        planter.stand(forest.corpse(kind), x, y, yaw)


def pilgrim_cross(s, planter):
    """The great cross that is seen from the crossroads, and the first who got no further."""
    put = planter.stand
    put(wilds.calvary(), 1950, 1450, 8, radius=230, block=140)
    planter.clear(1950, 1450, 270, 750)
    s.light((1700, 1450, 260), LAMP, 20, 900, 0.14, True)
    s.light((1900, 1450, 640), CRIMSON, 10, 800)
    # They knelt down around it, and stayed
    for i, (x, y, yaw) in enumerate(((1660, 1200, 25), (1600, 1420, 0), (1680, 1680, -30))):
        p = next((q for q in s.parts if q.name == "Kneeling"), None) or s.part("Kneeling")
        forest.corpse_into(p, (x, y, -8), random.Random(40 + i), yaw, seat=True)
        s.block(x - 30, x + 30, y - 30, y + 30)
    milestone(s, planter, 1250, 300, 12)
    shrine(s, planter, 320, 1350, -30, 2)
    dead(s, planter, (1150, 1900, 200, 1), (500, 850, 310, 3))
    planter.lamp(330, 250, 30, 1, candelas=10)
    planter.lamp(1650, 1930, 10, 2, candelas=10)
    moon(s, 800, 500, 16, 1100)
    moon(s, 850, 1700, 14, 1000)
    blood(s, [(1620, 1420, 260), (1150, 1900, 220), (520, 860, 180)])


def stakes_field(s, planter):
    """Between the two ways the ground is a forest of stakes."""
    put = planter.stand
    rng = random.Random(61)
    impaled = [forest.impaled(i) for i in (1, 2, 3, 4, 5)]
    for i in range(6):
        for j in range(3):
            x, y = 1120 + j * 400 + rng.uniform(-70, 70), 2880 + i * 300 + rng.uniform(-70, 70)
            if (i + j * 2) % 4 == 3:
                put(siege.stakes(1 + (i + j) % 2, 220), x, y, rng.uniform(-14, 14), radius=130, block=(40, 110))
            else:
                put(rng.choice(impaled), x, y, rng.uniform(-30, 30), rng.uniform(0.85, 1.15), radius=50, block=16)
    s.light((1200, 3600, 260), CRIMSON, 20, 1000)
    s.effect("mist", (1500, 3600, 50), 700, (0.55, 0.2, 0.26))
    # Along the western way: what was left when they fled
    put(forest.cart(), 180, 3300, 12, radius=180, block=(70, 130))
    dead(s, planter, (620, 3100, 40, 0), (380, 4100, 260, 2), (640, 4780, 130, 1), (2350, 2900, 210, 3), (2650, 4300, 20, 0))
    put(siege.litter(2), 2500, 3750, 40)
    put(siege.arrows(1, 12, 110), 2300, 4750, 0)
    put(siege.arrows(2), 480, 4500, 0)
    # The eastern way is held against whoever comes
    for y in (2300, 2750, 4750):
        put(siege.stakes(3 + y % 2, 240), 3060, y, 0, radius=140, block=(40, 125))
    put(siege.mantlet(1), 2800, 5060, 20, radius=120, block=(50, 110))
    planter.lamp(2700, 2150, 40, 1, candelas=10)
    planter.lamp(220, 4900, 130, 2, candelas=10)
    moon(s, 500, 3500, 15, 1000)
    moon(s, 2550, 3600, 16, 1100)
    moon(s, 1500, 4900, 15, 1000)
    blood(s, [(630, 3100, 220), (390, 4100, 240), (2360, 2900, 200), (1500, 3300, 340), (1700, 3900, 300), (1300, 4300, 260)])
    # A camp of the pilgrims, off the way
    put(forest.tent(1, "torn"), 3600, 3330, 24, 0.8, radius=170, block=(90, 130))
    put(forest.campfire(False), 3180, 3480, 0, radius=80, block=40)
    put(kit.crate(), 3150, 3150, 20, radius=50, block=38)
    s.light((3150, 3450, 90), FIRE, 7, 480, 0.35)


def bend(s, planter):
    put = planter.stand
    milestone(s, planter, 1600, 5450, -20)
    put(siege.wagon(1, "open"), 1500, 6000, 66, radius=210, block=(150, 80))
    dead(s, planter, (1150, 5850, 100, 1), (500, 6300, 10, 3))
    shrine(s, planter, 350, 5350, 30, 1)
    planter.lamp(1450, 5150, 0, 1, candelas=10)
    moon(s, 900, 5800, 16, 1100)
    blood(s, [(1170, 5860, 220), (1450, 5850, 260)])


def chapel(s, planter):
    """They shut them in and set it alight."""
    put = planter.stand
    put(wilds.chapel(), 2750, 7400, 0, radius=430, z=0.0)
    # The walls that stand inside the floors
    s.block(3100, 3160, 6960, 7840)
    s.block(2730, 3140, 6940, 6985)
    s.block(2870, 3140, 7815, 7862)
    s.block(2995, 3195, 7850, 8045)
    s.block(2970, 3070, 7290, 7510)
    s.effect("flame", (2900, 7650, 40), 90, FLAME)
    s.effect("smoke", (3000, 7800, 500), 300, (0.4, 0.36, 0.42))
    s.light((2800, 7650, 110), FIRE, 16, 800, 0.3, True)
    s.light((3400, 7400, 470), CRIMSON, 26, 1100)
    s.light((2750, 7250, 300), LAMP, 5, 600, 0.2)
    for x, y, yaw, kind in ((2520, 7250, 20, 0), (2600, 7560, 330, 2), (2380, 7400, 180, 1)):
        put(forest.corpse(kind), x, y, yaw)
    for y in (7190, 7610):
        s.put(kit.candles(3), (2900, y, 0), 0, 1.25)
    # The yard: graves, those who never got in, and the post where the priest was left
    rng = random.Random(71)
    for i, (x, y) in enumerate(((1420, 7050), (1400, 7300), (1440, 7720), (1610, 7150), (1590, 7640), (1620, 7420))):
        put(forest.cairn(1 + i % 2), x, y, 80 + rng.uniform(-20, 20), 0.85, radius=80, block=36)
    put(siege.pillory(1), 2150, 6550, 20, radius=90, block=30)
    put(forest.body_heap(1), 2900, 6400, 30, radius=140, block=(70, 90))
    put(forest.hanging_tree(3, 620, 2), 3500, 6500, radius=180)
    put(forest.barricade(1), 1350, 8500, 80, radius=110, block=(90, 40))
    dead(s, planter, (2400, 6350, 260, 3), (2000, 8350, 60, 0), (900, 7500, 150, 2))
    planter.lamp(1280, 6350, 30, 2, candelas=10)
    planter.lamp(1300, 8750, -20, 1, candelas=10)
    moon(s, 2000, 7400, 16, 1200)
    moon(s, 700, 7700, 14, 1000)
    blood(s, [(2400, 7400, 320), (2550, 7250, 220), (2900, 6400, 300), (2150, 6560, 200), (2000, 8350, 220)])
    # Behind it, where the sexton hid what was worth keeping
    put(forest.cairn(2), 3880, 8420, 90, radius=80, block=40)
    put(kit.crate(), 3750, 8780, 20, radius=55, block=40)
    put(forest.corpse(1), 3500, 8760, 240)
    s.put(kit.candles(1), (3820, 8680, 0), 0, 1.2)
    s.light((3760, 8650, 80), LAMP, 6, 450, 0.25)


def carts(s, planter):
    """The train of the pilgrims, and the farm where they asked for shelter."""
    put = planter.stand
    for x, y, yaw in ((1480, 9450, 30), (300, 10150, -14), (2450, 10500, 160)):
        put(forest.cart(), x, y, yaw, radius=190, block=(80, 130))
    put(siege.wagon(3, "burnt"), 2300, 9650, 104, radius=210, block=(140, 90))
    s.effect("smoke", (2300, 9650, 160), 190, (0.4, 0.36, 0.42))
    s.light((2200, 9650, 100), FIRE, 10, 600, 0.35)
    for x, y, yaw in ((520, 9950, 30), (1650, 9500, 10), (2700, 11200, 80)):
        put(kit.wheel() if y == 9500 else kit.crate(), x, y, yaw, radius=60, block=36)
    for x, y in ((420, 10500), (2600, 10150), (250, 11500)):
        put(kit.barrel(), x, y, x % 90, radius=45, block=36)
    dead(s, planter, (700, 10050, 50, 0), (950, 10600, 200, 1), (250, 11050, 300, 3), (2200, 10900, 130, 2), (2700, 11700, 40, 0), (1500, 11950, 100, 1))
    # The farm: what stands of its house, and the well
    p = s.part("Farm")
    random.seed(73)
    kit.wall(p, (1780, 10650), (1780, 11380), 250, 50, -15, ruin=0.5)
    kit.wall(p, (1780, 10650), (1260, 10650), 220, 50, -15, ruin=0.8)
    kit.wall(p, (1780, 11380), (1500, 11380), 190, 50, -15, ruin=0.4)
    for a, b in (((1760, 10700, 240), (1300, 11150, 14)), ((1750, 11300, 210), (1450, 10800, 20)), ((1700, 11000, 150), (1250, 11350, 10))):
        p.add(shapes.tube([a, b], [16, 14], 6), "wood_planks", tint=(0.4, 0.36, 0.38))
    s.effect("flame", (1560, 10950, 30), 120, FLAME)
    s.light((1480, 10950, 150), FIRE, 22, 900, 0.3, True)
    put(forest.well(), 1350, 11150, 0, radius=130)
    put(forest.flayed_rack(), 1200, 10850, 10, radius=90)
    put(forest.hanging_tree(5, 720, 3), 3350, 10900, radius=200)
    shrine(s, planter, 2750, 12250, 50, 3)
    planter.lamp(250, 9850, 60, 1, candelas=10)
    planter.lamp(2900, 10900, 200, 2, candelas=10)
    planter.lamp(600, 12150, 20, 1, candelas=10)
    moon(s, 600, 10900, 16, 1100)
    moon(s, 2500, 10400, 16, 1100)
    blood(s, [(710, 10060, 250), (950, 10610, 220), (2210, 10910, 230), (1500, 11960, 240), (1500, 9480, 260), (350, 10200, 200)])


def scaffold(s, planter):
    """Where those were brought who still lived. The wheel on its mast is seen from the chapel."""
    put = planter.stand
    put(siege.gallows_mast(1, 640), 2850, 14000, 0, radius=260, block=80)
    s.light((2550, 14000, 260), CRIMSON, 28, 1200, 0.1, True)
    s.light((2700, 13900, 660), CRIMSON, 12, 900)
    put(siege.scaffold(), 2700, 13350, 0, radius=330, block=(150, 170))
    for x, y in ((1900, 14100), (2600, 14720)):
        put(siege.stocks(1 + x % 2), x, y, 14, radius=180, block=(50, 150))
    for i, y in enumerate((13250, 13450, 13650, 13850, 14050, 14250)):
        put(forest.impaled(1 + i % 5), 3180, y, i * 9 - 22, radius=50, block=16)
    put(siege.torch(), 2250, 13700, 0, radius=45, block=20)
    s.effect("flame", (2246, 13700, 150), 95, FLAME)
    s.light((2200, 13700, 210), FIRE, 13, 700, 0.3)
    put(forest.body_heap(2), 250, 13650, 150, radius=150, block=(80, 90))
    put(siege.banner_pole(2, siege.HELD, 430), 1650, 14900, 0, radius=70, block=16)
    put(siege.banner_pole(3, siege.HELD, 400), 60, 14700, 12, radius=70, block=16)
    dead(s, planter, (1900, 13450, 20, 2), (2300, 14150, 250, 0), (500, 14300, 80, 3), (1500, 13250, 300, 1))
    milestone(s, planter, 1480, 15500, -8)
    shrine(s, planter, 250, 15500, -10, 1)
    planter.lamp(350, 13200, 40, 1, candelas=10)
    planter.lamp(1420, 16100, -20, 2, candelas=10)
    planter.lamp(150, 16450, 30, 1, candelas=9)
    moon(s, 900, 13900, 16, 1150)
    moon(s, 2000, 13800, 15, 1100)
    moon(s, 800, 16000, 15, 1000)
    blood(s, [(2600, 13980, 380), (2700, 13420, 320), (2050, 14380, 260), (1910, 13460, 220), (300, 13700, 260), (500, 14310, 190)])


def trees(s, planter):
    rng = planter.rng
    pines, burnt = [kit.pine(11, 640), kit.pine(12, 780)], [forest.bare_tree(1, 520, True), forest.bare_tree(2, 600, True)]
    bare, red = [forest.bare_tree(3, 560), forest.bare_tree(4, 660)], [forest.red_tree(1, 560), forest.red_tree(2, 680), forest.red_tree(3, 480)]

    def thick(x, y):
        # The wood is above the road on the screen. Below it the land is open, with single dead trunks
        return 0.9 if x > 900 else 0.4

    def kind(x, y, dice):
        near_chapel = 5800 < y < 9200
        if near_chapel:
            return (rng.choice(burnt), 105, 560, 120, 200) if dice < 0.75 else (rng.choice(bare), 110, 620, 140, 200)
        if x < 600:
            return (rng.choice(bare), 110, 620, 140, 200) if dice < 0.6 else (rng.choice(burnt), 105, 560, 120, 200)
        if dice < 0.22:
            return rng.choice(red), 135, 680, 230, 180
        if dice < 0.4:
            return rng.choice(bare), 110, 620, 140, 200
        return rng.choice(pines), 120, 780, 130, 0

    openwood.islands(s, "wildsroad", planter, 83, kind, paved)
    openwood.plant(s, "wildsroad", planter, 73, kind, landmarks=[(wonders.sword_of_the_king, -300, 6700, 420), (wonders.great_mother, 4300, 10200, 620), (wonders.burning_beacon, 4600, 6250, 420)])
    wilds.woods(s, planter, BOX, thick, kind, 9000)
    # In the islands between the ways
    for x, y in ((1250, 6650), (1650, 12900), (900, 9550), (2200, 8980), (1900, 5350), (2000, 1950)):
        planter.put(rng.choice(burnt), x, y, 90, rng.uniform(0, 360), 0.8)


def build():
    random.seed(2211)
    s = Stage()
    planter = wilds.Planter(s, FIELD, 13)
    wilds.land(s, FIELD, BOX, ROAD)
    wilds.borders(s, FIELD, BOX)
    for place in (pilgrim_cross, stakes_field, bend, chapel, carts, scaffold):
        place(s, planter)
    # Watchfires, the chest and the shrine are placed by the game: nothing grows through them
    planter.taken += [(800, 2200, 150), (800, 14800, 150), (3650, 8600, 120), (2800, 7400, 120)]
    trees(s, planter)
    wilds.hedges(s, planter, BOX, 13000)
    for x, y in ((-700, 1500), (-800, 6000), (4300, 4800), (-700, 10500), (4200, 12500), (-600, 15200)):
        s.effect("mist", (x, y, ground(x, y) + 120), 700, (0.3, 0.38, 0.6))
    wilds.thin_lights(s, CLEARINGS + openwood.floors("wildsroad"))
    wilds.kit_ground.hang(s)
    wilds.growth(s, FIELD, BOX, 43, paved)
    openwood.lift(s, "wildsroad")
    return s
