"""Keyframed actions as plain functions of time, one set per rig. No bpy, so that they can be checked without Blender.

The rigs of the Red Courtyard have performances of their own in acting.py or beside it. They share the clip names, lengths and events.

A pose maps a bone to (rotation, offset, scale). Rotations are degrees around the model axes at the bone's head, X then Y
then Z: a positive Y leans forward or swings a hanging limb back. Offsets are fractions of the body height.
"""

import math

import acting
import acting_reaper
import acting_summoner
import boss_acting
import brood_acting
import gallows_acting
import hero_acting
import hero_acting_two
import monster_acting
import rank_acting
import wanderer_acting
import wanderers_two_acting
import weaver_acting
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
    **wanderer_acting.MORE,
    **wanderers_two_acting.MORE,
    **hero_acting.MORE,
    **monster_acting.MORE,
    **rank_acting.MORE,
    **brood_acting.MORE,
    **gallows_acting.MORE,
    **weaver_acting.MORE,
    **boss_acting.MORE,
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


RIGS = {"biped": biped, "heavy": heavy, "quad": quad, "blob": blob, "floater": floater, "gore": monster_acting.Crawler.rig, "limp": limp}


acting.ACTORS.update(**brood_acting.ACTORS, **gallows_acting.ACTORS, **hero_acting.ACTORS, **wanderer_acting.ACTORS, **wanderers_two_acting.ACTORS, **weaver_acting.ACTORS, **monster_acting.ACTORS, **rank_acting.ACTORS, **boss_acting.ACTORS)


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
