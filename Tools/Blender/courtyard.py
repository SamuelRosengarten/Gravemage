"""The castle courtyard, composed by hand for the game camera. Plain Python, no bpy: build() returns everything as data.

The player starts at the origin on a bridge over a river of blood and fights in the court beyond it. +X is up the
screen and +Y right. The fight floor is flat at Z = 0. Everything tall stands up the screen or at the sides, and what
stands down the screen stays low, so that nothing hides the fight.
"""

import math
import random

import built_parts as built
import kit
import kit_ground
import rpg_mesh as shapes

RIVER_WEST, RIVER_EAST, RIVER_Z = -430, 520, -340
COURT_WEST, COURT_EAST, COURT_SOUTH, COURT_NORTH = 560, 2700, -720, 780
BRIDGE_HALF = 215
TERRACE_Z = 175
STAIRS_Y, STAIRS_HALF = 1560, 190
RITUAL = (30, 1900)
# How the game looks at this area. Lower and wider than elsewhere, with the player below the middle, so that the castle shows.
CAMERA = {"pitch": 33, "fov": 48, "arm": 2050, "ahead": 110}

# FRPGStageLook in Source/RPG/World/RPGStage.h explains the values.
# As CALM in openwood.py, which builds on this module and cannot be imported here
LOOK = {"Exposure": 0.4, "Fill": 0.3, "Sky": 2.4, "SkyColor": [0.6, 0.78, 1.0], "FillColor": [0.6, 0.78, 1.0], "Moon": 32.0, "MoonPitch": -33, "MoonColor": [1.0, 0.58, 0.3],
        "Canopy": 0.95, "CanopySize": 1200.0, "CanopyOpen": 0.36, "Haze": 0.013, "HazeColor": [0.036, 0.03, 0.028], "LightShafts": 7.0, "Bloom": 1.7, "LensFlare": 0.0, "Vignette": 0.55,
        "Saturation": 0.88, "Contrast": 1.18, "ShadowTint": [0.97, 1.0, 1.1], "LightTint": [1.05, 1.0, 0.92],
        "Life": [{"Kind": "Mist", "Count": 14}, {"Kind": "Ash", "Count": 26, "Opacity": 0.8}, {"Kind": "Leaves", "Count": 11}, {"Kind": "Drips", "Count": 3},
                 {"Kind": "Fireflies", "Count": 12, "Area": [-700, -1600, 700, -380]}]}


def _wave(text, at_once, **groups):
    """at_once is how many may be alive together. The rest waits behind the gates."""
    return {"text": text, "atOnce": at_once, "groups": [{"enemy": name, "count": count} for name, count in groups.items()]}


# The fight. Attackers come through the gates in turn, every wave feeds the circle, and then the boss rises from it.
# Balanced with Tools/Balance/simulate.py for a new player at level 1, who is level 7 or 8 when the boss rises.
# Content/Data/Courtyard.json holds the same waves. Change both, or export again.
ENCOUNTER = {
    "startY": COURT_WEST + 130,
    "gates": [[640, STAIRS_Y], [120, COURT_EAST - 130], [-560, 2430], [500, 930], [-560, 1480], [400, 2400]],
    "waves": [
        _wave("The Oathbroken still keep their watch.", 3, Oathbroken=7),
        _wave("Arrows from the dark.", 4, Oathbroken=8, GraveArcher=4),
        _wave("Something has been fed in the kennels.", 5, CarrionHound=9, Oathbroken=6, GraveArcher=3),
        _wave("A captain answers the horn.", 5, OathCaptain=1, OathVeteran=3, Oathbroken=6, GraveArcher=6),
        _wave("The graves are emptying.", 7, Oathbroken=10, CarrionHound=10, GraveArcher=6, OathVeteran=4),
        _wave("The last guard.", 7, OathCaptain=2, OathVeteran=6, GraveArcher=7, CarrionHound=7),
    ],
}

# The meadow, the bridge and the court
FLOORS = [[-620, -1500, 620, RIVER_WEST], [-BRIDGE_HALF, RIVER_WEST, BRIDGE_HALF, COURT_WEST], [COURT_SOUTH, COURT_WEST, COURT_NORTH, COURT_EAST]]


def edge(x, y):
    """Distance to the walkable ground, 0 on it."""
    return min(math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)) for x0, y0, x1, y1 in FLOORS)


WARM, MAGENTA, RED, COLD = (1.0, 0.55, 0.2), (1.0, 0.16, 0.75), (1.0, 0.07, 0.06), (0.35, 0.55, 1.0)


