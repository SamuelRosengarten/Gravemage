"""Performances of the monsters that were sculpted anew beside the heroes. Registered by animations.py, played by acting.py.

Lengths, names and the moment of the blow, 0.6 of Attack and Cast, are those of the game. Each of them has one habit of its own in
Idle, a wind-up that changes its outline, and a fall that says what it was.
"""

import math

import numpy as np

import acting
import brood_acting
from acting import TAU, bump, ease, plus, swing

def in_the_world(keys):
    """Keys whose `aim` and `edge` are directions in the world. acting.py wants them as seen from the chest, which leans a lot in a blow."""
    result = []
    for time, pose, *kind in keys:
        if "aim" in pose:
            chest = acting.matrix(pose.get("hips_r", (0, 0, 0))) @ acting.matrix(pose.get("body", (0, 0, 0)))
            pose = {**pose, **{name: tuple(float(c) for c in chest.T @ np.array(pose[name], float)) for name in ("aim", "edge") if name in pose}}
        result.append((time, pose, *kind))
    return result


class Wolf(acting.Actor):
    """The bramble holds the reins. Everything begins with a pull at the head, and the wolf comes after it."""

    speed = 390.0
    seconds = {**acting.Actor.seconds, "Attack": 1.1, "Walk": 0.5}
    stance = dict(hips=(0, 0, -5), hips_r=(0, 5, 0), body=(0, 2, 0), head=(0, 13, 4), jaw=(0, 2, 0), tail=(0, -6, 0),
                  foot_fl=(7, 1, 0, 0), foot_fr=(-5, 0, 0, 0), foot_bl=(-6, 1, 0, 0), foot_br=(6, 0, 0, 0))
    attack = [
        (0.0, {}),
        # The reins tighten: the head is torn back and up, the hind legs fold
        (0.14, dict(hips=(-4, 0, -9), hips_r=(0, 6, 0), body=(0, -3, 0), head=(6, -22, -10), jaw=(0, 6, 0), tail=(0, 16, 0), foot_fl=(10, 2, 0, 0), foot_fr=(4, -1, 0, 0))),
        (0.40, dict(hips=(-19, 0, -19), hips_r=(0, 17, 0), body=(0, 6, 0), head=(0, -24, 0), jaw=(0, 20, 0), tail=(0, 40, 0), foot_fl=(13, 4, 0, 0), foot_fr=(8, -4, 0, 0), foot_bl=(-9, 4, 0, 0), foot_br=(0, -3, 0, 0))),
        (0.53, dict(hips=(-23, 0, -21), hips_r=(0, 19, 0), body=(0, 7, 0), head=(0, -28, 0), jaw=(0, 27, 0), tail=(0, 46, 0), foot_fl=(13, 4, 0, 0), foot_fr=(8, -4, 0, 0), foot_bl=(-9, 4, 0, 0), foot_br=(0, -3, 0, 0))),
        # and let go
        (0.60, dict(hips=(20, 0, 13), hips_r=(0, -15, 0), body=(0, -7, 0), head=(0, 2, 0), jaw=(0, 34, 0), tail=(0, -22, 0), foot_fl=(50, 5, 30, -35), foot_fr=(44, -5, 23, -35), foot_bl=(-30, 2, 1, 60), foot_br=(-24, -2, 1, 60)), "fast"),
        (0.655, dict(hips=(27, 0, 9), hips_r=(0, 4, 0), body=(0, 5, 0), head=(0, 16, 0), jaw=(0, -12, 0), tail=(0, 2, 0), foot_fl=(48, 4, 6, -10), foot_fr=(42, -4, 3, 0), foot_bl=(-20, 3, 20, 80), foot_br=(-14, -3, 16, 80)), "out"),
        # It has something between its teeth, and shakes it
        (0.73, dict(hips=(20, 0, -6), hips_r=(4, 13, 7), body=(5, 6, 5), head=(26, 12, 24), jaw=(0, -10, 0), tail=(0, 14, -12), foot_fl=(34, 4, 0, 0), foot_fr=(28, -4, 0, 0), foot_bl=(8, 4, 0, 8), foot_br=(14, -4, 0, 8))),
        (0.80, dict(hips=(18, 0, -7), hips_r=(-4, 13, -7), body=(-5, 6, -5), head=(-26, 10, -24), jaw=(0, -10, 0), tail=(0, 12, 14), foot_fl=(34, 4, 0, 0), foot_fr=(28, -4, 0, 0), foot_bl=(8, 4, 0, 0), foot_br=(14, -4, 0, 0))),
        (0.88, dict(hips=(12, 0, -8), hips_r=(2, 9, 3), body=(2, 3, 2), head=(10, 4, 10), jaw=(0, 8, 0), foot_fl=(24, 2, 6, 0), foot_fr=(22, -2, 0, 0), foot_bl=(4, 2, 0, 0), foot_br=(10, -2, 4, 0))),
        (1.0, {}),
    ]
    cast = attack
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-13, -5, -4), hips_r=(15, -11, 17), body=(8, -8, 10), head=(28, -30, 38), jaw=(0, 30, 0), tail=(0, 34, 10), foot_fl=(-3, 3, 13, 10), foot_fr=(-9, -3, 0, 0), foot_bl=(-9, 4, 0, 0), foot_br=(0, -5, 0, 0)), "out"),
        (0.55, dict(hips=(-9, -3, -12), hips_r=(7, 8, 9), body=(3, 4, 4), head=(8, 20, 12), jaw=(0, 12, 0), tail=(0, 10, 0), foot_fl=(1, 4, 0, 0), foot_fr=(-9, -3, 0, 0), foot_bl=(-9, 4, 0, 0), foot_br=(0, -5, 0, 0))),
        (1.0, {}),
    ]
    # Torn upright by what is in it, dropped, and folded together like a spider
    death = [
        (0.0, {}),
        (0.15, dict(hips=(-8, 0, 13), hips_r=(16, -38, 8), body=(6, -14, 6), head=(10, -46, 12), jaw=(0, 36, 0), tail=(0, 52, 0), foot_fl=(12, 4, 30, -40), foot_fr=(6, -4, 24, -40), foot_bl=(-2, 3, 0, 0), foot_br=(4, -3, 0, 0)), "out"),
        (0.36, dict(hips=(-12, 0, -24), hips_r=(94, -4, 22), body=(0, 10, 0), head=(0, 30, 6), jaw=(0, 30, 0), tail=(0, -24, 0), foot_fl=(20, 0, 2, 0), foot_fr=(14, 0, 0, 0), foot_bl=(-18, 0, 4, 0), foot_br=(-8, 0, 0, 0), limp=(1,)), "fast"),
        (0.47, dict(hips=(-13, 0, -17), hips_r=(76, 2, 26), body=(0, -8, 0), head=(0, -22, 8), jaw=(0, 10, 0), tail=(0, 16, 0), foot_fl=(28, 0, 6, 0), foot_fr=(8, 0, 2, 0), foot_bl=(-28, 0, 6, 0), foot_br=(-6, 0, 0, 0), limp=(1,)), "out"),
        (0.62, dict(hips=(-14, 0, -25), hips_r=(90, 0, 28), body=(0, 6, 0), head=(0, 18, 8), jaw=(0, 30, 0), tail=(0, -14, 0), foot_fl=(4, 0, 8, 0), foot_fr=(12, 0, 2, 0), foot_bl=(-2, 0, 8, 0), foot_br=(-10, 0, 2, 0), limp=(1,))),
        (0.80, dict(hips=(-14, 0, -25), hips_r=(93, 0, 29), body=(0, 16, 0), head=(0, 34, 8), jaw=(0, 34, 0), tail=(0, -40, 0), foot_fl=(-16, 0, 22, 0), foot_fr=(-10, 0, 17, 0), foot_bl=(16, 0, 22, 0), foot_br=(12, 0, 16, 0), limp=(1,))),
        (1.0, dict(hips=(-14, 0, -26), hips_r=(94, 0, 29), body=(0, 20, 0), head=(0, 40, 8), jaw=(0, 30, 0), tail=(0, -50, 0), foot_fl=(-20, 0, 26, 0), foot_fr=(-14, 0, 20, 0), foot_bl=(20, 0, 26, 0), foot_br=(16, 0, 20, 0), limp=(1,))),
    ]

    def idle(self, stance, t):
        pant, pull, snarl = swing(t, 4), bump(t, 0.50, 0.545, 0.72), bump(t, 0.56, 0.64, 0.9)
        return plus(stance, hips=(-2.5 * pull, 0.8 * swing(t), -0.9 * (1 - math.cos(TAU * t))), body=(0, 1.1 * pant - 3 * pull, 2 * swing(t)), head=(16 * pull, -24 * pull + 9 * snarl - 1.2 * pant, -26 * pull),
                    jaw=(0, 3 * pant + 12 * snarl, 0), tail=(0, 4 * swing(t) + 14 * pull, 11 * swing(t, 2)))

    def walk(self, stance, t):
        """A gallop that folds it in the middle and throws it apart again. One foreleg does not carry any more."""
        fold = swing(t, 1, 0.30)
        pose = plus(stance, hips=(0, 0, 3 + 6.0 * max(0, swing(t, 2, -0.12))), hips_r=(3 * swing(t), 12 * swing(t, 1, 0.3), 0), body=(0, 11 * swing(t, 1, 0.0), 0), head=(-3 * swing(t), -7 - 15 * fold, 0), jaw=(0, 7 + 8 * swing(t, 1, 0.1), 0),
                    tail=(0, 20 * swing(t, 1, 0.05), 8 * swing(t)))
        for foot, phase, side in (("foot_fl", 0.42, 1), ("foot_fr", 0.58, 0), ("foot_bl", 0.90, 1), ("foot_br", 0.02, 0)):
            s, lame = (t + phase) % 1.0, foot == "foot_fr"
            stride, lift, carry = (20, 21, 0.30) if lame else (28, 16, 0.42)
            if s < carry:
                pose[foot] = (stride * (1 - 2 * s / carry), side, 0, 85 * max(0, s / carry - 0.6))
            else:
                k = (s - carry) / (1 - carry)
                pose[foot] = (-stride + 2 * stride * ease(k), side, lift * math.sin(math.pi * k), 34 * (1 - k))
        return pose


