"""The drowned fields, the wild land between the Blackwood and the Red Ford. Plain Python, no bpy.

+X is up the screen, +Y is right. The forest thins out towards the river of blood. On the near bank lie flooded meadows, the
huts of the fishers and the toll post; the old stone bridge has fallen in and is crossed on what is left of it, or by the
stones of the old ford further back. On the far bank the toll road climbs to the pilgrims' road.
"""

import math
import random

import blackwood as wood
import kit
import kit_forest as forest
import kit_river as river
import kit_wilds as wilds
import kit_wonders as wonders
import openwood
import redford
import rpg_mesh as shapes
from courtyard import Stage
from kit_wilds import CRIMSON, FIRE, FLAME, LAMP, MOON, WATER_Z, blood, fire, moon

CAMERA = dict(wilds.CAMERA)
MATERIALS = {"steps": ["BoulderOld"]}  # All of its surfaces are those of the Blackwood, the Red Ford and the Gallows Gate
ENCOUNTER = {}
BOX = (2900, -100, 13600, 6300)

CLEARINGS = wilds.PLACES["wildsford"]["floors"]


def __getattr__(name):
    """FLOORS are the clearings and the open forest around them, made when asked for."""
    if name == "FLOORS":
        return CLEARINGS + openwood.floors("wildsford")
    raise AttributeError(name)


WAYS = [("path", 185, [(6250, 1520), (6850, 1590), (7400, 1500), (7950, 1520)]),
        ("path", 180, [(6250, 2850), (6780, 2855), (7000, 2970), (7230, 2965), (7450, 2860), (7950, 2855)])]
RIVER = [(430, [(7000, -900), (6950, 900), (6900, 2300), (7200, 3300), (7440, 3860)]), (610, [(7440, 3860), (6890, 5960), (6300, 7310), (5970, 8360)])]
POOLS = [("room", 4530, 1830, 5370, 2420, 280), ("path", 240, [(4820, 3600), (5080, 3940)]), ("round", 9620, 2520, 330)]
ROAD = [([(5500, -400), (5520, 700), (5750, 1500), (5950, 2300), (6150, 2850), (6350, 2855)], 105),
        ([(5950, 2500), (5900, 3700), (5650, 4700), (5490, 5300), (5490, 6400)], 85),
        ([(7800, 2855), (8400, 3100), (9200, 3750), (10300, 3750), (10900, 3100), (11700, 2900), (12500, 3700), (12800, 4700), (12800, 6200)], 125)]

FIELD = wilds.Field("wildsford", WAYS, RIVER, POOLS, [(wood, 0, 11700), (redford, -3740, -6860)], water_from=780)
edge, ground = FIELD.edge, FIELD.ground

LOOK = {"Exposure": 0.72, "Fill": 1.5, "Moon": 5.0, "MoonPitch": -51, "MoonYaw": 128, "MoonColor": [0.54, 0.72, 1.0], "Sky": 5.3,
        "Haze": 0.009, "HazeColor": [0.018, 0.022, 0.042], "MoonShafts": 2.8, "LightShafts": 5.0, "Lamps": 1.9,
        "Bloom": 1.7, "LensFlare": 0.2, "Vignette": 0.55, "Halos": 1.5, "Motes": 1.4, "MoteColor": [0.6, 1.0, 0.55],
        "Life": [{"Kind": "Mist", "Count": 26}, {"Kind": "Fireflies", "Count": 56, "Color": [0.5, 1.0, 0.65]}, {"Kind": "Leaves", "Count": 10}, {"Kind": "Ash", "Count": 10, "Opacity": 0.7}],
        **openwood.CALM, "MoonColor": [1.0, 0.68, 0.4]}


def paved(x, y):
    return 1 - wilds.smooth(-30, 90, min(wilds._line(x, y, points) - half for points, half in ROAD))


def timber(s, name):
    return next((p for p in s.parts if p.name == name), None) or s.part(name)


