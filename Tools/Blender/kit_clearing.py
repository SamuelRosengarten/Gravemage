"""Props for close looks, made after docs/art/target.jpg for a 4K screen: the broken arch of single stones, the old tree, glowing mushrooms,
logs, mats of roots, a fence and small plants. Plain Python, no bpy. Their surfaces are painted by Tools/Textures/clearing.py.

Brightness is painted into the corners: dark where something meets the ground, light at worn edges. Names begin like those of the older
kits, because Scenery.json and the crows know things by the beginning of their name. What is strewn is called Plant and throws no shadow.
"""

import functools
import math
import random

import growth
import kit
import rpg_mesh as shapes
from kit import Part

kit.TILE.update({"old_bark": 300, "old_timber": 300, "clearing_earth": 720, "clearing_litter": 340, "clearing_moss": 340})
STONE, TIMBER, BARK, SKIN, CROWN, PLANTS = "hewn_stone", "old_timber", "old_bark", "cap_skin", "leaf_mass", "undergrowth"
WARM = (1.0, 0.95, 0.86)
WINE = (0.95, 0.5, 0.6)  # Turns the rust of the old tree into the dark red of the wood around it


# Stone. The sheet hewn_stone has 64 long faces, 28 square ones and a strip of moss. Later rows are more overgrown.

def _cell(rng, moss, square):
    """(u, v of the lower left corner, width, height) of a face of the sheet. moss from 0 to 1 is how overgrown it may be."""
    if square:
        i = rng.randrange(12) if moss < 0.25 else rng.randrange(12, 20) if moss < 0.6 else rng.randrange(20, 28)
        return i % 8 / 8, 0.5 - (i // 8 + 1) / 8, 1 / 8, 1 / 8
    i = rng.randrange(24) if moss < 0.25 else rng.randrange(24, 40) if moss < 0.6 else rng.randrange(40, 64)
    return i % 8 / 8, 1 - (i // 8 + 1) / 16, 1 / 8, 1 / 16


def _moss_cell(rng):
    return 0.5 + rng.randrange(4) / 8, 0.0, 1 / 8, 1 / 8


def sheet_uvs(verts, faces, rng, moss=0.0, inset=0.04, cells=None):
    """Lays every side of a stone into a face of the sheet, so that its painted edges lie on its real edges."""
    low, high = [min(v[k] for v in verts) for k in range(3)], [max(v[k] for v in verts) for k in range(3)]
    span = [max(1e-3, b - a) for a, b in zip(low, high)]
    found, uvs = cells or {}, []
    for f in faces:
        n = growth.normal_of([verts[i] for i in f])
        axis = max(range(3), key=lambda k: abs(n[k]))
        side = axis, n[axis] > 0
        a, b = ((1, 2), (0, 2), (1, 0))[axis]
        if side not in found:
            ratio = span[a] / span[b]
            found[side] = (*_cell(rng, moss + (0.25 if side == (2, True) else 0), 0.62 < ratio < 1.5), ratio <= 0.62)
        u, v, w, h, turned = found[side]
        uv = []
        for i in f:
            s, t = (verts[i][a] - low[a]) / span[a], (verts[i][b] - low[b]) / span[b]
            s, t = (t, s) if turned else (s, t)
            uv.append((u + w * (inset + (1 - 2 * inset) * s), v + h * (inset + (1 - 2 * inset) * t)))
        uvs.append(uv)
    return uvs


def block(p, size, at, rot, rng, moss=0.0, tint=WARM, chips=2, place=None, round_=3.2, cell=30):
    """A hewn stone: rounded edges that are nicked, knocked corners, and faces of its own."""
    lines = []
    for s in size:
        r, inner = min(round_, s * 0.2), max(0, round((s - 2 * round_) / cell) - 1)
        lines.append([-s / 2, -s / 2 + r] + [-s / 2 + r + (s - 2 * r) * (k + 1) / (inner + 1) for k in range(inner)] + [s / 2 - r, s / 2])
    last = [len(l) - 1 for l in lines]
    index, verts, light = {}, [], []
    lumps = growth.noise(rng, 26, 4)
    cuts = []
    for _ in range(chips):
        corner = [rng.choice((-1, 1)) for _ in range(3)]
        corner[rng.randrange(3)] *= rng.choice((1, 1, 0.25))
        way = shapes._normal([c / s for c, s in zip(corner, size)])
        cuts.append((way, sum(abs(w) * s / 2 for w, s in zip(way, size)) * rng.uniform(0.8, 0.93)))

    def vertex(key):
        if key not in index:
            q = [lines[k][key[k]] for k in range(3)]
            rim = [k for k in range(3) if key[k] in (0, last[k])]
            if len(rim) > 1:
                # An edge or a corner: back onto the rounding
                r = [min(round_, s * 0.2) for s in size]
                less = 1 - 1 / math.sqrt(len(rim))
                nick = 1 + max(0.0, lumps(q)) * 1.6
                for k in rim:
                    q[k] -= math.copysign(r[k] * less * nick, q[k])
            else:
                q[rim[0]] += 0.9 * lumps(q)
            worn = 1.0 if len(rim) > 1 else 0.86
            for way, far in cuts:
                over = sum(a * b for a, b in zip(q, way)) - far
                if over > 0:
                    q, worn = [a - b * over for a, b in zip(q, way)], 0.96
            index[key] = len(verts)
            verts.append(tuple(q))
            light.append(worn * (0.86 + 0.14 * growth.clamp(0.5 + q[2] / size[2])))
        return index[key]

    faces = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side in (0, last[axis]):
            for i in range(last[u]):
                for j in range(last[v]):
                    corners = []
                    for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        key = [0, 0, 0]
                        key[axis], key[u], key[v] = side, a, b
                        corners.append(vertex(tuple(key)))
                    faces.append(tuple(corners) if side else tuple(reversed(corners)))
    uvs = sheet_uvs(verts, faces, rng, moss)
    own = rng.uniform(0.82, 1.0)
    warm = rng.uniform(-0.03, 0.03)
    done = growth.moved((verts, faces), at, rot)[0]
    growth.put(p, [place(q) for q in done] if place else done, faces, STONE, uvs, light, None, (tint[0] * own * (1 + warm), tint[1] * own, tint[2] * own * (1 - warm)))


def moss_pad(p, at, rx, ry, high, rng, yaw=0.0, light=1.0):
    """A cushion of moss that hangs a little over the edge of what it lies on."""
    sides, wave = 12, growth.noise(rng, 0.9)
    u, v, w, h = _moss_cell(rng)
    verts, colours, uvs = [(0, 0, high)], [light], [(0.5, 0.5)]
    for share, z, l in ((0.5, 0.92, 0.95), (0.84, 0.5, 0.85), (1.0, -0.25, 0.45)):
        for i in range(sides):
            a = math.tau * i / sides
            r = share * (1 + 0.32 * wave((math.cos(a), math.sin(a), share)))
            verts.append((math.cos(a) * r * rx, math.sin(a) * r * ry, z * high))
            colours.append(l * light)
            uvs.append((0.5 + 0.48 * math.cos(a) * share, 0.5 + 0.48 * math.sin(a) * share))
    faces = [(0, 1 + i, 1 + (i + 1) % sides) for i in range(sides)]
    faces += [(1 + k * sides + i, 1 + (k + 1) * sides + i, 1 + (k + 1) * sides + (i + 1) % sides, 1 + k * sides + (i + 1) % sides) for k in range(2) for i in range(sides)]
    growth.put(p, growth.moved((verts, faces), at, (0, 0, yaw))[0], faces, STONE, [[(u + w * uvs[i][0], v + h * uvs[i][1]) for i in f] for f in faces], colours)


def rock(p, at, size, rng, moss=0.3, tint=WARM, yaw=None, tilt=(0, 0), sides=14, rings=9):
    """A stone that frost has cut, out of the same quarry."""
    verts, faces = growth.cut_stone(rng, *size, planes=8, sides=sides, rings=rings, rough=0.03)
    colours = [0.36 + 0.64 * growth.smooth(v[2] / size[2] * 0.7 + 0.5) for v in verts]
    uvs = sheet_uvs(verts, faces, rng, moss, 0.12)
    done = growth.moved((verts, faces), at, (*tilt, rng.uniform(0, 360) if yaw is None else yaw))[0]
    start = len(p.verts)
    growth.put(p, done, faces, STONE, uvs, colours, 26, tint)
    if moss > 0.5:
        moss_pad(p, (at[0], at[1], at[2] + size[2] * 0.78), size[0] * 0.55, size[1] * 0.6, size[2] * 0.2, rng, 0, 0.9)
    return start


def flagstone(p, outline, z, thick, rng, tint=WARM, moss=0.0, tilt=(0.0, 0.0), rise=1.4, uv=None):
    """A flat stone from its outline (x, y) around its middle: a top that is a little round, a worn edge, and sides that go into the earth."""
    n = len(outline)
    cx, cy = sum(q[0] for q in outline) / n, sum(q[1] for q in outline) / n
    reach = max(math.hypot(x - cx, y - cy) for x, y in outline) or 1.0
    u, v, w, h = uv or _cell(rng, moss, True)
    turn = rng.uniform(0, math.tau)
    c, s = math.cos(turn), math.sin(turn)
    verts, colours, flat = [(cx, cy, z + rise * 0.3 + rng.uniform(-0.3, 0.3))], [0.9], [(0.5, 0.5)]
    for share, down, l in ((0.62, 0.0, 0.92), (0.93, 0.5, 1.0), (1.0, rise * 1.5, 0.66), (1.02, thick, 0.25)):
        for x, y in outline:
            dx, dy = (x - cx) * share, (y - cy) * share
            verts.append((cx + dx, cy + dy, z - down + (dx * tilt[0] + dy * tilt[1]) + (rng.uniform(-0.35, 0.35) if share < 1 else 0)))
            colours.append(l * rng.uniform(0.95, 1.03))
            a, b = dx / reach * 0.45, dy / reach * 0.45
            flat.append((0.5 + a * c - b * s, 0.5 + a * s + b * c))
    faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    faces += [(1 + k * n + i, 1 + (k + 1) * n + i, 1 + (k + 1) * n + (i + 1) % n, 1 + k * n + (i + 1) % n) for k in range(3) for i in range(n)]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1])) < 0:
        faces = [f[::-1] for f in faces]
    own = rng.uniform(0.76, 1.0)
    growth.put(p, verts, faces, STONE, [[(u + w * flat[i][0], v + h * flat[i][1]) for i in f] for f in faces], colours, None, tuple(t * own for t in tint))


