"""Before the castle, the forecourt of a house that fell in one night. Plain Python, no bpy.

+X is up the screen, +Y is right. In the middle a fountain without water, full of hands, and four ways from it, each with its
own light: up to the sealed door and the keep behind it (red, between two mourners), right to the Red Courtyard (violet fires),
left along the foot of the wall (pale, among the ladders) and down to the Gallows Gate (low orange torches). Between them the
coaches that never got away, the market that burnt, the last barricade of the guard, and a stable where one was overlooked.
"""

import math
import random

import bloodaltar
import build_layout
import built_camp
import built_parts as built
import courtyard
import gallowsgate as gate
import kit
import openwood
import kit_altar as holy
import kit_forest as forest
import kit_siege as siege
import kit_wilds as wilds
import kit_wonders as wonders
import rpg_mesh as shapes
from courtyard import MAGENTA, Stage, window
from kit_siege import CAME, HELD
from kit_wilds import CRIMSON, FIRE, FLAME, LAMP, blood, moon

CAMERA = dict(wilds.CAMERA)
MATERIALS = {"steps": built_camp.STEPS}  # All of its surfaces are those of the Courtyard, the Gallows Gate and the Blood Altar
ENCOUNTER = {}
BOX = (0, 0, 6900, 7800)
FLOORS = wilds.PLACES["wildscastle"]["floors"]
HEART = (2300, 3300)  # The fountain
DOOR_X = 5215
ALTAR_WAY = [(2750, 3000), (3400, 2500), (4700, 2500), (6100, 2600), (6140, 3800), (6140, 4900)]


def _boxes(numbers):
    return [numbers[i:i + 4] for i in range(0, len(numbers), 4)]


FIELD = wilds.Field("wildscastle", seen=[(_boxes(bloodaltar.FLOORS), -6100, -5480)],
                    # The lake under the altar's stairs
                    voids=[(4650, 4350, 20000, 20000)],
                    level=[(-600, -800, 7300, 7700)])
edge, ground = FIELD.edge, FIELD.ground

LOOK = {"Exposure": 0.8, "Fill": 1.8, "Moon": 5.8, "MoonPitch": -50, "MoonYaw": 132, "MoonColor": [0.6, 0.72, 1.0], "Sky": 5.4,
        "Haze": 0.008, "HazeColor": [0.03, 0.018, 0.034], "MoonShafts": 2.6, "LightShafts": 5.5, "Lamps": 1.9,
        "Bloom": 1.7, "LensFlare": 0.2, "Vignette": 0.5, "Halos": 1.5, "Motes": 1.4, "MoteColor": [1.0, 0.66, 0.4], "Crows": 1.4,
        "Life": [{"Kind": "Mist", "Count": 12}, {"Kind": "Ash", "Count": 34}, {"Kind": "Leaves", "Count": 9}, {"Kind": "Drips", "Count": 3, "Blood": True}],
        **openwood.CALM, "Sky": 1.6, "CanopySize": 1300.0, "CanopyOpen": 0.24}


def yard(x, y):
    # Towards the wall the earth of the assault runs into the paving. Its path of flagstones goes on through it.
    if y < 420 + 260 * wilds.wobble(x * 2.1, y * 2.1) and abs(x - 2040) > 170:
        return "rutted_mud"
    return "floor_flagstone" if edge(x, y) < 420 else "rutted_mud"


def paved(x, y):
    return 1.34 if edge(x, y) < 20 else 0.9


def part(s, name):
    return next((p for p in s.parts if p.name == name), None) or s.part(name)


def wall(s, name, a, b, high, thick=66, ruin=0.3, crenels=False, material="wall_brick"):
    kit.wall(part(s, name), a, b, high, thick, -20, crenels, ruin, material)


def torch(s, planter, x, y, candelas=16, shadows=False, color=FIRE, flame=FLAME):
    planter.stand(siege.torch(), x, y, (x + y) % 90, radius=45, block=20 if edge(x, y) < 0 else 0, z=0)
    s.effect("flame", (x - 4, y, 150), 105, flame)
    s.light((x - 50, y, 215), color, candelas, 820, 0.3, shadows)