class Stage:
    def __init__(self):
        self.parts, self.props, self.instances = [], {}, []
        self.lights, self.fx, self.blockers = [], [], []

    def part(self, name):
        p = kit.Part(name)
        self.parts.append(p)
        return p

    def put(self, prop, at, yaw=0.0, scale=1.0):
        self.props.setdefault(prop.name, prop)
        self.instances.append({"mesh": prop.name, "at": [round(c, 1) for c in at], "yaw": round(yaw, 1), "scale": round(scale, 3)})

    def light(self, at, color, candelas, radius, flicker=0.0, shadows=False, tag=""):
        self.lights.append({"at": list(at), "color": list(color), "candelas": candelas, "radius": radius, "flicker": flicker, "shadows": shadows, "tag": tag})

    def effect(self, kind, at, size, color=(1, 1, 1)):
        self.fx.append({"kind": kind, "at": list(at), "size": size, "color": list(color)})

    def block(self, x0, x1, y0, y1):
        self.blockers.append({"min": [min(x0, x1), min(y0, y1)], "max": [max(x0, x1), max(y0, y1)]})


def floors(s):
    p = s.part("Floor")
    rng = random.Random(3)

    def sheet(x0, x1, y0, y1, material):
        verts, faces = kit.grid(x1 - x0, y1 - y0, 110)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        size = kit.TILE[material]
        for f in faces:
            # The stones are real ones: this is what lies below them
            points = [(verts[i][0] + cx, verts[i][1] + cy, -5.0 if material == "floor_flagstone" else 0.0) for i in f]
            # Grime gathers along the walls. World-aligned painting, so that sheets join without a seam.
            colors = []
            for q in points:
                edge = min(q[0] - x0, x1 - q[0], q[1] - y0, y1 - q[1])
                v = 0.6 + 0.4 * min(1.0, max(0.0, edge) / 260)
                wave = math.sin(q[0] * 0.0061 + 1.3) * math.sin(q[1] * 0.0047 + 0.4) + 0.6 * math.sin(q[0] * 0.013 + q[1] * 0.011)
                v *= 0.88 + 0.12 * wave
                v *= 0.3 if material == "floor_flagstone" else 1.0
                colors.append((v * (1.0 + 0.05 * wave), v, v * (1.0 - 0.05 * wave)))
            p.face(points, [(q[1] / size, -q[0] / size) for q in points], material, colors)

    sheet(COURT_SOUTH - 40, COURT_NORTH + 60, COURT_WEST - 40, COURT_EAST + 60, "floor_flagstone")
    sheet(-BRIDGE_HALF, BRIDGE_HALF, RIVER_WEST - 40, COURT_WEST - 40, "floor_flagstone")
    sheet(-620, 620, -1500, RIVER_WEST - 40, "ground_grass")
    own = random.Random(311)

    def worn(x, y):
        """Grime along the walls, and the way from the bridge to the stairs, where everybody walked."""
        edge = min(x - COURT_SOUTH, COURT_NORTH - x, y - COURT_WEST, COURT_EAST - y)
        wave = math.sin(x * 0.0061 + 1.3) * math.sin(y * 0.0047 + 0.4) + 0.6 * math.sin(x * 0.013 + y * 0.011)
        return (0.66 + 0.34 * min(1.0, max(0.0, edge) / 260)) * (0.94 + 0.09 * wave) * 1.05

    built.paving(p, COURT_SOUTH - 40, COURT_NORTH + 60, COURT_WEST - 40, COURT_EAST + 60, own, worn)
    built.paving(p, -BRIDGE_HALF, BRIDGE_HALF, RIVER_WEST - 40, COURT_WEST - 40, own, lambda x, y: 1.0 - 0.3 * (abs(x) / BRIDGE_HALF) ** 4, size=(54, 120))
    # Loose, tilted slabs break the flat surface where nobody fights.
    for _ in range(34):
        along = rng.choice((0, 1))
        x = rng.uniform(COURT_SOUTH + 40, COURT_NORTH - 30) if along else rng.choice((COURT_SOUTH + 55, COURT_NORTH - 60)) + rng.uniform(-25, 25)
        y = rng.choice((COURT_WEST + 60, COURT_EAST - 70)) + rng.uniform(-30, 30) if along else rng.uniform(COURT_WEST, COURT_EAST)
        if abs(x) < BRIDGE_HALF + 40 and y < COURT_WEST + 200:
            continue
        p.add(kit.stone(rng.uniform(60, 110), rng.uniform(60, 110), 14, 0.12), "wall_trim", (x, y, 2), (rng.uniform(-5, 5), rng.uniform(-5, 5), rng.uniform(0, 90)))

    d = s.part("Decals")
    d.decal("decal_rune_circle", (RITUAL[0], RITUAL[1], 1.6), 1020, 0)


