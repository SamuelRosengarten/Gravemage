"""Under the wall, the long way round beneath the castle, from the hill of execution to the forecourt. Plain Python, no bpy.

+X is up the screen, +Y is right. The wall of the castle stands up the screen from end to end, and on the camera's side the
ground drops into the ditch where the dead of the assault were thrown. The ladders are still up. The siege tower got this far
and burnt. The drains run red, and where the one great stone struck, the wall is open and something is still alight behind it.
Out over the ditch, on what is left of a sortie bridge, somebody left their chest.
"""

import math
import random

import built_camp
import built_parts as built
import gallowsgate as gate
import kit
import openwood
import kit_altar as holy
import kit_forest as forest
import kit_siege as siege
import kit_wilds as wilds
import kit_wonders as wonders
import rpg_mesh as shapes
from courtyard import Stage
from kit_siege import CAME, HELD
from kit_wilds import CRIMSON, FIRE, FLAME, LAMP, blood, moon

CAMERA = dict(wilds.CAMERA)
MATERIALS = {"steps": built_camp.STEPS}  # All of its surfaces are those of the Gallows Gate and the Blood Altar
ENCOUNTER = {}
BOX = (-400, -100, 2300, 8600)
FLOORS = wilds.PLACES["wildswall"]["floors"]
ROAD = [([(800, 480), (850, 900), (1050, 2000), (500, 2600), (350, 3400), (1000, 4100), (800, 4900), (450, 5600), (400, 6600), (850, 7300), (800, 9100)], 130)]
DITCH = [(-880, -900), (-620, 900), (-560, 2200), (-620, 3300), (-520, 4600), (-640, 6000), (-560, 7200), (-900, 8600)]
WALL_X, WALL_HIGH, BREACH = 1900, 760, (4950, 5470)
EMBER = (1.0, 0.28, 0.07)
DRAINS = (1950, 6350)
TOWERS = ((650, 240, 940, None), (4150, 220, 860, None), (7450, 250, 980, 40))

FIELD = wilds.Field("wildswall", pits=[(-340, ("path", 300, DITCH))], level=[(1500, -900, 3600, 9000)])
edge, ground = FIELD.edge, FIELD.ground

LOOK = {"Exposure": 0.8, "Fill": 1.75, "Moon": 5.8, "MoonPitch": -50, "MoonYaw": 128, "MoonColor": [0.56, 0.72, 1.0], "Sky": 5.6,
        "Haze": 0.008, "HazeColor": [0.026, 0.022, 0.036], "MoonShafts": 2.6, "LightShafts": 5.0, "Lamps": 1.9,
        "Bloom": 1.7, "LensFlare": 0.2, "Vignette": 0.5, "Halos": 1.5, "Motes": 1.6, "MoteColor": [1.0, 0.55, 0.28], "Crows": 2.0,
        "Life": [{"Kind": "Mist", "Count": 14}, {"Kind": "Ash", "Count": 34}, {"Kind": "Drips", "Count": 6, "Blood": True}],
        **openwood.CALM, "Sky": 2.4, "Fill": 0.35, "Exposure": 0.45, "CanopySize": 1300.0, "CanopyOpen": 0.24}


def bare(x, y):
    return "rutted_mud" if edge(x, y) < 380 else "forest_floor"


def paved(x, y):
    return 1 - wilds.smooth(-30, 90, min(wilds._line(x, y, points) - half for points, half in ROAD))


def worn(x, y):
    return max(paved(x, y), 1.34 if edge(x, y) < -30 else 0.5)


def part(s, name):
    return next((p for p in s.parts if p.name == name), None) or s.part(name)


def torch(s, planter, x, y, candelas=16, shadows=False):
    planter.stand(siege.torch(), x, y, (x + y) % 90, radius=45, block=20 if edge(x, y) < 0 else 0)
    z = ground(x, y)
    s.effect("flame", (x - 4, y, z + 150), 100, FLAME)
    s.light((x - 50, y, z + 210), FIRE, candelas, 820, 0.3, shadows)


