"""The fire below the grove in the Blackwood, around (4020, 8300): the piece by which the look of the land is judged. Plain Python, no bpy.

An old way climbs out of the clearing, passes a fire under a face of rock, and leaves between two stones for the ring of thorns. The evening
comes over the rock in one broad beam; everything beside it lies in cold shadow, where only mushrooms and one lantern have light of their own.
The ground is bare where people walk. Plants stand at the feet of things.

build() comes last in blackwood.build(), before the land is raised: it clears its piece of what the rest of the Blackwood has put there,
composes it with grove_kit.py, and lays its ground, which goes over into that of clearing.py without a seam. Outside of it nothing moves.
Walls of the land, floors, the fire, the way, the lantern
and the dead stay where they were. What is solid and stands on walkable ground gets a wall of its own.
"""

import functools
import math
import random

import clearing
import grove_kit as kit
import kit_clearing as props
import kit_ground
import openwood
from clearing import smooth

MIDDLE, WIDE = (4130, 8330), (1020, 1080)
FIRE = (4020, 8300)
BOSS, RING = (5250, 9250), 965
ROAD = [(2900, 7600), (3330, 8130), (3830, 8330), (4240, 8760), (4700, 9080)]
TREE = (4090, 7600)
SPARE = ("Corpse", "Spike", "Impaled", "LanternPost")  # What tells the tale of this place stays
WATER = [(3905, 8540, 95, 0.95), (3455, 8010, 78, 0.85), (3640, 8440, 60, 0.7), (4010, 7900, 84, 0.85)]
BLOOD = [(4130, 8650, 78, 1.0), (4075, 8575, 40, 0.8), (3560, 8262, 74, 1.0), (3505, 8200, 34, 0.8)]
RUNS = [([(4130, 8650), (4070, 8590), (4000, 8570), (3935, 8545)], 15), ([(3560, 8262), (3500, 8215), (3450, 8130)], 13)]
MOON, SPORE, SUN = clearing.MOON, clearing.SPORE, clearing.SUN

_rough, _fine, _drift = kit_ground.Noise(5101), kit_ground.Noise(5102), kit_ground.Noise(5103)


@functools.lru_cache(maxsize=None)
def inside(x, y):
    """Distance to the edge of this piece of land, negative in it."""
    far = (abs((x - MIDDLE[0]) / WIDE[0]) ** 2.9 + abs((y - MIDDLE[1]) / WIDE[1]) ** 2.9) ** (1 / 2.9)
    d = (far - 1) * 1020 + 150 * (_rough(x, y, 300) - 0.5)
    # The clearing is below a line from the lower right to the upper left, and the ring of thorns has its own ground
    line = ((3270 - x) * 0.80 + (7960 - y) * 0.60) + 90 * (_rough(x, y, 260) - 0.5)
    return max(d, line, RING - math.hypot(x - BOSS[0], y - BOSS[1]))


def way(x, y):
    """(distance to the middle of the old way, how far along it)."""
    return clearing._line(x, y, ROAD)


def calm(x, y):
    """1 where people walk and fight."""
    return max(1 - smooth(150, 420, math.dist((x, y), FIRE)), 1 - smooth(110, 290, way(x, y)[0]), 0.85 * (1 - smooth(200, 420, math.dist((x, y), (3560, 8480)))))


def walled(x, y):
    """Nobody comes here: the ground may be as rough as it likes."""
    return smooth(20, 110, openwood.walk(x, y))


# Making room

def _keep(part, keep):
    if len(keep) == len(part.faces):
        return
    if hasattr(part, "sway"):
        part.sway = {n: part.sway[i] for n, i in enumerate(keep) if i in part.sway}
    for key in ("faces", "uvs", "colors", "materials", "smooth"):
        values = getattr(part, key)
        setattr(part, key, [values[i] for i in keep])