def river(s):
    p = s.part("River")
    verts, faces = kit.grid(7000, RIVER_EAST - RIVER_WEST + 160, 260)
    size = kit.TILE["blood_water"]
    for f in faces:
        points = [(verts[i][0] + 900, verts[i][1] + (RIVER_EAST + RIVER_WEST) / 2, RIVER_Z) for i in f]
        p.face(points, [(q[1] / size, -q[0] / size) for q in points], "blood_water")

    banks = s.part("Banks")
    for y, x_ranges in ((RIVER_EAST + 20, ((-790, -BRIDGE_HALF), (BRIDGE_HALF, 860))), (RIVER_WEST - 20, ((-900, -BRIDGE_HALF), (BRIDGE_HALF, 900)))):
        for x0, x1 in x_ranges:
            kit.wall(banks, (x0, y), (x1, y), -RIVER_Z, 60, RIVER_Z)
    # Rock takes over where the masonry ends.
    kit.cliff(banks, [(900, RIVER_WEST - 90), (2600, RIVER_WEST - 260)][::-1], 620, 200, RIVER_Z, 11)
    kit.cliff(banks, [(-900, RIVER_WEST - 90), (-1900, RIVER_WEST - 160)], 330, 120, RIVER_Z, 12)
    # The rock on which the tower stands, over the water
    kit.cliff(banks, [(900, RIVER_EAST - 20), (1040, 235), (1900, 190), (3300, 60)], 560, 260, RIVER_Z, 13)
    for i in range(20):
        side = random.choice((RIVER_WEST + 35, RIVER_EAST - 45))
        banks.add(shapes.rock(random.uniform(35, 85), random.uniform(35, 80), random.uniform(25, 60), i, 0.3, 8, 5), "cliff_rock",
                  (random.uniform(-1500, 1800), side + random.uniform(-30, 30), RIVER_Z + 6), (0, 0, random.uniform(0, 360)), tint=(0.8, 0.7, 0.75))


def bridge(s):
    p = s.part("Bridge")
    middle, half = (RIVER_EAST + RIVER_WEST) / 2, (RIVER_EAST - RIVER_WEST) / 2
    radius = half - 130
    for x in (-BRIDGE_HALF - 8, BRIDGE_HALF + 8):
        sign = 1 if x > 0 else -1
        steps = 22
        for i in range(steps):
            y0, y1 = -half + 2 * half * i / steps, -half + 2 * half * (i + 1) / steps
            low = [RIVER_Z + math.sqrt(max(0.0, radius ** 2 - y * y)) * 0.86 for y in (y0, y1)]
            points = [(x, middle + y0, low[0]), (x, middle + y1, low[1]), (x, middle + y1, 0), (x, middle + y0, 0)]
            uvs = [(q[1] / 360, q[2] / 360) for q in points]
            shade = [(0.7,) * 3, (0.7,) * 3, (1, 1, 1), (1, 1, 1)]
            order = slice(None) if sign > 0 else slice(None, None, -1)
            p.face(points[order], uvs[order], "wall_brick", shade[order])
            # Underside of the vault
            inner = [(-BRIDGE_HALF, middle + y0, low[0]), (-BRIDGE_HALF, middle + y1, low[1]), (BRIDGE_HALF, middle + y1, low[1]), (BRIDGE_HALF, middle + y0, low[0])]
            p.face(inner, [(q[0] / 360, q[1] / 360) for q in inner], "wall_brick", [(0.35, 0.3, 0.38)] * 4)
        stones = 19
        for i in range(stones):
            a = math.pi * (i + 0.5) / stones
            at = (x + sign * 6, middle + math.cos(a) * (radius + 20), RIVER_Z + math.sin(a) * (radius + 20) * 0.86)
            p.add(kit.stone(26, 46, math.pi * radius / stones), "wall_trim", at, (math.degrees(a), 0, 0))
        kit.wall(p, (x, RIVER_WEST - 30), (x, RIVER_EAST + 30), 72, 46)
        for y in (RIVER_WEST - 30, RIVER_EAST + 30):
            for level in range(3):
                p.add(kit.stone(78, 78, 40), "wall_trim", (x, y, 20 + level * 39))
            p.add(kit.stone(94, 94, 20), "wall_trim", (x, y, 128))
        s.block(x - 40, x + 40, RIVER_WEST - 60, RIVER_EAST + 60)