# The abbey

COURSE = 38.0


def _courses(p, rng, y0, y1, top, thick, holes=(), x=0.0, base=-16.0, moss=0.3, tops=None):
    """Courses of blocks along Y. top(y) is how high it still stands. holes are (middle, half width, height where the arch begins, width of its ring)."""
    def free(y, z, half):
        for middle, wide, spring, ring in holes:
            d = max(0.0, abs(y - middle) - half * 0.75)
            if (z < spring and d < wide) or (z >= spring and math.hypot(d, z - spring) < wide + ring):
                return False
        return True

    patch, z, row, laid = growth.noise(rng, 120), base, 0, []
    while z < 900:
        y, any_stone = y0 - (row % 2) * 32, False
        high = COURSE * rng.choice((0.9, 1.0, 1.0, 1.1))
        while y < y1:
            long = rng.uniform(44, 92)
            a, b = max(y, y0), min(y + long, y1)
            middle, half = (a + b) / 2, (b - a) / 2
            y += long
            # Broken off in steps, as whole stones come down
            if half < 8 or z + high * 0.55 > top(middle) or not free(middle, z + high / 2, half):
                continue
            any_stone = True
            crown = z + high * 1.55 > top(middle)
            loose = rng.uniform(-3, 3) if crown else rng.uniform(-0.5, 0.5)
            out = rng.choice((0, 0, 0, 0, 4, -4)) + rng.uniform(-1.6, 1.6)
            low = growth.smooth((z - base) / 150)
            grown = moss + 0.42 * patch((0, middle, z)) + 0.3 * (1 - low) + (0.25 if crown else 0)
            shade = 0.56 + 0.44 * low
            block(p, (thick * rng.uniform(0.95, 1.04), 2 * half - 1.6, high - 1.4), (x + out, middle, z + high / 2), (loose, rng.uniform(-1, 1), rng.uniform(-1.4, 1.4)), rng, grown, tuple(c * shade for c in WARM), 3 if crown else 1)
            laid.append((middle, half, z + high))
        if not any_stone and z > 80:
            break
        z += high
        row += 1
    for middle, half, z in laid:
        # What lies open to the sky grows over
        if not any(abs(m - middle) < (h + half) * 0.6 and z < t < z + 60 for m, h, t in laid) and free(middle, z + 20, half):
            if tops is not None:
                tops.append((x, middle, z, half))
            if rng.random() < 0.72:
                moss_pad(p, (x - thick * 0.16, middle + rng.uniform(-6, 6), z - 2), thick * rng.uniform(0.3, 0.44), half * rng.uniform(0.7, 1.05), rng.uniform(5, 9), rng)


