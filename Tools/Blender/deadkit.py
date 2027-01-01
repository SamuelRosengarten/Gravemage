"""Poses the dead of corpses.py and puts them into the parts of a stage. Plain Python, no bpy. Needs numpy.

A pose is a dictionary of joints, in the space of the stage: head, neck, hip, and elbow, hand, knee, foot for L and R. Somebody who
stands and looks at the camera (-X) has L at -Y. Limbs keep their length: joints that are too far apart only give the direction.
Everything that is made here has the material the_dead, whose painting is Tools/Blender/baked/T_TheDead_*.png, and is moved by the
wind like the rest of a stage: what kit_ground.hang() and kit_siege.swing() mark swings.
"""

import functools
import math
import random

import numpy as np

from corpses import BODIES, NAME, REST
from sculpted import BAKED

MATERIAL = "the_dead"
NEAR, HEAP, FAR = 0, 1, 2
DIM = 0.94
# Triangles that a body gains where it is roundest: near, in a heap, and on the horizon
ROUNDER = (600, 340, 0)
# Where a blade or a beak went in, on somebody who stands with the arms held out: from, to, half width, depth. Mirrored at random.
GASHES = (((9, 6, 76), (8, 13, 60), 2.6, 2.4), ((11, 4, 128), (8, 15, 116), 2.6, 2.6), ((-11, 10, 134), (-9, -3, 112), 2.8, 2.4), ((2, 27, 131), (-1, 33, 119), 2.2, 2.0),
          ((3, 14, 41), (4, 13, 27), 2.0, 1.8), ((-7, 9, 78), (-6, 12, 62), 2.6, 2.2), ((3, 47, 103), (4, 51, 96), 1.6, 1.4))
PARENTS = {"foot": ("shin", "foot"), "hand": ("fore", "hand")}


@functools.lru_cache(maxsize=None)
def _file():
    with np.load(BAKED / f"{NAME}.npz") as data:
        return {key: data[key] for key in data.files}


def _normals(verts, faces):
    flat = np.cross(verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]])
    total = np.zeros_like(verts)
    for k in range(3):
        np.add.at(total, faces[:, k], flat)
    return total / np.maximum(np.linalg.norm(total, axis=1, keepdims=True), 1e-9)


