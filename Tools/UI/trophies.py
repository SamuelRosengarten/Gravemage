"""What bosses and Wanderers leave behind, for the wall of the anvil: eleven things side by side, each in a cell of CELL, in the order of
Content/Data/Trophies.json. hud_forge.py sculpts and renders them as the scene Trophies, panel_art.py cuts them into trophy_<Id>.

Each has to be known by its outline alone, because what the player does not have yet is only a shadow.
"""

import math
import random

import numpy as np

CELL = 52
ORDER = ["Heartwood", "Spinneret", "LastNoose", "IronEmber", "RedThread", "Clapper", "DeadMansPurse", "WeddingRope", "ColdWick", "ThirdVoice", "Jaw"]
BRASS, IRON, STEEL = dict(colors="BRASSES", rust=0.12), dict(colors="IRONS", rust=0.5), dict(colors="STEELS", rust=0.3)


def heartwood(m, x, y, tools):
    """A heart that grew rings. It is still warm."""
    bark = dict(colors="TIMBER", tint=(0.86, 0.72, 0.66), fuse="heartwood")
    m.rod([(x - 8, y - 9, 0), (x - 5, y + 2, 1), (x, y + 15, 0)], [9.0, 10.5, 2.0], "wood", count=12, sides=16, **bark)
    m.rod([(x + 8, y - 9, 0), (x + 5, y + 2, 1), (x, y + 15, 0)], [8.6, 10.0, 2.0], "wood", count=12, sides=16, **bark)
    for dx, top, r in ((-7, -23, 3.4), (1, -20, 2.6), (9, -22, 3.0)):  # cut roots, like veins
        m.rod([(x + dx * 0.7, y - 12, 1), (x + dx, top + y + 5, 2), (x + dx * 1.35, top + y, 1)], [r * 1.2, r, r * 0.86], "wood", count=8, sides=10, **bark)
    for points in ([(-9, -7), (-5, -1), (-7, 4), (-1, 10)], [(7, -8), (3, -3), (6, 3)], [(-5, -1), (1, -3)]):
        m.rod([(x + a, y + b, 10.6 - abs(a) * 0.20 - max(0, b) * 0.34) for a, b in points], [1.3, 1.5, 0.5], "eye", count=12, sides=6, sub=0, color=(0.50, 1.0, 0.22), glow=0.55)
    m.rod([(x + 3, y + 13, 2), (x + 8, y + 18, 4), (x + 15, y + 17, 3)], [1.9, 1.3, 0.4], "wood", count=10, sides=8, colors="TIMBER", tint=(0.7, 0.6, 0.56))


def spinneret(m, x, y, tools):
    """A bobbin of silk, and the four legs that wound it."""
    for side in (-1, 1):
        for a, b, c in (((6, -9), (17, -17), (21, -4)), ((7, 5), (19, 3), (20, 18))):
            m.rod([(x + side * p[0], y + p[1], d) for p, d in zip((a, b, c), (1, 5, 0))], [2.5, 2.1, 0.5], "chitin", count=14, sides=9)
    m.rod([(x, y - 19, 0), (x, y - 13, 0), (x, y, 0), (x, y + 13, 0), (x, y + 19, 0)], [3.0, 8.4, 11.6, 8.4, 3.0], "silk", count=22, sides=20, tint=(0.92, 0.90, 1.0))
    for i in range(9):
        v = -13 + i * 3.25
        r = np.interp(abs(v), [0, 13], [11.9, 8.6])
        m.rod([(x + r * math.cos(t), y + v + 1.8 * math.cos(t), r * math.sin(t)) for t in (math.pi * k / 12 for k in range(13))], [0.62] * 3, "silk", count=24, sides=5, sub=0)
    for s in (-1, 1):
        m.rod([(x, y + s * 17, 0), (x, y + s * 21, 0)], [5.0, 4.4], "bone", count=5, sides=14)
    m.rod([(x + 9, y + 6, 8), (x + 13, y + 13, 7), (x + 9, y + 22, 4)], [0.7, 0.6, 0.5], "silk", count=12, sides=5, sub=0)


