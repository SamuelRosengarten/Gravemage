"""Performances of the Veteran and the Captain of the Oathbroken, in the size in which oathranks.py builds them. Registered by animations.py.

Lengths, names and the moment of the blow, 0.6, are those of the game. aim and edge inside the keys are directions in the world.
"""

import math

import acting
from acting import bump, plus, swing
from monster_acting import in_the_world


class Ranked(acting.Actor):
    """An actor of two blows."""

    def pose(self, action, t):
        if action == "Attack2":
            return acting.blend(self.attack2, {**acting.DEFAULTS, **self.stance}, t)
        return super().pose(action, t)


class Sergeant(Ranked):
    """Goes forward behind the door, always. Whoever stands in the way gets the axe over it, or the door itself."""

    speed = 270.0
    seconds = {**acting.Actor.seconds, "Attack": 1.25, "Attack2": 1.1}
    stance = dict(hips=(0, 0, -5), hips_r=(0, 7, -18), body=(0, 13, -8), head=(0, -12, 22), hand_r=(12, -47, 66), aim=(0.32, -0.40, 0.86), edge=(0.6, -0.8, 0),
                  hand_l=(31, 21, 70), shield=(0, -24, 22), foot_l=(13, 3, 0, 0), foot_r=(-12, -3, 0, 0))
    attack = in_the_world([
        (0.0, {}),
        # The door goes up, and behind it the axe goes round
        (0.17, dict(hips=(-3, 0, -10), hips_r=(0, 7, -34), body=(-3, 14, -22), head=(0, -10, 46), hand_r=(-10, -49, 74), aim=(-0.55, -0.60, 0.50), edge=(0.7, -0.3, 0.3), hand_l=(37, 14, 86), shield=(0, -18, 12), foot_r=(-17, -5, 0, 0))),
        (0.42, dict(hips=(-12, 0, -3), hips_r=(0, -10, -38), body=(-8, -18, -26), head=(0, 8, 52), hand_r=(-10, -27, 136), aim=(-0.80, 0.10, 0.55), edge=(0.55, 0, 0.83), hand_l=(39, 18, 100), shield=(0, -34, 6), foot_l=(16, 3, 0, 0), foot_r=(-21, -5, 0, 0))),
        (0.53, dict(hips=(-15, 0, -2), hips_r=(0, -14, -41), body=(-9, -23, -29), head=(0, 10, 56), hand_r=(-13, -24, 139), aim=(-0.92, 0.14, 0.34), edge=(0.38, 0, 0.92), hand_l=(39, 18, 103), shield=(0, -38, 6), foot_l=(21, 3, 11, -22), foot_r=(-21, -5, 0, 0))),
        (0.60, dict(hips=(17, 0, -17), hips_r=(0, 22, 20), body=(6, 34, 20), head=(0, -32, -28), hand_r=(50, -17, 70), aim=(0.93, 0.10, -0.36), edge=(-0.36, 0, -0.93), hand_l=(-2, 46, 76), shield=(0, 0, 56), foot_l=(39, 5, 0, 0), foot_r=(-21, -5, 3, 32)), "fast"),
        # It has gone into the ground with all of him behind it
        (0.68, dict(hips=(20, 0, -23), hips_r=(0, 28, 23), body=(8, 41, 22), head=(6, -30, -30), hand_r=(47, -14, 62), aim=(0.90, 0.13, -0.42), edge=(-0.42, 0, -0.90), hand_l=(-6, 47, 70), shield=(0, 0, 64), foot_l=(39, 5, 0, 0), foot_r=(-21, -5, 4, 40)), "out"),
        # One pull is not enough
        (0.77, dict(hips=(10, 0, -19), hips_r=(0, 14, 10), body=(0, 26, 10), head=(0, -18, -12), hand_r=(46, -20, 66), aim=(0.93, 0.08, -0.34), edge=(-0.42, 0, -0.90), hand_l=(6, 42, 76), shield=(0, -4, 44), foot_l=(39, 5, 0, 0), foot_r=(-19, -5, 2, 22))),
        (0.82, dict(hips=(15, 0, -20), hips_r=(0, 20, 12), body=(0, 32, 12), head=(0, -24, -14), hand_r=(45, -18, 66), aim=(0.93, 0.08, -0.36), edge=(-0.42, 0, -0.90), hand_l=(4, 42, 74), shield=(0, -4, 48), foot_l=(39, 5, 0, 0), foot_r=(-19, -5, 2, 26))),
        (0.91, dict(hips=(3, 0, -11), hips_r=(0, 6, -16), body=(0, 10, -12), head=(0, -8, 24), hand_r=(20, -40, 84), aim=(0.55, -0.40, 0.70), edge=(0.6, -0.5, -0.3), hand_l=(26, 26, 76), foot_l=(25, 4, 6, 0), foot_r=(-14, -4, 0, 8))),
        (1.0, {}),
    ])
    cast = attack
    # The door itself, with his whole weight, and the priest in front
    attack2 = in_the_world([
        (0.0, {}),
        (0.22, dict(hips=(-9, 0, -14), hips_r=(0, 12, -32), body=(0, 18, -20), head=(0, -18, 46), hand_r=(-8, -48, 66), aim=(-0.55, -0.55, 0.62), edge=(0.8, 0, 0.4), hand_l=(26, 21, 86), shield=(0, -28, 46), foot_r=(-19, -5, 0, 0))),
        (0.44, dict(hips=(-17, 0, -19), hips_r=(0, 15, -40), body=(0, 22, -26), head=(0, -24, 58), hand_r=(-14, -46, 62), aim=(-0.80, -0.45, 0.40), edge=(0.6, 0, 0.7), hand_l=(21, 22, 88), shield=(0, -34, 58), foot_l=(13, 3, 0, 0), foot_r=(-22, -5, 0, 0))),
        (0.53, dict(hips=(-19, 0, -20), hips_r=(0, 16, -42), body=(0, 23, -28), head=(0, -25, 62), hand_r=(-15, -46, 61), aim=(-0.84, -0.42, 0.34), edge=(0.6, 0, 0.7), hand_l=(20, 22, 88), shield=(0, -35, 62), foot_l=(17, 3, 8, -18), foot_r=(-22, -5, 0, 0))),
        (0.60, dict(hips=(30, 0, -11), hips_r=(0, 16, 24), body=(0, 12, 20), head=(0, -18, -30), hand_r=(-16, -48, 84), aim=(-0.70, -0.62, 0.36), edge=(0.6, 0, 0.7), hand_l=(47, 8, 92), shield=(0, -26, -42), foot_l=(46, 4, 0, 0), foot_r=(-6, -5, 4, 40)), "fast"),
        # and up, to throw off whoever is on it
        (0.69, dict(hips=(32, 0, -5), hips_r=(0, 2, 28), body=(0, -4, 22), head=(0, -4, -34), hand_r=(-14, -50, 78), aim=(-0.50, -0.80, 0.30), edge=(0.6, 0, 0.7), hand_l=(44, 10, 112), shield=(0, -52, -40), foot_l=(46, 4, 0, 0), foot_r=(2, -5, 5, 44)), "out"),
        (0.84, dict(hips=(20, 0, -9), hips_r=(0, 8, 2), body=(0, 12, 4), head=(0, -12, -2), hand_r=(4, -50, 72), aim=(0.10, -0.60, 0.78), edge=(0.6, -0.8, 0), hand_l=(34, 20, 78), shield=(0, -22, 0), foot_l=(34, 4, 0, 0), foot_r=(4, -4, 3, 10))),
        (1.0, {}),
    ])
    hit = in_the_world([
        (0.0, {}),
        (0.2, dict(hips=(-12, 1, -5), hips_r=(4, -13, -2), body=(8, -16, 8), head=(-16, -26, 20), hand_r=(-10, -51, 80), aim=(-0.10, -0.85, 0.50), edge=(0.8, 0, -0.4), hand_l=(25, 30, 92), shield=(18, -30, 30), foot_l=(9, 3, 5, 0), foot_r=(-22, -4, 0, 0)), "out"),
        (0.55, dict(hips=(-8, 0, -12), hips_r=(0, 9, -12), body=(3, 18, -4), head=(6, 0, 24), hand_r=(4, -48, 64), aim=(0.35, -0.60, 0.70), edge=(0.8, 0, -0.5), hand_l=(31, 23, 74), shield=(4, -14, 24), foot_l=(6, 3, 0, 0), foot_r=(-22, -4, 0, 0))),
        (1.0, {}),
    ])
    # He goes over backwards, onto the crosses of his men, and the door comes down on him like a lid
    death = in_the_world([
        (0.0, {}),
        (0.12, dict(hips=(-8, 0, -2), hips_r=(0, -13, -4), body=(6, -18, 4), head=(-12, -28, 12), hand_r=(-10, -52, 84), aim=(-0.20, -0.80, 0.55), edge=(0.8, 0, 0), hand_l=(25, 30, 94), shield=(14, -28, 26), foot_r=(-20, -3, 0, 0)), "out"),
        (0.30, dict(hips=(2, 0, -27), hips_r=(0, 6, -4), body=(0, 24, -2), head=(0, 22, 6), hand_r=(24, -40, 84), aim=(0.10, -0.10, 0.99), edge=(0.9, -0.3, 0), hand_l=(38, 14, 66), shield=(0, -30, 8), foot_l=(16, 4, 0, 0), foot_r=(-22, -5, 0, 66)), "fast"),
        (0.46, dict(hips=(2, 0, -25), hips_r=(0, 2, -4), body=(0, 8, -2), head=(0, -20, 8), hand_r=(28, -38, 92), aim=(0.06, -0.06, 0.99), edge=(0.9, -0.3, 0), hand_l=(37, 14, 76), shield=(0, -12, 8), foot_l=(16, 4, 0, 0), foot_r=(-22, -5, 0, 66))),
        (0.68, dict(hips=(-14, 0, -47), hips_r=(0, -78, 4), body=(0, -8, 0), head=(0, -22, 4), hand_r=(-6, -52, 122), aim=(-0.60, -0.70, 0.40), edge=(0.5, 0, 0.8), hand_l=(36, 12, 104), shield=(0, -24, 0), foot_l=(20, 4, 6, 0), foot_r=(6, -5, 0, 0), limp=(1,)), "fast"),
        (0.77, dict(hips=(-15, 0, -43), hips_r=(0, -74, 4), body=(0, -2, 0), head=(0, 2, 6), hand_r=(-2, -56, 118), aim=(-0.55, -0.80, 0.16), edge=(0.5, 0, 0.8), hand_l=(39, 9, 108), shield=(0, -34, 0), foot_l=(20, 4, 10, 0), foot_r=(6, -5, 2, 0), limp=(1,)), "out"),
        (0.89, dict(hips=(-16, 0, -49), hips_r=(0, -84, 4), body=(0, 2, 0), head=(0, -4, 12), hand_r=(-2, -57, 116), aim=(-0.50, -0.86, 0.02), edge=(0.5, 0, 0.8), hand_l=(26, 8, 92), shield=(0, 4, 0), foot_l=(18, 4, 4, 0), foot_r=(4, -5, 0, 0), limp=(1,)), "fast"),
        (1.0, dict(hips=(-16, 0, -49), hips_r=(0, -84, 4), body=(0, 2, 0), head=(0, -2, 14), hand_r=(-2, -57, 115), aim=(-0.50, -0.86, 0.02), edge=(0.5, 0, 0.8), hand_l=(25, 8, 92), shield=(0, 3, 0), foot_l=(18, 4, 4, 0), foot_r=(4, -5, 0, 0), limp=(1,))),
    ])

    def idle(self, stance, t):
        """Looks over his shoulder whether they are all still there."""
        look = bump(t, 0.28, 0.50, 0.80)
        breath = 1 - math.cos(acting.TAU * t)
        return plus(stance, hips=(0, 0.9 * swing(t), -0.9 * breath), body=(0, 1.8 * breath - 3 * look, 1.5 * swing(t) - 8 * look), head=(-4 * look, 10 * look, -52 * look), hand_r=(0, 0, 0.7 * swing(t, 2)), hand_l=(0, 0, 0.8 * breath - 2 * look), shield=(0, 2 * breath, 0))

    def walk(self, stance, t):
        """As heavy as all of them together."""
        step, fall = swing(t, 1, 0.25), abs(swing(t, 1, 0.25))
        feet = acting.walk_feet(t, 25, 14, (2, 3), (2, -3), 28)
        return {**plus(stance, hips=(4, 4.5 * swing(t), 6.0 * (1 - fall) - 4), hips_r=(9 * swing(t), 6, 8 + 9 * step), body=(-7 * swing(t), 6, -3 - 11 * step), head=(-3 * swing(t), -9 + 5 * fall, -4 + 4 * step),
                       hand_r=(7 * step, -1, -2 * fall), aim=(0.08 * step, 0, 0), hand_l=(1 - 2 * step, 0, 4 * (1 - fall)), shield=(4 * swing(t), 4 * fall, -2)), **feet}