def wall(s):
    """The wall, its towers and its buttresses, open at the breach."""
    south, north = BREACH
    rng = random.Random(91)
    x = WALL_X + 45
    # In lengths, so that only what is near is drawn
    lengths = [(-900, 650), (650, 1900), (1900, 3000), (3000, 4150), (4150, south), (north, 6400), (6400, 7450), (7450, 8420)]
    for i, (a, b) in enumerate(lengths):
        p = s.part(f"Wall{i}")
        kit.wall(p, (x, a), (x, b), WALL_HIGH + 60, 90, -60, crenels=True, ruin=(0.25, 0.1, 0.14, 0.1, 0.35, 0.3, 0.1, 0.2)[i],
                 # Burnt at the breach and behind the engine, and red below the drains and the hanged
                 marks=[(y - a, z, r, kind) for y, z, r, kind in ((south, 420, 340, "soot"), (north, 420, 340, "soot"), (3000, 700, 300, "soot"), *((d, 130, 210, "blood") for d in DRAINS), *((h, 560, 120, "blood") for h in (1200, 3400, 4600, 6750, 7150)))
                        if a - 300 < y < b + 300])
        y = a + 260
        while y < b - 150:
            if min(abs(y - d) for d in DRAINS) > 240 and min(abs(y - t[0]) for t in TOWERS) > 330 and not 2500 < y < 3500:
                built.drawn(3)
                built.buttress(p, (WALL_X + 12, y, -20), [(104, 118, 260), (72, 104, 150), (44, 90, 70)])
            y += 560
        for y in range(int(a) + 130, int(b) - 100, 420):
            if min(abs(y - d) for d in DRAINS) > 200 and min(abs(y - t[0]) for t in TOWERS) > 300:
                siege.slit(p, (WALL_X, y, 420 + rng.uniform(-40, 40)), 0, 84)
    for i, (y, radius, high, burnt) in enumerate(TOWERS):
        p = s.part(f"WallTower{i}")
        siege.round_wall(p, (x + 80, y), radius, high, 16, (lambda a: 0.72 + 0.22 * math.sin(math.radians(a * 2 + burnt))) if burnt else None, -60)
        for z in (330, 610):
            siege.slit(p, (x + 76 - radius, y, z), 0, 80)
    # What the ram and the stones left on it
    for y, z, size in ((1200, 300, 46), (3650, 420, 52), (4600, 250, 44), (5800, 380, 50), (6950, 190, 46)):
        p = part(s, "WallScars")
        p.add(shapes.rock(size, size, size, y, 0.1, 10, 8), "cliff_rock", (WALL_X + 8, y, z), tint=(0.95, 0.94, 1.0))
        for k in range(9):
            a, r = math.tau * k / 9 + rng.uniform(-0.2, 0.2), size * rng.uniform(1.1, 1.5)
            p.add(kit.stone(22, rng.uniform(24, 44), rng.uniform(18, 30), 0.16), "wall_trim", (WALL_X - 2, y + math.cos(a) * r, z + math.sin(a) * r), (math.degrees(a) + rng.uniform(-20, 20), rng.uniform(-14, 14), rng.uniform(-14, 14)))
    for y, seed in ((1500, 1), (2350, 2), (4550, 2), (5950, 3), (7950, 1)):
        s.put(siege.wall_banner(seed, HELD), (WALL_X - 2, y, 520), 0, 0.94)
    for y, seed in ((1200, 1), (3400, 2), (4600, 3), (6750, 2), (7150, 1)):
        s.put(siege.wall_hanged(seed), (WALL_X - 6, y, WALL_HIGH - 12), 0)
    # Lanterns that the watch hung out, and nobody trims
    for y in (1250, 3750, 6000, 7950):
        s.put(kit.lantern(), (WALL_X - 4, y, 230))
        s.light((WALL_X - 60, y, 200), LAMP, 14, 700, 0.15)


