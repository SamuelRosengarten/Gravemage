"""The Blood Altar, the fifth and last area of the blood forest, composed by hand for the game camera. Plain Python, no bpy.

One walk up and to the right, inside the castle: the hall at the foot of the great stair, the nave with its organ, the ossuary, the
gallery over the lake of blood, and a bridge to the sanctum, where the Blood Weaver sleeps in front of her loom. The vaults have
fallen, and a red moon looks in. All floors are flat at Z = 0. Under them the castle stands on its foundations in the LAKE, so that
there is depth wherever a room ends down the screen, and up the screen every room is closed by a high wall. Two gilded channels of
blood run through all rooms to the altar: whoever follows them goes the right way.

Where people fight the floor is dark and quiet. Candles, bodies, colour and light stand at its edges, on the walls and above.
"""

import functools
import math
import random

import blackwood as wood
import kit
import kit_altar as holy
import kit_forest as forest
import kit_ground
import kit_river as river
import kit_siege as siege
import rpg_mesh as shapes
import sleepers
from blackwood import CRIMSON, LAMP, VIEW_SLOPE, blood, smooth, wobble
from courtyard import MAGENTA, Stage
from kit_siege import HELD

# Surfaces that the earlier areas do not have
MATERIALS = {
    "painted": {"altar_marble": (1.0, 0.9, 0.0), "quiet_marble": (1.0, 0.6, 0.0), "quiet_slabs": (1.0, 0.8, 0.0), "bone_wall": (1.0, 1.3, 0.0), "soaked_carpet": (1.0, 1.0, 0.0), "gilded_relief": (0.9, 1.3, 0.04), "altar_blood": (0.7, 0.9, 0.9), "woven_blood": (0.9, 1.1, 0.06)},
    "cutout": {"glass_lancets": 2.0, "glass_cast": 0.5, "glass_rose": 2.4, "red_moon": 1.5},
    "plain": {"blood_thread": ((0.34, 0.008, 0.014), 0.2, 0.0, (1.0, 0.035, 0.045), 0.55)},
}

CAMERA = dict(wood.CAMERA)
FIRE, CANDLE, FLAME = (1.0, 0.42, 0.1), (1.0, 0.56, 0.2), wood.FLAME
VIOLET, MOONRED, DAWN = (0.36, 0.34, 0.95), (1.0, 0.16, 0.12), (0.55, 0.72, 1.0)
LAKE = -330

# Walkable ground, as in blackwood.py. Everything but the sanctum has straight edges.
ROOMS = {
    "stair": ("room", -480, -720, 640, 880, 0),
    "way_nave": ("room", -80, 800, 320, 1680, 0),
    "nave": ("room", -320, 1600, 2000, 3200, 0),
    "way_crypt": ("room", 1440, 3120, 1840, 3920, 0),
    "crypt": ("room", 960, 3840, 2320, 5440, 0),
    "way_gallery": ("room", 1760, 5360, 2160, 6080, 0),
    "gallery": ("room", 1600, 6000, 2480, 8240, 0),
    "bridge": ("room", 2400, 7440, 3840, 7840, 0),
    "sanctum": ("round", 4560, 7640, 880),
    "way_out": ("room", 4400, 8400, 4800, 9280, 0),
}
# Floor that is seen, but not walked on: the aisles of the nave and its choir
SEEN = [(-320, 1230, 2380, 1600), (-320, 3200, 2380, 3570), (2000, 1600, 2380, 3200), (640, -760, 760, 940), (2320, 3800, 2400, 5480), (5200, 7000, 5960, 8280)]
CENTRE, BOSS_AT = (4560, 7640), (5040, 7640)
ALTAR, LOOM_X, WINDOW_X = (5610, 7640), 5790, 5960
MIDDLE = 2400  # Y of the middle of the nave


@functools.lru_cache(maxsize=None)
def edge(x, y):
    """Distance to the walkable ground, negative on it."""
    return min(wood._room(x, y, r) for r in ROOMS.values())


def hides(x, y, top, half=30, low=0.0):
    """As in blackwood.py: whether something would stand between the camera and walkable ground."""
    a, b = max(0.0, low) * VIEW_SLOPE * 0.8, top * VIEW_SLOPE
    return top > 25 and any(edge(x + a + (b - a) * i / 12, y + side) < -55 for i in range(13) for side in (-half, 0, half))


def _fight(room, barriers, gates, waves):
    _, x0, y0, x1, y1, _ = ROOMS[room]
    return {"trigger": [x0, y0 + 330, x1, y1 - 200], "court": [x0, y0, x1, y1], "barriers": barriers, "gates": [c for g in gates for c in g], "waves": waves}


# FRPGStageLook in Source/RPG/World/RPGStage.h explains the values.
LOOK = {"Exposure": 0.95, "Fill": 1.9, "Moon": 3.2, "MoonPitch": -36, "MoonYaw": 152, "MoonColor": [1.0, 0.26, 0.2], "Sky": 3.4,
        "Haze": 0.012, "HazeColor": [0.034, 0.014, 0.03], "MoonShafts": 7.0, "LightShafts": 6.0, "Lamps": 1.8,
        "Bloom": 1.7, "LensFlare": 0.15, "Vignette": 0.6, "Halos": 1.4, "Motes": 2.0, "MoteColor": [1.0, 0.62, 0.34], "ShadowTint": [0.98, 0.94, 1.1],
        # Hardly a breath of air: incense that hangs, embers that rise from the candles, and blood that drips out of what is left of the vaults
        "Wind": [5.0, 9.0, 0.0], "Crows": 0.0, "Sparks": 1.3, "Moths": 1.8,
        "Life": [{"Kind": "Mist", "Count": 15, "Color": [0.62, 0.34, 0.4], "Opacity": 0.8}, {"Kind": "Ash", "Count": 26, "Color": [1.0, 0.5, 0.2], "Scale": 0.8, "Opacity": 0.9},
                 {"Kind": "Fireflies", "Count": 7, "Color": [1.0, 0.3, 0.14], "Area": [2300, 5400, 6200, 9400]},
                 {"Kind": "Drips", "Count": 4, "Blood": True, "Area": [-500, -900, 2500, 5500]}, {"Kind": "Drips", "Count": 9, "Blood": True, "Area": [1500, 5900, 6000, 9300]}]}