def brazier(s, planter, x, y, color, flame, candelas=24, shadows=False, scale=1.15):
    planter.stand(kit.brazier(), x, y, x % 90, scale, radius=75, block=44, z=0)
    s.effect("flame", (x - 4, y, 74 * scale), 140 * scale, flame)
    s.light((x - 40, y, 190), color, candelas, 1000, 0.22, shadows)


def fountain(s, planter):
    x, y = HEART
    s.put(wilds.hand_fountain(), (x, y, 0), 0)
    planter.taken.append((x, y, 360))
    for hx, hy in ((260, 150), (150, 260), (215, 215)):
        s.block(x - hx, x + hx, y - hy, y + hy)
    s.light((x - 60, y, 560), (0.66, 0.74, 1.0), 26, 1000, 0.0, True)
    s.light((x - 120, y + 60, 170), CRIMSON, 9, 600, 0.1)
    p = part(s, "Rubble")
    rng = random.Random(101)
    for _ in range(12):
        a = rng.uniform(0, math.tau)
        wilds.hand(p, (x + math.cos(a) * 345, y + math.sin(a) * 345, 2), rng, 0.4, rng.uniform(0, 6))
    blood(s, [(x - 340, y, 260), (x, y + 360, 220), (x - 100, y - 380, 180)])


def altar_way(s, planter):
    """Up: between the mourners to the sealed door, and the stairs' yard behind it."""
    put = planter.stand
    p = s.part("AltarCarpet")
    holy.strip(p, ALTAR_WAY, 250, "soaked_carpet", 2.4, 300)
    for y, seed in ((1870, 1), (3130, 2)):
        put(holy.mourner(seed, 330), 3850, y, 0, radius=130, block=70, z=0)
        brazier(s, planter, 3520, y + (-40 if y < 2500 else 40), CRIMSON, (1.0, 0.18, 0.14), 22, y < 2500)
    rng = random.Random(102)
    # The door: two great piers, and the walls that lead to it
    d = s.part("SealedDoor")
    for y in (1860, 3140):
        holy.pilaster(d, DOOR_X, y, 760, 0, rng)
        for level in range(20):
            d.add(kit.stone(150 - (level % 2) * 16, 170 - (level % 2) * 16, 38), "wall_trim", (DOOR_X, y, 19 + level * 38), (0, 0, rng.uniform(-1.5, 1.5)))
        d.add(kit.stone(200, 220, 46), "wall_trim", (DOOR_X, y, 790))
        kit.skull(d, (DOOR_X - 100, y, 600), 3.2, 0, 10)
        s.put(siege.wall_banner(1 if y < 2500 else 2, HELD), (DOOR_X - 90, y, 520), 0, 0.85)
    wall(s, "DoorWalls", (4700, 1900), (5140, 1900), 150, 70, 0.4)
    wall(s, "DoorWalls", (5140, 3100), (4700, 3100), 130, 70, 0.4)
    wall(s, "DoorWalls", (5300, 1100), (5300, 1780), 210, 70, 0.2, True)
    wall(s, "DoorWalls", (5320, 3230), (5320, 4100), 110, 70, 0.4)
    # Behind the door: candles, kneeling stone, and two red fires at the foot of the stairs
    for y in (1480, 3600):
        put(holy.mourner(1 if y < 2500 else 2, 260), 7050, y + 300, 0, radius=130, z=0)
    brazier(s, planter, 6750, 1650, CRIMSON, (1.0, 0.18, 0.14), 24, True)
    brazier(s, planter, 6750, 3550, CRIMSON, (1.0, 0.18, 0.14), 20)
    for x, y, n in ((6820, 2300, 1), (6830, 2900, 2), (5560, 1520, 3), (5560, 4080, 1), (6820, 4000, 2)):
        put(holy.candle_floor(n), x, y, x % 90, radius=60, z=0)
    for x, y, yaw, kind in ((6500, 2000, 40, 0), (5800, 3500, 210, 2), (6450, 3850, 120, 1)):
        put(forest.corpse(kind), x, y, yaw, z=0)
    s.light((6500, 2600, 340), MAGENTA, 18, 1200)
    blood(s, [(6500, 2050, 260), (5800, 3480, 240), (5100, 2500, 260), (4200, 2550, 200)])