def _ring(p, rng, middle, half, spring, thick, count, deep, x=0.0, lost=(), moss=0.3, proud=1.06):
    """Wedge stones over an opening."""
    for i in range(count):
        if i in lost:
            continue
        a0, a1 = math.pi * i / count, math.pi * (i + 1) / count
        a, gap = (a0 + a1) / 2, 0.9
        far = deep * rng.uniform(0.95, 1.1)
        size = (thick * proud * rng.uniform(0.98, 1.03), 2, far)

        def bend(q, a=a, far=far):
            # From a plain box into a wedge: q[1] from -1 to 1 across it, q[2] out from the opening
            r = half + far / 2 + q[2]
            turn = a - q[1] * ((a1 - a0) / 2 - gap / r)
            return (x + q[0], middle + math.cos(turn) * r, spring + math.sin(turn) * r)

        wide = math.pi * (half + far / 2) / count
        block(p, (size[0], wide, far), (0, 0, 0), (0, 0, 0), rng, moss * rng.uniform(0.4, 1.5), WARM, 1, place=lambda q: bend((q[0], q[1] / wide * 2, q[2])))


def _pillar(p, rng, middle, width, height, thick, x=0.0, cap=True, moss=0.3):
    """A square pillar on a foot, of large stones, with a moulding where the arch begins."""
    z, row = -16.0, 0
    while z < height:
        high = 46 if row == 0 else COURSE * rng.uniform(1.0, 1.22)
        grow = 1.24 if row == 0 else 1.0
        low = 0.58 + 0.42 * growth.smooth(z / 150)
        cut = rng.uniform(0.36, 0.64) if width > 70 and row % 2 else 1.0
        left = -width * grow / 2
        for share in ((cut, 1 - cut) if cut < 1 else (1.0,)):
            long = width * grow * share
            block(p, (thick * grow, long - 1.6, high - 1.4), (x + rng.uniform(-1.5, 1.5), middle + left + long / 2, z + high / 2), (rng.uniform(-0.5, 0.5), 0, rng.uniform(-1, 1)), rng, moss + 0.35 * (1 - low) * 2 + rng.uniform(-0.2, 0.2),
                  tuple(c * low for c in WARM), 1)
            left += long
        z += high
        row += 1
    if cap:
        for grow, high in ((1.1, 11), (1.24, 15)):
            block(p, (thick * grow, width * grow, high), (x, middle, z + high / 2), (0, 0, rng.uniform(-0.6, 0.6)), rng, moss, WARM, 2, round_=2.4)
            z += high
    return z


def fallen_stones(p, rng, x, y, count, spread, size=1.0, moss=0.5):
    """What came down, half sunk."""
    for k in range(count):
        s = [size * rng.uniform(a, b) for a, b in ((32, 52), (42, 76), (26, 38))]
        a, r = rng.uniform(0, math.tau), spread * math.sqrt(rng.random())
        flat = rng.random() < 0.6
        at = (x + math.cos(a) * r, y + math.sin(a) * r, s[2] * rng.uniform(0.0, 0.3))
        rot = (rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(0, 360)) if flat else (rng.uniform(-34, 34), rng.uniform(-34, 34), rng.uniform(0, 360))
        block(p, s, at, rot, rng, moss + rng.uniform(-0.3, 0.3), tuple(0.84 * c for c in WARM), 3)
        if flat and rng.random() < 0.5:
            moss_pad(p, (at[0], at[1], at[2] + s[2] / 2 - 1.5), s[0] * 0.4, s[1] * 0.36, 5, rng, rot[2])


@functools.lru_cache(maxsize=None)
def great_arch(seed=1):
    """The gate of the abbey along Y, seen from -X: a great opening 330 wide around Y = 0, and a low one to its right. About 1150 wide and 560 high.
    Returns the part and the open tops of its stones (x, y, z, half)."""
    p, rng, tops = Part(f"GreatArchOld{seed}"), random.Random(seed * 31 + 7), []
    ragged = growth.noise(rng, 90)

    def top(y):
        if y < -235:
            high = 440 - 1.15 * (-235 - y)
        elif y < 255:
            high = 560 - 0.0042 * (y + 5) ** 2
        else:
            high = 372 - 0.72 * max(0.0, y - 300)
        # Whole stones are missing, not slopes
        return max(58.0, math.floor((high + 30 * ragged((0, y, 0))) / COURSE) * COURSE + 8)

    _courses(p, rng, -590, 590, top, 84, ((0, 166, 236, 50), (392, 78, 128, 38)), tops=tops)
    _ring(p, rng, 0, 166, 236, 92, 15, 48, lost=())
    _ring(p, rng, 392, 78, 128, 88, 9, 36)
    for side in (-1, 1):
        _pillar(p, rng, side * 214, 92, 210, 124)
    # A buttress that still stands, higher than the wall beside it
    z = _pillar(p, rng, -292, 84, 430, 132, 4, True)
    tops.append((4, -292, z, 42))
    moss_pad(p, (-16, -292, z - 2), 52, 44, 8, rng)
    _pillar(p, rng, 496, 62, 104, 108)
    for x, y, n in ((-122, -430, 5), (-118, 590, 6), (90, -560, 4), (112, 520, 5), (-96, 290, 2)):
        fallen_stones(p, rng, x, y, n, 66)
    return p, tuple(tops)


@functools.lru_cache(maxsize=None)
def ruin_wall(seed, length=460, height=230):
    """A stretch of the same wall that comes down in steps to one end."""
    p, rng, tops = Part(f"RuinWallOld{seed}"), random.Random(seed * 17 + 3), []
    ragged, way = growth.noise(rng, 110), 1 if seed % 2 else -1
    top = lambda y: max(36.0, math.floor((height * (0.66 - 0.66 * way * y / length) + 34 * ragged((0, y, 0))) / COURSE) * COURSE + 6)
    _courses(p, rng, -length / 2, length / 2, top, 72, moss=0.4, tops=tops)
    fallen_stones(p, rng, -84, way * length * 0.4, 5, 54)
    fallen_stones(p, rng, 76, way * length * 0.2, 3, 44)
    return p, tuple(tops)


@functools.lru_cache(maxsize=None)
def broken_pillar(seed, height=250):
    p, rng = Part(f"BrokenPillarOld{seed}"), random.Random(seed * 13 + 5)
    z = _pillar(p, rng, 0, 92, height, 92, cap=False, moss=0.4)
    block(p, (70, 60, 34), (6, -12, z + 12), (9, -7, 20), rng, 0.5, WARM, 4)
    moss_pad(p, (-10, 12, z - 2), 30, 34, 7, rng)
    fallen_stones(p, rng, -84, 70, 4, 46)
    return p, ((0, 0, z, 46),)


