"""Below the gallows, the bare hill of execution between the Red Ford, the old road, the Gallows Gate and the wall. Plain Python, no bpy.

+X is up the screen, +Y is right. The forest ends here. Whoever the castle wanted to be seen was put to death on this hill: a
pit of the dead that nobody finished filling, the mound of the wheels, the frame of cages over the old road, and the camp of
those who came to end it, with their great engine still loaded. Behind a screen of dead trees the hangman kept his share.
"""

import math
import random

import gallowsgate as gate
import kit
import openwood
import kit_forest as forest
import kit_siege as siege
import kit_wilds as wilds
import kit_wonders as wonders
import redford
import rpg_mesh as shapes
from courtyard import Stage
from kit_wilds import CRIMSON, FIRE, FLAME, LAMP, blood, moon

CAMERA = dict(wilds.CAMERA)
MATERIALS = {"steps": ["BoulderOld"]}  # All of its surfaces are those of the Blackwood, the Red Ford and the Gallows Gate
ENCOUNTER = {}
BOX = (-300, -100, 8700, 6200)
CLEARINGS = wilds.PLACES["wildshill"]["floors"]


def __getattr__(name):
    """FLOORS are the clearings and the open forest around them, made when asked for."""
    if name == "FLOORS":
        return CLEARINGS + openwood.floors("wildshill")
    raise AttributeError(name)

ROAD = [([(1180, -500), (1200, 700), (1500, 1800), (2300, 2300), (3300, 2600), (4400, 2250), (5300, 2250), (6000, 2800), (6900, 3000), (7800, 3100), (8000, 4300), (7600, 5000), (7800, 6600)], 105),
        ([(2300, 2300), (1300, 2700), (850, 3600), (1000, 4600), (1200, 5400), (1190, 6700)], 80),
        ([(4600, -500), (4800, 700), (4600, 1600), (4400, 2250)], 100)]
# The graves that nobody filled: (depth, shape)
PITS = [(-110, ("room", 1330, 3070, 2080, 4120, 220)), (-80, ("room", 6180, 3760, 6850, 4420, 200)), (-80, ("room", 2250, 420, 3000, 1500, 240))]

FIELD = wilds.Field("wildshill", others=[(redford, 4260, 15700), (gate, -1190, -6860)], pits=PITS)
edge, ground = FIELD.edge, FIELD.ground

LOOK = {"Exposure": 0.8, "Fill": 1.75, "Moon": 5.8, "MoonPitch": -50, "MoonYaw": 128, "MoonColor": [0.58, 0.74, 1.0], "Sky": 5.8,
        "Haze": 0.007, "HazeColor": [0.03, 0.022, 0.034], "MoonShafts": 2.4, "LightShafts": 5.0, "Lamps": 1.9,
        "Bloom": 1.7, "LensFlare": 0.2, "Vignette": 0.5, "Halos": 1.5, "Motes": 1.1, "MoteColor": [1.0, 0.7, 0.45], "Crows": 2.6,
        "Wind": [40.0, 22.0, 0.0],
        "Life": [{"Kind": "Mist", "Count": 12}, {"Kind": "Ash", "Count": 36}, {"Kind": "Leaves", "Count": 8}],
        **openwood.CALM, "MoonColor": [1.0, 0.58, 0.3]}


def bare(x, y):
    """Trodden earth on the old road and around the graves, pale grass beyond."""
    return "rutted_mud" if paved(x, y) > 0.3 or FIELD.pit(x, y) < 260 else "forest_floor"


def paved(x, y):
    return 1 - wilds.smooth(-30, 90, min(wilds._line(x, y, points) - half for points, half in ROAD))


def part(s, name):
    return next((p for p in s.parts if p.name == name), None) or s.part(name)


def dead(s, planter, *rows):
    for x, y, yaw, kind in rows:
        planter.stand(forest.corpse(kind), x, y, yaw)


def torch(s, planter, x, y, candelas=16, shadows=False):
    planter.stand(siege.torch(), x, y, (x + y) % 90, radius=45, block=20 if edge(x, y) < 0 else 0)
    z = ground(x, y)
    s.effect("flame", (x - 4, y, z + 150), 100, FLAME)
    s.light((x - 50, y, z + 210), FIRE, candelas, 820, 0.3, shadows)


