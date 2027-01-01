"""Performances of the player's four classes, with the machinery of acting.py. Registered by animations.py.

The game hangs weapons on the hands: their length runs along `aim`, and their width lies across both `aim` and `edge`, so a blade
cuts in the plane that `edge` stands on. The blow lands at 0.6. Instant attacks squeeze a clip into 0.28 s, so poses are simple and large.
"""

import math

import acting
from acting import bump, plus, swing, walk_feet


def other_side(keys):
    """The same fall to the other side."""
    def flip(name, value):
        if name in ("hips", "hand_l", "hand_r", "aim"):
            return (value[0], -value[1], value[2])
        if name in ("hips_r", "body", "head"):
            return (-value[0], value[1], -value[2])
        return (value[0], -value[1], *value[2:]) if name.startswith("foot") else value
    swap = {"hand_l": "hand_r", "hand_r": "hand_l", "foot_l": "foot_r", "foot_r": "foot_l"}
    return [(key[0], {swap.get(name, name): flip(name, value) for name, value in key[1].items()}, *key[2:]) for key in keys]


BACKWARDS = [
    (0.0, {}),
    (0.14, dict(hips=(-8, 0, 5), hips_r=(0, -20, 8), body=(8, -30, 10), head=(-10, -34, 10), hand_r=(2, -54, 118), aim=(-0.2, -0.8, 0.6), hand_l=(8, 52, 120), limp=(0.5,)), "out"),
    (0.45, dict(hips=(-40, 0, -49), hips_r=(10, -88, 22), body=(0, 8, 0), head=(0, -16, 18), hand_r=(4, -58, 124), aim=(0.1, -0.9, 0.5), hand_l=(2, 58, 118), foot_l=(20, 6, 14, 0), foot_r=(5, -6, 5, 0), limp=(1,))),
    (0.58, dict(hips=(-44, 0, -44), hips_r=(8, -76, 26), body=(0, -10, 0), head=(0, 14, 22), hand_r=(2, -58, 110), aim=(0, -1, 0.1), hand_l=(0, 58, 106), foot_l=(8, 6, 3, 0), foot_r=(5, -8, 2, 0), limp=(1,))),
    (0.75, dict(hips=(-46, 0, -52), hips_r=(6, -88, 28), body=(0, 0, 6), head=(0, -4, 34), hand_r=(0, -56, 98), aim=(0, -1, 0), hand_l=(-2, 56, 94), foot_l=(3, 8, 0, 0), foot_r=(7, -8, 0, 0), limp=(1,))),
    (1.0, dict(hips=(-46, 0, -52), hips_r=(6, -88, 28), body=(0, 0, 6), head=(0, -4, 36), hand_r=(0, -56, 96), aim=(0, -1, 0), hand_l=(-2, 56, 92), foot_l=(3, 8, 0, 0), foot_r=(7, -8, 0, 0), limp=(1,))),
]
# To the knees, a moment of praying, then on the face.
FORWARDS = [
    (0.0, {}),
    (0.3, dict(hips=(0, 0, -31), hips_r=(0, -6, 0), body=(0, -14, 0), head=(0, -30, 8), hand_r=(8, -48, 72), aim=(0.6, -0.7, -0.1), hand_l=(22, 42, 74), foot_l=(-24, 4, 0, 75), foot_r=(-30, -4, 0, 75)), "fast"),
    (0.5, dict(hips=(4, 0, -33), hips_r=(0, 8, 6), body=(0, 18, 4), head=(0, 28, 8), hand_r=(14, -46, 62), aim=(0.7, -0.7, -0.1), hand_l=(18, 44, 64), foot_l=(-24, 4, 0, 75), foot_r=(-30, -4, 0, 75))),
    (0.72, dict(hips=(18, 0, -54), hips_r=(5, 80, 10), body=(0, 12, 6), head=(0, -14, 28), hand_r=(20, -52, 120), aim=(0.2, -0.9, 0.4), hand_l=(10, 54, 118), foot_l=(-26, 6, 3, 80), foot_r=(-30, -6, 3, 80), limp=(0.5,)), "fast"),
    (0.82, dict(hips=(19, 0, -51), hips_r=(5, 74, 10), body=(0, 8, 6), head=(0, -4, 32), hand_r=(20, -52, 114), aim=(0.1, -0.9, 0.3), hand_l=(10, 54, 112), foot_l=(-5, 6, 0, 80), foot_r=(-5, -6, 0, 80), limp=(1,))),
    (1.0, dict(hips=(19, 0, -54), hips_r=(5, 84, 10), body=(0, 8, 6), head=(0, -4, 36), hand_r=(20, -52, 112), aim=(0.1, -0.9, 0.3), hand_l=(10, 54, 110), foot_l=(-5, 6, 0, 80), foot_r=(-5, -6, 0, 80), limp=(1,))),
]
# Down along a staff, and over to the side.
SIDEWAYS = [
    (0.0, {}),
    (0.16, dict(hips=(-5, 0, 2), hips_r=(0, -14, 8), body=(6, -24, 8), head=(-6, -22, 8), hand_r=(16, -38, 92), aim=(-0.2, -0.3, 0.93), hand_l=(12, 44, 104)), "out"),
    (0.42, dict(hips=(-2, 0, -32), hips_r=(0, 4, 0), body=(0, 18, 0), head=(0, 24, 6), hand_r=(24, -28, 88), aim=(0.05, -0.08, 1), hand_l=(26, -8, 78), foot_l=(-22, 3, 0, 72), foot_r=(-28, -4, 0, 72)), "fast"),
    (0.68, dict(hips=(0, -22, -54), hips_r=(84, 12, 14), body=(6, 12, 0), head=(-10, 8, -6), hand_r=(36, 0, 104), aim=(0.9, 0.10, 0.3), hand_l=(32, 18, 74), foot_l=(-6, -2, 4, 0), foot_r=(-14, 8, 4, 0), limp=(1,)), "fast"),
    (0.8, dict(hips=(0, -24, -50), hips_r=(77, 12, 14), body=(-3, 12, 0), head=(6, 8, -6), hand_r=(36, 0, 100), aim=(0.9, 0.06, 0.3), hand_l=(32, 18, 70), foot_l=(-6, -2, 2, 0), foot_r=(-14, 8, 2, 0), limp=(1,))),
    (1.0, dict(hips=(0, -24, -54), hips_r=(87, 12, 14), body=(0, 12, 0), head=(-4, 10, -6), hand_r=(36, -3, 98), aim=(0.9, 0.03, 0.3), hand_l=(32, 18, 68), foot_l=(-6, -2, 0, 0), foot_r=(-14, 8, 0, 0), limp=(1,))),
]