@functools.lru_cache(maxsize=None)
def boulders(seed, size=60):
    """A large stone with its children, the largest overgrown."""
    p, rng = Part(f"BoulderOld{seed}"), random.Random(seed * 19 + 11)
    rock(p, (0, 0, size * 0.26), (size, size * 1.15, size * 0.78), rng, 0.7, sides=20, rings=12)
    for k in range(4):
        a, s = rng.uniform(1.6, 5.2), size * rng.uniform(0.2, 0.48)
        rock(p, (math.cos(a) * size * 1.1, math.sin(a) * size * 1.25, s * 0.2), (s, s * 1.2, s * 0.8), rng, rng.choice((0.2, 0.5)), sides=11, rings=7)
    return p


# Wood

def bark(p, points, radii, rng, sides=10, ridges=0.14, steps=3, shade=None, tint=(1, 1, 1), flare=None, knots=(), cap=False):
    return growth.bole(p, growth.path(points, steps), radii, sides, ridges, rng, BARK, tint, shade, flare, knots, cap=cap)


def crawl(rng, start, angle, length, parts, wander, high, low=-6.0):
    """Points of a root over the ground: it comes up, dips and dives."""
    x, y, a, out = start[0], start[1], angle, []
    phase = rng.uniform(0, math.tau)
    for k in range(parts + 1):
        t = k / parts
        rise = math.sin(math.pi * min(1, t * 1.02)) ** 0.5
        out.append((x, y, low + (high * (0.72 + 0.34 * math.sin(k * 1.7 + phase)) - low) * rise))
        a += rng.uniform(-wander, wander) - 0.25 * (a - angle)
        x, y = x + math.cos(a) * length / parts, y + math.sin(a) * length / parts
    return out


def rings_of(radius, count, taper=0.35):
    return [radius * (taper + (1 - taper) * math.sin(math.pi * (0.16 + 0.84 * (k + 0.5) / count)) ** 0.8) for k in range(count)]


@functools.lru_cache(maxsize=None)
def root_mat(seed, length=380, width=150, strands=13, high=26):
    """Roots as thick as an arm that have grown over and under each other, along Y. High in its middle."""
    p, rng = Part(f"RootsOld{seed}"), random.Random(seed + 2440)
    shade = lambda q: 0.34 + 0.66 * growth.smooth((q[2] + 4) / (high + 12))
    for i in range(strands):
        side = (i + 0.5) / strands * 2 - 1
        x = side * width / 2 + rng.uniform(-14, 14)
        long = length * (1 - 0.34 * abs(side)) * rng.uniform(0.72, 1.06)
        thick = rng.uniform(5.5, 11.5) * (1.2 - 0.45 * abs(side))
        level = high * (1 - 0.75 * side * side) * rng.uniform(0.35, 1.05) + thick * 0.3
        points = crawl(rng, (x, -long / 2 + rng.uniform(-20, 20)), math.pi / 2 - side * 0.16 + rng.uniform(-0.16, 0.16), long, 9, 0.34, level)
        bark(p, points, rings_of(thick, 8), rng, 9, 0.16, 3, shade, tuple(c * rng.uniform(0.8, 1.05) for c in (1.0, 0.94, 0.92)))
        for k in rng.sample(range(2, 8), 2):
            a = rng.choice((-1, 1)) * rng.uniform(0.3, 1.0) + math.pi / 2
            twig = crawl(rng, points[k][:2], a, rng.uniform(70, 130), 6, 0.4, points[k][2] * 0.5 + 3)
            twig[0] = points[k]
            bark(p, twig, [thick * 0.5, thick * 0.42, thick * 0.3, thick * 0.2, 0.6], rng, 6, 0.12, 2, shade)
    return p


@functools.lru_cache(maxsize=None)
def root_claw(seed, size=130):
    """A knot of old roots from which the earth has washed away: loops that leave the ground and go back."""
    p, rng = Part(f"RootsClaw{seed}"), random.Random(seed + 2510)
    shade = lambda q: 0.32 + 0.68 * growth.smooth((q[2] + 4) / (size * 0.5))
    for i in range(9):
        a = math.tau * i / 9 + rng.uniform(-0.25, 0.25)
        far, high = size * rng.uniform(0.55, 1.15), size * rng.uniform(0.28, 0.66)
        s, c, side = math.sin(a), math.cos(a), rng.uniform(-0.5, 0.5)
        points = [(rng.uniform(-9, 9), rng.uniform(-9, 9), high * 0.5)]
        for t, z in ((0.22, 1.0), (0.48, 0.92), (0.72, 0.42), (0.9, 0.05), (1.15, -0.2)):
            points.append(((c - s * side * t * t) * far * t + rng.uniform(-6, 6), (s + c * side * t * t) * far * t + rng.uniform(-6, 6), high * z + rng.uniform(-3, 3)))
        thick = size * rng.uniform(0.045, 0.085)
        bark(p, points, [thick * 1.25, thick, thick * 0.85, thick * 0.66, thick * 0.4, thick * 0.2], rng, 9, 0.18, 3, shade)
    bark(p, [(0, 0, -12), (4, -3, size * 0.2), (-3, 5, size * 0.44), (6, 2, size * 0.62)], [size * 0.2, size * 0.17, size * 0.12, size * 0.05], rng, 12, 0.2, 3, shade)
    return p


def splinters(p, ring, way, radius, rng, long=1.0, tint=(1, 1, 1)):
    """A trunk that broke: fibres of pale wood that stand around its rotten heart."""
    n, way = len(ring), shapes._normal(way)
    middle = tuple(sum(q[k] for q in ring) / n for k in range(3))
    tall = [radius * long * rng.choice((0.1, 0.25, 0.5, 0.9, 1.3)) * rng.uniform(0.7, 1.2) for _ in range(n)]
    step = lambda q, t, h: tuple(growth.mix(c, m, t) + w * h for c, m, w in zip(q, middle, way))
    rows = [(list(ring), 0.9), ([step(q, 0.04, h) for q, h in zip(ring, tall)], 1.0), ([step(q, 0.26, h * 0.7) for q, h in zip(ring, tall)], 0.85), ([step(q, 0.45, -radius * 0.5 * rng.uniform(0.7, 1.2)) for q in ring], 0.25), ([step(q, 0.97, -radius * 0.8) for q in ring], 0.1)]
    verts, colours = [q for row, _ in rows for q in row], [l for row, l in rows for _ in row]
    for k in range(4):
        faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
        uvs = [[(0.02 + 0.7 * i / n, 0.1), (0.02 + 0.7 * (i + 1) / n, 0.1), (0.02 + 0.7 * (i + 1) / n, 0.1 + radius * 0.006), (0.02 + 0.7 * i / n, 0.1 + radius * 0.006)] for i in range(n)]
        growth.put(p, verts, faces, BARK if k == 0 else TIMBER, uvs, colours, 50, tint)