def graves(s, planter):
    """The great pit in the middle of the field, and what lies around it. Nobody walks into it."""
    rng = random.Random(81)
    # Down in it
    for i in range(24):
        x, y = rng.uniform(1440, 1980), rng.uniform(3180, 4000)
        s.put(forest.corpse(i % 4), (x, y, ground(x, y) + 4 + (i % 3) * 16), rng.uniform(0, 360), rng.uniform(1.0, 1.15))
    for x, y, yaw, kind in ((1560, 3350, 30, 1), (1840, 3750, 200, 2), (1600, 3900, 110, 2)):
        s.put(forest.body_heap(kind), (x, y, ground(x, y) + 4), yaw)
    for x, y in ((1480, 3620), (1950, 3300)):
        s.put(wilds_reaching(1 + x % 2), (x, y, ground(x, y) + 70), x % 360)
    # What was dug out lies along the far and the near side
    for x, y, yaw, seed in ((2210, 3350, 4, 1), (2230, 3950, -8, 2), (1160, 3900, 12, 3)):
        s.put(wilds.grave_earth(seed), (x, y, ground(x, y) - 6), yaw, 0.9)
        planter.taken.append((x, y, 150))
    for x, y, yaw in ((1200, 3120, 70), (2180, 4190, -35)):
        planter.stand(siege.pillory(1 + x % 2), x, y, yaw, 0.8, radius=80)
    # Spoil heaps and the posts that were to mark them, close along the rim
    for x, y, yaw, seed in ((2200, 3700, 86, 7), (1180, 3380, 96, 8), (2160, 3080, 40, 9)):
        s.put(wilds.grave_earth(seed), (x, y, ground(x, y) - 12), yaw, 0.7)
    p = part(s, "Markers")
    for x, y in ((1230, 3220), (1200, 3660), (1260, 4080), (2160, 3480), (2120, 3860)):
        z, lean = ground(x, y), rng.uniform(-12, 12)
        p.add(shapes.box(12, 12, 110, 0.1), "wood_planks", (x, y, z + 45), (lean, 0, 0), tint=forest.OLD_WOOD)
        p.add(shapes.box(12, 66, 11, 0.1), "wood_planks", (x, y - lean * 0.9, z + 74), (lean, 0, 0), tint=forest.OLD_WOOD)
    for x, y in ((1300, 3540), (2120, 3600)):
        s.put(kit.candles(2), (x, y, ground(x, y)), x % 90, 1.2)
    s.effect("mist", (1700, 3600, -60), 520, (0.46, 0.5, 0.36))
    s.light((1600, 3580, 190), (0.34, 0.9, 0.42), 20, 900, 0.1)
    torch(s, planter, 1230, 2960, 18, True)
    torch(s, planter, 2170, 4130, 14)

    # The second one, beside the climb, and a small one by the way in
    for x0, y0, x1, y1, n in ((6300, 3880, 6750, 4300, 9), (2420, 600, 2850, 1320, 8)):
        for i in range(n):
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
            s.put(forest.corpse(i % 4), (x, y, ground(x, y) - 2), rng.uniform(0, 360))
    for x, y, yaw, seed in ((6100, 4200, 80, 4), (7000, 4050, 96, 5), (3150, 900, -6, 6)):
        s.put(wilds.grave_earth(seed), (x, y, ground(x, y) - 8), yaw, 0.85)
        planter.taken.append((x, y, 150))
    blood(s, [(1230, 3500, 260), (2160, 3650, 240), (1700, 4200, 220), (2100, 950, 230)])


def wilds_reaching(seed):
    import kit_river
    return kit_river.reaching(seed)


