"""What everything that hands have built is made of: laid stones, blocks, timber, iron, canvas, moss and ivy on them. Plain Python, no bpy.

kit.py, kit_ruins.py, kit_siege.py, kit_altar.py and the other built_*.py put their models together from these pieces. Three sizes of form:
the silhouette comes from them, the parts from here (every stone, board and hoop is one), and here is also the wear: chips, splits, worn edges.

The sun of the land is low and comes from up the screen, on the left. What we look at therefore lies in the shade, and only tops, left sides and
edges are in the light. So every upper edge has a face of its own that is broad enough to be seen (RIM cm), and the corners of the faces carry
painted shade: light along upper edges, dark in joints and at the foot.

Surfaces, painted by Tools/Textures/built.py: built_stone, built_timber, built_iron, built_canvas and built_moss. All are opaque and stand still, so
whatever is made of nothing else is fit for Nanite. Ivy is made of leaves that lie on the wall, and is opaque as well.

Nothing here draws from the shared generator of `random`: the places of a stage depend on it.
"""

import functools
import math
import random

import growth
import kit
import rpg_mesh as shapes
from growth import clamp, mix, smooth

kit.TILE.update({"built_stone": 300, "built_timber": 300, "built_iron": 150, "built_canvas": 240, "built_moss": 300})
STONE, TIMBER, IRON, CANVAS, MOSS = "built_stone", "built_timber", "built_iron", "built_canvas", "built_moss"
RIM = 4.0
# The stone of the castle and of the abbey, and timber of different age
# The corners of a model can only darken its painting, and the game cuts what is above 1. So the paintings are lighter than they shall look, and
# every tint is made with shown().
GAIN = 0.6
shown = lambda r, g, b: (r * GAIN, g * GAIN, b * GAIN)
CASTLE, ABBEY = shown(0.93, 0.92, 0.93), shown(1.05, 0.98, 0.87)
OAK, GREY, DARK, PALE = shown(0.86, 0.77, 0.69), shown(1.0, 0.97, 0.94), shown(0.56, 0.48, 0.43), shown(1.15, 1.08, 0.98)
GREEN = (0.62, 0.68, 0.56)
sub, cross, unit = shapes._sub, shapes._cross, shapes._normal


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def times(a, b):
    return a[0] * b[0], a[1] * b[1], a[2] * b[2]


def scaled(c, k):
    return c[0] * k, c[1] * k, c[2] * k


def mid(points):
    n = len(points)
    return tuple(sum(p[k] for p in points) / n for k in range(3))