def make_room(s):
    """Takes away what others have put here. Returns how many plants that were."""
    for part in s.parts:
        ground = part.name.startswith("Ground") or part.name.startswith("Clearing") and part.name != "ClearingStones"
        keep = []
        for i, f in enumerate(part.faces):
            at = [part.verts[k] for k in f]
            if ground:
                gone = all(inside(round(q[0]), round(q[1])) < -45 for q in at)
            else:
                gone = inside(round(sum(q[0] for q in at) / len(at)), round(sum(q[1] for q in at) / len(at))) < -12
            if not gone:
                keep.append(i)
        _keep(part, keep)
    s.parts[:] = [p for p in s.parts if p.faces]
    kept, plants = [], 0
    for thing in s.instances:
        if thing.get("many"):
            rows = [thing["many"][i:i + 6] for i in range(0, len(thing["many"]), 6)]
            rest = [r for r in rows if inside(r[0], r[1]) > -8]
            plants += len(rows) - len(rest)
            if rest:
                kept.append({**thing, "at": rest[0][:3], "yaw": rest[0][3], "scale": rest[0][4], "many": [c for r in rest for c in r]})
        elif inside(*thing["at"][:2]) > 0 or thing["mesh"].startswith(SPARE):
            kept.append(thing)
    s.instances[:] = kept
    lantern = [t["at"] for t in kept if t["mesh"].startswith("LanternPost")]
    # The moonlight of the clearing hangs over this land, and is not ours
    s.lights[:] = [l for l in s.lights if l["tag"] == "sun" or tuple(l["color"]) == clearing.MOON or inside(*l["at"][:2]) > 0 or any(math.dist(l["at"][:2], q[:2]) < 90 for q in lantern)]
    s.fx[:] = [e for e in s.fx if inside(*e["at"][:2]) > 0]
    first, walls = getattr(s, "forest_walls", 0), s.blockers
    middle = lambda b: ((b["min"][0] + b["max"][0]) / 2, (b["min"][1] + b["max"][1]) / 2)
    s.blockers[:] = walls[:first] + [b for b in walls[first:] if inside(*middle(b)) > 0 or any(math.dist(middle(b), q[:2]) < 30 for q in lantern)]
    return plants


def level_hills(s, land, height):
    """Where nobody walks the Blackwood rises into hills. Here rock stands in front of them: they become low, and all that is on them comes down."""
    drop = functools.lru_cache(maxsize=None)(lambda x, y: land(x, y) - height(x, y) if inside(x, y) < 420 else 0.0)
    for part in s.parts:
        for i, (x, y, z) in enumerate(part.verts):
            if abs(x - MIDDLE[0]) < 1600 and abs(y - MIDDLE[1]) < 1700:
                part.verts[i] = (x, y, z - drop(x, y))
    for thing in s.instances:
        x, y, z = thing["at"]
        thing["at"] = [x, y, z - drop(x, y)]
        many = thing.get("many")
        for i in range(0, len(many or ()), 6):
            many[i + 2] = round(many[i + 2] - drop(many[i], many[i + 1]), 1)


def fewer_lamps(s):
    """The ring of thorns behind is in the same picture. Ten candles, three moons and three red lamps were more light than reasons."""
    here = lambda l: math.hypot(l["at"][0] - BOSS[0], l["at"][1] - BOSS[1]) < 1000
    candles = [l for l in s.lights if here(l) and l["candelas"] < 3]
    moons = [l for l in s.lights if here(l) and l["color"][2] > 0.9]
    gone = [l for i, l in enumerate(candles) if i % 3] + moons[1:] + [l for l in s.lights if here(l) and l["color"][0] > 0.9 and l["color"][1] < 0.1 and l["candelas"] < 10]
    for l in candles[::3]:
        l["candelas"], l["radius"] = 6.0, 460
    for l in moons[:1]:
        l["at"], l["candelas"], l["radius"] = [5180, 9250, 560], 130, 1700
    s.lights[:] = [l for l in s.lights if not any(l is g for g in gone)]


# What stands here

