"""Keyframed actions as plain functions of time, one set per rig. No bpy, so that they can be checked without Blender.

The rigs of the Red Courtyard have performances of their own in acting.py, and those of the Blackwood below use the same
machinery. They share the clip names, lengths and events.

A pose maps a bone to (rotation, offset, scale). Rotations are degrees around the model axes at the bone's head, X then Y
then Z: a positive Y leans forward or swings a hanging limb back. Offsets are fractions of the body height.
"""

import math

import acting
import brood_acting
import gallows_acting
import grave_acting
import hero_acting
from rpg_mesh import rotate

FPS = 30

# Name: (frames, loops)
ACTIONS = {
    "Idle": (60, True),
    "Walk": (20, True),
    "Attack": (18, False),
    "Cast": (20, False),
    "Hit": (10, False),
    "Death": (28, False),
}
# Clips that only some rigs have.
MORE_ACTIONS = {
    "oak": {"Sleep": (90, True), "Wake": (72, False)},
    "broodmother": {"Sleep": (90, True), "Wake": (72, False)},
    "gatekeeper": {"Sleep": (90, True), "Wake": (72, False)},
}


def actions(rig):
    """All clips of a rig."""
    return {**ACTIONS, **MORE_ACTIONS.get(rig, {})}


NO_ROTATION, NO_OFFSET, NO_SCALE = (0, 0, 0), (0, 0, 0), (1, 1, 1)