def wheels(s, planter):
    """The mound of the wheels, in the middle of the crossroads: the way goes around it, and every eye goes up."""
    p = part(s, "Mound")
    rng = random.Random(82)
    for i in range(34):
        a, r = rng.uniform(0, math.tau), math.sqrt(rng.random())
        x, y = 5100 + math.cos(a) * r * 300, 2940 + math.sin(a) * r * 320
        p.add(shapes.rock(rng.uniform(60, 130), rng.uniform(60, 130), rng.uniform(40, 80) * (1.4 - r), i + 40, 0.22, 9, 6), "cliff_rock" if i % 3 else "rutted_mud", (x, y, 2), tint=(0.86, 0.8, 0.82))
    for x, y, seed, high, size in ((5160, 2950, 1, 640, 1.6), (4900, 2740, 2, 380, 1.0), (4920, 3180, 3, 440, 1.0), (5340, 3220, 4, 330, 0.9), (5340, 2660, 5, 300, 0.9)):
        s.put(wilds.wheel_mast(seed, high, size), (x, y, 30), seed * 23 % 50 - 25)
    planter.taken.append((5100, 2940, 420))
    s.block(4800, 5400, 2650, 3250)
    for i in range(9):
        x, y = 5100 + rng.uniform(-380, 380), 2940 + rng.uniform(-380, 380)
        kit.skull(p, (x, y, 24), 1.1, rng.uniform(0, 360), rng.uniform(-20, 20))
    s.light((4620, 2940, 420), CRIMSON, 34, 1250, 0.1, True)
    s.light((5100, 2900, 720), (0.6, 0.72, 1.0), 20, 900)
    s.effect("mist", (5100, 2940, 40), 600, (0.5, 0.24, 0.3))
    blood(s, [(4700, 2900, 340), (4750, 3250, 240), (5150, 3430, 220), (5050, 2480, 230)])
    # Two more stand by themselves, where the ways run past
    for x, y, seed, high in ((3600, 1500, 6, 400), (3650, 3650, 7, 360), (6700, 1850, 8, 450)):
        planter.stand(wilds.wheel_mast(seed, high), x, y, seed * 17 % 40 - 20, radius=110, block=20)


def cages(s, planter):
    """The frame of cages over the old road, seen from the crossroads and from the Red Ford side."""
    planter.stand(wilds.cage_frame(), 5560, 1250, 6, radius=380)
    planter.clear(5560, 1250, 420, 750)
    s.light((5200, 1250, 340), LAMP, 30, 1100, 0.14, True)
    s.light((5420, 1250, 700), (0.6, 0.72, 1.0), 16, 900)
    for x, y, yaw, kind in ((5320, 1000, 40, 1), (5380, 1560, 250, 0), (5800, 1300, 130, 3)):
        planter.stand(forest.corpse(kind), x, y, yaw)
    blood(s, [(5300, 1050, 260), (5350, 1500, 220), (5100, 1400, 240)])


def siege_camp(s, planter):
    """They came to stop it. Their great engine is still loaded."""
    put = planter.stand
    put(siege.trebuchet(1), 3420, 4700, -12, radius=400, block=(280, 170))
    planter.clear(3420, 4700, 300, 600)
    s.light((2980, 4650, 330), LAMP, 16, 900, 0.14)
    put(siege.catapult(2, "broken"), 3450, 3750, 60, radius=250)
    put(siege.catapult(3, "loaded"), 5000, 4550, -16, radius=250)
    put(siege.shot_pile(), 3300, 4500, 20, radius=130, block=90)
    put(forest.tent(1, "torn"), 3250, 5550, 150, 0.9, radius=200, block=(100, 140))
    put(forest.tent(2, "burnt"), 4300, 5500, 196, radius=200, block=(100, 140))
    put(siege.wagon(2, "burnt"), 4700, 3950, 70, 0.9, radius=210)
    s.effect("smoke", (4700, 3950, 150), 190, (0.4, 0.36, 0.42))
    s.light((4600, 3950, 100), FIRE, 10, 620, 0.35)
    put(siege.wagon(1, "covered"), 3000, 5850, -18, radius=220)
    for x, y, yaw in ((3150, 4850, 80), (4450, 4300, 110), (5600, 4600, 74)):
        put(siege.mantlet(1 + int(x) % 2), x, y, yaw, radius=130)
    for x, y, seed in ((2980, 4600, 1), (3600, 5350, 3), (4100, 4100, 2)):
        put(siege.banner_pole(seed, siege.CAME, 420), x, y, 4, radius=50, block=16 if edge(x, y) < 0 else 0)
    put(forest.campfire(False), 3050, 5150, 0, radius=90)
    s.effect("flame", (3050, 5150, 20), 110, FLAME)
    s.light((3000, 5150, 150), FIRE, 22, 950, 0.3, True)
    for x, y, yaw, kind in ((2900, 4950, 40, 0), (3400, 4200, 200, 2), (3700, 4200, 320, 1), (2650, 5250, 100, 3), (5300, 4300, 20, 1)):
        put(forest.corpse(kind), x, y, yaw)
    for x, y, yaw, seed in ((2850, 4150, 0, 1), (2700, 4850, 70, 2), (2300, 3150, 140, 3), (3950, 3450, 30, 1)):
        put(siege.litter(seed), x, y, yaw, radius=40)
    for x, y, yaw in ((2300, 4600, 10), (1900, 4900, -20), (3000, 3500, 0), (4300, 3700, 25)):
        s.put(siege.arrows(1 + int(x) % 3), (x, y, ground(x, y)), yaw)
    put(siege.shot(1), 1900, 5500, 0, 1.2, radius=90)
    put(siege.shot(2), 800, 1900, 40, radius=90, block=46)
    torch(s, planter, 2800, 4350, 14)
    blood(s, [(2920, 4960, 240), (3410, 4210, 210), (2650, 5200, 200), (2900, 4200, 230)])