class Crawler:
    """The blood slime, for animations.RIGS: a pool that gives way, and a dead man in it who does not. Channels are rotations and then
    offsets in shares of his height. mass: height and width of the pool, which the bones in it do not take part in."""

    stance = dict(mass=(1, 1), hips=(0,) * 6, cage=(0,) * 6, head=(0,) * 6, jaw=(0,) * 6, arm=(0,) * 6, fore=(0,) * 6, arm_b=(0,) * 6, fore_b=(0,) * 6)
    attack = [
        (0.0, {}),
        (0.16, dict(mass=(0.86, 1.07), hips=(0, 0, 0, -0.05, 0, 0), cage=(0, 8, 0, 0, 0, 0), head=(0, 12, 0, 0, 0, 0), arm=(0, 10, -10, 0, 0, 0), arm_b=(0, 4, 8, 0, 0, 0))),
        # He climbs out of it as far as it lets him
        (0.42, dict(mass=(1.26, 0.88), hips=(0, -7, 0, -0.14, 0, 0), cage=(0, -42, 0, 0, 0, 0.10), head=(0, -34, 0, -0.10, 0, 0.30), jaw=(0, 26, 0, 0, 0, 0), arm=(-16, -84, -22, 0, 0, 0), fore=(0, -38, 20, 0, 0, 0), arm_b=(16, -78, 22, 0, 0, 0), fore_b=(0, -44, -20, 0, 0, 0))),
        (0.53, dict(mass=(1.33, 0.86), hips=(0, -9, 0, -0.16, 0, 0), cage=(0, -48, 0, 0, 0, 0.12), head=(0, -38, 0, -0.13, 0, 0.35), jaw=(0, 34, 0, 0, 0, 0), arm=(-18, -92, -24, 0, 0, 0), fore=(0, -44, 20, 0, 0, 0), arm_b=(18, -86, 24, 0, 0, 0), fore_b=(0, -50, -20, 0, 0, 0))),
        (0.60, dict(mass=(0.60, 1.28), hips=(0, 0, 0, 0.42, 0, 0), cage=(0, 11, 0, 0.08, 0, 0.0), head=(0, 10, 0, 0.12, 0, -0.03), jaw=(0, 22, 0, 0, 0, 0), arm=(0, 2, 16, 0, 0, 0), fore=(0, 2, 8, 0, 0, 0), arm_b=(0, -14, -14, 0, 0, 0), fore_b=(0, -6, -8, 0, 0, 0)), "fast"),
        (0.70, dict(mass=(0.78, 1.16), hips=(0, 0, 0, 0.42, 0, 0), cage=(0, 8, 0, 0.08, 0, 0.0), head=(0, 24, 0, 0.10, 0, 0.0), jaw=(0, -18, 0, 0, 0, 0), arm=(0, 3, 26, 0, 0, 0), fore=(0, 4, 18, 0, 0, 0), arm_b=(0, -11, -22, 0, 0, 0), fore_b=(0, -4, -16, 0, 0, 0)), "out"),
        # He takes back with him what he has caught
        (0.86, dict(mass=(1.10, 0.97), hips=(0, -2, 0, 0.13, 0, 0), cage=(0, -8, 0, -0.03, 0, 0), head=(0, 10, 0, 0, 0, 0), jaw=(0, -10, 0, 0, 0, 0), arm=(0, 4, -12, 0, 0, 0), arm_b=(0, 0, 12, 0, 0, 0))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.2, dict(mass=(0.72, 1.14), hips=(7, -8, 5, -0.14, 0, 0), cage=(12, -24, 14, 0, 0, 0), head=(-10, -34, 24, 0, 0, 0), jaw=(0, 30, 0, 0, 0, 0), arm=(0, -62, -30, 0, 0, 0), fore=(0, -30, 0, 0, 0, 0), arm_b=(0, -20, 26, 0, 0, 0)), "out"),
        (0.5, dict(mass=(1.12, 0.95), hips=(-3, 3, 2, -0.07, 0, 0), cage=(-5, 9, 4, 0, 0, 0), head=(6, 14, 6, 0, 0, 0), jaw=(0, 8, 0, 0, 0, 0), arm=(0, 8, -10, 0, 0, 0), arm_b=(0, 0, 8, 0, 0, 0))),
        (1.0, {}),
    ]
    death = [
        (0.0, {}),
        (0.10, dict(mass=(0.78, 1.10), cage=(0, -10, 0, 0, 0, 0), head=(0, -20, 0, 0, 0, 0), jaw=(0, 26, 0, 0, 0, 0), arm=(0, -24, 0, 0, 0, 0)), "out"),
        # It lets go of him. For a moment he stands free
        (0.27, dict(mass=(1.34, 0.94), cage=(6, -50, 8, 0, 0, 0.12), head=(0, -44, 10, -0.14, 0, 0.36), jaw=(0, 38, 0, 0, 0, 0), arm=(-10, -110, 0, 0, 0, 0), fore=(0, -30, 0, 0, 0, 0), arm_b=(10, -96, 0, 0, 0, 0), fore_b=(0, -30, 0, 0, 0, 0))),
        (0.44, dict(mass=(0.20, 1.50), cage=(-12, 6, 10, 0, 0, -0.16), head=(14, 16, 16, 0.05, 0, -0.18), jaw=(0, 20, 0, 0, 0, 0), arm=(0, -58, 6, 0, 0, 0), fore=(0, -52, 0, 0, 0, 0), arm_b=(0, 10, 18, 0, 0, 0), fore_b=(0, -6, 10, 0, 0, 0)), "fast"),
        (0.56, dict(mass=(0.32, 1.40), cage=(-16, 0, 12, 0, 0, -0.22), head=(22, 8, 18, 0.05, 0, -0.26), jaw=(0, 24, 0, 0, 0, 0), arm=(0, -86, 6, 0, 0, 0), fore=(0, -30, 0, 0, 0, 0), arm_b=(0, -6, 22, 0, 0, 0), fore_b=(0, -8, 10, 0, 0, 0)), "out"),
        # One hand is the last that goes under
        (0.78, dict(mass=(0.13, 1.56), cage=(-20, 4, 14, 0, 0, -0.52), head=(30, 14, 20, 0.05, 0, -0.44), jaw=(0, 28, 0, 0, 0, 0), arm=(0, -98, 4, 0, 0, 0), fore=(0, -16, 0, 0, 0, 0), arm_b=(0, -22, 24, 0, 0, 0), fore_b=(0, -8, 10, 0, 0, 0))),
        (0.90, dict(mass=(0.12, 1.58), cage=(-21, 5, 14, 0, 0, -0.58), head=(32, 15, 20, 0.05, 0, -0.46), jaw=(0, 28, 0, 0, 0, 0), arm=(0, -32, 12, 0, 0, 0), fore=(0, 2, 4, 0, 0, 0), arm_b=(0, -26, 24, 0, 0, 0), fore_b=(0, -8, 10, 0, 0, 0)), "fast"),
        (1.0, dict(mass=(0.12, 1.60), cage=(-21, 5, 14, 0, 0, -0.58), head=(32, 15, 20, 0.05, 0, -0.46), jaw=(0, 28, 0, 0, 0, 0), arm=(0, -28, 12, 0, 0, 0), fore=(0, 2, 4, 0, 0, 0), arm_b=(0, -26, 24, 0, 0, 0), fore_b=(0, -8, 10, 0, 0, 0))),
    ]

    @classmethod
    def channels(cls, action, t):
        zero = cls.stance
        if action == "Idle":
            heave, grope = (1 - math.cos(TAU * 2 * t)) / 2, bump(t, 0.35, 0.55, 0.9)
            return plus(zero, mass=(0.09 * heave, -0.04 * heave), cage=(2.5 * swing(t), -5 * heave, 2 * swing(t), 0, 0, 0), head=(7 * grope, -4 * heave - 8 * grope, 16 * swing(t) * (1 - grope) - 22 * grope, 0, 0, 0), jaw=(0, 7 * heave + 12 * grope, 0, 0, 0, 0),
                        arm=(0, -18 * grope - 3 * heave, 20 * grope, 0, 0, 0), fore=(0, -16 * grope, 16 * swing(t, 2) * grope, 0, 0, 0), arm_b=(0, -2 * heave, 0, 0, 0, 0), fore_b=(0, 2 * heave, 0, 0, 0, 0))
        if action == "Walk":
            # Hand over hand. One carries back along the ground while the other one reaches over it
            pull = swing(t, 1, 0.25)
            r, l = max(0.0, swing(t, 1, 0.0)), max(0.0, swing(t, 1, 0.5))
            lurch = abs(swing(t))
            return plus(zero, mass=(0.17 * lurch - 0.10, -0.07 * lurch + 0.05), hips=(3 * swing(t), 2, 4 * pull, 0.05 * lurch, 0, 0), cage=(-9 * swing(t), 7 - 12 * lurch, -13 * pull, 0.03 * lurch, 0, 0), head=(5 * swing(t), 4 - 12 * lurch, 9 * pull, 0.03 * lurch, 0, 0), jaw=(0, 6 + 14 * lurch, 0, 0, 0, 0),
                        arm=(0, 7 - 44 * r, -24 * pull - 6, 0, 0, 0), fore=(0, 2 - 18 * r, -10 * pull, 0, 0, 0), arm_b=(0, 2 - 50 * l, -24 * pull + 6, 0, 0, 0), fore_b=(0, -16 * l, -10 * pull, 0, 0, 0))
        return acting.blend({"Cast": cls.attack}.get(action) or getattr(cls, action.lower()), zero, t)

    @classmethod
    def rig(cls, action, t, hip):
        pose = cls.channels(action, t)
        high, wide = pose.pop("mass")
        result = {bone: (tuple(v[:3]), tuple(v[3:]), (1, 1, 1)) for bone, v in pose.items()}
        result["pool"] = ((0, 0, 0), (0, 0, 0), (wide, wide, high))
        return result