def court_walls(s):
    p = s.part("Walls")
    # Down the screen: a low, broken parapet above a drop
    kit.wall(p, (COURT_SOUTH, COURT_WEST - 20), (COURT_SOUTH, 1330), 78, 58, ruin=0.35)
    kit.wall(p, (COURT_SOUTH, 2010), (COURT_SOUTH, 1480), 70, 58, ruin=0.5)
    kit.wall(p, (COURT_SOUTH, COURT_EAST), (COURT_SOUTH, 2110), 84, 58, ruin=0.3)
    kit.wall(p, (COURT_SOUTH + 10, COURT_WEST - 40), (COURT_SOUTH + 10, COURT_EAST + 60), 330, 60, -335)
    # Along the river
    kit.wall(p, (COURT_SOUTH, COURT_WEST - 15), (-BRIDGE_HALF - 60, COURT_WEST - 15), 80, 56)
    kit.wall(p, (BRIDGE_HALF + 60, COURT_WEST - 15), (COURT_NORTH, COURT_WEST - 15), 96, 56, crenels=True)
    # Up the screen: the wall that carries the terrace, open at the stairs
    kit.wall(p, (COURT_NORTH + 50, COURT_WEST - 40), (COURT_NORTH + 50, STAIRS_Y - STAIRS_HALF - 30), TERRACE_Z, 70)
    kit.wall(p, (COURT_NORTH + 50, STAIRS_Y + STAIRS_HALF + 30), (COURT_NORTH + 50, COURT_EAST + 40), TERRACE_Z, 70)
    kit.stairs(p, (COURT_NORTH - 40, STAIRS_Y, 0), STAIRS_HALF * 2, 7)
    for side in (-1, 1):
        y = STAIRS_Y + side * (STAIRS_HALF + 24)
        kit.wall(p, (COURT_NORTH - 60, y), (COURT_NORTH + 210, y), 110, 48, 0)
        kit.wall(p, (COURT_NORTH + 70, y), (COURT_NORTH + 210, y), 120, 48, 100)
    # Buttresses with sloping heads
    for y in (800, 1090, 1960, 2190, 2460):
        for level, (depth, height) in enumerate(((88, 80), (62, 60))):
            z = sum((80, 60)[:level])
            kit.stone(depth, 88 - level * 8, height, 0.03), random.random(), random.random()  # As many numbers as before
            built.buttress(p, (COURT_NORTH + 15, y, z), [(depth, 88 - level * 8, height)])
    # East side: masonry against the rock
    kit.wall(p, (COURT_NORTH + 50, COURT_EAST + 40), (330, COURT_EAST + 40), 420, 80)
    kit.wall(p, (-90, COURT_EAST + 40), (COURT_SOUTH, COURT_EAST + 40), 300, 80, ruin=0.55)
    kit.arch(p, (120, COURT_EAST + 20, 150), 170, 90, 0)
    for x in (-70, 310):
        for level in range(4):
            p.add(kit.stone(66, 96, 40), "wall_trim", (x, COURT_EAST + 20, 20 + level * 39))

    s.block(COURT_SOUTH - 60, COURT_SOUTH + 40, COURT_WEST - 60, COURT_EAST + 80)
    s.block(COURT_SOUTH, -BRIDGE_HALF - 20, COURT_WEST - 60, COURT_WEST + 25)
    s.block(BRIDGE_HALF + 20, COURT_NORTH + 60, COURT_WEST - 60, COURT_WEST + 25)
    s.block(COURT_NORTH - 45, COURT_NORTH + 120, COURT_WEST - 60, COURT_EAST + 80)
    s.block(COURT_SOUTH, COURT_NORTH + 60, COURT_EAST - 15, COURT_EAST + 100)
    # The bridgehead on the far side of the river
    s.block(-660, -600, -1500, RIVER_WEST)
    s.block(600, 660, -1500, RIVER_WEST)
    s.block(-660, 660, -1020, -960)
    s.block(-660, -BRIDGE_HALF - 20, RIVER_WEST - 70, RIVER_WEST - 10)
    s.block(BRIDGE_HALF + 20, 660, RIVER_WEST - 70, RIVER_WEST - 10)


def window(part, at, width, height, yaw=0.0):
    """Leaded glass in a stone frame, on a wall that faces the camera."""
    part.card("window_stained", (at[0] - 5, at[1], at[2]), width, height, yaw)
    part.add(kit.stone(26, width + 26, 14), "wall_trim", (at[0] - 8, at[1], at[2] - 6))