@functools.lru_cache(maxsize=None)
def log(seed, length=330, thick=32):
    """A fallen trunk along Y, broken at both ends, moss on its back, mushrooms at its side."""
    p, rng = Part(f"LogOld{seed}"), random.Random(seed + 2420)
    points = [(rng.uniform(-8, 8), length * (k / 5 - 0.5), thick * 0.82 + rng.uniform(-3, 3)) for k in range(6)]
    shade = lambda q: 0.3 + 0.7 * growth.smooth(q[2] / (thick * 1.3))
    knots = [(rng.uniform(0.1, 0.9), rng.uniform(0, math.tau), thick * 0.36) for _ in range(4)]
    rings = bark(p, points, [thick, thick * 0.97, thick * 0.92, thick * 0.86, thick * 0.8], rng, 22, 0.13, 4, shade, knots=knots)
    splinters(p, rings[-1], (0, 1, 0), thick * 0.8, rng, 1.1)
    splinters(p, rings[0][::-1], (0, -1, 0), thick, rng, 0.8)
    for k in range(5):
        y = length * (-0.38 + 0.19 * k + rng.uniform(-0.05, 0.05))
        moss_pad(p, (rng.uniform(-9, 3), y, thick * 1.66), thick * rng.uniform(0.5, 0.74), rng.uniform(22, 44), thick * 0.24, rng)
    for side, y in ((-1, 0.16), (1, -0.2)):
        bark(p, [(side * thick * 0.5, length * y, thick), (side * thick * 1.5, length * (y + 0.05), thick * 1.6), (side * thick * 2.1, length * (y + 0.14), thick * 1.5)], [thick * 0.3, thick * 0.2, thick * 0.07], rng, 8, 0.14, 3, shade)
    for i in range(5):
        small_cap(p, (-thick * rng.uniform(0.9, 1.1), length * (-0.3 + 0.045 * i), rng.uniform(4, 34)), rng.uniform(7, 13), rng, 0.7)
    return p


@functools.lru_cache(maxsize=None)
def stump(seed, thick=40):
    p, rng = Part(f"StumpOld{seed}"), random.Random(seed + 2460)
    feet = [math.tau * (i + rng.uniform(-0.3, 0.3)) / 6 for i in range(6)]
    shade = lambda q: 0.34 + 0.66 * growth.smooth(q[2] / 60)
    rings = bark(p, [(0, 0, -14), (2, 1, 20), (-2, 3, 46), (3, 0, 74)], [thick * 1.05, thick, thick * 0.92, thick * 0.88], rng, 24, 0.14, 4, shade, flare=(52, 0.8, feet))
    splinters(p, rings[-1], (0, 0, 1), thick * 0.9, rng, 1.0)
    for i, a in enumerate(feet):
        bark(p, [(math.cos(a) * thick * 0.7, math.sin(a) * thick * 0.7, 20), (math.cos(a) * thick * 1.7, math.sin(a) * thick * 1.7, 8), (math.cos(a + 0.2) * thick * 2.8, math.sin(a + 0.2) * thick * 2.8, 2), (math.cos(a + 0.3) * thick * 3.6, math.sin(a + 0.3) * thick * 3.6, -8)],
             [thick * 0.36, thick * 0.26, thick * 0.16, thick * 0.06], rng, 9, 0.16, 3, shade)
    moss_pad(p, (-thick * 0.5, thick * 0.4, 66), 22, 20, 7, rng)
    return p


def mass(p, at, radius, rng, light=1.0, squash=0.74, cards=24, size=1.05, tint=(1, 1, 1)):
    """A cushion of a crown out of sprays. Dark below and inside, bright above and in front."""
    x, y, z = at
    verts, faces = shapes.ball(radius * 0.62, radius * 0.66, radius * 0.62 * squash, 9, 6)
    lump = growth.noise(rng, radius * 0.7)
    growth.put(p, [(x + a * (1 + 0.2 * lump((a, b, c))), y + b * (1 + 0.2 * lump((a, b, c))), z + c) for a, b, c in verts], faces, BARK, None, [0.10 + 0.1 * growth.clamp(c / radius) for a, b, c in verts], None, (0.9, 0.45, 0.4))
    for i in range(cards):
        # Spread over the half of the ball that the camera and the sky see
        t = (i + 0.5) / cards
        up = 1.0 - 1.62 * t
        flat, a = math.sqrt(max(0.0, 1 - up * up)), i * growth.GOLDEN + rng.uniform(-0.3, 0.3)
        way = (-abs(math.cos(a)) * flat if rng.random() > 0.18 else abs(math.cos(a)) * flat, math.sin(a) * flat, up)
        spot = (x + way[0] * radius * 0.5, y + way[1] * radius * 0.62, z + way[2] * radius * 0.56 * squash)
        bright = light * (0.12 + 0.88 * growth.smooth(0.42 + 0.58 * up + 0.16 * -way[0])) * rng.uniform(0.8, 1.06)
        roll = math.degrees(math.atan2(way[1], up + 0.25)) * 0.95 + rng.uniform(-48, 48)
        cell = rng.randrange(4)
        card(p, CROWN, spot, radius * size * rng.uniform(0.82, 1.14), roll, 12 + 46 * max(0.0, up) + rng.uniform(-10, 10), rng.uniform(-26, 26), 0.42 * bright, bright, cell, 2, root=0.24, flip=rng.random() < 0.5, tint=tint)