class Shroom(acting.Actor):
    """Two wills in one body. The fungus goes where it wants to, and what is left of him stumbles along below it and mouths for help."""

    speed = 210.0
    seconds = {**acting.Actor.seconds, "Cast": 1.0, "Attack": 1.0}
    stance = dict(hips=(0, 0, -3), hips_r=(0, 6, 4), body=(0, 8, -6), head=(0, -8, 3), hand_r=(12, -24, 32), hand_l=(9, 26, 29), foot_l=(4, 1, 0, 0), foot_r=(-5, -1, 0, 0))
    # It bends him backwards, swells on its stalk while he holds on to his head, and is flung over his shoulders like a bell
    cast = [
        (0.0, {}),
        (0.18, dict(hips=(1, 0, -8), hips_r=(0, 12, 2), body=(0, 14, -3), head=(0, 10, 0), jaw=(0, -8, 0), hand_r=(20, -11, 42), hand_l=(20, 12, 41))),
        (0.42, dict(hips=(-6, 0, -3), hips_r=(0, -14, 0), body=(0, -22, 0), head=(-5, -34, 0), jaw=(0, 14, 0), hand_r=(20, -9, 50), hand_l=(20, 11, 49), foot_l=(6, 1, 0, 0), foot_r=(-9, -2, 0, 12))),
        (0.53, dict(hips=(-8, 0, -3), hips_r=(0, -17, 0), body=(0, -26, 0), head=(5, -41, 0), jaw=(0, 20, 0), hand_r=(20, -9, 51), hand_l=(20, 11, 50), foot_l=(6, 1, 0, 0), foot_r=(-9, -2, 0, 14))),
        (0.60, dict(hips=(8, 0, -8), hips_r=(0, 20, 0), body=(0, 30, 0), head=(0, 36, 0), jaw=(0, 30, 0), hand_r=(-12, -34, 46), hand_l=(-12, 34, 46), foot_l=(12, 1, 0, 0), foot_r=(-9, -2, 2, 30)), "fast"),
        (0.70, dict(hips=(9, 0, -11), hips_r=(0, 24, 0), body=(0, 33, 0), head=(0, 26, 0), jaw=(0, 36, 0), hand_r=(-16, -32, 36), hand_l=(-16, 32, 36), foot_l=(12, 1, 0, 0), foot_r=(-9, -2, 2, 32)), "out"),
        (0.84, dict(hips=(5, 2, -7), hips_r=(3, 12, 0), body=(5, 18, 0), head=(-9, 2, 0), jaw=(0, 12, 0), hand_r=(4, -30, 28), hand_l=(6, 30, 26), foot_l=(12, 1, 0, 0), foot_r=(-7, -2, 3, 12))),
        (1.0, {}),
    ]
    attack = cast
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-9, 3, -4), hips_r=(8, -16, 12), body=(8, -18, 14), head=(-22, -24, 8), jaw=(0, 32, 0), hand_r=(4, -33, 46), hand_l=(12, 31, 50), foot_r=(-12, -2, 0, 0)), "out"),
        (0.5, dict(hips=(-7, 2, -7), hips_r=(3, 6, 8), body=(2, 14, 4), head=(18, 16, 2), jaw=(0, 10, 0), hand_r=(10, -28, 30), hand_l=(14, 27, 28), foot_r=(-12, -2, 0, 0))),
        (1.0, {}),
    ]
    # His knees go first. Then it sits down on what is left of him, and is a mushroom again
    death = [
        (0.0, {}),
        (0.14, dict(hips=(-5, 0, 0), hips_r=(6, -18, 10), body=(6, -20, 8), head=(-16, -28, 0), jaw=(0, 34, 0), hand_r=(8, -36, 60), hand_l=(8, 36, 60), foot_r=(-8, -2, 0, 0)), "out"),
        (0.34, dict(hips=(-1, 0, -19), hips_r=(0, 0, 4), body=(0, 6, 0), head=(12, 8, 0), jaw=(0, 20, 0), hand_r=(8, -26, 38), hand_l=(10, 26, 38), foot_l=(-12, 2, 0, 75), foot_r=(-15, -2, 0, 75)), "fast"),
        (0.48, dict(hips=(0, 0, -20), hips_r=(0, 4, 4), body=(0, -6, 0), head=(-12, -14, 0), jaw=(0, 10, 0), hand_r=(14, -14, 42), hand_l=(14, 15, 42), foot_l=(-12, 2, 0, 75), foot_r=(-15, -2, 0, 75))),
        (0.68, dict(hips=(-2, 0, -25), hips_r=(0, 16, 4), body=(0, 50, 0), head=(5, -22, 0), jaw=(0, 24, 0), hand_r=(14, -28, 24), hand_l=(16, 28, 24), foot_l=(-12, 3, 0, 78), foot_r=(-15, -3, 0, 78)), "fast"),
        (0.78, dict(hips=(-2, 0, -25), hips_r=(0, 14, 4), body=(0, 46, 0), head=(-4, -36, 0), jaw=(0, 20, 0), hand_r=(16, -30, 22), hand_l=(18, 30, 22), foot_l=(-12, 3, 0, 78), foot_r=(-15, -3, 0, 78)), "out"),
        (1.0, dict(hips=(-2, 0, -27), hips_r=(0, 18, 4), body=(0, 56, 0), head=(3, -54, 0), jaw=(0, 26, 0), hand_r=(18, -32, 22), hand_l=(20, 32, 22), foot_l=(-12, 3, 0, 80), foot_r=(-15, -3, 0, 80))),
    ]

    def idle(self, stance, t):
        sob, sway, look = 0.5 - 0.5 * math.cos(TAU * 3 * t), swing(t), bump(t, 0.45, 0.6, 0.85)
        return plus(stance, hips=(0, 1.0 * sway, -0.8 * sob), body=(2 * sway, 2.5 * sob, 3 * sway), head=(-6 * sway, -3 * sob + 7 * look, 10 * look), jaw=(0, 8 * sob + 16 * look, 0), hand_r=(0, 0, 1.2 * sob), hand_l=(5 * look, -6 * look, 9 * look + 1.2 * sob))

    def walk(self, stance, t):
        """The cap falls forward, and his feet are always a little too late for it."""
        step, fall = swing(t, 1, 0.25), abs(swing(t, 1, 0.25))
        feet = acting.walk_feet(t, 14, 7, (0, 1), (0, -1), 24)
        return {**plus(stance, hips=(4, 2.5 * swing(t), 2.4 * (1 - fall) - 3), hips_r=(7 * swing(t), 12, 10 * step), body=(-6 * swing(t), 8 + 4 * fall, -12 * step), head=(-11 * swing(t, 1, -0.08), 8 - 9 * fall, 2 * step),
                       jaw=(0, 7 + 9 * fall, 0), hand_r=(-3 - 9 * step, 1, -3), hand_l=(-3 + 9 * step, -1, -3)), **feet}