ENCOUNTER = {
    "start": [-120, 80],
    "fights": [
        # The nave: 29, level 9. Archers between the pews, and for the first time two veterans in the first minute.
        _fight("nave", [[-120, 1565, 360, 1635], [1400, 3165, 1880, 3235]], [(1880, 1800), (1900, 3000), (1000, 1660), (850, 3130), (-200, 3080), (1930, 2400)], [
            wood._wave("The congregation is still on its knees. It was told to wait for you.", 6, Oathbroken=7, GraveArcher=4),
            wood._wave("Something has been sleeping under the pews.", 6, CarrionHound=6, OathVeteran=2),
            wood._wave("The organ draws breath, and the choir stands up.", 6, OathVeteran=3, GraveArcher=4, Hangman=3),
        ]),
        # The ossuary: 27, level 10. The first captain of the area.
        _fight("crypt", [[1400, 3805, 1880, 3875], [1720, 5405, 2200, 5475]], [(2230, 3960), (2230, 5200), (1060, 5330), (1060, 4000), (2240, 4640), (1200, 5360)], [
            wood._wave("They were all counted, and every one of them is missing.", 6, Oathbroken=6, OathVeteran=2, GraveArcher=3),
            wood._wave("The hounds were never fed with anything but this.", 6, CarrionHound=6, Hangman=2, GraveArcher=2),
            wood._wave("The captain of the guard has guarded his own tomb for a hundred years.", 5, OathCaptain=1, OathVeteran=5),
        ]),
        # The gallery: 30, level 11. Out of the lake, out of the ropes, and then the two who kept her door.
        _fight("gallery", [[1720, 5965, 2200, 6035], [2445, 7400, 2515, 7880]], [(2390, 6500), (2400, 7150), (1700, 6900), (1700, 8100), (2380, 8140), (1680, 6200)], [
            wood._wave("What was poured away climbs back.", 7, Drowned=7, GraveArcher=4),
            wood._wave("Her threads are not all wound up yet.", 7, Hangman=4, CrowSwarm=4, OathVeteran=2),
            wood._wave("Two captains keep her door. Both of them have been sewn shut.", 5, OathCaptain=2, OathVeteran=4, GraveArcher=3),
        ]),
    ],
    "boss": {"enemy": "BloodWeaver", "at": list(BOSS_AT), "trigger": [4060, 7100, 5300, 8180], "court": [3840, 6920, 5280, 8360], "hides": "SleepingWeaver"},
    "exit": [4400, 8960, 4800, 9240],
}


def _floors():
    result = []
    for room in ROOMS.values():
        result += [c + d for c, d in zip(room[1:5], (-40, -40, 40, 40))] if room[0] == "room" else [room[1] - 920, room[2] - 920, room[1] + 920, room[2] + 920]
    return result


FLOORS = _floors()


# The ground

def land(s):
    parts, step = {}, 80

    def part(x, y):
        key = f"Floor{int((x + 6000) // 2400)}{int((y + 6000) // 2400)}"
        if key not in parts:
            parts[key] = s.part(key)
        return parts[key]

    def inside(x, y):
        return min([edge(x, y)] + [max(x0 - x, x - x1, y0 - y, y - y1) for x0, y0, x1, y1 in SEEN])

    def tone(x, y):
        d = inside(x, y)
        v = 0.5 + 0.5 * smooth(-20, 190, -d) if d < 0 else 0.5
        w = wobble(x * 0.6, y * 0.6)
        v *= 0.94 + 0.09 * w
        return v * (1 + 0.04 * w), v, v * (1 - 0.03 * w)

    for i in range(-8, 76):
        for j in range(-11, 118):
            x, y = i * step, j * step
            if inside(x + 40, y + 40) > 50:
                continue
            polished = y >= 1240 and not (x < 2460 and 3520 < y < 5760)
            # Rich only where nobody fights: in the aisles, the choir and the apse
            rich = polished and edge(x + 40, y + 40) > 0 and (x < 2400 or x >= 5440)
            material, size = ("altar_marble" if rich else "quiet_marble" if polished else "quiet_slabs"), 640
            quad = [(x, y, 0.0), (x + step, y, 0.0), (x + step, y + step, 0.0), (x, y + step, 0.0)]
            part(x, y).face(quad, [(q[1] / size, -q[0] / size) for q in quad], material, [tone(q[0], q[1]) for q in quad])

    water = s.part("River")
    for i in range(-9, 24):
        for j in range(-9, 40):
            x, y, size = i * 300, j * 300, 300
            quad = [(x, y, LAKE), (x + size, y, LAKE), (x + size, y + size, LAKE), (x, y + size, LAKE)]
            water.face(quad, [(q[1] / 560, -q[0] / 560) for q in quad], "blood_water")


def borders(s):
    """Invisible walls: cells along the edge, joined into long boxes."""
    size, runs = 80, {}
    for i in range(-9, 72):
        row, j = [], -12
        while j < 120:
            k = j
            while k < 120 and 12 < edge((i + 0.5) * size, (k + 0.5) * size) < 170:
                k += 1
            if k > j:
                row.append((j, k))
            j = max(k, j + 1)
        runs[i] = row
    done = set()
    for i, row in runs.items():
        for span in row:
            if (i, span) in done:
                continue
            k = i
            while span in runs.get(k, ()):
                done.add((k, span))
                k += 1
            s.block(i * size, k * size, span[0] * size, span[1] * size)


def foundations(s):
    """What carries the castle: brick down to the lake under every edge that looks at the camera, with buttresses and dark arches."""
    def front(p, a, b, kerb=14):
        """From a to b along Y on an edge that faces down the screen."""
        kit.wall(p, a, b, kerb - LAKE, 70, LAKE)
        length, n = math.dist(a, b), max(1, round(math.dist(a, b) / 330))
        for k in range(n + 1):
            y = a[1] + (b[1] - a[1]) * k / n
            for level, (deep, high) in enumerate(((120, 130), (84, 110))):
                p.add(kit.stone(deep, 78 - level * 12, high, 0.03), "wall_trim", (a[0] - 20 - deep / 4, y, LAKE + 65 + level * 118))
        for k in range(n):
            y, r = a[1] + (b[1] - a[1]) * (k + 0.5) / n, 62
            p.add(shapes.box(6, r * 2, 120, 0.0), "iron", (a[0] - 35, y, LAKE + 50), tint=(0.02, 0.012, 0.016))
            kit.arch(p, (a[0] - 36, y, LAKE + 100), r, 26, 90, 9, 26)

    p = s.part("FoundationsStair")
    front(p, (-545, -790), (-545, 950))
    front(p, (-145, 940), (-145, 1250))
    kit.wall(p, (-545, 945), (-140, 945), 14 - LAKE, 70, LAKE)
    kit.wall(p, (-545, -785), (680, -785), 14 - LAKE, 70, LAKE)
    p = s.part("FoundationsNave")
    front(p, (-385, 1210), (-385, 3600))
    kit.wall(p, (-390, 1215), (-140, 1215), 14 - LAKE, 70, LAKE)
    kit.wall(p, (-385, 3590), (1400, 3590), 14 - LAKE, 70, LAKE)
    front(p, (1375, 3590), (1375, 3790))
    p = s.part("FoundationsCrypt")
    front(p, (895, 3780), (895, 5510))
    kit.wall(p, (895, 5500), (1710, 5500), 14 - LAKE, 70, LAKE)
    front(p, (1695, 5500), (1695, 5950))
    p = s.part("FoundationsGallery")
    front(p, (1535, 5940), (1535, 8310))
    kit.wall(p, (1535, 8300), (2560, 8300), 14 - LAKE, 70, LAKE)
    kit.wall(p, (2200, 5935), (2560, 5935), 14 - LAKE, 70, LAKE)
    p = s.part("FoundationsBridge")
    for y in (7395, 7885):
        kit.wall(p, (2540, y), (3820, y), 120, 56, -106)
    for k, x in enumerate((2760, 3120, 3480)):
        # The arches of the bridge are seen from the side
        for y in (7395, 7885):
            kit.arch(p, (x, y, LAKE + 30), 130, 60, 0, 11, 40)
            p.add(kit.stone(80, 90, 240, 0.03), "wall_trim", (x - 180, y, LAKE + 110))
    p = s.part("FoundationsSanctum")
    holy.drum(p, CENTRE, (985, 945), LAKE, 2, 44, "wall_brick", arc=(85, 275), dark=0.5)
    for k in range(15):
        a = math.radians(96 + k * 12)
        x, y = CENTRE[0] + math.cos(a) * 965, CENTRE[1] + math.sin(a) * 965
        if abs(y - CENTRE[1]) < 260:
            continue
        for level, (deep, high) in enumerate(((130, 150), (90, 130))):
            p.add(kit.stone(deep, 90 - level * 14, high, 0.03), "wall_trim", (x + math.cos(a) * deep / 5, y + math.sin(a) * deep / 5, LAKE + 75 + level * 138), (0, 0, math.degrees(a)))
    for k in range(46):
        a = math.radians(90 + k * 4)
        if abs(math.sin(a) * 940) < 235 or 88 < math.degrees(a) < 96:
            continue
        p.add(kit.stone(70, 64, 30), "wall_trim", (CENTRE[0] + math.cos(a) * 935, CENTRE[1] + math.sin(a) * 935, 2), (0, 0, math.degrees(a)))