def approaches(s, planter):
    """The ways in and out, each with its own sign."""
    put = planter.stand
    # Up from the Red Ford: a forest of stakes on either side, and a lamp
    rng = random.Random(83)
    for i, (x, y) in enumerate(((640, 350), (420, 620), (300, 1150), (1650, 250), (1850, 500), (1700, 120), (380, 1550))):
        put(forest.impaled(1 + i % 5), x, y, rng.uniform(-30, 30), rng.uniform(0.85, 1.15), radius=55)
    planter.lamp(900, 900, 30, 1, candelas=11)
    # Down to the Gallows Gate: the first of its gallows, and torches
    put(siege.gallows_arm(3, 430), 620, 5700, 0, radius=130)
    put(siege.gallows_triple(2, 470), 2250, 5850, 0, radius=240)
    s.light((2000, 5850, 300), CRIMSON, 14, 900)
    torch(s, planter, 1480, 5150, 15)
    # The road to the wall: banners of those who held it
    for x, y, seed in ((8750, 4550, 1), (8750, 5500, 2), (6800, 5600, 3)):
        put(siege.banner_pole(seed, siege.HELD, 460), x, y, 0, radius=60)
    put(forest.milestone(), 6900, 5450, -20, 1.35, radius=70, block=40 if edge(6900, 5450) < 0 else 0)
    torch(s, planter, 8700, 5900, 18)
    planter.lamp(7150, 4700, 20, 2, candelas=11)
    # From the old road: a wayside post, and what is left of a cart
    put(wilds.wayside(1), 3800, 350, 20, radius=100)
    s.light((3740, 340, 110), LAMP, 6, 430, 0.25)
    put(forest.cart(), 3700, 900, 35, radius=190)
    planter.lamp(4050, 950, -20, 1, candelas=11)


def terrace(s, planter):
    """Where the road turns: the scaffold of the officers, and a wide open ground."""
    put = planter.stand
    put(siege.scaffold(), 9050, 2500, 12, radius=330)
    for x, y in ((8850, 1750), (8850, 3450)):
        put(siege.stocks(1 + y % 2), x, y, 14, radius=180)
    for i, y in enumerate((1850, 2080, 2950, 3150)):
        put(forest.impaled(1 + i % 5), 8650, y, i * 11 - 16, radius=50)
    torch(s, planter, 8620, 2150, 20, True)
    torch(s, planter, 8620, 3000, 16)
    planter.lamp(6950, 1800, 40, 1, candelas=10)
    put(forest.flayed_rack(), 9100, 3900, 10, radius=110)
    put(forest.body_heap(2), 6900, 1900, 150, radius=150)
    blood(s, [(8750, 2500, 330), (8700, 3000, 220), (6950, 1950, 260), (7700, 3600, 190)])