class Oathbound(acting.Actor):
    """He drags the sword because he cannot let go of it. Each blow is lifted by the whole body, and then the sword takes him along."""

    speed = 290.0
    seconds = {**acting.Actor.seconds, "Attack2": 1.1}
    stance = dict(hips=(-1, 0, -5), hips_r=(0, 5, -16), body=(0, 15, -8), head=(5, -12, 20), hand_r=(-3, -37, 62), aim=(-0.34, -0.50, -0.80), edge=(0.85, -0.1, -0.5),
                  hand_l=(21, 24, 74), shield=(0, -16, 12), foot_l=(12, 2, 0, 0), foot_r=(-12, -3, 0, 0))
    attack = in_the_world([
        (0.0, {}),
        # It comes off the ground behind him, and for a moment it is too heavy
        (0.18, dict(hips=(-4, 0, -9), hips_r=(0, 4, -32), body=(-4, 12, -24), head=(4, -8, 46), hand_r=(-12, -40, 70), aim=(-0.66, -0.52, -0.52), edge=(0.6, -0.2, -0.7), hand_l=(30, 14, 84), shield=(0, -8, 8), foot_r=(-16, -4, 0, 0))),
        (0.42, dict(hips=(-10, 0, -2), hips_r=(0, -11, -36), body=(-8, -20, -24), head=(0, 10, 50), hand_r=(-10, -24, 134), aim=(-0.78, 0.02, 0.60), edge=(0.6, 0, 0.8), hand_l=(37, 16, 104), shield=(0, -34, 0), foot_l=(14, 2, 0, 0), foot_r=(-20, -4, 0, 0))),
        (0.53, dict(hips=(-13, 0, -1), hips_r=(0, -14, -39), body=(-9, -25, -27), head=(0, 12, 54), hand_r=(-12, -21, 138), aim=(-0.90, 0.06, 0.42), edge=(0.45, 0, 0.9), hand_l=(38, 16, 108), shield=(0, -38, 0), foot_l=(18, 2, 9, -20), foot_r=(-20, -4, 0, 0))),
        (0.60, dict(hips=(17, 0, -15), hips_r=(0, 21, 18), body=(6, 32, 18), head=(0, -28, -24), hand_r=(50, -15, 72), aim=(0.95, 0.10, -0.30), edge=(-0.3, 0, -0.95), hand_l=(-4, 36, 72), shield=(0, 0, 50), foot_l=(37, 3, 0, 0), foot_r=(-20, -4, 3, 30)), "fast"),
        # The point is in the ground, and he hangs on it
        (0.69, dict(hips=(20, 0, -21), hips_r=(0, 27, 22), body=(8, 40, 20), head=(6, -26, -26), hand_r=(47, -12, 66), aim=(0.93, 0.14, -0.23), edge=(-0.3, 0, -0.95), hand_l=(-8, 38, 66), shield=(0, 0, 58), foot_l=(37, 3, 0, 0), foot_r=(-20, -4, 4, 38)), "out"),
        (0.80, dict(hips=(18, 0, -19), hips_r=(0, 22, 8), body=(3, 34, 8), head=(-4, -24, -8), hand_r=(40, -17, 66), aim=(0.93, 0.04, -0.26), edge=(-0.3, 0, -0.95), hand_l=(6, 34, 70), shield=(0, -4, 36), foot_l=(37, 3, 0, 0), foot_r=(-20, -4, 3, 28))),
        (0.91, dict(hips=(4, 0, -11), hips_r=(0, 6, -18), body=(0, 14, -12), head=(5, -10, 24), hand_r=(10, -38, 66), aim=(0.20, -0.75, -0.60), edge=(0.6, -0.5, 0.2), hand_l=(20, 26, 74), foot_l=(23, 3, 5, 0), foot_r=(-14, -4, 0, 8))),
        (1.0, {}),
    ])
    cast = attack
    # From his left to his right, as wide as the sword is long. Lower, and with the shield swept out of its way
    attack2 = in_the_world([
        (0.0, {}),
        (0.09, dict(hips=(-1, 0, -7), hips_r=(0, 5, -6), body=(0, 14, 0), head=(2, -12, 6), hand_r=(12, -32, 80), aim=(0.60, -0.76, -0.10), edge=(0.8, 0, 0.3), hand_l=(16, 32, 78), shield=(0, -12, 26))),
        (0.20, dict(hips=(-2, 0, -9), hips_r=(0, 6, 8), body=(0, 14, 12), head=(0, -12, -14), hand_r=(24, -12, 74), aim=(0.20, 0.80, -0.20), edge=(0.8, 0, 0.3), hand_l=(10, 38, 80), shield=(0, -10, 40))),
        (0.42, dict(hips=(-7, 3, -12), hips_r=(0, 2, 36), body=(4, 8, 36), head=(0, -6, -62), hand_r=(18, 22, 92), aim=(-0.55, 0.82, 0.10), edge=(0.1, 0.2, 1), hand_l=(-12, 42, 84), shield=(0, -12, 62), foot_l=(-4, 4, 0, 0), foot_r=(8, -5, 0, 0))),
        (0.53, dict(hips=(-9, 4, -13), hips_r=(0, 0, 40), body=(5, 6, 41), head=(0, -4, -70), hand_r=(14, 25, 93), aim=(-0.68, 0.72, 0.12), edge=(0.1, 0.2, 1), hand_l=(-15, 42, 84), shield=(0, -12, 66), foot_l=(-4, 4, 0, 0), foot_r=(14, -5, 7, -16))),
        (0.60, dict(hips=(12, -2, -16), hips_r=(0, 14, -14), body=(-4, 20, -16), head=(0, -20, 22), hand_r=(50, -18, 76), aim=(0.97, -0.20, -0.14), edge=(0.1, 0.1, 1), hand_l=(8, 34, 72), shield=(0, 0, 20), foot_l=(-6, 4, 2, 24), foot_r=(30, -6, 0, 0)), "fast"),
        (0.69, dict(hips=(13, -5, -17), hips_r=(0, 15, -46), body=(-8, 18, -42), head=(0, -16, 66), hand_r=(16, -52, 72), aim=(-0.10, -0.98, -0.16), edge=(0.1, 0.1, 1), hand_l=(30, 14, 74), shield=(0, -10, 0), foot_l=(-6, 4, 4, 34), foot_r=(30, -6, 0, 0)), "out"),
        (0.84, dict(hips=(9, -3, -12), hips_r=(0, 10, -38), body=(-4, 16, -28), head=(3, -12, 50), hand_r=(0, -48, 62), aim=(-0.50, -0.78, -0.40), edge=(0.4, 0, 0.9), hand_l=(28, 18, 74), foot_l=(2, 4, 5, 10), foot_r=(20, -6, 0, 0))),
        (1.0, {}),
    ])
    hit = in_the_world([
        (0.0, {}),
        (0.2, dict(hips=(-11, 2, -5), hips_r=(4, -15, 10), body=(10, -18, 18), head=(-20, -26, 10), hand_r=(-10, -42, 72), aim=(-0.5, -0.8, -0.3), hand_l=(16, 40, 92), shield=(20, -30, 30), foot_l=(8, 3, 6, 0), foot_r=(-22, -4, 0, 0)), "out"),
        (0.55, dict(hips=(-8, 1, -11), hips_r=(2, 10, -4), body=(4, 22, 2), head=(6, 4, 16), hand_r=(-6, -38, 62), hand_l=(24, 28, 72), shield=(6, -10, 16), foot_l=(4, 3, 0, 0), foot_r=(-22, -4, 0, 0))),
        (1.0, {}),
    ])
    # Falls on his knees, tries to get up because he has sworn it, and then falls on his face
    death = in_the_world([
        (0.0, {}),
        (0.12, dict(hips=(-7, 0, -2), hips_r=(0, -14, 4), body=(6, -20, 8), head=(-12, -30, 10), hand_r=(-10, -44, 76), hand_l=(12, 42, 92), shield=(10, -30, 30), foot_r=(-16, -3, 0, 0)), "out"),
        (0.28, dict(hips=(2, 0, -31), hips_r=(0, 4, -2), body=(0, 26, 0), head=(0, 18, 4), hand_r=(14, -32, 56), aim=(0.5, -0.8, -0.3), hand_l=(22, 30, 62), shield=(0, 0, 20), foot_l=(-14, 3, 0, 72), foot_r=(-20, -4, 0, 72)), "fast"),
        (0.46, dict(hips=(0, 0, -23), hips_r=(0, 2, -14), body=(0, 2, -10), head=(4, -24, 20), hand_r=(28, -22, 92), aim=(0.16, -0.10, -0.98), edge=(0, 1, 0), hand_l=(26, 22, 84), shield=(0, -20, 10), foot_l=(14, 3, 0, 0), foot_r=(-22, -4, 0, 62))),
        (0.54, dict(hips=(1, 0, -23), hips_r=(0, 4, -14), body=(4, 4, -12), head=(-4, -20, 22), hand_r=(28, -22, 92), aim=(0.20, -0.14, -0.97), edge=(0, 1, 0), hand_l=(26, 22, 84), shield=(0, -20, 10), foot_l=(14, 3, 0, 0), foot_r=(-22, -4, 0, 64))),
        (0.74, dict(hips=(18, 0, -54), hips_r=(8, 76, 10), body=(0, 12, 8), head=(0, -18, 26), hand_r=(22, -48, 118), aim=(0.3, -0.9, 0.3), hand_l=(10, 46, 110), shield=(0, 60, 0), foot_l=(-18, 5, 2, 80), foot_r=(-22, -6, 2, 80), limp=(0.6,)), "fast"),
        (0.83, dict(hips=(19, 0, -50), hips_r=(7, 71, 10), body=(0, 7, 8), head=(0, -6, 30), hand_r=(21, -49, 112), aim=(0.2, -0.95, 0.2), hand_l=(10, 47, 104), shield=(0, 66, 0), foot_l=(-6, 6, 0, 80), foot_r=(-4, -6, 0, 80), limp=(1,)), "out"),
        (1.0, dict(hips=(20, 0, -55), hips_r=(8, 82, 10), body=(0, 7, 8), head=(0, -4, 34), hand_r=(21, -50, 110), aim=(0.1, -0.95, 0.2), hand_l=(10, 48, 102), shield=(0, 70, 0), foot_l=(-6, 6, 0, 80), foot_r=(-4, -6, 0, 80), limp=(1,))),
    ])

    def pose(self, action, t):
        if action == "Attack2":
            return acting.blend(self.attack2, {**acting.DEFAULTS, **self.stance}, t)
        return super().pose(action, t)

    def idle(self, stance, t):
        """Nods off, and something pulls him upright again."""
        nod = bump(t, 0.25, 0.62, 0.74)
        jerk = bump(t, 0.64, 0.72, 0.95)
        return plus(stance, hips=(0, 0.8 * swing(t), -0.8 * (1 - math.cos(TAU * t)) - 1.5 * nod), body=(0, 1.5 * swing(t, 2) + 5 * nod - 6 * jerk, 1.5 * swing(t)), head=(3 * nod - 8 * jerk, 17 * nod - 15 * jerk, -5 * nod + 9 * jerk),
                    hand_r=(0, 0, 0.6 * swing(t, 2)), hand_l=(-2 * nod, 0, -5 * nod + 4 * jerk), shield=(0, 6 * nod, 0))

    def walk(self, stance, t):
        """The bone leg is stiff and comes round the outside. The sword follows over the stones."""
        step, fall = swing(t, 1, 0.25), abs(swing(t, 1, 0.25))
        feet = acting.walk_feet(t, 25, 13, (2, 2), (0, -2), 28)
        x, y, z, turn = feet["foot_l"]
        feet["foot_l"] = (x, y + 0.45 * z, z * 0.6, turn * 0.5)
        drop = 3.5 * max(0.0, swing(t))
        return {**plus(stance, hips=(4, 3.2 * swing(t), 4.5 * (1 - fall) - 2 - drop), hips_r=(8 * swing(t), 8, 6 + 11 * step), body=(-7 * swing(t), 8, -2 - 15 * step), head=(-4 * swing(t), -7 + 5 * fall, -6 + 5 * step),
                       hand_r=(-5 - 4 * step, 0, 2 + drop), aim=(-0.08, 0.10, -0.34 + 0.07 * swing(t, 1, 0.6)), hand_l=(-3 - 7 * step, 2, -3 + 4 * fall), shield=(4 * swing(t), 4, 5 * step)), **feet}