def castle(s):
    ground = s.part("Terrace")
    verts, faces = kit.grid(1300, 2300, 180)
    for f in faces:
        points = [(verts[i][0] + COURT_NORTH + 720, verts[i][1] + 1560, TERRACE_Z - 4) for i in f]
        ground.face(points, [(q[1] / 460, -q[0] / 460) for q in points], "ground_grass", [(0.8, 0.8, 0.85)] * 4)
    for f in kit.grid(330, 1500, 165)[1]:
        g = kit.grid(330, 1500, 165)[0]
        points = [(g[i][0] + COURT_NORTH + 210, g[i][1] + 1350, TERRACE_Z) for i in f]
        ground.face(points, [(q[1] / 620, -q[0] / 620) for q in points], "floor_flagstone")

    c = s.part("Chapel")
    x, y, z = COURT_NORTH + 480, 1010, TERRACE_Z
    front = x - 210
    kit.wall(c, (front, y - 340), (front, y + 340), 270, 60, z)
    kit.wall(c, (x + 210, y + 340), (x + 210, y - 340), 270, 60, z)
    kit.wall(c, (front, y + 340), (x + 210, y + 340), 270, 60, z)
    kit.wall(c, (x + 210, y - 340), (front, y - 340), 270, 60, z)
    kit.gable_roof(c, (x, y, z + 280), 680, 480, 260, 90)
    for dy in (-215, 0, 215):
        window(c, (front - 34, y + dy, z + 78), 104, 170)
        s.light((front - 95, y + dy, z + 150), WARM, 5, 420)
    for dy in (-110, 110, 325, -325):
        kit.stone(52, 46, 225, 0.03), random.random(), random.random()  # As many numbers as before
        built.buttress(c, (front - 18, y + dy, z), [(52, 50, 150), (36, 46, 58)])
    # Porch
    px, py = front - 60, y + 500
    kit.wall(c, (px, py - 150), (px, py + 150), 250, 60, z)
    kit.wall(c, (px, py + 150), (px + 420, py + 150), 250, 60, z)
    kit.gable_roof(c, (px + 200, py, z + 258), 460, 330, 170, 0)
    c.card("door_wood", (px - 38, py, z), 150, 205)
    s.light((px - 110, py, z + 150), WARM, 9, 520, 0.12, True)
    for dy in (-112, 112):
        s.put(kit.lantern(), (px - 32, py + dy, z + 190))
        s.light((px - 74, py + dy, z + 165), WARM, 10, 480, 0.15)
    c.add(kit.stone(80, 80, 210, 0.02), "wall_brick", (x + 60, y - 190, z + 520))
    c.add(kit.stone(96, 96, 22), "wall_trim", (x + 60, y - 190, z + 632))
    s.effect("smoke", (x + 60, y - 190, z + 650), 230, (0.42, 0.45, 0.6))

    t = s.part("Tower")
    x, y = COURT_NORTH + 560, 470
    half = 200
    for a, b in (((-half, -half), (-half, half)), ((-half, half), (half, half)), ((half, half), (half, -half)), ((half, -half), (-half, -half))):
        kit.wall(t, (x + a[0], y + a[1]), (x + b[0], y + b[1]), 640, 64, z, crenels=True)
    ledge = kit.stone(470, 470, 26, 0.01)
    t.add(ledge, "wall_trim", (x, y, z + 400))
    for dy in (-85, 85):
        window(t, (x - half - 36, y + dy, z + 440), 74, 140)
    window(t, (x - half - 36, y, z + 150), 96, 190)
    s.light((x - half - 100, y, z + 240), WARM, 7, 480)
    s.light((x - half - 100, y, z + 510), WARM, 5, 420)

    # A broken arcade to the right of the stairs
    g = s.part("Arcade")
    gx, gy = COURT_NORTH + 300, 2090
    kit.wall(g, (gx, gy - 190), (gx, gy - 330), 380, 70, z, ruin=0.35)
    kit.wall(g, (gx, gy + 190), (gx, gy + 640), 400, 70, z, ruin=0.6)
    kit.arch(g, (gx, gy, z + 170), 135, 84, 90, 11)
    for side in (-1, 1):
        for level in range(4):
            g.add(kit.stone(84, 62, 43), "wall_trim", (gx, gy + side * 160, z + 21 + level * 42))
    s.put(kit.lantern(), (gx - 40, gy - 215, z + 235))
    s.light((gx - 90, gy - 215, z + 210), WARM, 11, 520, 0.15, True)