def card(p, material, at, size, roll, lean, yaw, low, high, cell, columns, sag=0.16, aspect=1.0, rows=2, root=0.02, flip=False, hang=False, wide=1.0, tint=(1, 1, 1)):
    """One picture of a sheet, bent. It grows from its lower edge, or hangs from its upper one."""
    verts, colours, uvs, faces = [], [], [], []
    left, low_v, e = cell % columns / columns, 1 - (cell // columns + 1) / columns, 1 / columns
    for j in range(rows + 1):
        t = j / rows
        z = size * aspect * ((t - root) if not hang else -t)
        back = -sag * size * t * t
        for i, y in enumerate((-0.5, 0.5)):
            q = shapes.rotate(shapes.rotate((back, y * size * wide, z), (-roll, 0, 0)), (0, lean, yaw))
            verts.append(tuple(a + b for a, b in zip(q, at)))
            colours.append(growth.mix(low, high, t) if not hang else growth.mix(high, low, t))
            u = (1 - i if flip else i) * 0.992 + 0.004
            uvs.append((left + e * u, low_v + e * ((t if not hang else 1 - t) * 0.992 + 0.004)))
    for j in range(rows):
        faces.append((2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) if not hang else (2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2))
    growth.put(p, verts, faces, material, [[uvs[i] for i in f] for f in faces], colours, None, tint)


@functools.lru_cache(maxsize=None)
def old_tree(seed, height=720, thick=54, masses=24, detail=1.0, tint=(1, 1, 1)):
    """A tree that was old when the abbey was built: a trunk that runs out into its roots, arms like trees, and a crown of full cushions."""
    p, rng = Part(f"RedTreeOld{seed}"), random.Random(seed + 2100)
    h, sides = height, round(34 * detail)
    lean = rng.uniform(-0.05, 0.08)
    trunk = [(0, 0, -24), (3, -4, h * 0.1), (-6, 5 + lean * 90, h * 0.22), (4, -5 + lean * 190, h * 0.33), (0, lean * 300, h * 0.44)]
    feet = [math.tau * (i + rng.uniform(-0.26, 0.26)) / 8 for i in range(8)]
    knots = [(rng.uniform(0.25, 0.8), rng.uniform(0, math.tau), thick * rng.uniform(0.24, 0.38)) for _ in range(5)]
    shade = lambda q: (0.42 + 0.58 * growth.smooth(q[2] / 120)) * (1 - 0.5 * growth.smooth((q[2] - h * 0.3) / (h * 0.4)))
    bark(p, trunk, [thick * 1.08, thick * 0.96, thick * 0.86, thick * 0.82, thick * 0.74], rng, sides, 0.15, 6 if detail > 0.7 else 3, shade, flare=(h * 0.22, 0.95, feet), knots=knots)
    for i, a in enumerate(feet):
        far = thick * rng.uniform(2.6, 5.0)
        points = [(math.cos(a) * thick * 0.75, math.sin(a) * thick * 0.75, thick * 0.66)]
        for t in (0.25, 0.5, 0.75, 1.0):
            a += rng.uniform(-0.22, 0.22)
            points.append((math.cos(a) * (thick + far * t), math.sin(a) * (thick + far * t), thick * (0.34 - 0.5 * t) + rng.uniform(0, 5)))
        bark(p, points, [thick * 0.46, thick * 0.32, thick * 0.23, thick * 0.15, thick * 0.05], rng, round(13 * detail), 0.17, 3, shade)
    tips, dim = [], (0.62, 0.58, 0.58)
    arms = 7
    for i in range(arms):
        a = math.tau * (i + rng.uniform(-0.25, 0.25)) / arms
        at, r = trunk[3 + i % 2], thick * rng.uniform(0.36, 0.5)
        far, up = h * rng.uniform(0.34, 0.47), h * rng.uniform(0.16, 0.34)
        sway = rng.uniform(-0.5, 0.5)
        points = [tuple(c * 0.94 for c in at)]
        for t in (0.3, 0.6, 1.0):
            b = a + sway * t
            points.append((at[0] + math.cos(b) * far * t, at[1] + math.sin(b) * far * t, at[2] + up * (t ** 0.8) + h * 0.05 * math.sin(t * 5 + i)))
        bark(p, points, [r, r * 0.74, r * 0.5, r * 0.26], rng, round(12 * detail), 0.16, 4, None, dim)
        tips.append(points[-1])
        for k, out in ((2, 0.9), (2, -0.8), (1, rng.choice((-1, 1)))):
            b = a + sway * 0.5 + out
            q = points[k]
            end = (q[0] + math.cos(b) * h * 0.17, q[1] + math.sin(b) * h * 0.17, q[2] + h * rng.uniform(0.03, 0.13))
            bark(p, [q, tuple((c + d) / 2 + rng.uniform(-9, 9) for c, d in zip(q, end)), end], [r * 0.42, r * 0.28, r * 0.12], rng, round(8 * detail), 0.12, 3, None, dim)
            tips.append(end)
    top = trunk[-1]
    bark(p, [top, (top[0] - 8, top[1] + 10, h * 0.6), (top[0] + 6, top[1] - 6, h * 0.76)], [thick * 0.5, thick * 0.3, thick * 0.1], rng, round(12 * detail), 0.14, 4, None, dim)
    tips += [(top[0], top[1], h * 0.84), (top[0] - 30, top[1] + 90, h * 0.74), (top[0] - 20, top[1] - 90, h * 0.76)]
    # Cushions sit on the ends of the arms, the farthest from the camera first
    spots, rooms = [], sorted(tips, key=lambda q: -q[2])
    for q in rooms:
        if q[2] < h * 0.5:
            q = (q[0], q[1], h * 0.5)
        if len(spots) < masses and all(math.dist(q, o) > h * 0.085 for o in spots):
            spots.append(q)
    for q in spots:
        light = 0.6 + 0.4 * growth.smooth((q[2] - h * 0.46) / (h * 0.36))
        mass(p, (q[0], q[1], q[2] + h * 0.02), h * rng.uniform(0.125, 0.165), rng, light, 0.74, round(30 * detail), 1.12, tint)
    return p


@functools.lru_cache(maxsize=None)
def bush(seed, size=70, light=0.95):
    """A low cushion of red leaves that grows out of the ground."""
    p, rng = Part(f"BushOld{seed}"), random.Random(seed + 2200)
    for i in range(3):
        mass(p, (rng.uniform(-10, 14), (i - 1) * size * 0.72, size * (0.24 if i != 1 else 0.36)), size * rng.uniform(0.5, 0.66), rng, light, 0.8, 11, 1.1, WINE)
    return p


def worked(p, size, at, rot, rng, tint=(1, 1, 1), steps=5):
    """A hewn beam along its longest side, out of old_timber."""
    growth.plank(p, size, at, rot, rng, tint, TIMBER, 1.3, steps, split_end=0.16, shade=None, shift=(rng.choice((0.02, 0.27, 0.52)), rng.random()))


@functools.lru_cache(maxsize=None)
def fence(seed, length=360, posts=4, lost=()):
    """Thick posts and split rails along Y, that somebody kept in order once. lost are rails that have come down."""
    p, rng = Part(f"FenceOld{seed}"), random.Random(seed * 11 + 2)
    wood, apart = (1.0, 0.86, 0.74), length / (posts - 1)
    lean = [(rng.uniform(-6, 6), rng.uniform(-5, 7)) for _ in range(posts)]
    for i in range(posts):
        y, high = -length / 2 + i * apart, 122 + rng.uniform(-12, 12)
        worked(p, (19, 19, high), (0, y, high / 2 - 16), (*lean[i], rng.uniform(-9, 9)), rng, wood)
        moss_pad(p, (rng.uniform(-2, 2), y, high - 17), 10, 10, 4, rng)
        for k in range(3):
            a = rng.uniform(0, math.tau)
            rock(p, (math.cos(a) * 20, y + math.sin(a) * 20, 1), (rng.uniform(6, 11),) * 3, rng, 0.3, sides=8, rings=5)
    for i in range(posts - 1):
        y = -length / 2 + (i + 0.5) * apart
        for k, z in enumerate((42, 84)):
            if (i, k) in lost:
                worked(p, (8, apart * 0.9, 15), (-34, y + 18, 15), (9, 0, rng.uniform(-22, 22)), rng, tuple(0.8 * c for c in wood))
                continue
            worked(p, (8, apart + 24, 15), (-11, y, z + rng.uniform(-4, 4)), (rng.uniform(-3, 3), rng.uniform(-6, 6), rng.uniform(-1.5, 1.5)), rng, wood)
    return p


# Mushrooms. Their colour is also their light, and corners dim it.

def _cap_uv(a, v):
    """Around the cap from 0 to 1, and from its crown to its rim."""
    return a, 1 - v * 0.498


def cap(p, at, radius, rise, rng, tilt=(0, 0, 0), sides=44, rows=13, light=1.0, bitten=False):
    """No bell: it has sunk on one side, its ribs stand out, and its rim curls and is torn."""
    turn, lumps = rng.uniform(0, math.tau), growth.noise(rng, radius * 0.75)
    hole = rng.uniform(2.4, 3.9) if bitten else None
    around = round(11)
    wave = [0.035 * math.sin(3 * math.tau * s / sides + turn) + 0.03 * math.sin(5 * math.tau * s / sides + 2 * turn) + rng.uniform(-0.012, 0.012) for s in range(sides)]
    place = lambda q: tuple(a + b for a, b in zip(shapes.rotate(q, tilt), at))

    def point(s, v, under=0.0):
        a = math.tau * s / sides
        # Flat on its crown, steep at its shoulder, and a rim that turns in
        r = math.sin(min(1.0, v * 1.06) * math.pi / 2) * (1 - 0.05 * growth.smooth((v - 0.9) / 0.1))
        z = math.cos(min(1.0, v) * math.pi / 2) ** 0.94 - 0.1 * growth.smooth((v - 0.82) / 0.18)
        c, d = math.cos(a), math.sin(a)
        rib = 0.022 * (abs(math.cos(a * around / 2)) ** 6) * growth.smooth((v - 0.15) * 3)
        lump = 0.07 * lumps((c * r * radius, d * r * radius, 0)) * growth.smooth(v * 2)
        r *= 1 + wave[s % sides] * v * v + rib + lump * 0.6
        z += (wave[s % sides] * 0.9 * v * v + rib + lump)
        if hole is not None:
            gap = 1 - growth.smooth(abs(math.remainder(a - hole, math.tau)) / 0.3)
            r *= 1 - 0.34 * gap * growth.smooth((v - 0.55) / 0.3)
        return place((c * r * radius, d * r * radius, z * rise - under))

    verts, colours, uvs, faces = [], [], [], []
    for row in range(rows + 1):
        v = (row / rows) ** 0.85
        for s in range(sides + 1):
            verts.append(point(s, max(v, 0.012)))
            uvs.append(_cap_uv(s / sides, v))
            # The side that looks down the screen and to the left is in the light of the painter
            a = math.tau * s / sides
            colours.append(light * (0.86 + 0.14 * math.cos(a - 2.6)) * (0.9 + 0.1 * v))
    for row in range(rows):
        for s in range(sides):
            i = row * (sides + 1) + s
            faces.append((i, i + sides + 1, i + sides + 2, i + 1))
    growth.put(p, verts, faces, SKIN, [[uvs[i] for i in f] for f in faces], colours)

    # Gills: a dark roof, and blades that hang from it
    roof, flat, low = [], [], []
    inner = 0.17
    for k, (share, z) in enumerate(((1.0, 0.0), (0.62, 0.16), (inner, 0.2))):
        for s in range(sides + 1):
            rim = point(s, 0.995)
            a = math.tau * s / sides
            mid = place((math.cos(a) * radius * share, math.sin(a) * radius * share, z * rise))
            roof.append(rim if share == 1.0 else mid)
            flat.append((0.49 * share, 0.5 * (s / sides) % 0.5 if s < sides else 0.5))
            low.append(light * (0.5 if share == 1.0 else 0.3))
    faces = [(k * (sides + 1) + s, k * (sides + 1) + s + 1, (k + 1) * (sides + 1) + s + 1, (k + 1) * (sides + 1) + s) for k in range(2) for s in range(sides)]
    faces = [f[::-1] for f in faces]
    growth.put(p, roof, faces, SKIN, [[flat[i] for i in f] for f in faces], low)
    if radius > 40:
        for s in range(sides):
            rim = point(s, 0.985)
            a = math.tau * s / sides
            c, d = math.cos(a), math.sin(a)
            blade = [rim, place((c * radius * 0.62, d * radius * 0.62, -0.07 * rise)), place((c * radius * inner, d * radius * inner, 0.02 * rise)), place((c * radius * inner, d * radius * inner, 0.2 * rise)), place((c * radius * 0.62, d * radius * 0.62, 0.16 * rise))]
            uv = [(0.48, 0.03), (0.3, 0.02), (0.1, 0.02), (0.1, 0.05), (0.3, 0.05)]
            for way in (1, -1):
                growth.put(p, blade[::way], [(0, 1, 2, 3, 4)], SKIN, [uv[::way]], [light * l for l in (1.0, 0.95, 0.7, 0.4, 0.5)[::way]])


def stem(p, points, radii, rng, sides=18, light=1.0, steps=4):
    line = growth.path(points, steps)
    n, verts, uvs, colours, faces = len(line), [], [], [], []
    bend = growth.frames(line)
    turn = rng.uniform(0, math.tau)
    for i, (q, (_, side, up)) in enumerate(zip(line, bend)):
        t = i / (n - 1)
        r = growth.along(radii, t)
        for s in range(sides + 1):
            a = math.tau * s / sides
            k = r * (1 + 0.07 * math.sin(5 * a + turn + 2 * t) + 0.05 * math.sin(9 * a + 2 * turn) * (1 - t))
            verts.append(tuple(c + (x * math.cos(a) + y * math.sin(a)) * k for c, x, y in zip(q, side, up)))
            uvs.append((0.51 + 0.48 * s / sides, 0.01 + 0.48 * t))
            colours.append(light * (0.5 + 0.5 * t))
    for i in range(n - 1):
        for s in range(sides):
            k = i * (sides + 1) + s
            faces.append((k, k + 1, k + sides + 2, k + sides + 1))
    growth.put(p, verts, faces, SKIN, [[uvs[i] for i in f] for f in faces], colours)


def small_cap(p, at, radius, rng, light=1.0, tall=None, lean=None):
    """A young one: a stem and a round head."""
    tall = radius * rng.uniform(0.9, 1.9) if tall is None else tall
    a, off = rng.uniform(0, math.tau), rng.uniform(0.0, 0.35) * tall if lean is None else lean
    top = (at[0] + math.cos(a) * off, at[1] + math.sin(a) * off, at[2] + tall)
    stem(p, [at, tuple((c + d) / 2 + (0, 0, tall * 0.08)[k] for k, (c, d) in enumerate(zip(at, top))), top], [radius * 0.42, radius * 0.26, radius * 0.24], rng, 8, light, 2)
    cap(p, top, radius, radius * rng.uniform(0.66, 1.0), rng, (rng.uniform(-14, 14), rng.uniform(-20, 6), rng.uniform(0, 360)), 16, 7, light)


@functools.lru_cache(maxsize=None)
def great_mushroom(seed, height=250):
    """As high as a house door, with its young at its foot. Glows."""
    p, rng = Part(f"GreatMushroomOld{seed}"), random.Random(seed + 2300)
    lean, r = rng.uniform(-0.1, 0.1), height * (0.44 + 0.03 * (seed % 3))
    top = (rng.uniform(-8, 8), height * lean, height * 0.66)
    stem(p, [(0, 0, -12), (3, height * lean * 0.1, height * 0.1), (-2, height * lean * 0.45, height * 0.34), top], [r * 0.34, r * 0.25, r * 0.17, r * 0.16, r * 0.2], rng, 24)
    # A torn skirt below the cap
    ring, sides = [], 22
    for share, z in ((0.19, 0.0), (0.33, -0.05), (0.37, -0.13)):
        for s in range(sides + 1):
            a = math.tau * s / sides
            ring.append((top[0] + math.cos(a) * r * share, top[1] * 0.92 + math.sin(a) * r * share, height * (0.56 + z + (0.02 * math.sin(a * 5 + seed) + 0.022 * (s % 2)) * (share > 0.3))))
    faces = [(k * (sides + 1) + s, (k + 1) * (sides + 1) + s, (k + 1) * (sides + 1) + s + 1, k * (sides + 1) + s + 1) for k in range(2) for s in range(sides)]
    faces += [f[::-1] for f in faces]
    growth.put(p, ring, faces, SKIN, [[(0.52 + 0.46 * (i % (sides + 1)) / sides, 0.3 + 0.08 * (i // (sides + 1))) for i in f] for f in faces], [0.95] * len(ring))
    cap(p, top, r, r * 0.86, rng, (rng.uniform(-5, 5), -4, 0), 52, 15, bitten=seed % 2 == 0)
    for i in range(5):
        a = math.pi + rng.uniform(-1.5, 1.5)
        small_cap(p, (math.cos(a) * r * rng.uniform(0.34, 0.62), math.sin(a) * r * rng.uniform(0.34, 0.7), -3), r * rng.uniform(0.09, 0.2), rng, 0.9)
    return p


@functools.lru_cache(maxsize=None)
def mushrooms(seed, size=34):
    """A family of six to nine, the largest in the middle."""
    p, rng = Part(f"MushroomsOld{seed}"), random.Random(seed + 2350)
    for i in range(7 + seed % 3):
        a, far = i * growth.GOLDEN + rng.uniform(-0.3, 0.3), size * 0.62 * math.sqrt(i) * rng.uniform(0.85, 1.15)
        r = size * (1.0 - 0.085 * i) * rng.uniform(0.72, 1.1)
        small_cap(p, (math.cos(a) * far, math.sin(a) * far * 1.25, -3), r, rng, 1.0, r * (1.9 - 0.13 * i) * rng.uniform(0.8, 1.2))
    return p


# What is strewn. Few cards with much on them: every layer of leaves costs time on a 4K screen

#         cells, width, height to width, cards, how far apart, lean
CLUMPS = {
    "gold": ((0, 1), 78, 1.0, 4, 20, 14), "blue": ((2, 3), 74, 1.0, 4, 22, 20), "fern": ((4, 5), 80, 1.0, 4, 24, 26), "red": ((6, 7), 72, 1.0, 4, 24, 16),
    "stalk": ((8, 9), 96, 1.0, 3, 18, 8), "moss": ((10, 11), 70, 1.0, 4, 20, 34), "clover": ((15, 10), 64, 1.0, 4, 24, 42),
}


@functools.lru_cache(maxsize=None)
def clump(kind, seed):
    """One growth with a middle. Seen from the camera it has depth, because its cards stand behind each other."""
    cells, width, aspect, count, apart, lean = CLUMPS[kind]
    p, rng = Part(f"Plant{kind.title()}{seed}"), random.Random(seed * 7 + len(kind) * 131)
    for i in range(count):
        back = (count / 2 - i - 0.5) * apart * 0.55
        size = width * rng.uniform(0.82, 1.15) * (1 - 0.1 * i)
        card(p, PLANTS, (back, rng.uniform(-1, 1) * apart, -1), size, rng.uniform(-9, 9), lean + rng.uniform(-6, 8), rng.uniform(-30, 30), 0.34 + 0.1 * i, 0.8 + 0.2 * i / max(1, count - 1), cells[(i + seed) % 2], 4, 0.14, aspect, 2, 0.015, rng.random() < 0.5, tint=WINE if kind == "red" else (1, 1, 1))
    return p


@functools.lru_cache(maxsize=None)
def hanging(kind, seed=1):
    """Ivy, moss or roots that hang from an edge. Its upper edge is its middle."""
    p = Part(f"Plant{kind.title()}{seed}")
    rng = random.Random(seed * 5 + len(kind))
    cell, size = {"ivy": (12, 95), "beard": (13, 70), "rootlets": (14, 80)}[kind]
    for i in range(2):
        card(p, PLANTS, (-3 - 4 * i, (i - 0.5) * size * 0.3, 2), size * rng.uniform(0.85, 1.1), rng.uniform(-5, 5), 0, rng.uniform(-10, 10), 0.6 + 0.2 * i, 0.8 + 0.2 * i, cell, 4, -0.04, 1.0, 2, 0, rng.random() < 0.5, True)
    return p