class Hero(acting.Actor):
    speed = 430.0
    seconds = {**acting.Actor.seconds, "Attack": 0.6, "Cast": 0.45, "Death": 0.8}


class Mage(Hero):
    """Hurries bent over his staff, like someone with a long list. The light at the end of the staff is where spells begin, 55 cm ahead and 85 up."""

    stance = dict(hips=(0, 0, -2), hips_r=(0, 4, -12), body=(0, 10, -4), head=(0, -10, 12), hand_r=(25, -31, 80), aim=(0.06, -0.10, 0.99), edge=(1, 0, 0),
                  hand_l=(26, 22, 80), foot_l=(7, 1, 0, 0), foot_r=(-6, -2, 0, 0))
    # Instant spells leave at once, so the thrust comes early and is held.
    cast = [
        (0.0, {}),
        (0.18, dict(hips=(-5, 0, -4), hips_r=(0, -6, -30), body=(0, -8, -14), head=(0, 6, 36), hand_r=(0, -38, 92), aim=(0.25, 0.1, 0.96), hand_l=(38, 10, 92))),
        (0.46, dict(hips=(11, 0, -8), hips_r=(0, 12, 18), body=(0, 12, 12), head=(0, -18, -24), hand_r=(16, -30, 88), aim=(0.64, -0.34, 0.70), hand_l=(-12, 36, 96), foot_l=(20, 2, 0, 0), foot_r=(-15, -3, 1, 20)), "fast"),
        (0.60, dict(hips=(12, 0, -8), hips_r=(0, 13, 20), body=(0, 14, 14), head=(0, -20, -28), hand_r=(18, -30, 88), aim=(0.64, -0.38, 0.68), hand_l=(-16, 38, 100), foot_l=(20, 2, 0, 0), foot_r=(-15, -3, 1, 22)), "out"),
        (0.78, dict(hips=(9, 0, -7), hips_r=(0, 11, 12), body=(0, 12, 8), head=(0, -16, -16), hand_r=(20, -31, 86), aim=(0.60, -0.14, 0.78), hand_l=(0, 34, 92), foot_l=(20, 2, 0, 0), foot_r=(-15, -3, 0, 12))),
        (1.0, {}),
    ]
    attack = cast
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-8, 0, -4), hips_r=(0, -10, 6), body=(6, -18, 8), head=(-8, -14, 8), hand_r=(14, -38, 88), aim=(-0.2, -0.35, 0.9), hand_l=(28, 30, 102), foot_r=(-15, -3, 0, 0)), "out"),
        (1.0, {}),
    ]
    death = SIDEWAYS

    def walk(self, stance, t):
        step, rise = swing(t, 1, 0.25), abs(swing(t))
        feet = walk_feet(t, 24, 11, (1, 0), (1, 0), 30)
        # The staff is set down with the left foot
        return {**plus(stance, hips=(3, 1.2 * swing(t), 3.4 * rise - 2.6), hips_r=(3 * swing(t), 7, 10 + 8 * step), body=(-3 * swing(t), 6, -2 - 12 * step), head=(0, -8 + 3 * rise, -8 + 5 * step),
                       hand_r=(1 - 5 * step, -2, 2 + 3 * rise), aim=(0.02 + 0.16 * step, -0.04, 0), hand_l=(-8 - 9 * step, 4, 2 + 3 * rise)), **feet}