def wilderness(s):
    p = s.part("Cliffs")
    # A cliff rises to the left of the direction in which its line is drawn.
    kit.cliff(p, [(COURT_NORTH + 1150, 100), (COURT_NORTH + 1000, 1300), (COURT_NORTH + 760, 2250), (COURT_NORTH + 330, 2800)][::-1], 1050, 420, TERRACE_Z - 120, 21)
    kit.cliff(p, [(COURT_NORTH + 260, 2420), (COURT_NORTH + 190, COURT_EAST + 190), (330, COURT_EAST + 260), (-300, COURT_EAST + 280), (COURT_SOUTH - 200, COURT_EAST + 200)][::-1], 760, 330, -60, 22)
    kit.cliff(p, [(COURT_SOUTH - 260, COURT_EAST + 100), (COURT_SOUTH - 330, 2000), (COURT_SOUTH - 300, 1300), (COURT_SOUTH - 340, 640)][::-1], 210, 160, -440, 23)
    kit.cliff(p, [(720, -560), (800, -1000), (790, -1260)], 520, 240, -40, 24)
    kit.cliff(p, [(-700, -1500), (-720, -1000), (-700, -520)], 130, 120, -160, 25)

    # Nothing may end in empty sky: a dark valley floor under everything, and a black ridge with forest behind it all.
    far = s.part("Backdrop")
    verts, faces = kit.grid(12000, 13000, 900)
    for f in faces:
        points = [(verts[i][0] + 1200, verts[i][1] + 1200, -760) for i in f]
        far.face(points, [(q[1] / 900, -q[0] / 900) for q in points], "ground_grass", [(0.3, 0.34, 0.42)] * 4)
    kit.cliff(far, [(3300, -3200), (3700, -900), (3650, 1200), (3300, 3300), (2300, 4700)][::-1], 1900, 700, -500, 31)
    kit.cliff(far, [(2300, -1500), (3300, -900)][::-1], 900, 400, -300, 32)

    pines = [kit.pine(1, 640), kit.pine(2, 780), kit.pine(3, 520)]
    spots = [(COURT_NORTH + 900, 60, 150, 1), (COURT_NORTH + 760, -140, 60, 0), (COURT_NORTH + 900, 1350, 300, 1), (COURT_NORTH + 780, 1720, 200, 0),
             (COURT_NORTH + 700, 2350, 330, 2), (COURT_NORTH + 960, 1950, 380, 1), (COURT_NORTH + 420, 2650, 330, 0), (700, 3130, 260, 1), (250, 3200, 230, 0),
             (-250, 3180, 140, 2), (490, -760, 0, 0), (330, -930, 0, 2), (800, -900, 130, 1), (-540, -900, -10, 2), (COURT_SOUTH - 400, 800, -330, 0),
             (COURT_SOUTH - 440, 1650, -340, 1), (COURT_SOUTH - 410, 2450, -300, 0), (1300, -620, 60, 1), (1650, -500, 90, 0), (1080, -760, 90, 2)]
    ridge = random.Random(77)
    for i in range(46):
        x, y = ridge.uniform(2350, 3350), ridge.uniform(-2300, 3700)
        if not (RIVER_WEST - 80 < y < 250 and x < 2900):
            spots.append((x, y, ridge.uniform(120, 420) + (x - 2350) * 0.25, i % 3))
    for i, (x, y, z, kind) in enumerate(spots):
        s.put(pines[kind], (x, y, z), i * 67 % 360, 0.85 + (i * 37 % 40) / 100)

    ivy = s.part("Ivy")
    for y, w, h in ((650, 150, 160), (950, 180, 170), (1250, 140, 140), (1850, 170, 165), (2110, 160, 160), (2330, 190, 170), (2600, 150, 150)):
        ivy.card("decal_ivy", (COURT_NORTH + 8, y, TERRACE_Z - h + 12), w, h)
    for y, w, h in ((760, 150, 90), (1180, 190, 110), (1750, 170, 100), (2300, 200, 110)):
        ivy.card("decal_ivy", (COURT_SOUTH - 34, y, 82 - h), w, h)
    ivy.card("decal_ivy", (-BRIDGE_HALF - 36, 250, -150), 220, 210)
    ivy.card("decal_ivy", (-BRIDGE_HALF - 36, -260, -120), 190, 190)