def bridge(s, planter):
    """The fallen bridge: two stubs on their piers, the middle in the river, and the saints that watched it."""
    s.put(wilds.span(1, 520, 370, True, 1), (6590, 2855, 0), 0)
    s.put(wilds.span(2, 520, 370, True, -1), (7560, 2855, 0), 0)
    s.put(wilds.fallen_span(1, 330, 270), (6975, 2945, -1), 7)
    s.put(wilds.fallen_span(2, 310, 240), (7230, 2975, -3), -9)
    # The parapet walls in the middle of the water: nobody walks off what is left of the deck
    for x, y, z, yaw, tilt in ((6900, 2600, -90, 20, 24), (7120, 3330, -104, -34, -30), (7280, 2560, -88, 63, 18)):
        p = timber(s, "Rubble")
        p.add(kit.stone(190, 62, 120), "wall_brick", (x, y, z), (tilt, tilt * 0.4, yaw))
        p.add(shapes.rock(70, 84, 60, x, 0.22, 7, 5), "cliff_rock", (x - 80, y + 90, -106))
    # The broken ribs of the middle arch reach out over the gap, and the parapet ends in tall stones on either side of it
    p = timber(s, "Rubble")
    for end, way in ((6850, 1), (7300, -1)):
        for y in (2650, 3170 if way > 0 else 3190):
            for k in range(4 if way > 0 else 3):
                a = math.radians(16 + 17 * k)
                p.add(kit.stone(78, 54, 46), "wall_trim", (end + way * (10 + 190 * math.sin(a)), y, -205 + 235 * (1 - math.cos(a)) + 30 * k), (0, -way * math.degrees(a), 0))
            p.add(kit.stone(64, 58, 170), "wall_brick", (end - way * 40, y, 40), (0, way * 7, 0))
            p.add(kit.stone(76, 70, 30), "wall_trim", (end - way * 52, y, 138), (random.uniform(-14, 14), way * 11, 20))
    s.light((7080, 2900, 300), MOON, 30, 700)
    for x, y, seed, high, candelas in ((6230, 2560, 1, 460, 9), (7900, 3220, 2, 380, 7)):
        planter.stand(wilds.saint(seed, high), x, y, 0, radius=90, block=46)
        s.light((x - 70, y, ground(x, y) + high - 180), LAMP, candelas, 620, 0.15, seed == 1)
    # One who stood alone, on a pier that has no bridge any more
    p = timber(s, "Rubble")
    p.add(kit.stone(150, 170, 230), "wall_brick", (7040, 3420, -150), (0, 0, 8))
    s.put(wilds.saint(3, 430), (7040, 3420, -36), 12)
    s.light((6960, 3415, 200), CRIMSON, 9, 700)
    # Down there: the river and what it carries
    for i, (x, y, yaw) in enumerate(((6850, 2380, 40), (7330, 3260, 150), (6780, 3620, 250), (7000, 1980, 80), (7200, 4500, 20))):
        s.put(forest.corpse(i % 4), (x, y, WATER_Z - 5), yaw, 1.05)
    for x, y in ((7050, 2200), (7100, 3900)):
        s.light((x, y, 70), CRIMSON, 42, 1400)