def compose(s, height):
    c = clearing.Scene(s, type("Free", (), {"taken": []})())
    c.rng = random.Random(5200)
    along, plain = clearing._along, c.put
    c.put = lambda prop, x, y, *args, z=0.0, **more: plain(prop, x, y, *args, z=height(x, y) + z, **more)
    # The old tree at the left, with light at its feet
    c.put(kit.tree(7, 780, 54, spread=1.1), *TREE, 30, 1.0, [(0, 0, 100)], 58, grow="leaves red fern moss bracken", lush=1.0)
    c.put(kit.tree(2, 620, 40, 0.45), 4620, 7420, 2, 1.1, 74, 34, grow="leaves red bracken", lush=0.9)
    c.put(kit.tree(3, 620, 40, 0.45), 3130, 9090, -12, 0.95, 74, 34, grow="leaves red bracken fern", lush=0.9)
    c.put(props.great_mushroom(3), 3900, 7800, -12, 0.9, 52, 30, grow="blue clover", lush=1.2)
    c.put(props.mushrooms(1), 3985, 7735, 80, 0.9, 42, grow="blue clover", lush=1.2)
    c.put(props.great_mushroom(1), 3560, 8985, 10, 0.72, 46, 30, grow="blue clover fern", lush=1.2)
    c.put(props.mushrooms(2), 3625, 8900, 20, 0.8, 40, grow="blue clover", lush=1.2)
    c.put(props.mushrooms(3), 4245, 8590, 200, 0.5, 26, grow="clover", lush=0.8)
    # A face of rock behind the fire, and another at the right, where the land has always been closed
    for seed, length, high, x, y, yaw in ((1, 480, 150, 4235, 8170, 4), (2, 380, 110, 4385, 8470, -38), (3, 480, 165, 4370, 7900, 30), (4, 520, 125, 3800, 8960, 6), (5, 420, 70, 3180, 8730, -4), (6, 420, 120, 4010, 9010, -30)):
        c.put(kit.bank(seed, length, high), x, y, yaw, 1.0, along(length * 0.8, 7, 46, -6), z=-6, grow="fern moss clover red leaves", lush=0.8)
    c.put(kit.ruin_wall(3, 330, 120)[0], 4165, 9080, -24, 1.0, along(300, 5, 44), grow="gold fern moss", lush=0.9)
    for x, y, yaw, seed in ((4455, 8672, 14, 1), (4205, 8925, -8, 2)):
        c.put(kit.standing_stone(seed, 200), x, y, yaw, 1.0, 40, 34, grow="gold moss", lush=0.9)
    for x, y, kind, size in ((4075, 8015, 1, 0.8), (4190, 8430, 2, 0.85), (3850, 8660, 3, 0.95), (3700, 7745, 2, 1.0), (3470, 8640, 1, 1.05), (4480, 8265, 3, 1.3)):
        c.put(kit.boulders(kind), x, y, 60 * kind, size, 72, int(46 * size), grow="moss fern leaves", lush=0.8)
    # Thorns: those of the passage stand where they stood
    for x, y, yaw, seed, high, size in ((3640, 8010, 137.4, 7, 340, 0.85), (3950, 8080, 42.1, 9, 300, 1.0), (4170, 8330, -42.2, 8, 230, 1.0), (4420, 7740, -8, 6, 430, 1.1)):
        c.put(kit.giant_thorn(seed, high), x, y, yaw, size, 56, int(30 * size), grow="leaves moss", lush=0.5)
    for x, y, yaw, seed in ((4300, 8045, 10, 1), (4420, 8560, -40, 2), (3890, 9010, 5, 1)):
        c.put(kit.brambles(seed), x, y, yaw, 1.0, along(200, 3, 30), z=70 if x > 4000 else 60)
    c.put(kit.log(3, 460, 42), 3640, 8770, 9, 1.0, along(430, 6, 46), (44, 225), grow="fern moss clover leaves", lush=1.0)
    c.put(kit.stump(1), 3390, 8490, 0, 1.0, 60, 42, grow="leaves moss red", lush=0.9)
    for x, y, yaw, seed, size in ((3150, 7930, 45, 1, 0.85), (3560, 8230, 15, 2, 0.85), (4030, 8540, 50, 1, 0.85), (4300, 8830, 45, 2, 0.85), (3860, 7960, 118, 3, 0.9), (3500, 8760, 20, 3, 0.9)):
        c.put(kit.roots(seed, high=12), x, y, yaw, size, along(300, 4, 30), grow="leaves", lush=0.25)
    for x, y, kind, size in ((4560, 7600, 1, 1.1), (4700, 7560, 2, 1.0), (4330, 7480, 2, 1.1), (3520, 9110, 1, 1.0), (3320, 8900, 2, 1.1), (4700, 8060, 1, 1.2), (4640, 7820, 2, 1.1), (3060, 8820, 1, 0.9), (3690, 7560, 1, 0.9)):
        c.put(kit.bush(kind), x, y, c.rng.uniform(-25, 25), size, 62, grow="red bracken leaves", lush=0.9)
    # What lies here since others used the lantern and the spikes
    for thing in s.instances:
        if not thing.get("many") and thing["mesh"].startswith(SPARE) and inside(*thing["at"][:2]) < 0:
            c.feet.append((*thing["at"][:2], 30 if thing["mesh"].startswith("Corpse") else 14, ["gold"] if "Lantern" in thing["mesh"] else [], 0.5))

    # One warm light over the rock. It comes from the same place in the sky as that of the clearing
    sun, falls = (FIRE[0] + 3380, FIRE[1] - 1890), (FIRE[0] - 20, FIRE[1] + 30)
    high = openwood.high("blackwood", *falls) + 2080 - openwood.high("blackwood", *sun)
    s.light((*sun, high), SUN, 105000, 7500, 0.0, True, "sun")
    s.lights[-1].update({"toward": [*falls, 0], "cone": 11.5})
    for x, y, z, candelas, radius in ((3835, 7775, 62, 20, 680), (3500, 8960, 50, 14, 560)):
        s.light((x, y, z), SPORE, candelas, radius)
    s.effect("mist", (3760, 7900, 50), 560, (0.2, 0.5, 0.46))
    s.effect("mist", (4240, 8120, 120), 520, (0.9, 0.6, 0.3))
    return c


