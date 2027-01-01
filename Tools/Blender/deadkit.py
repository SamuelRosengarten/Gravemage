"""Poses the dead of corpses.py and puts them into the parts of a stage. Plain Python, no bpy. Needs numpy.

A pose is a dictionary of joints, in the space of the stage: head, neck, hip, and elbow, hand, knee, foot for L and R. Somebody who
stands and looks at the camera (-X) has L at -Y. Limbs keep their length: joints that are too far apart only give the direction.
Everything that is made here has the material the_dead, whose painting is Tools/Blender/baked/T_TheDead_*.png, and is moved by the
wind like the rest of a stage: what kit_ground.hang() and kit_siege.swing() mark swings.
"""

import functools
import math

import numpy as np

from corpses import BODIES, NAME, REST
from sculpted import BAKED

MATERIAL = "the_dead"
NEAR, HEAP, FAR = 0, 1, 2
DIM = 0.94
PARENTS = {"foot": ("shin", "foot"), "hand": ("fore", "hand")}


@functools.lru_cache(maxsize=None)
def _file():
    with np.load(BAKED / f"{NAME}.npz") as data:
        return {key: data[key] for key in data.files}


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
    verts, faces, uvs, shares, worn = _model(name, lod, mirrored)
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
    _append(part, result[used], flat.reshape(-1, 3), uvs[keep], dye(tint, {k: v[used] for k, v in worn.items()}, len(used)))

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