def paths(s):
    """Carpets, and the two channels that lead to the altar."""
    c, b = s.part("Carpets"), s.part("Channels")
    worn = lambda x, y: 0.66 + 0.06 * wobble(x * 1.3, y * 1.3)
    holy.strip(c, [(660, 80), (-10, 80)], 300, "soaked_carpet", 1.0, 300, 1.0, worn)
    holy.strip(c, [(120, 230), (120, 2250)], 260, "soaked_carpet", 1.0, 300, 1.0, worn)
    holy.strip(c, [(-10, MIDDLE), (1900, MIDDLE)], 300, "soaked_carpet", 1.0, 300, 1.0, worn)
    holy.strip(c, [(1640, 2550), (1640, 3900)], 260, "soaked_carpet", 1.0, 300, 1.0, worn)
    holy.strip(c, [(1840, 7640), (3760, 7640)], 260, "soaked_carpet", 1.0, 300, 1.0, worn)
    # They flank the carpets, run around the font in the crypt, and cross the lake on the bridge
    lines = [[(700, -130), (-60, -130), (-60, 2610), (1460, 2610), (1460, 4230), (1610, 4440)], [(700, 290), (300, 290), (300, 2190), (1950, 2190), (1950, 2610), (1820, 2610), (1820, 4230), (1710, 4440)],
             [(1610, 4780), (1780, 4990), (1780, 6110), (1650, 6110), (1650, 7820), (3720, 7820)], [(1710, 4780), (2140, 5210), (2140, 6170), (2390, 6170), (2390, 7460), (3720, 7460)]]
    for line in lines:
        holy.channel(b, line, 30)
    # The sanctum: one great ring with seven basins, and a single stream that leaves it for the altar
    ring = lambda r, n=44: [(CENTRE[0] + math.cos(math.tau * k / n) * r, CENTRE[1] + math.sin(math.tau * k / n) * r) for k in range(n + 1)]
    holy.strip(c, ring(806), 46, "gilded_relief", 1.0, 300, tone=lambda x, y: 0.6)
    holy.channel(b, ring(750), 34)
    for side in (-1, 1):
        holy.channel(b, [(3700, CENTRE[1] + 180 * side), (3840, CENTRE[1] + 180 * side)], 30)
    holy.channel(b, [(4860, 7560), (5470, 7560)], 46)
    for x, y in ring(750, 7)[:-1]:
        holy.pool(b, (CENTRE[0] * 2 - x, y), 50, random, 4.4, rough=0.0, rim=True)


# Building

def back_wall(p, x, y0, y1, height, piers, rng, material="wall_brick", ruin=0.0):
    """Closes a room up the screen: masonry with a gilded band, a dark foot and pilasters."""
    kit.wall(p, (x + 35, y0), (x + 35, y1), height, 70, ruin=ruin, material=material)
    holy.frieze(p, (x - 4, y0), (x - 4, y1), 22, 44, 22, "altar_marble", (1.5, 1.35, 1.5))
    holy.frieze(p, (x - 4, y0), (x - 4, y1), 56, 20, 16)
    for y in piers:
        holy.pilaster(p, x, y, height * (1 - ruin * ((y - y0) / (y1 - y0))) - 16, 0, rng)


def mass(p, x0, x1, y0, y1, top, rng, windows=()):
    """The rest of the castle behind a wall: dark, and here and there somebody is awake."""
    size = kit.TILE["wall_brick"]
    dark, low = (0.4, 0.36, 0.44), (0.16, 0.13, 0.19)
    for k in range(max(1, round((y1 - y0) / 500))):
        n = max(1, round((y1 - y0) / 500))
        a, b, t = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n, top + rng.uniform(-50, 50)
        quad = [(x0, a, LAKE), (x0, b, LAKE), (x0, b, t), (x0, a, t)]
        holy.facing(p, quad, [(q[1] / size, q[2] / size) for q in quad], "wall_brick", (-1, 0, 0), [low, low, dark, dark])
        quad = [(x0, a, t), (x0, b, t), (x1, b, t), (x1, a, t)]
        holy.facing(p, quad, [(q[1] / 330, q[0] / 330) for q in quad], "roof_tiles", colors=[dark, dark, low, low])
        for m in range(4):
            p.add(kit.stone(66, 74, 44), "wall_trim", (x0 + 6, a + (b - a) * (m + 0.5) / 4, t + 16), tint=dark)
    for y in (y0, y1):
        quad = [(x0, y, LAKE), (x1, y, LAKE), (x1, y, top - 50), (x0, y, top - 50)]
        holy.facing(p, quad, [(q[0] / size, q[2] / size) for q in quad], "wall_brick", (0, 1 if y == y1 else -1, 0), [low, low, dark, dark])
    for y, z in windows:
        holy.lancet(p, (x0, y, z), 74, 150, int(y) % 2)