# The ground

def pools(x, y):
    """(water, blood) from 0 to 1."""
    shore = 0.7 * (_fine(x, y, 44) - 0.5) + 1.0 * (_fine(x + 900, y, 110) - 0.5)
    water = max(deep * (1 - smooth(0.45, 1.2, math.hypot(x - a, (y - b) * 0.72) / r + 1.5 * shore)) for a, b, r, deep in WATER)
    blood = max(deep * (1 - smooth(0.4, 1.25, math.hypot(x - a, y - b) / r + 0.8 * shore)) for a, b, r, deep in BLOOD)
    for points, half in RUNS:
        d, t = clearing._line(x, y, points)
        blood = max(blood, (0.95 - 0.35 * t) * (1 - smooth(0.5, 1.5, (d + 24 * shore) / half)))
    return water, blood


def relief(x, y, near, water, blood):
    """How high the ground lies over the flat floor: at most 3 cm over it and 7 below it where people walk, and humps where nobody does."""
    d, _ = way(x, y)
    rut = math.exp(-((abs(d) - 46 + 16 * (_fine(x, y, 150) - 0.5)) / 13) ** 2)
    z = 7.0 * (_rough(x, y, 210) - 0.56) + 4.6 * (_fine(x, y, 56) - 0.5) + 2.2 * (_fine(x + 70, y, 24) - 0.5)
    z -= 5.2 * water + 2.4 * blood + 3.0 * rut * (1 - smooth(120, 200, d)) + 1.2 * (1 - smooth(60, 130, d))
    far, who = near(x, y)
    heap = 5.0 * (1 - smooth(-8, 52, far)) * (1 if who[2] > 30 else 0.5) if who else 0.0
    wild = walled(x, y)
    return min(2.8, max(-7.0, z + heap)) * (1 - wild) + wild * min(16.0, max(-10.0, 2.2 * z + 2.4 * heap))


