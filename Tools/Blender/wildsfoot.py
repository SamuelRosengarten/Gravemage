"""The foot of the mountain, between everything. Plain Python, no bpy.

The pilgrims wanted to give the mountain a saint and could not agree on her face. So they cut it again, and again, and nobody told them to stop,
until there was a hole where it had been. What looks like scree from afar is every face that was not right. Her hands were done on the first
day, and are perfect. Stairs lead up to the gate, to the wall, to the heath and down to the road: whoever wanted to pass had to cut a step.
The right face exists. One of them made it at night, in the bay below the quarry where no way leads, and it is that of somebody he knew.

+X is up the screen, +Y is right. The saint stands against the rock of the castle and hides nothing but rock.
"""

import random

import kit
import kit_altar as holy
import kit_clearing as old
import kit_forest as forest
import kit_ground
import kit_heath as heath
import kit_wilds as wilds
import openwood
from kit_wilds import FIRE, LAMP, MOON

CAMERA = dict(wilds.CAMERA)
MATERIALS = {"steps": heath.STEPS}  # All of its surfaces are those of the Blackwood and the castle
ENCOUNTER = {}
CLEARINGS = wilds.PLACES["wildsfoot"]["floors"]


def __getattr__(name):
    """FLOORS are the clearings and the open land around them, made when asked for."""
    if name == "FLOORS":
        return CLEARINGS + openwood.floors("wildsfoot")
    raise AttributeError(name)


FIELD = wilds.Field("wildsfoot")
edge, ground = FIELD.edge, FIELD.ground
smooth, wave = openwood.smooth, openwood._wave
AT = openwood.AT["wildsfoot"]

LOOK = {**openwood.CALM, "CanopySize": 1100.0, "CanopyOpen": 0.33, "Exposure": 0.45, "Fill": 0.36, "Sky": 2.6, "Life": [{"Kind": "Mist", "Count": 16}, {"Kind": "Ash", "Count": 24}, {"Kind": "Drips", "Count": 3}]}

SAINT = (5680, 9600)
# (x from, x to, y): the stairs, which lie on the ramps of the terraces
STAIRS = [(1000, 2450, 5400), (900, 2500, 14200), (1000, 2400, 22200), (3050, 4500, 8200), (2900, 4300, 15700), (5250, 6900, 14420), (5700, 7800, 600), (4700, 6100, 26200)]
# Where everybody walked: from stair to stair
WAYS = [(150, [(2400, 5400), (2700, 6600), (2900, 7900), (3100, 8200)]), (150, [(2800, 8200), (2800, 11000), (2600, 14200), (2900, 15700)]), (150, [(2700, 15700), (2700, 19000), (2500, 22200)]),
        (170, [(4500, 1200), (5000, 3400), (5000, 8200), (5100, 11500), (5000, 14420), (5000, 18500), (5200, 22500), (4900, 26200)]), (150, [(5700, 600), (4700, 1000), (4500, 1400)]), (160, [(4300, 15700), (5000, 15300)])]


def trodden(x, y):
    worn = max(1 - smooth(half * 0.4, half * 1.3, wilds._line(x, y, points) + 80 * wave(x, y, 430)) for half, points in WAYS)
    return max(worn, *(1 - smooth(190, 300, max(abs(y - at) - 40, a - x, x - b) + 40 * wave(x, y, 300)) for a, b, at in STAIRS))


def paint(x, y):
    X, Y = x + AT[0], y + AT[1]
    worn, out = trodden(x, y), FIELD.walk(x, y)
    green = smooth(0.05, 0.7, wave(X, Y, 1250, 0.9) + 0.3 * wave(X, Y, 400)) * (1 - 0.85 * worn)
    light = (0.74 + 0.1 * wave(X, Y, 800) + 0.22 * worn) * (1 - 0.4 * smooth(-60, 420, out))
    return 0.24 * smooth(0.3, 0.8, wave(X, Y, 900, 2.2)) * (1 - worn), 0.7 * green, light, 0.0


def mood(x, y):
    green = smooth(-0.2, 0.6, wave(x + AT[0], y + AT[1], 1250, 0.9))
    return kit_ground.Mood(ash=0.55, wine=0.0, murk=0.45, accents=("spire3",), tone=0.8, trodden=0.95 * trodden(x, y), lush=0.05 + 0.4 * green ** 2)