def dressing(s):
    fire = kit.brazier()
    for x, y in ((330, 740), (-430, 900), (COURT_SOUTH + 170, 1880), (-120, 2520), (560, 2330), (600, 1190)):
        s.put(fire, (x, y, 0), x % 90)
        s.light((x, y, 165), MAGENTA, 11, 620, 0.22, True)
        s.effect("flame", (x, y, 74), 140, (1.0, 0.3, 0.85))
        s.block(x - 40, x + 40, y - 40, y + 40)
    gems = kit.crystals()
    for x, y, yaw, scale in ((COURT_SOUTH + 110, 690, 0, 1.25), (600, 2560, 120, 1.35), (COURT_NORTH - 90, 690, 200, 0.9), (COURT_SOUTH + 120, 2560, 80, 1.05), (-470, -640, 30, 0.9)):
        s.put(gems, (x, y, 0), yaw, scale)
        s.light((x - 20, y, 95 * scale), RED, 12 * scale, 560)
        s.block(x - 50, x + 50, y - 50, y + 50)
    barrel, crate = kit.barrel(), kit.crate()
    for x, y, z, yaw in ((COURT_SOUTH + 120, 1190, 0, 12), (COURT_SOUTH + 108, 1285, 0, -8), (-190, 2590, 0, 30), (-420, 2600, 0, 5), (-505, 2560, 0, 48),
                         (680, 2090, 0, 20), (COURT_NORTH + 200, 720, TERRACE_Z, 10), (COURT_NORTH + 190, 810, TERRACE_Z, 40)):
        s.put(crate, (x, y, z), yaw)
        if z == 0:
            s.block(x - 42, x + 42, y - 42, y + 42)
    s.put(crate, (-460, 2582, 78), 22, 0.85)
    for x, y in ((410, 2620), (510, 2625), (455, 2540), (690, 2180), (690, 1290), (COURT_SOUTH + 100, 2280)):
        s.put(barrel, (x, y, 0), (x + y) % 90)
        s.block(x - 38, x + 38, y - 38, y + 38)
    for i, (x, y) in enumerate(((COURT_SOUTH + 90, 1400), (COURT_SOUTH + 80, 2060), (690, 1900), (COURT_NORTH - 100, 950), (560, 2640), (-400, 640), (-560, -560), (430, -540))):
        s.put(kit.rubble(i % 3), (x, y, 0), i * 50, 1.0 + (i % 3) * 0.15)
    for y in (870, 1200, 1900, 2150):
        s.put(kit.lantern(), (COURT_NORTH + 12, y, 150))
        s.light((COURT_NORTH - 45, y, 125), WARM, 12, 560, 0.15, y in (1200, 1900))
    s.light((RITUAL[0], RITUAL[1], 90), RED, 11, 900, 0.0, False, "ritual")
    for y in (RIVER_WEST - 30, RIVER_EAST + 30):
        s.effect("flame", (BRIDGE_HALF - 4, y, 134), 120, (1.0, 0.5, 0.12))
        s.light((BRIDGE_HALF - 60, y, 250), WARM, 9, 720, 0.2, True)
    for x in (-900, -300, 500, 1100, 1700):
        s.effect("mist", (x, 40, RIVER_Z + 60), 620, (0.55, 0.3, 0.42))
    for y in (800, 1400, 2000, 2600):
        s.effect("mist", (COURT_SOUTH - 260, y, -210), 700, (0.3, 0.38, 0.6))


