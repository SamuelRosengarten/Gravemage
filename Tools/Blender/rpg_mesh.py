"""Procedural low-poly geometry in plain Python (no bpy), so that it can be checked without Blender.

Units are centimetres, Z is up and models face +X with their base at Z = 0.
Colours are linear RGB from 0 to 1, stored per vertex.
"""

import math
import random

OUTLINE = (0.006, 0.004, 0.012)


def rotate(point, degrees):
    """Rotates around X, then Y, then Z."""
    x, y, z = point
    rx, ry, rz = (math.radians(a) for a in degrees)
    y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
    x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
    x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
    return (x, y, z)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _normal(a):
    length = math.sqrt(sum(c * c for c in a)) or 1.0
    return (a[0] / length, a[1] / length, a[2] / length)


def to_16_bit(color):
    """Snaps a linear colour to the 32 steps per channel of 16-bit era graphics, stepping in sRGB like the hardware did."""
    result = []
    for c in color:
        c = min(1.0, max(0.0, c))
        srgb = c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
        srgb = round(srgb * 31) / 31
        result.append(srgb / 12.92 if srgb <= 0.04045 else ((srgb + 0.055) / 1.055) ** 2.4)
    return tuple(result)


def times(color, amount):
    return tuple(min(1.0, c * amount) for c in color)


def signed_volume(verts, faces):
    total = 0.0
    for face in faces:
        a = verts[face[0]]
        for i in range(1, len(face) - 1):
            b, c = verts[face[i]], verts[face[i + 1]]
            n = _cross(b, c)
            total += a[0] * n[0] + a[1] * n[1] + a[2] * n[2]
    return total / 6.0


# Primitives. Each returns (verts, faces) of a closed surface.

def _skin(rings):
    """Joins rings of points. A ring with a single point is a tip. Open ends are capped flat."""
    verts, faces, index = [], [], []
    for ring in rings:
        index.append(list(range(len(verts), len(verts) + len(ring))))
        verts.extend(ring)
    for lower, upper in zip(index, index[1:]):
        count = max(len(lower), len(upper))
        for i in range(count):
            j = (i + 1) % count
            if len(lower) == 1:
                faces.append((lower[0], upper[j], upper[i]))
            elif len(upper) == 1:
                faces.append((lower[i], lower[j], upper[0]))
            else:
                faces.append((lower[i], lower[j], upper[j], upper[i]))
    if len(index[0]) > 1:
        faces.append(tuple(reversed(index[0])))
    if len(index[-1]) > 1:
        faces.append(tuple(index[-1]))
    return verts, faces


def lathe(profile, sides=12):
    """Turns (radius, z) pairs around Z."""
    rings = []
    for radius, z in profile:
        if radius <= 1e-4:
            rings.append([(0.0, 0.0, z)])
        else:
            rings.append([(radius * math.cos(math.tau * i / sides), radius * math.sin(math.tau * i / sides), z) for i in range(sides)])
    return _skin(rings)