def turned(at=(0, 0, 0), rot=(0, 0, 0)):
    """Places a local point, which may be turned before."""
    a, b, c = (shapes.rotate(v, rot) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    return lambda q: (at[0] + a[0] * q[0] + b[0] * q[1] + c[0] * q[2], at[1] + a[1] * q[0] + b[1] * q[1] + c[1] * q[2], at[2] + a[2] * q[0] + b[2] * q[1] + c[2] * q[2])


# Laid stone

def along(start, yaw, thick, side):
    """The face of a wall from start: (u along it, v up, o out of it). side is -1 for the one on the right hand when one looks along it."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    nx, ny = -s * side, c * side
    return lambda u, v, o: (start[0] + c * u + nx * (thick / 2 + o), start[1] + s * u + ny * (thick / 2 + o), start[2] + v)


def around(at, radius, base=0.0):
    """The face of a tower: u runs around it, from angle 0. radius may be a function of v."""
    far = radius if callable(radius) else lambda v: radius
    return lambda u, v, o: (at[0] + math.cos(u / far(0)) * (far(v) + o), at[1] + math.sin(u / far(0)) * (far(v) + o), base + v)


def sense(place, u=0.0, v=0.0):
    """1 when u, v and outward are a right hand."""
    o = place(u, v, 0)
    return 1 if dot(cross(sub(place(u + 1, v, 0), o), sub(place(u, v + 1, 0), o)), sub(place(u, v, 1), o)) > 0 else -1


def laid(p, place, u0, u1, v0, v1, rng, tint=(1, 1, 1), out=0.0, way=1, joint=0.9, deep=9.0, material=STONE, rim=RIM, wear=1.0, light=(1, 1, 1, 1), heart=3.0):
    """One stone in the face of a wall: a front that is never quite flat, worn edges down into the joint, corners that broke off. About 12 triangles.
    light: how bright its lower left, lower right, upper right and upper left corners are, as weather and soot have left them."""
    wide, high = u1 - u0, v1 - v0
    b = min(rim, wide * 0.2, high * 0.2)
    lean, turn = rng.uniform(-1.5, 1.5) * wear, rng.uniform(-1.5, 1.5) * wear
    jit = lambda k=0.9: rng.uniform(-k, k)
    corners = [(u0 + joint, v0 + joint), (u1 - joint, v0 + joint), (u1 - joint, v1 - joint), (u0 + joint, v1 - joint)]
    signs = ((1, 1), (-1, 1), (-1, -1), (1, -1))
    own, warm = rng.choice((0.8, 0.95, 1.02, 1.1, 1.2)) * rng.uniform(0.92, 1.08), rng.uniform(-0.07, 0.08)
    tone = (tint[0] * own * (1 + warm), tint[1] * own, tint[2] * own * (1 - warm * 1.4))
    low, front, tops, groups = [], [], [], []
    broken = {rng.randrange(4) if rng.random() < 0.5 else rng.choice((2, 3))} if rng.random() < 0.42 * wear and min(wide, high) > 18 else set()
    for i, ((u, v), (su, sv)) in enumerate(zip(corners, signs)):
        low.append(place(u, v, out - deep))
        o = out + (lean if su > 0 else -lean) + (turn if sv > 0 else -turn)
        if i in broken:
            cu, cv = rng.uniform(0.14, 0.34) * wide, rng.uniform(0.2, 0.45) * high
            cu, cv = min(cu, 22), min(cv, 18)
            two = [(u + su * b + jit(), v + sv * (b + cv), o - 0.5), (u + su * (b + cu), v + sv * b + jit(), o - 0.5)]
            # Counter-clockwise, as the corners run
            group = two if i in (0, 2) else two[::-1]
        else:
            group = [(u + su * b + jit(), v + sv * b + jit(), o + jit(0.5))]
        groups.append(list(range(len(front), len(front) + len(group))))
        front += group
        tops += [light[i] * (1.14 if sv < 0 else 0.84)] * len(group)
    shift, size = (rng.random(), rng.random()), kit.TILE[material]
    uv = lambda q: (q[0] / size + shift[0], q[1] / size + shift[1])
    spots = [place(*q) for q in front]

    def face(points, flat, bright):
        if way < 0:
            points, flat, bright = points[::-1], flat[::-1], bright[::-1]
        p.face(points, [uv(q) for q in flat], material, [scaled(tone, c) for c in bright])

    dark = 0.2
    for i in range(4):
        j = (i + 1) % 4
        a, c = groups[i][-1], groups[j][0]
        # The upper edge is the one in the light
        edge = (0.74, 1.0, 1.75, 1.15)[i]
        face([low[i], low[j], spots[c], spots[a]], [corners[i], corners[j], front[c], front[a]], [dark * light[i], dark * light[j], edge * light[j], edge * light[i]])
        if len(groups[i]) == 2:
            a, c = groups[i]
            face([low[i], spots[a], spots[c]], [corners[i], front[a], front[c]], [dark * 1.6, 1.08 * light[i], 1.08 * light[i]])
    if min(wide, high) > 20 and len(front) < 7:
        m = (mix(u0, u1, rng.uniform(0.3, 0.7)), mix(v0, v1, rng.uniform(0.35, 0.65)), out + rng.uniform(0.1, 1.0) * heart * wear)
        middle, shine = place(*m), sum(light) / 4 * rng.uniform(0.92, 1.06)
        for i in range(len(front)):
            j = (i + 1) % len(front)
            face([spots[i], spots[j], middle], [front[i], front[j], m], [tops[i], tops[j], shine])
    else:
        face(spots, front, tops)


def weather(rng, height, green=1.0, marks=()):
    """What time has done to a wall, as a brightness for a place of it: dark and damp at its foot, rain that ran down from its crown, and marks:
    (u, v, radius, "soot" or "blood")."""
    wave, run = growth.noise(rng, 110), growth.noise(rng, 34)

    def at(u, v, top):
        foot = 0.64 + 0.36 * smooth((v + 30 * wave((u, 7, 0))) / 130)
        below = max(0.0, top - v)
        rain = 1 - 0.34 * smooth(1.2 * run((u, 0, 0)) - 0.05) * math.exp(-below / 190)
        k = foot * rain * (0.94 + 0.1 * wave((u, v, 0)))
        damp = green * clamp(0.85 - v / 90 + 0.5 * wave((u, v, 30))) * 0.6 + green * 0.3 * clamp(1 - below / 60 + 0.6 * run((u, v, 9)))
        c = tuple(k * mix(1.0, g * 1.25, damp) for g in GREEN)
        for mu, mv, r, kind in marks:
            d = math.hypot((u - mu) / r, (v - mv) / (r * (1.7 if v > mv else 0.8))) + 0.2 * wave((u, v, 60))
            if d < 1:
                c = times(c, tuple(mix(a, 1.0, smooth(d)) for a in ((0.2, 0.19, 0.2) if kind == "soot" else (0.62, 0.16, 0.14))))
        return c

    return at


def courses(p, place, u0, u1, v0, top, rng, heights=(30, 36, 42, 50), long=(1.15, 2.5), tint=CASTLE, stain=None, free=None, closed=False, joint=0.9, lost=0.012, most=900, **more):
    """Lays the face of a wall in courses of different height. top(u) is how high it stands, free(u0, u1, v0, v1) is False where there is an opening.
    closed is for a tower, whose last stone meets the first. Returns what was laid, as (u0, u1, upper edge, course)."""
    way, rows, v, row = sense(place, (u0 + u1) / 2, v0), [], v0, 0
    highest = max(top(mix(u0, u1, i / 24)) for i in range(25))
    while v < min(highest, most):
        high = rng.choice(heights) * rng.uniform(0.92, 1.08)
        if highest - v < high * 1.35:
            high = max(highest - v, 14)
        u = u0 if closed else u0 - rng.uniform(0, 0.6) * high
        while u < u1 - 1:
            wide = high * rng.uniform(*long)
            a, b = max(u, u0), min(u + wide, u1)
            if u1 - b < high * 0.5:
                b = u1
            u = b
            if b - a < 8:
                continue
            m = (a + b) / 2
            if v + high * 0.62 > top(m) or free and not free(a, b, v, v + high):
                continue
            if rng.random() < lost and v > v0 + 60:
                continue
            out = rng.choice((0, 0, 0, 0, 2.5, 5, -3, -5.5)) + rng.uniform(-1, 1)
            if stain:
                shade = [stain(*q, top(q[0])) for q in ((a, v), (b, v), (b, v + high), (a, v + high))]
                light, hue = [max(c) for c in shade], mid(shade)
                strong = max(hue) or 1
                laid(p, place, a, b, v, v + high, rng, times(tint, scaled(hue, 1 / strong)), out, way, joint, light=light, **more)
            else:
                laid(p, place, a, b, v, v + high, rng, tint, out, way, joint, **more)
            rows.append((a, b, v + high, row))
        v += high
        row += 1
    return rows


def skyline(rows, low=30.0):
    """The upper edge of the stones of courses() at a place, as a function of u."""
    steps = {}
    for a, b, h, _ in rows:
        for k in range(int(a // 10), int(b // 10) + 1):
            steps[k] = max(steps.get(k, 0), h)
    return lambda u: steps.get(int(u // 10), low)


def behind(p, place, u0, u1, v0, top, deep=9.0, step=65, free=None, tint=0.07):
    """The dark behind the joints, and behind stones that are gone. It is nowhere higher than they are."""
    if step < 100:
        level, top = top, lambda u: top_
    way, n = sense(place, (u0 + u1) / 2, v0), max(1, round((u1 - u0) / step))
    for i in range(n):
        a, b = mix(u0, u1, i / n), mix(u0, u1, (i + 1) / n)
        if free and not free(a, b, v0, v0 + 40):
            continue
        if step < 100:
            top_ = min(level(mix(a, b, k / 6)) for k in range(7))
        q = [(a, v0), (b, v0), (b, max(v0 + 1, top(b) - 14)), (a, max(v0 + 1, top(a) - 14))]
        points = [place(u, v, -deep + 0.4) for u, v in q]
        p.face(points[::way], [(u / 300, v / 300) for u, v in q][::way], STONE, [(tint,) * 3] * 4)


def block(p, size, at=(0, 0, 0), rot=(0, 0, 0), rng=None, tint=CASTLE, chips=1, fine=None, shade=None, material=STONE, wear=1.0, place=None, foot=True, rim=RIM):
    """A hewn stone that is seen from several sides. fine ones (88 triangles without a foot) have edges that were nicked, the others (44) are cut plain.
    Left alone, size decides. shade(point) works before it is placed, place(point) after."""
    rng = rng or growth.own_rng(at, size)
    fine = max(size) > 58 and min(size) > 17 if fine is None else fine
    own, warm = rng.uniform(0.76, 1.06), rng.uniform(-0.05, 0.06)
    tone = (tint[0] * own * (1 + warm), tint[1] * own, tint[2] * own * (1 - warm * 1.4))
    half = [s / 2 for s in size]
    put = turned(at, rot)
    spot = (lambda q: place(put(q))) if place else put
    cuts = []
    for _ in range(chips):
        corner = [rng.choice((-1, 1)), rng.choice((-1, 1)), rng.choice((1, 1, -1))]
        corner[rng.randrange(3)] *= rng.choice((1, 0.6, 0.1))
        n = unit([c / max(s, min(size) * 1.3) for c, s in zip(corner, size)])
        cuts.append((n, sum(abs(a) * h for a, h in zip(n, half)) * rng.uniform(0.74, 0.92)))

    def worn(q):
        for n, far in cuts:
            over = dot(q, n) - far
            if over > 0:
                q = tuple(a - b * over for a, b in zip(q, n))
        return q

    light = lambda q, n: (1.16 if n[2] > 0.8 else 1.2 if n[2] > 0.3 else 0.62 + 0.4 * clamp(q[2] / size[2] + 0.5)) * (shade(q) if shade else 1.0)
    size_, shift = kit.TILE[material], (rng.random(), rng.random())

    def face(points):
        n = growth.normal_of(points)
        k = max(range(3), key=lambda i: abs(n[i]))
        a, b = ((1, 2), (0, 2), (0, 1))[k]
        p.face([spot(q) for q in points], [(q[a] / size_ + shift[0], q[b] / size_ + shift[1]) for q in points], material, [scaled(tone, light(q, n)) for q in points])

    if not fine:
        edge = min(rim / min(size), 0.2)
        verts, faces = shapes.box(*size, edge)
        less = min(size) * 0.05 * wear
        verts = [worn(tuple(c + rng.uniform(-less, less) for c in v)) for v in verts]
        for f in faces:
            if foot or growth.normal_of([verts[i] for i in f])[2] > -0.9:
                face([verts[i] for i in f])
        return
    edge = min(rim, min(size) * 0.2)
    lines = [[-h, -h + edge, rng.uniform(-0.2, 0.2) * h, h - edge, h] if h > 34 else [-h, -h + edge, h - edge, h] for h in half]
    last, known = [len(l) - 1 for l in lines], {}

    def vertex(key):
        if key not in known:
            q = [lines[k][key[k]] for k in range(3)]
            ends = [k for k in range(3) if key[k] in (0, last[k])]
            for k in ends:
                # Edges are worn down and nicked, faces swell a little
                less = edge * (rng.uniform(0.35, 0.95) if len(ends) == 2 else 0.9) * wear if len(ends) > 1 else rng.uniform(-1.4, 0.8)
                q[k] -= math.copysign(less, q[k])
            known[key] = worn(tuple(q))
        return known[key]

    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side in (0, last[axis]):
            if not foot and axis == 2 and side == 0:
                continue
            for i in range(last[u]):
                for j in range(last[v]):
                    row = []
                    for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        key = [0, 0, 0]
                        key[axis], key[u], key[v] = side, a, b
                        row.append(vertex(tuple(key)))
                    face(row if side else row[::-1])


# What grows on it

def cushion(p, place, wide, deep, rng, thick=4.0, over=0.0, cells=(5, 4), tint=(0.35, 0.38, 0.2)):
    """Moss on a level top. place(x, y, h): x from 0 to deep runs back, y is along the front edge. With over it hangs down over that edge."""
    nx, ny = cells[1], max(2, round(cells[0] * clamp(wide / 60, 0.6, 2.5)))
    ragged, verts, light, keep = growth.noise(rng, 26), [], [], []
    for i in range(nx + 1):
        for j in range(ny + 1):
            s, t = i / nx, j / ny
            lift = clamp(1.5 * min(s + 0.25, 1 - s, t * wide / deep, (1 - t) * wide / deep) * 2 + 0.65 * ragged((s * deep, t * wide, 0)) - 0.15, -0.5, 1)
            x, h = s * deep, lift * thick
            if i == 0 and over:
                x, h = -1.5 - 2 * lift, -over * (0.5 + 0.5 * ragged((0, t * wide, 50)))
            verts.append(place(x, (t - 0.5) * wide, h))
            light.append(0.45 if i == 0 and over else 0.4 + 0.6 * clamp(lift))
            keep.append(lift)
    faces = [(i * (ny + 1) + j, i * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j) for i in range(nx) for j in range(ny)]
    faces = [f for f in faces if max(keep[k] for k in f) > 0]
    if not faces:
        return
    up = sum(growth.normal_of([verts[k] for k in f])[2] for f in faces)
    faces = faces if up > 0 else [f[::-1] for f in faces]
    growth.put(p, verts, faces, MOSS, None, light, None, tint, rng=rng)


def leaf(p, at, out, down, size, rng, tint, light=1.0):
    """A leaf that lies on a wall: two triangles with a fold between them."""
    side = unit(cross(out, down))
    a = tuple(c + o * 1.6 for c, o in zip(at, out))
    tip = tuple(c + d * size + o * size * 0.1 for c, d, o in zip(a, down, out))
    hip = tuple(c + d * size * 0.38 + o * size * 0.34 for c, d, o in zip(a, down, out))
    u, v = rng.random(), rng.random()
    for s in (-1, 1):
        wing = tuple(c + w * s * size * 0.5 - o * size * 0.26 for c, w, o in zip(hip, side, out))
        points = [hip, a, wing, tip] if s > 0 else [hip, tip, wing, a]
        if dot(growth.normal_of(points[:3]), out) < 0:
            points = points[::-1]
        p.face(points, [(u, v), (u + 0.02, v), (u + 0.02, v + 0.02), (u, v + 0.03)], MOSS, [scaled(tint, light * k) for k in (1.25, 0.7, 0.85, 1.0)])


def ivy(p, place, u, v, length, wide, rng, count=70, tint=None, size=(10, 17), up=False):
    """A curtain of ivy that hangs from (u, v) of a wall, or climbs up from there: leaves along a few strands, thick above and thin at its ends."""
    tint = tint or rng.choice(((0.5, 0.62, 0.36), (0.6, 0.64, 0.34), (0.8, 0.4, 0.26)))
    strands = max(3, round(wide / 24))
    ways = [(rng.uniform(-0.5, 0.5) * wide, rng.uniform(0.45, 1.0) * length, rng.uniform(0, math.tau)) for _ in range(strands)]
    for _ in range(count):
        du, reach, phase = rng.choice(ways)
        t = rng.random() ** 1.35
        a = u + du * (0.75 + 0.4 * t) + 11 * math.sin(phase + t * 5) + rng.gauss(0, 9) * (1.15 - t)
        b = v + t * reach if up else v - t * reach
        at = place(a, b, rng.uniform(0, 5) * (1 - t))
        out = unit(sub(place(a, b, 1), place(a, b, 0)))
        d = unit((out[0] * 0.25 + rng.uniform(-0.55, 0.55), out[1] * 0.25 + rng.uniform(-0.55, 0.55), -1.0))
        k = rng.uniform(0.62, 1.15)
        leaf(p, at, out, d, rng.uniform(*size) * (1.1 - 0.4 * t), rng, (tint[0] * k * rng.uniform(0.9, 1.25), tint[1] * k, tint[2] * k), 0.72 + 0.4 * rng.random())


# Walls

HIDDEN = 0.5  # A face that looks up the screen further than this is never seen


def wall(p, start, end, height, thick=60, base=0.0, crenels=False, ruin=0.0, tops=None, rng=None, tint=CASTLE, all_round=False, marks=(), green=1.0, ivies=1.0):
    """Masonry between two points, stone by stone on the sides that the camera can see. tops: how high each of its stretches of about 130 cm still is.
    marks: see weather(), with u from start. kit.wall() calls this one."""
    length = math.dist(start, end)
    yaw = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
    rng, origin = rng or growth.own_rng((*start, base), (*end, height)), (start[0], start[1], base)
    tops = tops or [height]
    n = len(tops)
    ragged = growth.noise(rng, 60)

    def top(u):
        x = clamp(u / length * n - 0.5, 0, n - 1)
        i = min(n - 1, int(x))
        h = mix(tops[i], tops[min(n - 1, i + 1)], x - i)
        return h if h > height - 12 else max(18.0, h + 22 * ragged((u, 0, 0)))

    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    stain, line, seen = weather(rng, height, green, marks), None, []
    small = height < 130
    heights = (18, 22, 26, 30) if small else (38, 46, 54, 62) if height > 560 else (30, 36, 42, 50) if height > 300 else (26, 32, 38, 44)
    for side in (-1, 1):
        face = along(origin, yaw, thick, side)
        if -s * side > HIDDEN and not all_round:
            continue
        rows = courses(p, face, 0, length, 0, top, rng, heights, stain=stain, tint=tint)
        own = skyline(rows)
        behind(p, face, 0, length, 0, own)
        seen.append(side)
        line = line or own
        # Quoins, which stand out of both ends
        v, flip = 0.0, False
        way = sense(face)
        while True:
            high = rng.uniform(33, 44)
            done = 0
            for u, turn in ((0, 1), (length, -1)):
                if v + high * 0.7 > top(u):
                    continue
                done += 1
                far = (64 if flip else 44) * min(1, length / 200)
                k = [max(stain(u + turn * far / 2, q, top(u))) for q in (v, v, v + high, v + high)]
                laid(p, face, min(u, u + turn * far), max(u, u + turn * far), v, v + high, rng, tint, 7.5, way, light=k, deep=17)
            if not done:
                break
            v, flip = v + high, not flip

    level = line
    # The two ends
    for u, turn in ((0, -1), (length, 1)):
        if c * turn > HIDDEN and not all_round:
            continue
        at = (origin[0] + c * (u + turn * 7), origin[1] + s * (u + turn * 7), base)
        face = along((at[0] - s * (thick / 2 + 7), at[1] + c * (thick / 2 + 7), base), yaw - 90, 0, turn)
        behind(p, face, 0, thick + 14, 0, skyline(courses(p, face, 0, thick + 14, 0, lambda _, u=u: top(u), rng, (34, 38, 42), (1.4, 2.6), tint, stain)))
    put = lambda u, across, up: (origin[0] + c * u - s * across, origin[1] + s * u + c * across, base + up)
    # Its back, where nobody looks, and its heart
    for i in range(n):
        a, b = length * i / n, length * (i + 1) / n
        h = min(level(a + 8), level((a + b) / 2), level(b - 8))
        for side in (-1, 1):
            if side in seen:
                continue
            q = [put(x, side * thick / 2, z) for x, z in ((a, 0), (b, 0), (b, h), (a, h))]
            q = q if dot(growth.normal_of(q), (-s * side, c * side, 0)) > 0 else q[::-1]
            p.face(q, [((v[0] * c + v[1] * s) / 360, v[2] / 360) for v in q], "wall_brick", [(0.62,) * 3] * 4)
        q = [put(x, y, h - 5) for x, y in ((a, -thick / 2 + 4), (b, -thick / 2 + 4), (b, thick / 2 - 4), (a, thick / 2 - 4))]
        q = q if growth.normal_of(q)[2] > 0 else q[::-1]
        p.face(q, [(v[0] / 300, v[1] / 300) for v in q], STONE, [(0.14,) * 3] * 4)
    # The crown: stones of different length, two deep where the wall is thick, and some of them gone
    front = seen[0]
    u = 0.0
    while u < length - 6:
        wide = min(rng.uniform(44, 92) * (0.8 if small else 1.0), length - u)
        if length - u - wide < 26:
            wide = length - u
        m, h = u + wide / 2, level(u + wide / 2)
        whole = h > height - 30
        u += wide
        if rng.random() < (0.05 if whole else 0.34):
            continue
        high, tilt = rng.uniform(17, 24) * (0.8 if small else 1.0), 1.4 if whole else 6
        rows = ((0, 1.0),) if thick < 72 else ((front, 0.54), (-front, 0.46))
        for side, share in rows:
            if side == -front and side and rng.random() < 0.2:
                continue
            size = (wide - 1.6, (thick + 15) * share - (2 if side else 0) + rng.uniform(-2, 3), high + rng.uniform(-2, 2))
            at = put(m, side * (thick + 15) * (1 - share) / 2, h + size[2] / 2 - 2)
            block(p, size, at, (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), yaw + rng.uniform(-tilt, tilt)), rng, scaled(tint, 1.06), 1 if whole else 2, fine=side != -front and (not whole or rng.random() < 0.25), foot=False)
        if green and rng.random() < 0.42 * green:
            top_ = h + high - 1.5
            cushion(p, lambda x, y, z, m=m, t=top_: put(m + y, front * (thick / 2 + 7 - x), t + z), wide * rng.uniform(0.7, 1.0), thick * rng.uniform(0.45, 0.95), rng, 4.5, rng.choice((0, 9, 16)))
    if crenels:
        for i in range(0, n, 2):
            a, wide = length * (i + 0.5) / n, length / n * 0.66
            h = level(a)
            if h < height - 30:
                continue
            z = h + 18
            for k, high in enumerate((31, 29)):
                w = wide - 3 * k
                cut = rng.uniform(0.36, 0.64)
                for lo, hi in (((0, cut), (cut, 1)) if (i // 2 + k) % 2 else ((0, 1),)):
                    if k and rng.random() < 0.1:
                        continue
                    block(p, (w * (hi - lo) - 1.5, thick + 7, high - 1), put(a + w * ((lo + hi) / 2 - 0.5), 0, z + high / 2), (0, 0, yaw + rng.uniform(-1.4, 1.4)), rng, tint, 1, False, foot=False)
                z += high
            if rng.random() < 0.86:
                block(p, (wide + 9, thick + 17, 15), put(a, 0, z + 7), (rng.uniform(-2, 2), 0, yaw + rng.uniform(-2, 2)), rng, scaled(tint, 1.08), 2, foot=False, fine=True)
                if green and rng.random() < 0.5 * green:
                    cushion(p, lambda x, y, zz, a=a, t=z + 14: put(a + y, front * (thick / 2 + 8 - x), t + zz), wide * 0.8, thick * 0.8, rng, 4, 8)
    # Ivy that comes over it
    if ivies and height > 90:
        for side in seen:
            face = along(origin, yaw, thick, side)
            u = rng.uniform(40, 420)
            while u < length - 30:
                if rng.random() < 0.55 * ivies:
                    h = level(u)
                    ivy(p, lambda a, b, o: face(a, b, o + 8 if b > h - 30 else o + 3), u, h + 12, min(h * 0.75, rng.uniform(90, 260)), rng.uniform(50, 130), rng, rng.randint(50, 100))
                u += rng.uniform(260, 620)


def arch(p, at, radius, thick, yaw=0.0, stones=13, deep=44, rng=None, tint=CASTLE, lost=(), key=True):
    """A ring of wedges over an opening, standing on `at` and spanning along its local X. The keystone stands out."""
    rng = rng or growth.own_rng(at, (radius, thick, stones))
    put = turned(at, (0, 0, yaw))
    for i in range(stones):
        if i in lost:
            continue
        a, middle = math.pi * (i + 0.5) / stones, radius + deep / 2
        wide, high = math.pi * middle / stones, deep * rng.uniform(0.95, 1.1)
        head = key and stones % 2 and i == stones // 2
        if head:
            high *= 1.16
        c, s = math.cos(a), math.sin(a)

        def bend(q):
            # Wider outside than inside
            x, z = q[0] * (1 + q[2] / middle), q[2] + (high - deep) / 2
            return put((c * (middle + z) + s * x, q[1], s * (middle + z) - c * x))

        block(p, (wide - 1.6, thick * rng.uniform(1.0, 1.05) * (1.14 if head else 1), high), rng=rng, tint=tint, chips=1, fine=True, place=bend, shade=lambda q, s=s: 0.74 + 0.3 * s)


def steps(p, at, width, count, rise=25, run=34, rng=None, tint=CASTLE):
    """Climbs towards +X from `at`, the middle of its first edge. The treads are hollow where most people walked."""
    rng = rng or growth.own_rng(at, (width, count))
    for i in range(count):
        y, z = -width / 2, at[2] + rise * (i + 1)
        face = along((at[0] + run * i, at[1] - width / 2, at[2]), 90, 0, 1)
        courses(p, face, 0, width, rise * i - 2, lambda _, h=rise * (i + 1) - 3: h, rng, (rise,), (2.4, 4.4), scaled(tint, 0.84))
        while y < width / 2 - 1:
            w = min(rng.uniform(62, 112), width / 2 - y)
            if width / 2 - y - w < 30:
                w = width / 2 - y
            m = y + w / 2
            hollow = lambda q, m=m: (q[0], q[1], q[2] - (3.2 * math.exp(-((q[1] - at[1]) / (width * 0.24)) ** 2) if q[2] > z - 8 else 0))
            block(p, (run + 7, w - 1.6, 16), (at[0] + run * (i + 0.5) - 2, at[1] + m, z - 7), (0, rng.uniform(-0.8, 0.8), 0), rng, scaled(tint, 1.04), 1, True, place=hollow, foot=False)
            if rng.random() < 0.2 and abs(m) > width * 0.3:
                cushion(p, lambda q, r, h, m=m, i=i: (at[0] + run * (i + 1) - 4 - q * 0.9, at[1] + m + r, z + 0.5 + h), w * 0.8, run * 0.5, rng, 3)
            y += w


def tower(p, at, radius, height, top=None, base=0.0, ring=True, rng=None, tint=CASTLE, sides=18, marks=(), ivies=1.0, merlons=True):
    """A round tower, laid stone by stone where it is seen. top(angle) is how much of its height still stands there, angle 180 looks at the camera."""
    rng = rng or growth.own_rng((*at[:2], base), (radius, height, 0))
    face, girth = around(at, lambda v: radius + 16 * (1 - smooth(v / 190)), base), math.tau * (radius + 16)
    angle = lambda u: math.degrees(u / (radius + 16)) % 360
    ragged = growth.noise(rng, 90)

    def still(u):
        h = height * (top(angle(u)) if top else 1.0)
        return h if h > height * 0.98 else h + 26 * ragged((radius * math.cos(u / radius), radius * math.sin(u / radius), 0))

    stain = weather(rng, height, 1.0, marks)
    # Seen are the sides from 65 to 295 degrees
    a, b = math.radians(64) * (radius + 16), math.radians(296) * (radius + 16)
    rows = courses(p, face, a, b, 0, still, rng, (32, 38, 44, 52), (0.95, 1.75), stain=stain, tint=tint, most=height + 60, deep=16)
    level = skyline(rows)
    behind(p, face, a, b, 0, level, 19, 50)
    n, size = 6, 360
    for i in range(n):
        u0, u1 = b + (girth - b + a) * i / n, b + (girth - b + a) * (i + 1) / n
        q = [face(u0, 0, 0), face(u1, 0, 0), face(u1, still(u1), 0), face(u0, still(u0), 0)]
        p.face(q, [(u0 / size, 0), (u1 / size, 0), (u1 / size, still(u1) / size), (u0 / size, still(u0) / size)], "wall_brick", [(0.55,) * 3] * 4)
    # Bands of hewn stone
    for v in (height * 0.46,) if ring else ():
        u = a
        while u < b:
            w = rng.uniform(56, 92)
            if level(u + w / 2) > v + 40:
                yaw = math.degrees((u + w / 2) / (radius + 16))
                q = face(u + w / 2, v + 14, 0)
                block(p, (22, w * radius / (radius + 16) - 1, 27), q, (0, 0, yaw), rng, scaled(tint, 1.05), 1, False, foot=False)
            u += w
    # The crown, all around, because one sees its far side from within
    count = max(14, round(math.tau * radius / 74))
    for i in range(count):
        t = math.tau * (i + 0.5) / count
        c, s, yaw, h = math.cos(t), math.sin(t), math.degrees(t), level(t * (radius + 16)) if a < t * (radius + 16) < b else still(t * (radius + 16))
        whole, wide = h > height * 0.97, math.tau * radius / count
        put = lambda r, z: (at[0] + c * r, at[1] + s * r, base + z)
        tilt = 0.8 if whole else 8
        turn = lambda: (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), yaw + rng.uniform(-tilt, tilt))
        if not whole:
            if rng.random() < 0.8:
                block(p, (62, wide * rng.uniform(0.8, 1.0), 32), put(radius - 26, h + rng.uniform(-4, 12)), turn(), rng, tint, 2, foot=False)
            continue
        seen = 60 < yaw < 300
        # It stands on corbels, and between them one could pour
        if seen:
            block(p, (40, wide * 0.4, 30), put(radius + 8, h - 34), turn(), rng, tint, 1, False)
            block(p, (30, wide * 0.34, 20), put(radius + 3, h - 56), turn(), rng, tint, 1, False)
        block(p, (46, wide * 1.06, 24), put(radius + 11, h - 6), turn(), rng, scaled(tint, 1.04), 1, seen, foot=seen)
        block(p, (52, wide * 0.94, 22), put(radius - 36, h - 2), turn(), rng, scaled(tint, 0.94), 1, False, foot=False)
        if merlons and i % 2:
            block(p, (38, wide * 1.02, 40), put(radius + 14, h + 26), turn(), rng, tint, 1, True, foot=False)
            block(p, (50, wide * 1.16, 15), put(radius + 13, h + 53), turn(), rng, scaled(tint, 1.08), 2, True, foot=False)
        else:
            block(p, (36, wide * 0.94, 17), put(radius + 14, h + 14), turn(), rng, tint, 1, False, foot=False)
        if rng.random() < 0.4:
            z = h + (61 if merlons and i % 2 else 23)
            cushion(p, lambda x, y, q, z=z: put(radius + 34 - x, z + q)[:2] + (base + z + q,) if not y else (at[0] + c * (radius + 34 - x) - s * y, at[1] + s * (radius + 34 - x) + c * y, base + z + q), wide * 0.9, 34, rng, 4, 9)
    # A floor within, so that one does not look into nothing
    for i in range(12 if top else 0):
        u0, u1 = girth * i / 12, girth * (i + 1) / 12
        q = [face(u, v, -44) for u, v in ((u0, height * 0.3), (u0, still(u0) - 8), (u1, still(u1) - 8), (u1, height * 0.3))]
        p.face(q, [(u0 / 300, 0), (u0 / 300, 1), (u1 / 300, 1), (u1 / 300, 0)], STONE, [shown(0.4, 0.38, 0.37)] * 4)
    low = min(still(math.tau * i / 24 * (radius + 16)) for i in range(24)) - 22
    fan = [(at[0] + math.cos(math.tau * i / 16) * (radius - 4), at[1] + math.sin(math.tau * i / 16) * (radius - 4), base + low) for i in range(16)]
    p.face(fan, [(q[0] / 300, q[1] / 300) for q in fan], STONE, [shown(0.4, 0.38, 0.36)] * 16)
    for _ in range(round(3 * ivies)):
        u = rng.uniform(math.radians(110), math.radians(250)) * (radius + 16)
        h = level(u)
        up = rng.random() < 0.4
        ivy(p, lambda x, y, o: face(x, y, o + 4), u, 0 if up else h - 60, rng.uniform(160, 340), rng.uniform(70, 150), rng, rng.randint(70, 120), up=up)


def buttress(p, at, levels, rng=None, tint=CASTLE, yaw=0.0):
    """Against a wall that looks down the screen: (depth, width, height) from below, each with a sloping head. `at` is the middle of its foot, at the wall."""
    rng = rng or growth.own_rng(at, levels[0])
    z = at[2]
    put = turned((at[0], at[1], 0), (0, 0, yaw))
    for k, (deep, wide, high) in enumerate(levels):
        stain = weather(rng, high, 1.0 if not k else 0.4)
        for start, turn, long in (((-deep, -wide / 2), 90, wide), ((0, -wide / 2), 180, deep), ((-deep, wide / 2), 0, deep)):
            a = put((*start, z))
            face = along(a, yaw + turn, 0, 1)
            behind(p, face, 0, long, 0, skyline(courses(p, face, 0, long, 0, lambda _: high, rng, (38, 46, 54), (1.3, 2.4), tint, stain, lost=0)), 8)
        z += high
        # The head runs back up to the next step or to the wall
        back = levels[k + 1][0] if k + 1 < len(levels) else 0
        run = deep - back
        for j in range(2):
            block(p, (run * 0.56 + 7, wide + 9, 15), put((-deep + run * (0.25 + 0.5 * j) - 1, 0, z + 4 + run * 0.34 * (j + 0.5))), (0, -math.degrees(math.atan(0.68)) * 0.55, yaw), rng, scaled(tint, 1.07), 2, j == 0, foot=False)
        if rng.random() < 0.7:
            cushion(p, lambda x, y, h, z=z: put((-deep + x - 3, y, z + 11 + x * 0.5 + h)), wide * 0.9, run * 0.9, rng, 4, 8)


def slab(p, x0, x1, y0, y1, z, rng, tint=CASTLE, tilt=1.0, rim=2.6, light=1.0):
    """A paving stone, 10 to 14 triangles. Its upper side lies at most 1 above z."""
    put = lambda u, v, o: (u, v, z + o)
    laid(p, put, x0, x1, y0, y1, rng, tint, -1.5 * tilt + rng.uniform(-0.8, 0.2), 1, 1.3, 5.0, rim=rim * rng.uniform(1.0, 2.2), wear=0.9 * tilt ** 0.5, light=(light,) * 4, heart=0.4)


# Timber

def timber(p, a, b, size, rng=None, tint=OAK, flat=1.0, material=TIMBER, wear=1.0, steps=0, ends="sawn", up=None, torn=0.0):
    """A squared beam from a to b with the grain along it. flat below 1 makes it a board: size is its width, size * flat how thick it is.
    up: the way its broad side looks. ends: sawn, or broken to long splinters."""
    rng = rng or growth.own_rng(a, b)
    d = sub(b, a)
    long = math.sqrt(dot(d, d)) or 0.1
    way = scaled(d, 1 / long)
    # Left alone, a board on a slope lies on it like a shingle
    lie = math.hypot(way[0], way[1])
    side = up or ((way[2] * way[0] / lie, way[2] * way[1] / lie, -lie) if lie > 0.001 else (1, 0, 0))
    thin = unit(tuple(s - w * dot(side, way) for s, w in zip(side, way)))
    wide = cross(way, thin)
    h, w = size * flat / 2, size / 2
    edge = min(h, w) * 0.3
    steps = steps or max(1, min(5, round(long / 90)))
    bow = (rng.uniform(-1, 1) * min(long * 0.006, 2.4) * wear, rng.uniform(-1, 1) * min(long * 0.006, 2.4) * wear)
    outline = ((-h, -w + edge), (-h, w - edge), (-h + edge, w), (h - edge, w), (h, w - edge), (h, -w + edge), (h - edge, -w), (-h + edge, -w))
    rings = []
    for i in range(steps + 1):
        t, last = i / steps, i in (0, steps)
        off = math.sin(math.pi * t)
        ring = []
        for k, (x, y) in enumerate(outline):
            nick = 1 - (rng.uniform(0, 0.16) if not last else 0.1) * wear
            s = long * t + (rng.uniform(-0.12, 0.12) * size * wear if last and ends == "sawn" else 0)
            if last and ends == "broken" and i:
                s += rng.uniform(-0.2, 1.5) * size * (1 if k % 3 else -0.4)
            x_, y_ = x * nick + bow[0] * off, y * nick + bow[1] * off
            ring.append(tuple(q + way[c] * s + thin[c] * x_ + wide[c] * y_ for c, q in enumerate(a)))
        rings.append(ring)
    own, warm = rng.uniform(0.78, 1.08), rng.uniform(-0.04, 0.04)
    tone = (tint[0] * own * (1 + warm), tint[1] * own, tint[2] * own * (1 - warm))
    tile, run = kit.TILE[material], rng.random()
    lanes = [rng.uniform(0, 0.72 - min(0.6, s / tile)) if material == TIMBER else rng.random() for s in (size, size * flat, size, size * flat)]
    for i in range(steps):
        for k in range(8):
            j = (k + 1) % 8
            q = [rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]]
            n = growth.normal_of(q)
            lane = lanes[k // 2]
            u0 = lane if k % 2 == 0 else lane + 0.01
            u1 = lane + (size if k in (0, 4) else size * flat if k in (2, 6) else edge * 1.4) / tile
            v0, v1 = run + long * i / steps / tile, run + long * (i + 1) / steps / tile
            # Corners are rubbed pale, and what looks up is bleached
            light = (1.3 if k % 2 else 0.94) * (0.8 + 0.28 * clamp(n[2] + 0.35))
            p.face(q, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], material, [scaled(tone, light)] * 4)
    for ring, sign in ((rings[0], -1), (rings[-1], 1)):
        q = ring if sign > 0 else ring[::-1]
        if material == TIMBER:
            m, k = mid(ring), 0.1 / max(h, w)
            uv = [(0.875 + dot(sub(v, m), wide) * k, 0.125 + dot(sub(v, m), thin) * k) for v in q]
        else:
            uv = [(dot(v, wide) / tile, dot(v, thin) / tile) for v in q]
        p.face(q, uv, material, [scaled(tone, 0.9)] * 8)


def board(p, size, at, rot=(0, 0, 0), rng=None, tint=OAK, material=TIMBER, wear=1.0, ends="sawn", place=None):
    """A board or beam given by its size in x, y and z, its middle and its turn: the grain runs along its longest side."""
    rng = rng or growth.own_rng(at, size)
    k = max(range(3), key=lambda i: size[i])
    a, b = [i for i in range(3) if i != k]
    if size[a] > size[b]:
        a, b = b, a
    put, half, up = turned(at, rot), [0, 0, 0], [0, 0, 0]
    half[k], up[a] = size[k] / 2, 1
    lo, hi, o = put(tuple(-c for c in half)), put(tuple(half)), put((0, 0, 0))
    thin = sub(put(tuple(up)), o)
    if place:
        lo, hi, top, o = place(lo), place(hi), place(put(tuple(up))), place(o)
        thin = sub(top, o)
    timber(p, lo, hi, size[b], rng, tint, size[a] / size[b], material, wear, ends=ends, up=thin)


def pole(p, points, radii, rng, tint=OAK, sides=7, steps=2, material=TIMBER, bark=False, cap=True, point=False):
    """A round stem, peeled or in its bark, as it came out of the wood. point: it was sharpened at its far end, and the cut is pale."""
    line = growth.path(points, steps)
    bend, far = growth.frames(line), [0.0]
    for a, b in zip(line, line[1:]):
        far.append(far[-1] + math.dist(a, b))
    lumps, turn, tile = growth.noise(rng, max(radii) * 3), rng.uniform(0, math.tau), kit.TILE[material]
    begin, lane = rng.random(), rng.uniform(0, 0.3)
    own = rng.uniform(0.8, 1.08)
    tone = scaled(tint, own)
    rings = []
    for i, (q, (_, side, up)) in enumerate(zip(line, bend)):
        r, ring = growth.along(radii, far[i] / far[-1]), []
        for k in range(sides):
            a = math.tau * k / sides + turn
            w = tuple(side[c] * math.cos(a) + up[c] * math.sin(a) for c in range(3))
            n = tuple(c + d * r for c, d in zip(q, w))
            m = r * (1 + 0.13 * lumps(n))
            ring.append(tuple(c + d * m for c, d in zip(q, w)))
        rings.append(ring)
    verts, faces, uvs, light = [v for r in rings for v in r], [], [], []
    round_ = math.tau * max(radii) / tile
    for i in range(len(line) - 1):
        for k in range(sides):
            j = (k + 1) % sides
            faces.append((i * sides + k, i * sides + j, i * sides + sides + j, i * sides + sides + k))
            uvs.append([(lane + round_ * x, begin + far[y] / tile) for x, y in ((k / sides, i), ((k + 1) / sides, i), ((k + 1) / sides, i + 1), (k / sides, i + 1))])
    # The seven sides stay to be seen: it was hewn round with an axe
    growth.put(p, verts, faces, material, uvs, None, 20, tone)
    if point:
        a = unit(sub(line[-1], line[-2]))
        tip = tuple(c + w * radii[-1] * 4.2 + rng.uniform(-1, 1) for c, w in zip(line[-1], a))
        for k in range(sides):
            p.face([rings[-1][k], rings[-1][(k + 1) % sides], tip], [(0.78 + 0.2 * k / sides, 0.4), (0.78 + 0.2 * (k + 1) / sides, 0.4), (0.78 + 0.2 * (k + 0.5) / sides, 0.52)], TIMBER, [scaled(PALE, rng.uniform(0.7, 1.0))] * 3)
    elif cap:
        for ring, sign in ((rings[0], -1), (rings[-1], 1)):
            p.face(ring[::sign], [(0.875 + 0.1 * math.cos(math.tau * k / sides), 0.125 + 0.1 * math.sin(math.tau * k / sides)) for k in range(sides)][::sign], TIMBER, [scaled(tone, 1.05)] * sides)
    return rings


def wood(p, shape, at=(0, 0, 0), rot=(0, 0, 0), tint=OAK, sharp=40, rng=None, shade=None, grain=None):
    """A turned or carved piece of timber. The grain runs along its longest side, or along the axis `grain`. It keeps to the old wood of the painting."""
    verts, faces = shape
    rng = rng or growth.own_rng(at, (len(verts),))
    low, high = [min(v[k] for v in verts) for k in range(3)], [max(v[k] for v in verts) for k in range(3)]
    g = grain if grain is not None else max(range(3), key=lambda k: high[k] - low[k])
    tile, wide = kit.TILE[TIMBER], max(high[k] - low[k] for k in range(3) if k != g)
    squeeze = min(1.0, 0.68 * tile / max(wide, 1))
    lane, run, uvs = rng.uniform(0.01, 0.71 - wide * squeeze / tile), rng.random(), []
    for f in faces:
        n = [abs(c) for c in growth.normal_of([verts[i] for i in f])]
        across = [k for k in range(3) if k != g]
        u = across[0] if n[across[1]] > n[across[0]] else across[1]
        if n[g] > 0.8:
            uvs.append([(0.875 + (verts[i][across[0]] - (low[across[0]] + high[across[0]]) / 2) / max(wide, 1) * 0.22, 0.125 + (verts[i][across[1]] - (low[across[1]] + high[across[1]]) / 2) / max(wide, 1) * 0.22) for i in f])
        else:
            uvs.append([(lane + (verts[i][u] - low[u]) * squeeze / tile, run + verts[i][g] / tile) for i in f])
    growth.put(p, growth.moved(shape, at, rot)[0], faces, TIMBER, uvs, [shade(v) for v in verts] if shade else None, sharp, scaled(tint, rng.uniform(0.86, 1.06)))


# Iron, rope and cloth

METAL, RUSTED, HEMP = shown(0.8, 0.8, 0.82), shown(1.05, 0.92, 0.82), shown(0.98, 0.84, 0.64)


def iron(p, shape, at=(0, 0, 0), rot=(0, 0, 0), tint=METAL, sharp=40, rng=None, shade=None):
    growth.solid(p, shape, IRON, at, rot, tint, shade, sharp, rng or growth.own_rng(at, (len(shape[0]),)))


def bar(p, points, radius, sides=5, steps=2, tint=METAL, rng=None):
    """A forged rod through the points. radius may be a list that is read along it."""
    line = growth.path(points, steps)
    radii = [growth.along(radius, i / (len(line) - 1)) if isinstance(radius, (list, tuple)) else radius for i in range(len(line))]
    iron(p, shapes.tube(line, radii, sides), tint=tint, sharp=None, rng=rng or growth.own_rng(points[0], points[-1]))


def planked(p, size, at, rng, tint=OAK, wide=24, material=TIMBER):
    """A large box of upright boards with a rail around its head and its foot."""
    for k, yaw in enumerate((0, 90, 180, 270)):
        deep, long = (size[0], size[1]) if k % 2 == 0 else (size[1], size[0])
        put, count = turned(at, (0, 0, yaw)), max(2, round(long / wide))
        for i in range(count):
            y = -long / 2 + long * (i + 0.5) / count
            timber(p, put((deep / 2, y, -size[2] / 2)), put((deep / 2, y, size[2] / 2 + rng.uniform(-2, 2))), long / count - 1, rng, tint, 0.2, material, steps=1, up=sub(put((1, 0, 0)), at))
    for z in (-0.36, 0.36):
        for k, yaw in enumerate((0, 90, 180, 270)):
            deep, long = (size[0], size[1]) if k % 2 == 0 else (size[1], size[0])
            put = turned(at, (0, 0, yaw))
            timber(p, put((deep / 2 + 5, -long / 2 - 6, z * size[2])), put((deep / 2 + 5, long / 2 + 6, z * size[2])), 13, rng, scaled(tint, 0.8), 0.5, material, steps=1, up=sub(put((1, 0, 0)), at))


def strap(p, a, b, t, size, high=7, flat=1.0, rng=None, tint=METAL, up=None):
    """A band around a beam from a to b, with a rivet on every side that is seen. 28 triangles."""
    d = unit(sub(b, a))
    side = up or ((1, 0, 0) if abs(d[0]) < 0.9 else (0, 1, 0))
    thin = unit(tuple(s - w * dot(side, d) for s, w in zip(side, d)))
    wide, m = cross(d, thin), tuple(mix(x, y, t) for x, y in zip(a, b))
    h, w = size * flat / 2 + 1.5, size / 2 + 1.5
    at = lambda x, y, z: tuple(m[c] + thin[c] * x + wide[c] * y + d[c] * z for c in range(3))
    ring = ((-h, -w), (-h, w), (h, w), (h, -w))
    for k in range(4):
        (x0, y0), (x1, y1) = ring[k], ring[(k + 1) % 4]
        q = [at(x0, y0, -high / 2), at(x1, y1, -high / 2), at(x1, y1, high / 2), at(x0, y0, high / 2)]
        p.face(q, [(0.1 * k, 0), (0.1 * k + size / 150, 0), (0.1 * k + size / 150, high / 150), (0.1 * k, high / 150)], IRON, [tint] * 4)
        for z, s in ((-high / 2, -1), (high / 2, 1)):
            q = [at(x0, y0, z), at(x1, y1, z), at(x1 * (1 - 1.6 / h), y1 * (1 - 1.6 / w), z), at(x0 * (1 - 1.6 / h), y0 * (1 - 1.6 / w), z)]
            p.face(q[::s], [(0.3, 0.1 * i) for i in range(4)], IRON, [scaled(tint, 1.35)] * 4)
    for x, y, n in ((-h, 0, scaled(thin, -1)), (0, -w, scaled(wide, -1)), (0, w, wide)):
        rivet(p, at(x, y, 0), n, 1.9)


def rivet(p, at, way, size=1.9, tint=(0.86, 0.84, 0.82)):
    """The head of a nail: four triangles that catch a light."""
    way = unit(way)
    a = unit(cross(way, (0.3, 0.2, 0.9) if abs(way[2]) < 0.8 else (1, 0, 0)))
    b = cross(way, a)
    ring = [tuple(c + (a[k] * x + b[k] * y) * size for k, c in enumerate(at)) for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1))]
    tip = tuple(c + w * size * 0.75 for c, w in zip(at, way))
    for k in range(4):
        p.face([ring[k], ring[(k + 1) % 4], tip], [(0.2, 0.2), (0.22, 0.2), (0.21, 0.22)], IRON, [tint] * 3)


def rope(p, a, b, sag=0.0, thick=1.8, rng=None, tint=HEMP, sides=5, steps=6):
    """A rope that hangs between two points."""
    line = [tuple(mix(x, y, i / steps) - (4 * sag * i / steps * (1 - i / steps) if k == 2 else 0) for k, (x, y) in enumerate(zip(a, b))) for i in range(steps + 1)]
    growth.solid(p, shapes.tube(line, [thick] * len(line), sides), CANVAS, tint=tint, sharp=None, rng=rng or growth.own_rng(a, b))


def wound(p, at, radius, way, rng, turns=3, thick=1.7, tint=HEMP, sides=8):
    """Rope that is wound around a pole which runs along way, as one coil."""
    way = unit(way)
    a = unit(cross(way, (0.2, 0.3, 0.9) if abs(way[2]) < 0.8 else (1, 0.1, 0)))
    b = cross(way, a)
    line = []
    for i in range(turns * sides + 1):
        t, z = math.tau * i / sides, (i / sides - turns / 2) * thick * 2.1
        line.append(tuple(c + (a[k] * math.cos(t) + b[k] * math.sin(t)) * (radius + thick * 0.5) + way[k] * z for k, c in enumerate(at)))
    growth.solid(p, shapes.tube(line, [thick] * len(line), 4), CANVAS, tint=tint, sharp=None, rng=rng)


def cloth(p, point, columns, rows, rng, tint=shown(1, 1, 1), size=None, both=True, left=None, light=None, flip=False):
    """Canvas as point(u, v) -> place, with u and v from 0 to 1. Cells where left(u, v) is below 0 are torn out. It has an inside."""
    size = size or kit.TILE[CANVAS]
    verts, spots = [], []
    for j in range(rows + 1):
        for i in range(columns + 1):
            u, v = i / columns, j / rows
            verts.append(point(u, v))
            spots.append((u, v))
    at = lambda i, j: j * (columns + 1) + i
    wide = sum(math.dist(verts[at(i, rows // 2)], verts[at(i + 1, rows // 2)]) for i in range(columns))
    high = sum(math.dist(verts[at(columns // 2, j)], verts[at(columns // 2, j + 1)]) for j in range(rows))
    shift, faces = (rng.random(), rng.random()), []
    for j in range(rows):
        for i in range(columns):
            f = (at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1))
            if left is None or min(left(*spots[k]) for k in f) > 0:
                faces.append(f if not flip else f[::-1])
            elif left is not None:
                # Half a cell makes the tear ragged
                good = [k for k in f if left(*spots[k]) > 0]
                if len(good) == 3:
                    faces.append(tuple(good) if not flip else tuple(good[::-1]))
    uvs = [[(spots[k][0] * wide / size + shift[0], spots[k][1] * high / size + shift[1]) for k in f] for f in faces]
    colours = [light(*s) for s in spots] if light else None
    growth.put(p, verts, faces, CANVAS, uvs, colours, None, tint)
    if both:
        # Its inside lies a little behind it
        away = [[0.0, 0.0, 0.0] for _ in verts]
        for f in faces:
            n = growth.normal_of([verts[k] for k in f])
            for k in f:
                away[k] = [a + b for a, b in zip(away[k], n)]
        inner = [tuple(c - 1.2 * d for c, d in zip(q, unit(n))) if any(n) else q for q, n in zip(verts, away)]
        growth.put(p, inner, [f[::-1] for f in faces], CANVAS, [uv[::-1] for uv in uvs], [0.4] * len(verts), None, tint)


# Older calls, in the new manner

def wood_tone(tint):
    """The tints of the older kits were made for a dark painting."""
    return shown(*(c ** 0.5 for c in tint))


def metal_tone(tint):
    k = clamp((sum(tint) / 0.3) ** 0.34 * 0.8, 0.5, 1.7)
    return scaled(METAL, k / 0.8)


OLDER = {"wood_planks": TIMBER, "wall_trim": STONE, "iron": IRON, "rusted_iron": IRON, "tent_cloth": CANVAS, "bark_dead": TIMBER}


def cut(p, size, material, at=(0, 0, 0), rot=(0, 0, 0), tint=(1, 1, 1), shade=None, wear=1.0):
    """Like growth.cut(): a block, a board or a plate, by the name of its older surface."""
    if material == "wall_trim":
        block(p, size, at, rot, None, times(tint, CASTLE), 1, shade=(lambda q: shade(q[2])) if shade else None, wear=wear)
    elif material == "wood_planks":
        board(p, size, at, rot, None, wood_tone(tint), TIMBER, wear)
    elif material == "scorched_wood":
        board(p, size, at, rot, None, tint, material, wear)
    elif material in ("iron", "rusted_iron"):
        block(p, size, at, rot, None, metal_tone(tint) if material == "iron" else RUSTED, 0, False, None, IRON, 0.4, rim=1.2)
    else:
        growth.cut(p, size, material, at, rot, tint, shade, wear)


def round_(p, shape, material, at=(0, 0, 0), rot=(0, 0, 0), tint=(1, 1, 1), shade=None, smooth=False):
    """Like growth.turned(), by the name of its older surface."""
    fresh = OLDER.get(material, material)
    if fresh == TIMBER:
        wood(p, shape, at, rot, wood_tone(tint), None if smooth else 42, None, (lambda q: shade(q[2])) if shade else None)
        return
    if material == "iron":
        tint = metal_tone(tint)
    elif material == "rusted_iron":
        tint = RUSTED
    elif material == "wall_trim":
        tint = times(tint, CASTLE)
    elif material == "tent_cloth":
        tint = shown(*(min(1.5, c * 1.15) for c in tint))
    growth.solid(p, shape, fresh, at, rot, tint, (lambda q: shade(q[2])) if shade else None, None if smooth else 42, growth.own_rng(at, (len(shape[0]),)))


def rails(p, rng, length, posts, lost=(), tint=OAK, high=110, rows=(40, 82)):
    """A fence along Y: split posts with a slanted head, and rails that go through them. One has come down at one end."""
    gap = length / (posts - 1)
    lean = [(rng.uniform(-0.05, 0.05), rng.uniform(-0.04, 0.04)) for _ in range(posts)]
    for i in range(posts):
        y, h = -length / 2 + i * gap, high * rng.uniform(0.94, 1.1)
        a, b = (0, y, -14), (lean[i][0] * h, y + lean[i][1] * h, h)
        timber(p, a, b, 16, rng, tint, 0.86, ends="sawn", steps=2)
        m = (b[0], b[1], h + 1)
        block(p, (17, 19, 5), m, (rng.uniform(-4, 4), 14, rng.uniform(-5, 5)), rng, scaled(tint, 1.15), 0, False, material=TIMBER, rim=1.4)
        for z in rows:
            rivet(p, (-8.5 + lean[i][0] * z, y, z + 3), (-1, 0, 0), 1.9)
        for k in range(2):
            t = rng.uniform(0, math.tau)
            s = rng.uniform(7, 12)
            block(p, (s * 1.4, s, s * 0.9), (math.cos(t) * 13, y + math.sin(t) * 13, 2), (rng.uniform(-20, 20), rng.uniform(-20, 20), rng.uniform(0, 90)), rng, ABBEY, 2, False)
    fallen = rng.randrange((posts - 1) * len(rows)) if rng.random() < 0.7 else -1
    for i in range(posts - 1):
        if i in lost:
            continue
        for k, z in enumerate(rows):
            y = -length / 2 + i * gap
            a, b = (-10, y - 9, z + rng.uniform(-3, 3)), (-10, y + gap + 9, z + rng.uniform(-3, 3))
            if i * len(rows) + k == fallen:
                b = (-26, b[1] - 12, 5)
            timber(p, a, b, 14, rng, tint, 0.5, up=(1, 0, 0), steps=3, ends=rng.choice(("sawn", "sawn", "broken")))


def drawn(count):
    """Draws from the shared generator what `count` older blocks drew, kit.stone() and Part.add(), so that everything after them keeps its place."""
    for _ in range(count * 74):
        random.random()


def paving(p, x0, x1, y0, y1, rng, tone=lambda x, y: 1.0, tint=shown(0.9, 0.9, 0.93), size=(62, 150)):
    """Real flagstones between two corners, of every size and fitted into each other, their upper sides at most half a centimetre over Z = 0:
    some have sunk, some have tipped or split, a few are gone. What lies below them should lie at -5."""
    todo = [(x0, x1, y0, y1)]
    while todo:
        a, b, c, d = todo.pop()
        deep, wide = b - a, d - c
        # Cut across its longer side until it is the size of a stone
        if max(deep, wide) > size[1] or max(deep, wide) > size[0] * 1.5 and rng.random() < 0.72:
            long = max(deep, wide)
            far = clamp(rng.uniform(0.28, 0.72), min(0.5, size[0] * 0.55 / long), 1 - min(0.5, size[0] * 0.55 / long)) * long
            todo += [(a, a + far, c, d), (a + far, b, c, d)] if deep > wide else [(a, b, c, c + far), (a, b, c + far, d)]
            continue
        if rng.random() < 0.012:
            continue
        slab(p, a, b, c, d, 0, rng, scaled(tint, tone((a + b) / 2, (c + d) / 2)), rng.choice((0.5, 0.7, 1.0, 1.0, 1.4, 2.0)))


def loose(p, spots, rng, tint=CASTLE, size=(52, 104)):
    """Flagstones that have come up and lie tipped over their neighbours, with grit around them. They are low enough to walk over."""
    for x, y in spots:
        a, b = rng.uniform(*size), rng.uniform(*size)
        block(p, (a, b, 11), (x, y, 1.5), (rng.uniform(-4, 4), rng.uniform(-4, 4), rng.uniform(-12, 12)), rng, tint, 2, True, foot=False)
        for _ in range(3):
            t, s = rng.uniform(0, math.tau), rng.uniform(6, 15)
            block(p, (s * 1.3, s, s * 0.7), (x + math.cos(t) * a * 0.7, y + math.sin(t) * b * 0.7, s * 0.2), (rng.uniform(-15, 15), rng.uniform(-15, 15), rng.uniform(0, 90)), rng, tint, 2, False, foot=False)