def track(t, *keys):
    """Smooth curve through (time, value) keys."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            s = (t - t0) / (t1 - t0)
            s = s * s * (3 - 2 * s)
            return v0 + (v1 - v0) * s
    return keys[-1][1]


def wave(t, cycles=1, phase=0.0):
    return math.sin(math.tau * (t * cycles + phase))


def lean_into(pose, bone, rotation, offset=NO_OFFSET):
    """Adds to one bone of a pose, on top of what the action does."""
    turn, move, scale = pose.get(bone, (NO_ROTATION, NO_OFFSET, NO_SCALE))
    pose[bone] = (tuple(a + b for a, b in zip(turn, rotation)), tuple(a + b for a, b in zip(move, offset)), scale)


def _humanoid(action, t, hip, heavy):
    """hip is the height of the hips as a fraction of the body height."""
    pose = {}
    if action == "Idle":
        # Slow heavy breathing, with a twitch of the head once per loop.
        breath = wave(t)
        twitch = track(t, (0, 0), (0.6, 0), (0.64, 1), (0.7, -0.5), (0.76, 0), (1, 0))
        pose["hips"] = (NO_ROTATION, (0, 0.01 * breath, -0.008 + 0.008 * breath), NO_SCALE)
        pose["body"] = ((0, 5 * breath, 3 * wave(t, 1, 0.25)), NO_OFFSET, (1 + 0.02 * breath, 1 + 0.03 * breath, 1 + 0.015 * breath))
        pose["head"] = ((13 * twitch, -5 * breath, 9 * twitch), NO_OFFSET, NO_SCALE)
        pose["arm_l"] = ((4 + 4 * breath, 6 * wave(t, 1, 0.12), 0), NO_OFFSET, NO_SCALE)
        pose["arm_r"] = ((-4 - 4 * breath, -6 * wave(t, 1, 0.12), 0), NO_OFFSET, NO_SCALE)
    elif action == "Walk":
        step, bounce = wave(t), abs(wave(t))
        stride, sway = (32, 11) if heavy else (46, 6)
        pose["hips"] = ((sway * step, 4 if heavy else 7, 0), (0, 0, 0.045 * bounce - 0.01), NO_SCALE)
        pose["body"] = ((0, 6, 13 * step), NO_OFFSET, NO_SCALE)
        pose["head"] = ((-sway * step, -9 + 4 * bounce, -11 * step), NO_OFFSET, NO_SCALE)
        pose["leg_l"] = ((0, stride * step, 0), NO_OFFSET, NO_SCALE)
        pose["leg_r"] = ((0, -stride * step, 0), NO_OFFSET, NO_SCALE)
        pose["arm_l"] = ((8, -stride * 0.9 * step, 0), NO_OFFSET, NO_SCALE)
        pose["arm_r"] = ((-8, stride * 0.6 * step, 0), NO_OFFSET, NO_SCALE)
    elif action == "Attack":
        # Long wind-up over the shoulder, a blow that crosses the whole body, and a slow recovery.
        swing = track(t, (0, 0), (0.42, -168), (0.5, -172), (0.6, 12), (0.74, 26), (1, 0))
        lean = track(t, (0, 0), (0.42, -24), (0.5, -26), (0.6, 40), (0.74, 34), (1, 0))
        twist = track(t, (0, 0), (0.42, -46), (0.5, -50), (0.6, 44), (0.74, 50), (1, 0))
        reach = track(t, (0, 0), (0.42, -0.09), (0.5, -0.1), (0.6, 0.17), (0.74, 0.17), (1, 0))
        drop = track(t, (0, 0), (0.42, 0.03), (0.6, -0.06), (0.74, -0.05), (1, 0))
        pose["hips"] = ((0, 0, twist * 0.3), (reach, 0, drop), NO_SCALE)
        pose["body"] = ((0, lean, twist * 0.7), NO_OFFSET, NO_SCALE)
        pose["head"] = ((0, -lean * 0.55, -twist * 0.6), NO_OFFSET, NO_SCALE)
        pose["arm_r"] = ((track(t, (0, 0), (0.42, -34), (0.6, 22), (1, 0)), swing, 0), NO_OFFSET, NO_SCALE)
        # Heavy bodies smash with both arms.
        other = swing * 0.92 if heavy else track(t, (0, 0), (0.42, -55), (0.6, 62), (0.74, 58), (1, 0))
        pose["arm_l"] = ((track(t, (0, 0), (0.42, 30), (0.6, 8), (1, 0)), other, 0), NO_OFFSET, NO_SCALE)
        pose["leg_l"] = ((0, track(t, (0, 0), (0.42, 14), (0.6, -40), (0.74, -38), (1, 0)), 0), NO_OFFSET, NO_SCALE)
        pose["leg_r"] = ((0, track(t, (0, 0), (0.42, -10), (0.6, 34), (0.74, 34), (1, 0)), 0), NO_OFFSET, NO_SCALE)
    elif action == "Cast":
        # Draws itself up with spread arms, then throws them forward.
        raised = track(t, (0, 0), (0.42, -142), (0.5, -146), (0.6, -74), (0.8, -70), (1, 0))
        lean = track(t, (0, 0), (0.42, -26), (0.5, -28), (0.6, 26), (0.8, 20), (1, 0))
        spread = track(t, (0, 0), (0.42, 42), (0.5, 46), (0.6, 4), (1, 0))
        pose["hips"] = (NO_ROTATION, (track(t, (0, 0), (0.42, -0.05), (0.6, 0.09), (1, 0)), 0, track(t, (0, 0), (0.42, 0.05), (0.6, -0.03), (1, 0))), NO_SCALE)
        pose["body"] = ((0, lean, 0), NO_OFFSET, NO_SCALE)
        pose["head"] = ((0, -lean * 0.6, 0), NO_OFFSET, NO_SCALE)
        pose["arm_l"] = ((spread, raised, 0), NO_OFFSET, NO_SCALE)
        pose["arm_r"] = ((-spread, raised, 0), NO_OFFSET, NO_SCALE)
        pose["leg_l"] = ((0, track(t, (0, 0), (0.6, -20), (1, 0)), 0), NO_OFFSET, NO_SCALE)
        pose["leg_r"] = ((0, track(t, (0, 0), (0.6, 16), (1, 0)), 0), NO_OFFSET, NO_SCALE)
    elif action == "Hit":
        jolt = track(t, (0, 0), (0.2, 1), (0.45, 0.6), (1, 0))
        pose["hips"] = ((0, -8 * jolt, 10 * jolt), (-0.1 * jolt, 0, -0.02 * jolt), NO_SCALE)
        pose["body"] = ((12 * jolt, -32 * jolt, 20 * jolt), NO_OFFSET, NO_SCALE)
        pose["head"] = ((-10 * jolt, -30 * jolt, 22 * jolt), NO_OFFSET, NO_SCALE)
        pose["arm_l"] = ((60 * jolt, -48 * jolt, 0), NO_OFFSET, NO_SCALE)
        pose["arm_r"] = ((-52 * jolt, -36 * jolt, 0), NO_OFFSET, NO_SCALE)
        pose["leg_l"] = ((0, -22 * jolt, 0), NO_OFFSET, NO_SCALE)
    elif action == "Death":
        # Thrown off its feet, slams down on its back, bounces and goes limp.
        back = -86
        fall = track(t, (0, 0), (0.1, -22), (0.42, back - 10), (0.56, back + 16), (0.7, back), (0.8, back + 5), (0.9, back), (1, back))
        ground = max(0.0, hip - 0.13)
        air = track(t, (0, 0), (0.16, 0.24), (0.42, 0), (0.55, 0.09), (0.7, 0), (1, 0))
        settle = min(1.0, max(0.0, fall / back))
        pose["hips"] = ((track(t, (0, 0), (0.42, 14), (1, 10)), fall, track(t, (0, 0), (0.42, 26), (1, 34))),
                        (track(t, (0, 0), (0.42, -0.3), (0.7, -0.4), (1, -0.4)), 0, air - ground * settle), NO_SCALE)
        pose["body"] = ((0, track(t, (0, 0), (0.12, -24), (0.42, 14), (0.56, -12), (0.75, 0), (1, 0)), 0), NO_OFFSET, NO_SCALE)
        pose["head"] = ((0, track(t, (0, 0), (0.12, 34), (0.42, -24), (0.56, 20), (0.75, -6), (1, -4)), track(t, (0, 0), (0.7, 6), (1, 32))), NO_OFFSET, NO_SCALE)
        pose["arm_l"] = ((track(t, (0, 0), (0.2, 70), (0.45, 128), (0.6, 84), (1, 78)), track(t, (0, 0), (0.2, -60), (0.6, 0), (1, 0)), 0), NO_OFFSET, NO_SCALE)
        pose["arm_r"] = ((track(t, (0, 0), (0.2, -80), (0.45, -112), (0.6, -72), (1, -62)), track(t, (0, 0), (0.2, -70), (0.6, 0), (1, 0)), 0), NO_OFFSET, NO_SCALE)
        pose["leg_l"] = ((track(t, (0, 0), (0.6, 20), (1, 20)), track(t, (0, 0), (0.2, -62), (0.45, -40), (0.7, -6), (1, -4)), 0), NO_OFFSET, NO_SCALE)
        pose["leg_r"] = ((track(t, (0, 0), (0.6, -16), (1, -16)), track(t, (0, 0), (0.2, -38), (0.45, -58), (0.7, -14), (1, -10)), 0), NO_OFFSET, NO_SCALE)
    # Hunched over with the head up, in every action. A corpse lets go of it.
    tension = track(t, (0, 1), (0.4, 0), (1, 0)) if action == "Death" else 1.0
    stoop = 9 if heavy else 12
    lean_into(pose, "body", (0, stoop * tension, 0))
    lean_into(pose, "head", (0, -stoop * 1.15 * tension, 0))
    lean_into(pose, "arm_l", (9 * tension, -stoop * tension, 0))
    lean_into(pose, "arm_r", (-9 * tension, -stoop * tension, 0))
    return pose


def biped(action, t, hip):
    return _humanoid(action, t, hip, False)


def heavy(action, t, hip):
    return _humanoid(action, t, hip, True)


def quad(action, t, hip):
    pose = {}
    if action == "Idle":
        # Lies in wait: low growl, head swinging from side to side.
        breath = wave(t, 2)
        pose["hips"] = (NO_ROTATION, (0, 0, -0.03 + 0.01 * breath), NO_SCALE)
        pose["body"] = ((0, 3, 0), NO_OFFSET, (1, 1 + 0.04 * breath, 1 + 0.03 * breath))
        pose["head"] = ((5 * wave(t), 5 + 3 * breath, 16 * wave(t)), NO_OFFSET, NO_SCALE)
        pose["tail"] = ((0, 6 * wave(t), 24 * wave(t, 2)), NO_OFFSET, NO_SCALE)
    elif action == "Walk":
        step = wave(t)
        pose["hips"] = ((3 * step, 7 * wave(t, 1, 0.25), 0), (0, 0, 0.07 * abs(step) - 0.02), NO_SCALE)
        pose["head"] = ((0, 6 - 11 * wave(t, 1, 0.25), 5 * step), NO_OFFSET, NO_SCALE)
        pose["tail"] = ((0, 16 * wave(t, 1, 0.25), 16 * step), NO_OFFSET, NO_SCALE)
        for bone, sign in (("leg_fl", 1), ("leg_br", 1), ("leg_fr", -1), ("leg_bl", -1)):
            pose[bone] = ((0, 46 * step * sign, 0), NO_OFFSET, NO_SCALE)
    elif action in ("Attack", "Cast"):
        # Coils far back, leaps with the front claws out and shakes the bite.
        pose["hips"] = ((track(t, (0, 0), (0.6, 0), (0.7, 14), (0.8, -12), (1, 0)), track(t, (0, 0), (0.42, 16), (0.48, 17), (0.58, -32), (0.7, 12), (1, 0)), 0),
                        (track(t, (0, 0), (0.42, -0.24), (0.48, -0.25), (0.6, 0.5), (0.75, 0.42), (1, 0)), 0, track(t, (0, 0), (0.42, -0.1), (0.56, 0.26), (0.7, -0.03), (1, 0))), NO_SCALE)
        pose["head"] = ((track(t, (0, 0), (0.62, 0), (0.7, -26), (0.8, 24), (1, 0)), track(t, (0, 0), (0.42, 22), (0.56, -44), (0.66, 34), (0.8, 20), (1, 0)), 0), NO_OFFSET, NO_SCALE)
        pose["tail"] = ((0, track(t, (0, 0), (0.42, 40), (0.6, -36), (1, 0)), 0), NO_OFFSET, NO_SCALE)
        front = track(t, (0, 0), (0.42, 26), (0.56, -84), (0.72, -14), (1, 0))
        back = track(t, (0, 0), (0.42, -30), (0.56, 58), (0.75, 10), (1, 0))
        for bone, angle in (("leg_fl", front), ("leg_fr", front * 0.8), ("leg_bl", back), ("leg_br", back)):
            pose[bone] = ((0, angle, 0), NO_OFFSET, NO_SCALE)
    elif action == "Hit":
        jolt = track(t, (0, 0), (0.2, 1), (0.45, 0.6), (1, 0))
        pose["hips"] = ((18 * jolt, -14 * jolt, 14 * jolt), (-0.16 * jolt, 0, -0.03 * jolt), NO_SCALE)
        pose["head"] = ((20 * jolt, -38 * jolt, 34 * jolt), NO_OFFSET, NO_SCALE)
        pose["tail"] = ((0, 34 * jolt, 0), NO_OFFSET, NO_SCALE)
    elif action == "Death":
        # Flung sideways, lands on its flank, kicks once and stiffens.
        fall = track(t, (0, 0), (0.4, 100), (0.54, 74), (0.68, 90), (1, 90))
        air = track(t, (0, 0), (0.18, 0.3), (0.4, 0), (0.53, 0.08), (0.68, 0), (1, 0))
        pose["hips"] = ((fall, 0, track(t, (0, 0), (0.4, 28), (1, 34))), (track(t, (0, 0), (0.45, -0.22), (1, -0.24)), 0, air - max(0.0, hip - 0.17) * min(1.0, fall / 90)), NO_SCALE)
        pose["head"] = ((0, track(t, (0, 0), (0.15, -48), (0.45, 26), (0.6, -14), (0.8, 16), (1, 14)), 0), NO_OFFSET, NO_SCALE)
        kick = track(t, (0, 0), (0.6, 0), (0.7, 26), (0.82, -10), (1, 0))
        for bone, angle in (("leg_fl", -44), ("leg_fr", -18), ("leg_bl", 42), ("leg_br", 16)):
            pose[bone] = ((0, track(t, (0, 0), (0.3, angle * 1.5), (0.6, angle), (1, angle)) + kick, 0), NO_OFFSET, NO_SCALE)
        pose["tail"] = ((0, track(t, (0, 0), (0.25, 50), (0.6, -30), (1, -36)), 0), NO_OFFSET, NO_SCALE)
    return pose


def blob(action, t, hip):
    def squash(height):
        """Keeps the volume."""
        width = 1 / math.sqrt(max(height, 0.05))
        return (width, width, height)

    pose = {}
    if action == "Idle":
        pose["hips"] = ((2 * wave(t), 0, 0), NO_OFFSET, squash(1 + 0.075 * wave(t, 2)))
        pose["head"] = ((0, 6 * wave(t, 2, 0.2), 8 * wave(t)), NO_OFFSET, NO_SCALE)
        arm = 6 * wave(t)
    elif action == "Walk":
        # One hop: squash, stretch in the air, land.
        hop = max(0.0, math.sin(math.pi * track(t, (0, 0), (0.2, 0), (0.85, 1), (1, 1))))
        pose["hips"] = ((0, track(t, (0, 0), (0.35, -14), (0.75, 13), (1, 0)), 0), (0, 0, 0.3 * hop),
                        squash(track(t, (0, 0.7), (0.3, 1.26), (0.6, 1.12), (0.85, 0.95), (1, 0.7))))
        pose["head"] = ((0, track(t, (0, 0), (0.4, 16), (0.8, -14), (1, 0)), 0), NO_OFFSET, NO_SCALE)
        arm = track(t, (0, 0), (0.4, 32), (1, 0))
    elif action in ("Attack", "Cast"):
        # Flattens like a spring, shoots up and slams down in front.
        pose["hips"] = ((0, track(t, (0, 0), (0.42, -20), (0.54, 14), (0.64, 34), (0.78, 22), (1, 0)), 0),
                        (track(t, (0, 0), (0.42, -0.16), (0.62, 0.42), (0.78, 0.36), (1, 0)), 0, track(t, (0, 0), (0.44, 0), (0.54, 0.36), (0.64, 0), (1, 0))),
                        squash(track(t, (0, 1), (0.42, 0.55), (0.46, 0.55), (0.55, 1.4), (0.66, 0.6), (0.8, 1.08), (1, 1))))
        pose["head"] = ((0, track(t, (0, 0), (0.42, -26), (0.62, 24), (1, 0)), 0), NO_OFFSET, NO_SCALE)
        arm = track(t, (0, 0), (0.42, -140), (0.62, 10), (1, 0))
    elif action == "Hit":
        jolt = track(t, (0, 0), (0.2, 1), (0.45, 0.6), (1, 0))
        pose["hips"] = ((8 * jolt, -20 * jolt, 0), (-0.14 * jolt, 0, 0), squash(1 - 0.32 * jolt))
        pose["head"] = ((0, -22 * jolt, 14 * jolt), NO_OFFSET, NO_SCALE)
        arm = -40 * jolt
    else:
        # Swells, bursts and collapses into a puddle.
        height = track(t, (0, 1), (0.1, 0.8), (0.28, 1.45), (0.46, 0.14), (0.6, 0.34), (0.76, 0.17), (1, 0.17))
        width = track(t, (0, 1), (0.1, 1.15), (0.28, 1.12), (0.46, 1.6), (0.6, 1.42), (0.76, 1.6), (1, 1.62))
        pose["hips"] = (NO_ROTATION, NO_OFFSET, (width, width, height))
        pose["head"] = ((track(t, (0, 0), (0.6, 16), (1, 20)), track(t, (0, 0), (0.28, -30), (0.5, 24), (1, 20)), 0), NO_OFFSET, NO_SCALE)
        arm = track(t, (0, 0), (0.28, -110), (0.5, 14), (1, 10))
    pose["arm_l"] = ((0, arm, 0), NO_OFFSET, NO_SCALE)
    pose["arm_r"] = ((0, arm, 0), NO_OFFSET, NO_SCALE)
    return pose


def floater(action, t, hip):
    # The rings turn by whole steps of their own symmetry, so that every loop is seamless.
    pose = {"ring": ((0, 0, 180 * t), NO_OFFSET, NO_SCALE), "ring2": ((0, 0, -120 * t), NO_OFFSET, NO_SCALE)}
    if action == "Idle":
        pose["hips"] = ((5 * wave(t), 4 * wave(t, 1, 0.25), 0), (0, 0, 0.045 * wave(t)), NO_SCALE)
        arm = 12 * wave(t, 1, 0.25)
    elif action == "Walk":
        pose["hips"] = ((7 * wave(t), 20, 0), (0, 0, 0.03 * wave(t)), NO_SCALE)
        arm = 34 + 8 * wave(t)
    elif action == "Attack":
        pose["hips"] = ((0, track(t, (0, 0), (0.42, -36), (0.5, -38), (0.6, 36), (0.75, 26), (1, 0)), track(t, (0, 0), (0.42, -30), (0.6, 26), (1, 0))),
                        (track(t, (0, 0), (0.42, -0.24), (0.5, -0.25), (0.6, 0.48), (0.75, 0.4), (1, 0)), 0, track(t, (0, 0), (0.42, 0.1), (0.6, -0.04), (1, 0))), NO_SCALE)
        arm = track(t, (0, 0), (0.42, 58), (0.6, -96), (0.75, -80), (1, 0))
    elif action == "Cast":
        # Gathers its shards, then throws them outwards.
        grow = track(t, (0, 1), (0.42, 0.62), (0.5, 0.6), (0.62, 1.6), (0.8, 1.4), (1, 1))
        pose["hips"] = ((0, track(t, (0, 0), (0.42, -16), (0.6, 14), (1, 0)), 0), (0, 0, track(t, (0, 0), (0.5, 0.17), (0.62, 0.05), (1, 0))), NO_SCALE)
        for ring in ("ring", "ring2"):
            pose[ring] = (pose[ring][0], NO_OFFSET, (grow, grow, 1))
        arm = track(t, (0, 0), (0.42, -150), (0.5, -154), (0.62, -70), (1, 0))
    elif action == "Hit":
        jolt = track(t, (0, 0), (0.2, 1), (0.45, 0.6), (1, 0))
        pose["hips"] = ((26 * jolt, -30 * jolt, 24 * jolt), (-0.18 * jolt, 0, 0.03 * jolt), NO_SCALE)
        arm = 48 * jolt
    else:
        # Spins out of control, crashes and tips over. The rings fall flat around it.
        drop = track(t, (0, 0), (0.14, -0.35), (0.42, 1), (0.56, 0.72), (0.7, 1), (1, 1))
        pose["hips"] = ((track(t, (0, 0), (0.2, -30), (0.42, 44), (0.56, 26), (1, 38)), track(t, (0, 0), (0.42, 26), (1, 30)), track(t, (0, 0), (0.42, 200), (0.7, 236), (1, 236))),
                        (track(t, (0, 0), (0.42, -0.16), (1, -0.2)), 0, -max(0.0, hip - 0.24) * drop), NO_SCALE)
        spread = track(t, (0, 1), (0.42, 1.1), (0.6, 1.3), (1, 1.35))
        for ring in ("ring", "ring2"):
            pose[ring] = ((0, 0, 90 * track(t, (0, 0), (0.7, 1), (1, 1))), (0, 0, -0.1 * max(0.0, drop)), (spread, spread, 1))
        arm = track(t, (0, 0), (0.42, 60), (1, 42))
    pose["arm_l"] = ((0, arm, 0), NO_OFFSET, NO_SCALE)
    pose["arm_r"] = ((0, arm, 0), NO_OFFSET, NO_SCALE)
    return pose


def gore(action, t, hip):
    """A blob with a skull, a rib cage and an arm in it, which come along a little late."""
    pose = blob(action, t, hip)
    del pose["arm_l"], pose["arm_r"]
    if action == "Idle":
        cage, reach, turn = (3 * wave(t, 2, 0.3), 5 * wave(t, 2, 0.35), 0), 9 * wave(t, 1, 0.2), 14 * wave(t)
    elif action == "Walk":
        cage = (0, track(t, (0, 9), (0.3, -12), (0.75, 14), (1, 9)), 0)
        reach, turn = track(t, (0, 14), (0.35, -30), (0.7, -12), (1, 14)), 0
    elif action in ("Attack", "Cast"):
        cage = (0, track(t, (0, 0), (0.42, 22), (0.6, -26), (0.7, 16), (1, 0)), 0)
        # The arm grabs what the body falls on.
        reach, turn = track(t, (0, 0), (0.42, -72), (0.52, -78), (0.62, 26), (0.78, 18), (1, 0)), track(t, (0, 0), (0.42, -24), (0.62, 34), (1, 0))
    elif action == "Hit":
        jolt = track(t, (0, 0), (0.2, 1), (0.45, 0.6), (1, 0))
        cage, reach, turn = (0, 18 * jolt, 0), -46 * jolt, -20 * jolt
    else:
        cage = (track(t, (0, 0), (0.46, -30), (1, -38)), track(t, (0, 0), (0.28, -24), (0.5, 30), (1, 26)), 0)
        reach, turn = track(t, (0, 0), (0.28, -96), (0.5, 16), (1, 10)), 0
    pose["cage"] = (cage, NO_OFFSET, NO_SCALE)
    pose["arm"] = ((0, reach, turn), NO_OFFSET, NO_SCALE)
    if action == "Idle":
        # Everything starts from the first pose of Idle, so that one is still.
        still = gore_rest()
        for bone, (rotation, offset, scale) in list(pose.items()):
            base = still.get(bone, NO_ROTATION)
            pose[bone] = (tuple(a - b for a, b in zip(rotation, base)), offset, scale)
    return pose


def gore_rest():
    return {"head": (0, 6 * wave(0, 2, 0.2), 0), "cage": (3 * wave(0, 2, 0.3), 5 * wave(0, 2, 0.35), 0), "arm": (0, 9 * wave(0, 1, 0.2), 0)}


def limp(action, t, hip):
    """A dead body in the air. Every clip is the same, because it only ever flies."""
    return {
        "hips": ((0, 10 * wave(t), 0), NO_OFFSET, NO_SCALE),
        "body": ((8 * wave(t, 1, 0.2), 16 * wave(t, 1, 0.1), 10 * wave(t)), NO_OFFSET, NO_SCALE),
        "head": ((22 * wave(t, 1, 0.35), 26 * wave(t, 1, 0.3), 0), NO_OFFSET, NO_SCALE),
        "arm_l": ((58 + 34 * wave(t, 1, 0.1), 60 * wave(t, 1, 0.3), 0), NO_OFFSET, NO_SCALE),
        "arm_r": ((-64 + 30 * wave(t, 1, 0.55), 66 * wave(t, 1, 0.7), 0), NO_OFFSET, NO_SCALE),
        "leg_l": ((14, 40 * wave(t, 1, 0.45), 0), NO_OFFSET, NO_SCALE),
        "leg_r": ((-12, 44 * wave(t, 1, 0.95), 0), NO_OFFSET, NO_SCALE),
    }


RIGS = {"biped": biped, "heavy": heavy, "quad": quad, "blob": blob, "floater": floater, "gore": gore, "limp": limp}


# The Blackwood's performers, with the inverse kinematics of acting.py

def felled(angle, **more):
    """The hips of the oak while it tips over backwards around the heels of its roots."""
    a, heel, high = math.radians(angle), 34.0, 66.0
    x, z = heel * math.cos(a) - high * math.sin(a) - heel, heel * math.sin(a) + high * math.cos(a) - high
    return dict(hips=(x, 0, z), hips_r=(0, -angle, 0), limp=(min(1.0, angle / 25),), **more)


class Oak(acting.Actor):
    """Slow, and heavier than anything else. The great arm leads and the rest of the tree follows."""

    speed = 170.0
    seconds = {**acting.Actor.seconds, "Attack": 1.9, "Cast": 1.5, "Death": 1.7, "Sleep": 3.0, "Wake": 2.4}
    stance = dict(hand_r=(40, -116, 40), hand_l=(24, 92, 152))
    asleep = dict(hips=(0, 0, -36), hips_r=(0, 4, 0), body=(0, 9, 0), head=(0, 15, 0), hand_r=(46, -84, 84), hand_l=(30, 72, 128),
                  foot_fl=(6, 4, 0, 0), foot_fr=(6, -4, 0, 0), foot_bl=(-6, 4, 0, 0), foot_br=(-6, -4, 0, 0))
    # The arm swings from its right to its left, a hand above the ground, and pulls the trunk around.
    attack = [
        (0.0, {}),
        (0.26, dict(hips=(-6, 6, 2), hips_r=(3, -3, -12), body=(0, -5, -20), head=(0, 4, 24), jaw=(0, 6, 0), hand_r=(-42, -168, 132), hand_l=(44, 70, 170))),
        (0.48, dict(hips=(-10, 10, 0), hips_r=(5, -5, -20), body=(0, -8, -32), head=(0, 6, 44), jaw=(0, 16, 0), hand_r=(-86, -166, 150), hand_l=(58, 52, 176))),
        (0.54, dict(hips=(-10, 10, -2), hips_r=(5, -5, -21), body=(0, -8, -34), head=(0, 6, 46), jaw=(0, 20, 0), hand_r=(-90, -160, 146), hand_l=(58, 50, 176))),
        (0.60, dict(hips=(12, 0, -10), hips_r=(0, 7, 4), body=(0, 13, 4), head=(0, -10, -4), jaw=(0, 28, 0), hand_r=(168, -62, 44), hand_l=(6, 98, 176)), "fast"),
        (0.68, dict(hips=(14, -8, -10), hips_r=(-4, 7, 20), body=(0, 12, 34), head=(0, -8, -30), jaw=(0, 24, 0), hand_r=(136, 66, 58), hand_l=(-20, 104, 184)), "out"),
        (0.80, dict(hips=(8, -8, -6), hips_r=(-4, 5, 18), body=(0, 8, 32), head=(0, -4, -28), jaw=(0, 10, 0), hand_r=(120, 74, 62), hand_l=(-12, 104, 178))),
        (1.0, {}),
    ]
    # Lifts the arm over its crown and drives the fist into the ground, and what is down there answers.
    cast = [
        (0.0, {}),
        (0.28, dict(hips=(-6, 0, 4), hips_r=(0, -4, -4), body=(0, -8, -6), head=(0, -8, 4), jaw=(0, 14, 0), hand_r=(44, -128, 220), hand_l=(20, 100, 176))),
        (0.46, dict(hips=(-12, 0, 8), hips_r=(0, -7, -7), body=(0, -13, -9), head=(0, -14, 6), jaw=(0, 30, 0), hand_r=(8, -104, 350), hand_l=(2, 104, 196))),
        (0.53, dict(hips=(-13, 0, 9), hips_r=(0, -8, -7), body=(0, -14, -9), head=(0, -15, 6), jaw=(0, 34, 0), hand_r=(0, -100, 356), hand_l=(0, 104, 200))),
        (0.60, dict(hips=(12, 0, -20), hips_r=(0, 8, 6), body=(0, 20, 8), head=(0, -16, -6), jaw=(0, 24, 0), hand_r=(142, -66, 66), hand_l=(44, 86, 156)), "fast"),
        (0.78, dict(hips=(11, 0, -18), hips_r=(0, 8, 6), body=(0, 18, 8), head=(0, -14, -4), jaw=(0, 16, 0), hand_r=(138, -68, 64), hand_l=(40, 88, 154))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.25, dict(hips=(-8, 2, -3), hips_r=(3, -6, 6), body=(2, -9, 8), head=(-4, -10, 12), jaw=(0, 24, 0), hand_r=(16, -134, 66), hand_l=(8, 104, 170)), "out"),
        (1.0, {}),
    ]
    # Creaks, tips over backwards, crashes and bounces once. The hanged come down last.
    death = [
        (0.0, {}),
        (0.12, dict(hips=(4, 0, -4), hips_r=(0, 5, 0), body=(0, 4, 0), head=(0, -10, 0), jaw=(0, 30, 0), hand_r=(60, -120, 90), hand_l=(40, 90, 170))),
        (0.28, felled(9, body=(0, -3, 0), head=(0, -8, 4), jaw=(0, 34, 0), hand_r=(70, -130, 170), hand_l=(50, 96, 210))),
        (0.42, felled(30, body=(0, -4, 0), head=(0, -6, 6), jaw=(0, 34, 0), hand_r=(110, -120, 200), hand_l=(70, 90, 220))),
        (0.60, felled(88, body=(0, 2, 0), head=(0, 4, 8), jaw=(0, 26, 0), hand_r=(70, -150, 210), hand_l=(30, 104, 210)), "fast"),
        (0.70, felled(80, body=(0, 4, 0), head=(0, 6, 8), jaw=(0, 30, 0), hand_r=(60, -160, 170), hand_l=(20, 108, 190)), "out"),
        (0.80, felled(89, body=(0, 0, 0), head=(0, 0, 9), jaw=(0, 24, 0), hand_r=(8, -170, 160), hand_l=(6, 108, 180)), "fast"),
        (1.0, felled(90, body=(0, 0, 0), head=(0, 0, 10), jaw=(0, 22, 0), hand_r=(-4, -172, 150), hand_l=(2, 108, 176))),
    ]
    wake = [
        (0.0, asleep),
        (0.12, {**asleep, "hips": (0, 3, -35), "body": (4, 8, 4), "head": (-3, 10, 0), "jaw": (0, 6, 0)}),
        (0.20, {**asleep, "hips": (0, -4, -33), "body": (-5, 7, -5), "head": (4, 6, 0), "jaw": (0, 10, 0)}),
        (0.28, {**asleep, "hips": (0, 4, -31), "body": (5, 5, 5), "head": (-4, 0, 0), "jaw": (0, 12, 0), "hand_r": (70, -110, 70)}),
        # The fist pushes the trunk out of the ground, one root after the other.
        (0.46, dict(hips=(4, 0, -12), hips_r=(0, 8, 0), body=(0, 10, 0), head=(0, -12, 0), jaw=(0, 16, 0), hand_r=(92, -112, 40), hand_l=(40, 96, 160), foot_fl=(4, 6, 20, 0), foot_br=(-4, -6, 16, 0))),
        (0.58, dict(hips=(-2, 0, 4), hips_r=(0, -4, 0), body=(0, -8, 0), head=(0, -18, 0), jaw=(0, 34, 0), hand_r=(30, -160, 170), hand_l=(16, 112, 210), foot_fr=(0, 0, 14, 0), foot_bl=(0, 0, 12, 0))),
        (0.80, dict(hips=(-6, 0, 6), hips_r=(0, -6, 0), body=(0, -12, 3), head=(0, -22, 0), jaw=(0, 40, 0), hand_r=(6, -170, 208), hand_l=(4, 112, 226))),
        (1.0, {}),
    ]

    def pose(self, action, t):
        if action == "Sleep":
            # Breathes like an old house.
            breath = 0.5 - 0.5 * math.cos(math.tau * t)
            return acting.plus({**acting.DEFAULTS, **self.stance, **self.asleep}, hips=(0, 0, 2.5 * breath), body=(0, -2.5 * breath, 0), head=(0, -2 * breath, 0), jaw=(0, 7 * breath, 0))
        return super().pose(action, t)

    def idle(self, stance, t):
        b, look = 0.5 - 0.5 * math.cos(math.tau * t), acting.bump(t, 0.45, 0.6, 0.9)
        return acting.plus(stance, hips=(0, 2 * wave(t), -4 * b), hips_r=(1.2 * wave(t), 0, 0), body=(1.4 * wave(t), 3 * b, 3 * wave(t)), head=(4 * look, -4 * b, 13 * look), jaw=(0, 9 * b, 0),
                           hand_r=(3 * wave(t), 0, 4 * b), hand_l=(0, 3 * wave(t), 7 * b))

    def walk(self, stance, t):
        """Two roots at a time, the fist as a crutch. The whole crown rocks with it."""
        step, thump = wave(t, 1, 0.25), max(0.0, 1 - ((t * 2) % 1.0) * 3.0)
        pose = acting.plus(stance, hips=(0, 6 * wave(t), 5 * abs(wave(t)) - 6 * thump), hips_r=(4.5 * wave(t), 4, 5 * step), body=(-3 * wave(t), 5 + 4 * thump, -9 * step), head=(-4 * wave(t), -6 + 5 * thump, 4 * step),
                           jaw=(0, 9 * thump, 0), hand_r=(28 * step, 0, 3 + 18 * max(0.0, wave(t))), hand_l=(-16 * step, 6 * wave(t), 8 * abs(wave(t))))
        for foot, phase in (("foot_fl", 0.0), ("foot_br", 0.06), ("foot_fr", 0.5), ("foot_bl", 0.56)):
            s = (t + phase) % 1.0
            if s < 0.58:
                pose[foot] = (24 - 48 * s / 0.58, 0, 0, 0)
            else:
                k = (s - 0.58) / 0.42
                pose[foot] = (-24 + 48 * acting.ease(k), 0, 17 * math.sin(math.pi * k), 0)
        return pose


class Bramble(acting.Hound):
    """The thorn wolf. Prowls with its head below the sail of thorns."""

    speed = 390.0
    stance = {**acting.Hound.stance, "hips": (0, 0, -5), "head": (0, 17, 0), "jaw": (0, 6, 0)}

    def idle(self, stance, t):
        growl, look = acting.swing(t, 4), acting.bump(t, 0.3, 0.5, 0.9)
        return acting.plus(stance, hips=(1.2 * wave(t), 0.8 * wave(t), -1.4 * (0.5 - 0.5 * math.cos(math.tau * t))), body=(0, 0.6 * growl, 2 * wave(t)), head=(-10 * look, 3 * look, -22 * look),
                           jaw=(0, 2.5 * growl + 9 * look, 0), tail=(0, 5 * wave(t), 16 * wave(t)))


class Shroom(acting.Actor):
    """In pain. Waddles with its hands out, and its scream is what it throws."""

    speed = 210.0
    seconds = {**acting.Actor.seconds, "Cast": 1.0, "Attack": 1.0}
    stance = dict(hips=(0, 0, -1), hand_r=(22, -41, 38), hand_l=(22, 41, 38))
    # Claps its hands to its cheeks, swells backwards, and lets go.
    cast = [
        (0.0, {}),
        (0.26, dict(hips=(-3, 0, -3), hips_r=(0, -8, 0), body=(0, -10, 0), head=(0, -4, 0), jaw=(0, -12, 0), hand_r=(24, -26, 50), hand_l=(24, 26, 50))),
        (0.46, dict(hips=(-6, 0, 1), hips_r=(0, -14, 0), body=(0, -16, 0), head=(0, -10, 0), jaw=(0, -16, 0), hand_r=(20, -25, 58), hand_l=(20, 25, 58), foot_l=(3, 1, 0, 0), foot_r=(3, -1, 0, 0))),
        (0.54, dict(hips=(-7, 0, 1), hips_r=(0, -15, 0), body=(0, -17, 0), head=(0, -12, 0), jaw=(0, -16, 0), hand_r=(20, -25, 59), hand_l=(20, 25, 59), foot_l=(3, 1, 0, 0), foot_r=(3, -1, 0, 0))),
        (0.60, dict(hips=(9, 0, -4), hips_r=(0, 12, 0), body=(0, 16, 0), head=(0, -22, 0), jaw=(0, 26, 0), hand_r=(-6, -52, 44), hand_l=(-6, 52, 44), foot_l=(8, 1, 0, 0), foot_r=(-4, -1, 0, 10)), "fast"),
        (0.80, dict(hips=(7, 0, -4), hips_r=(0, 9, 0), body=(0, 12, 0), head=(0, -14, 0), jaw=(0, 18, 0), hand_r=(0, -50, 38), hand_l=(0, 50, 38), foot_l=(8, 1, 0, 0), foot_r=(-4, -1, 0, 8))),
        (1.0, {}),
    ]
    attack = cast
    hit = [
        (0.0, {}),
        (0.22, dict(hips=(-7, 2, -3), hips_r=(8, -16, 8), body=(6, -14, 10), head=(-14, -18, 12), jaw=(0, 24, 0), hand_r=(4, -52, 56), hand_l=(10, 50, 60)), "out"),
        (0.6, dict(hips=(-4, 1, -4), hips_r=(4, 6, 4), body=(2, 8, 4), head=(-6, 10, 4), jaw=(0, 8, 0))),
        (1.0, {}),
    ]
    death = [
        (0.0, {}),
        (0.16, dict(hips=(-4, 0, 8), hips_r=(0, -24, 6), body=(0, -18, 6), head=(0, -20, 0), jaw=(0, 30, 0), hand_r=(4, -50, 66), hand_l=(4, 50, 66), limp=(0.8,)), "out"),
        (0.44, dict(hips=(-12, 0, -8), hips_r=(10, -78, 16), body=(0, 6, 0), head=(0, 14, 0), jaw=(0, 24, 0), hand_r=(10, -54, 50), hand_l=(10, 54, 50), foot_l=(8, 4, 8, 0), foot_r=(4, -4, 4, 0), limp=(1,)), "fast"),
        (0.60, dict(hips=(-14, 0, -4), hips_r=(8, -66, 18), body=(0, -6, 0), head=(0, -10, 0), jaw=(0, 14, 0), hand_r=(4, -56, 48), hand_l=(4, 56, 48), foot_l=(12, 4, 4, 0), foot_r=(8, -4, 2, 0), limp=(1,))),
        (1.0, dict(hips=(-14, 0, -10), hips_r=(12, -80, 20), body=(0, 0, 0), head=(0, 6, 8), jaw=(0, 22, 0), hand_r=(0, -58, 44), hand_l=(0, 58, 44), foot_l=(6, 4, 0, 0), foot_r=(4, -6, 0, 0), limp=(1,))),
    ]

    def idle(self, stance, t):
        sob, shake = 0.5 - 0.5 * math.cos(math.tau * 2 * t), wave(t, 8)
        return acting.plus(stance, hips=(0, 1.4 * wave(t), -1.5 * sob), body=(2 * wave(t), 3 * sob, 0), head=(5 * wave(t), -4 * sob, 0), jaw=(0, 9 * sob, 0),
                           hand_r=(0, 0, 3 * wave(t, 2) + 0.5 * shake), hand_l=(0, 0, 3 * wave(t, 2, 0.5) + 0.5 * shake - 3 * wave(0, 2, 0.5)))

    def walk(self, stance, t):
        step = wave(t, 1, 0.25)
        feet = acting.walk_feet(t, 11, 8, (0, 0), (0, 0), 18)
        return {**acting.plus(stance, hips=(1, 4 * wave(t), 3.5 * abs(wave(t)) - 2), hips_r=(10 * wave(t), 6, 9 * step), body=(-4 * wave(t), 4, -8 * step), head=(-9 * wave(t), -6 + 6 * abs(step), 0),
                              jaw=(0, 8 + 8 * abs(step), 0), hand_r=(3 + 6 * step, 0, 8 + 5 * wave(t)), hand_l=(3 - 6 * step, 0, 8 - 5 * wave(t))), **feet}


acting.ACTORS.update(oak=Oak, bramble=Bramble, shroom=Shroom, **brood_acting.ACTORS, **gallows_acting.ACTORS, **grave_acting.ACTORS, **hero_acting.ACTORS)


def lowest_point(model, pose, height):
    """Height of the lowest vertex of a posed model, as a fraction of its rest height."""
    chains = {}
    for bone, head, parent in model.bones:
        rotation, offset, scale = pose.get(bone, (NO_ROTATION, NO_OFFSET, NO_SCALE))
        chains[bone] = [(head, rotation, tuple(o * height for o in offset), scale)] + chains.get(parent, [])
    lowest = math.inf
    for point, bone in zip(model.verts, model.weights):
        for head, rotation, offset, scale in chains[bone]:
            local = tuple((p - h) * s for p, h, s in zip(point, head, scale))
            point = tuple(r + h + o for r, h, o in zip(rotate(local, rotation), head, offset))
        lowest = min(lowest, point[2])
    return lowest / height


def sample(model, rig, action, t):
    """Pose at t from 0 to 1. Bones that the pose leaves out are at rest."""
    if rig in acting.ACTORS:
        return acting.sample(model, rig, action, t, *actions(rig)[action])
    height = model.bounds()[1][2]
    hip = next(head[2] for bone, head, _ in model.bones if bone == "hips") / height
    pose = RIGS[rig](action, t, hip)
    if action == "Death" and "hips" in pose and rig not in ("gore", "limp"):
        # Lifts wide hats, capes and shoulders out of the ground. A little sinking looks heavy rather than wrong.
        # The trunk decides where the body rests. Antlers, hats, claws and orbiting shards may sink into the ground.
        loose = ("root", "head", "arm_l", "arm_r", "ring", "ring2")
        body = model.subset(loose)
        lift = max(0.0, -0.07 - lowest_point(body, pose, height))
        rotation, offset, scale = pose["hips"]
        pose["hips"] = (rotation, (offset[0], offset[1], offset[2] + lift), scale)
    return pose
