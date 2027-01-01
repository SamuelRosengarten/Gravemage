"""The standard for characters since the Red Ford: sculpted at high resolution, baked, and painted by rules.

    1. A builder (see brood.py) describes a character as parts. A part is a rough cage, what it is made of, and its bones.
       Parts of the same `fuse` group grow together into one skin. Everything else stays a piece of its own.
    2. sculpt.py (Blender) turns the cages into a high model of up to two million faces, a low one for the game, and raw maps.
    3. paintwork.py (plain Python) paints colour, normal and masks from those maps. It never needs Blender, so a colour can be
       changed while somebody plays.
    4. characters.build() reads the results out of Tools/Blender/baked, and build_characters.py exports them.

Parts are in centimetres as in the game, +X forward, soles at Z = 0. No bpy here. Needs numpy.
"""

import math
from pathlib import Path

import numpy as np

from rpg_mesh import Model, rotate, signed_volume

BAKED = Path(__file__).resolve().parent / "baked"


# Noise. All take points as an array of (count, 3) and return about -1 to 1, unless it says otherwise.

def _mix(x, y, z, seed):
    h = (x.astype(np.uint32) * np.uint32(73856093)) ^ (y.astype(np.uint32) * np.uint32(19349663)) ^ (z.astype(np.uint32) * np.uint32(83492791)) ^ np.uint32((seed * 2654435761) & 0xFFFFFFFF)
    h ^= h >> np.uint32(13)
    h *= np.uint32(0x5BD1E995)
    h ^= h >> np.uint32(15)
    return h


def perlin(points, seed=0):
    p = np.asarray(points, np.float32)
    cell = np.floor(p).astype(np.int64)
    f = p - cell
    u = f * f * f * (f * (f * 6 - 15) + 10)
    total = np.zeros(len(p), np.float32)
    for corner in range(8):
        i, j, k = corner & 1, corner >> 1 & 1, corner >> 2 & 1
        h = _mix(cell[:, 0] + i, cell[:, 1] + j, cell[:, 2] + k, seed)
        x, y, z = f[:, 0] - i, f[:, 1] - j, f[:, 2] - k
        # Twelve directions, from the middle of a cube to its edges
        pick = h & np.uint32(15)
        a = np.where(pick < 8, x, y)
        b = np.where(pick < 4, y, np.where((pick == 12) | (pick == 14), x, z))
        value = np.where(h & np.uint32(16), -a, a) + np.where(h & np.uint32(32), -b, b)
        weight = (u[:, 0] if i else 1 - u[:, 0]) * (u[:, 1] if j else 1 - u[:, 1]) * (u[:, 2] if k else 1 - u[:, 2])
        total += value * weight
    return total


def fbm(points, size, octaves=3, seed=0, gain=0.5):
    p, total, amount, whole = np.asarray(points, np.float32) / size, 0.0, 1.0, 0.0
    for i in range(octaves):
        total = total + perlin(p * 2 ** i + 17.3 * i, seed + i * 7) * amount
        whole += amount
        amount *= gain
    return total / whole


def ridge(points, size, seed=0, octaves=2):
    """0 to 1, with 1 along thin winding lines: veins, creases, cracks."""
    p, total, amount, whole = np.asarray(points, np.float32) / size, 0.0, 1.0, 0.0
    for i in range(octaves):
        total = total + (1 - np.minimum(1, np.abs(perlin(p * 1.9 ** i + 9.1 * i, seed + i * 5)) * 2.4)) * amount
        whole += amount
        amount *= 0.55
    return total / whole


def cells(points, size, seed=0):
    """Distance to the nearest and to the second nearest of scattered points, in units of size, and a number from 0 to 1 per cell."""
    p = np.asarray(points, np.float32) / size
    base = np.floor(p).astype(np.int64)
    near = np.full(len(p), 9.0, np.float32)
    second, name = near.copy(), np.zeros(len(p), np.float32)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1):
                c = base + (i, j, k)
                h = _mix(c[:, 0], c[:, 1], c[:, 2], seed)
                spot = c + np.stack([(h & np.uint32(1023)), (h >> np.uint32(10) & np.uint32(1023)), (h >> np.uint32(20) & np.uint32(1023))], axis=1) / 1023.0
                d = np.linalg.norm(p - spot, axis=1).astype(np.float32)
                closer = d < near
                second = np.where(closer, near, np.minimum(second, d))
                name = np.where(closer, (h >> np.uint32(7) & np.uint32(255)) / 255.0, name)
                near = np.where(closer, d, near)
    return near, second, name


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# Shapes for bodies

def path_points(points, count):
    """A smooth curve through points."""
    p = np.asarray(points, float)
    if len(p) < 3:
        return [tuple(p[0] + (p[-1] - p[0]) * i / (count - 1)) for i in range(count)]
    padded = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    result = []
    for i in range(count):
        s = (len(p) - 1) * i / (count - 1)
        k = min(int(s), len(p) - 2)
        t = s - k
        a, b, c, d = padded[k:k + 4]
        result.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return result


def spread(values, count):
    """Numbers along a curve, for the radii that go with path_points."""
    at = np.linspace(0, len(values) - 1, count)
    return [float(v) for v in np.interp(at, range(len(values)), values)]


