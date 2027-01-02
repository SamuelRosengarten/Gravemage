"""The mushroom thicket of the Blackwood, composed after docs/art/target.jpg for a 4K screen. Plain Python, no bpy. blackwood.py calls it.

The ground tells what happened here: a paved way comes through the broken gate and is lost in the earth, flagstones of an old court
have sunk, blood has run between them, and plants grow only at the feet of things. Everything is in the numbers of the Blackwood.

    inside(x, y)         below 0 where this file, and not blackwood.py, makes ground, props and plants
    compose(s, planter)  places the props, walls and lights
    lay(s, height)       then the ground, which knows what stands on it, and the plants

The corners of the ground carry what M_Clearing (Tools/Unreal/import_stage.py) makes of them: red is litter, green moss, blue brightness, and
alpha wetness: 0.5 is dry, up to 1 under water, down to 0 under blood. All of it is blended by the height of the paintings, without soft circles.

Where people walk nothing rises more than 3 cm over the flat floor of the game, or sinks more than 7 below it.
"""

import functools
import math
import random

import growth
import kit
import kit_clearing as props
import kit_forest as forest
import kit_ground

GROUND = "clearing_ground"
MIDDLE, WIDE = (3290, 6950), (1790, 2330)
GATE, TREE = (3250, 6500), (2730, 5900)
# The way through the gate. It is whole behind the gate, and lost where people fight
WAY, HALF = [(4300, 6060), (3800, 6290), (3250, 6500), (2990, 6660), (2800, 6830), (2660, 6960)], 128
# Where monsters may come from, the watchfire and the chest: see World_BloodForest.json. These stay free
LANES = ([(2950, 7700), (3330, 8130), (3830, 8330), (4240, 8760)], [(1720, 5050), (2160, 5560), (2600, 6120)])
KEEP = [(2280, 4960), (3680, 5040), (1600, 6320), (3760, 6560), (2360, 7720), (4020, 8300), (3200, 7200)]
SUN = (1.0, 0.48, 0.14)
SPORE = (0.12, 1.0, 0.72)
MOON = (0.42, 0.58, 1.0)

# (x, y, radius, how deep)
WATER = [(3120, 7540, 120, 1.0), (2250, 7740, 105, 0.9), (2200, 6650, 80, 0.75), (3560, 7560, 130, 0.9), (2560, 7930, 70, 0.8), (3480, 6950, 80, 0.7)]
BLOOD = [(2700, 7010, 80, 1.0), (2620, 7085, 62, 0.95), (2745, 7190, 74, 0.9), (2580, 6640, 82, 1.0), (2525, 6560, 48, 0.8), (2930, 6890, 62, 0.85), (2390, 7290, 76, 0.95), (2330, 7210, 44, 0.8), (2330, 6330, 78, 0.9), (2840, 7610, 52, 0.75), (3060, 7330, 52, 0.7)]
# Where it ran: points and half width
RUNS = [([(2745, 7190), (2690, 7110), (2640, 7010), (2555, 6960), (2490, 6890)], 17), ([(2580, 6640), (2520, 6690), (2470, 6760)], 14), ([(2390, 7290), (2340, 7350), (2260, 7370)], 13)]