def court_way(s, planter):
    """Right: violet fires, as they burn in the Red Courtyard."""
    put = planter.stand
    for x, shadows in ((1860, True), (3080, False)):
        brazier(s, planter, x, 4720, MAGENTA, (1.0, 0.3, 0.85), 30, shadows)
        put(siege.banner_pole(3, HELD, 460), x + (60 if x < 2500 else -20), 5060, 0, radius=55, z=0)
    for y in (6150, 6750):
        brazier(s, planter, 1950 if y < 6500 else 3180, y, MAGENTA, (1.0, 0.3, 0.85), 16, False, 1.0)
    # The walls of the way: tall and with windows up the screen, low on the camera's side
    wall(s, "CourtWalls", (3345, 5700), (3345, 7050), 380, 74, 0.25)
    wall(s, "CourtWalls", (1775, 5700), (1775, 7050), 84, 60, 0.45)
    p = part(s, "CourtWalls")
    for y in (6050, 6600):
        window(p, (3307, y, 110), 104, 180)
    s.light((2900, 6320, 250), LAMP, 12, 720, 0.15)
    for x, y, yaw, kind in ((2350, 5650, 70, 1), (2700, 6500, 260, 0)):
        put(forest.corpse(kind), x, y, yaw, z=0)
    blood(s, [(2360, 5660, 230), (2700, 6500, 240)])


def wall_way(s, planter):
    """Left: cold fires among the broken ladders of those who came in from the foot of the wall."""
    put = planter.stand
    for x in (1520, 3090):
        brazier(s, planter, x, 1900, (0.36, 0.62, 1.0), (0.3, 0.7, 1.0), 30, x < 2000)
    for x, y, seed in ((1180, 1900, 1), (2700, 1350, 3)):
        put(siege.banner_pole(seed, CAME, 440), x, y, 4, radius=60, z=0)
        planter.lamp(x - 40, y - 190, 20, 2, candelas=12)
    s.light((2100, 900, 460), (0.5, 0.68, 1.0), 30, 1200)
    for x, y, yaw in ((1080, 1350, 20), (2750, 600, -75), (2650, 1900, 35)):
        s.put(siege.ladder(2, 520), (x, y, 26), yaw)
    put(siege.ladder(1, 640), 2750, 820, 8, radius=110, z=0)
    wall(s, "WallWayWalls", (2900, -100), (2900, 650), 300, 80, 0.6)
    # This one was breached, and the last sun falls through the hole
    wall(s, "WallWayWalls", (2660, 950), (2660, 1100), 430, 70, 0.4)
    wall(s, "WallWayWalls", (2660, 1480), (2660, 1900), 400, 70, 0.5)
    siege.rubble_fan(part(s, "Rubble"), (2640, 1290, 0), 200, 330, 70, random.Random(104), 30)
    openwood.evening_sun(openwood.Scene(s, planter, 2660, 1290, planter.rng), (2740, -1543, 1750), (-660, 372, 0), 11.0)
    wall(s, "WallWayWalls", (1140, 950), (1140, 1600), 70, 60, 0.6)
    siege.rubble_fan(part(s, "Rubble"), (2900, 760, 0), 220, 300, 110, random.Random(103), 34)
    put(siege.mantlet(2), 2620, 250, -30, radius=120, block=(40, 100), z=0)
    for x, y, yaw, kind in ((1600, 650, 40, 3), (2300, 1500, 190, 0), (1500, 1750, 300, 2)):
        put(forest.corpse(kind), x, y, yaw, z=0)
        s.put(siege.arrows(1 + kind % 3, 7, 60), (x, y, 8), yaw * 2 % 360)
    for x, y, seed in ((1750, 1150, 1), (2250, 350, 2)):
        put(siege.litter(seed), x, y, x % 360, radius=40, z=0)
    blood(s, [(1600, 660, 220), (2300, 1500, 240), (1500, 1750, 200)])