class Bowman(acting.Actor):
    """Everything he does is slow, except for the one moment at which he lets go. Keys are those of acting.Archer, in the body of gravefolk.py."""

    speed = 300.0
    seconds = {**acting.Actor.seconds, "Cast": 1.15, "Attack": 1.15}
    stance = dict(hips=(-1, 0, -5), hips_r=(0, 7, -24), body=(0, 20, -10), head=(4, -17, 32), hand_r=(13, -24, 66), hand_l=(25, 25, 72), shield=(-26, 16, 28), foot_l=(11, 1, 0, 0), foot_r=(-11, -2, 0, 0))
    cast = [
        (0.0, {}),
        # Into his own back for an arrow, and it does not come out easily
        (0.14, dict(hips=(0, 0, -6), hips_r=(0, 4, -36), body=(-6, 8, -20), head=(10, 2, 44), hand_r=(-15, -19, 124), hand_l=(27, 26, 76), shield=(-20, 6, 44))),
        (0.20, dict(hips=(1, 0, -8), hips_r=(0, 6, -36), body=(-9, 16, -20), head=(14, 6, 42), hand_r=(-14, -18, 119), hand_l=(27, 26, 74), shield=(-20, 6, 44))),
        (0.21, dict(hips=(1, 0, -8), hips_r=(0, 6, -36), body=(-9, 16, -20), head=(14, 6, 42), hand_r=(-14, -18, 119), hand_l=(27, 26, 74), shield=(-20, 6, 44), arrow=(1,), draw=(1,))),
        (0.33, dict(hips=(0, 0, -5), hips_r=(0, 0, -50), body=(0, 2, -24), head=(0, 0, 73), hand_r=(24, 10, 101), hand_l=(30, 38, 101), shield=(24, 0, 70), arrow=(1,), draw=(1,), foot_l=(21, 3, 0, 0), foot_r=(-19, -3, 0, 0))),
        # Bent back against the bow until it is as round as he is
        (0.48, dict(hips=(-7, 0, -10), hips_r=(0, -7, -56), body=(0, -8, -28), head=(3, 2, 83), hand_r=(5, -17, 114), hand_l=(16, 50, 108), shield=(38, 0, 84), arrow=(1,), draw=(1,), foot_l=(21, 3, 0, 0), foot_r=(-19, -3, 0, 0))),
        (0.585, dict(hips=(-9, 0, -11), hips_r=(0, -9, -57), body=(0, -11, -29), head=(4, 3, 85), hand_r=(1, -20, 115), hand_l=(15, 51, 110), shield=(38, 0, 86), arrow=(1,), draw=(1,), foot_l=(21, 3, 0, 0), foot_r=(-19, -3, 0, 0))),
        (0.60, dict(hips=(-7, 0, -9), hips_r=(0, -7, -57), body=(0, -6, -30), head=(0, 2, 85), hand_r=(-8, -32, 115), hand_l=(17, 51, 108), shield=(38, 0, 86), foot_l=(21, 3, 0, 0), foot_r=(-19, -3, 0, 0))),
        (0.67, dict(hips=(-12, 0, -7), hips_r=(0, -13, -62), body=(0, -15, -38), head=(-4, 4, 94), hand_r=(-26, -42, 103), hand_l=(20, 50, 94), shield=(26, 18, 86), foot_l=(21, 3, 0, 0), foot_r=(-19, -3, 0, 0)), "out"),
        (0.80, dict(hips=(-6, 0, -10), hips_r=(0, 2, -48), body=(0, 12, -26), head=(4, -6, 68), hand_r=(-8, -34, 78), hand_l=(23, 38, 82), shield=(0, 18, 58), foot_l=(21, 3, 0, 0), foot_r=(-19, -3, 0, 0))),
        (1.0, {}),
    ]
    attack = cast
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-12, 0, -5), hips_r=(6, -19, 12), body=(12, -28, 16), head=(-26, -30, 18), hand_r=(-4, -44, 94), hand_l=(10, 42, 102), shield=(-46, -14, 20), foot_l=(8, 1, 6, 0), foot_r=(-24, -3, 0, 0)), "out"),
        (0.52, dict(hips=(-9, 0, -12), hips_r=(0, 4, -8), body=(4, 20, 0), head=(-8, 10, 22), hand_r=(6, -34, 70), hand_l=(20, 34, 80), shield=(-32, 8, 24), foot_l=(4, 1, 0, 0), foot_r=(-24, -3, 0, 0))),
        (1.0, {}),
    ]
    # There is nothing in him that holds: he folds at the waist, and then at every joint one after the other
    death = [
        (0.0, {}),
        (0.14, dict(hips=(-5, 0, 3), hips_r=(0, -14, 20), body=(10, -34, 20), head=(-24, -44, 16), hand_r=(-8, -46, 112), hand_l=(0, 46, 114), shield=(-60, 0, 0), foot_l=(8, 1, 8, 0)), "out"),
        (0.30, dict(hips=(-4, 0, -16), hips_r=(0, 2, 30), body=(6, 58, 10), head=(10, 34, 6), hand_r=(16, -28, 58), hand_l=(18, 30, 60), shield=(-70, 10, 10), foot_l=(4, 3, 0, 20), foot_r=(-16, -4, 0, 46)), "fast"),
        (0.44, dict(hips=(-6, 2, -36), hips_r=(6, 2, 40), body=(4, 50, 12), head=(4, 22, 10), hand_r=(14, -30, 56), hand_l=(18, 32, 58), shield=(-78, 0, 20), foot_l=(0, 6, 0, 60), foot_r=(-18, -6, 0, 74)), "fast"),
        (0.64, dict(hips=(-4, 12, -54), hips_r=(70, 20, 50), body=(8, 34, 14), head=(18, 10, 20), hand_r=(8, -44, 84), hand_l=(10, 40, 70), shield=(-84, 0, 20), foot_l=(8, 8, 2, 0), foot_r=(6, -10, 2, 0), limp=(1,)), "fast"),
        (0.74, dict(hips=(-4, 13, -50), hips_r=(64, 18, 52), body=(2, 28, 14), head=(-6, 4, 26), hand_r=(6, -45, 80), hand_l=(8, 41, 68), shield=(-84, 0, 20), foot_l=(8, 8, 2, 0), foot_r=(6, -10, 2, 0), limp=(1,)), "out"),
        (1.0, dict(hips=(-4, 14, -55), hips_r=(78, 18, 54), body=(4, 24, 14), head=(10, 4, 32), hand_r=(2, -47, 76), hand_l=(4, 43, 66), shield=(-86, 0, 20), foot_l=(6, 9, 0, 0), foot_r=(8, -11, 0, 0), limp=(1,))),
    ]

    def idle(self, stance, t):
        """Turns his ear towards something, and feels for the next arrow without looking."""
        listen, count = bump(t, 0.30, 0.48, 0.82), bump(t, 0.38, 0.56, 0.90)
        return plus(stance, hips=(0, 0.7 * swing(t), -0.8 * (1 - math.cos(TAU * t))), hips_r=(0, 0, 5 * listen), body=(0, 1.8 * swing(t) - 5 * listen, 2 * swing(t)), head=(-20 * listen, 5 * listen - 1.5 * swing(t), 14 * listen),
                    hand_r=(-22 * count, 4 * count, 32 * count + 0.8 * swing(t)), hand_l=(0, 0, 1.0 * swing(t)), shield=(3 * listen, 0, 0))

    def walk(self, stance, t):
        """Stalks: deep knees, feet that are put down and not dropped, and the skull goes along a line."""
        step, rise = swing(t, 1, 0.25), abs(swing(t))
        feet = acting.walk_feet(t, 29, 19, (1, -1), (0, 1), 34)
        return {**plus(stance, hips=(4, 1.8 * swing(t), 3.4 * rise - 8.5), hips_r=(4 * swing(t), 9, 15 + 11 * step), body=(-4 * swing(t), 12, 2 - 15 * step), head=(0, -20 - 3 * rise, -16 + 4 * step),
                       hand_r=(-3 + 15 * step, -2, 3 * rise), hand_l=(-2 - 8 * step, 2, 2 * rise), shield=(-8, 24, 0)), **feet}