def toll(s, planter):
    """The toll post at the head of the bridge. Whoever could not pay is still here."""
    put = planter.stand
    put(wilds.toll_tower(), 6570, 3540, 0, radius=240, block=150, z=-6)
    s.light((6330, 3730, 360), LAMP, 20, 1100, 0.14, True)
    s.light((6400, 3540, 420), FIRE, 6, 500, 0.2)
    # The barrier, raised for good
    p = timber(s, "TollBar")
    for y in (2655, 3085):
        p.add(shapes.box(30, 30, 190, 0.08), "wood_planks", (6440, y, 85), tint=forest.OLD_WOOD)
    p.add(shapes.tube([(6440, 3085, 160), (6440, 2760, 390)], [13, 9], 6), "wood_planks", tint=forest.OLD_WOOD)
    s.block(6420, 6460, 3065, 3105)
    s.block(6420, 6460, 2635, 2675)
    put(kit.gibbet(), 6240, 3780, 150, radius=90, block=34)
    put(forest.signpost(), 6450, 2500, 0, radius=50, block=16)
    put(kit.barrel(), 6440, 3180, 20, radius=45, block=34)
    put(kit.crate(), 6450, 3080, 35, radius=50, block=38)
    for x, y, yaw, kind in ((6050, 3420, 40, 1), (6120, 2400, 250, 3)):
        put(forest.corpse(kind), x, y, yaw)
    put(forest.impaled(2), 6330, 3900, -10, radius=45, block=14)
    put(forest.impaled(5), 6350, 4020, 8, radius=45)
    blood(s, [(6060, 3420, 220), (6130, 2420, 200), (6250, 3640, 190), (6000, 3000, 140)])


def hamlet(s, planter):
    """The huts of the fishers on their stilts, the nets, and the boats that nobody takes out."""
    put = planter.stand
    for x, y, yaw, seed in ((6600, 4330, 2, 1), (6530, 5060, -6, 2)):
        put(river.hut(seed, length=320, span=250), x, y, yaw, radius=260, block=(150, 170), z=12)
        s.light((x - 190, y - 40, 130), LAMP, 10, 650, 0.2, seed == 1)
    put(river.net_catch(3, 320), 6560, 2180, -15, radius=130, block=40, z=-20)
    for x, y, yaw, seed in ((6200, 4750, 10, 1), (4050, 5080, 84, 2), (4700, 5110, 96, 3), (6470, 1950, -14, 4)):
        put(river.drying_rack(seed), x, y, yaw, radius=130, block=(28, 110) if abs(yaw) < 45 else (110, 28))
    put(river.boat(1, "ashore"), 6250, 5180, 78, radius=220, block=(180, 60))
    put(river.boat(2, "ashore", 380), 6520, 1900, -24, radius=200, z=-18)
    put(river.boat(4, "afloat", 360), 6680, 5560, 20, radius=180, z=WATER_Z)
    # The fishers' last fire, with the meal still over it
    fire(s, 5000, 4700, forest.campfire(), 140, 26)
    planter.taken.append((5000, 4700, 90))
    for x, y, yaw, kind in ((4860, 4560, 40, 0), (5180, 4820, 210, 2), (4640, 4880, 300, 1)):
        put(forest.corpse(kind), x, y, yaw)
    for x, y in ((4000, 5060), (4080, 5140), (6180, 4960)):
        put(kit.barrel(), x, y, (x + y) % 90, radius=45, block=34)
    for x, y, yaw in ((4330, 5120, 12), (6150, 4080, 40)):
        put(kit.crate(), x, y, yaw, radius=55, block=40)
    planter.lamp(6300, 4600, 0, 2, candelas=10)
    planter.lamp(5640, 5300, 20, 1, candelas=8)
    blood(s, [(4880, 4560, 230), (5160, 4830, 200), (4660, 4880, 190), (5300, 5180, 150)])