def breach(s, planter):
    """The hole that one stone made. Behind it the outer ward still burns."""
    south, north = BREACH
    middle = (south + north) / 2
    rng = random.Random(92)
    p = s.part("Breach")
    for side, y in ((-1, south), (1, north)):
        for k in range(22):
            z = -20 + k * 36
            p.add(kit.stone(rng.uniform(90, 140), rng.uniform(44, 110), 38, 0.14), "wall_trim", (WALL_X + 45 + rng.uniform(-18, 18), y + side * rng.uniform(-14, 46) * (z / 700), z), (rng.uniform(-8, 8), rng.uniform(-8, 8), rng.uniform(-14, 14)))
    # The broken lintel hangs over it
    for k in range(6):
        p.add(kit.stone(110, rng.uniform(70, 100), 40, 0.14), "wall_trim", (WALL_X + 45, south + 40 + k * 88, 690 + 50 * abs(k - 2.5) + rng.uniform(-14, 14)), (rng.uniform(-14, 14), rng.uniform(-6, 6), rng.uniform(-8, 8)))
    siege.rubble_fan(p, (2420, south - 60, 0), 320, 220, 160, rng, 40)
    siege.rubble_fan(p, (2420, north + 60, 0), 320, 220, 160, rng, 40)
    # Within: the ward's inner wall, fire before it, and charred beams
    kit.wall(p, (2800, middle - 700), (2800, middle + 700), 620, 80, ruin=0.35)
    for dy, far, size in ((-210, 2560, 230), (60, 2650, 300), (260, 2520, 190)):
        s.effect("flame", (far, middle + dy, 10), size, FLAME)
        for k in range(4):
            siege.beam(p, (far + rng.uniform(-30, 60), middle + dy + rng.uniform(-130, 130), -10), (far + rng.uniform(0, 90), middle + dy + rng.uniform(-60, 60), rng.uniform(70, 210)), 22, (1, 1, 1), "scorched_wood")
    s.effect("smoke", (2700, middle, 300), 420, (0.4, 0.27, 0.24))
    s.light((2380, middle, 240), EMBER, 110, 1500, 0.25, True)
    s.light((1650, middle, 200), EMBER, 16, 900, 0.2)
    s.block(2260, 2380, south - 100, north + 100)
    for y0, y1 in ((south - 200, south + 10), (north - 10, north + 200)):
        s.block(1860, 2300, y0, y1)
    for x, y, yaw, kind in ((1620, south + 60, 200, 1), (2020, north - 120, 300, 3)):
        planter.stand(forest.corpse(kind), x, y, yaw)
    blood(s, [(1700, south + 100, 260), (2050, north - 100, 220), (1500, middle + 60, 300)])


def drains(s):
    """What the castle lets out."""
    p = s.part("Runnels")
    for i, y in enumerate(DRAINS):
        s.put(wilds.drain(), (WALL_X - 14, y, 0), 0, 1.15)
        s.light((WALL_X - 230, y, 230), CRIMSON, 24, 900)
        s.effect("mist", (WALL_X - 120, y, 30), 260, (0.62, 0.12, 0.14))
        # Across the way and down into the ditch
        line = [(WALL_X - 190, y), (1330, y + 40), (950, y - 50 + i * 60), (560, y + 30), (180, y - 40), (-240, y + 20)]
        holy.strip(p, line, 74, "altar_blood", 2.2, 250)
    blood(s, [(WALL_X - 320, y, 300) for y in DRAINS])


def tower_engine(s, planter):
    """The siege tower that reached the wall, and what climbed it."""
    put = planter.stand
    put(siege.siege_tower(), 1480, 3000, 0, radius=420, block=(190, 190))
    planter.clear(1480, 3000, 280, 500)
    for x, y, z, size in siege.TOWER["flames"][:3]:
        s.effect("flame", (1480 + x, 3000 + y, z), size * 0.7, FLAME)
    s.light((1150, 2900, 500), FIRE, 40, 1300, 0.3, True)
    s.effect("smoke", (1480, 3000, 760), 360, (0.4, 0.34, 0.36))
    for x, y, yaw, kind in ((1150, 2750, 40, 2), (1230, 3250, 200, 0), (950, 3600, 110, 1)):
        put(forest.corpse(kind), x, y, yaw)
    put(forest.body_heap(1), 1250, 3560, 30, radius=140)
    put(siege.litter(1), 1050, 3150, 20, radius=40)
    blood(s, [(1160, 2760, 240), (1230, 3260, 220), (1260, 3560, 260)])