def last_noose(m, x, y, tools):
    """Thirteen turns and a loop that fits everybody."""
    hemp = dict(tint=(1.05, 0.92, 0.74))
    m.rod([(x + 1, y - 24, 0), (x, y - 16, 0), (x, y - 9, 0)], [2.3, 2.3, 2.3], "rope", count=10, sides=10, **hemp)
    for i in range(7):
        v = y - 15 + i * 2.7
        m.hoop(x, v, 0.01, 0.01, 0) if False else m.rod([(x - 5.0, v + 1, 0.5), (x, v + 0.2, 4.4), (x + 5.0, v - 0.8, 0.5)], [1.75] * 3, "rope", count=10, sides=8, **hemp)
    m.rod([(x + 11.5 * math.sin(a) * (1 - 0.18 * math.cos(a)), y + 12.5 - 10.5 * math.cos(a), 1.5) for a in (math.tau * k / 26 for k in range(27))], [2.3] * 3, "rope", count=52, sides=10, **hemp)
    for a in (0.9, 1.5, 2.0):  # somebody held on to it
        m.rod([(x + 11.5 * math.sin(a) + 2.2, y + 12.5 - 10.5 * math.cos(a), 2), (x + 11.5 * math.sin(a) + 2.8, y + 15.5 - 10.5 * math.cos(a), 3)], [1.2, 0.5], "gore", count=5, sides=6)


def iron_ember(m, x, y, tools):
    """What beat in Malgrave's breastplate."""
    from rpg_mesh import ball
    m.add(ball(13.2, 13.2, 13.2, 20, 14), "eye", tools.P(x, y + 1, 0), sub=1, color=(1.0, 0.33, 0.05), glow=0.62)
    for tilt in (-62, -20, 22, 64):
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        m.rod([(x + 15.0 * math.sin(t) * c, y + 1 - 15.0 * math.cos(t) + 0.01, 15.0 * math.sin(t) * 0.55 + 4 * s) for t in (math.pi * k / 14 - math.pi / 2 * 0 for k in range(15))] if tilt > 0
              else [(x - 15.0 * math.sin(t) * c, y + 1 - 15.0 * math.cos(t) + 0.01, 15.0 * math.sin(t) * 0.55 + 4 * s) for t in (math.pi * k / 14 for k in range(15))], [1.9] * 3, count=26, sides=8, **IRON)
    m.rod([(x - 15.5, y + 1, 1), (x - 8, y + 4, 13), (x + 8, y + 4, 13), (x + 15.5, y + 1, 1)], [2.2] * 3, count=20, sides=8, **IRON)
    for a in (-90, -38, 38, 90, 142, 218):
        m.spike(x + 15 * math.sin(math.radians(a)), y + 1 - 15 * math.cos(math.radians(a)), a - 90, 8.0, 2.5, 1.0, **STEEL)
    m.studs([(x - 8, y + 4, 14.4), (x, y + 4.4, 15.4), (x + 8, y + 4, 14.4)], 1.7, **BRASS)


def red_thread(m, x, y, tools):
    """Seraphine's needle. It has not been let go of for long."""
    m.rod([(x - 22, y + 21, 0), (x - 4, y + 2, 2), (x + 15, y - 16, 2), (x + 21, y - 22, 1)], [0.3, 1.9, 2.3, 1.3], count=22, sides=10, colors="STEELS", rust=0.05)
    m.rod([(x + 14.5, y - 18.5, 2), (x + 19.5, y - 17.5, 2), (x + 20, y - 22.5, 2), (x + 16.0, y - 21.5, 2), (x + 14.5, y - 18.5, 2)], [1.0] * 3, count=18, sides=7, sub=0, **BRASS)
    from rpg_mesh import ball
    m.add(ball(11.5, 11.5, 10.5, 18, 12), "cloth", tools.P(x - 2, y + 4, 2), sub=1, colors="CRIMSONS", tint=(1.1, 0.8, 0.85))
    rng = random.Random(4)
    for i in range(13):
        a, b = rng.uniform(0, math.pi), rng.uniform(-0.7, 0.7)
        loop = []
        for k in range(13):
            t = math.pi * k / 12
            u, w = 12.0 * math.cos(t), 11.2 * math.sin(t)
            loop.append((x - 2 + u * math.cos(a) - 6 * b * math.sin(a), y + 4 + u * math.sin(a) + 6 * b * math.cos(a), 2 + w * math.sqrt(1 - b * b * 0.5)))
        m.rod(loop, [0.95] * 3, "cloth", count=20, sides=6, sub=0, colors="CRIMSONS", tint=(1.3, 0.75, 0.8))
    m.rod([(x + 18, y - 20, 3), (x + 23, y - 9, 3), (x + 14, y - 1, 5), (x + 8, y + 2, 11)], [0.8] * 3, "cloth", count=20, sides=6, sub=0, colors="CRIMSONS", tint=(1.3, 0.7, 0.75))
    m.rod([(x - 9, y + 12, 7), (x - 8, y + 18, 6), (x - 9.5, y + 24, 5)], [1.0, 0.8, 1.7], "gore", count=10, sides=7)


