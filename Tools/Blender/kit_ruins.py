"""What is left of the abbey that stood in the forest before the castle: walls and gates of hewn stone, laid block by block, and the
fences of those who came after. Plain Python, no bpy. Made after docs/art/target.jpg."""

import math
import random

import built_parts as built
import growth
from kit import Part

STONE = built.ABBEY
COURSE = 39.0


def _wall(p, rng, y0, y1, top, thick, holes=(), x=0.0, base=-14.0):
    """Courses of hewn blocks along Y. top(y) is how high it still stands. holes are (middle, half width, height where the arch begins)."""
    def free(y, z, half):
        for middle, wide, spring in holes:
            d = max(0.0, abs(y - middle) - half * 0.6)
            if (z < spring and d < wide) or (z >= spring and math.hypot(d, z - spring) < wide + 26):
                return False
        return True

    row, z, crown = 0, base, []
    while z < 900:
        y, any_stone = y0 - (row % 2) * 34, False
        while y < y1:
            long = rng.uniform(56, 98)
            a, b = max(y, y0), min(y + long, y1)
            middle, half = (a + b) / 2, (b - a) / 2
            y += long
            if half < 9 or z + COURSE * 0.6 > top(middle) + rng.uniform(-16, 16) or not free(middle, z + COURSE / 2, half):
                continue
            any_stone = True
            near_top = z + COURSE * 1.8 > top(middle)
            tilt = rng.uniform(-3, 3) if near_top else rng.uniform(-0.5, 0.5)
            deep = thick * rng.uniform(0.93, 1.06)
            low = growth.clamp((z - base) / 120)
            tint = tuple(c * (0.62 + 0.38 * low) * (0.9 if near_top else 1.0) for c in STONE)
            out = rng.choice((0, 0, 0, 3, 6, -4)) + rng.uniform(-1.5, 1.5)
            built.block(p, (deep, 2 * half - 1.6, COURSE - 1.4), (x - out, middle, z + COURSE / 2), (tilt, rng.uniform(-1, 1), rng.uniform(-1.2, 1.2)), rng, tint, 2 if near_top else 1, near_top, foot=False)
            crown = [c for c in crown if abs(c[0] - middle) > (c[1] + half) * 0.6] + [(middle, half, z + COURSE, deep)]
        if not any_stone and z > 60:
            break
        z += COURSE
        row += 1
    # Moss lies on what is open to the rain, and ivy hangs from it
    for middle, half, h, deep in crown:
        if rng.random() < 0.6:
            built.cushion(p, lambda a, b, c, m=middle, h=h, d=deep: (x - d / 2 + a, m + b, h - 1.5 + c), half * 1.9, deep * rng.uniform(0.5, 0.98), rng, 5, rng.choice((0, 10, 18)))
        if rng.random() < 0.3 and h > 90 and not any(abs(middle - m) < w + 50 for m, w, _ in holes):
            built.ivy(p, lambda a, b, c: (x - thick / 2 - 4 - c, a, b), middle, h + 2, h * rng.uniform(0.4, 0.9), half * 2.2, rng, rng.randint(40, 80))


def _arch(p, rng, middle, half, spring, thick, count, deep=46, x=0.0, lost=()):
    """A ring of wedge stones over an opening."""
    for i in range(count):
        if i in lost:
            continue
        a = math.pi * (i + 0.5) / count
        r = half + deep / 2
        wide = math.pi * r / count - 2
        built.block(p, (thick * rng.uniform(1.04, 1.1), wide, deep * rng.uniform(0.94, 1.08)), (x, middle + math.cos(a) * r, spring + math.sin(a) * r), (math.degrees(a) - 90, 0, 0), rng, STONE, 1, True)


def _pier(p, rng, middle, width, height, thick, x=0.0):
    """A square pillar with a foot and a moulding where the arch begins."""
    z, row = -14.0, 0
    while z < height:
        size = 48 if row == 0 else COURSE + rng.uniform(-3, 5)
        grow = 1.22 if row == 0 else 1.0
        for side in ((-1, 1) if row % 2 and width > 84 else (0,)):
            long = width * grow / (2 if side else 1)
            built.block(p, (thick * grow, long - 2, size - 2), (x + rng.uniform(-1.5, 1.5), middle + side * long / 2, z + size / 2), (rng.uniform(-0.6, 0.6), 0, rng.uniform(-1, 1)), rng, tuple(c * (0.66 + 0.34 * growth.clamp(z / 120)) for c in STONE), 1, foot=False)
        z += size
        row += 1
    built.block(p, (thick * 1.16, width * 1.16, 20), (x, middle, z + 9), (0, 0, 0), rng, STONE, 2, True)
    return z + 19


def _fallen(p, rng, spots, spread):
    for x, y in spots:
        for _ in range(rng.randint(3, 6)):
            size = (rng.uniform(34, 62), rng.uniform(44, 84), rng.uniform(28, 40))
            built.block(p, size, (x + rng.uniform(-spread, spread), y + rng.uniform(-spread, spread), size[2] * rng.uniform(0.18, 0.5)), (rng.uniform(-22, 22), rng.uniform(-22, 22), rng.uniform(0, 360)), rng, tuple(c * 0.8 for c in STONE), 3, foot=False)


def great_arch(seed=1):
    """A gate of the abbey along Y, about 1100 wide and 560 high, seen from -X. The great opening is 340 wide around Y = 0, and there is
    a low one at Y = 370. Everything above the arches is broken off in steps."""
    p, rng = Part(f"GreatArch{seed}"), random.Random(seed * 31 + 7)
    ragged = growth.noise(rng, 130)

    def top(y):
        peak = 555 - 0.55 * max(0.0, abs(y - 20) - 190)
        if y > 250:
            peak = 400 - 0.62 * max(0.0, y - 330)
        if y < -250:
            peak = 430 - 1.05 * (-250 - y)
        return max(70.0, peak + 34 * ragged((0, y, 0)))

    _wall(p, rng, -560, 560, top, 88, ((0, 176, 250), (372, 84, 150)))
    _arch(p, rng, 0, 170, 250, 92, 15)
    _arch(p, rng, 372, 78, 150, 90, 9, 38)
    for side in (-1, 1):
        _pier(p, rng, side * 216, 92, 232, 128)
    _pier(p, rng, 482, 62, 140, 108)
    _fallen(p, rng, ((-110, -400), (-130, 560), (80, -520), (110, 470)), 62)
    return p


def ruin_wall(seed, length=420, height=210):
    """A stretch of wall along Y that has come down at one end."""
    p, rng = Part(f"RuinWall{seed}"), random.Random(seed * 17 + 3)
    ragged, way = growth.noise(rng, 110), rng.choice((-1, 1))
    top = lambda y: max(40.0, height * (0.72 - 0.56 * way * y / length) + 42 * ragged((0, y, 0)))
    _wall(p, rng, -length / 2, length / 2, top, 74)
    _fallen(p, rng, ((-76, way * length * 0.42), (70, way * length * 0.3)), 48)
    return p


def broken_pillar(seed, height=260):
    p, rng = Part(f"BrokenPillar{seed}"), random.Random(seed * 13 + 5)
    _pier(p, rng, 0, 96, height, 96)
    _fallen(p, rng, ((-70, 60),), 46)
    return p


def fence(seed, length=330):
    """Posts and rails along Y, that somebody once kept in order."""
    p, rng = Part(f"Fence{seed}"), random.Random(seed * 11 + 2)
    built.rails(p, rng, length, 3)
    return p