def prop(s, thing, x, y, yaw=0.0, scale=1.0, block=0, z=0.0):
    """block is half the side of the wall around it, or its two halves."""
    s.put(thing, (x, y, z), yaw, scale)
    if block:
        a, b = block if isinstance(block, tuple) else (block, block)
        s.block(x - a, x + a, y - b, y + b)


def brazier(s, x, y, candelas=26, shadows=False, size=150, scale=1.1, color=FIRE, z=0.0):
    s.put(kit.brazier(), (x, y, z), (x + y) % 90, scale)
    s.effect("flame", (x - 4, y, z + 80 * scale), size, FLAME)
    s.light((x - 42, y, z + 230), color, candelas * 1.6, 1250, 0.24, shadows)
    if edge(x, y) < 0 and z == 0:
        s.block(x - 40, x + 40, y - 40, y + 40)


def candlelight(s, x, y, candelas=14, radius=760, z=250, shadows=False):
    """Stands for the candles around it, so it hangs high enough to leave no spot on the floor."""
    s.light((x, y, z), CANDLE, round(candelas * 2.6), round(radius * 1.35), 0.16, shadows)


# The places, one after another

def stair_hall(s, rng):
    put = functools.partial(prop, s)
    p = s.part("GreatStair")
    # Down from the courtyard, whose light is the last that is not red
    kit.stairs(p, (690, 80, 0), 560, 15, 32, 52)
    for i in range(15):
        x, z = 690 + 52 * i, 32 * (i + 1) + 3
        for y0, y1, material, size in ((-70, 230, "soaked_carpet", 300), (-170, -128, "altar_blood", 250), (288, 330, "altar_blood", 250)):
            u = lambda y: (y - y0) / (y1 - y0) if size == 300 else y / size
            top = [(x - 6, y0, z), (x - 6, y1, z), (x + 48, y1, z), (x + 48, y0, z)]
            holy.facing(p, top, [(u(q[1]), -(q[0] * 1.6) / size) for q in top], material)
            front = [(x - 7, y0, z - 32), (x - 7, y1, z - 32), (x - 7, y1, z), (x - 7, y0, z)]
            holy.facing(p, front, [(u(q[1]), -((x - 6) * 1.6 + (z - q[2])) / size) for q in front], material, (-1, 0, 0), [(0.7,) * 3] * 4)
    for side in (-1, 1):
        y = 80 + side * 318
        for k in range(5):
            kit.wall(p, (680 + k * 170, y), (850 + k * 170, y), 120 + 104 * k, 64)
        put(holy.mourner(1 if side < 0 else 2, 270), 655, y + side * 12)
    w = s.part("StairWalls")
    back_wall(w, 740, -820, -290, 470, (-740, -380), rng)
    back_wall(w, 740, 450, 1000, 470, (540, 930), rng)
    for y, kind in ((-560, 1), (735, 0)):
        holy.lancet(w, (740, y, 96), 190, 340, kind)
    kit.wall(w, (700, -800), (-200, -800), 400, 76, ruin=0.6)
    kit.wall(w, (700, 960), (380, 960), 430, 76, ruin=0.15)
    kit.wall(w, (-140, 960), (-500, 960), 110, 76, ruin=0.4)
    top = s.part("CourtyardDoor")
    for side in (-1, 1):
        holy.pilaster(top, 1560, 80 + side * 210, 1000, 0, rng)
        kit.wall(top, (1600, 80 + side * 170), (1600, 80 + side * 620), 1060, 80)
    kit.arch(top, (1560, 80, 760), 165, 70, 90, 13, 46)
    top.add(shapes.box(8, 330, 420, 0), "crystal", (1700, 80, 690), tint=(0.5, 0.2, 0.5))
    s.put(kit.lantern(), (1548, -100, 720))
    s.effect("mist", (1500, 80, 560), 420, (0.62, 0.22, 0.5))
    s.light((1360, 80, 660), MAGENTA, 60, 1150)
    brazier(s, 560, -330, 30, True)
    brazier(s, 560, 490, 30, False)
    put(holy.candle_bank(1), 700, -560, 0)
    put(holy.candle_bank(2), 700, 735, 0)
    for x, y, n in ((610, -250, 1), (600, 400, 2), (-430, -600, 3), (-400, 760, 1), (350, 850, 2), (620, 850, 3)):
        put(holy.candle_floor(n), x, y, x % 90)
    candlelight(s, -330, 690, 12, 700)
    candlelight(s, -350, -560, 12, 700)
    for y, seed in ((-250, 1), (410, 2)):
        s.put(siege.wall_banner(seed, HELD), (735, y - 80 if y < 0 else y + 80, 420), 0, 0.9)
    for x, y, yaw, kind in ((130, -640, 100, 0), (-400, 420, 20, 3), (-400, -250, 200, 1)):
        put(forest.corpse(kind), x, y, yaw)
    put(forest.body_heap(1), 480, -600, 20, block=66)
    put(holy.pier(1, 250, True), -420, -640, block=60, scale=0.5)
    put(kit.rubble(1), -420, 120)
    put(kit.rubble(2), 500, 830, 50)
    blood(s, [(130, -630, 240), (-400, 430, 230), (-400, -240, 230), (480, -590, 340)])