def gate_way(s, planter):
    """Down: low walls, a cart and orange torches. Nothing tall, it would stand before the eye."""
    put = planter.stand
    torch(s, planter, 1180, 2840, 20, True, (1.0, 0.46, 0.1))
    torch(s, planter, 1180, 3980, 20, False, (1.0, 0.46, 0.1))
    torch(s, planter, 420, 3660, 12, False, (1.0, 0.46, 0.1))
    for a, b in (((380, 3180), (680, 3180)), ((380, 3640), (500, 3640)), ((820, 2280), (820, 2780)), ((820, 4020), (820, 4100))):
        wall(s, "GateWalls", a, b, 66, 56, 0.5)
    put(forest.cart(), 220, 2800, 24, radius=190, z=0)
    put(siege.shot(2), 430, 4080, 30, radius=90, block=46, z=0)
    for x, y, yaw, kind in ((1250, 3200, 160, 1), (700, 2750, 20, 0)):
        put(forest.corpse(kind), x, y, yaw, z=0)
    blood(s, [(1250, 3210, 220), (680, 2750, 210)])


def coaches(s, planter):
    """They had the horses put to, and got no further than this."""
    put = planter.stand
    put(wilds.coach(1), 4180, 3550, -14, radius=260, block=(120, 200), z=0)
    planter.clear(4180, 3550, 200, 450)
    s.light((3850, 3500, 260), LAMP, 14, 800, 0.15)
    put(wilds.coach(2), 950, 1700, 62, 0.9, radius=240, block=(140, 150), z=0)
    for x, y, yaw in ((4350, 3100, 40), (3950, 3100, 110), (650, 2100, 15)):
        put(kit.wheel(), x, y, yaw, radius=60, z=0)
    for x, y, yaw, kind in ((3850, 3150, 100, 2), (4420, 3950, 20, 0), (1250, 1500, 280, 1)):
        put(forest.corpse(kind), x, y, yaw, z=0)
    blood(s, [(4200, 3450, 300), (3870, 3170, 220), (960, 1750, 260)])


def market(s, planter):
    """The stalls by the courtyard way, burnt with what was on them."""
    put = planter.stand
    for x, y, yaw, seed in ((700, 4550, 4, 1), (720, 5150, -8, 2), (1150, 5700, 80, 3), (1750, 5720, 96, 4)):
        put(wilds.stall(seed), x, y, yaw, radius=170, block=(100, 140) if abs(yaw) < 45 else (140, 100), z=0)
    put(wilds.stall(6), 1480, 4820, -6, radius=170, block=(90, 140), z=0)
    s.effect("smoke", (720, 5150, 140), 190, (0.42, 0.38, 0.44))
    s.effect("flame", (720, 5180, 40), 80, FLAME)
    s.light((760, 5100, 130), FIRE, 13, 760, 0.35)
    planter.lamp(1900, 4150, -20, 1, candelas=11)
    for x, y, yaw in ((950, 4300, 20), (900, 5500, 50), (2060, 5560, 10)):
        put(kit.barrel(), x, y, yaw, radius=45, block=34, z=0)
    for x, y, yaw in ((1020, 4380, 35), (1420, 5560, 5)):
        put(kit.crate(), x, y, yaw, radius=55, block=40, z=0)
    for x, y, yaw, kind in ((1150, 4950, 60, 1), (1750, 5150, 230, 3), (1250, 4450, 340, 0)):
        put(forest.corpse(kind), x, y, yaw, z=0)
    blood(s, [(1150, 4960, 240), (1750, 5150, 210), (1260, 4460, 190)])


