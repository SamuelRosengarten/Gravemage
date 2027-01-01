"""The bosses that sleep in their stages until somebody comes: the real model, in the first pose of its clip Sleep.

A sleeper is a part of the stage like any other. Its name stands under "hides" of the boss in ENCOUNTER, so the game takes it away
in the moment in which it puts the boss there, who wakes up out of the same pose at the same place. Its material is called
character_<Id>: build_stage.py and import_stage.py take the textures of the character for it. No bpy.
"""

import numpy as np

import acting
import animations
import characters
from kit import Part

PREFIX = "character_"


def posed(name, action="Sleep", t=0.0):
    """Model, corners in the pose, and where a bone took its surroundings: a function from (bone, point at rest) to a point."""
    model, rig = characters.build(name)
    pose, height = animations.sample(model, rig, action, t), model.bounds()[1][2]
    rest, turn, place = {}, {}, {}
    for bone, head, parent in model.bones:
        rest[bone] = np.array(head, float)
        rotation, offset, _ = pose.get(bone, ((0, 0, 0), (0, 0, 0), (1, 1, 1)))
        if parent is None:
            turn[bone], place[bone] = acting.matrix(rotation), rest[bone]
        else:
            turn[bone] = turn[parent] @ acting.matrix(rotation)
            place[bone] = place[parent] + turn[parent] @ (rest[bone] - rest[parent] + np.array(offset) * height)
    moved = lambda bone, point: place[bone] + turn[bone] @ (np.array(point, float) - rest[bone])
    points = np.array(model.verts)
    result = np.zeros_like(points)
    shares = {}
    for index, weight in enumerate(model.weights):
        for bone, share in ((weight, 1.0),) if isinstance(weight, str) else weight:
            shares.setdefault(bone, []).append((index, share))
    for bone, pairs in shares.items():
        chosen, amount = np.array([i for i, _ in pairs]), np.array([s for _, s in pairs])
        result[chosen] += ((points[chosen] - rest[bone]) @ turn[bone].T + place[bone]) * amount[:, None]
    return model, result, moved


def sleeper(part_name, boss, at, without=()):
    """The part, and a function from (bone, point at rest) to the place in the stage. It faces down the screen, as the game spawns it.

    without names the beginnings of bones whose parts the game hides until later in the fight.
    """
    model, points, moved = posed(boss)
    held = [weight if isinstance(weight, str) else max(weight, key=lambda pair: pair[1])[0] for weight in model.weights]
    kept = [i for i, face in enumerate(model.faces) if not (without and all(held[v].startswith(without) for v in face))]
    # Characters have +Y on their left. In the stage it is on the right of the screen, and the boss looks at us.
    place = lambda p: (at[0] - float(p[0]), at[1] + float(p[1]), float(p[2]))
    part = Part(part_name)
    part.verts = [place(p) for p in points]
    part.faces = [model.faces[i][::-1] for i in kept]
    part.uvs = [[tuple(uv) for uv in corners[::-1]] for corners in model.uvs.reshape(-1, 3, 2)[kept].tolist()]
    part.colors = [[(1.0, 1.0, 1.0)] * 3 for _ in part.faces]
    part.materials, part.smooth = [PREFIX + boss] * len(part.faces), [True] * len(part.faces)
    return part, lambda bone, point: place(moved(bone, point))