def nave(s, rng):
    put = functools.partial(prop, s)
    w = s.part("NaveWalls")
    back_wall(w, 2380, 1180, 3620, 640, (1250, 1590, 1900, 2900, 3210, 3550), rng)
    for y, kind in ((1420, 0), (1745, 1), (3055, 0), (3380, 1)):
        holy.lancet(w, (2380, y, 104), 210, 440, kind)
    holy.lancet(w, (2380, MIDDLE, 560), 300, 400, 0)
    cast = s.part("WindowLight")
    for y, kind in ((1745, 1), (3055, 0)):
        holy.glow_on_floor(cast, (2350, y), 200, 330, kind, 30)
    # The sides of the aisles, whole above and broken below
    kit.wall(w, (2400, 1215), (360, 1215), 560, 76, ruin=0.45)
    kit.wall(w, (2400, 3590), (1880, 3590), 560, 76)
    kit.wall(w, (1400, 3590), (-330, 3590), 420, 76, ruin=0.72)
    for k, x in enumerate((700, 1150, 1600, 2050)):
        holy.lancet(w, (x, 1253, 96), 170, 300, k % 2, -90)
        if x not in (1600,):
            holy.lancet(w, (x, 3551, 96), 170, 260, (k + 1) % 2, 90)
    piers = [holy.pier(1, 440), holy.pier(2, 440), holy.pier(3, 300, True), holy.pier(4, 190, True)]
    for side, rows in ((-1, ((560, 2), (1000, 1), (1480, 0), (1960, 1))), (1, ((-260, 3), (160, 3), (580, 2), (1000, 0), (1960, 1)))):
        for x, kind in rows:
            s.put(piers[kind], (x, MIDDLE + side * 872, 0), x % 360)
    put(holy.organ(), 2230, MIDDLE)
    s.light((1990, MIDDLE, 330), MOONRED, 40, 1300)
    for side, seed in ((-1, 1), (1, 2)):
        put(holy.candle_bank(seed), 2150, MIDDLE + side * 560, 0, 1.15)
        put(holy.candelabrum(seed), 1950, MIDDLE + side * 440, block=24)
        candlelight(s, 2010, MIDDLE + side * 560, 26, 900, shadows=side < 0)
    # A few benches are left, close to the aisles
    rows = ((760, "toppled", "whole"), (1090, "whole", "toppled"), (1420, "whole", "whole"))
    for i, (x, left, right) in enumerate(rows):
        for y, state in ((1790, left), (3010, right)):
            x -= 130 * (y > MIDDLE)  # Clear of the way to the crypt
            put(holy.pew(1 + i % 3, state), x, y + (i * 37 % 50) - 25, (i * 53 % 22) - 11 if state == "whole" else i * 47 % 60 - 30, block=(34, 128) if state == "whole" else (60, 120) if state == "toppled" else 0)
    for x, y, yaw in ((360, 1420, 20), (1000, 3400, 70), (1880, 1400, -30)):
        put(holy.pew(1 + x % 3, "smashed"), x, y, yaw)
    put(holy.fallen_chandelier(), 980, 2400, 20, 1.1, block=92)
    candlelight(s, 900, 2400, 22, 950, shadows=True)
    for side, x, seed in ((-1, 760, 1), (-1, 1240, 2), (-1, 1720, 3), (1, 380, 2), (1, 800, 3), (1, 1230, 1)):
        y = MIDDLE + side * 1040
        put(holy.candle_bank(1 + seed % 2), x + 30, MIDDLE + side * 1100, -90 * side, 0.95)
        s.put(holy.spool(seed, 120, 250), (x + 180, y, 520))
    candlelight(s, 1180, 1400, 24, 1100)
    candlelight(s, 560, 3420, 17, 850)
    for side in (-1, 1):
        put(holy.mourner(3, 240), 2040, MIDDLE + side * 760)
        s.put(holy.chandelier(1), (2180, MIDDLE + side * 980, 720))
    for x, y, n in ((2070, 2130, 1), (2070, 2670, 2), (-280, 1660, 3), (-285, 2780, 1), (1300, 1570, 2), (700, 3235, 3), (-285, 1980, 2), (2050, 1700, 1), (760, 1560, 3), (2060, 3100, 3)):
        put(holy.candle_floor(n), x, y, x % 90)
    # The congregation
    for i, (x, y) in enumerate(((760, 1480), (1240, 1500), (1340, 1440), (560, 3330), (1130, 3330), (2080, 1880), (2080, 2930), (2090, 3010))):
        put(KNEELING(i % 3), x + 6, y + (i * 31 % 24), (i * 41 % 30) - 15)
    for x, y, yaw, kind in ((420, 1690, 90, 0), (-240, 2940, 10, 1), (400, 3110, 100, 3), (1930, 1750, 200, 2)):
        put(forest.corpse(kind), x, y, yaw)
    for x, y, yaw in ((-260, 3130, 0), (560, 1540, 30), (1420, 3280, 60)):
        put(kit.rubble(int(abs(x)) % 3), x, y, yaw)
    low = [holy.balustrade(1), holy.balustrade(2, broken=True)]
    for k, y in enumerate(range(1320, 3560, 212)):
        put(low[1 if k % 3 == 1 else 0], -385, y, z=10)
    blood(s, [(420, 1690, 240), (-240, 2940, 230), (400, 3120, 230), (1930, 1750, 240), (980, 2420, 380), (760, 1460, 200), (1250, 1480, 200), (1130, 3350, 200)])


@functools.lru_cache(maxsize=None)
def KNEELING(seed):
    """Somebody who prays, and has done so for a very long time."""
    import deadkit
    p, rng = kit.Part(f"Kneeling{seed}"), random.Random(seed + 4000)
    r = lambda k=3: rng.uniform(-k, k)
    # Looks up the screen, towards the altar
    deadkit.lay(p, {"head": (22 + r(), r(6), 76), "neck": (14, 0, 68), "hip": (-10, 0, 22), "elbowL": (26, 20, 46), "elbowR": (26, -20, 46), "handL": (40, 4, 60), "handR": (40, -4, 60),
                    "kneeL": (22, 10, 8), "kneeR": (22, -10, 8), "footL": (-22, 11, 7), "footR": (-22, -11, 7)}, (2, 1, 3)[seed], deadkit.HEAP, ((0.5, 0.4, 0.42), (0.4, 0.38, 0.46), (0.6, 0.46, 0.42))[seed], lost=("head",) if seed == 1 else (), droop=60, yaw=r(16), lean=-30)
    wood_pool = random.Random(seed)
    holy.wax_pool(p, wood_pool, (58, -18, 0), 4, 12)
    return p


def crypt(s, rng):
    put = functools.partial(prop, s)
    w = s.part("CryptWalls")
    kit.wall(w, (1385, 3560), (1385, 3800), 90, 60, ruin=0.3)
    kit.wall(w, (1915, 3560), (1915, 3800), 420, 70)
    back_wall(w, 2400, 3740, 5540, 500, (), rng, "bone_wall")
    for k, y in enumerate((3960, 4290, 4640, 4990, 5320)):
        holy.niche(w, (2396, y, 74), 124, 240, rng, k % 2)
    holy.frieze(w, (2396, 3760), (2396, 5520), 352, 26, 22)
    for y in (4125, 4465, 4815, 5155):
        for k in range(3):
            holy.deadkit.head(w, 2, (2374, y - 34 + 34 * k, 372), rng.uniform(-20, 20), 0, 1.3, lod=holy.deadkit.HEAP)
    kit.wall(w, (2400, 3780), (1890, 3780), 480, 76, material="bone_wall")
    kit.wall(w, (1390, 3780), (900, 3780), 260, 76, ruin=0.7, material="bone_wall")
    kit.wall(w, (2400, 5500), (2215, 5500), 480, 76, material="bone_wall")
    kit.wall(w, (1705, 5500), (900, 5500), 330, 76, ruin=0.72, material="bone_wall")
    pillars = [holy.bone_pillar(1), holy.bone_pillar(2), holy.bone_pillar(3, 150, True)]
    for x, y, kind in ((2330, 3830, 0), (2330, 5450, 1), (1890, 3800, 1), (1390, 3800, 2), (930, 3810, 2), (2210, 5480, 0), (1700, 5480, 2), (930, 5470, 2)):
        put(pillars[kind], x, y, x % 360)
    shut, other, opened = holy.sarcophagus(1), holy.sarcophagus(2), holy.sarcophagus(3, "open")
    for x, y, tomb, yaw in ((1310, 4240, shut, 0), (1310, 5050, opened, 0), (2200, 4260, opened, 4), (2200, 4950, other, -3)):
        put(tomb, x, y, yaw, block=(64, 126))
    # The middle: all skulls that had no place in the walls, on a stone that the channel feeds
    b = s.part("CryptFont")
    holy.pool(b, (1660, 4610), 190, rng, 4.2, rough=0.0, sides=28, rim=True)
    put(holy.skull_heap(1, 1.5), 1660, 4610, block=112)
    candlelight(s, 1560, 4610, 30, 1000, shadows=True)
    for x, y, n in ((2270, 4060, 1), (2275, 4460, 2), (2275, 4760, 3), (2270, 5150, 1), (1060, 4360, 2), (1040, 5240, 3), (1900, 3920, 1), (1100, 3920, 2), (1690, 5380, 3), (1520, 3880, 1)):
        put(holy.candle_floor(n), x, y, y % 90)
    for x, y, seed, size in ((2200, 4640, 2, 1.0), (1010, 4650, 3, 0.9), (1030, 4050, 2, 0.75), (1500, 5390, 3, 0.85)):
        put(holy.skull_heap(seed, 1.0), x, y, y % 360, size, block=62 * size)
    candlelight(s, 2200, 4300, 20, 800)
    candlelight(s, 2200, 4980, 20, 800)
    candlelight(s, 1070, 4760, 19, 950)
    for y, seed in ((4130, 1), (5170, 2)):
        s.put(holy.chandelier(2, 200, 74), (2280, y, 560))
    s.light((1660, 4610, 620), VIOLET, 26, 1300)
    for x, y, yaw, kind in ((1160, 3930, 100, 2), (2210, 5330, 140, 0), (1050, 4830, 10, 3)):
        put(forest.corpse(kind), x, y, yaw)
    for k, y in enumerate(range(3900, 5460, 212)):
        put(holy.balustrade(2, broken=True) if k % 2 else holy.balustrade(1), 890, y, z=10)
    blood(s, [(1160, 3940, 240), (2210, 5330, 230), (1050, 4840, 220), (1310, 5060, 320), (2200, 4270, 320)])


