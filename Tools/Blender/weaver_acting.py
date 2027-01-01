"""Performances of the bodies on the threads of Seraphine, and of a needle that does nothing. Registered by animations.py.

strings is where the hand is that holds a puppet, from its place above it. She herself is in boss_acting.py.
"""

import math

import numpy as np

import acting
from acting import bump, plus, swing
from gallows_acting import late

def strings(stage, world, pose):
    world["strings"] = (np.eye(3), stage.rest["strings"] + np.array(pose["strings"], float))


class Puppet(acting.Actor):
    """Somebody else moves him, a little too late and a little too far. Nothing in him helps."""

    speed = 220.0
    seconds = {**acting.Actor.seconds, "Attack": 1.3, "Attack2": 1.25, "Cast": 1.3, "Walk": 0.8}
    stance = dict(hips=(0, 0, -5), hips_r=(0, 4, -6), body=(3, 5, -4), head=(14, -16, 8), hand_r=(20, -37, 116), hand_l=(25, 34, 92), foot_l=(7, 3, 1, 22), foot_r=(-9, -3, 3, 34), strings=(0, 0, 0))
    # Both wrists are jerked up, he dangles from them for a moment, and is let go onto whoever stands there.
    attack = [
        (0.0, {}),
        (0.16, dict(hips=(-5, 0, 2), hips_r=(0, 4, -12), body=(0, 12, -8), head=(10, 24, 20), hand_r=(4, -32, 138), hand_l=(20, 32, 88), strings=(-8, -6, 14), foot_r=(-12, -4, 3, 30)), "fast"),
        (0.42, dict(hips=(-10, 0, 13), hips_r=(0, -8, -8), body=(0, -14, -6), head=(-10, -18, -12), hand_r=(-4, -24, 158), hand_l=(-2, 26, 154), foot_l=(-4, 3, 6, 40), foot_r=(-16, -4, 8, 50), strings=(-12, 0, 28))),
        (0.53, dict(hips=(-12, 0, 16), hips_r=(0, -11, -6), body=(0, -18, -4), head=(-12, -24, -14), hand_r=(-8, -22, 161), hand_l=(-6, 24, 158), foot_l=(-4, 3, 9, 44), foot_r=(-16, -4, 12, 54), strings=(-14, 0, 32))),
        (0.60, dict(hips=(20, 0, -12), hips_r=(0, 24, 8), body=(0, 34, 6), head=(6, 30, 8), hand_r=(50, -14, 76), hand_l=(50, 16, 72), foot_l=(24, 4, 0, 0), foot_r=(-12, -4, 4, 34), strings=(26, 0, -14)), "fast"),
        (0.72, dict(hips=(22, 0, -18), hips_r=(0, 30, 10), body=(0, 42, 8), head=(10, 38, 14), hand_r=(44, -18, 66), hand_l=(44, 20, 62), foot_l=(24, 4, 0, 0), foot_r=(-12, -4, 4, 38), strings=(22, 0, -4)), "out"),
        (0.84, dict(hips=(10, 0, 1), hips_r=(0, 8, -4), body=(0, 18, -8), head=(-8, 10, -10), hand_r=(26, -36, 104), hand_l=(28, 32, 92), foot_l=(16, 4, 2, 10), foot_r=(-10, -4, 3, 30), strings=(8, 0, 12)), "fast"),
        (1.0, {}),
    ]
    cast = attack
    # She swings the whole of him round by one wrist, as one would a flail
    attack2 = [
        (0.0, {}),
        (0.16, dict(hips=(-2, 0, 3), hips_r=(0, 2, -18), body=(4, 8, -10), head=(12, 10, 26), hand_r=(-6, -40, 132), hand_l=(18, 32, 84), strings=(-6, -14, 12), foot_r=(-12, -4, 4, 34)), "fast"),
        (0.42, dict(hips=(-8, -6, 11), hips_r=(14, -4, -52), body=(8, -6, -34), head=(-10, 6, -20), hand_r=(-30, -34, 124), hand_l=(12, -2, 112), strings=(-22, -26, 22), foot_l=(6, 3, 5, 36), foot_r=(-14, -6, 9, 50))),
        (0.53, dict(hips=(-10, -8, 14), hips_r=(18, -6, -60), body=(10, -8, -40), head=(-14, 8, -26), hand_r=(-34, -30, 126), hand_l=(8, -6, 114), strings=(-26, -30, 26), foot_l=(6, 3, 8, 40), foot_r=(-14, -6, 12, 54))),
        (0.60, dict(hips=(16, 2, 4), hips_r=(-12, 12, 24), body=(-8, 16, 24), head=(16, 10, 24), hand_r=(50, -22, 104), hand_l=(-10, 50, 104), strings=(22, 6, 6), foot_l=(-8, 6, 12, 50), foot_r=(24, -4, 3, 10)), "fast"),
        (0.70, dict(hips=(16, 10, -3), hips_r=(-16, 12, 66), body=(-10, 14, 46), head=(20, 16, 34), hand_r=(38, 30, 96), hand_l=(-34, 38, 96), strings=(14, 30, 0), foot_l=(-14, 8, 8, 44), foot_r=(30, -2, 0, 0)), "out"),
        (0.84, dict(hips=(7, 4, -4), hips_r=(6, 6, 20), body=(6, 14, 8), head=(-10, 20, -8), hand_r=(30, -24, 92), hand_l=(8, 36, 84), strings=(6, 8, 4), foot_l=(-2, 5, 3, 30), foot_r=(14, -4, 2, 10))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.24, dict(hips=(-10, 3, 2), hips_r=(8, -16, 18), body=(10, -18, 20), head=(20, -22, -18), hand_r=(0, -42, 112), hand_l=(10, 42, 96), foot_r=(-16, -3, 6, 40), strings=(-10, 4, 10)), "out"),
        (0.55, dict(hips=(4, -2, -4), hips_r=(-4, 8, -6), body=(-6, 20, -6), head=(-14, 26, 14), hand_r=(22, -30, 80), hand_l=(24, 28, 70), strings=(6, -2, -2))),
        (1.0, {}),
    ]
    # Cut loose. He comes down where he is, all at once, and the threads after him.
    death = [
        (0.0, {}),
        (0.14, dict(hips=(0, 0, 8), hips_r=(0, -4, 4), body=(0, -8, 4), head=(0, -24, 6), hand_r=(6, -34, 142), hand_l=(8, 34, 138), strings=(0, 0, 18), foot_l=(4, 3, 8, 30), foot_r=(-8, -3, 9, 40)), "fast"),
        (0.44, dict(hips=(-4, 2, -48), hips_r=(6, 16, 10), body=(8, 30, 4), head=(12, 34, 16), hand_r=(22, -38, 66), hand_l=(24, 38, 62), foot_l=(22, 12, 0, 0), foot_r=(-20, -14, 0, 60), strings=(4, 6, -70)), "fast"),
        (0.66, dict(hips=(2, 8, -57), hips_r=(46, 44, 20), body=(12, 20, 0), head=(-8, 16, 24), hand_r=(38, -30, 84), hand_l=(32, 40, 86), foot_l=(12, 12, 2, 0), foot_r=(-10, 0, 4, 0), limp=(1,), strings=(14, 16, -180))),
        (1.0, dict(hips=(2, 10, -60), hips_r=(70, 46, 24), body=(10, 16, 0), head=(-14, 16, 28), hand_r=(40, -26, 82), hand_l=(32, 42, 84), foot_l=(10, 10, 0, 0), foot_r=(-10, 2, 0, 0), limp=(1,), strings=(18, 22, -226))),
    ]

    def pose(self, action, t):
        if action == "Attack2":
            return acting.blend(self.attack2, {**acting.DEFAULTS, **self.stance}, t)
        return super().pose(action, t)

    def idle(self, stance, t):
        """Sways, and now and then somebody tries out whether the arm still works."""
        jerk = bump(t, 0.34, 0.39, 0.60)
        return plus(stance, hips=(0, 2.5 * swing(t), 1.5 * swing(t, 2) + 2 * jerk), hips_r=(3 * swing(t), 0, 8 * late(t, -0.1)), body=(3 * late(t), -4 * jerk, 4 * swing(t)), head=(9 * late(t, 0.2), -8 * jerk, 6 * swing(t)),
                    hand_r=(-4 * jerk, -3 * jerk, 2 * swing(t, 2) + 34 * jerk), hand_l=(0, 2 * swing(t), 3 * swing(t, 2)), strings=(0, 3 * swing(t), 3 * jerk))

    def walk(self, stance, t):
        """Knees pulled up far too high, one after the other, and the trunk swings after them."""
        step, lift = swing(t, 1, 0.25), abs(swing(t, 1, 0.25))
        feet = acting.walk_feet(t, 20, 24, (2, 2), (-1, -2), 30)
        feet = {name: (x, y, z + 1, pitch * 0.5 + 18) for name, (x, y, z, pitch) in feet.items()}
        return {**plus(stance, hips=(4, 3 * swing(t), 7 * lift - 4), hips_r=(8 * swing(t), 6, 14 * step), body=(-7 * swing(t), 6, -12 * step), head=(-14 * swing(t, 1, 0.12), 6 - 14 * lift, 6 * step), hand_r=(6 * step, 0, 26 * max(0.0, step)), hand_l=(-6 * step, 0, 26 * max(0.0, -step)),
                       strings=(6, 3 * swing(t), 8 * lift)), **feet}


class Needle(acting.Actor):
    """Hums a little when something hits it."""

    stance = {}
    hit = attack = cast = [(0.0, {}), (0.3, dict(hips_r=(0, 5, 0)), "out"), (0.6, dict(hips_r=(0, -3, 0))), (1.0, {})]
    death = [(0.0, {}), (1.0, dict(hips_r=(0, 70, 0)), "fast")]

    def idle(self, stance, t):
        return stance

    walk = idle


MORE = {"puppet": {"Attack2": (18, False)}}
ACTORS = dict(puppet=Puppet, needle=Needle)