def nearest_on_path(path, points):
    """Per point: distance along the path, the vector from the path to the point, and the share of the way."""
    path = np.asarray(path, np.float32)
    a, b = path[:-1], path[1:]
    span = b - a
    length = np.maximum(np.linalg.norm(span, axis=1), 1e-6)
    start = np.concatenate([[0.0], np.cumsum(length)])
    best = np.full(len(points), np.inf, np.float32)
    along, away = np.zeros(len(points), np.float32), np.zeros((len(points), 3), np.float32)
    for k in range(len(a)):
        rel = points - a[k]
        t = rel @ span[k] / length[k] ** 2
        # The ends go on for ever, or the tips of a limb would have no direction
        t = np.clip(t, -9 if k == 0 else 0, 9 if k == len(a) - 1 else 1)
        off = rel - t[:, None] * span[k]
        d = np.einsum("ij,ij->i", off, off)
        closer = d < best
        best = np.where(closer, d, best)
        along = np.where(closer, start[k] + t * length[k], along)
        away = np.where(closer[:, None], off, away)
    return along, away, along / start[-1]


class Sculpted(Model):
    """See the top of the file."""

    unit = 1.0
    # Size of veins, folds and blotches compared to those of a person, and number of colours.
    grain, palette = 1.0, 56

    def __init__(self, name):
        super().__init__(name)
        self.parts, self.presses, self.gashes, self.stains, self.chains = [], [], [], [], []
        self.uvs = None
        self.textured = False

    def add(self, shape, paint, at=(0, 0, 0), rot=(0, 0, 0), bone=None, fuse=None, sub=1, path=None, share=1.0, tint=(1, 1, 1), detail=1.0, group="", **rules):
        """paint names a rule in paintwork.py and a surface in sculpt.py. fuse names the skin that the part melts into.

        sub: how often the cage is rounded off before it is sculpted. path: the line that fibres, folds and wrinkles follow, else
        they hang down. share: how many triangles it deserves compared to others of its size. detail: strength of its surface.
        rules go to the painter as they are.
        """
        verts, faces = shape
        moved = [tuple(a + b for a, b in zip(rotate(v, rot), at)) for v in verts]
        if signed_volume(moved, faces) < 0:
            faces = [tuple(reversed(f)) for f in faces]
        self.parts.append(dict(paint=paint, verts=moved, faces=[tuple(f) for f in faces], bone=bone, fuse=fuse, sub=sub, path=path, share=share, tint=tint, detail=detail, group=group, rules=rules))

    def pair(self, shape, paint, at=(0, 0, 0), rot=(0, 0, 0), bone=None, path=None, **options):
        """The part and its mirror image. '{}' in bone becomes l or r."""
        verts, faces = shape
        name = (lambda s: bone.format(s)) if isinstance(bone, str) else (lambda s: bone)
        self.add(shape, paint, at, rot, name("l"), path=path, **options)
        self.add(([(x, -y, z) for x, y, z in verts], faces), paint, (at[0], -at[1], at[2]), (-rot[0], rot[1], -rot[2]), name("r"),
                 path=[(x, -y, z) for x, y, z in path] if path else None, **options)

    def press(self, at, radius, depth, way=None, only=None):
        """Pushes a skin in with a soft thumb (or pulls it out, with a negative depth). radius may be one number or three."""
        self.presses.append((tuple(at), radius if isinstance(radius, tuple) else (radius,) * 3, depth, way, only))

    def gash(self, points, width, depth, stitches=0, only=None):
        """An open wound along a line. stitches is the distance between the threads that hold it, or 0."""
        self.gashes.append(dict(points=path_points(points, 14), width=width, depth=depth, stitches=stitches, only=only))

    def blood(self, at, radius, amount=1.0):
        self.stains.append((tuple(at), radius, amount))

    def chain(self, bones, tip, stiff=0.25, drag=1.0, behind=None):
        """Bones that swing on their own, as in figures.py."""
        self.chains.append(dict(bones=list(bones), tip=tuple(tip), stiff=stiff, drag=drag, behind=behind))

    def weigh(self, part, points):
        """Shares of bones per point of one part."""
        bone = self.parts[part]["bone"]
        return [bone(tuple(p)) for p in points] if callable(bone) else [((bone, 1.0),)] * len(points)

    def cage(self):
        """Rough stand-in made of the cages, for judging bones and clips before anything is baked."""
        self.verts, self.faces, self.weights = [], [], []
        for index, part in enumerate(self.parts):
            offset = len(self.verts)
            self.verts += part["verts"]
            self.faces += [tuple(i + offset for i in f) for f in part["faces"]]
            self.weights += [w[0][0] if len(w) == 1 else w for w in self.weigh(index, part["verts"])]
        self._finish()

    def load(self):
        """The low model that sculpt.py made."""
        with np.load(BAKED / f"{self.name}.npz") as data:
            names = [str(n) for n in data["bones"]]
            self.verts = [tuple(v) for v in data["verts"].astype(float).tolist()]
            self.faces = [tuple(f) for f in data["faces"].astype(int).tolist()]
            self.uvs = data["uvs"].astype(np.float32)
            self.weights = []
            for index, amount in zip(data["weight_bones"].tolist(), (data["weight_shares"] / 255.0).tolist()):
                pairs = [(names[i], a) for i, a in zip(index, amount) if a > 0]
                whole = sum(a for _, a in pairs)
                self.weights.append(pairs[0][0] if len(pairs) == 1 else tuple((b, a / whole) for b, a in pairs))
        missing = set(names) - {b for b, _, _ in self.bones}
        if missing:
            raise ValueError(f"{self.name}: baked with bones that are gone: {', '.join(sorted(missing))}. Run sculpt.py again.")
        self.textured = True
        self._finish()

    def _finish(self):
        self.glow, self.smooth = [False] * len(self.faces), [True] * len(self.faces)
        self.colors = [(0.5, 0.5, 0.5)] * len(self.verts)
        self.painted = [(0.5, 0.5, 0.5)] * len(self.faces)
        self.coarse = (self.verts, self.faces, self.glow, self.weights)

    def validate(self):
        kept = self.weights
        try:
            self.weights = list({b for w in kept for b in ((w,) if isinstance(w, str) else (n for n, _ in w))})
            super().validate()
        finally:
            self.weights = kept