def gallery(s, rng):
    put = functools.partial(prop, s)
    w = s.part("GalleryWalls")
    kit.wall(w, (1705, 5510), (1705, 5930), 84, 60, ruin=0.4)
    kit.wall(w, (2215, 5510), (2215, 5930), 440, 70)
    kit.wall(w, (2560, 5940), (2210, 5940), 440, 76)
    kit.wall(w, (1710, 5940), (1540, 5940), 120, 76, ruin=0.5)
    kit.wall(w, (2560, 8300), (1540, 8300), 470, 76, ruin=0.75)
    rail, gap = [holy.balustrade(1), holy.balustrade(2)], holy.balustrade(3, broken=True)
    for k, y in enumerate([6060 + 200 * i for i in range(7)] + [7960, 8160]):
        put(gap if k in (2, 5) else rail[k % 2], 2535, y)
    for k, y in enumerate([6040 + 210 * i for i in range(11)]):
        put(gap if k % 4 == 1 else rail[k % 2], 1540, y, z=10)
    for y in (6000, 7370, 7910, 8250):
        put(holy.pier(5, 380 if y != 7370 else 330, y in (7370,)), 2580, y)
    # Across the lake the castle drains through two faces as large as doors
    far = s.part("LakeWall")
    back_wall(far, 3900, 5250, 6760, 760, (5330, 5760, 6190, 6620), rng)
    kit.wall(far, (3935, 5250), (3935, 6760), 30 - LAKE, 76, LAKE)
    for k, y in enumerate((5545, 5975, 6405)):
        holy.lancet(far, (3900, y, 190), 200, 420, k % 2)
        s.put(holy.spout(1 + k, 340), (3880, y, 15), 0, 1.0)
        holy.pool(far, (3700, y), 135, rng, LAKE + 4, rough=0.12, sides=26)
        s.effect("mist", (3640, y, LAKE + 70), 420, (0.8, 0.2, 0.2))
    s.light((3560, 5900, -60), CRIMSON, 60, 1500)
    s.light((2900, 6700, -130), CRIMSON, 34, 1300)
    for k, (x, y, z) in enumerate(((3000, 6180, 420), (3260, 6560, 460), (2960, 6900, 400), (2900, 8180, 400))):
        s.put(holy.spool(1 + k % 3, 120, 330), (x, y, z), k * 40)
        siege.beam(far, (x - 20, y - 300, z + 6), (x + 20, y + 300, z + 2), 9, (0.34, 0.27, 0.26), "rusted_iron")
    # Foundations of halls that stood here once
    for x, y, top in ((2900, 6420, -60), (3350, 6850, -30), (3050, 8600, -50), (3500, 8880, 60)):
        holy.drum(far, (x, y), (78, 66), LAKE, top, 12, "wall_brick", dark=0.4, top="wall_trim")
    put(holy.mourner(1, 260), 2440, 6070, 0, block=54)
    put(holy.mourner(2, 260), 2440, 8170, 0, block=54)
    brazier(s, 2420, 7330, 30, True)
    brazier(s, 2420, 7950, 30, False)
    candlelight(s, 2330, 6260, 20, 850)
    candlelight(s, 1700, 6780, 15, 800)
    candlelight(s, 1720, 8080, 15, 800)
    put(holy.candle_bank(1), 2460, 6500, 0, block=(40, 92))
    put(holy.candle_bank(2), 1900, 8215, 90, block=(92, 40))
    for x, y, n in ((2420, 6250, 1), (1680, 6700, 2), (1670, 6870, 3), (1680, 8060, 1), (2420, 6900, 2), (1670, 6080, 3), (2320, 8170, 2), (1700, 7480, 1)):
        put(holy.candle_floor(n), x, y, y % 90)
    for k, (x, y) in enumerate(((2545, 6470), (2548, 6930), (1545, 6250), (2546, 7080))):
        s.put(river.reaching(1 + k % 2), (x, y, 14), k * 50 - 60)
    put(holy.pew(1, "smashed"), 1560, 7200, 90, 0.7)
    put(kit.rubble(0), 2450, 6740, 30)
    put(forest.body_heap(2), 1690, 7720, 120, block=66)
    for x, y, yaw, kind in ((1700, 6330, 10, 0), (1710, 7080, 200, 2), (2110, 8160, 100, 3)):
        put(forest.corpse(kind), x, y, yaw)
    for side in (-1, 1):
        for k in range(6):
            put(gap if (k, side) in ((2, 1), (4, -1)) else rail[k % 2], 2660 + 205 * k, CENTRE[1] + side * 250, 90)
        put(holy.pier(6, 200, True), 3790, CENTRE[1] + side * 262, scale=0.8)
    blood(s, [(1710, 6340, 240), (1720, 7080, 240), (2110, 8160, 230), (1730, 7710, 330)])