def smooth(a, b, t):
    t = min(1.0, max(0.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


_rough, _fine, _drift = kit_ground.Noise(4101), kit_ground.Noise(4102), kit_ground.Noise(4103)


@functools.lru_cache(maxsize=None)
def inside(x, y):
    """Distance to the edge of this piece of land, negative in it. Its edge wanders."""
    far = (abs((x - MIDDLE[0]) / WIDE[0]) ** 2.7 + abs((y - MIDDLE[1]) / WIDE[1]) ** 2.7) ** (1 / 2.7)
    return (far - 1) * 1900 + 300 * (_rough(x, y, 420) - 0.5)


def covers(x, y, size):
    """Whether this square lies so far inside that the old ground below it would never be seen."""
    return all(inside(a, b) < -40 for a in (x, x + size) for b in (y, y + size))


def _line(x, y, points):
    """Distance to a line, and how far along it, from 0 to 1."""
    best, at = 1e9, 0.0
    for i, ((ax, ay), (bx, by)) in enumerate(zip(points, points[1:])):
        dx, dy = bx - ax, by - ay
        t = min(1.0, max(0.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        d = math.hypot(x - ax - dx * t, y - ay - dy * t)
        if d < best:
            best, at = d, (i + t) / (len(points) - 1)
    return best, at


def paved(x, y):
    """From 0 to 1: how whole the paving of the way is."""
    d, t = _line(x, y, WAY)
    wander = 46 * (_fine(x, y, 90) - 0.5) + 30 * (_rough(x, y, 300) - 0.5)
    return (1 - smooth(HALF - 26, HALF + 22, d + wander)) * (1 - smooth(0.60, 0.93, t + 0.22 * (_fine(x, y, 130) - 0.5)))


def court(x, y):
    """From 0 to 1: where large flagstones of the old court still lie, in the middle and towards the lower left."""
    a = 1 - smooth(120, 330, math.hypot((x - 2610) * 1.15, (y - 6930) * 0.85))
    b = 1 - smooth(110, 250, math.hypot((x - 2480) * 1.2, (y - 6420) * 0.8))
    c = 1 - smooth(70, 170, math.hypot(x - 2920, y - 7420))
    return max(a, b, 0.8 * c) * smooth(0.24, 0.42, _fine(x, y, 170) + 0.16 * a)


def fight(x, y):
    """1 in the middle, where the floor stays calm and bare."""
    return 1 - smooth(330, 760, math.hypot((x - 2680) * 1.25, (y - 7010) * 0.8))


# What stands here

def _rows(yaw, dx, dy):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return dx * c - dy * s, dx * s + dy * c


class Scene:
    """Remembers the feet of everything, for the shadow on the ground and for the plants."""

    def __init__(self, s, planter):
        self.s, self.planter, self.rng = s, planter, random.Random(4200)
        self.feet, self.bed = [], kit_ground.Bed()

    def put(self, prop, x, y, yaw=0.0, scale=1.0, foot=0.0, block=0, z=0.0, grow="", lush=1.0):
        """foot is the radius on the ground, or several (dx, dy, radius). grow names the clumps that stand around it."""
        self.s.put(prop, (x, y, z), yaw, scale)
        for dx, dy, r in (foot if isinstance(foot, (list, tuple)) else ((0, 0, foot),)):
            if r:
                u, v = _rows(yaw, dx * scale, dy * scale)
                self.feet.append((x + u, y + v, r * scale, grow.split(), lush))
        if block:
            bx, by = block if isinstance(block, tuple) else (block, block)
            self.s.block(x - bx, x + bx, y - by, y + by)

    def hang(self, tops, x, y, yaw, kinds, share, thick=42):
        """Ivy and moss over the front of a wall, from its open tops."""
        for dx, dy, z, half in tops:
            if self.rng.random() < share:
                u, v = _rows(yaw, dx - thick - 4, dy + self.rng.uniform(-0.4, 0.4) * half)
                kind = self.rng.choice(kinds)
                self.bed.put(props.hanging(kind, self.rng.randint(1, 3)), x + u, y + v, z + 1, yaw + self.rng.uniform(-6, 6), self.rng.uniform(0.7, 1.25), self.rng.uniform(0.8, 1.2))


def _along(length, count, radius, dx=0):
    return [(dx, length * ((i + 0.5) / count - 0.5), radius) for i in range(count)]


def compose(s, planter):
    c = Scene(s, planter)
    gx, gy = GATE
    yaw = -4
    # The gate of the abbey, with the last sun of the evening behind it
    arch, tops = props.great_arch(1)
    c.put(arch, gx, gy, yaw, 1.0, [(0, -215, 66), (0, 215, 66), (0, 498, 44), *[(0, -300 - 70 * i, 52) for i in range(5)], (0, 292, 46), (0, 560, 46), (-122, -430, 60), (-118, 590, 62)], grow="gold gold moss clover", lush=1.1)
    for low, high in ((-600, -166), (166, 312), (470, 570)):
        s.block(gx - 62, gx + 62, gy + low, gy + high)
    c.hang(tops, gx, gy, yaw, ("ivy", "ivy", "beard", "rootlets"), 0.6)
    wall, tops = props.ruin_wall(2)
    c.put(wall, 3130, 5660, 20, 1.0, _along(440, 5, 48), (80, 200), grow="gold fern moss")
    c.hang(tops, 3130, 5660, 20, ("ivy", "beard"), 0.6, 36)
    wall, tops = props.ruin_wall(1, 420, 190)
    c.put(wall, 3420, 7420, -14, 1.0, _along(400, 5, 48), (70, 190), grow="blue fern moss")
    c.hang(tops, 3420, 7420, -14, ("beard", "ivy"), 0.6, 36)
    # A second gate far behind, which only its outline shows in the light
    c.put(props.great_arch(2)[0], 4560, 6020, 12, 0.94, [(0, -215, 66), (0, 215, 66), (0, -400, 80), (0, 400, 80)], grow="gold")
    s.block(4500, 4620, 5480, 5860)
    s.block(4500, 4620, 6180, 6560)
    for x, y, kind, size in ((3590, 6660, 1, 1.0), (3660, 6090, 2, 0.8), (3980, 6420, 3, 0.7)):
        pillar, tops = props.broken_pillar(kind, (250, 170, 120)[kind - 1])
        c.put(pillar, x, y, 24 * kind, size, 56, 50, grow="gold fern")
        c.hang(tops, x, y, 0, ("ivy",), 1.0, 46)

    # The old tree that frames the picture on its left
    c.put(props.old_tree(1, 800, 56, 26), *TREE, 20, 1.0, [(0, 0, 105)], 62, grow="gold red red moss fern", lush=1.2)
    # The wood behind: a few full crowns with dark between them, and low red cushions at their feet
    back = [(3330, 5230, 2, 1.05), (3980, 5360, 3, 1.1), (4240, 7080, 2, 1.1), (4090, 7600, 4, 1.15), (4150, 8160, 3, 1.05), (4480, 8040, 2, 1.2), (4420, 6760, 4, 0.95), (3420, 8560, 4, 0.9), (4620, 7420, 3, 1.15), (2130, 5180, 3, 0.9), (1720, 5480, 4, 0.9)]
    for x, y, kind, size in back:
        c.put(props.old_tree(kind, 620, 40, 15, 0.6, props.WINE), x, y, c.rng.uniform(-30, 30), size, 78, 34, grow="red red blue stalk")
    for x, y, kind, size in ((3560, 7120, 1, 1.1), (3650, 7270, 2, 1.3), (3770, 7000, 3, 1.2), (3700, 7720, 2, 1.25), (3560, 7880, 1, 1.05), (3860, 7480, 3, 1.3), (3160, 5340, 1, 1.0), (2960, 5480, 3, 0.9),
                             (1985, 6640, 1, 0.95), (1900, 6790, 2, 1.1), (1930, 7190, 3, 1.0), (1830, 7330, 1, 1.15), (1890, 7900, 2, 1.05), (1830, 6240, 3, 1.1), (2440, 8230, 1, 1.0), (2330, 8360, 2, 1.1), (2760, 8420, 3, 1.1), (3990, 7300, 1, 1.3), (4050, 7860, 2, 1.3)):
        c.put(props.bush(kind), x, y, c.rng.uniform(-25, 25), size, 62, grow="red red stalk")

    # The wood is dark red and deep, without a bare spot between its trees
    done = []
    for _ in range(1500):
        x, y = c.rng.uniform(1560, 4900), c.rng.uniform(4900, 9050)
        deep = x > 3600 + 120 * math.sin(y * 0.004) or x < 1960 + 60 * math.sin(y * 0.006) or y > 8300 or y < 5560
        if not deep or _line(x, y, WAY)[0] < 330 or inside(x, y) > -90 or _rough(x, y, 420) < 0.34 or any(math.dist((x, y), q) < 104 for q in done) or any(math.dist((x, y), q) < 190 for q in KEEP) or any(_line(x, y, lane)[0] < 235 for lane in LANES) or any(math.hypot(x - f[0], y - f[1]) < f[2] + 40 for f in c.feet):
            continue
        done.append((x, y))
    for k, (x, y) in enumerate(done):
        c.put(props.bush(1 + k % 3), x, y, c.rng.uniform(-28, 28), c.rng.uniform(0.7, 1.25), 52, grow="red stalk blue", lush=0.7)

    # Light that grows
    for x, y, kind, size, grow in ((3330, 7300, 1, 1.06, "blue clover blue"), (3345, 6585, 2, 0.84, "gold clover"), (3270, 7745, 2, 0.84, "blue clover"), (3020, 6290, 3, 0.68, "blue gold"), (2130, 7510, 1, 0.64, "blue clover fern"), (2220, 6230, 4, 0.66, "blue clover"),
                                   (3900, 7800, 3, 0.9, "blue")):
        c.put(props.great_mushroom(kind), x, y, c.rng.uniform(-14, 14), size, 52, int(34 * size), grow=grow, lush=1.3)
    for x, y, kind, size in ((2900, 6010, 1, 1.0), (2160, 6440, 2, 1.1), (2850, 7990, 3, 1.15), (2370, 7990, 1, 1.45), (2120, 7060, 2, 1.15), (3090, 6790, 3, 0.85), (2990, 5900, 2, 0.8), (3190, 7100, 1, 0.5), (3610, 7390, 2, 0.9)):
        c.put(props.mushrooms(kind), x, y, 60 * kind + 20, size, 46, grow="blue clover", lush=1.3)

    # Wood that fell, and roots that take the court back
    c.put(props.log(1), 3235, 7010, 14, 1.0, _along(320, 4, 40), (44, 150), grow="fern moss clover")
    c.put(props.log(2, 270, 26), 2050, 6830, -28, 1.0, _along(250, 3, 36), grow="fern red moss")
    c.put(props.stump(1), 3050, 7630, 0, 1.0, 62, 42, grow="blue moss")
    c.put(props.root_mat(1, 400, 170, 15, 30), 2800, 7210, 12, 1.0, _along(320, 4, 62), grow="fern moss", lush=0.35)
    c.put(props.root_mat(2, 420, 130, 11, 22), 2440, 6560, 64, 1.0, _along(330, 4, 44), grow="", lush=0.0)
    c.put(props.root_mat(3, 380, 120, 10, 22), 3040, 7420, 4, 1.0, _along(300, 4, 44), grow="blue moss", lush=0.5)
    c.put(props.root_mat(4, 420, 120, 10, 20), 2470, 7720, 138, 1.0, _along(330, 4, 42), grow="moss", lush=0.4)
    for x, y, kind, size in ((2270, 6890, 1, 1.0), (2350, 6130, 2, 0.95), (2660, 7900, 3, 0.9), (2600, 8070, 2, 1.1), (1960, 6350, 3, 1.1)):
        c.put(props.root_claw(kind), x, y, 70 * kind, size, 46, grow="fern moss", lush=0.8)
    for x, y, kind, size in ((2050, 7270, 1, 0.8), (2860, 8120, 2, 1.0), (3560, 6830, 3, 0.9), (1960, 5900, 2, 0.8), (2870, 7770, 3, 0.55), (1880, 7620, 1, 1.1), (2760, 5560, 3, 0.9)):
        c.put(props.boulders(kind), x, y, 50 * kind, size, 74, int(52 * size), grow="moss fern", lush=1.0)

    # The fence closes the picture below. Its gaps are the ways out
    for x, y, turn, kind, lost in ((2085, 6000, -40, 1, ((1, 1),)), (2130, 7330, 24, 2, ()), (1985, 7700, 20, 3, ((0, 1), (2, 0)))):
        c.put(props.fence(kind, lost=lost), x, y, turn, 1.0, _along(360, 4, 16), grow="gold red stalk blue", lush=0.9)
        for k in range(-3, 4):
            u, v = _rows(turn, 0, k * 52)
            s.block(x + u - 22, x + u + 22, y + v - 30, y + v + 30)

    # The dead
    for x, y, turn, kind in ((2580, 6650, 200, 0), (2940, 6890, 110, 3), (2390, 7270, 75, 1), (2840, 7630, 310, 2), (3070, 7340, 20, 0)):
        c.put(forest.corpse(kind), x, y, turn, 1.0, 34)
    c.put(forest.impaled(3), 3470, 6960, -12, 1.0, 20, grow="stalk red")
    c.put(forest.impaled(2), 3530, 7690, 14, 1.0, 20, grow="stalk")
    for x, y in ((3360, 7236), (3300, 6640)):
        c.put(kit.spike(1), x, y, 20, 0.8, 12)
    # The thorns and the lantern behind them on the right belong to passage() in blackwood.py

    # One warm light through the gate, and what glows. Nothing else
    falls = (gx - 700, gy + 395, 0)
    s.light((gx + 2700, gy - 1520, 1750), SUN, 98000, 7500, 0.0, True, "sun")
    s.lights[-1].update({"toward": list(falls), "cone": 13.5})
    for x, y, z, candelas, radius in ((3230, 7290, 130, 34, 950), (3180, 7770, 120, 28, 900), (2900, 6090, 100, 24, 800), (2080, 7480, 90, 22, 760), (2160, 6200, 90, 20, 700), (2080, 7060, 70, 11, 480)):
        s.light((x, y, min(z, 55)), SPORE, candelas, radius)
    s.light((gx + 330, gy - 60, 170), SUN, 20, 900)
    # Moonlight without shadows: on the fight, on the dark side of the gate, and in the wood behind
    s.light((2700, 7150, 520), MOON, 48, 1500)
    s.light((2560, 6230, 330), MOON, 32, 1200)
    s.light((3850, 7450, 680), MOON, 136, 2100)
    s.effect("mist", (gx + 160, gy - 40, 90), 420, (0.9, 0.6, 0.3))
    s.effect("mist", (3560, 7500, 60), 620, (0.2, 0.5, 0.46))
    planter.taken += [(x, y, r + 30) for x, y, r, _, _ in c.feet]
    return c


# The ground

class Near:
    """What stands close to a place."""
    SIZE = 260

    def __init__(self, rows):
        self.cells = {}
        for row in rows:
            for i in range(int((row[0] - row[2] - 150) // self.SIZE), int((row[0] + row[2] + 150) // self.SIZE) + 1):
                for j in range(int((row[1] - row[2] - 150) // self.SIZE), int((row[1] + row[2] + 150) // self.SIZE) + 1):
                    self.cells.setdefault((i, j), []).append(row)

    def __call__(self, x, y):
        """(distance to the foot of the nearest thing, that thing)."""
        best, who = 150.0, None
        for row in self.cells.get((int(x // self.SIZE), int(y // self.SIZE)), ()):
            d = math.hypot(x - row[0], y - row[1]) - row[2]
            if d < best:
                best, who = d, row
        return best, who


def pools(x, y):
    """(water, blood) from 0 to 1."""
    shore = 0.7 * (_fine(x, y, 44) - 0.5) + 1.0 * (_fine(x + 900, y, 110) - 0.5)
    water = max(deep * (1 - smooth(0.45, 1.2, math.hypot(x - a, (y - b) * 0.72) / r + 1.5 * shore)) for a, b, r, deep in WATER)
    blood = max(deep * (1 - smooth(0.4, 1.25, math.hypot(x - a, y - b) / r + 0.8 * shore)) for a, b, r, deep in BLOOD)
    for points, half in RUNS:
        d, t = _line(x, y, points)
        blood = max(blood, (0.95 - 0.35 * t) * (1 - smooth(0.5, 1.5, (d + 24 * shore) / half)))
    return water, blood


def relief(x, y, d, near, water, blood):
    """How high the ground lies over the flat floor."""
    calm = fight(x, y)
    z = (5.5 - 2.5 * calm) * (_rough(x, y, 260) - 0.56) + 2.6 * (_fine(x, y, 64) - 0.5)
    z -= 5.0 * water + 2.2 * blood
    far, who = near(x, y)
    if who:
        # Earth heaps up where something stands
        z += 4.5 * (1 - smooth(-6, 46, far)) * (1 if who[2] > 30 else 0.5)
    z = min(2.6, max(-7.0, z))
    return z * smooth(0, 150, -d)


def _polygons(points, gap, rng, reach):
    """The stones between points: what is nearer to one than to all others, less a joint."""
    grid = {}
    for p in points:
        grid.setdefault((int(p[0] // reach), int(p[1] // reach)), []).append(p)
    for p in points:
        i, j = int(p[0] // reach), int(p[1] // reach)
        shape = [(p[0] + reach * 0.75 * math.cos(math.tau * k / 8 + 0.3), p[1] + reach * 0.75 * math.sin(math.tau * k / 8 + 0.3)) for k in range(8)]
        for q in (q for a in (-1, 0, 1) for b in (-1, 0, 1) for q in grid.get((i + a, j + b), ()) if q is not p):
            dx, dy = q[0] - p[0], q[1] - p[1]
            size = math.hypot(dx, dy)
            limit = size / 2 - gap * rng.uniform(0.7, 1.35)
            out = []
            for k, v in enumerate(shape):
                u = shape[k - 1]
                a, b = [((w[0] - p[0]) * dx + (w[1] - p[1]) * dy) / size - limit for w in (u, v)]
                if (a < 0) != (b < 0):
                    t = a / (a - b)
                    out.append((u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t))
                if b < 0:
                    out.append(v)
            shape = out
            if len(shape) < 3:
                break
        if len(shape) > 2:
            yield p, shape


def _worn(shape, rng, cut=0.2):
    """Knocks the corners off, so that no outline is a clean polygon."""
    out = []
    for k, v in enumerate(shape):
        u, w = shape[k - 1], shape[(k + 1) % len(shape)]
        a, b = cut * rng.uniform(0.5, 1.4), cut * rng.uniform(0.5, 1.4)
        if math.dist(u, v) > 7 and math.dist(v, w) > 7:
            out += [(v[0] + (u[0] - v[0]) * a, v[1] + (u[1] - v[1]) * a), (v[0] + (w[0] - v[0]) * b, v[1] + (w[1] - v[1]) * b)]
        else:
            out.append(v)
    return out


def _area(shape):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(shape, shape[1:] + shape[:1]))) / 2


def stones(part, level, near):
    """The paving of the way, stone by stone, the flags of the court, and stones that have always been here."""
    rng, count = random.Random(4300), {"way": 0, "court": 0, "loose": 0}
    taken = []
    # Along the way: rows of setts across it
    points, far, total = [], 0.0, sum(math.dist(a, b) for a, b in zip(WAY, WAY[1:]))
    row = 0
    while far < total:
        left, walk = far, None
        for a, b in zip(WAY, WAY[1:]):
            size = math.dist(a, b)
            if left <= size:
                walk = (a, b, left / size, size)
                break
            left -= size
        if not walk:
            break
        (ax, ay), (bx, by), t, size = walk
        dx, dy = (bx - ax) / size, (by - ay) / size
        across = -HALF - 40 + (row % 2) * 21
        while across < HALF + 50:
            points.append((ax + (bx - ax) * t - dy * across + rng.uniform(-4, 4), ay + (by - ay) * t + dx * across + rng.uniform(-4, 4)))
            across += rng.uniform(34, 50)
        far += rng.uniform(27, 33)
        row += 1
    for (x, y), shape in _polygons(points, 1.5, rng, 78):
        whole = paved(x, y)
        # Single ones are missing, and in some places a whole group
        if _area(shape) < 260 or whole < rng.uniform(0.12, 0.75) or rng.random() < 0.035 or _fine(x + 400, y, 120) < 0.3 or inside(x, y) > -60:
            continue
        sunk = 2.2 * (1 - whole) + rng.uniform(0, 1.0)
        far_, _ = near(x, y)
        shade = 0.6 + 0.4 * smooth(-10, 70, far_)
        props.flagstone(part, _worn(shape, rng), level(x, y) * 0.5 + 3.0 - sunk, 9, rng, tuple(0.96 * shade * c for c in props.WARM), 0.55 * rng.random() ** 2 + 0.25 * (1 - whole), (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)))
        count["way"] += 1
    # The court: large flags, broken, some tilted
    points = []
    for _ in range(5200):
        x, y = rng.uniform(2150, 3100), rng.uniform(6050, 7600)
        size = 62 + 34 * _rough(x + 777, y, 300)
        if all(math.dist((x, y), p) > size for p in points):
            points.append((x, y))
    for (x, y), shape in _polygons(points, 3.2, rng, 150):
        whole = court(x, y)
        if whole < rng.uniform(0.1, 0.8) or paved(x, y) > 0.25 or near(x, y)[0] < -8 or _area(shape) < 700:
            continue
        pieces = [shape]
        if rng.random() < 0.42:
            # Broken in two
            a = rng.uniform(0, math.pi)
            n = (math.cos(a), math.sin(a))
            pieces = []
            for sign in (1, -1):
                half = []
                for k, v in enumerate(shape):
                    u = shape[k - 1]
                    p, q = [sign * ((w[0] - x) * n[0] + (w[1] - y) * n[1]) + 1.6 for w in (u, v)]
                    if (p < 0) != (q < 0):
                        t = p / (p - q)
                        half.append((u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t))
                    if q < 0:
                        half.append(v)
                if len(half) > 2 and _area(half) > 300 and rng.random() < 0.85:
                    pieces.append(half)
        for piece in pieces:
            lean = 0.035 if fight(x, y) > 0.5 else 0.07
            props.flagstone(part, _worn(piece, rng, 0.14), level(x, y) + 2.1 - 1.6 * (1 - whole) * rng.random(), 10, rng, tuple(0.88 * c for c in (0.98, 0.97, 0.95)), 0.4 * rng.random() ** 2, (rng.uniform(-lean, lean), rng.uniform(-lean, lean)), 1.8)
            count["court"] += 1
        taken.append((x, y))
    # Field stones, in drifts, half sunk, larger away from the fight
    for _ in range(5200):
        x, y = rng.uniform(1750, 4500), rng.uniform(4900, 9000)
        d = inside(x, y)
        if d > -40 or paved(x, y) > 0.1 or court(x, y) > 0.5 or _fine(x - 500, y, 210) < rng.uniform(0.36, 0.8):
            continue
        close, _ = near(x, y)
        if close < 2:
            continue
        calm = fight(x, y)
        size = rng.uniform(4, 9) if rng.random() < 0.55 + 0.4 * calm else rng.uniform(9, 24 - 9 * calm)
        flat = rng.uniform(0.3, 0.62)
        props.rock(part, (x, y, level(x, y) + size * (0.16 if calm < 0.5 else -0.1) * flat), (size, size * rng.uniform(0.8, 1.4), size * flat), rng, rng.choice((0.0, 0.1, 0.3, 0.45)), tuple(0.84 * c for c in (0.97, 0.96, 0.98)), None, (rng.uniform(-9, 9), rng.uniform(-9, 9)),
                   *((8, 5) if size < 9 else (11, 7)))
        count["loose"] += 1
    return count


def lay(s, height, step=17.0):
    """height(x, y) is the land as blackwood.py has it. Needs compose() before it."""
    c = s.clearing
    near = Near(c.feet)
    shadow = Near([f for f in c.feet if f[2] >= 12])

    def corner_at(x, y):
        """((x, y, z), colour, wetness)."""
        d = inside(x, y)
        water, blood = pools(x, y)
        far, who = shadow(x, y)
        z = height(x, y) + relief(x, y, d, near, water, blood) + 1.6 * smooth(-170, -20, d)
        calm, way = fight(x, y), paved(x, y)
        drift, patch = _drift(x, y, 330), _fine(x + 300, y - 200, 120)
        tree = 1 - smooth(140, 520, math.dist((x, y), (TREE[0] + 60, TREE[1] + 40)))
        behind = smooth(3380, 3700, x + 90 * (drift - 0.5)) * smooth(300, 520, _line(x, y, WAY)[0])
        front = 1 - smooth(1960, 2190, x + 120 * (patch - 0.5))
        litter = max(0.95 * tree, 0.92 * behind, 0.8 * front, 0.95 * smooth(0.44, 0.66, drift) * (1 - 0.8 * calm), 0.95 * smooth(-210, -60, d)) * (1 - 0.85 * way)
        litter = litter * (0.66 + 0.6 * patch) + 0.2 * smooth(0.5, 0.75, patch)
        wall = (1 - smooth(4, 105, far)) if who and who[3] else 0.0
        moss = max(0.9 * wall * who[4] if who else 0.0, 0.66 * smooth(0.6, 0.8, _drift(x + 3000, y, 250)) * (1 - 0.8 * calm), 0.72 * (1 - smooth(0.0, 0.35, abs(water - 0.25))) * (water > 0.02)) * (1 - 0.5 * way)
        moss = moss * (0.6 + 0.6 * _fine(x - 700, y + 100, 80))
        # Dark where something stands, and calm in the middle
        light = (0.34 + 0.66 * smooth(-22, 62, far)) * (0.86 + 0.24 * _rough(x + 50, y, 380)) * (1 - 0.1 * calm) * (1 - 0.35 * smooth(-260, -30, d))
        wet = 0.5 + 0.5 * water if water > blood else 0.5 - 0.5 * blood
        return (x, y, z), (min(1.0, max(0.0, litter)), min(1.0, max(0.0, moss)), min(1.0, light)), wet

    corner = functools.lru_cache(maxsize=None)(lambda i, j: corner_at(MIDDLE[0] + i * step, MIDDLE[1] + j * step))
    c.corner_at = corner_at  # grove.py goes on where this ground ends
    size = kit.TILE["clearing_earth"]
    across, along = int(WIDE[0] * 1.25 / step), int(WIDE[1] * 1.25 / step)
    parts = {}
    for i in range(-across, across):
        for j in range(-along, along):
            x, y = MIDDLE[0] + (i + 0.5) * step, MIDDLE[1] + (j + 0.5) * step
            if inside(x, y) > 0:
                continue
            key = f"Clearing{int((x + 6000) // 1600)}{int((y + 6000) // 1600)}"
            if key not in parts:
                parts[key] = s.part(key)
                parts[key].sway, parts[key].index = {}, {}
            part = parts[key]
            quad = [corner(i, j), corner(i + 1, j), corner(i + 1, j + 1), corner(i, j + 1)]
            for (a, b), q in zip(((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)), quad):
                if (a, b) not in part.index:
                    part.index[(a, b)] = len(part.verts)
                    part.verts.append(q[0])
            # build_stage.py writes 1 - sway into the alpha of the corners
            part.sway[len(part.faces)] = [1 - q[2] for q in quad]
            part.faces.append(tuple(part.index[k] for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))))
            part.uvs.append([(q[0][1] / size, -q[0][0] / size) for q in quad])
            part.colors.append([q[1] for q in quad])
            part.materials.append(GROUND)
            part.smooth.append(True)
    level = lambda x, y: height(x, y) + relief(x, y, inside(x, y), near, *pools(x, y))
    paving = s.part("ClearingStones")
    count = stones(paving, level, near)
    plants = strew(c, near, level)
    c.bed.hand_over(s)
    print(f"Clearing: {sum(len(p.faces) for p in parts.values()) * 2} triangles of ground, stones {count} with {paving.triangles()}, {plants[0]} clumps on {plants[1]:.0%} of the open ground")


def strew(c, near, level):
    """Clumps where there is a reason for them: at the feet of things, in drifts under the trees, and nowhere else."""
    rng, count, tried = random.Random(4400), 0, 0
    step, covered = 34.0, 0
    for i in range(int(2 * WIDE[0] / step)):
        for j in range(int(2 * WIDE[1] / step)):
            x, y = MIDDLE[0] - WIDE[0] + (i + rng.random()) * step, MIDDLE[1] - WIDE[1] + (j + rng.random()) * step
            d = inside(x, y)
            if d > -10:
                continue
            tried += 1
            far, who = near(x, y)
            water, blood = pools(x, y)
            if far < 3 or blood > 0.25 or water > 0.45 or any(math.dist((x, y), q) < 85 for q in KEEP):
                continue
            way, calm = paved(x, y), fight(x, y)
            drift, patch = _drift(x, y, 330), _fine(x + 300, y - 200, 120)
            kinds, chance, size = (), 0.0, rng.uniform(0.72, 1.12)
            if who and who[3] and far < 75:
                kinds, chance = who[3], 0.78 * who[4] * (1 - smooth(12, 75, far)) * smooth(0.25, 0.5, patch + 0.1)
                size *= 1.08 - 0.4 * smooth(10, 75, far)
            # Drifts of their own, away from the fight and the way
            wild = (1 - calm) ** 2 * (1 - way)
            edge = max(smooth(3520, 3800, x) * smooth(330, 560, _line(x, y, WAY)[0]), 1 - smooth(1900, 2120, x), smooth(-420, -120, d))
            other = 0.5 * wild * smooth(0.48, 0.62, drift * 0.75 + patch * 0.3) * (0.35 + 0.65 * edge)
            if other > chance:
                warm = _line(x, y, WAY)[0] < 420 and x > 3180
                kinds, chance = ("gold", "gold", "moss") if warm else ("red", "red", "red", "stalk", "blue") if edge > 0.5 else ("blue", "blue", "moss", "clover", "fern"), other
            if way > 0.3:
                # Between the stones only tufts
                chance, size, kinds = 0.06, 0.5, ("gold", "moss")
            chance *= 1 - 0.8 * calm
            if not kinds or rng.random() > chance:
                continue
            kind = rng.choice(kinds)
            tone = 0.72 + 0.5 * patch + rng.uniform(-0.1, 0.1)
            c.bed.put(props.clump(kind, rng.randint(1, 3)), x, y, level(x, y), rng.uniform(-28, 28), size * (0.8 if calm > 0.4 else 1.0), tone)
            count += 1
            covered += 1900 * size * size
    return count, covered / max(1.0, tried * step * step)