class Hound(acting.Actor):
    """All of it hangs on its shoulders. It runs with its head down like a ram, and what it hits goes over its back."""

    speed = 420.0
    seconds = {**acting.Actor.seconds, "Attack": 1.25, "Walk": 0.5}
    stance = dict(hips=(0, 0, -4), hips_r=(0, 4, 0), body=(0, -1, 0), head=(0, 16, 0), jaw=(0, 2, 0), tail=(0, -8, 0),
                  foot_fl=(6, 2, 0, 0), foot_fr=(-4, -2, 0, 0), foot_bl=(-5, 1, 0, 0), foot_br=(5, -1, 0, 0))
    attack = [
        (0.0, {}),
        # Scrapes the ground twice, and each time the head goes lower
        (0.14, dict(hips=(-4, 0, -6), hips_r=(0, 8, 0), body=(0, 2, 0), head=(0, 14, 0), jaw=(0, 12, 0), tail=(0, 12, 0), foot_fl=(18, 2, 9, -10))),
        (0.24, dict(hips=(-7, 0, -9), hips_r=(0, 10, 0), body=(0, 4, 0), head=(0, 20, 0), jaw=(0, 8, 0), tail=(0, 20, 0), foot_fl=(-7, 2, 0, 30))),
        (0.34, dict(hips=(-11, 0, -12), hips_r=(0, 12, 0), body=(0, 5, 0), head=(0, 12, 0), jaw=(0, 20, 0), tail=(0, 30, 0), foot_fl=(19, 3, 7, -10), foot_bl=(-9, 3, 0, 0))),
        (0.46, dict(hips=(-18, 0, -17), hips_r=(0, 16, 0), body=(0, 6, 0), head=(0, 8, 0), jaw=(0, 28, 0), tail=(0, 40, 0), foot_fl=(4, 4, 0, 0), foot_fr=(8, -4, 0, 0), foot_bl=(-9, 4, 0, 0), foot_br=(-2, -4, 0, 0))),
        (0.55, dict(hips=(-21, 0, -18), hips_r=(0, 17, 0), body=(0, 7, 0), head=(0, 8, 0), jaw=(0, 32, 0), tail=(0, 44, 0), foot_fl=(4, 4, 0, 0), foot_fr=(8, -4, 0, 0), foot_bl=(-9, 4, 0, 0), foot_br=(-2, -4, 0, 0))),
        (0.61, dict(hips=(22, 0, -2), hips_r=(0, 7, 0), body=(0, 8, 0), head=(0, 22, 0), jaw=(0, 36, 0), tail=(0, -18, 0), foot_fl=(44, 4, 10, -25), foot_fr=(36, -4, 5, -20), foot_bl=(-26, 2, 1, 60), foot_br=(-20, -2, 1, 60)), "fast"),
        # and up
        (0.69, dict(hips=(28, 0, 5), hips_r=(0, -14, 0), body=(0, -16, 0), head=(8, -44, 0), jaw=(0, -6, 0), tail=(0, 20, 0), foot_fl=(40, 4, 4, 0), foot_fr=(34, -4, 1, 0), foot_bl=(4, 3, 6, 20), foot_br=(10, -3, 3, 20)), "out"),
        (0.80, dict(hips=(20, 0, -6), hips_r=(3, 2, 6), body=(4, -4, 6), head=(22, -6, 20), jaw=(0, 14, 0), tail=(0, 6, -14), foot_fl=(30, 3, 0, 0), foot_fr=(24, -3, 0, 0), foot_bl=(10, 3, 0, 0), foot_br=(16, -3, 0, 0))),
        (0.90, dict(hips=(9, 0, -7), hips_r=(-2, 7, -3), body=(-3, 2, -3), head=(-14, 10, -10), jaw=(0, 20, 0), foot_fl=(20, 2, 6, 0), foot_fr=(14, -2, 0, 0), foot_bl=(2, 2, 5, 0), foot_br=(10, -2, 0, 0))),
        (1.0, {}),
    ]
    cast = attack
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-12, 5, -5), hips_r=(-13, -8, -16), body=(-8, -6, -9), head=(-28, -26, -36), jaw=(0, 34, 0), tail=(0, 30, -12), foot_fl=(-3, 4, 0, 0), foot_fr=(-9, -2, 12, 10), foot_bl=(-9, 5, 0, 0), foot_br=(0, -2, 0, 0)), "out"),
        (0.55, dict(hips=(-8, 3, -11), hips_r=(-6, 8, -8), body=(-3, 4, -4), head=(-8, 20, -12), jaw=(0, 12, 0), tail=(0, 10, 0), foot_fl=(-3, 4, 0, 0), foot_fr=(-6, -3, 0, 0), foot_bl=(-9, 5, 0, 0), foot_br=(0, -2, 0, 0))),
        (1.0, {}),
    ]
    # The forelegs give way first. It pushes its skull along the ground, and only then finds out
    death = [
        (0.0, {}),
        (0.16, dict(hips=(4, 0, 3), hips_r=(0, 22, 4), body=(0, 10, 0), head=(6, -22, 6), jaw=(0, 34, 0), tail=(0, 30, 0), foot_fl=(-6, 4, 0, 60), foot_fr=(-14, -4, 0, 60)), "fast"),
        (0.30, dict(hips=(15, 0, -11), hips_r=(6, 30, 8), body=(4, 12, 4), head=(14, -34, 10), jaw=(0, 20, 0), tail=(0, 44, 0), foot_fl=(-14, 6, 0, 80), foot_fr=(-20, -5, 0, 80), foot_bl=(6, 4, 0, 10), foot_br=(12, -3, 0, 10)), "out"),
        (0.42, dict(hips=(19, 0, -9), hips_r=(12, 26, 12), body=(6, 8, 6), head=(20, -24, 14), jaw=(0, 32, 0), tail=(0, 30, 0), foot_fl=(-12, 6, 0, 80), foot_fr=(-18, -5, 0, 80), foot_bl=(8, 5, 0, 10), foot_br=(14, -3, 0, 20))),
        (0.60, dict(hips=(20, -4, -25), hips_r=(86, 6, 20), body=(4, 6, 0), head=(6, 16, 0), jaw=(0, 30, 0), tail=(0, -20, 0), foot_fl=(14, 0, 6, 0), foot_fr=(8, 0, 0, 0), foot_bl=(-14, 0, 8, 0), foot_br=(-6, 0, 0, 0), limp=(1,)), "fast"),
        (0.70, dict(hips=(20, -4, -21), hips_r=(76, 4, 22), body=(0, -4, 0), head=(0, -8, 0), jaw=(0, 16, 0), tail=(0, 8, 0), foot_fl=(20, 0, 9, 0), foot_fr=(4, 0, 3, 0), foot_bl=(-20, 0, 8, 0), foot_br=(0, 0, 0, 0), limp=(1,)), "out"),
        (0.84, dict(hips=(20, -4, -26), hips_r=(91, 2, 23), body=(0, 2, 0), head=(0, 14, 0), jaw=(0, 28, 0), tail=(0, -10, 0), foot_fl=(5, 0, 2, 0), foot_fr=(14, 0, 0, 0), foot_bl=(-8, 0, 3, 0), foot_br=(-14, 0, 0, 0), limp=(1,))),
        (1.0, dict(hips=(20, -4, -26), hips_r=(92, 2, 23), body=(0, 2, 0), head=(0, 18, 0), jaw=(0, 30, 0), tail=(0, -12, 0), foot_fl=(6, 0, 2, 0), foot_fr=(14, 0, 0, 0), foot_bl=(-9, 0, 2, 0), foot_br=(-14, 0, 0, 0), limp=(1,))),
    ]

    def idle(self, stance, t):
        """Shifts its weight from one shoulder to the other, and snaps at what moves in its flank."""
        pant, snap = swing(t, 4), bump(t, 0.46, 0.58, 0.80)
        bite = bump(t, 0.52, 0.58, 0.62) + bump(t, 0.62, 0.67, 0.72)
        return plus(stance, hips=(0, 1.5 * swing(t), -0.8 * (1 - math.cos(TAU * t)) - 1.5 * snap), hips_r=(2.5 * swing(t), 0, 0), body=(1.5 * swing(t), 0.9 * pant, 9 * snap), head=(-12 * snap, -1.4 * pant - 4 * snap, 46 * snap),
                    jaw=(0, 4 * pant + 24 * bite, 0), tail=(0, 4 * swing(t), 8 * swing(t, 2)))

    def walk(self, stance, t):
        """A heavy gallop: the shoulders fall, and the thin hind part is thrown after them."""
        reach, fall = swing(t, 1, -0.5), max(0.0, swing(t, 1, 0.55))
        pose = plus(stance, hips=(0, 0, 7.0 * max(0, swing(t, 1, 0.05)) - 2.0), hips_r=(0, 13 * swing(t, 1, 0.3), 0), body=(0, -5 * reach, 0), head=(0, -4 - 15 * swing(t, 1, 0.24), 0), jaw=(0, 8 + 10 * fall, 0), tail=(0, 20 * swing(t, 1, 0.05), 0))
        for foot, phase, side in (("foot_fl", 0.42, 1), ("foot_fr", 0.54, -1), ("foot_bl", 0.90, 1), ("foot_br", 0.00, -1)):
            s, stride, lift, carry = (t + phase) % 1.0, 27, 15, 0.42
            if s < carry:
                pose[foot] = (stride * (1 - 2 * s / carry), side, 0, 85 * max(0, s / carry - 0.6))
            else:
                k = (s - carry) / (1 - carry)
                pose[foot] = (-stride + 2 * stride * ease(k), side, lift * math.sin(math.pi * k), 34 * (1 - k))
        return pose