def clapper(m, x, y, tools):
    """Torn out of the bell. Whoever carries it hears it."""
    m.hoop(x, y - 19, 4.4, 1.7, 0, **IRON)
    m.rod([(x, y - 15, 0), (x + 0.5, y - 6, 1), (x, y + 2, 1)], [2.6, 2.1, 3.2], count=12, sides=12, colors="BRASSES", rust=0.35)
    m.rod([(x, y - 1, 1), (x, y + 2, 1), (x, y + 10, 1), (x, y + 18, 1), (x, y + 21, 1)], [3.2, 9.0, 12.8, 9.4, 3.4], count=22, sides=22, colors="BRASSES", rust=0.2)
    m.rod([(x + 12.9 * math.cos(t), y + 10, 1 + 12.9 * math.sin(t)) for t in (math.pi * k / 14 for k in range(15))], [1.1] * 3, count=26, sides=7, sub=0, colors="BRASSES", rust=0.0)
    for a in (-1, 1):
        m.rod([(x + a * 14.5, y + 1, 3), (x + a * 18.5, y + 9, 2), (x + a * 15.5, y + 18, 3)], [0.5, 1.1, 0.5], "eye", count=10, sides=6, sub=0, color=(1.0, 0.72, 0.22), glow=0.5)
        m.rod([(x + a * 19.0, y + 2, 2), (x + a * 23.0, y + 9.5, 1), (x + a * 20.0, y + 17, 2)], [0.4, 0.9, 0.4], "eye", count=10, sides=6, sub=0, color=(1.0, 0.72, 0.22), glow=0.35)
    m.rod([(x - 6, y + 4, 11.5), (x - 4, y + 9, 13.2), (x - 7, y + 14, 11.2)], [0.5, 0.9, 0.3], "leather", count=8, sides=5, sub=0, colors="SOOTS", tint=(0.2, 0.2, 0.2))


def dead_mans_purse(m, x, y, tools):
    """Sewn from somebody who could not pay."""
    from rpg_mesh import cylinder
    skin = dict(colors="LEATHERS", tint=(1.05, 0.82, 0.74), fuse="purse")
    m.rod([(x, y - 9, 0), (x, y - 4, 1), (x - 1, y + 7, 1), (x, y + 16, 0), (x, y + 19, 0)], [5.0, 9.5, 16.0, 13.0, 4.0], "leather", count=20, sides=22, **skin)
    for a in range(-2, 3):
        m.rod([(x + a * 2.0, y - 8, 2), (x + a * 3.6, y - 15, 3), (x + a * 5.0, y - 19 + abs(a), 1)], [2.6, 2.4, 1.0], "leather", count=8, sides=8, **skin)
    m.rod([(x - 6.4, y - 9, 1), (x, y - 8, 6.8), (x + 6.4, y - 9, 1)], [1.5] * 3, "rope", count=14, sides=8)
    m.rod([(x + 5, y - 8, 5), (x + 10, y - 3, 11), (x + 8, y + 5, 14)], [1.1, 1.0, 1.0], "rope", count=10, sides=7)
    m.rod([(x - 9, y + 2, 12.0), (x - 3, y + 7, 15.6), (x + 1, y + 14, 12.8)], [0.6] * 3, "gore", count=12, sides=6)
    for dx, dy in ((-8, 4), (-5, 2.5), (-4, 8), (-1, 7), (-1, 12), (2.5, 11)):
        m.rod([(x + dx - 1.3, y + dy + 1.3, 13.6), (x + dx + 1.3, y + dy - 1.3, 14.4)], [0.55, 0.55], "rope", count=5, sides=6, sub=0)
    for dx, dy, d, turn in ((-17, 18, 4, 20), (-10, 21, 8, -10), (15, 19, 5, -25), (9, 22, 7, 15), (1, 22.5, 9, 5)):
        m.add(cylinder(5.0, 1.7, sides=16, bevel=0.2), "metal", tools.P(x + dx, y + dy, d), (0, 70 + turn * 0.4, turn), sub=0, colors="GILDED", rust=0.0)