def assault(s, planter):
    """The ladders, the arrows and those they found."""
    put = planter.stand
    rng = random.Random(93)
    for y, seed, long in ((1050, 1, 800), (1650, 2, 760), (3900, 3, 800), (5800, 4, 780), (6750, 5, 800)):
        s.put(siege.ladder(seed, long), (WALL_X - 0.3 * long - 10, y, -6), rng.uniform(-3, 3))
        planter.taken.append((WALL_X - 120, y, 90))
    # Fallen ladders lie beside the way
    for x, y, yaw in ((-130, 900, 65), (1780, 7250, 100)):
        s.put(siege.ladder(6, 520), (x, y, 22), yaw)
    dead = ((1500, 1150, 30, 0), (300, 750, 250, 1), (1330, 2300, 140, 3), (60, 2700, 300, 2), (1580, 4050, 20, 1), (150, 4700, 190, 0), (1320, 5750, 80, 3), (130, 6450, 320, 2), (1500, 6900, 250, 0), (250, 8050, 60, 1))
    for i, (x, y, yaw, kind) in enumerate(dead):
        put(forest.corpse(kind), x, y, yaw)
        s.put(siege.arrows(1 + i % 3, 7, 60), (x, y, ground(x, y) + 8), rng.uniform(0, 360))
    for x, y, yaw in ((700, 1150, 0), (500, 3000, 40), (900, 4450, 100), (1100, 6300, 20), (600, 7150, 140), (350, 5300, 200)):
        s.put(siege.arrows(1 + int(y) % 3), (x, y, ground(x, y)), yaw)
    for x, y, yaw, seed in ((1200, 850, 0, 1), (100, 3500, 70, 2), (1400, 6550, 140, 3), (400, 6100, 30, 1)):
        put(siege.litter(seed), x, y, yaw, radius=40)
    # The big things stand just off the way
    put(siege.mantlet(1), -150, 1800, 165, radius=130, block=(50, 110))
    put(siege.mantlet(2), 1700, 1900, -20, radius=130, block=(40, 100))
    put(siege.gabion(2), -280, 4150, 8, radius=110, block=(50, 92))
    put(siege.shot(1), 1650, 2350, 0, 1.2, radius=90, block=54)
    put(siege.shot(3), 20, 5350, 40, radius=80, block=40)
    put(siege.ram(), 1650, 8000, -96, 0.9, radius=260, block=(90, 190))
    put(siege.fallen_wall(2), 900, 6250, 14, 0.8, radius=150, block=(80, 130))
    s.block(750, 1120, 5700, 6850)
    put(siege.shot(2), 930, 5900, 70, 1.1, radius=80)
    put(siege.banner_pole(1, CAME), 900, 6700, 6, radius=60)
    for y, seed in ((100, 2), (3850, 3), (8300, 2)):
        put(siege.banner_pole(seed, CAME, 420), -260 if y == 3850 else 1730, y, 5, radius=50)
    for x, y, s_, c in ((100, 1150, 1, 17), (1600, 4550, 2, 16), (60, 6900, 3, 17), (1500, 7350, 4, 15), (250, 200, 5, 14), (100, 8300, 6, 14), (150, 4300, 7, 14)):
        torch(s, planter, x, y, c, s_ in (2, 4))
    blood(s, [(1510, 1150, 220), (310, 760, 200), (1320, 2310, 230), (160, 4710, 220), (1310, 5740, 210), (1500, 6900, 240)])