def nook(s, planter):
    """The hangman's share, behind the dead trees: what was worth keeping off a condemned man."""
    put = planter.stand
    put(siege.wagon(3, "open"), 740, 5530, 4, 0.85, radius=160)
    put(kit.crate(), 300, 5640, 20, radius=55, block=40)
    put(kit.barrel(), 420, 5660, 70, radius=45, block=34)
    put(forest.cairn(2), -340, 5560, 70, radius=80)
    put(kit.gibbet(), -330, 5150, 160, radius=90)
    for x, y, n in ((330, 5540, 2), (-150, 5640, 3), (480, 5350, 1)):
        s.put(kit.candles(n), (x, y, 0), x % 90, 1.2)
    p = part(s, "Hoard")
    rng = random.Random(84)
    for _ in range(40):
        p.add(shapes.cylinder(6, 2.6, 6, 7), "rusted_iron", (rng.uniform(180, 420), rng.uniform(5500, 5600), rng.uniform(0, 14)), (rng.uniform(-20, 20), rng.uniform(-20, 20), 0), tint=(1.0, 0.74, 0.26))
    s.light((200, 5420, 170), LAMP, 10, 620, 0.25)
    blood(s, [(-100, 5250, 180)])


def trees(s, planter):
    rng = planter.rng
    burnt = [forest.bare_tree(1, 520, True), forest.bare_tree(2, 600, True)]
    dead_wood = [forest.bare_tree(3, 560), forest.bare_tree(4, 660)]

    # The screen before the hangman's corner
    for x, y in ((-520, 4700), (-400, 4950), (620, 5850), (-150, 4700), (-50, 5950), (-520, 5350), (-560, 5800)):
        planter.put(rng.choice(burnt), x, y, 80, rng.uniform(0, 360), 0.85)

    def thick(x, y):
        # The wood ends below: a few dead trunks at the Red Ford's side and on the far slopes, and none in the middle
        low = 1 - wilds.smooth(300, 2600, x)
        far = wilds.smooth(500, 1500, FIELD.edge(x, y))
        return 0.5 * low + 0.22 * far

    def kind(x, y, dice):
        return (rng.choice(burnt), 110, 560, 120, 200) if dice < 0.55 else (rng.choice(dead_wood), 115, 620, 140, 200)

    openwood.islands(s, "wildshill", planter, 84, kind, paved)
    openwood.plant(s, "wildshill", planter, 74, kind, landmarks=[(wonders.crown_of_the_hanged, -700, 3100, 420), (wonders.burning_beacon, 2400, -650, 420)])
    wilds.woods(s, planter, BOX, thick, kind, 5200)


def bones(s, planter):
    """Loose skulls, stakes and rocks off the ways. Nothing on the ground that is fought on."""
    rng = planter.rng
    stones = [forest.boulder(1, 78), forest.boulder(2, 55), forest.boulder(3, 120)]
    sticks = [siege.stakes(1, 220), kit.spike(1), kit.spike(2), forest.stump(1)]
    for _ in range(5000):
        x, y = rng.uniform(BOX[0] - 500, BOX[2] + 700), rng.uniform(BOX[1] - 500, BOX[3] + 700)
        d = FIELD.edge(x, y)
        if not 90 < d < 1100 or FIELD.theirs(x, y) < 250 or FIELD.pit(x, y) < 60 or rng.random() > 0.1:
            continue
        if rng.random() < 0.72:
            planter.put(rng.choice(stones), x, y, 100, rng.uniform(0, 360), rng.uniform(0.5, 1.3), 8, 90, 70)
        else:
            planter.put(rng.choice(sticks), x, y, 110, rng.uniform(-30, 30), rng.uniform(0.8, 1.1), 2, 170, 110)


def build():
    random.seed(3301)
    s = Stage()
    planter = wilds.Planter(s, FIELD, 21)
    wilds.land(s, FIELD, BOX, ROAD, surface=bare, outside=0.72)
    wilds.borders(s, FIELD, BOX)
    # Watchfires and the chest are placed by the game: nothing grows through them
    planter.taken += [(1200, 2200, 160), (7800, 2600, 160), (100, 5450, 130)]
    for place in (graves, wheels, cages, siege_camp, approaches, terrace, nook):
        place(s, planter)
    trees(s, planter)
    bones(s, planter)
    wilds.hedges(s, planter, BOX, 2600, stumps=False)
    for x, y in ((-700, 1500), (1500, -900), (3500, 6600), (9800, 1500), (6400, -700)):
        s.effect("mist", (x, y, ground(x, y) + 120), 700, (0.34, 0.34, 0.54))
    wilds.thin_lights(s, CLEARINGS + openwood.floors("wildshill"))
    wilds.kit_ground.hang(s)
    wilds.growth(s, FIELD, BOX, 45, paved)
    openwood.lift(s, "wildshill")
    return s