def _rounder(verts, faces, uvs, extra, gain, near=None):
    """Splits the edges that cut a round form short, about `gain` triangles more, and lays the new corners on the curve between the old ones.

    near(points): edges whose middle it marks are split first. Returns the corners, faces, texture coordinates and mixed extra columns.
    """
    normals = _normals(verts, faces)
    ends = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    edges, which = np.unique(ends, axis=0, return_inverse=True)
    which = which.reshape(3, -1).T
    a, b = verts[edges[:, 0]], verts[edges[:, 1]]
    na, nb = normals[edges[:, 0]], normals[edges[:, 1]]
    span = np.linalg.norm(b - a, axis=1)
    bulge = -(((b - a) * na).sum(axis=1)[:, None] * na + ((a - b) * nb).sum(axis=1)[:, None] * nb) / 8
    size = np.linalg.norm(bulge, axis=1)
    bulge *= np.minimum(1, 0.16 * span / np.maximum(size, 1e-9))[:, None]
    score = np.minimum(size, 0.16 * span) + 0.05 * span
    if near is not None:
        score = score + 100 * near((a + b) / 2) * (span > 2.4)
    chosen = np.zeros(len(edges), bool)
    chosen[np.argsort(-score, kind="stable")[:gain // 2]] = True
    name = np.full(len(edges), -1)
    name[chosen] = len(verts) + np.arange(chosen.sum())
    new_faces, new_uvs = [], []
    for f, uv, e in zip(faces.tolist(), uvs, which):
        m = name[e].tolist()
        t = [(uv[k] + uv[(k + 1) % 3]) / 2 for k in range(3)]
        count = sum(x >= 0 for x in m)
        if count == 0:
            pieces = [[(f[k], uv[k]) for k in range(3)]]
        elif count == 3:
            pieces = [[(f[k], uv[k]), (m[k], t[k]), (m[k - 1], t[k - 1])] for k in range(3)] + [[(m[k], t[k]) for k in range(3)]]
        else:
            k = next(k for k in range(3) if (m[k] >= 0 and (count == 1 or m[(k + 1) % 3] >= 0)))
            p, q, r = ((f[(k + i) % 3], uv[(k + i) % 3]) for i in range(3))
            first, second = (m[k], t[k]), (m[(k + 1) % 3], t[(k + 1) % 3])
            pieces = [[p, first, r], [first, q, r]] if count == 1 else [[first, q, second], [p, first, second], [p, second, r]]
        for piece_ in pieces:
            new_faces.append([c[0] for c in piece_])
            new_uvs.append([c[1] for c in piece_])
    middle = lambda v: (v[edges[chosen, 0]] + v[edges[chosen, 1]]) / 2
    return np.concatenate([verts, middle(verts) + bulge[chosen]]), np.array(new_faces), np.array(new_uvs), np.concatenate([extra, middle(extra)])


def _along(points, a, b):
    """How far points are from a stretch, and how near to its middle: 1 there, 0 at its ends."""
    a, b = np.array(a, float), np.array(b, float)
    t = np.clip(((points - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(points - a - t[:, None] * (b - a), axis=1), np.sin(np.pi * np.clip(t, 0.04, 0.96)) ** 0.5


@functools.lru_cache(maxsize=None)
def _torn(name, lod, mirrored, gashes):
    """A body like _model(), with gashes that are open down to the red, and with strips of cloth that hang from its hems. Also gives every corner its colour."""
    verts, faces, uvs, shares, worn = _model(name, lod, mirrored)
    bones = list(shares)
    extra = np.stack([shares[b] for b in bones] + [worn["s"], worn["b"]], axis=1)
    cuts = []
    for k in gashes:
        a, b, wide, deep = GASHES[abs(k) - 1]
        side = (1, -1 if k < 0 else 1, 1)
        cuts.append((np.array(a, float) * side, np.array(b, float) * side, wide, deep))
    if cuts:
        # Twice, so that there is enough to carve
        for _ in range(2):
            close = lambda p: np.max([_along(p, a, b)[0] < wide * 1.5 for a, b, wide, _ in cuts], axis=0)
            verts, faces, uvs, extra = _rounder(verts, faces, uvs, extra, 90 * len(cuts), close)
    color, normals = np.ones((len(verts), 3)), _normals(verts, faces)
    for a, b, wide, deep in cuts:
        far, t = _along(verts, a, b)
        r = far / (wide * t)
        inside, lip = np.clip(1 - r, 0, 1), np.exp(-((r - 1.15) / 0.3) ** 2)
        verts = verts - normals * (deep * np.sqrt(inside) * t - 0.7 * lip * t)[:, None]
        red = np.clip(1.5 - r, 0, 1)[:, None]
        color = color * (1 - red) + red * np.where(r[:, None] < 0.6, (0.34, 0.03, 0.035), (0.72, 0.16, 0.14))
        color = color * (1 - 0.4 * lip[:, None] * np.array([0, 1, 1]))
    if lod != FAR:
        verts, faces, uvs, extra, color = _rags(verts, faces, uvs, extra, color, len(name) + sum(gashes), lod)
    return verts, faces, uvs, {b: extra[:, i] for i, b in enumerate(bones)}, {"s": extra[:, -2], "b": extra[:, -1]}, color


def _rags(verts, faces, uvs, extra, color, seed, lod):
    """Strips that tore loose at the hem of the shirt and at the knees. Their painting is a patch of the cloth that they hang from."""
    rng, normals = np.random.default_rng(seed + 50), _normals(verts, faces)
    middle, cloth = verts[faces].mean(axis=1), extra[faces][:, :, -2:].min(axis=1)
    out = _normals(verts, faces)[faces].mean(axis=1)
    added_v, added_f, added_uv, added_e, start = [], [], [], [], len(verts)
    for mark, low, high, count, drop in ((0, 88, 103, (7, 5)[lod], (13, 26)), (1, 40, 62, (4, 2)[lod], (9, 17))):
        fit = np.nonzero((cloth[:, mark] > 0.8) & (middle[:, 2] > low) & (middle[:, 2] < high) & (np.abs(out[:, 2]) < 0.6))[0]
        if len(fit) < 6:
            continue
        # One in every direction
        turn = np.arctan2(middle[fit, 1] * (1 if mark == 0 else 3), middle[fit, 0])
        for k in range(count):
            want = -np.pi + 2 * np.pi * (k + rng.uniform(0.2, 0.8)) / count
            f = fit[np.argmin(np.abs(np.angle(np.exp(1j * (turn - want)))) + rng.uniform(0, 0.25, len(fit)))]
            at, way = middle[f], out[f] * (1, 1, 0)
            way = way / max(np.linalg.norm(way), 1e-9)
            side, long, wide = np.array([-way[1], way[0], 0]), rng.uniform(*drop), rng.uniform(3.2, 5.5)
            rows = []
            for t, w, bow in ((0, 1.0, 0.3), (0.3, 0.95, 1.2), (0.62, 0.72, 1.8), (1.0, 0.12, 1.1)):
                for s in (-1, 0, 1):
                    fold = 0.9 * (s == 0) * (1 if k % 2 else -1)
                    rows.append(at + way * (bow + fold) + side * s * w * wide * (1 - 0.1 * rng.random()) + np.array([0, 0, 2.0 - long * t * (1 - 0.14 * abs(s) * rng.random())]) + side * t * rng.uniform(-1.5, 1.5))
            rows = np.array(rows)
            # It lies on the leg that it hangs over, not on the other one
            near = (((verts[None] - rows[:, None]) ** 2).sum(axis=2) + 1e6 * (verts[:, 1] * at[1] < 0)).argmin(axis=1)
            mine = extra[near].copy()
            mine[:, -2:] = 0
            mine[:, -2 + mark] = 1
            # No part of it may follow the arm that happens to be close
            mine[:3] = extra[faces[f]].mean(axis=0)
            corner = uvs[f]
            paint = [corner[0] * (1 - t) + t * (corner[1] * (1 - u) + corner[2] * u) for t in (0.15, 0.4, 0.65, 0.9) for u in (0, 0.5, 1)]
            for back in (0, 1):
                base = start + sum(len(v) for v in added_v)
                added_v.append(rows - way * 0.25 * back)
                added_e.append(mine)
                for j in range(3):
                    for i in range(2):
                        q = [3 * j + i, 3 * j + 3 + i, 3 * j + 4 + i, 3 * j + 1 + i]
                        q = q[::-1] if back else q
                        for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                            added_f.append([base + x for x in tri])
                            added_uv.append([paint[x] for x in tri])
    if not added_v:
        return verts, faces, uvs, extra, color
    new = sum(len(v) for v in added_v)
    light = np.tile(np.repeat([0.95, 1.0, 0.9, 0.7], 3), new // 12)[:, None] * np.ones(3)
    light[(np.arange(new) // 12) % 2 == 1] *= 0.55
    return np.concatenate([verts, *added_v]), np.concatenate([faces, np.array(added_f)]), np.concatenate([uvs, np.array(added_uv)]), np.concatenate([extra, *added_e]), np.concatenate([color, light])


@functools.lru_cache(maxsize=None)
def _model(name, lod=0, mirrored=False):
    """Corners, faces, texture coordinates, share of every bone without its mark, and the shares of shirt and breeches."""
    data, key = _file(), f"{name}{lod}"
    names = [str(n) for n in data["bones"]]
    verts, faces, uvs = data[f"{key}_v"].astype(float), data[f"{key}_f"].astype(int), data[f"{key}_uv"].astype(float)
    shares, worn = {}, {"s": np.zeros(len(verts)), "b": np.zeros(len(verts))}
    index, amount = data[f"{key}_b"], data[f"{key}_s"] / data[f"{key}_s"].sum(axis=1, keepdims=True)
    for n in set(index.ravel().tolist()):
        bone, _, mark = names[n].split(".")[1].partition("~")
        share = (amount * (index == n)).sum(axis=1)
        if not share.any():
            continue
        if mirrored and bone[-1] in "LR":
            bone = bone[:-1] + ("R" if bone[-1] == "L" else "L")
        shares[bone] = shares.get(bone, 0) + share
        if mark:
            worn[mark] = worn[mark] + share
    # The bones of skin and cloth were blended where they meet, but a dye has an edge
    worn = {mark: np.clip((share - 0.22) / 0.3, 0, 1) for mark, share in worn.items()}
    if mirrored:
        verts, faces, uvs = verts * (1, -1, 1), faces[:, ::-1], uvs[:, ::-1]
    gain = ROUNDER[lod] if name in BODIES else round(len(faces) * 1.1)
    if gain:
        bones = list(shares)
        extra = np.stack([shares[b] for b in bones] + [worn["s"], worn["b"]], axis=1)
        verts, faces, uvs, extra = _rounder(verts, faces, uvs, extra, gain)
        shares, worn = {b: extra[:, i] for i, b in enumerate(bones)}, {"s": extra[:, -2], "b": extra[:, -1]}
    return verts, faces, uvs, shares, worn


def _append(part, verts, faces, uvs, colors):
    """Shared corners, so that the model is smooth."""
    start = len(part.verts)
    part.verts.extend(tuple(v) for v in verts.tolist())
    part.faces.extend(tuple(f) for f in (faces + start).tolist())
    part.uvs.extend([tuple(c) for c in face] for face in uvs.tolist())
    part.colors.extend([tuple(c) for c in face] for face in colors[faces].tolist())
    part.materials.extend([MATERIAL] * len(faces))
    part.smooth.extend([True] * len(faces))


def _unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def _turn(a, b):
    """The shortest way from one direction to another."""
    a, b = _unit(a), _unit(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -0.9999:
        v = _unit(np.cross(a, (0.0, 0.0, 1.0) if abs(a[2]) < 0.9 else (0.0, 1.0, 0.0)))
        return 2 * np.outer(v, v) - np.eye(3)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def _about(axis, degrees):
    a, (x, y, z) = math.radians(degrees), _unit(np.array(axis, float))
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * k @ k


def piece(part, name, at, axes=None, size=1.0, tint=(1, 1, 1)):
    """One of corpses.PIECES, or a body's head. axes: where its X, Y and Z point, as columns."""
    verts, faces, uvs, _, _ = _model(name)
    axes = np.eye(3) if axes is None else np.asarray(axes, float)
    scale = np.array(size if isinstance(size, tuple) else (size,) * 3, float)
    _append(part, (verts * scale) @ axes.T + np.array(at, float), faces, uvs, np.full((len(verts), 3), DIM) * tint)


def spin(yaw=0.0, lean=0.0, roll=0.0):
    """Axes of something that looks at the camera, leans back (or forward, below 0) and is then turned around the vertical."""
    return _about((0, 0, 1), yaw) @ np.diag([-1.0, -1.0, 1.0]) @ _about((0, 1, 0), -lean) @ _about((1, 0, 0), roll)


def stump(part, at, way, radius=6.0):
    """The torn end of a limb that points along `way`."""
    piece(part, "stump", at, _turn(np.array([0.0, 0.0, 1.0]), np.array(way, float)), radius / 6.0)


def head(part, kind, at, yaw=0.0, lean=0.0, size=1.0, roll=0.0, lod=NEAR):
    """Cut off. `at` is where the neck stands."""
    name = BODIES[kind % len(BODIES)]
    verts, faces, uvs, shares, worn = _model(name, lod)
    mine = (shares["head"][faces] > 0.5).sum(axis=1) >= 2
    used, flat = np.unique(faces[mine], return_inverse=True)
    axes, foot = spin(yaw, lean, roll), np.array([2.0, 0, 147.0])
    _append(part, (verts[used] - foot) @ axes.T * size + np.array(at, float), flat.reshape(-1, 3), uvs[mine], np.full((len(used), 3), DIM))
    stump(part, np.array(at, float) + axes @ np.array([0, 0, 0.5]) * size, -axes[:, 2], 5.4 * size)


def dye(tint, worn, count):
    """Colours of the corners: the painting as it is on skin, and dyed where something is worn."""
    shirt = np.array(tint, float)
    breeches = 0.45 * shirt + 0.55 * np.array([0.42, 0.38, 0.44])
    colors = np.ones((count, 3))
    for mark, color, light in (("s", np.minimum(shirt * 1.3, 1.0), 1.0), ("b", breeches, 1.15)):
        colors = colors + (color * light - 1) * worn[mark][:, None]
    return colors * DIM


def lay(part, joints, kind=0, lod=NEAR, tint=(0.7, 0.56, 0.5), lost=(), sack=False, bow=0.0, droop=35.0, yaw=0.0, lean=0.0, grip=0.0, mirrored=False):
    """Puts a body into a part.

    kind: which of corpses.BODIES. lost: handL (from the elbow), footL (from the knee), head, legs (from the waist), top (all above
    it). bow bends the trunk forwards by so many cm. droop: how far the toes hang. yaw and lean turn the head, grip the hands.
    """
    name = BODIES[kind % len(BODIES)]
    # Nobody died in the same way as the one next to them
    chance = random.Random(round(sum(sum(v) for v in joints.values())) * 7 + kind)
    gashes = tuple(k * chance.choice((-1, 1)) for k in sorted(chance.sample(range(1, len(GASHES) + 1), (2, 1, 0)[lod]))) if name != "bones" else ()
    verts, faces, uvs, shares, worn, color = _torn(name, lod, mirrored, gashes)
    j = {k: np.array(v, float) for k, v in joints.items()}
    rest = {}
    for key, v in REST.items():
        if key in ("hip", "neck", "head"):
            rest[key] = np.array(v, float)
        else:
            rest[key + "L"], rest[key + "R"] = np.array(v, float), np.array(v, float) * (1, -1, 1)

    # The trunk
    spine = j["neck"] - j["hip"]
    up, long = _unit(spine), np.linalg.norm(rest["neck"] - rest["hip"])
    left = sum(j[a + "L"] - j[a + "R"] for a in ("elbow", "knee"))
    left = _unit(left - up * (left @ up))
    frame = np.stack([np.cross(left, up), left, up], axis=1)
    stretch = np.diag([1.0, 1.0, float(np.clip(np.linalg.norm(spine) / long, 0.85, 1.15))])

    def bent(points):
        t = np.clip((points[..., 2] - rest["hip"][2]) / long, 0, 1)
        return (4 * t * (1 - t) * bow)[..., None] * frame[:, 0]

    def trunk(points):
        return (points - rest["neck"]) @ (frame @ stretch).T + j["neck"] + bent(points)

    moves = {"chest": trunk, "pelvis": trunk}
    ends = {}

    def reach(bone, a, b, start, base):
        """A limb from a to b of the rest pose, that starts at start and points to where b should be."""
        was = rest[b] - rest[a]
        size = np.linalg.norm(was)
        wish = j[b] - start
        scale = float(np.clip(np.linalg.norm(wish) / size, 0.88, 1.14))
        turned = _turn(base @ was, wish) @ base
        d = was / size
        whole = turned @ (np.eye(3) + (scale - 1) * np.outer(d, d))
        moves[bone] = lambda points, whole=whole, a=a, start=start: (points - rest[a]) @ whole.T + start
        ends[b] = start + _unit(wish) * size * scale
        return turned

    for s in "LR":
        sign = 1 if s == "L" else -1
        shoulder = trunk(rest["shoulder" + s])
        # Whoever reaches up lifts the shoulder with the arm
        shoulder = shoulder + up * 5.0 * max(0.0, float(_unit(j["elbow" + s] - shoulder) @ up))
        arm = reach("arm" + s, "shoulder" + s, "elbow" + s, shoulder, frame)
        fore = reach("fore" + s, "elbow" + s, "hand" + s, ends["elbow" + s], arm)
        bend = fore @ _about((1.0, 0.0, 0.0), sign * grip)
        moves["hand" + s] = lambda points, m=bend, s=s: (points - rest["hand" + s]) @ m.T + ends["hand" + s]
        leg = reach("leg" + s, "thigh" + s, "knee" + s, trunk(rest["thigh" + s]), frame)
        shin = reach("shin" + s, "knee" + s, "foot" + s, ends["knee" + s], leg)
        toes = shin @ _about((0.0, 1.0, 0.0), droop)
        moves["foot" + s] = lambda points, m=toes, s=s: (points - rest["foot" + s]) @ m.T + ends["foot" + s]
    nod = _turn(frame @ (rest["head"] - rest["neck"]), j["head"] - j["neck"]) @ frame @ _about((0, 0, 1), yaw) @ _about((0, 1, 0), -lean)
    moves["head"] = lambda points: (points - rest["neck"]) @ nod.T + j["neck"]

    result = np.zeros_like(verts)
    for bone, share in shares.items():
        result += moves[bone](verts) * share[:, None]

    gone = set()
    for what in lost:
        gone |= {"head": {"head"}, "legs": {"pelvis", "legL", "legR", "shinL", "shinR", "footL", "footR"}, "top": {"chest", "head", "armL", "armR", "foreL", "foreR", "handL", "handR"}}.get(what) or {PARENTS[what[:4]][0] + what[4], what}
    if sack:
        gone.add("head")
    keep = np.ones(len(faces), bool)
    if gone:
        cut = sum(shares[b] for b in gone if b in shares)
        keep = (cut[faces] > 0.5).sum(axis=1) < 2
    used, flat = np.unique(faces[keep], return_inverse=True)
    _append(part, result[used], flat.reshape(-1, 3), uvs[keep], dye(tint, {k: v[used] for k, v in worn.items()}, len(used)) * color[used])

    for what in lost:
        if what[:4] == "hand":
            stump(part, ends["elbow" + what[4]], ends["elbow" + what[4]] - moves["arm" + what[4]](rest["shoulder" + what[4]]), 5.2)
        elif what[:4] == "foot":
            stump(part, ends["knee" + what[4]], ends["knee" + what[4]] - moves["leg" + what[4]](rest["thigh" + what[4]]), 6.6)
        elif what == "head":
            stump(part, j["neck"] - up * 1.0, up, 5.6)
        elif what in ("legs", "top"):
            turn = frame if what == "legs" else frame @ np.diag([1.0, -1.0, -1.0])
            piece(part, "waist", trunk(np.array([0.5, 0, 104.0])), turn)
    if sack:
        piece(part, "hood", moves["head"](rest["head"]), nod)
    return trunk(np.array([12.0, 0, 100.0])), frame


def arm(part, shoulder, elbow, hand, kind=0):
    """Only an arm: what shows of somebody, or what was left of them. It stretches to reach all three places, but never shrinks."""
    shoulder, elbow, hand = (np.array(p, float) for p in (shoulder, elbow, hand))
    verts, faces, uvs, shares, worn = _model(BODIES[kind % len(BODIES)], HEAP)
    mine = sum(shares[b] for b in ("armL", "foreL", "handL"))
    keep = (mine[faces] > 0.5).sum(axis=1) >= 2
    used, flat = np.unique(faces[keep], return_inverse=True)
    rest = {k: np.array(REST[k], float) for k in ("shoulder", "elbow", "hand")}

    def longer(a, b, span):
        d = _unit(rest[b] - rest[a])
        return np.eye(3) + (max(1.0, np.linalg.norm(span) / np.linalg.norm(rest[b] - rest[a])) - 1) * np.outer(d, d)

    upper = _turn(rest["elbow"] - rest["shoulder"], elbow - shoulder)
    lower = _turn(upper @ (rest["hand"] - rest["elbow"]), hand - elbow) @ upper @ longer("elbow", "hand", hand - elbow)
    upper = upper @ longer("shoulder", "elbow", elbow - shoulder)
    share = np.clip(shares["foreL"] + shares["handL"], 0, 1)[used, None]
    points = ((verts[used] - rest["elbow"]) @ upper.T) * (1 - share) + ((verts[used] - rest["elbow"]) @ lower.T) * share + elbow
    _append(part, points, flat.reshape(-1, 3), uvs[keep], dye((0.7, 0.6, 0.55), {k: v[used] for k, v in worn.items()}, len(used)))
