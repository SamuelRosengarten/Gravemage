"""Sculpted characters for the Red Courtyard: shapes with more form than rpg_mesh has, soft weights, and baked paint.

A Figure is a Model with three differences:
- a part can follow several bones at once, so that capes, robes and joints bend;
- it knows what every part is made of, and paint() bakes form light, occlusion, worn edges, dirt and blood for it;
- colours are stored per corner, so that shading flows over a surface while the borders between parts stay hard.

No bpy. Needs numpy, which Blender brings along.
"""

import math
import random

import numpy as np

from rpg_mesh import OUTLINE, Model, _cross, _normal, _sub, rotate, signed_volume, to_16_bit

# How light runs over a material, from the deepest shadow to the brightest light. The night of the courtyard adds its own
# shadows, so none of these goes near black.
RAMPS = {
    "metal": (0.28, 0.46, 0.80, 1.18, 1.65),
    "cloth": (0.30, 0.50, 0.80, 1.12, 1.45),
    "bone": (0.40, 0.62, 0.90, 1.10, 1.25),
    "flesh": (0.36, 0.60, 0.92, 1.25, 1.75),
    "skin": (0.45, 0.66, 0.90, 1.15, 1.40),
    "void": (0.8, 0.9, 1.0, 1.1, 1.2),
}
WORN, RUSTED = (0.44, 0.45, 0.53), (0.17, 0.07, 0.035)
FRESH_BLOOD, DRY_BLOOD = (0.36, 0.006, 0.010), (0.15, 0.008, 0.010)