def barricade(s, planter):
    """Where the guard turned and stood, and for how long."""
    put = planter.stand
    for x, y, yaw, seed in ((4500, 4350, 0, 1), (4500, 4800, 6, 2), (4000, 5120, 88, 1)):
        put(forest.barricade(seed), x, y, yaw, radius=130, block=(40, 100) if abs(yaw) < 45 else (100, 40), z=0)
    put(siege.mantlet(1), 3450, 4600, 80, radius=130, z=0)
    put(siege.gabion(1, 3), 4480, 3980, -6, 0.8, radius=110, z=0)
    for x, y, yaw, kind in ((4250, 4400, 190, 0), (4150, 4800, 160, 2), (3850, 4950, 250, 3)):
        put(forest.corpse(kind), x, y, yaw, z=0)
        s.put(siege.arrows(1 + kind % 3, 7, 60), (x, y, 8), yaw)
    put(siege.litter(3), 4050, 4250, 30, radius=40, z=0)
    for y, seed in ((4280, 1), (4960, 2)):
        put(siege.banner_pole(seed, HELD, 430), 4620, y, 0, radius=55, z=0)
    torch(s, planter, 4520, 4580, 18, True)
    for i, y in enumerate((5150, 5350, 5550)):
        put(forest.impaled(1 + i), 3400 + i * 130, y, i * 14 - 14, radius=50, z=0)
    blood(s, [(4250, 4410, 240), (4150, 4800, 220), (3850, 4950, 210)])


def stable(s, planter):
    """A corner behind the fallen wall, where nobody looked."""
    put = planter.stand
    wall(s, "Stable", (1420, 60), (650, 60), 150, 60, 0.45)
    wall(s, "Stable", (650, 60), (650, 760), 80, 56, 0.4)
    p = part(s, "Stable")
    for y in (200, 520):
        siege.beam(p, (1440, y, 170), (800, y + 60, 24), 20, (0.5, 0.46, 0.46), "wood_planks")
    for x, y, n in ((1250, 160, 2), (760, 180, 3)):
        s.put(kit.candles(n), (x, y, 0), x % 90, 1.3)
    put(kit.barrel(), 1300, 300, 20, radius=45, block=34, z=0)
    put(kit.crate(), 780, 640, 15, radius=55, block=40, z=0)
    put(forest.corpse(3), 820, 420, 280, z=0)
    rng = random.Random(110)
    for _ in range(36):
        p.add(shapes.cylinder(6, 2.6, 6, 7), "rusted_iron", (rng.uniform(900, 1150), rng.uniform(150, 300), rng.uniform(0, 12)), (rng.uniform(-20, 20), rng.uniform(-20, 20), 0), tint=(1.0, 0.74, 0.26))
    s.light((1000, 240, 180), LAMP, 11, 640, 0.25)


def keep(s, planter):
    """The keep stands over all of it, and there are still lights in it."""
    rng = random.Random(104)
    k = s.part("Keep")
    wilds.keep_tower(k, (4150, 820), 330, 1050, rng, ((-150, 300), (130, 300), (0, 640)))
    k2 = s.part("KeepSide")
    wilds.keep_tower(k2, (3750, -250), 230, 720, rng, ((0, 300),))
    k3 = s.part("KeepRight")
    wilds.keep_tower(k3, (4050, 5900), 290, 860, rng, ((-110, 300), (110, 520)))
    wall(s, "CurtainLeft", (4300, -100), (4300, 420), 520, 80, 0.15, True)
    wall(s, "CurtainRight", (4150, 6250), (4150, 7000), 500, 80, 0.2, True)
    window(s.part("CurtainTrim"), (4108, 6620, 150), 104, 180)
    for y, seed, z in ((820, 1, 1000), (-250, 2, 690)):
        s.put(siege.wall_hanged(seed), (3790 if y > 0 else 3490, y, z), 0)
    for y in (640, 1000):
        s.put(siege.wall_banner(2, HELD), (3780, y, 560), 0)
    s.put(siege.wall_banner(1, HELD), (3720, 5900, 480), 0)
    s.light((3550, 820, 420), LAMP, 22, 1200, 0.1)
    s.light((3520, 5900, 400), MAGENTA, 18, 1100, 0.1)
    # The burnt house of the steward on the camera's left, and what is left of its front
    wall(s, "House", (3450, 150), (3450, 900), 330, 70, 0.6)
    wall(s, "House", (3450, 900), (3900, 900), 260, 60, 0.7)
    wall(s, "House", (3450, 150), (3900, 150), 300, 60, 0.5)
    s.effect("flame", (3650, 520, 20), 140, FLAME)
    s.effect("smoke", (3650, 520, 240), 260, (0.4, 0.34, 0.38))
    s.light((3380, 520, 200), FIRE, 18, 900, 0.3)