class Drowned(brood_acting.Drowned):
    """He wants to be held. Whoever lets him finds out about the eels."""

    attack = [
        (0.0, {}),
        (0.22, dict(hips=(-5, 0, -4), hips_r=(0, 2, 6), body=(0, 6, 6), head=(-10, -16, -6), jaw=(0, 2, 0), hand_r=(32, -38, 92), hand_l=(30, 44, 96))),
        # Arms wide, like somebody who has been found
        (0.44, dict(hips=(-12, 0, 2), hips_r=(0, -11, 0), body=(0, -16, 0), head=(0, -14, 0), jaw=(0, 16, 0), hand_r=(14, -60, 128), hand_l=(14, 60, 128), foot_l=(9, 3, 0, 0), foot_r=(-13, -2, 0, 0))),
        (0.54, dict(hips=(-15, 0, 2), hips_r=(0, -14, 0), body=(0, -20, 0), head=(0, -14, 0), jaw=(0, 24, 0), hand_r=(8, -62, 134), hand_l=(8, 62, 134), foot_l=(13, 3, 8, -18), foot_r=(-13, -2, 0, 0))),
        (0.60, dict(hips=(25, 0, -14), hips_r=(0, 25, 0), body=(0, 26, 0), head=(0, -40, 0), jaw=(0, 30, 0), hand_r=(64, -18, 104), hand_l=(64, 18, 104), foot_l=(41, 3, 0, 0), foot_r=(-13, -2, 3, 32)), "fast"),
        # Shuts them, and lets himself fall
        (0.67, dict(hips=(27, 0, -20), hips_r=(0, 28, 0), body=(0, 30, 0), head=(6, -24, 4), jaw=(0, 2, 0), hand_r=(44, 13, 94), hand_l=(46, -12, 84), foot_l=(41, 3, 0, 0), foot_r=(-13, -2, 4, 36)), "out"),
        (0.76, dict(hips=(24, 0, -19), hips_r=(3, 24, 6), body=(5, 26, 8), head=(-16, -18, -10), jaw=(0, 20, 0), hand_r=(38, 12, 86), hand_l=(38, -12, 78), foot_l=(41, 3, 0, 0), foot_r=(-13, -2, 3, 30))),
        (0.86, dict(hips=(16, 0, -14), hips_r=(-2, 18, -3), body=(-3, 20, -5), head=(10, -18, 8), jaw=(0, 6, 0), hand_r=(34, -6, 80), hand_l=(34, 8, 74), foot_l=(32, 3, 4, 0), foot_r=(-11, -2, 1, 16))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-12, 2, -4), hips_r=(6, -15, 14), body=(8, -18, 20), head=(-24, -20, 20), jaw=(0, 26, 0), hand_r=(2, -50, 92), hand_l=(24, 46, 102), foot_l=(4, 3, 6, 0), foot_r=(-20, -2, 0, 0)), "out"),
        (0.55, dict(hips=(-9, 1, -11), hips_r=(3, 8, 8), body=(4, 20, 8), head=(8, 6, 8), jaw=(0, 14, 0), hand_r=(20, -32, 66), hand_l=(22, 34, 62), foot_l=(1, 3, 0, 0), foot_r=(-20, -2, 0, 0))),
        (1.0, {}),
    ]
    # The stone pulls him over backwards, as it did the first time
    death = [
        (0.0, {}),
        (0.13, dict(hips=(3, 0, -5), hips_r=(0, 12, 6), body=(0, 26, 6), head=(0, 14, 4), jaw=(0, 30, 0), hand_r=(28, -12, 84), hand_l=(28, 12, 80)), "out"),
        (0.27, dict(hips=(-9, 0, -2), hips_r=(0, -24, 4), body=(0, -30, 4), head=(0, -36, 0), jaw=(0, 34, 0), hand_r=(22, -50, 128), hand_l=(22, 50, 130), foot_l=(8, 3, 4, -20), foot_r=(-4, -2, 0, 0)), "fast"),
        (0.44, dict(hips=(-36, 0, -48), hips_r=(6, -80, 14), body=(0, -6, 0), head=(0, -30, 8), jaw=(0, 30, 0), hand_r=(40, -40, 140), hand_l=(44, 40, 136), foot_l=(22, 6, 26, 0), foot_r=(12, -5, 16, 0), limp=(1,)), "fast"),
        (0.55, dict(hips=(-39, 0, -43), hips_r=(5, -72, 18), body=(0, 10, 0), head=(0, 22, 12), jaw=(0, 24, 0), hand_r=(30, -46, 124), hand_l=(34, 46, 118), foot_l=(14, 6, 12, 0), foot_r=(8, -6, 6, 0), limp=(1,)), "out"),
        (0.72, dict(hips=(-41, 0, -52), hips_r=(6, -86, 22), body=(0, -4, 4), head=(0, -18, 24), jaw=(0, 30, 0), hand_r=(4, -56, 106), hand_l=(8, 56, 98), foot_l=(4, 6, 0, 0), foot_r=(5, -6, 0, 0), limp=(1,))),
        (1.0, dict(hips=(-42, 0, -54), hips_r=(6, -87, 24), body=(0, -4, 4), head=(0, -16, 32), jaw=(0, 34, 0), hand_r=(0, -56, 94), hand_l=(0, 56, 88), foot_l=(3, 6, 0, 0), foot_r=(5, -6, 0, 0), limp=(1,))),
    ]


# Clips besides the six that everybody has
MORE = {"oathbound": {"Attack2": (18, False)}}
ACTORS = dict(bramble=Wolf, shroom=Shroom, oathbound=Oathbound, bowman=Bowman, hound=Hound, drowned=Drowned)