class Warrior(Hero):
    """Carries the sword on his shoulder like a beam, and walks as if the ground owed him something."""

    stance = dict(hips=(0, 0, -5), hips_r=(0, 4, -14), body=(0, 8, -8), head=(0, -9, 20), hand_r=(24, -30, 92), aim=(-0.60, -0.20, 0.77), edge=(0.75, 0, 0.62),
                  hand_l=(18, 42, 72), foot_l=(12, 4, 0, 0), foot_r=(-11, -4, 0, 0), hold=(-13,))
    attack = [
        (0.0, {}),
        (0.18, dict(hips=(-3, 0, -7), hips_r=(0, -2, -24), body=(0, -2, -16), head=(0, 0, 36), hand_r=(16, -24, 106), aim=(-0.55, -0.1, 0.83), edge=(0.5, 0.6, 0.4), hand_l=(16, 4, 98), grip=(0.9,))),
        (0.42, dict(hips=(-10, 0, -8), hips_r=(0, -9, -30), body=(-4, -16, -18), head=(0, 6, 42), hand_r=(4, -15, 134), aim=(-0.84, 0.12, 0.52), edge=(0, 1, 0), grip=(1,), foot_l=(14, 4, 0, 0), foot_r=(-20, -5, 0, 0))),
        (0.50, dict(hips=(-11, 0, -8), hips_r=(0, -10, -32), body=(-4, -18, -20), head=(0, 8, 44), hand_r=(2, -14, 136), aim=(-0.90, 0.14, 0.42), edge=(0, 1, 0), grip=(1,), foot_l=(20, 4, 9, -18), foot_r=(-20, -5, 0, 0))),
        (0.60, dict(hips=(16, 0, -19), hips_r=(0, 20, 12), body=(3, 24, 10), head=(0, -30, -18), hand_r=(46, -10, 84), aim=(0.80, 0.06, 0.58), edge=(0, 1, 0), grip=(1,), foot_l=(36, 5, 0, 0), foot_r=(-20, -5, 3, 28)), "fast"),
        (0.72, dict(hips=(18, 0, -25), hips_r=(0, 24, 14), body=(3, 29, 12), head=(0, -36, -20), hand_r=(44, -9, 76), aim=(0.74, 0.05, 0.70), edge=(0, 1, 0), grip=(1,), foot_l=(36, 5, 0, 0), foot_r=(-20, -5, 4, 34)), "out"),
        (0.86, dict(hips=(11, 0, -15), hips_r=(0, 13, 0), body=(2, 16, 0), head=(0, -18, 2), hand_r=(38, -20, 84), aim=(0.55, -0.1, 0.83), edge=(0.4, 0.7, 0), grip=(0.9,), foot_l=(36, 5, 0, 0), foot_r=(-20, -5, 2, 16))),
        (1.0, {}),
    ]
    # Plants his feet and roars.
    cast = [
        (0.0, {}),
        (0.22, dict(hips=(-3, 0, -12), hips_r=(0, 14, -6), body=(0, 26, 0), head=(0, 6, 8), hand_r=(30, -22, 84), aim=(-0.3, 0.1, 0.95), edge=(0.9, 0, 0.3), hand_l=(30, 24, 82))),
        (0.46, dict(hips=(6, 0, -8), hips_r=(0, -4, 4), body=(0, -16, 4), head=(0, -18, -4), hand_r=(10, -58, 112), aim=(0.15, -0.55, 0.82), edge=(1, 0, 0), hand_l=(12, 60, 108), foot_l=(18, 8, 0, 0), foot_r=(-15, -8, 0, 0)), "fast"),
        (0.66, dict(hips=(7, 0, -9), hips_r=(0, -4, 4), body=(0, -20, 4), head=(0, -20, -4), hand_r=(8, -60, 116), aim=(0.1, -0.6, 0.79), edge=(1, 0, 0), hand_l=(10, 62, 112), foot_l=(18, 8, 0, 0), foot_r=(-15, -8, 0, 0))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-6, 0, -7), hips_r=(0, -4, -4), body=(5, -10, 2), head=(-8, -18, 22), hand_r=(20, -36, 94), hand_l=(26, 46, 88), foot_r=(-16, -4, 0, 0)), "out"),
        (1.0, {}),
    ]
    death = BACKWARDS

    def walk(self, stance, t):
        """Heavy: the whole body drops on every step, the free fist swings wide."""
        step, rise = swing(t, 1, 0.25), abs(swing(t))
        thump = max(0.0, 1 - ((t * 2) % 1.0) * 3.5)
        feet = walk_feet(t, 27, 14, (1, 3), (1, -3), 26)
        return {**plus(stance, hips=(2, 3.6 * swing(t), 4.4 * rise - 4.0 * thump - 1.5), hips_r=(7 * swing(t), 6, 10 + 10 * step), body=(-7 * swing(t), 6 + 4 * thump, -2 - 15 * step), head=(0, -10 + 3 * thump, -8 + 6 * step),
                       hand_r=(0, 0, -2 * thump), hand_l=(2 - 20 * step, 4, 3 * abs(step))), **feet}