def cruelty(s):
    """What the castle was used for."""
    post = kit.gibbet()
    for x, y, yaw in ((650, 2230, 180), (COURT_NORTH + 230, 2330, 0), (-520, -700, 40)):
        z = TERRACE_Z if x > COURT_NORTH else 0
        s.put(post, (x, y, z), yaw)
        if z == 0:
            s.block(x - 26, x + 26, y - 26, y + 26)
    s.put(kit.wheel(), (700, 1010, 0), 12)
    s.block(660, 740, 970, 1050)
    s.put(kit.wheel(), (COURT_NORTH + 190, 2560, TERRACE_Z), -14)
    spikes = [kit.spike(1), kit.spike(2), kit.spike(3)]
    for i, (x, y) in enumerate(((COURT_NORTH - 60, 1310), (COURT_NORTH - 75, 1255), (COURT_NORTH - 60, 1810), (COURT_NORTH - 85, 1850), (BRIDGE_HALF + 75, 640), (-BRIDGE_HALF - 80, 640),
                                (BRIDGE_HALF + 60, -520), (-BRIDGE_HALF - 60, -520), (COURT_SOUTH + 75, 1700), (COURT_SOUTH + 90, 1755), (150, COURT_EAST - 45), (-120, COURT_EAST - 40))):
        s.put(spikes[i % 3], (x, y, 0), i * 41, 0.92 + (i % 4) * 0.06)
    flags = [kit.banner(1), kit.banner(2)]
    for i, (x, y, z) in enumerate(((COURT_NORTH + 480 - 210 - 38, 1118, TERRACE_Z + 262), (COURT_NORTH + 480 - 210 - 38, 902, TERRACE_Z + 262), (COURT_NORTH + 560 - 200 - 40, 395, TERRACE_Z + 385),
                                   (COURT_NORTH + 560 - 200 - 40, 545, TERRACE_Z + 385), (COURT_NORTH + 300 - 45, 1845, TERRACE_Z + 330), (COURT_NORTH + 300 - 45, 2390, TERRACE_Z + 300))):
        s.put(flags[i % 2], (x, y, z))
    wax = [kit.candles(1), kit.candles(2), kit.candles(3)]
    for i in range(7):
        # Between the points of the star, just outside the circle
        a = math.tau * (i + 0.5) / 7
        s.put(wax[i % 3], (RITUAL[0] + math.cos(a) * 545, RITUAL[1] + math.sin(a) * 545, 0), i * 50)
        s.light((RITUAL[0] + math.cos(a) * 545, RITUAL[1] + math.sin(a) * 545, 50), WARM, 1.6, 230, 0.25)
    for i, (x, y) in enumerate(((COURT_NORTH - 35, 1370), (COURT_NORTH - 35, 1748), (COURT_SOUTH + 60, 2330))):
        s.put(wax[i], (x, y, 0), i * 70)
    trees = [kit.dead_tree(1), kit.dead_tree(2, 520)]
    for i, (x, y, z, scale) in enumerate(((COURT_NORTH + 150, 2660, TERRACE_Z, 0.9), (COURT_NORTH + 330, 1790, TERRACE_Z, 1.0), (COURT_NORTH + 170, 610, TERRACE_Z, 0.75), (430, -820, 0, 1.0), (-430, -930, 0, 1.1),
                                          (COURT_SOUTH - 260, 1500, -400, 1.1), (COURT_SOUTH - 270, 2300, -420, 1.0))):
        s.put(trees[i % 2], (x, y, z), i * 77, scale)


def growth(s):
    """Nobody has weeded here for years: moss along the walls, a wild meadow before the bridge and on the terrace, ivy over every edge."""
    box = lambda x, y, x0, x1, y0, y1: max(x0 - x, x - x1, y0 - y, y - y1)
    court = lambda x, y: box(x, y, COURT_SOUTH + 40, COURT_NORTH - 45, COURT_WEST + 25, COURT_EAST - 15)
    bridge = lambda x, y: box(x, y, -BRIDGE_HALF + 30, BRIDGE_HALF - 30, RIVER_WEST - 40, COURT_WEST + 30)
    way = lambda x, y: box(x, y, -190, 190, -1000, RIVER_WEST)
    edge = lambda x, y: min(court(x, y), bridge(x, y), way(x, y))

    def ground(x, y):
        if y < RIVER_WEST - 45:
            return 0.0 if abs(x) < 610 and y > -1490 else None
        if x > COURT_NORTH + 90 and 440 < y < COURT_EAST:
            return TERRACE_Z + (0.0 if x < COURT_NORTH + 370 and 620 < y < 2090 else -4.0)
        return 0.0 if min(court(x, y), bridge(x, y)) < 35 else None

    meadow, yard = ("lily", "umbel", "thistle", "aster", "fern", "nightshade"), ("aster", "toad", "fern", "ghost", "lily")

    def mood(x, y):
        if y < RIVER_WEST - 45:
            return kit_ground.Mood(ash=0.8, wine=0.9, murk=0.6, accents=meadow, tone=1.0, trodden=0.35 * (abs(x) < 170))
        if x > COURT_NORTH + 60:
            return kit_ground.Mood(ash=0.6, wine=0.8, murk=0.8, accents=meadow, tone=0.9)
        # Between the flagstones only at the foot of the walls
        return kit_ground.Mood(ash=0.35, wine=0.35, murk=1.0, accents=yard, tone=0.85, trodden=0.62 + 0.38 * kit_ground.smooth(60, 260, -min(court(x, y), bridge(x, y))))

    kit_ground.strew(s, 47, (-900, -1500, 1900, 2800), edge, ground, mood, grid=30.0)


def build():
    random.seed(41)
    s = Stage()
    for step in (floors, river, bridge, court_walls, castle, wilderness, dressing, cruelty):
        step(s)
    growth(s)
    import openwood  # here, because it reads this file too
    openwood.lift(s, "courtyard")
    return s