def meadows(s, planter):
    """The flooded fields: fences that stand in the red water, a roof, a boat that drifted in, and hands."""
    put = planter.stand
    s.put(river.roof_wreck(2), (4980, 2120, -20), 24, 0.9)
    s.put(river.boat(5, "afloat", 330), (4860, 3720, -30), 38)
    for i, (x, y) in enumerate(((4620, 1950), (4660, 2260), (5310, 2000), (4640, 3480), (5230, 3800), (5140, 4060))):
        s.put(river.mooring(1 + i % 2, 60 + 14 * (i % 3)), (x, y, -30), i * 40, 0.9)
    s.put(river.reaching(1), (5200, 2300, 0), 30)
    s.put(river.reaching(2), (4780, 3520, 0), 210)
    for x, y, yaw in ((4820, 2330, 90), (5060, 3600, 10)):
        s.put(forest.corpse(2), (x, y, -30), yaw)
    for x, y, yaw in ((4200, 1880, 6), (4200, 2300, -4), (4050, 900, 88), (4520, 820, 94), (4990, 860, 86)):
        put(forest.palisade(1 + (x + y) % 2), x, y, yaw, 0.72, radius=100, block=(20, 100) if abs(yaw) < 45 else (100, 20))
    put(forest.well(), 3620, 2950, 0, radius=130, block=84)
    put(forest.cart(), 4370, 3500, 20, radius=180, block=(70, 130))
    for x, y, yaw, kind in ((4230, 3520, 130, 3), (5900, 1050, 20, 0), (3750, 1980, 260, 1)):
        put(forest.corpse(kind), x, y, yaw)
    put(forest.body_heap(2), 3780, 3300, 160, radius=140, block=70)
    for x, y in ((4950, 2150), (4900, 3780), (3900, 2500)):
        s.effect("mist", (x, y, 60), 560, (0.34, 0.3, 0.46))
    moon(s, 4100, 2200, 15, 1000)
    moon(s, 4950, 2900, 17, 1150)
    moon(s, 4700, 4750, 12, 1000)
    planter.lamp(5300, 1000, 0, 1, candelas=9)
    blood(s, [(4240, 3540, 220), (3750, 1990, 190), (5900, 1060, 200), (3800, 3280, 260)])


def nook(s, planter):
    """A corner behind the reeds, where somebody hid their boat and did not get away."""
    put = planter.stand
    put(river.boat(6, "ashore", 340), 3380, 4080, 14, radius=150, block=(50, 130))
    put(forest.corpse(0), 3120, 4300, 300)
    put(kit.crate(), 3000, 4000, 18, radius=55, block=40)
    put(forest.cairn(1), 2960, 4380, 60, radius=80, block=40)
    s.light((3080, 4200, 110), forest_glow(), 7, 520, 0.2)
    blood(s, [(3130, 4290, 180)])


def forest_glow():
    return (0.16, 1.0, 0.34)


def ford(s, planter):
    """The old ford: flat stones just over the water, and posts that show the way."""
    stones = [river.step_stone(1, 128), river.step_stone(2, 112), river.step_stone(3, 98)]
    rng = random.Random(21)
    for i, x in enumerate(range(6350, 7900, 170)):
        y = 1520 + 60 * math.sin((x - 6250) / 520) + rng.uniform(-28, 28)
        s.put(stones[i % 3], (x, y, 0), rng.uniform(0, 360), rng.uniform(1.0, 1.15))
        s.put(stones[(i + 1) % 3], (x + 60, y + rng.choice((-1, 1)) * rng.uniform(105, 135), -8), rng.uniform(0, 360), 0.72)
    for x, y in ((6480, 1300), (6900, 1370), (7420, 1290), (6700, 1810), (7250, 1760)):
        s.put(river.mooring(2, 90), (x, y, -40), x % 360)
    planter.lamp(6340, 1300, 20, 1, candelas=10)
    planter.lamp(7920, 1760, 200, 2, candelas=10)
    # The weir above: rocks across the river, over which it falls from the deeper bed by the Blackwood
    p = timber(s, "Weir")
    for i in range(20):
        x = 6420 + i * 62 + rng.uniform(-25, 25)
        p.add(shapes.rock(rng.uniform(70, 125), rng.uniform(75, 140), rng.uniform(80, 130), 400 + i, 0.24, 8, 6), "cliff_rock", (x, 790 + rng.uniform(-60, 60), rng.uniform(-150, -100)), (0, 0, rng.uniform(0, 360)))
        if i % 3 == 0:
            p.add(shapes.rock(90, 130, 190, 500 + i, 0.2, 8, 6), "cliff_rock", (x + 20, 700, -300), (0, 0, rng.uniform(0, 360)))
    for x, y in ((6800, 720), (7200, 760)):
        s.effect("mist", (x, y, -60), 420, (0.62, 0.22, 0.3))