def ball(rx, ry=None, rz=None, sides=12, rings=7):
    """Ellipsoid centred on the origin."""
    ry = rx if ry is None else ry
    rz = rx if rz is None else rz
    profile = [(math.sin(math.pi * i / rings), -math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    profile[0], profile[-1] = (0.0, -1.0), (0.0, 1.0)
    verts, faces = lathe(profile, sides)
    return [(x * rx, y * ry, z * rz) for x, y, z in verts], faces


def dome(rx, ry, rz, sides=12, rings=4):
    """Upper half of an ellipsoid with a flat bottom at Z = 0."""
    profile = [(0.0, 0.0)] + [(math.cos(math.pi / 2 * i / rings), math.sin(math.pi / 2 * i / rings)) for i in range(rings)] + [(0.0, 1.0)]
    verts, faces = lathe(profile, sides)
    return [(x * rx, y * ry, z * rz) for x, y, z in verts], faces


def cylinder(radius, height, top=None, sides=10, bevel=0.12):
    """Stands on Z = 0. Edges are slightly rounded, so that smooth shading works."""
    top = radius if top is None else top
    b = bevel * min(radius, top, height / 2)
    return lathe([(0, 0), (radius - b, 0), (radius, b), (top, height - b), (top - b, height), (0, height)], sides)


def cone(radius, height, sides=10):
    """Stands on Z = 0."""
    return lathe([(0, 0), (radius * 0.93, 0), (radius, height * 0.05), (0, height)], sides)


def gem(radius, height, sides=6):
    """Crystal standing on Z = 0. Meant for flat shading."""
    return lathe([(0, 0), (radius * 0.75, 0), (radius, height * 0.6), (0, height)], sides)


def box(sx, sy, sz, bevel=0.08):
    """Centred box with cut edges."""
    b = bevel * min(sx, sy, sz)
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    verts, corner = [], {}
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                corner[x, y, z] = len(verts)
                verts += [(x * hx, y * (hy - b), z * (hz - b)), (x * (hx - b), y * hy, z * (hz - b)), (x * (hx - b), y * (hy - b), z * hz)]
    faces = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side in (-1, 1):
            face = []
            for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                key = [0, 0, 0]
                key[axis], key[u], key[v] = side, su, sv
                face.append(corner[tuple(key)] + axis)
            faces.append(tuple(face) if side > 0 else tuple(reversed(face)))
        for su in (-1, 1):
            for sv in (-1, 1):
                low, high = [0, 0, 0], [0, 0, 0]
                low[axis], low[u], low[v] = -1, su, sv
                high[axis], high[u], high[v] = 1, su, sv
                a, c = corner[tuple(low)], corner[tuple(high)]
                face = (a + u, a + v, c + v, c + u)
                faces.append(face if su * sv > 0 else tuple(reversed(face)))
    for (x, y, z), start in corner.items():
        face = (start, start + 1, start + 2)
        faces.append(face if x * y * z > 0 else tuple(reversed(face)))
    return verts, faces


def tube(points, radii, sides=8):
    """Follows a curve: limbs, horns, tails, branches and blades. A radius of 0 makes a tip."""
    rings, side = [], None
    for i, point in enumerate(points):
        before, after = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
        forward = _normal(_sub(after, before))
        if side is None:
            helper = (0.0, 1.0, 0.0) if abs(forward[1]) < 0.9 else (1.0, 0.0, 0.0)
            side = _normal(_cross(helper, forward))
        else:
            dot = sum(a * b for a, b in zip(side, forward))
            side = _normal(tuple(a - b * dot for a, b in zip(side, forward)))
        up = _cross(forward, side)
        if radii[i] <= 1e-4:
            rings.append([tuple(point)])
            continue
        ring = []
        for s in range(sides):
            c, d = radii[i] * math.cos(math.tau * s / sides), radii[i] * math.sin(math.tau * s / sides)
            ring.append(tuple(point[k] + side[k] * c + up[k] * d for k in range(3)))
        rings.append(ring)
    return _skin(rings)


def rock(rx, ry, rz, seed, rough=0.22, sides=9, rings=6):
    """Lumpy stone centred on the origin. Meant for flat shading."""
    verts, faces = ball(rx, ry, rz, sides, rings)
    chance = random.Random(seed)
    result = []
    for x, y, z in verts:
        s = 1.0 + chance.uniform(-rough, rough)
        result.append((x * s, y * s, z * s))
    return result, faces


def blade(width, height, lean=0.0):
    """Leaf or blade of grass, bending along +X."""
    return tube([(0, 0, 0), (lean * 0.3, 0, height * 0.55), (lean, 0, height)], [width, width * 0.8, 0], 3)


def ragged(profile, sides, seed, depth):
    """Hollow-looking cloth turned around Z, from the torn hem (first pair) up. Teeth of the hem rise by up to depth."""
    chance = random.Random(seed)
    rings = [[(0.0, 0.0, profile[0][1] + depth)]]
    for index, (radius, z) in enumerate(profile):
        if radius <= 1e-4:
            rings.append([(0.0, 0.0, z)])
            continue
        ring = []
        for i in range(sides):
            a, r, h = math.tau * i / sides, radius, z
            if index == 0:
                r *= chance.uniform(0.92, 1.08)
                h += depth * (chance.uniform(0.55, 1.0) if i % 2 else chance.uniform(0.0, 0.2))
            ring.append((r * math.cos(a), r * math.sin(a), h))
        rings.append(ring)
    return _skin(rings)


def cloth(rows, seed, tear, wrap=0.3, thickness=2.0, columns=8):
    """Hanging sheet such as a cape. rows are (x, z, half width) from top to bottom, and the last one is torn.

    wrap bends the sides forward (+X), as a share of the width.
    """
    chance = random.Random(seed)
    front, back = [], []
    for index, (x, z, width) in enumerate(rows):
        for j in range(columns + 1):
            t = 2.0 * j / columns - 1.0
            fold = (1.6 if j % 2 else -1.6) * index / len(rows)
            height = z
            if index == len(rows) - 1:
                height += tear * (chance.uniform(0.5, 1.0) if j % 2 else chance.uniform(0.0, 0.25))
            point = (x + wrap * width * t * t + fold, width * t, height)
            front.append(point)
            back.append((point[0] - thickness, point[1], point[2]))
    count, total = columns + 1, len(front)
    faces = []
    for i in range(len(rows) - 1):
        for j in range(columns):
            a, b, c, d = i * count + j, i * count + j + 1, (i + 1) * count + j + 1, (i + 1) * count + j
            faces += [(a, d, c, b), (a + total, b + total, c + total, d + total)]
        left, right = i * count, i * count + columns
        faces += [(left, left + total, left + count + total, left + count), (right, right + count, right + count + total, right + total)]
    last = (len(rows) - 1) * count
    for j in range(columns):
        faces += [(j, j + 1, j + 1 + total, j + total), (last + j, last + j + total, last + j + 1 + total, last + j + 1)]
    return front + back, faces


def sword(length, width, thickness, seed, notch=0.25, sides=4):
    """Battered blade along +X with its edges up and down."""
    chance = random.Random(seed)
    steps = 6
    points = [(length * i / steps, 0.0, 0.0) for i in range(steps + 1)]
    radii = [width / 2 * (1.0 - (chance.uniform(0.0, notch) if i % 2 else 0.0)) * (1.0 if i < steps - 1 else 0.75) for i in range(steps)] + [0.0]
    verts, faces = tube(points, radii, sides)
    return [(x, y * thickness / width, z) for x, y, z in verts], faces


class Model:
    """Coloured parts with rigid bone weights. Props simply have no bones."""

    def __init__(self, name):
        self.name = name
        self.verts = []
        self.colors = []
        self.weights = []
        self.faces = []
        self.glow = []
        self.smooth = []
        self.bones = []
        self.colliders = []
        self.painted = []
        self.outline_start = None
        # The model before paint splits it: (verts, faces, glow, weights). Enough for the outline and for measuring poses.
        self.coarse = None

    def bone(self, name, head, parent=None):
        self.bones.append((name, tuple(float(c) for c in head), parent))

    def add(self, shape, color, at=(0, 0, 0), rot=(0, 0, 0), bone=None, glow=False, smooth=True, top=None, shade=0.72):
        """Adds a primitive, turned by rot degrees and moved to at.

        Colour runs from color * shade at the bottom of the part to top (or color) at its top, which reads as soft occlusion.
        """
        verts, faces = shape
        moved = [tuple(a + b for a, b in zip(rotate(v, rot), at)) for v in verts]
        if signed_volume(moved, faces) < 0:
            faces = [tuple(reversed(f)) for f in faces]
        low = min(v[2] for v in moved)
        span = max(max(v[2] for v in moved) - low, 1e-6)
        dark = color if glow else tuple(c * shade for c in color)
        light = top or color
        offset = len(self.verts)
        self.verts += moved
        for v in moved:
            t = (v[2] - low) / span
            self.colors.append(tuple(min(1.0, max(0.0, a + (b - a) * t)) for a, b in zip(dark, light)))
        self.weights += [bone] * len(moved)
        self.faces += [tuple(i + offset for i in f) for f in faces]
        self.glow += [glow] * len(faces)
        self.smooth += [smooth] * len(faces)

    def pair(self, shape, color, at, rot=(0, 0, 0), bone=None, **options):
        """Adds a part on the left (+Y) and its mirror image on the right. '{}' in bone becomes l or r."""
        verts, faces = shape
        mirrored = ([(x, -y, z) for x, y, z in verts], faces)
        self.add(shape, color, at, rot, bone.format("l") if bone else None, **options)
        self.add(mirrored, color, (at[0], -at[1], at[2]), (-rot[0], rot[1], -rot[2]), bone.format("r") if bone else None, **options)

    def collide(self, at, size):
        """Box that blocks movement. Only blocking props have any."""
        self.colliders.append((tuple(at), tuple(size)))

    def bounds(self):
        return tuple(min(v[k] for v in self.verts) for k in range(3)), tuple(max(v[k] for v in self.verts) for k in range(3))

    def fit_height(self, height):
        """Puts the feet at Z = 0 and scales everything, bones included, to the wanted height."""
        low, high = self.bounds()
        scale = height / (high[2] - low[2])
        self.verts = [(x * scale, y * scale, (z - low[2]) * scale) for x, y, z in self.verts]
        self.bones = [(n, (h[0] * scale, h[1] * scale, max(0.0, (h[2] - low[2]) * scale) if p else 0.0), p) for n, h, p in self.bones]

    def _smooth_normals(self):
        """Normals per vertex. Parts share no vertices, so edges between parts stay hard."""
        total = [[0.0, 0.0, 0.0] for _ in self.verts]
        flat = []
        for face in self.faces:
            a = self.verts[face[0]]
            n = [0.0, 0.0, 0.0]
            for i in range(1, len(face) - 1):
                c = _cross(_sub(self.verts[face[i]], a), _sub(self.verts[face[i + 1]], a))
                n = [n[k] + c[k] for k in range(3)]
            flat.append(_normal(n))
            for v in face:
                for k in range(3):
                    total[v][k] += n[k]
        return [_normal(n) for n in total], flat

    def paint(self, detail, noise=0.28, ground=1.0, shine=1.0):
        """Bakes the look of 16-bit sprites into flat face colours: banded light, dithered edges, cool shadows and a rim.

        detail is the largest cell in cm. Bigger faces are split first, so that the bands follow the form. 0 splits nothing.
        noise is the strength of the dither, ground the brightness at the feet compared to the head.
        shine scales glowing colours. Bright ones lose their hue once the material makes them emissive.
        The light comes mostly from above, because characters and props turn while the camera and the sun do not.
        """
        self.coarse = (self.verts, self.faces, self.glow, self.weights)
        normals, flat = self._smooth_normals()
        verts, colors, weights = list(self.verts), list(self.colors), list(self.weights)
        faces, glow, smooth, painted = [], [], [], []
        height = max(v[2] for v in self.verts) or 1.0

        def split(face, source):
            size = max(math.dist(verts[a], verts[b]) for a, b in zip(face, face[1:] + face[:1]))
            if not detail or size <= detail or len(face) > 6 or self.glow[source]:
                return [face]
            count = len(face)

            def middle(items):
                verts.append(tuple(sum(verts[i][k] for i in items) / len(items) for k in range(3)))
                colors.append(tuple(sum(colors[i][k] for i in items) / len(items) for k in range(3)))
                normals.append(_normal(tuple(sum(normals[i][k] for i in items) for k in range(3))))
                weights.append(weights[items[0]])
                return len(verts) - 1

            centre = middle(face)
            edges = [middle((face[i], face[(i + 1) % count])) for i in range(count)]
            return [part for i in range(count) for part in split((face[i], edges[i], centre, edges[i - 1]), source)]

        for source, original in enumerate(self.faces):
            for face in split(original, source):
                n = _normal(tuple(sum(normals[v][k] for v in face) for k in range(3))) if self.smooth[source] else flat[source]
                base = tuple(sum(colors[v][k] for v in face) / len(face) for k in range(3))
                centre = tuple(sum(verts[v][k] for v in face) / len(face) for k in range(3))
                faces.append(face)
                glow.append(self.glow[source])
                smooth.append(self.smooth[source])
                painted.append(to_16_bit(times(base, shine) if self.glow[source] else self._shade(base, n, centre, height, detail, noise, ground)))
        self.verts, self.colors, self.weights = verts, colors, weights
        self.faces, self.glow, self.smooth, self.painted = faces, glow, smooth, painted

    @staticmethod
    def _shade(base, normal, centre, height, detail, noise, ground):
        # Multiplier per band, from deep shadow to highlight. Shadows drift to violet, lights to warm yellow.
        ramp = ((0.14, 0.09, 0.27), (0.32, 0.25, 0.44), (0.62, 0.57, 0.66), (0.98, 0.94, 0.86), (1.5, 1.38, 1.05))
        light = 0.5 + 0.5 * (normal[0] * 0.38 + normal[1] * -0.22 + normal[2] * 0.9)
        light = light * 0.88 + 0.08 * (centre[2] / height)
        if detail:
            # A stable pseudo-random step per cell breaks up the bands, like hand-placed clusters of pixels.
            cell = tuple(int(math.floor(c / detail)) for c in centre)
            light += (((cell[0] * 73856093) ^ (cell[1] * 19349663) ^ (cell[2] * 83492791)) % 101 / 100 - 0.5) * noise
        band = ramp[min(4, max(0, int(light * 5)))]
        # Darker towards the ground, so that heads and chests carry the contrast.
        depth = ground + (1.0 - ground) * min(1.0, centre[2] / height * 1.4)
        color = [c * m * depth for c, m in zip(base, band)]
        # Cool light from behind and below separates the silhouette from the ground.
        rim = max(0.0, -normal[0] * 0.75 - normal[2] * 0.35 - 0.45)
        return tuple(c + rim * r for c, r in zip(color, (0.05, 0.16, 0.26)))

    def outline(self, thickness):
        """Dark shell around the model, wound inside out: only its far side is drawn, which leaves a line around the silhouette."""
        verts, faces, glow, weights = self.coarse
        normals = [[0.0, 0.0, 0.0] for _ in verts]
        for face in faces:
            for i, v in enumerate(face):
                n = _normal(_cross(_sub(verts[face[(i + 1) % len(face)]], verts[v]), _sub(verts[face[i - 1]], verts[v])))
                normals[v] = [normals[v][k] + n[k] for k in range(3)]
        offset = len(self.verts)
        for v, n in zip(verts, normals):
            n = _normal(n)
            self.verts.append(tuple(v[k] + n[k] * thickness for k in range(3)))
        self.outline_start = len(self.faces)
        self.colors += [OUTLINE] * len(verts)
        self.weights += weights
        for face, shines in zip(faces, glow):
            if not shines:
                self.faces.append(tuple(v + offset for v in reversed(face)))
                self.glow.append(False)
                self.smooth.append(True)
                self.painted.append(OUTLINE)

    def face_color(self, index):
        """One flat colour per face. Only available after paint."""
        return self.painted[index]

    def subset(self, without_bones):
        """Vertices only, leaving out some bones. Used to measure poses."""
        result = Model(self.name)
        result.bones = self.bones
        verts, weights = (self.coarse[0], self.coarse[3]) if self.coarse else (self.verts, self.weights)
        kept = [(v, w) for v, w in zip(verts, weights) if w not in without_bones]
        result.verts = [v for v, _ in kept]
        result.weights = [w for _, w in kept]
        return result

    def triangles(self):
        return sum(len(f) - 2 for f in self.faces)

    def validate(self):
        """Raises ValueError with a readable reason if the model would export badly."""
        if not self.faces:
            raise ValueError(f"{self.name}: empty mesh")
        for v in self.verts:
            if not all(math.isfinite(c) for c in v):
                raise ValueError(f"{self.name}: a vertex is not finite")
        names = [b[0] for b in self.bones]
        if len(names) != len(set(names)):
            raise ValueError(f"{self.name}: duplicate bone")
        for index, (bone, _, parent) in enumerate(self.bones):
            if parent is not None and parent not in names[:index]:
                raise ValueError(f"{self.name}: bone {bone} comes before its parent {parent}")
        if names:
            for bone in set(self.weights):
                if bone not in names:
                    raise ValueError(f"{self.name}: a part uses the unknown bone {bone}")