class Guardian(Hero):
    """Marches behind the shield. Everything he does begins and ends there."""

    stance = dict(hips=(0, 0, -5), hips_r=(0, 4, -22), body=(0, 7, -8), head=(0, -8, 28), hand_r=(14, -44, 80), aim=(0.52, -0.34, 0.78), edge=(0.3, 0.9, 0),
                  hand_l=(34, 20, 86), foot_l=(13, 4, 0, 0), foot_r=(-11, -4, 0, 0), shield=(0, -8, 20))
    attack = [
        (0.0, {}),
        (0.20, dict(hips=(1, 0, -8), hips_r=(0, 6, -14), body=(0, 10, 0), head=(0, -12, 14), hand_r=(0, -50, 92), aim=(-0.1, -0.5, 0.86), edge=(0.5, 0.8, 0), hand_l=(44, 14, 90), shield=(0, -4, 4))),
        (0.42, dict(hips=(-8, 0, -7), hips_r=(0, -6, -38), body=(-4, -10, -26), head=(0, 4, 52), hand_r=(-10, -38, 128), aim=(-0.62, -0.25, 0.74), edge=(0.2, 0.9, 0.3), hand_l=(40, 20, 96), foot_r=(-18, -5, 0, 0), shield=(0, -12, 24))),
        (0.50, dict(hips=(-9, 0, -7), hips_r=(0, -7, -41), body=(-5, -12, -28), head=(0, 5, 55), hand_r=(-12, -37, 130), aim=(-0.72, -0.25, 0.64), edge=(0.2, 0.9, 0.3), hand_l=(40, 20, 97), foot_l=(18, 4, 7, -16), foot_r=(-18, -5, 0, 0), shield=(0, -14, 24))),
        (0.60, dict(hips=(14, 0, -14), hips_r=(0, 14, 22), body=(5, 20, 20), head=(0, -24, -30), hand_r=(50, -16, 88), aim=(0.94, 0.20, 0.18), edge=(-0.2, 0.55, 0.8), hand_l=(10, 44, 88), foot_l=(33, 6, 0, 0), foot_r=(-18, -5, 3, 26), shield=(0, 0, 46)), "fast"),
        (0.72, dict(hips=(15, 0, -17), hips_r=(0, 17, 30), body=(6, 24, 26), head=(0, -28, -40), hand_r=(40, 10, 78), aim=(0.66, 0.74, 0.05), edge=(-0.2, 0.3, 0.9), hand_l=(6, 46, 86), foot_l=(33, 6, 0, 0), foot_r=(-18, -5, 4, 30), shield=(0, 0, 52)), "out"),
        (0.86, dict(hips=(10, 0, -11), hips_r=(0, 11, 2), body=(3, 14, 4), head=(0, -18, 2), hand_r=(30, -24, 82), aim=(0.7, 0.1, 0.6), edge=(0.2, 0.9, 0), hand_l=(26, 34, 88), foot_l=(33, 6, 0, 0), foot_r=(-18, -5, 2, 14), shield=(0, -4, 30))),
        (1.0, {}),
    ]
    # Shield up. The game holds attacks off with it.
    cast = [
        (0.0, {}),
        (0.18, dict(hips=(-5, 0, -8), hips_r=(0, 0, -26), body=(0, 4, -12), head=(0, -4, 36), hand_l=(26, 22, 96), shield=(0, -16, 22))),
        (0.42, dict(hips=(7, 0, -15), hips_r=(0, 10, -8), body=(0, 14, -2), head=(0, -14, 8), hand_r=(-4, -50, 84), aim=(0.5, -0.5, 0.7), hand_l=(46, 2, 100), foot_l=(24, 5, 0, 0), foot_r=(-20, -6, 1, 16), shield=(0, -14, 4)), "fast"),
        (0.66, dict(hips=(7, 0, -16), hips_r=(0, 10, -8), body=(0, 15, -2), head=(0, -14, 8), hand_r=(-4, -50, 82), aim=(0.5, -0.5, 0.7), hand_l=(46, 2, 99), foot_l=(24, 5, 0, 0), foot_r=(-20, -6, 1, 16), shield=(0, -14, 4))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-6, 0, -7), hips_r=(0, -4, -18), body=(4, -6, -6), head=(-6, -14, 28), hand_r=(8, -50, 86), hand_l=(32, 20, 96), foot_r=(-16, -4, 0, 0), shield=(6, -16, 18)), "out"),
        (1.0, {}),
    ]
    death = FORWARDS

    def walk(self, stance, t):
        """A march: straight back, high knees, and the shield does not move."""
        step, rise = swing(t, 1, 0.25), abs(swing(t))
        thump = max(0.0, 1 - ((t * 2) % 1.0) * 4)
        feet = walk_feet(t, 25, 18, (1, 2), (1, -2), 24)
        return {**plus(stance, hips=(1, 2.2 * swing(t), 4.6 * rise - 3.6 * thump - 1.0), hips_r=(4 * swing(t), 2, 14 + 8 * step), body=(-4 * swing(t), 1 + 3 * thump, -2 - 9 * step), head=(0, -2 + 3 * thump, -12 + 3 * step),
                       hand_r=(-2 + 8 * step, 0, 2 * rise), hand_l=(1, 0, 2 * rise), shield=(0, 2 * thump, -6)), **feet}