def stair(s, planter, x0, x1, y, rng):
    """Steps across a ramp, 4.3 m wide. The higher, the more crooked. Nobody trips: they lie flush with the ground."""
    x, k = x0, 0
    while x < x1:
        t = (x - x0) / (x1 - x0)
        if rng.random() > 0.05 + 0.16 * t:
            # lift() puts it on the lowest ground below it, and it belongs onto the ground in its middle
            at = y + rng.uniform(-14, 14) * (1 + 2 * t)
            over = openwood.high("wildsfoot", x, at) - min(openwood.high("wildsfoot", x + a, at + b) for a, b in ((0, 0), (45, 0), (-45, 0), (0, 45), (0, -45)))
            s.put(heath.hewn_step(1 + k % 4), (x, at, over + 1.0), rng.uniform(-2, 2) * (1 + 3 * t))
        x += 84
        k += 1
    planter.taken += [(x0 + (x1 - x0) * i / 6, y, 300) for i in range(7)]
    for i, (x, side) in enumerate(((x0 - 40, -1), (x0 - 40, 1), (x1 + 20, -1), (x1 + 20, 1))):
        planter.stand(heath.step_post(1 + (i + int(y) // 100) % 4), x, y + side * 300, -side * 12, radius=70, block=34)
    s.light((x0 - 120, y, 190), LAMP, 30, 1200, 0.12)
    s.light((x1 - 60, y, 190), LAMP, 22, 1000, 0.12)


def stairs(s, planter):
    rng = random.Random(6411)
    for x0, x1, y in STAIRS:
        stair(s, planter, x0, x1, y, rng)


def mountain_saint(s, planter):
    """Seen from the road below and from both ends of the terrace, by the lamps on her scaffold."""
    x, y = SAINT
    # She has only come out of it to the waist, so that the camera sees her hands and the hole from afar. She is part of the rock: one height for all of her, that of the ground before her
    planter.stand(heath.saint(), x, y, 0, 0.78, radius=480, z=-235 + openwood.high("wildsfoot", x - 330, y) - min(openwood.high("wildsfoot", x + a, y + b) for a, b in ((0, 0), (45, 0), (-45, 0), (0, 45), (0, -45))))
    s.block(x - 240, x + 240, y - 470, y + 470)
    planter.clear(x, y, 520, 2600)
    s.light((x - 620, y, 520), LAMP, 80, 2500, 0.07, True)
    s.light((x - 420, y - 480, 300), LAMP, 30, 1100, 0.1)
    s.light((x - 700, y + 300, 1100), MOON, 120, 2600)
    s.effect("mist", (x - 200, y, 60), 800, (0.5, 0.42, 0.36))
    for dx, dy, yaw, kind, size in ((-420, -640, 24, 1, 1.0), (-380, 680, -20, 2, 1.1), (-330, -40, 0, 3, 0.8)):
        planter.stand(heath.scree(kind), x + dx, y + dy, yaw, size, radius=190, block=(70, 150))
    # Ropes, buckets and bread: they only went to sleep
    for dx, dy in ((-620, 560), (-640, -520)):
        planter.stand(kit.crate(), x + dx, y + dy, dx % 50, radius=50, block=36)
    planter.stand(forest.corpse(0), x - 760, y + 420, 200)


def quarry(s, planter):
    put = planter.stand
    put(heath.nose_shelf(), 3430, 6450, 10, radius=230, block=(36, 190))
    s.light((3300, 6450, 200), LAMP, 28, 950, 0.1)
    put(heath.quarry_crane(), 3350, 8750, 10, radius=330, block=(80, 90))
    s.block(3260, 3460, 8960, 9180)
    for x, y, yaw, kind in ((2350, 6350, 20, 1), (3250, 7250, -14, 3), (2050, 8300, 30, 2)):
        put(heath.half_made(kind), x, y, yaw, radius=110, block=62)
    for x, y, yaw, kind in ((3680, 10900, 10, 1), (3780, 11900, -14, 2), (3250, 17900, 8, 3), (3350, 19000, -6, 1), (3750, 3500, 16, 2), (4050, 22900, -12, 1)):
        put(heath.scree(kind), x, y, yaw, 1.15, radius=230, block=(80, 200))
    s.light((3050, 7600, 430), MOON, 46, 1600)


def below_the_gate(s, planter):
    """The last who came up did not cut a step. They lay down for one."""
    for x, y, yaw, kind in ((5500, 14240, 80, 1), (5840, 14590, 96, 0), (6180, 14230, 86, 1), (6520, 14560, 92, 3)):
        planter.stand(forest.corpse(kind), x, y, yaw, radius=50)
    # What the castle throws out of its windows: guests, a pew, and a chandelier that still burns
    x, y = 5480, 17700
    planter.stand(forest.body_heap(2), x + 60, y, 30, 1.1, radius=150, block=(80, 90))
    planter.stand(holy.fallen_chandelier(1), x - 60, y + 330, 20, radius=130, block=70)
    planter.stand(holy.pew(1, "smashed"), x - 30, y - 320, 24, radius=150, block=(50, 110))
    planter.stand(holy.pew(2, "toppled"), x + 150, y + 90, 70, radius=100)
    planter.clear(x - 200, y, 420, 1100)
    s.light((x - 120, y + 300, 130), LAMP, 36, 1150, 0.16)


def his_face(s, planter):
    """Hidden: below the quarry, in the bay under the cliff."""
    x, y = 1330, 9300
    planter.stand(heath.fair_face(), x, y, 0, radius=240, block=(70, 120))
    planter.clear(x, y, 220, 700)
    s.light((x - 260, y - 40, 190), LAMP, 22, 1000, 0.14)
    for dx, dy, kind in ((30, -230, "gold"), (60, 220, "gold"), (-40, -190, "blue"), (-60, 210, "blue")):
        s.put(old.clump(kind, 1), (x + dx, y + dy, 0), dy % 30, 1.1)


# What is found between them

def not_her(c):
    """Three that were given up."""
    for dx, dy, kind, yaw in ((60, -170, 1, 14), (110, 30, 3, -8), (20, 200, 2, 20)):
        c.put(heath.half_made(kind), dx, dy, yaw, 1.0, 60)
    c.put(kit.candles(1), -40, 20, 0, 1.2)
    c.light(-90, 20, 120, LAMP, 20, 900, 0.14)


def spoilt(c):
    c.put(heath.scree(c.rng.randint(1, 3)), 60, 0, c.rng.uniform(-12, 12), 1.2, (80, 200))
    c.light(-120, 0, 360, MOON, 32, 1300)


def resting_mason(c):
    """He sat down with his lamp to think about her chin."""
    c.put(heath.half_made(3), 90, 0, -6, 1.1, 66)
    p = c.s.part("Masons") if not any(q.name == "Masons" for q in c.s.parts) else next(q for q in c.s.parts if q.name == "Masons")
    forest.corpse_into(p, (c.x + 10, c.y - 90, 0), c.rng, 24, seat=True, kind=2)
    c.put(forest.campfire(False), -130, 60, 0, 1.0, 38)
    c.light(-130, 50, 90, FIRE, 22, 950, 0.25)


def small_altar(c):
    for dy, kind in ((-150, 1), (150, 3)):
        c.put(heath.step_post(kind), 30, dy, -dy / 12, 1.0, 34)
    c.put(heath.nose_shelf(), 130, 0, 0, 0.62, (26, 120))
    c.light(-50, 0, 130, LAMP, 26, 1000, 0.12)


SCENES = (not_her, resting_mason, spoilt, small_altar)


def build():
    rng = random.Random(6401)
    pines, bare = [kit.pine(11, 640), kit.pine(12, 780)], [forest.bare_tree(3, 560), forest.bare_tree(4, 660)]

    def kinds(x, y, dice):
        return (rng.choice(pines), 120, 780, 130, 0) if dice < 0.5 else (rng.choice(bare), 110, 620, 140, 200)

    return heath.compose(FIELD, 6401, kinds, paint, mood, (stairs, mountain_saint, quarry, below_the_gate, his_face), scenes=SCENES, apart=2400, hedge=6000, clumps=("gold", "moss", "fern"))