def mix(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


# Shapes. Each returns (verts, faces) of a closed surface, like those of rpg_mesh.

def loft(sections, sides=12, square=0.0, phase=0.0):
    """Skin over stacked cross sections (x, y, z, radius along x, radius along y). square makes them boxier. Zero radii close it."""
    verts, faces, rings = [], [], []
    for x, y, z, rx, ry in sections:
        if rx <= 1e-4 and ry <= 1e-4:
            rings.append([len(verts)])
            verts.append((x, y, z))
            continue
        ring = []
        for i in range(sides):
            a = math.tau * (i + phase) / sides
            c, s = math.cos(a), math.sin(a)
            power = 1.0 - 0.5 * square
            ring.append(len(verts))
            verts.append((x + rx * math.copysign(abs(c) ** power, c), y + ry * math.copysign(abs(s) ** power, s), z))
        rings.append(ring)
    return verts, _join(rings)


def _join(rings):
    faces = []
    for low, high in zip(rings, rings[1:]):
        count = max(len(low), len(high))
        for i in range(count):
            j = (i + 1) % count
            if len(low) == 1 and len(high) == 1:
                continue
            if len(low) == 1:
                faces.append((low[0], high[j], high[i]))
            elif len(high) == 1:
                faces.append((low[i], low[j], high[0]))
            else:
                faces.append((low[i], low[j], high[j], high[i]))
    if len(rings[0]) > 1:
        faces.append(tuple(reversed(rings[0])))
    if len(rings[-1]) > 1:
        faces.append(tuple(rings[-1]))
    return faces


def limb(points, radii, sides=8, flat=1.0):
    """Tube through points with flat < 1 squeezing it from the sides. Unlike rpg_mesh.tube its ends are rounded."""
    path, sizes = [], []
    for i, (p, r) in enumerate(zip(points, radii)):
        if i in (0, len(points) - 1) and r > 0.5:
            q = points[1] if i == 0 else points[-2]
            out = _normal(_sub(p, q))
            tip = tuple(p[k] + out[k] * r * 0.55 for k in range(3))
            ends = [(tip, r * 0.55), (p, r)]
            for at, size in ends if i == 0 else reversed(ends):
                path.append(at)
                sizes.append(size)
        else:
            path.append(p)
            sizes.append(r)
    rings, verts, side = [], [], None
    for i, point in enumerate(path):
        forward = _normal(_sub(path[min(len(path) - 1, i + 1)], path[max(0, i - 1)]))
        if side is None:
            side = _normal(_cross((0.0, 1.0, 0.0) if abs(forward[1]) < 0.9 else (1.0, 0.0, 0.0), forward))
        else:
            dot = sum(a * b for a, b in zip(side, forward))
            side = _normal(tuple(a - b * dot for a, b in zip(side, forward)))
        up = _cross(forward, side)
        if sizes[i] <= 1e-4:
            rings.append([len(verts)])
            verts.append(tuple(point))
            continue
        ring = []
        for s in range(sides):
            c, d = sizes[i] * math.cos(math.tau * s / sides), sizes[i] * flat * math.sin(math.tau * s / sides)
            ring.append(len(verts))
            verts.append(tuple(point[k] + side[k] * c + up[k] * d for k in range(3)))
        rings.append(ring)
    return verts, _join(rings)


def sheet(grid, thick):
    """Cloth or thin plate over a grid of points (rows of columns). thick may be a number or a function of (row, column)."""
    rows, columns = len(grid), len(grid[0])
    normals = [[None] * columns for _ in range(rows)]
    for i in range(rows):
        for j in range(columns):
            down = _sub(grid[min(rows - 1, i + 1)][j], grid[max(0, i - 1)][j])
            along = _sub(grid[i][min(columns - 1, j + 1)], grid[i][max(0, j - 1)])
            normals[i][j] = _normal(_cross(down, along))
    front, back = [], []
    for i in range(rows):
        for j in range(columns):
            half = (thick(i, j) if callable(thick) else thick) / 2
            p, n = grid[i][j], normals[i][j]
            front.append(tuple(p[k] + n[k] * half for k in range(3)))
            back.append(tuple(p[k] - n[k] * half for k in range(3)))
    total, faces = rows * columns, []
    for i in range(rows - 1):
        for j in range(columns - 1):
            a, b, c, d = i * columns + j, i * columns + j + 1, (i + 1) * columns + j + 1, (i + 1) * columns + j
            faces += [(a, d, c, b), (a + total, b + total, c + total, d + total)]
        left, right = i * columns, i * columns + columns - 1
        faces += [(left, left + total, left + columns + total, left + columns), (right, right + columns, right + columns + total, right + total)]
    last = (rows - 1) * columns
    for j in range(columns - 1):
        faces += [(j, j + 1, j + 1 + total, j + total), (last + j, last + j + total, last + j + 1 + total, last + j + 1)]
    return front + back, faces


def cape(rows, seed, tear=0.0, columns=10, folds=2.0, wrap=0.3, thick=2.2, holes=()):
    """Hanging cloth. rows are (x, z, half width) from top to bottom. Folds deepen towards the torn hem.

    tear is how far the teeth of the hem rise. wrap bends the sides forward, as a share of the half width.
    """
    chance = random.Random(seed)
    phase = chance.uniform(0, 6)
    grid = []
    for i, (x, z, width) in enumerate(rows):
        depth = i / max(1, len(rows) - 1)
        row = []
        for j in range(columns + 1):
            t = 2.0 * j / columns - 1.0
            fold = folds * (0.35 + depth) * math.sin(j * 2.2 + phase) * (1.0 if 0 < j < columns else 0.3)
            height = z
            if i == len(rows) - 1 and tear:
                height += tear * (chance.uniform(0.55, 1.0) if j % 2 else chance.uniform(0.0, 0.3))
            row.append((x + wrap * width * t * t - fold, width * t, height))
        grid.append(row)
    return sheet(grid, thick)


def skirt(rows, seed, tear=0.0, sides=14, folds=0.08, start=0.0, end=math.tau, thick=2.0):
    """Cloth around the body, open if start and end leave a gap. rows are (radius x, radius y, z) or with a leading (x, ...)."""
    chance = random.Random(seed)
    whole = end - start > math.tau - 1e-3
    grid = []
    for i, row in enumerate(rows):
        x, rx, ry, z = row if len(row) == 4 else (0.0, *row)
        depth = i / max(1, len(rows) - 1)
        line = []
        for j in range(sides + 1):
            a = start + (end - start) * j / sides
            r = 1.0 + folds * depth * (1 if j % 2 else -1)
            h = z
            if i == len(rows) - 1 and tear:
                h += tear * (chance.uniform(0.55, 1.0) if j % 2 else chance.uniform(0.0, 0.3))
            line.append((x + rx * r * math.cos(a), ry * r * math.sin(a), h))
        if whole:
            line[-1] = line[0]
        grid.append(line)
    return sheet(grid, thick)


def slab(outline, thick, bulge=0.0, inset=0.8):
    """Plate cut from a sheet, in the YZ plane and facing +X, with a bevelled rim. bulge pushes its middle forward."""
    count = len(outline)
    cy, cz = sum(p[0] for p in outline) / count, sum(p[1] for p in outline) / count
    inner = [(cy + (y - cy) * inset, cz + (z - cz) * inset) for y, z in outline]
    reach = max(math.hypot(y - cy, z - cz) for y, z in outline)
    dome = lambda y, z: bulge * (1 - (math.hypot(y - cy, z - cz) / reach) ** 2)
    verts = [(dome(y, z) - thick / 2, y, z) for y, z in outline] + [(dome(y, z) + thick / 2, y, z) for y, z in inner]
    verts += [(bulge + thick / 2, cy, cz), (bulge - thick / 2, cy, cz)]
    faces = []
    for i in range(count):
        j = (i + 1) % count
        faces += [(i, j, count + j, count + i), (count + i, count + j, 2 * count), (j, i, 2 * count + 1)]
    return verts, faces


def hoop(inner, outer, low, high, sides=12):
    """Flat ring around Z, open in the middle."""
    verts, faces = [], []
    for i in range(sides):
        c, s = math.cos(math.tau * i / sides), math.sin(math.tau * i / sides)
        verts += [(r * c, r * s, z) for r, z in ((inner, low), (outer, low), (outer, high), (inner, high))]
    for i in range(sides):
        a, b = i * 4, (i + 1) % sides * 4
        faces += [(a + k, b + k, b + (k + 1) % 4, a + (k + 1) % 4) for k in range(4)]
    return verts, faces


def edge_blade(profile, thick, ridge=0.35, notches=(), seed=0):
    """Blade along +X, flat in the XZ plane. profile is (x, low z, high z). notches are (x, side, depth) chips in the edge."""
    points = []
    for x, low, high in profile:
        points.append([x, low, high])
    for x, side, depth in notches:
        at = min(range(len(points) - 1), key=lambda i: abs((points[i][0] + points[i + 1][0]) / 2 - x))
        (x0, l0, h0), (x1, l1, h1) = points[at], points[at + 1]
        t = min(0.9, max(0.1, (x - x0) / (x1 - x0)))
        low, high = l0 + (l1 - l0) * t, h0 + (h1 - h0) * t
        points.insert(at + 1, [x, low + depth if side < 0 else low, high - depth if side > 0 else high])
    verts, rings = [], []
    for x, low, high in points:
        if high - low < 0.05:
            rings.append([len(verts)])
            verts.append((x, 0.0, (low + high) / 2))
            continue
        middle, half = (low + high) / 2, thick / 2
        a, b = middle - (high - low) * ridge / 2, middle + (high - low) * ridge / 2
        rings.append(list(range(len(verts), len(verts) + 6)))
        verts += [(x, 0.0, low), (x, half, a), (x, half, b), (x, 0.0, high), (x, -half, b), (x, -half, a)]
    return verts, _join(rings)


def spike(radius, height, bend=0.0, sides=5):
    """Curved thorn on Z = 0, leaning towards +X by bend at its tip."""
    points = [(bend * (t ** 2), 0.0, height * t) for t in (0.0, 0.35, 0.7, 1.0)]
    return limb(points, [radius, radius * 0.75, radius * 0.4, 0.0], sides)


def smooth_step(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# Weights. Each returns a function from a point to ((bone, share), ...).

def share(*pairs):
    total = sum(w for _, w in pairs) or 1.0
    return tuple((b, w / total) for b, w in pairs if w / total > 0.01)


def along(bones, stops, axis=2):
    """Runs through a chain of bones: bones[i] rules at stops[i], with soft steps between them."""
    def weigh(p):
        v = p[axis]
        if (v - stops[0]) * (stops[-1] - stops[0]) <= 0:
            return ((bones[0], 1.0),)
        for (a, sa), (b, sb) in zip(zip(bones, stops), zip(bones[1:], stops[1:])):
            if (v - sa) * (v - sb) <= 0 and sa != sb:
                t = smooth_step(0, 1, (v - sa) / (sb - sa))
                return share((a, 1 - t), (b, t))
        return ((bones[-1], 1.0),)
    return weigh


def around_legs(top, bottom, amount=0.75, base="hips"):
    """Skirts and robes: the hem goes with the nearer leg, the waist with the hips."""
    def weigh(p):
        t = smooth_step(top, bottom, p[2]) * amount
        left = smooth_step(-9, 9, p[1])
        return share((base, 1 - t), ("leg_l", t * left), ("leg_r", t * (1 - left)))
    return weigh


class Figure(Model):
    """See the top of the file. Built in its own units; finish() scales it to its height in the game."""

    def __init__(self, name):
        super().__init__(name)
        self.parts = []
        self.part = []
        self.corners = None
        self.stains = []
        # Chains of bones that swing on their own: name, bones from the root to the end, the free end, and how they hang.
        self.chains = []
        self.unit = 1.0

    def add(self, shape, color, at=(0, 0, 0), rot=(0, 0, 0), bone=None, glow=False, smooth=True, kind="cloth", pattern=None,
            cell=None, wear=None, dirt=1.0, ink=1.0, rust=None):
        """bone is a name or a function from a point to shares of bones, see above.

        pattern(x, y, z, colour) repaints single faces, for trims and signs. cell is the largest face in cm. wear is how much the
        edges are rubbed bright. dirt scales the darkening towards the ground, ink the occlusion, rust the brown patches on metal.
        """
        verts, faces = shape
        moved = [tuple(a + b for a, b in zip(rotate(v, rot), at)) for v in verts]
        if signed_volume(moved, faces) < 0:
            faces = [tuple(reversed(f)) for f in faces]
        offset, index = len(self.verts), len(self.parts)
        self.parts.append(dict(color=color, kind=kind, pattern=pattern, cell=cell, dirt=dirt, ink=ink, rust=rust if rust is not None else 0.6 if kind == "metal" else 0.0,
                               wear=wear if wear is not None else {"metal": 0.8, "bone": 0.3}.get(kind, 0.0)))
        self.verts += moved
        self.colors += [color] * len(moved)
        weights = [bone(v) for v in moved] if callable(bone) else [bone] * len(moved)
        self.weights += [w[0][0] if not isinstance(w, str) and len(w) == 1 else w for w in weights]
        self.faces += [tuple(i + offset for i in f) for f in faces]
        self.glow += [glow] * len(faces)
        self.smooth += [smooth] * len(faces)
        self.part += [index] * len(faces)

    def pair(self, shape, color, at=(0, 0, 0), rot=(0, 0, 0), bone=None, **options):
        verts, faces = shape
        mirrored = ([(x, -y, z) for x, y, z in verts], faces)
        name = bone if bone is None or callable(bone) else bone.format("l")
        other = bone if bone is None or callable(bone) else bone.format("r")
        self.add(shape, color, at, rot, name, **options)
        self.add(mirrored, color, (at[0], -at[1], at[2]), (-rot[0], rot[1], -rot[2]), other, **options)

    def blood(self, at, radius, amount=1.0):
        """Spatters everything within radius."""
        self.stains.append((tuple(at), radius, amount))

    def chain(self, bones, tip, stiff=0.25, drag=1.0, behind=None):
        self.chains.append(dict(bones=list(bones), tip=tuple(tip), stiff=stiff, drag=drag, behind=behind))

    def finish(self, scale):
        """Scales everything to the size it has in the game, with the soles at Z = 0."""
        self.unit = scale
        size = lambda p: tuple(c * scale for c in p)
        self.verts = [size(v) for v in self.verts]
        self.bones = [(n, size(h), p) for n, h, p in self.bones]
        self.stains = [(size(a), r * scale, k) for a, r, k in self.stains]
        for item in self.chains:
            item["tip"] = size(item["tip"])
        for part in self.parts:
            if part["cell"]:
                part["cell"] *= scale
            if part["pattern"]:
                part["pattern"] = (lambda f: lambda x, y, z, c: f(x / scale, y / scale, z / scale, c))(part["pattern"])

    def mix_weights(self, indices):
        total = {}
        for i in indices:
            weight = self._weights[i]
            for bone, amount in ((weight, 1.0),) if isinstance(weight, str) else weight:
                total[bone] = total.get(bone, 0.0) + amount / len(indices)
        if len(total) == 1:
            return next(iter(total))
        best = sorted(total.items(), key=lambda pair: -pair[1])[:4]
        return share(*best)

    def paint(self, cell, seed=1):
        """Splits faces larger than cell and bakes the light into their corners."""
        self.coarse = (list(self.verts), list(self.faces), list(self.glow), list(self.weights))
        coarse_normals, _ = self._smooth_normals()
        height = max(v[2] for v in self.verts)
        edges = self._worn_edges()
        self.hidden = self._hidden_faces(height)
        verts, normals = list(self.verts), list(coarse_normals)
        self._weights = list(self.weights)
        faces, glow, smooth, part = [], [], [], []
        cache = {}

        def middle(items):
            key = tuple(sorted(items))
            if key not in cache:
                verts.append(tuple(sum(verts[i][k] for i in items) / len(items) for k in range(3)))
                normals.append(_normal(tuple(sum(normals[i][k] for i in items) for k in range(3))))
                self._weights.append(self.mix_weights(items))
                cache[key] = len(verts) - 1
            return cache[key]

        def split(face, limit):
            """Halves the longest sides, so that long thin parts stay cheap. Both sides of an edge agree on where to cut it."""
            lengths = [math.dist(verts[a], verts[b]) for a, b in zip(face, face[1:] + face[:1])]
            if max(lengths) <= limit or len(face) > 4:
                return [face]
            if len(face) == 4:
                a, b, c, d = face
                if max(lengths[0], lengths[2]) >= max(lengths[1], lengths[3]):
                    m, n = middle((a, b)), middle((c, d))
                    halves = [(a, m, n, d), (m, b, c, n)]
                else:
                    m, n = middle((b, c)), middle((d, a))
                    halves = [(a, b, m, n), (n, m, c, d)]
            else:
                i = lengths.index(max(lengths))
                a, b, c = face[i], face[(i + 1) % 3], face[(i + 2) % 3]
                m = middle((a, b))
                halves = [(a, m, c), (m, b, c)]
            return [piece for half in halves for piece in split(half, limit)]

        for source, face in enumerate(self.faces):
            info = self.parts[self.part[source]]
            # Nobody sees the inside of a breastplate well enough to paint it.
            for piece in split(tuple(face), (info["cell"] or cell) * (3 if self.hidden[source] else 1)) if not self.glow[source] else [tuple(face)]:
                faces.append(piece)
                glow.append(self.glow[source])
                smooth.append(self.smooth[source])
                part.append(self.part[source])

        self.verts, self.weights, self.faces, self.glow, self.smooth, self.part = verts, self._weights, faces, glow, smooth, part
        self.colors = [(0.0, 0.0, 0.0)] * len(verts)
        self._bake(np.array(verts), np.array(normals), edges, height, cell, seed)

    def _hidden_faces(self, height):
        """Faces that see next to nothing of the sky: linings, and what lies under other parts."""
        points = np.array(self.verts)
        centres = np.array([points[list(f)].mean(axis=0) for f in self.faces])
        normals = np.zeros_like(centres)
        spots = [points, centres]
        for f, face in enumerate(self.faces):
            ring = points[list(face)]
            normals[f] = np.cross(ring, np.roll(ring, -1, axis=0)).sum(axis=0)
            size = np.linalg.norm(ring - centres[f], axis=1).max()
            steps = int(size / max(1.8, height / 75)) + 1
            for k in range(1, steps + 1):
                spots.append(centres[f] + (ring - centres[f]) * k / (steps + 1))
                spots.append(centres[f] + ((ring + np.roll(ring, -1, axis=0)) / 2 - centres[f]) * k / (steps + 1))
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
        return self._occlusion(centres, normals, np.concatenate(spots), height) < 0.42

    def _worn_edges(self):
        """Per part: the segments where two faces meet at a sharp outward angle."""
        sides = {}
        for f, face in enumerate(self.faces):
            n = _normal(_cross(_sub(self.verts[face[1]], self.verts[face[0]]), _sub(self.verts[face[2]], self.verts[face[0]])))
            centre = tuple(sum(self.verts[v][k] for v in face) / len(face) for k in range(3))
            for a, b in zip(face, face[1:] + face[:1]):
                sides.setdefault((min(a, b), max(a, b)), []).append((f, n, centre))
        result = {}
        for (a, b), pair in sides.items():
            if len(pair) != 2 or not self.parts[self.part[pair[0][0]]]["wear"]:
                continue
            (f, n, c), (_, n2, c2) = pair
            if sum(p * q for p, q in zip(n, n2)) < 0.62 and sum(p * q for p, q in zip(n, _sub(c2, c))) < 0:
                result.setdefault(self.part[f], []).append((self.verts[a], self.verts[b]))
        return result

    def _occlusion(self, points, normals, spots, height):
        """Share of the sky that each point sees, marched through a grid of voxels."""
        size = max(1.8, height / 75)
        low = points.min(axis=0) - size * 9
        shape = np.ceil((points.max(axis=0) + size * 9 - low) / size).astype(int) + 1
        filled = np.zeros(shape, bool)
        cells = ((spots - low) / size).astype(int)
        filled[cells[:, 0], cells[:, 1], cells[:, 2]] = True
        count = 26
        k = np.arange(count) + 0.5
        polar, turn = np.arccos(1 - 2 * k / count), math.pi * (1 + 5 ** 0.5) * k
        rays = np.stack([np.cos(turn) * np.sin(polar), np.sin(turn) * np.sin(polar), np.cos(polar)], axis=1)
        open_sky, total = np.zeros(len(points)), np.zeros(len(points))
        start = points + normals * size * 1.7
        for ray in rays:
            # Light from above counts more than light from the floor.
            weight = np.clip(normals @ ray, 0, None) * (1.0 + 0.6 * ray[2])
            free = np.ones(len(points))
            for step in range(6):
                at = ((start + ray * size * (0.4 + step * 1.25) - low) / size).astype(int)
                hit = filled[at[:, 0], at[:, 1], at[:, 2]]
                free = np.where(hit, np.minimum(free, step / 7), free)
            open_sky += weight * free
            total += weight
        return open_sky / np.maximum(total, 1e-6)

    def _bake(self, points, normals, edges, height, cell, seed):
        rng = np.random.default_rng(seed)
        # Every face adds a few points, so that thin and large parts both fill their voxels.
        spots = [points]
        by_size = {}
        for f, face in enumerate(self.faces):
            if not self.glow[f]:
                by_size.setdefault(len(face), []).append(face)
        for count, group in by_size.items():
            corners = points[np.array(group)]
            centre = corners.mean(axis=1)
            spots.append(centre)
            for i in range(count):
                spots += [(corners[:, i] + centre) / 2, (corners[:, i] + corners[:, (i + 1) % count]) / 2]
        sky = self._occlusion(points, normals, np.concatenate(spots), height)
        sky = np.clip((sky - 0.18) / 0.62, 0, 1)

        light = normals @ (np.array([0.22, -0.10, 0.94]) / np.linalg.norm([0.22, -0.10, 0.94]))
        light = 0.5 + 0.5 * light
        # Slow noise for grime and blood, fast noise against flat areas. Both hang on the point, so that neighbours agree.
        def noise(scale, offset):
            p = points / scale + offset
            return (np.sin(p[:, 0] * 1.7 + 2.1 * np.sin(p[:, 1] * 1.3)) + np.sin(p[:, 1] * 2.3 + 1.7 * np.sin(p[:, 2] * 1.1)) + np.sin(p[:, 2] * 1.9 + 2.3 * np.sin(p[:, 0] * 0.9))) / 3
        unit = height / 138
        slow, fast = noise(9 * unit, 1.3), noise(3.1 * unit, 7.7)

        stain = np.zeros(len(points))
        for at, radius, amount in self.stains:
            near = np.clip(1.25 - np.linalg.norm(points - np.array(at), axis=1) / radius, 0, 1)
            stain = np.maximum(stain, amount * (near + 0.55 * near ** 0.5 * noise(4.5 * unit, 3.1)))

        rubbed = np.zeros(len(points))
        members = {}
        for f, face in enumerate(self.faces):
            members.setdefault(self.part[f], set()).update(face)
        for index, segments in edges.items():
            ids = np.array(sorted(members[index]))
            a, b = np.array([s[0] for s in segments]), np.array([s[1] for s in segments])
            span = b - a
            t = np.einsum("pk,sk->ps", points[ids], span) - np.einsum("sk,sk->s", a, span)
            t = np.clip(t / np.maximum(np.einsum("sk,sk->s", span, span), 1e-9), 0, 1)
            nearest = np.linalg.norm(points[ids][:, None] - (a[None] + t[..., None] * span[None]), axis=2).min(axis=1)
            rubbed[ids] = np.clip(1 - nearest / (1.7 * unit), 0, 1) * self.parts[index]["wear"]
        rubbed *= np.clip(0.75 + 0.7 * slow, 0.15, 1)

        self.painted, self.corners = [], []
        flat_light = lambda n: 0.5 + 0.5 * (n[0] * 0.227 - n[1] * 0.103 + n[2] * 0.968)
        for f, face in enumerate(self.faces):
            info = self.parts[self.part[f]]
            color = info["color"]
            centre = points[list(face)].mean(axis=0)
            if info["pattern"]:
                color = info["pattern"](*centre, color) or color
            if self.glow[f]:
                value = to_16_bit(tuple(c * 0.45 for c in color))
                self.painted.append(value)
                self.corners.append([value] * len(face))
                continue
            ramp = RAMPS[info["kind"]]
            n = None
            if not self.smooth[f]:
                a, b, c = (points[i] for i in face[:3])
                n = np.cross(b - a, c - a)
                n = n / max(np.linalg.norm(n), 1e-9)
            shift = 0.05 * (((int(centre[0] / cell * 2) * 73856093) ^ (int(centre[1] / cell * 2) * 19349663) ^ (int(centre[2] / cell * 2) * 83492791)) % 101 / 50 - 1)
            colors = []
            for v in face:
                lit = light[v] if n is None else 0.35 * light[v] + 0.65 * flat_light(n)
                open_sky = 1 - (1 - sky[v]) * info["ink"]
                level = lit * (0.42 + 0.58 * open_sky) + 0.05 * fast[v] + shift
                # Half stepped, half smooth: clear bands with soft borders.
                scaled = min(3.999, max(0.0, level * 4.35))
                step = int(scaled)
                part = scaled - step
                part = 0.35 * part + 0.65 * smooth_step(0.25, 0.75, part)
                value = ramp[step] + (ramp[step + 1] - ramp[step]) * part
                # Towards the feet everything is darker and dirtier.
                value *= 1 - info["dirt"] * 0.32 * (1 - min(1.0, points[v][2] / height * 1.7))
                shadow = max(0.0, 1 - level * 1.7)
                tint = (1 - 0.16 * shadow, 1 - 0.24 * shadow, 1 + 0.18 * shadow)
                if value > 1:
                    tint = (1.03, 1.0, 0.95)
                item = [c * value * k for c, k in zip(color, tint)]
                if rubbed[v] > 0:
                    gilt = color[0] > color[2] * 1.4
                    bright = WORN if info["kind"] == "metal" and not gilt else tuple(min(1.0, c * 1.6) for c in color)
                    item = [c + (w * (0.55 + 0.45 * value) - c) * rubbed[v] for c, w in zip(item, bright)]
                if info["rust"] and slow[v] + 0.6 * fast[v] > 0.35:
                    amount = info["rust"] * smooth_step(0.35, 0.75, slow[v] + 0.6 * fast[v]) * (1 - 0.7 * rubbed[v])
                    item = [c + (w * value - c) * amount for c, w in zip(item, RUSTED)]
                if stain[v] > 0.3 and info["kind"] != "void":
                    amount = smooth_step(0.3, 0.6, stain[v]) * 0.92
                    wet = FRESH_BLOOD if stain[v] > 0.62 else DRY_BLOOD
                    item = [c + (w * (0.55 + 0.5 * value) - c) * amount for c, w in zip(item, wet)]
                colors.append(to_16_bit(item))
            self.corners.append(colors)
            self.painted.append(tuple(sum(c[k] for c in colors) / len(colors) for k in range(3)))

    def outline(self, thickness):
        """The shell of Model.outline, without the faces that are hidden inside."""
        whole = self.coarse
        verts, faces, glow, weights = whole
        self.coarse = (verts, faces, [g or h for g, h in zip(glow, self.hidden)], weights)
        super().outline(thickness)
        self.coarse = whole
        self.corners += [[OUTLINE] * len(face) for face in self.faces[self.outline_start:]]
        self.part += [-1] * (len(self.faces) - self.outline_start)

    def validate(self):
        kept = self.weights
        names = set()
        for weight in kept:
            for bone, amount in ((weight, 1.0),) if isinstance(weight, str) else weight:
                names.add(bone)
        try:
            self.weights = list(names)
            super().validate()
        finally:
            self.weights = kept
        if len(self.corners) != len(self.faces):
            raise ValueError(f"{self.name}: colours are missing")