def far_bank(s, planter):
    put = planter.stand
    # The drowned orchard in the middle, and the great tree where the toll was taken in the end
    put(forest.hanging_tree(6, 760, 3), 10150, 2250, radius=240, block=80)
    s.light((9900, 2250, 240), CRIMSON, 24, 1100, 0.1, True)
    for i, (x, y) in enumerate(((9050, 2180), (9100, 2860), (10080, 2900), (9600, 3000), (9420, 2090))):
        put(forest.bare_tree(11 + i % 3, 380), x, y, i * 71, radius=90, block=30)
    for x, y, yaw in ((9030, 2520, 0), (10190, 2640, 8)):
        put(forest.palisade(2), x, y, yaw, 0.8, radius=110, block=(20, 100))
    for i, (x, y) in enumerate(((9520, 2430), (9780, 2620))):
        s.put(forest.corpse(i * 2), (x, y, -30), i * 130)
    s.effect("mist", (9600, 2500, 60), 640, (0.28, 0.4, 0.5))
    # Where the bridge was held: sharpened logs towards the water, and those who tried
    for y in (2230, 3620, 4150):
        put(wilds_stakes(1 + y % 2), 7840, y, 0, radius=140, block=(40, 120))
    for x, y, yaw, kind in ((8100, 2500, 30, 0), (8250, 3500, 200, 1), (8600, 1700, 310, 3)):
        put(forest.corpse(kind), x, y, yaw)
    put(forest.flayed_rack(), 8700, 4480, 20, radius=90, block=30)
    put(wagon(2, "burnt"), 8650, 1150, 58, radius=200, block=(140, 90))
    s.effect("smoke", (8650, 1150, 170), 180, (0.4, 0.36, 0.42))
    s.light((8560, 1150, 100), FIRE, 10, 620, 0.35)
    put(wilds.wayside(1), 9300, 4480, 70, radius=100, block=46)
    s.light((9240, 4420, 110), LAMP, 5, 420, 0.25)
    put(forest.milestone(), 10600, 4470, 20, 1.3, radius=70, block=40)
    planter.lamp(8880, 2600, 30, 1, candelas=10)
    planter.lamp(10650, 4550, -20, 2, candelas=10)
    moon(s, 8500, 2300, 16, 1100)
    moon(s, 8500, 4000, 16, 1100)
    moon(s, 10500, 1500, 14, 1000)
    moon(s, 10200, 3850, 16, 1100)
    blood(s, [(8110, 2500, 220), (8260, 3510, 200), (8610, 1710, 190), (10150, 2150, 320)])


def hollow(s, planter):
    """Behind the red trees somebody buried what they could not carry."""
    put = planter.stand
    put(forest.cairn(2), 11720, 760, 70, radius=80, block=40)
    put(forest.cairn(1), 11750, 950, 95, radius=80, block=40)
    put(forest.corpse(3), 11550, 720, 150)
    for x, y, seed in ((11050, 380, 1), (11550, 360, 2), (12050, 700, 3), (12060, 1150, 2), (11600, 1520, 1)):
        put(forest.red_tree(seed, 520), x, y, (x + y) % 40 - 20, radius=130)
    s.put(kit.candles(2), (11660, 860, 0), 0, 1.2)
    s.light((11600, 860, 80), LAMP, 6, 450, 0.25)