class Assassin(Hero):
    """Low, on the balls of his feet, with both blades forward."""

    stance = dict(hips=(-2, 0, -10), hips_r=(0, 11, -18), body=(0, 15, -6), head=(0, -20, 22), hand_r=(28, -30, 92), aim=(0.90, 0.38, 0.20), edge=(0, -0.3, 1),
                  hand_l=(36, 26, 98), foot_l=(17, 4, 0, 0), foot_r=(-16, -5, 0, 10), shield=(0, -16, -32))
    # Both blades out to the sides, then across each other through whoever stands there.
    attack = [
        (0.0, {}),
        (0.22, dict(hips=(-6, 0, -20), hips_r=(0, 12, -20), body=(0, 12, -10), head=(0, -22, 28), hand_r=(8, -52, 100), aim=(0.25, -0.9, 0.3), edge=(0, 0, 1), hand_l=(18, 50, 104), shield=(0, -10, 60))),
        (0.46, dict(hips=(-9, 0, -20), hips_r=(0, 6, -12), body=(0, -6, -6), head=(0, -8, 16), hand_r=(-10, -54, 112), aim=(-0.35, -0.9, 0.3), edge=(0, 0, 1), hand_l=(-8, 54, 112), foot_l=(20, 4, 5, -12), foot_r=(-20, -5, 0, 8), shield=(0, -12, 108))),
        (0.60, dict(hips=(22, 0, -22), hips_r=(0, 26, 12), body=(0, 24, 8), head=(0, -38, -14), hand_r=(46, 4, 96), aim=(0.82, 0.56, 0.10), edge=(0, 0, 1), hand_l=(44, -4, 108), foot_l=(42, 5, 0, 0), foot_r=(-20, -5, 4, 36), shield=(0, -10, -36)), "fast"),
        (0.72, dict(hips=(24, 0, -24), hips_r=(0, 28, 16), body=(0, 26, 10), head=(0, -42, -18), hand_r=(32, 16, 94), aim=(0.30, 0.95, 0.05), edge=(0, 0, 1), hand_l=(32, -18, 108), foot_l=(42, 5, 0, 0), foot_r=(-20, -5, 5, 40), shield=(0, -6, -74)), "out"),
        (0.86, dict(hips=(14, 0, -20), hips_r=(0, 22, 0), body=(0, 22, 2), head=(0, -34, 4), hand_r=(32, -8, 92), aim=(0.72, 0.66, 0.15), edge=(0, -0.1, 1), hand_l=(36, 8, 102), foot_l=(42, 5, 0, 0), foot_r=(-20, -5, 2, 24), shield=(0, -12, -52))),
        (1.0, {}),
    ]
    # The left hand throws something down in front of him.
    cast = [
        (0.0, {}),
        (0.18, dict(hips=(-6, 0, -16), hips_r=(0, 8, 14), body=(0, 6, 16), head=(0, -14, -24), hand_l=(-4, 44, 128), shield=(0, -80, 20), hand_r=(26, -34, 90))),
        (0.46, dict(hips=(12, 0, -24), hips_r=(0, 24, -20), body=(0, 28, -22), head=(0, -36, 34), hand_l=(50, 8, 84), shield=(0, 30, -10), hand_r=(-6, -46, 96), aim=(-0.3, -0.9, 0.3), foot_l=(30, 4, 0, 0), foot_r=(-20, -5, 2, 26)), "fast"),
        (0.66, dict(hips=(13, 0, -25), hips_r=(0, 25, -24), body=(0, 30, -26), head=(0, -38, 40), hand_l=(46, 2, 78), shield=(0, 36, -20), hand_r=(-10, -46, 98), aim=(-0.4, -0.9, 0.3), foot_l=(30, 4, 0, 0), foot_r=(-20, -5, 2, 28)), "out"),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-10, 0, -14), hips_r=(0, 2, 4), body=(8, -4, 12), head=(-10, -20, 4), hand_r=(20, -40, 100), hand_l=(28, 36, 110), foot_r=(-22, -5, 0, 8)), "out"),
        (1.0, {}),
    ]
    death = other_side(BACKWARDS)

    def idle(self, stance, t):
        """Never quite still: the weight goes from foot to foot and the head keeps looking."""
        look = bump(t, 0.10, 0.22, 0.45) - bump(t, 0.55, 0.68, 0.92)
        return plus(stance, hips=(0, 1.8 * swing(t), -1.1 * (1 - math.cos(math.tau * t))), body=(0, 1.5 * swing(t), 3 * swing(t)), head=(3 * look, 0, 20 * look), hand_r=(1.5 * swing(t), 0, 1.5 * swing(t)), hand_l=(-1.5 * swing(t), 0, 1.5 * swing(t, 2)))

    def walk(self, stance, t):
        """Prowls: long low steps, hardly any bounce, blades swept back."""
        step, rise = swing(t, 1, 0.25), abs(swing(t))
        feet = walk_feet(t, 33, 10, (3, 0), (3, 0), 34)
        return {**plus(stance, hips=(4, 1.0 * swing(t), 2.0 * rise - 2.5), hips_r=(3 * swing(t), 8, 18 + 12 * step), body=(-2 * swing(t), 6, 4 - 20 * step), head=(0, -12, -20 + 8 * step),
                       hand_r=(-26 + 9 * step, -10, -4 + 2 * rise), aim=(-0.10, -0.62, -0.30), hand_l=(-32 - 9 * step, 10, -6 + 2 * rise), shield=(0, 20, 40)), **feet}


ACTORS = dict(hero_mage=Mage, hero_warrior=Warrior, hero_guardian=Guardian, hero_assassin=Assassin)