def wedding_rope(m, x, y, tools):
    """Two rings, one knot. They meant it."""
    for s in (-1, 1):
        cx = x + s * 7.5
        m.hoop(cx, y - 7, 10.0, 2.3, s * 1.2, colors="GILDED", rust=0.0)
        m.add(tools.gem(4.2, 6.6, 6), "eye", tools.P(cx + s * 2.5, y - 18.5, 2), sub=0, color=(1.0, 0.20, 0.34) if s < 0 else (0.62, 0.78, 1.0), glow=0.32)
    hemp = dict(tint=(1.15, 0.86, 0.84))
    m.rod([(x - 6, y + 1, 3), (x, y - 4, 7), (x + 6, y + 1, 3), (x, y + 5, 7), (x - 6, y + 1, 3)], [2.3] * 3, "rope", count=26, sides=9, **hemp)
    for s in (-1, 1):
        m.rod([(x + s * 3, y + 3, 6), (x + s * 13, y + 2, 5), (x + s * 15, y + 9, 4), (x + s * 5, y + 7, 7)], [2.0] * 3, "rope", count=20, sides=8, **hemp)
        m.rod([(x + s * 2, y + 6, 6), (x + s * 6, y + 14, 4), (x + s * 4, y + 23, 2)], [2.1, 2.1, 2.7], "rope", count=12, sides=8, **hemp)
    m.rod([(x + 4, y + 20, 4), (x + 4.5, y + 24, 4)], [2.0, 0.8], "gore", count=5, sides=7)


def cold_wick(m, x, y, tools):
    """It burns when nobody looks at it."""
    cold = (0.25, 0.88, 1.0)
    m.rod([(x, y + 17, 0), (x, y + 19, 0), (x, y + 22, 0)], [15.0, 17.0, 11.5], count=8, sides=22, **IRON)
    m.hoop(x + 18.5, y + 17, 5.0, 1.6, 0, **IRON)
    m.rod([(x, y + 17, 0), (x, y + 10, 0), (x + 0.5, y, 0), (x, y - 3, 0)], [10.0, 8.0, 7.4, 7.8], "wax", count=16, sides=18, tint=(0.84, 0.94, 1.0))
    for dx, low in ((-6.5, 14), (-2.0, 9), (3.0, 16), (6.8, 7)):
        m.rod([(x + dx, y - 2.5, 5.5), (x + dx * 1.12, y + low * 0.5, 7.2), (x + dx * 1.2, y + low, 7.6)], [1.5, 1.4, 2.3], "wax", count=10, sides=8, tint=(0.84, 0.94, 1.0))
    m.rod([(x, y - 2, 1), (x + 0.6, y - 7, 1)], [0.9, 0.7], "leather", count=5, sides=6, sub=0, colors="SOOTS", tint=(0.3, 0.3, 0.3))
    m.rod([(x, y - 5, 1), (x - 0.5, y - 10, 1.5), (x + 0.8, y - 17, 1.5), (x - 1.2, y - 25, 1)], [2.0, 5.4, 3.7, 0.2], "eye", count=18, sides=14, color=cold, glow=0.62)
    m.rod([(x - 5, y - 9, 0), (x - 7.5, y - 14, 0), (x - 5.8, y - 20, 0)], [1.6, 1.5, 0.1], "eye", count=10, sides=8, color=cold, glow=0.45)
    m.rod([(x + 5, y - 9, 0), (x + 7.0, y - 13, 0), (x + 6.2, y - 17, 0)], [1.4, 1.3, 0.1], "eye", count=10, sides=8, color=cold, glow=0.45)