def toll_road(s, planter):
    put = planter.stand
    put(forest.cart(), 11500, 2330, -34, radius=190, block=(80, 130))
    for x, y, yaw, kind in ((11300, 2500, 100, 2), (11750, 2450, 330, 1)):
        put(forest.corpse(kind), x, y, yaw)
    put(wilds.wayside(2), 12900, 2250, -20, radius=100, block=46)
    s.light((12830, 2260, 110), LAMP, 6, 450, 0.25)
    put(forest.milestone(), 12900, 3450, -10, 1.3, radius=70, block=40)
    for i, (x, y) in enumerate(((12080, 4100), (12100, 4300), (12060, 4500), (12090, 4700))):
        put(forest.impaled(i + 1), x, y, i * 11 - 16, radius=45, block=14)
    put(forest.hanging_tree(2, 640, 3), 13780, 4350, radius=180)
    put(forest.barricade(2), 13450, 5300, 10, radius=110, block=(40, 90))
    planter.lamp(11350, 3650, 60, 1, candelas=10)
    planter.lamp(13350, 5700, -40, 2, candelas=10)
    moon(s, 12000, 2800, 18, 1200)
    moon(s, 12800, 4800, 16, 1150)
    blood(s, [(11320, 2510, 240), (11760, 2460, 210), (12150, 4420, 260), (12800, 5300, 170)])


def wilds_stakes(seed):
    import kit_siege
    return kit_siege.stakes(seed, 240)


def wagon(seed, state):
    import kit_siege
    return kit_siege.wagon(seed, state)


def trees(s, planter):
    rng = planter.rng
    pines, burnt = [kit.pine(11, 640), kit.pine(12, 780)], [forest.bare_tree(1, 520, True), forest.bare_tree(2, 600, True)]
    bare = [forest.bare_tree(3, 560), forest.bare_tree(4, 660)]

    def thick(x, y):
        # The Blackwood ends here: dense at its side and down the screen, and little but dead trunks by the water
        forest_side = 1 - wilds.smooth(700, 3200, y)
        away = wilds.smooth(0, 700, abs(FIELD.water(x, y)))
        return (0.22 + 0.78 * max(forest_side, 1 - wilds.smooth(2600, 4400, x))) * away if x < 7500 else 0.45 * away

    def kind(x, y, dice):
        near_forest = x < 7000 and y < 2600
        if near_forest and dice < 0.6:
            return rng.choice(pines), 120, 780, 130, 0
        if dice < 0.68:
            return rng.choice(bare), 110, 620, 140, 200
        if dice < 0.86:
            return rng.choice(burnt), 105, 560, 120, 200
        return rng.choice(pines), 120, 780, 130, 0

    def inner(x, y, dice):
        tree, radius, tall, half, low = kind(x, y, dice)
        return tree, radius + 20, tall, half, low

    openwood.islands(s, "wildsford", planter, 82, inner, paved)
    openwood.plant(s, "wildsford", planter, 72, inner, landmarks=[(wonders.lantern_willow, 2900, 900, 620), (wonders.burning_beacon, 14600, 5800, 420)])
    wilds.woods(s, planter, BOX, thick, kind, 9000)


def build():
    random.seed(1170)
    s = Stage()
    planter = wilds.Planter(s, FIELD, 12)
    wilds.land(s, FIELD, BOX, ROAD)
    wilds.borders(s, FIELD, BOX)
    for place in (bridge, toll, hamlet, meadows, nook, ford, far_bank, hollow, toll_road):
        place(s, planter)
    # Watchfires and the chest are placed by the game: nothing grows through them
    planter.taken += [(6000, 2600, 150), (12800, 2800, 150), (11400, 1000, 120)]
    trees(s, planter)
    wilds.rim(s, planter, FIELD.pool, (4200, 1600, 5700, 4300), 500, 5)
    wilds.rim(s, planter, FIELD.water, (6200, 900, 8100, 6000), 1500, 6)
    wilds.rim(s, planter, FIELD.pool, (9200, 2100, 10100, 2900), 220, 7)
    wilds.hedges(s, planter, BOX, 9000)
    for x, y in ((2600, 600), (2500, 2600), (3000, 5600), (9000, -100), (13000, 1200)):
        s.effect("mist", (x, y, ground(x, y) + 120), 700, (0.3, 0.38, 0.6))
    wilds.thin_lights(s, CLEARINGS + openwood.floors("wildsford"))
    wilds.kit_ground.hang(s)
    wilds.growth(s, FIELD, BOX, 41, paved)
    openwood.lift(s, "wildsford")
    return s