def ditch(s, planter):
    """The drop. Low down, the dead of three days."""
    rng = random.Random(94)
    heaps = [holy.skull_heap(1, 1.1, False), holy.skull_heap(2, 0.8, False)]
    for i in range(100):
        y = rng.uniform(-700, 8500)
        k = next(k for k in range(len(DITCH) - 1) if DITCH[k + 1][1] >= y or k == len(DITCH) - 2)
        (ax, ay), (bx, by) = DITCH[k], DITCH[k + 1]
        x = ax + (bx - ax) * (y - ay) / (by - ay) + rng.uniform(-200, 200)
        z = ground(x, y)
        if z > -120 or edge(x, y) < 60:
            continue
        dice = rng.random()
        if dice < 0.44:
            s.put(rng.choice(heaps), (x, y, z - 8), rng.uniform(0, 360), rng.uniform(1.1, 1.6))
        elif dice < 0.97:
            s.put(forest.corpse(rng.randrange(4)), (x, y, z + rng.uniform(0, 30)), rng.uniform(0, 360))
        else:
            s.put(forest.body_heap(1 + i % 2), (x, y, z), rng.uniform(0, 360))
    stakes = [siege.stakes(i, 230) for i in (1, 2, 3)]
    for i, y in enumerate(range(300, 8400, 380)):
        # Their points look over the edge
        x = next((x for x in range(0, -800, -20) if edge(x, y) > 110), None)
        if x is not None and rng.random() < 0.8:
            s.put(stakes[i % 3], (x, y, ground(x, y) - 30), 180 + rng.uniform(-9, 9), 0.85)
            planter.taken.append((x, y, 90))
    for y in (600, 2100, 4100, 5600, 7500):
        s.effect("mist", (-620, y, -210), 620, (0.44, 0.24, 0.32))
    for y in (1500, 5100, 7900):
        s.light((-620, y, -120), CRIMSON, 12, 900)


def jetty(s, planter):
    """What is left of the bridge by which the watch came out, and what one of them left at its end."""
    put = planter.stand
    p = s.part("SortieBridge")
    rng = random.Random(95)
    for i in range(16):
        x = -840 + i * 46
        p.add(shapes.box(43, 420 + rng.uniform(-14, 14), 12, 0.08), "wood_planks", (x, 3125 + rng.uniform(-6, 6), -4 + rng.uniform(-1, 1)), tint=tuple(c * rng.uniform(0.85, 1.25) for c in forest.OLD_WOOD))
    for x in (-830, -560, -290):
        for y in (2935, 3315):
            siege.beam(p, (x, y, -340), (x, y, 70), 24)
    for y in (2935, 3315):
        siege.beam(p, (-830, y, 62), (-290, y, 66), 13)
    put(wilds.wayside(2), -780, 3260, -40, radius=100)
    s.put(kit.candles(3), (-720, 2990, 0), 20, 1.3)
    s.light((-650, 3100, 170), LAMP, 16, 700, 0.2)
    put(forest.corpse(0), -420, 3000, 160)


def build():
    random.seed(4402)
    s = Stage()
    planter = wilds.Planter(s, FIELD, 23)
    wilds.land(s, FIELD, BOX, ROAD, reach=1900, surface=bare, paving_of="floor_flagstone", outside=0.72)
    wilds.borders(s, FIELD, BOX)
    # Watchfires and the chest are placed by the game: nothing grows through them
    planter.taken += [(800, 1600, 160), (800, 7600, 160), (-650, 3120, 140)]
    wall(s)
    for place in (breach, tower_engine, assault, jetty, ditch):
        place(s, planter)
    drains(s)
    # The last sun falls through the breach, far over the way
    openwood.evening_sun(openwood.Scene(s, planter, WALL_X, sum(BREACH) / 2, planter.rng), (2800, -1577, 1750), (-600, 338, 0), 11.0)
    openwood.courts(s, planter, 24, FLOORS, edge, lambda x, y: min(wilds._line(x, y, points) for points, _ in ROAD) > 330 and not 3400 < y < 5950 and min(abs(y - d) for d in DRAINS) > 380, wonders.CASTLE, 7, 950)
    wilds.hedges(s, planter, BOX, 2600, stumps=False)
    for x, y in ((-1500, 1500), (-1500, 4500), (-1500, 7500)):
        s.effect("mist", (x, y, -120), 800, (0.34, 0.34, 0.54))
    for x, y in ((700, 900), (500, 2900), (900, 4600), (600, 7300)):
        moon(s, x, y, 14, 1100)
    wilds.thin_lights(s, FLOORS)
    wilds.kit_ground.hang(s)
    wilds.growth(s, FIELD, BOX, 47, worn)
    openwood.lift(s, "wildswall")
    return s