def outskirts(s, planter):
    """Dead trees and rocks where nothing was built."""
    rng = planter.rng
    trees = [forest.bare_tree(1, 520, True), forest.bare_tree(2, 600, True), forest.bare_tree(3, 560)]
    for _ in range(2600):
        x, y = rng.uniform(-200, 7400), rng.uniform(-1400, 7000)
        d = FIELD.edge(x, y)
        if not 300 < d < 1600 or FIELD.theirs(x, y) < 500 or x > 4200 and y > -600 or rng.random() > 0.1:
            continue
        planter.put(rng.choice(trees), x, y, 140, rng.uniform(0, 360), rng.uniform(0.8, 1.15), tall=620, half=130, low=200)
    stones = [forest.boulder(1, 78), forest.boulder(2, 55), kit.rubble(1), kit.rubble(2)]
    for _ in range(2200):
        x, y = rng.uniform(-300, 7200), rng.uniform(-900, 7000)
        if 25 < FIELD.edge(x, y) < 700 and FIELD.theirs(x, y) > 250 and rng.random() < 0.16:
            planter.put(rng.choice(stones), x, y, 90, rng.uniform(0, 360), rng.uniform(0.7, 1.2), 4, 80, 60)


def build():
    random.seed(5503)
    s = Stage()
    planter = wilds.Planter(s, FIELD, 31)
    wilds.land(s, FIELD, BOX, reach=1500, surface=yard, tone_of=0.9, outside=0.64)
    wilds.borders(s, FIELD, BOX)
    # Watchfires and the chest are placed by the game: nothing grows through them
    planter.taken += [(2400, 2600, 170), (5600, 2100, 170), (1000, 300, 130)]
    for place in (fountain, altar_way, court_way, wall_way, gate_way, coaches, market, barricade, stable, keep, outskirts):
        place(s, planter)
    # Flagstones that have come up, along the edges of the yard and not where one fights
    own, spots = random.Random(313), []
    while len(spots) < 56:
        x, y = own.uniform(300, 6500), own.uniform(500, 7300)
        if -170 < edge(x, y) < 40 and yard(x, y) == "floor_flagstone" and all(math.dist((x, y), q) > 120 for q in spots) and wilds._line(x, y, ALTAR_WAY) > 200:
            spots.append((x, y))
    built.loose(part(s, "Rubble"), spots, own, built.shown(0.84, 0.83, 0.92))
    openwood.courts(s, planter, 32, FLOORS, edge, lambda x, y: wilds._line(x, y, ALTAR_WAY) > 420 and math.dist((x, y), HEART) > 700, wonders.CASTLE, 8)
    for x, y in ((3300, 3900), (1500, 2600), (3200, 1500)):
        moon(s, x, y, 15, 1100)
    wilds.thin_lights(s, FLOORS)
    wilds.kit_ground.hang(s)
    wilds.growth(s, FIELD, BOX, 49, paved)
    openwood.lift(s, "wildscastle")
    return s