def third_voice(m, x, y, tools):
    """Three mouths, and the pipe they shared."""
    for dx, tall, r in ((-9, 17, 3.6), (0, 23, 4.2), (9, 15, 3.4)):
        m.rod([(x + dx * 0.55, y + 20, -2), (x + dx * 0.8, y + 4, -2), (x + dx, y - tall, -2)], [r * 0.9, r, r * 1.15], count=16, sides=14, colors="BRASSES", rust=0.4)
        m.hoop(x + dx, y - tall, 0.1, r * 1.35, -2, **BRASS) if False else None
        m.rod([(x + dx, y - tall - 0.6, -2), (x + dx, y - tall + 1.6, -2)], [r * 1.5, r * 1.5], count=5, sides=16, **BRASS)
    for i, (dx, dy, size, colour) in enumerate(((-10.5, 5, 6.0, (1.0, 0.22, 0.16)), (10.5, 5, 6.0, (0.25, 0.5, 1.0)), (0, 11, 7.4, (0.25, 1.0, 0.35)))):
        tools.skull(m, tools.P(x + dx, y + dy, 7 + i), (1, dx * 0.03, 0.02), (0.02, dx * 0.008, 1), size, None, f"voice{i}", eye=(colour, 0.6))
    m.rod([(x - 13, y + 17, 5), (x, y + 23, 9), (x + 13, y + 17, 5)], [3.2, 4.2, 3.2], "robe", count=18, sides=12, colors="CRIMSONS", tint=(0.72, 0.55, 0.9))


def jaw(m, x, y, tools):
    """Open, and patient."""
    for s in (-1, 1):
        arch = [(x + 18.5 * math.cos(t), y + 4 + s * (2 + 14.5 * math.sin(t)) - 2, 1 + 3 * math.sin(t)) for t in (math.pi * k / 16 for k in range(17))]
        m.rod(arch, [2.3] * 3, count=32, sides=9, colors="IRONS", rust=0.75)
        for k in range(1, 8):
            t = math.pi * k / 8
            a, b = x + 18.5 * math.cos(t), y + 2 + s * (2 + 14.5 * math.sin(t))
            inward = math.degrees(math.atan2(y + 2 - b, (x - a) * 0.35))
            m.spike(a, b, inward, 8.6 if k % 2 else 6.8, 2.1, 4.0, **STEEL)
    for s in (-1, 1):
        m.rod([(x + s * 18.5, y + 2, 1), (x + s * 24, y + 2, 1)], [3.6, 2.8], count=6, sides=12, **IRON)
    m.rod([(x - 17, y + 2, 0), (x + 17, y + 2, 0)], [1.6, 1.6], count=8, **IRON)
    m.rod([(x, y + 2, -1), (x, y + 2, 1.8)], [5.6, 5.0], count=5, sides=18, colors="BRASSES", rust=0.55)
    m.chain([(x + 2, y + 18, 2), (x + 8, y + 24, 2), (x + 20, y + 22, 2)], 2.9, 0.9, **IRON)
    for dx, dy in ((-7, -7), (6, 11), (12, -6)):
        m.rod([(x + dx, y + dy, 5), (x + dx + 1, y + dy + 4, 5.5)], [1.5, 0.5], "gore", count=6, sides=7)


def scene(m, tools):
    for index, builder in enumerate((heartwood, spinneret, last_noose, iron_ember, red_thread, clapper, dead_mans_purse, wedding_rope, cold_wick, third_voice, jaw)):
        builder(m, CELL * (index + 0.5), CELL * 0.5, tools)