def lay(s, c, land, height, step=11.0):
    near, shadow = clearing.Near(c.feet), clearing.Near([f for f in c.feet if f[2] >= 12])
    old = getattr(s, "clearing", None)

    def beside(x, y):
        """The ground that lies next to this one."""
        if clearing.inside(x, y) < 0 and old is not None:
            (a, b, z), colour, wet = old.corner_at(x, y)
            return (a, b, z - land(x, y) + height(x, y)), colour, wet
        (litter, moss, light), wet = openwood.soil(x, y)
        return (x, y, height(x, y)), (litter, moss, min(1.0, light * 0.95)), wet

    @functools.lru_cache(maxsize=None)
    def corner(i, j):
        x, y = MIDDLE[0] + i * step, MIDDLE[1] + j * step
        d = inside(x, y)
        water, blood = pools(x, y)
        far, who = shadow(x, y)
        bare, (off, _) = calm(x, y), way(x, y)
        drift, patch = _drift(x, y, 290), _fine(x + 300, y - 200, 110)
        # Leaves lie below the crowns and where the wind leaves them, and not where people walk
        under = max(1 - smooth(120, 430, math.dist((x, y), (TREE[0] + 40, TREE[1] + 30))), 1 - smooth(90, 330, math.dist((x, y), (4650, 7440))), 1 - smooth(90, 330, math.dist((x, y), (3160, 9090))))
        litter = max(0.95 * under, 0.9 * smooth(0.5, 0.68, drift) * (1 - 0.75 * bare), 0.55 * walled(x, y)) * (0.62 + 0.66 * patch) * (1 - 0.5 * (1 - smooth(60, 150, off)))
        foot = (1 - smooth(4, 95, far)) if who and who[3] else 0.0
        moss = max(0.85 * foot * min(1.0, who[4]) if who else 0.0, 0.7 * smooth(0.62, 0.8, _drift(x + 3000, y, 240)) * (1 - 0.85 * bare), 0.7 * (1 - smooth(0.0, 0.35, abs(water - 0.25))) * (water > 0.02)) * (0.6 + 0.6 * _fine(x - 700, y + 100, 80))
        light = (0.32 + 0.68 * smooth(-22, 66, far)) * (0.84 + 0.28 * _rough(x + 50, y, 340)) * (1 - 0.12 * (1 - smooth(40, 120, off)))
        wet = 0.5 + 0.5 * water if water > blood else 0.5 - 0.5 * blood
        z = height(x, y) + relief(x, y, near, water, blood)
        colour = (min(1.0, litter), min(1.0, moss), min(1.0, light))
        # Towards its edge it becomes the ground beside it
        k = 1 - smooth(-230, -15, d)
        if k < 1:
            q, other, wet_ = beside(x, y)
            z, colour, wet = z * k + (q[2] + 0.8) * (1 - k), tuple(a * k + b * (1 - k) for a, b in zip(colour, other)), wet * k + wet_ * (1 - k)
        return (x, y, z), colour, wet

    size, parts = 720, {}
    for i in range(-int(WIDE[0] * 1.2 / step), int(WIDE[0] * 1.2 / step)):
        for j in range(-int(WIDE[1] * 1.2 / step), int(WIDE[1] * 1.2 / step)):
            x, y = MIDDLE[0] + (i + 0.5) * step, MIDDLE[1] + (j + 0.5) * step
            if inside(x, y) > 0:
                continue
            key = f"GroveGround{int(x // 1100)}{int(y // 1100)}"
            if key not in parts:
                parts[key] = s.part(key)
                parts[key].sway, parts[key].index = {}, {}
            part, places = parts[key], ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            quad = [corner(*q) for q in places]
            for q, k in zip(quad, places):
                if k not in part.index:
                    part.index[k] = len(part.verts)
                    part.verts.append(q[0])
            part.sway[len(part.faces)] = [1 - q[2] for q in quad]  # build_stage.py writes 1 - sway into the alpha
            part.faces.append(tuple(part.index[k] for k in places))
            part.uvs.append([(q[0][1] / size, -q[0][0] / size) for q in quad])
            part.colors.append([q[1] for q in quad])
            part.materials.append(clearing.GROUND)
            part.smooth.append(True)
    level = lambda x, y: height(x, y) + relief(x, y, near, *pools(x, y))
    paving = s.part("GroveStones")
    count = stones(paving, level, near)
    plants, share = strew(c, near, level)
    c.bed.hand_over(s)
    print(f"Grove: {sum(len(p.faces) for p in parts.values()) * 2} triangles of ground, {count} stones with {paving.triangles()}, {plants} clumps on {share:.0%} of it")
    return plants