def sanctum(s, rng):
    put = functools.partial(prop, s)
    w = s.part("SanctumWalls")
    at = lambda a, r=960: (CENTRE[0] + math.cos(math.radians(a)) * r, CENTRE[1] + math.sin(math.radians(a)) * r)
    # Walls from the apse around both sides, lower and lower towards the camera
    corners = [(-100, 90), (-78, 230), (-56, 420), (-34, 560)]
    for (a, _), (b, high) in zip(corners, corners[1:]):
        kit.wall(w, at(b), at(a), high, 84, ruin=0.3)
        m = (a + b) / 2
        if high > 300:
            holy.lancet(w, (*at(m, 893), 100), 190, 330, int(high) % 4 // 2, m)
    kit.wall(w, at(34), at(56), 560, 84)
    kit.wall(w, at(56), at(74), 430, 84, ruin=0.15)
    holy.lancet(w, (*at(45, 893), 100), 190, 330, 1, 45)
    for a, high, broken in ((-100, 160, True), (-78, 260, True), (-56, 440, False), (-34, 520, False), (34, 520, False), (56, 440, False), (74, 400, False), (104, 180, True)):
        s.put(holy.pier(7 if not broken else 8, high, broken, False), (*at(a, 950), 0), a)
        if high > 400 and abs(a) > 30:
            # Ribs of the vault still reach for the middle
            for k in range(6 if abs(a) < 50 else 4):
                t = math.radians(8 + k * 11)
                x, y = at(a, 950 - 330 * (1 - math.cos(t)))
                w.add(kit.stone(44, 40, 60, 0.05), "wall_trim", (x, y, high + 20 + 330 * math.sin(t)), (0, 90 - math.degrees(t) - 90, a))
    for side in (-1, 1):
        kit.wall(w, (WINDOW_X, CENTRE[1] + side * 560), (at(34)[0] - 20, CENTRE[1] + side * 560), 620, 84)
    # The great window, and behind it the moon, far too near
    z0, r, x = 330, 262, WINDOW_X
    for row in range(19):
        z = 20 + row * 40
        gap = math.sqrt(max(0.0, (r + 22) ** 2 - (z - z0) ** 2))
        torn = 130 * smooth(60, 420, z) if z < 640 else 130
        for side in (-1, 1):
            # To the right the wall is open down to a man's height
            y, end = gap, 600
            if side > 0 and z > 90:
                end = min(end, max(gap + 46 + rng.uniform(0, 34), 300 + rng.uniform(-10, 30)))
            while y < end - 12:
                wide = min(rng.uniform(70, 118), end - y)
                w.add(kit.stone(84, wide - 3, 39, 0.05), "wall_trim", (x + rng.uniform(-3, 3), CENTRE[1] + side * (y + wide / 2), z), tint=(0.86, 0.8, 0.9))
                y += wide
    for k in range(34):
        a = math.tau * k / 34
        w.add(kit.stone(104, math.tau * (r + 14) / 34 - 2, 38, 0.06), "wall_trim", (x - 12, CENTRE[1] + math.cos(a) * (r + 15), z0 + math.sin(a) * (r + 15)), (math.degrees(a) - 90, 0, 0))
        w.add(shapes.box(14, math.tau * (r + 44) / 34, 12, 0.1), "gilded_relief", (x - 54, CENTRE[1] + math.cos(a) * (r + 40), z0 + math.sin(a) * (r + 40)), (math.degrees(a) - 90, 0, 0), tint=holy.GILT)
    g = s.part("GreatWindow")
    quad = [(x - 6, CENTRE[1] - r - 6, z0 - r - 6), (x - 6, CENTRE[1] + r + 6, z0 - r - 6), (x - 6, CENTRE[1] + r + 6, z0 + r + 6), (x - 6, CENTRE[1] - r - 6, z0 + r + 6)]
    holy.facing(g, quad, [(0, 0), (1, 0), (1, 1), (0, 1)], "glass_rose", (-1, 0, 0))
    m = s.part("RedMoon")
    mx, my, mz, mr = x + 560, CENTRE[1] + 330, -20, 470
    quad = [(mx, my - mr, mz - mr), (mx, my + mr, mz - mr), (mx, my + mr, mz + mr), (mx, my - mr, mz + mr)]
    holy.facing(m, quad, [(0, 0), (1, 0), (1, 1), (0, 1)], "red_moon", (-1, 0, 0))
    s.effect("mist", (x + 300, CENTRE[1] + 380, 40), 560, (0.9, 0.3, 0.24))
    siege.rubble_fan(w, (x - 30, CENTRE[1] + 430, 0), 300, 240, 150, rng, 46)
    s.light((x - 170, CENTRE[1] + 60, 420), MOONRED, 120, 1700, 0.0, True)
    # Her loom, and what she works for
    s.put(holy.loom(), (LOOM_X, CENTRE[1], 0))
    s.put(holy.altar(), (*ALTAR, 0))
    candlelight(s, 5420, CENTRE[1] - 330, 14, 950)
    candlelight(s, 5420, CENTRE[1] + 330, 14, 950)
    anchors = [(LOOM_X - 30, CENTRE[1] + side * (60 + 62 * k), 470 - 14 * k) for side in (-1, 1) for k in range(4)]
    spokes = [at(180 + 360 * k / 7, 750) for k in range(7)]
    spokes = [q for q in spokes if abs(q[1] - CENTRE[1]) > 200]
    she, held = sleepers.sleeper("SleepingWeaver", "BloodWeaver", BOSS_AT, ("shroud", "span_", "trail_"))
    s.parts.append(she)
    # What holds her arms up, and what leads from her gown to the basins. The game takes it away with her: she has torn it off.
    for side, bone in ((1, "fore_l"), (-1, "fore_r")):
        wrist = held(bone, (20, 81 * side, 200))
        she.add(shapes.tube([tuple(w + d for w, d in zip(wrist, (math.cos(0.9 * j) * 7, math.sin(0.9 * j) * 7, j * 1.6 - 11))) for j in range(15)], [1.8] * 15, 4), holy.THREAD)
        for k, a in enumerate(q for q in anchors if (q[1] - BOSS_AT[1]) * side > 0):
            middle = tuple((u + v) / 2 - (10 + 5 * k if j == 2 else 0) for j, (u, v) in enumerate(zip(a, wrist)))
            she.add(shapes.tube([a, middle, wrist], [1.6] * 3, 3), holy.THREAD)
    for x, y in spokes:
        a = math.atan2(y - BOSS_AT[1], x - BOSS_AT[0])
        start = (BOSS_AT[0] + math.cos(a) * 192, BOSS_AT[1] + math.sin(a) * 186, 6)
        she.add(shapes.tube([start, ((start[0] + x) / 2, (start[1] + y) / 2, 5), (x, y, 5)], [3.2, 2.4, 1.8], 4), holy.THREAD)
    s.light((4560, CENTRE[1], 420), (1.0, 0.34, 0.3), 14, 1100)
    for a in (-66, -45, 45, 64):
        # Her spools hang where she can reach them
        px, py = at(a, 830)
        s.put(holy.spool(1 + abs(a) % 3, 130, 130), (px, py, 440), a)
        s.put(holy.hooks(1 + abs(a) % 2, (90, 130, 70)), (*at(a + 9, 905), 430), a, 0.8)
    for a, seed in ((-90, 1), (-64, 2), (-44, 1), (44, 2), (60, 1)):
        put(holy.candle_bank(seed), *at(a, 860), a)
    brazier(s, *at(-128, 800), 30, True)
    brazier(s, *at(128, 800), 30, False)
    wax = [holy.candle_floor(4, 20, 46), holy.candle_floor(5, 24, 54), holy.candle_floor(6, 16, 40)]
    for k, a in enumerate((-112, -98, -76, -54, -36, -28, 28, 36, 52, 70, 112, 140, -142, 156, -156)):
        put(wax[k % 3], *at(a, 858 + k % 3 * 10), a)
    for k, (x, y) in enumerate(((5440, 7330), (5445, 7950), (5420, 7440), (5425, 7850), (5500, 7200), (5500, 8090))):
        put(wax[k % 3], x, y, k * 40)
    for a in (-120, -96, 118, 150, -150, 136, -136):
        x, y = at(a, 905)
        put(holy.balustrade(1 if a % 4 else 2), x, y, a + 180, 1.0)
    for side in (-1, 1):
        put(holy.mourner(3, 300), 5500, CENTRE[1] + side * 500, side * 20)
    for k, (x, y) in enumerate(((5390, 7170), (5330, 7090), (5390, 8110), (5330, 8190))):
        put(KNEELING(k % 3), x, y, math.degrees(math.atan2(7640 - y, 5040 - x)))
    for x, y, yaw, kind in ((3990, 7170, 40, 2), (4010, 8120, 140, 0)):
        put(forest.corpse(kind), x, y, yaw)
    blood(s, [(3990, 7180, 240), (4010, 8120, 230), (5040, 7640, 640)])
    # The way out, and the first light that comes from no fire
    o = s.part("WayOut")
    kit.wall(o, (4870, 8540), (4870, 9330), 440, 76)
    kit.wall(o, (4335, 8560), (4335, 9330), 74, 62, ruin=0.3)
    kit.wall(o, (4335, 8520), (4335, 9340), 14 - LAKE, 70, LAKE)
    kit.wall(o, (4900, 9340), (4760, 9340), 460, 76)
    kit.wall(o, (4440, 9340), (4320, 9340), 130, 76)
    for x in (4770, 4430):
        o.add(kit.stone(60, 96, 210, 0.03), "wall_trim", (x, 9325, 105))
    holy.lancet(o, (4835, 8900, 110), 180, 280, 0)
    s.light((4600, 9420, 180), DAWN, 46, 1100)
    s.effect("mist", (4600, 9420, 60), 360, (0.4, 0.5, 0.7))
    put(holy.candle_floor(1), 4750, 8600)
    put(holy.mourner(1, 250), 4790, 9230)
    holy.strip(s.part("OutCarpet"), [(4600, 8480), (4600, 9320)], 260, "soaked_carpet", 1.0, 300, 1.0)


def surroundings(s, rng):
    """The rest of the castle, and the drowned halls below."""
    p = s.part("Castle")
    mass(p, 860, 2300, -3600, -760, 1150, rng, ((-1100, 420), (-1500, 300)))
    mass(p, 1500, 2420, 640, 1120, 900, rng)
    mass(p, 2520, 3700, 1000, 3800, 980, rng, ((1500, 760), (3300, 760)))
    mass(p, 2520, 3600, 3800, 5240, 820, rng, ((4300, 640), (4900, 620)))
    mass(p, 4040, 5300, 5000, 6560, 1040, rng, ((5700, 840),))
    mass(p, 5400, 6800, 5600, 6900, 900, rng, ((6400, 640),))
    mass(p, 5600, 6900, 8420, 9900, 820, rng, ((8800, 560),))
    mass(p, 4980, 5600, 8760, 10400, 700, rng, ((9300, 480), (9800, 430)))
    mass(p, 7300, 8000, 6700, 8900, 300, rng)
    ruins = s.part("Drowned")
    for x, y, r, top in ((-1000, -300, 70, -130), (-1150, 700, 84, -60), (-900, 1500, 64, -180), (-1050, 2300, 90, -90), (-900, 3200, 70, -40), (250, 3980, 76, -70), (480, 4700, 84, -130), (-200, 4400, 70, -40), (330, 5450, 70, -60),
                         (1180, 5860, 64, -90), (900, 6500, 84, -110), (1050, 7300, 72, -70), (850, 8150, 84, -130), (1500, 8750, 70, -60), (2300, 8800, 80, -90), (3700, 9200, 84, -100), (4000, 9000, 60, -150), (-900, -1100, 80, -80), (200, -1250, 74, -60), (2900, 9400, 74, -40), (3900, 9900, 80, -90)):
        holy.drum(ruins, (x, y), (r + 12, r), LAKE, top, 12, "wall_brick", dark=0.35, top="wall_trim")
        ruins.add(shapes.lathe([(r, top - 46), (r + 16, top - 30), (r + 16, top - 8), (r, top)], 12), "wall_trim", (x, y, 0))
        for _ in range(5):
            a, far = rng.uniform(0, math.tau), rng.uniform(1.3, 2.6) * r
            ruins.add(kit.stone(rng.uniform(50, 110), rng.uniform(40, 80), 50, 0.16), "wall_trim", (x + math.cos(a) * far, y + math.sin(a) * far, LAKE + 6), (rng.uniform(-24, 24), rng.uniform(-24, 24), rng.uniform(0, 90)))
    for x, y in ((-900, 200), (-850, 1300), (-950, 2700), (400, 4200), (350, 5100), (1150, 6300), (1100, 7700), (1900, 8900), (3000, 9000)):
        s.effect("mist", (x, y, LAKE + 90), 680, (0.5, 0.2, 0.26))
    for x, y in ((-700, 900), (500, 4300), (1150, 6900), (2700, 8900)):
        s.light((x, y, LAKE + 150), CRIMSON, 24, 1200)
    for x, y, z in ((2120, 1840, 190), (2120, 2960, 190), (5560, 7300, 250), (1640, 4610, 150), (700, -560, 160)):
        s.effect("smoke", (x, y, z), 130, (0.5, 0.42, 0.42))


def build():
    random.seed(97)
    s, rng = Stage(), random.Random(98)
    land(s)
    borders(s)
    foundations(s)
    paths(s)
    for place in (stair_hall, nave, crypt, gallery, sanctum, surroundings):
        place(s, rng)
    kit_ground.hang(s)
    import kit_wilds  # here, because it reads this file too
    kit_wilds.give_way(s, "bloodaltar")
    import openwood  # here, because it reads this file too
    openwood.lift(s, "bloodaltar")
    return s