class Commander(Ranked):
    """Upright, and never in a hurry. What he carries in his left hand is always held so that it can see."""

    speed = 310.0
    seconds = {**acting.Actor.seconds, "Attack": 1.3, "Attack2": 1.15}
    stance = dict(hips=(0, 0, -2), hips_r=(0, 2, -14), body=(0, 5, -6), head=(0, -4, 18), hand_r=(17, -43, 74), aim=(0.12, -0.26, 0.96), edge=(0.7, -0.7, 0),
                  hand_l=(27, 33, 84), shield=(0, 0, 14), foot_l=(11, 3, 0, 0), foot_r=(-10, -4, 0, 0))
    # From over his shoulder across everything in front of him
    attack = in_the_world([
        (0.0, {}),
        (0.18, dict(hips=(-3, 0, -6), hips_r=(0, 0, -32), body=(0, 2, -18), head=(0, -4, 46), hand_r=(0, -48, 92), aim=(-0.20, -0.66, 0.72), edge=(0.9, -0.2, 0.2), hand_l=(38, 18, 92), foot_r=(-15, -5, 0, 0))),
        (0.42, dict(hips=(-13, 0, -6), hips_r=(0, -9, -46), body=(-7, -14, -28), head=(0, 6, 62), hand_r=(-12, -32, 138), aim=(-0.72, -0.34, 0.60), edge=(0.5, -0.2, 0.84), hand_l=(44, 12, 104), foot_l=(15, 3, 0, 0), foot_r=(-20, -5, 0, 0))),
        (0.53, dict(hips=(-16, 0, -6), hips_r=(0, -11, -50), body=(-8, -18, -31), head=(0, 8, 67), hand_r=(-15, -29, 141), aim=(-0.84, -0.30, 0.45), edge=(0.4, -0.2, 0.9), hand_l=(45, 12, 107), foot_l=(20, 3, 10, -20), foot_r=(-20, -5, 0, 0))),
        (0.60, dict(hips=(16, 0, -15), hips_r=(0, 17, 22), body=(5, 26, 20), head=(0, -24, -30), hand_r=(50, -14, 76), aim=(0.95, 0.14, -0.26), edge=(-0.2, 0.35, -0.92), hand_l=(-12, 46, 104), foot_l=(36, 5, 0, 0), foot_r=(-20, -5, 3, 28)), "fast"),
        (0.69, dict(hips=(19, 0, -21), hips_r=(0, 20, 44), body=(8, 30, 36), head=(0, -28, -62), hand_r=(42, 12, 64), aim=(0.48, 0.84, -0.22), edge=(-0.3, 0.3, -0.9), hand_l=(-20, 44, 96), foot_l=(36, 5, 0, 0), foot_r=(-20, -5, 4, 36)), "out"),
        (0.82, dict(hips=(14, 0, -14), hips_r=(0, 13, 26), body=(4, 20, 20), head=(0, -18, -34), hand_r=(40, 2, 74), aim=(0.62, 0.66, 0.38), edge=(0.2, 0.3, -0.9), hand_l=(4, 42, 90), foot_l=(36, 5, 0, 0), foot_r=(-18, -5, 2, 20))),
        (0.92, dict(hips=(5, 0, -6), hips_r=(0, 6, -2), body=(0, 10, 0), head=(0, -8, 4), hand_r=(28, -30, 80), aim=(0.34, 0.0, 0.94), edge=(0.8, -0.4, 0), hand_l=(22, 36, 86), foot_l=(21, 4, 6, 0), foot_r=(-13, -5, 0, 8))),
        (1.0, {}),
    ])
    cast = attack
    # He shows him the head, and then comes the point
    attack2 = in_the_world([
        (0.0, {}),
        (0.20, dict(hips=(-5, 0, -7), hips_r=(0, 2, -34), body=(0, 4, -20), head=(0, -6, 48), hand_r=(-2, -46, 92), aim=(0.70, -0.20, 0.55), edge=(0, 0, 1), hand_l=(44, 14, 112), foot_r=(-16, -5, 0, 0))),
        (0.42, dict(hips=(-15, 0, -12), hips_r=(0, 3, -50), body=(0, 4, -32), head=(0, -6, 74), hand_r=(-24, -38, 98), aim=(0.98, 0.0, 0.02), edge=(0, 0, 1), hand_l=(48, 10, 120), foot_l=(14, 3, 0, 0), foot_r=(-24, -5, 0, 0))),
        (0.53, dict(hips=(-18, 0, -13), hips_r=(0, 3, -53), body=(0, 4, -34), head=(0, -6, 78), hand_r=(-28, -36, 98), aim=(0.99, 0.02, 0.0), edge=(0, 0, 1), hand_l=(48, 10, 122), foot_l=(19, 3, 8, -18), foot_r=(-24, -5, 0, 0))),
        (0.60, dict(hips=(28, 0, -18), hips_r=(0, 16, 30), body=(0, 16, 26), head=(0, -24, -46), hand_r=(53, -16, 100), aim=(0.99, 0.0, -0.08), edge=(0, 0, 1), hand_l=(-22, 46, 98), foot_l=(46, 5, 0, 0), foot_r=(-24, -5, 3, 40)), "fast"),
        # It is turned once, and comes out again
        (0.70, dict(hips=(31, 0, -20), hips_r=(0, 18, 33), body=(0, 18, 28), head=(0, -27, -50), hand_r=(53, -15, 98), aim=(0.99, 0.0, -0.10), edge=(0, 0.95, 0.3), hand_l=(-24, 45, 94), foot_l=(46, 5, 0, 0), foot_r=(-24, -5, 3, 42)), "out"),
        (0.82, dict(hips=(12, 0, -11), hips_r=(0, 4, -8), body=(0, 6, -4), head=(0, -6, 10), hand_r=(4, -44, 92), aim=(0.86, -0.20, 0.46), edge=(0, 0.4, 0.9), hand_l=(24, 36, 88), foot_l=(36, 5, 4, 0), foot_r=(-18, -5, 0, 12))),
        (1.0, {}),
    ])
    hit = in_the_world([
        (0.0, {}),
        (0.2, dict(hips=(-10, 2, -4), hips_r=(3, -12, 4), body=(8, -17, 12), head=(-14, -24, 20), hand_r=(4, -50, 88), aim=(-0.30, -0.50, 0.82), edge=(1, 0, 0), hand_l=(10, 46, 112), foot_l=(8, 3, 6, 0), foot_r=(-21, -4, 0, 0)), "out"),
        (0.55, dict(hips=(-7, 1, -9), hips_r=(0, 7, -10), body=(3, 14, -4), head=(6, 2, 22), hand_r=(17, -42, 78), aim=(0.22, -0.20, 0.95), edge=(1, 0, 0), hand_l=(20, 38, 76), foot_l=(6, 3, 0, 0), foot_r=(-21, -4, 0, 0))),
        (1.0, {}),
    ])
    # He kneels, holds it up before his face, and this time he listens
    death = in_the_world([
        (0.0, {}),
        (0.12, dict(hips=(-7, 0, -2), hips_r=(0, -12, 2), body=(5, -18, 6), head=(-10, -28, 10), hand_r=(4, -50, 90), aim=(-0.28, -0.40, 0.87), edge=(1, 0, 0), hand_l=(8, 46, 114), foot_r=(-18, -4, 0, 0)), "out"),
        (0.30, dict(hips=(0, 0, -30), hips_r=(0, 4, -4), body=(0, 14, -2), head=(0, 16, 6), hand_r=(25, -34, 96), aim=(0.04, -0.04, 1), edge=(1, 0, 0), hand_l=(34, 22, 80), foot_l=(16, 4, 0, 0), foot_r=(-24, -5, 0, 68)), "fast"),
        (0.46, dict(hips=(0, 0, -29), hips_r=(0, 2, -4), body=(0, 6, 2), head=(0, -2, 6), hand_r=(25, -34, 98), aim=(0.05, -0.05, 1), edge=(1, 0, 0), hand_l=(40, 6, 146), shield=(0, 0, 160), foot_l=(16, 4, 0, 0), foot_r=(-24, -5, 0, 68))),
        (0.60, dict(hips=(0, 0, -31), hips_r=(0, 4, -4), body=(0, 14, 2), head=(0, 24, 4), hand_r=(25, -34, 90), aim=(0.06, -0.10, 1), edge=(1, 0, 0), hand_l=(38, 8, 134), shield=(0, 0, 160), foot_l=(16, 4, 0, 0), foot_r=(-24, -5, 0, 68))),
        (0.76, dict(hips=(-4, 24, -50), hips_r=(-82, 8, -18), body=(-6, 12, 0), head=(12, 14, 12), hand_r=(28, -40, 92), aim=(0.50, 0.20, 0.60), edge=(1, 0, 0), hand_l=(38, 34, 104), shield=(0, 0, 90), foot_l=(6, 6, 4, 0), foot_r=(-16, -10, 4, 0), limp=(1,)), "fast"),
        (0.85, dict(hips=(-4, 26, -47), hips_r=(-76, 8, -18), body=(3, 10, 0), head=(-8, 10, 14), hand_r=(30, -36, 84), aim=(0.65, 0.40, 0.25), edge=(1, 0, 0), hand_l=(42, 32, 102), shield=(0, 0, 70), foot_l=(6, 6, 2, 0), foot_r=(-16, -12, 2, 0), limp=(1,)), "out"),
        (1.0, dict(hips=(-4, 26, -52), hips_r=(-88, 8, -18), body=(0, 10, 0), head=(6, 12, 14), hand_r=(32, -30, 78), aim=(0.80, 0.50, 0.04), edge=(1, 0, 0), hand_l=(42, 32, 100), shield=(0, 0, 60), foot_l=(6, 6, 0, 0), foot_r=(-16, -12, 0, 0), limp=(1,))),
    ])

    def idle(self, stance, t):
        """Lifts it to his ear. Then he shakes his head."""
        lift = bump(t, 0.10, 0.36, 0.92)
        no = bump(t, 0.46, 0.60, 0.80) * math.sin(acting.TAU * (t - 0.46) / 0.15)
        return plus(stance, hips=(0, 0.8 * swing(t), -0.5 * (1 - math.cos(acting.TAU * t))), body=(0, 1.2 * swing(t, 2), 1.2 * swing(t) + 4 * lift), head=(-11 * lift, 4 * lift, 20 * lift + 9 * no),
                    hand_r=(0, 0, 0.5 * swing(t, 2)), hand_l=(-5 * lift, -3 * lift, 68 * lift), shield=(0, 0, 40 * lift))

    def walk(self, stance, t):
        """A march: straight back, a knee lifted high, a hard landing that shakes the crest."""
        step, rise, plant = swing(t, 1, 0.25), abs(swing(t)), max(0.0, swing(t, 1, 0.5))
        thump = max(0.0, 1 - ((t * 2) % 1.0) * 4)
        feet = acting.walk_feet(t, 29, 24, (1, 2), (1, -2), 34)
        return {**plus(stance, hips=(1, 3.2 * swing(t), 6.0 * rise - 5.0 * thump - 3), hips_r=(5 * swing(t), 2, 10 + 11 * step), body=(-4 * swing(t), -3 + 5 * thump, -2 - 14 * step), head=(0, 1 + 5 * thump, -8 + 6 * step),
                       hand_r=(4 + 7 * step, 0, 6 * plant), aim=(0.06 - 0.12 * step, 0, 0), hand_l=(-8 * step, 0, 3 * rise - 2)), **feet}


MORE = {"sergeant": {"Attack2": (18, False)}, "commander": {"Attack2": (18, False)}}
ACTORS = dict(sergeant=Sergeant, commander=Commander)