def stones(part, level, near):
    """What is left of the paving of the way, and stones that came down from the rock."""
    rng, count, points = random.Random(5300), 0, []
    for _ in range(2600):
        x, y = rng.uniform(3250, 4620), rng.uniform(7950, 9050)
        if way(x, y)[0] < 170 and all(math.dist((x, y), p) > 54 + 26 * _rough(x + 777, y, 300) for p in points):
            points.append((x, y))
    for (x, y), shape in clearing._polygons(points, 2.8, rng, 130):
        off, _ = way(x, y)
        # Whole groups have sunk, and only the middle of the way still has most of its stones
        whole = (1 - smooth(70, 150, off + 40 * (_fine(x, y, 90) - 0.5))) * smooth(0.36, 0.56, _fine(x + 40, y, 230))
        if whole < rng.uniform(0.08, 0.8) or inside(x, y) > -70 or near(x, y)[0] < -6 or clearing._area(shape) < 500:
            continue
        lean = 0.05
        props.flagstone(part, clearing._worn(shape, rng, 0.17), level(x, y) + 3.0 - 2.2 * (1 - whole) * rng.random(), 10, rng, (0.8, 0.79, 0.8), 0.45 * rng.random() ** 2, (rng.uniform(-lean, lean), rng.uniform(-lean, lean)), 1.9)
        count += 1
    for _ in range(3600):
        x, y = rng.uniform(3050, 5150), rng.uniform(7250, 9420)
        d, close = inside(x, y), near(x, y)
        gather = _fine(x - 500, y, 200)
        rocky = close[1] is not None and close[1][2] > 40 and close[0] < 90
        if d > -40 or close[0] < 2 or gather < rng.uniform(0.34, 0.9) - (0.16 if rocky else 0):
            continue
        quiet = calm(x, y)
        size = rng.uniform(3.5, 8) if rng.random() < 0.66 + 0.3 * quiet else rng.uniform(8, 21 - 9 * quiet)
        flat = rng.uniform(0.45, 0.8)
        kit.stone(part, (x, y, level(x, y) + size * flat * (0.2 if quiet < 0.5 else 0.0)), (size, size * rng.uniform(0.85, 1.5), size * flat), rng, 0.3 if size > 11 and rng.random() < 0.4 else 0, (0.72, 0.72, 0.76), tilt=(rng.uniform(-12, 12), rng.uniform(-12, 12)), fine=0.2 if size < 9 else 0.3, boxy=rng.choice((0, 0.6)), bedding=0.15, cracks=0)
        count += 1
    return count


def strew(c, near, level):
    """Clumps at the feet of things and at the edges, in drifts of one kind, and loose leaves where the ground has them. The way and the fire stay bare."""
    rng, count, tried, step, covered = random.Random(5400), 0, 0, 38.0, 0.0
    for i in range(int(2.4 * WIDE[0] / step)):
        for j in range(int(2.4 * WIDE[1] / step)):
            x, y = MIDDLE[0] - 1.2 * WIDE[0] + (i + rng.random()) * step, MIDDLE[1] - 1.2 * WIDE[1] + (j + rng.random()) * step
            d, dice, pick, size = inside(x, y), rng.random(), rng.random(), rng.uniform(0.75, 1.15)
            yaw, seed, shade = rng.uniform(-40, 40), rng.randint(1, 3), rng.uniform(-0.1, 0.1)
            if d > -10:
                continue
            tried += 1
            far, who = near(x, y)
            water, blood = pools(x, y)
            quiet = calm(x, y)
            if far < 4 or blood > 0.2 or water > 0.4 or math.dist((x, y), FIRE) < 130:
                continue
            drift, patch = _drift(x, y, 290), _fine(x + 300, y - 200, 110)
            kinds, chance = (), 0.0
            if who and who[3] and far < 70:
                kinds, chance = who[3], 0.62 * who[4] * (1 - smooth(14, 70, far)) * smooth(0.28, 0.52, patch + 0.1)
            wild = (1 - quiet) ** 2
            edge = max(smooth(-380, -90, d), 0.6 * walled(x, y))
            other = (0.1 + 0.34 * edge) * wild * smooth(0.5, 0.64, drift * 0.75 + patch * 0.3)
            if other > chance:
                kinds, chance = (("red", "bracken", "leaves", "red") if x > 4250 or y > 8900 else ("blue", "fern", "moss", "leaves")), other
            if 0.06 * (1 - 0.4 * quiet) * smooth(0.45, 0.6, drift) > chance:
                kinds, chance, size = ("leaves", "leaves", "twigs"), 0.06, 0.9
            chance *= 1 - 0.55 * quiet
            if not kinds or dice > chance:
                continue
            kind = kinds[int(pick * len(kinds))]
            flat = kind in ("leaves", "twigs")
            c.bed.put(kit.clump(kind, seed), x, y, level(x, y) + (0.4 if flat else 0), yaw * (4 if flat else 1), size * (0.72 if quiet > 0.4 and not flat else 1.0), 0.78 + 0.4 * patch + shade)
            count += 1
            covered += 1900 * size * size
    return count, covered / max(1.0, tried * step * step)


def build(s, land):
    height = functools.lru_cache(maxsize=None)(lambda x, y: land(x, y) - 0.75 * (1 - smooth(0, 420, inside(x, y))) * max(0.0, land(x, y)))
    before = make_room(s)
    level_hills(s, land, height)
    fewer_lamps(s)
    c = compose(s, height)
    after = lay(s, c, land, height)
    print(f"Grove: plants before {before}, now {after}")
