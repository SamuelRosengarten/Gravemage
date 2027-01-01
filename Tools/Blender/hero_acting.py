"""Performances of the player's four classes, with the machinery of acting.py. Registered by animations.py.

The game hangs weapons on the hands: their length runs along `aim`, and their width lies across both `aim` and `edge`, so a blade
cuts in the plane that `edge` stands on. The blow lands at 0.6. Instant attacks squeeze a clip into 0.28 s, so poses are simple and large:
one that gathers, one that has already struck, one in which the weight arrives.

Besides the six clips of everybody the heroes have those of CLIPS:
    Swing1, Swing2  a chain: the second begins where the first ended, and goes the other way
    Finisher        the third blow, with everything there is
    DashStrike      a lunge that arrives with the blow
    Dodge           out of the way, forward. The figure stays in its place, the game moves it
    Guard           a loop: how he stands while he holds something up
    Heavy           the slow blow of a charged attack: wind-up until 0.5
    Roll            thrown on his back by a blast that he looks at, over the shoulder, on one knee at 0.8 and up. In its place, like Dodge
"""

import math

import numpy as np

import acting
from acting import bump, ease, plus, swing

CLIPS = {"Swing1": (18, False), "Swing2": (18, False), "Finisher": (24, False), "DashStrike": (20, False), "Dodge": (18, False), "Guard": (40, True), "Heavy": (30, False), "Roll": (18, False)}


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


def deeper(keys, by):
    """A fall of somebody whose hips are higher: the further down they go, the more of it is added."""
    return [(key[0], {name: (value[0], value[1], value[2] + by * min(0.0, value[2]) / 54) if name == "hips" else value for name, value in key[1].items()}, *key[2:]) for key in keys]


BACKWARDS = deeper([
    (0.0, {}),
    (0.14, dict(hips=(-8, 0, 5), hips_r=(0, -20, 8), body=(8, -30, 10), head=(-10, -34, 10), hand_r=(2, -44, 118), aim=(-0.2, -0.8, 0.6), hand_l=(8, 42, 120), limp=(0.5,)), "out"),
    (0.45, dict(hips=(-40, 0, -49), hips_r=(10, -88, 22), body=(0, 8, 0), head=(0, -16, 18), hand_r=(4, -50, 124), aim=(0.1, -0.9, 0.5), hand_l=(2, 50, 118), foot_l=(20, 6, 14, 0), foot_r=(5, -6, 5, 0), limp=(1,))),
    (0.58, dict(hips=(-44, 0, -44), hips_r=(8, -76, 26), body=(0, -10, 0), head=(0, 14, 22), hand_r=(2, -50, 110), aim=(0, -1, 0.1), hand_l=(0, 50, 106), foot_l=(8, 6, 3, 0), foot_r=(5, -8, 2, 0), limp=(1,))),
    (0.75, dict(hips=(-46, 0, -52), hips_r=(6, -88, 28), body=(0, 0, 6), head=(0, -4, 34), hand_r=(0, -48, 98), aim=(0, -1, 0), hand_l=(-2, 50, 94), foot_l=(3, 8, 0, 0), foot_r=(7, -8, 0, 0), limp=(1,))),
    (1.0, dict(hips=(-46, 0, -52), hips_r=(6, -88, 28), body=(0, 0, 6), head=(0, -4, 36), hand_r=(0, -48, 96), aim=(0, -1, 0), hand_l=(-2, 50, 92), foot_l=(3, 8, 0, 0), foot_r=(7, -8, 0, 0), limp=(1,))),
], -4)
# To the knees, a moment of praying, then on the face.
FORWARDS = deeper([
    (0.0, {}),
    (0.3, dict(hips=(0, 0, -31), hips_r=(0, -6, 0), body=(0, -14, 0), head=(0, -30, 8), hand_r=(8, -42, 74), aim=(0.6, -0.7, -0.1), hand_l=(22, 38, 76), foot_l=(-24, 4, 0, 75), foot_r=(-30, -4, 0, 75)), "fast"),
    (0.5, dict(hips=(4, 0, -33), hips_r=(0, 8, 6), body=(0, 18, 4), head=(0, 28, 8), hand_r=(14, -40, 64), aim=(0.7, -0.7, -0.1), hand_l=(18, 38, 66), foot_l=(-24, 4, 0, 75), foot_r=(-30, -4, 0, 75))),
    (0.72, dict(hips=(18, 0, -54), hips_r=(5, 80, 10), body=(0, 12, 6), head=(0, -14, 28), hand_r=(20, -46, 122), aim=(0.2, -0.9, 0.4), hand_l=(10, 48, 120), foot_l=(-26, 6, 3, 80), foot_r=(-30, -6, 3, 80), limp=(0.5,)), "fast"),
    (0.82, dict(hips=(19, 0, -51), hips_r=(5, 74, 10), body=(0, 8, 6), head=(0, -4, 32), hand_r=(20, -46, 116), aim=(0.1, -0.9, 0.3), hand_l=(10, 48, 114), foot_l=(-5, 6, 0, 80), foot_r=(-5, -6, 0, 80), limp=(1,))),
    (1.0, dict(hips=(19, 0, -54), hips_r=(5, 84, 10), body=(0, 8, 6), head=(0, -4, 36), hand_r=(20, -46, 114), aim=(0.1, -0.9, 0.3), hand_l=(10, 48, 112), foot_l=(-5, 6, 0, 80), foot_r=(-5, -6, 0, 80), limp=(1,))),
], -4)
# Down along a staff, and over to the side.
SIDEWAYS = deeper([
    (0.0, {}),
    (0.16, dict(hips=(-5, 0, 2), hips_r=(0, -14, 8), body=(6, -24, 8), head=(-6, -22, 8), hand_r=(16, -32, 94), aim=(-0.2, -0.3, 0.93), hand_l=(12, 38, 106)), "out"),
    (0.42, dict(hips=(-2, 0, -32), hips_r=(0, 4, 0), body=(0, 18, 0), head=(0, 24, 6), hand_r=(24, -24, 90), aim=(0.05, -0.08, 1), hand_l=(26, -8, 80), foot_l=(-22, 3, 0, 72), foot_r=(-28, -4, 0, 72)), "fast"),
    (0.68, dict(hips=(0, -22, -54), hips_r=(84, 12, 14), body=(6, 12, 0), head=(-10, 8, -6), hand_r=(36, 0, 106), aim=(0.9, 0.10, 0.3), hand_l=(32, 18, 76), foot_l=(-6, -2, 4, 0), foot_r=(-14, 8, 4, 0), limp=(1,)), "fast"),
    (0.8, dict(hips=(0, -24, -50), hips_r=(77, 12, 14), body=(-3, 12, 0), head=(6, 8, -6), hand_r=(36, 0, 102), aim=(0.9, 0.06, 0.3), hand_l=(32, 18, 72), foot_l=(-6, -2, 2, 0), foot_r=(-14, 8, 2, 0), limp=(1,))),
    (1.0, dict(hips=(0, -24, -54), hips_r=(87, 12, 14), body=(0, 12, 0), head=(-4, 10, -6), hand_r=(36, -3, 100), aim=(0.9, 0.03, 0.3), hand_l=(32, 18, 70), foot_l=(-6, -2, 0, 0), foot_r=(-14, 8, 0, 0), limp=(1,))),
], -4)


def thrown(hand_r, hand_l, aim=(0.0, -1.0, 0.0), shield=(0, 0, 0), tuck=52, high=0.0, side=10):
    """Roll. The turn itself is in Hero.pose. What he holds points to the side meanwhile, along the axis of the roll, and so stays off the ground."""
    x, y, z = hand_r
    a, b, c = hand_l
    held = dict(aim=aim, shield=shield)
    return [
        (0.0, {}),
        # The blast takes the feet away. Arms and head are late.
        (0.12, dict(hips=(-6, 0, 2 + high), body=(0, 24, 0), head=(0, 26, 0), hand_r=(x + 8, y - 6, z + 10), hand_l=(a + 8, b + 6, c + 10), foot_l=(20, 2, 14, 0), foot_r=(14, -2, 8, 0), limp=(0.6,), **held), "out"),
        (0.30, dict(hips=(-4, 0, -24 + high), hips_r=(side * 0.5, 0, side), body=(0, tuck * 0.8, 0), head=(0, 34, 0), hand_r=hand_r, hand_l=hand_l, foot_l=(38, 2, 30, 0), foot_r=(30, -2, 24, 0), limp=(1,), **held)),
        (0.46, dict(hips=(-2, 0, -16 + high), hips_r=(side, 0, side * 0.5), body=(0, tuck, 0), head=(0, 44, 0), hand_r=hand_r, hand_l=hand_l, foot_l=(34, 2, 42, 0), foot_r=(30, -2, 38, 0), limp=(1,), **held)),
        (0.62, dict(hips=(0, 0, -30 + high), hips_r=(side * 0.5, 0, 0), body=(0, tuck * 0.9, 0), head=(0, 26, 0), hand_r=hand_r, hand_l=hand_l, foot_l=(20, 2, 38, 0), foot_r=(8, -2, 34, 0), limp=(1,), **held)),
        # One knee and one foot, the head comes up last
        (0.78, dict(hips=(0, 0, -37), body=(0, 26, -6), head=(0, -12, 8), hand_r=(x - 4, y - 8, z + 2), hand_l=(a + 2, b + 2, c), foot_l=(24, 4, 0, 0), foot_r=(-26, -6, 2, 62), limp=(0,), aim=tuple(0.75 * v + w for v, w in zip(aim, (0.15, 0, 0.35))), shield=tuple(0.5 * v for v in shield))),
        (1.0, {}),
    ]


def run_feet(t, stride, lift, wide=(3, -3), carry=0.42, drive=0.5):
    """Left foot down at t = 0. Each foot carries for `carry` of the clip, kicks up behind, and comes through with the knee high."""
    result = {}
    for foot, phase, by in (("foot_l", 0.0, -wide[0]), ("foot_r", 0.5, -wide[1])):
        s = (t + phase) % 1.0
        if s < carry:
            k = s / carry
            result[foot] = (stride * (0.80 - 1.80 * k), by, 2.6 * max(0.0, (k - 0.72) / 0.28) ** 2, -16 * max(0.0, 1 - k * 4) + 24 * max(0.0, (k - 0.6) / 0.4) ** 1.5)
        else:
            k = (s - carry) / (1 - carry)
            up = math.sin(math.pi * k ** 0.8)
            result[foot] = (stride * (-1.0 + 1.80 * ease(k ** drive if drive > 1 else k)), by, 2.6 * (1 - k) ** 3 + lift * up, 24 + 48 * math.sin(math.pi * min(1.0, k * 1.5)) - 40 * ease(k))
    return result


class Hero(acting.Actor):
    grounded = ("Dodge", "Roll")
    speed = 560.0
    seconds = {**acting.Actor.seconds, "Idle": 2.6, "Walk": 0.56, "Attack": 0.6, "Cast": 0.45, "Death": 0.8, "Swing1": 0.5, "Swing2": 0.5, "Finisher": 0.75, "DashStrike": 0.55, "Dodge": 0.5, "Roll": 0.6, "Guard": 2.0, "Heavy": 1.0}
    # Hips in a run: lean, how low, how far they drop and turn. Shoulders: how far they turn back. Arms: how far they swing.
    gait = dict(lean=10, low=-5.0, drop=2.6, turn=9, sway=1.5, chest=16, arms=12, stride=34, lift=24)

    # Head over heels: (time, degrees) that the lean of the hips goes round, in Dodge for those who roll, and backwards in Roll
    spin = ()
    thrown_spin = (0.0, 0), (0.12, -22), (0.30, -92), (0.46, -188), (0.62, -292), (0.78, -346), (1.0, -360)

    def run(self, stance, t, **channels):
        """Lowest when the foot is under him, highest when none is down."""
        g = self.gait
        c, high = math.cos(math.tau * t), -math.cos(2 * math.tau * (t - 0.21))
        feet = run_feet(t, g["stride"], g["lift"], (stance["foot_l"][1] + 4, stance["foot_r"][1] - 4))
        pose = {**stance, **channels}
        pose = plus(pose, hips=(4, g["sway"] * math.sin(math.tau * (t + 0.04)), g["low"] + g["drop"] * high), hips_r=(3.0 * math.sin(math.tau * (t + 0.04)), g["lean"], -g["turn"] * c),
                    body=(-4.0 * math.sin(math.tau * (t + 0.04)), g["lean"] * 0.5 + 1.5 * high, (g["turn"] + g["chest"]) * c), head=(0, -g["lean"] * 1.1 - high, -g["chest"] * 0.8 * c),
                    hand_r=(g["arms"] * c, 0, 3.0 * c + high), hand_l=(-g["arms"] * c, 0, -3.0 * c + high))
        return {**pose, **feet}

    def guard(self, stance, t):
        """Holds still, as far as somebody can who expects a blow."""
        b = swing(t)
        return plus({**stance, **self.held}, hips=(0, 0, -0.5 * (1 - math.cos(math.tau * t))), body=(0, 0.9 * b, 0.6 * swing(t, 2)), hand_r=(0, 0, 0.6 * b), hand_l=(0, 0, 0.6 * b))

    def pose(self, action, t):
        if action == "Guard":
            return self.guard({**acting.DEFAULTS, **self.stance}, t)
        pose = super().pose(action, t)
        spin = self.spin if action == "Dodge" else self.thrown_spin if action == "Roll" else ()
        if spin:
            pose = plus(pose, hips_r=(0, float(np.interp(t, *zip(*spin))), 0))
        for foot in ("foot_l", "foot_r"):
            # The ankle turns, but the toes or the heel stay on the ground: whoever tips his foot stands higher
            x, y, z, tip = pose[foot]
            arm = (16.0 if tip > 0 else 8.0) * abs(math.sin(math.radians(tip))) - 8.0 * (1 - math.cos(math.radians(tip)))
            pose[foot] = (x, y, z + max(0.0, arm - max(0.0, z)) * (1 - pose["limp"][0]), tip)
        return pose


class Mage(Hero):
    """Stands like somebody who has all night: on one leg, the staff carries the rest. The light at the end of the staff is where spells begin, 55 cm ahead and 85 up."""

    stance = dict(hips=(-1, -3.0, -2), hips_r=(-4, 3, -14), body=(5, 9, -3), head=(-2, -9, 15), hand_r=(25, -24, 92), aim=(0.05, -0.08, 1.0), edge=(1, 0, 0),
                  hand_l=(25, 17, 84), foot_l=(11, 3, 0, 0), foot_r=(-5, -1, 0, 0))
    gait = dict(lean=12, low=-4.0, drop=2.4, turn=7, sway=1.0, chest=10, arms=6, stride=31, lift=18)
    # Instant spells leave at once, so the thrust comes early and is held.
    cast = [
        (0.0, {}),
        (0.18, dict(hips=(-5, 0, -5), hips_r=(0, -5, -30), body=(0, -8, -14), head=(0, 6, 36), hand_r=(2, -30, 96), aim=(0.25, 0.1, 0.96), hand_l=(36, 8, 96))),
        (0.46, dict(hips=(11, 0, -9), hips_r=(0, 12, 18), body=(0, 12, 12), head=(0, -18, -24), hand_r=(20, -24, 92), aim=(0.64, -0.34, 0.70), hand_l=(-12, 30, 98), foot_l=(22, 2, 0, 0), foot_r=(-15, -3, 1, 20)), "fast"),
        (0.60, dict(hips=(12, 0, -9), hips_r=(0, 13, 20), body=(0, 14, 14), head=(0, -20, -28), hand_r=(22, -24, 92), aim=(0.64, -0.38, 0.68), hand_l=(-16, 32, 102), foot_l=(22, 2, 0, 0), foot_r=(-15, -3, 1, 22)), "out"),
        (0.78, dict(hips=(9, 0, -7), hips_r=(0, 11, 12), body=(0, 12, 8), head=(0, -16, -16), hand_r=(22, -25, 90), aim=(0.60, -0.14, 0.78), hand_l=(0, 29, 94), foot_l=(22, 2, 0, 0), foot_r=(-15, -3, 0, 12))),
        (1.0, {}),
    ]
    attack = cast
    # The staff is flung out to the left, the free hand pushes past it
    swing1 = [
        (0.0, {}),
        (0.26, dict(hips=(-5, -2, -6), hips_r=(0, 0, -34), body=(0, -4, -22), head=(0, 2, 52), hand_r=(-10, -32, 104), aim=(-0.35, -0.45, 0.82), hand_l=(32, 2, 92))),
        (0.50, dict(hips=(-6, -2, -7), hips_r=(0, -2, -38), body=(0, -6, -26), head=(0, 4, 58), hand_r=(-14, -32, 108), aim=(-0.5, -0.5, 0.7), hand_l=(32, 0, 92), foot_l=(14, 3, 4, -10))),
        (0.60, dict(hips=(10, 2, -10), hips_r=(0, 10, 22), body=(0, 12, 20), head=(0, -14, -32), hand_r=(36, -6, 98), aim=(0.80, 0.20, 0.56), hand_l=(-6, 30, 100), foot_l=(25, 3, 0, 0), foot_r=(-14, -3, 1, 22)), "fast"),
        (0.74, dict(hips=(12, 3, -11), hips_r=(0, 12, 30), body=(0, 14, 28), head=(0, -16, -44), hand_r=(30, 12, 94), aim=(0.62, 0.68, 0.38), hand_l=(-14, 30, 104), foot_l=(25, 3, 0, 0), foot_r=(-14, -3, 2, 28)), "out"),
        (1.0, {}),
    ]
    # And back, with the free hand leading
    swing2 = [
        (0.0, {}),
        (0.24, dict(hips=(0, 2, -7), hips_r=(0, 8, 24), body=(0, 10, 24), head=(0, -12, -38), hand_r=(26, 14, 100), aim=(0.40, 0.72, 0.56), hand_l=(6, 24, 100), foot_l=(18, 3, 0, 0))),
        (0.50, dict(hips=(-2, 2, -7), hips_r=(0, 6, 28), body=(0, 8, 28), head=(0, -10, -44), hand_r=(22, 16, 104), aim=(0.20, 0.76, 0.62), hand_l=(4, 22, 104), foot_l=(18, 3, 0, 0), foot_r=(-2, -3, 4, -8))),
        (0.60, dict(hips=(9, -2, -10), hips_r=(0, 10, -20), body=(0, 12, -18), head=(0, -14, 30), hand_r=(32, -30, 98), aim=(0.86, -0.28, 0.42), hand_l=(42, 6, 98), foot_l=(-10, 3, 1, 20), foot_r=(18, -3, 0, 0)), "fast"),
        (0.74, dict(hips=(10, -3, -11), hips_r=(0, 11, -28), body=(0, 13, -24), head=(0, -16, 42), hand_r=(16, -42, 96), aim=(0.50, -0.78, 0.36), hand_l=(44, 2, 98), foot_l=(-10, 3, 2, 26), foot_r=(18, -3, 0, 0)), "out"),
        (1.0, {}),
    ]
    # Both hands on the staff, up, and down into the ground
    finisher = [
        (0.0, {}),
        (0.28, dict(hips=(-4, 0, 1), hips_r=(0, -10, -8), body=(0, -18, -4), head=(0, -12, 10), hand_r=(14, -12, 132), aim=(-0.15, 0.0, 1.0), grip=(1,), hold=(-15,))),
        (0.50, dict(hips=(-5, 0, 3), hips_r=(0, -13, -8), body=(0, -22, -4), head=(0, -14, 10), hand_r=(8, -11, 138), aim=(-0.35, 0.0, 0.94), grip=(1,), hold=(-15,), foot_l=(14, 3, 8, -14))),
        (0.60, dict(hips=(9, 0, -22), hips_r=(0, 20, 4), body=(0, 26, 2), head=(0, -34, -4), hand_r=(38, -7, 84), aim=(0.72, 0.05, 0.70), grip=(1,), hold=(-15,), foot_l=(28, 4, 0, 0), foot_r=(-20, -3, 2, 30)), "fast"),
        (0.74, dict(hips=(10, 0, -27), hips_r=(0, 24, 4), body=(0, 30, 2), head=(0, -40, -4), hand_r=(38, -7, 78), aim=(0.66, 0.05, 0.75), grip=(1,), hold=(-15,), foot_l=(28, 4, 0, 0), foot_r=(-20, -3, 3, 36)), "out"),
        (1.0, {}),
    ]
    # Carried by his own spell: leaning far ahead, the robe behind him
    dashstrike = [
        (0.0, {}),
        (0.22, dict(hips=(-6, 0, -13), hips_r=(0, 8, -30), body=(0, 12, -16), head=(0, -16, 42), hand_r=(-16, -30, 84), aim=(0.55, -0.20, 0.50), hand_l=(30, 12, 90), foot_l=(14, 3, 0, 0), foot_r=(-16, -3, 0, 12))),
        (0.48, dict(hips=(6, 0, -16), hips_r=(0, 22, -32), body=(0, 16, -18), head=(0, -30, 46), hand_r=(-20, -30, 82), aim=(0.66, -0.16, 0.52), hand_l=(32, 8, 92), foot_l=(30, 4, 6, -14), foot_r=(-24, -3, 2, 36))),
        (0.60, dict(hips=(22, 0, -18), hips_r=(0, 32, 14), body=(0, 20, 12), head=(0, -46, -24), hand_r=(44, -12, 104), aim=(0.72, 0.0, 0.70), hand_l=(-22, 28, 106), foot_l=(40, 4, 0, 0), foot_r=(-32, -3, 7, 50)), "fast"),
        (0.76, dict(hips=(20, 0, -20), hips_r=(0, 28, 16), body=(0, 20, 14), head=(0, -42, -28), hand_r=(40, -10, 100), aim=(0.74, 0.04, 0.68), hand_l=(-18, 30, 104), foot_l=(40, 4, 0, 0), foot_r=(-26, -3, 3, 40)), "out"),
        (1.0, {}),
    ]
    # He is not there any more: gathers the robe and sinks through it
    dodge = [
        (0.0, {}),
        (0.25, dict(hips=(6, 0, -24), hips_r=(0, 26, 20), body=(0, 26, 20), head=(0, -24, -30), hand_r=(28, 2, 88), aim=(0.20, 0.55, 0.80), hand_l=(22, -6, 96), foot_l=(20, 3, 0, 0), foot_r=(-24, -3, 2, 36)), "out"),
        (0.60, dict(hips=(12, 0, -27), hips_r=(0, 34, -26), body=(0, 24, -28), head=(0, -38, 44), hand_r=(4, -36, 92), aim=(-0.15, -0.60, 0.78), hand_l=(10, 42, 108), foot_l=(-22, 3, 2, 40), foot_r=(30, -3, 0, 0))),
        (0.82, dict(hips=(4, 0, -11), hips_r=(0, 12, -14), body=(0, 14, -10), head=(0, -14, 22), hand_r=(20, -28, 90), hand_l=(22, 28, 92), foot_l=(-6, 3, 0, 8), foot_r=(14, -3, 0, 0))),
        (1.0, {}),
    ]
    held = dict(hips=(-3, 0, -10), hips_r=(0, 4, -24), body=(0, 10, -14), head=(0, -10, 34), hand_r=(34, -6, 96), aim=(0.05, 0.42, 0.90), hand_l=(42, 16, 106), foot_l=(18, 4, 0, 0), foot_r=(-18, -4, 0, 8))
    # The staff goes up with one hand, the other calls something down
    heavy = [
        (0.0, {}),
        (0.30, dict(hips=(-3, 0, -3), hips_r=(0, -6, -20), body=(0, -12, -10), head=(0, -20, 24), hand_r=(12, -24, 134), aim=(0.10, -0.10, 1.0), hand_l=(26, 26, 72))),
        (0.50, dict(hips=(-4, 0, 1), hips_r=(0, -9, -22), body=(0, -18, -10), head=(0, -26, 24), hand_r=(8, -23, 142), aim=(-0.10, -0.12, 1.0), hand_l=(28, 30, 66), foot_l=(12, 3, 3, -8))),
        (0.60, dict(hips=(12, 0, -13), hips_r=(0, 16, 8), body=(0, 20, 8), head=(0, -26, -10), hand_r=(40, -16, 104), aim=(0.76, 0.0, 0.66), hand_l=(40, 18, 112), foot_l=(28, 3, 0, 0), foot_r=(-18, -3, 2, 26)), "fast"),
        (0.76, dict(hips=(13, 0, -14), hips_r=(0, 18, 8), body=(0, 22, 8), head=(0, -30, -10), hand_r=(40, -16, 100), aim=(0.74, 0.0, 0.68), hand_l=(42, 18, 112), foot_l=(28, 3, 0, 0), foot_r=(-18, -3, 3, 30)), "out"),
        (1.0, {}),
    ]
    roll = thrown((26, -20, 92), (28, 16, 90))
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-8, 0, -5), hips_r=(0, -10, 6), body=(6, -18, 8), head=(-8, -14, 8), hand_r=(14, -32, 92), aim=(-0.2, -0.35, 0.9), hand_l=(28, 26, 104), foot_r=(-15, -3, 0, 0)), "out"),
        (1.0, {}),
    ]
    death = SIDEWAYS

    def idle(self, stance, t):
        """Old fingers keep counting something, and every now and then he looks into the dark."""
        b, look = swing(t), bump(t, 0.45, 0.58, 0.86)
        return plus(stance, hips=(0, -0.7 * b, -0.5 * (1 - math.cos(math.tau * t))), hips_r=(-0.8 * b, 0, 0), body=(0.8 * b, 2.2 * b, 1.2 * b), head=(3 * look, -2 * b - 3 * look, -24 * look),
                    hand_r=(0, 0, 0.5 * b), hand_l=(1.2 * swing(t, 2), 1.5 * b, 2.4 * b + 1.0 * swing(t, 3)))

    def walk(self, stance, t):
        """In a hurry, and his knees know it. The staff goes ahead, the free hand holds the robe together."""
        return self.run(stance, t, hips_r=(0, 0, 0), body=(0, 4, 0), head=(0, -2, 0), hand_r=(28, -24, 92), aim=(0.42, -0.06, 0.90), hand_l=(8, 22, 84))


class Warrior(Hero):
    """Carries the sword on his shoulder like a beam, a thumb behind the belt, and stands as if the ground owed him something."""

    stance = dict(hips=(0, 3.2, -4), hips_r=(4, 0, -16), body=(-6, 4, -6), head=(3, -5, 20), hand_r=(25, -25, 98), aim=(-0.60, -0.20, 0.77), edge=(0.75, 0, 0.62),
                  hand_l=(12, 27, 76), foot_l=(2, 5, 0, 0), foot_r=(6, -10, 0, 0), hold=(-13,))
    gait = dict(lean=13, low=-7.5, drop=3.0, turn=12, sway=2.8, chest=14, arms=15, stride=35, lift=24)
    attack = [
        (0.0, {}),
        (0.18, dict(hips=(-3, 0, -7), hips_r=(0, -2, -24), body=(0, -2, -16), head=(0, 0, 36), hand_r=(16, -20, 108), aim=(-0.55, -0.1, 0.83), edge=(0.5, 0.6, 0.4), hand_l=(16, 4, 100), grip=(0.9,))),
        (0.42, dict(hips=(-10, 0, -8), hips_r=(0, -9, -30), body=(-4, -16, -18), head=(0, 6, 42), hand_r=(6, -13, 136), aim=(-0.84, 0.12, 0.52), edge=(0, 1, 0), grip=(1,), foot_l=(14, 4, 0, 0), foot_r=(-20, -5, 0, 0))),
        (0.50, dict(hips=(-11, 0, -8), hips_r=(0, -10, -32), body=(-4, -18, -20), head=(0, 8, 44), hand_r=(4, -12, 138), aim=(-0.90, 0.14, 0.42), edge=(0, 1, 0), grip=(1,), foot_l=(20, 4, 9, -18), foot_r=(-20, -5, 0, 0))),
        (0.60, dict(hips=(16, 0, -20), hips_r=(0, 20, 12), body=(3, 24, 10), head=(0, -30, -18), hand_r=(44, -8, 88), aim=(0.80, 0.06, 0.58), edge=(0, 1, 0), grip=(1,), foot_l=(36, 5, 0, 0), foot_r=(-20, -5, 3, 28)), "fast"),
        (0.72, dict(hips=(18, 0, -27), hips_r=(0, 24, 14), body=(3, 29, 12), head=(0, -36, -20), hand_r=(42, -7, 80), aim=(0.74, 0.05, 0.70), edge=(0, 1, 0), grip=(1,), foot_l=(36, 5, 0, 0), foot_r=(-20, -5, 4, 34)), "out"),
        (0.86, dict(hips=(11, 0, -15), hips_r=(0, 13, 0), body=(2, 16, 0), head=(0, -18, 2), hand_r=(36, -16, 88), aim=(0.55, -0.1, 0.83), edge=(0.4, 0.7, 0), grip=(0.9,), foot_l=(36, 5, 0, 0), foot_r=(-20, -5, 2, 16))),
        (1.0, {}),
    ]
    # From the shoulder, flat through everybody in front of him
    swing1 = [
        (0.0, {}),
        (0.28, dict(hips=(-7, -2, -10), hips_r=(-2, 2, -36), body=(0, -4, -30), head=(0, 2, 62), hand_r=(-8, -32, 104), aim=(-0.80, -0.52, 0.30), edge=(0, 0, 1), hand_l=(20, 2, 100), foot_l=(12, 5, 0, 0), foot_r=(-20, -6, 0, 0))),
        (0.50, dict(hips=(-9, -3, -11), hips_r=(-3, 1, -42), body=(0, -6, -36), head=(0, 4, 72), hand_r=(-14, -31, 104), aim=(-0.92, -0.34, 0.20), edge=(0, 0, 1), hand_l=(18, 0, 98), foot_l=(18, 5, 6, -14), foot_r=(-20, -6, 0, 0))),
        (0.60, dict(hips=(13, 2, -17), hips_r=(3, 12, 20), body=(4, 14, 22), head=(0, -18, -32), hand_r=(44, -6, 92), aim=(0.86, 0.28, 0.42), edge=(0, 0, 1), grip=(1,), foot_l=(32, 7, 0, 0), foot_r=(-20, -6, 3, 28)), "fast"),
        (0.74, dict(hips=(15, 4, -19), hips_r=(4, 14, 38), body=(6, 16, 40), head=(0, -20, -62), hand_r=(28, 20, 96), aim=(0.05, 0.98, 0.16), edge=(0, 0, 1), grip=(1,), foot_l=(32, 7, 0, 0), foot_r=(-20, -6, 5, 38)), "out"),
        (1.0, {}),
    ]
    # Back again, rising, out of the hips
    swing2 = [
        (0.0, {}),
        (0.24, dict(hips=(3, 4, -15), hips_r=(3, 12, 32), body=(4, 16, 36), head=(0, -18, -56), hand_r=(22, 20, 82), aim=(-0.05, 0.94, -0.10), edge=(0, 0, 1), grip=(1,), foot_l=(20, 7, 0, 0), foot_r=(-10, -6, 0, 0))),
        (0.50, dict(hips=(0, 5, -17), hips_r=(3, 12, 38), body=(4, 18, 42), head=(0, -18, -66), hand_r=(16, 22, 78), aim=(-0.35, 0.90, -0.14), edge=(0, 0, 1), grip=(1,), foot_l=(20, 7, 0, 0), foot_r=(-4, -6, 6, -10))),
        (0.60, dict(hips=(13, -2, -13), hips_r=(-3, 6, -14), body=(-4, 2, -14), head=(0, -6, 24), hand_r=(44, -16, 104), aim=(0.90, -0.22, 0.34), edge=(0, 0.3, 1), grip=(1,), foot_l=(-12, 7, 2, 24), foot_r=(26, -6, 0, 0)), "fast"),
        (0.74, dict(hips=(14, -4, -10), hips_r=(-4, 2, -34), body=(-6, -8, -32), head=(0, 2, 56), hand_r=(14, -44, 126), aim=(0.05, -0.84, 0.56), edge=(0, 0.6, 0.8), hand_l=(28, 22, 88), foot_l=(-12, 7, 4, 34), foot_r=(26, -6, 0, 0)), "out"),
        (1.0, {}),
    ]
    # A leap, and the door comes down
    finisher = [
        (0.0, {}),
        (0.26, dict(hips=(-4, 0, -22), hips_r=(0, 10, -16), body=(0, 14, -10), head=(0, -14, 24), hand_r=(0, -18, 96), aim=(-0.80, -0.20, 0.10), edge=(0, 1, 0), grip=(1,), foot_l=(12, 5, 0, 0), foot_r=(-16, -6, 0, 10))),
        (0.48, dict(hips=(6, 0, 20), hips_r=(0, -16, -4), body=(0, -28, -2), head=(0, 4, 6), hand_r=(0, -10, 142), aim=(-0.92, 0.05, -0.10), edge=(0, 1, 0), grip=(1,), foot_l=(18, 5, 16, 20), foot_r=(-22, -6, 18, 50)), "out"),
        (0.60, dict(hips=(18, 0, -28), hips_r=(0, 26, 6), body=(0, 26, 4), head=(0, -38, -8), hand_r=(46, -7, 94), aim=(0.72, 0.03, 0.69), edge=(0, 1, 0), grip=(1,), foot_l=(36, 7, 0, 0), foot_r=(-24, -6, 2, 44)), "fast"),
        (0.72, dict(hips=(19, 0, -33), hips_r=(0, 29, 6), body=(0, 30, 4), head=(0, -44, -8), hand_r=(44, -7, 92), aim=(0.66, 0.03, 0.75), edge=(0, 1, 0), grip=(1,), foot_l=(36, 7, 0, 0), foot_r=(-24, -6, 3, 50)), "out"),
        (0.84, dict(hips=(17, 0, -28), hips_r=(0, 24, 2), body=(0, 24, 0), head=(0, -36, 2), hand_r=(42, -9, 90), aim=(0.68, 0.0, 0.73), edge=(0, 1, 0), grip=(1,), foot_l=(36, 7, 0, 0), foot_r=(-24, -6, 2, 42))),
        (1.0, {}),
    ]
    # Shoulder first, the spikes too, and then the sword from below
    dashstrike = [
        (0.0, {}),
        (0.24, dict(hips=(2, 0, -22), hips_r=(0, 22, -40), body=(0, 20, -26), head=(0, -30, 58), hand_r=(-20, -32, 78), aim=(-0.90, -0.30, 0.0), edge=(0, 1, 0.2), hand_l=(30, 10, 92), foot_l=(24, 5, 0, 0), foot_r=(-26, -6, 2, 34))),
        (0.50, dict(hips=(12, 0, -24), hips_r=(0, 28, -42), body=(0, 22, -28), head=(0, -36, 62), hand_r=(-22, -30, 74), aim=(-0.92, -0.30, -0.06), edge=(0, 1, 0.2), hand_l=(32, 8, 92), foot_l=(36, 5, 5, -12), foot_r=(-30, -6, 3, 44))),
        (0.60, dict(hips=(24, 2, -20), hips_r=(0, 22, 14), body=(0, 14, 16), head=(0, -30, -20), hand_r=(50, -10, 88), aim=(0.80, 0.10, 0.58), edge=(0, 1, 0), grip=(1,), foot_l=(46, 6, 0, 0), foot_r=(-32, -6, 5, 48)), "fast"),
        (0.76, dict(hips=(24, 2, -16), hips_r=(0, 12, 22), body=(0, 0, 22), head=(0, -14, -34), hand_r=(38, -4, 122), aim=(0.50, 0.24, 0.84), edge=(0.5, 0.6, 0), grip=(1,), foot_l=(46, 6, 0, 0), foot_r=(-26, -6, 3, 36)), "out"),
        (1.0, {}),
    ]
    # Over the shoulder, sword and all
    dodge = [
        (0.0, {}),
        (0.16, dict(hips=(6, 0, -28), hips_r=(0, 0, -8), body=(0, 34, -8), head=(0, 30, 0), hand_r=(30, -24, 84), aim=(-0.2, -0.95, 0.1), hand_l=(32, 20, 78), foot_l=(14, 4, 0, 0), foot_r=(-20, -5, 2, 40), limp=(0,))),
        (0.34, dict(hips=(8, 0, -17), hips_r=(0, 0, -10), body=(0, 52, 0), head=(0, 44, 0), hand_r=(32, -24, 90), aim=(0.0, -1.0, 0.1), hand_l=(34, 20, 88), foot_l=(26, 2, 42, 0), foot_r=(20, -2, 40, 0), limp=(1,))),
        (0.54, dict(hips=(6, 0, -36), hips_r=(0, 0, -6), body=(0, 56, 0), head=(0, 44, 0), hand_r=(34, -24, 88), aim=(0.1, -1.0, 0.1), hand_l=(34, 20, 86), foot_l=(30, 2, 42, 0), foot_r=(26, -2, 40, 0), limp=(1,))),
        (0.74, dict(hips=(0, 0, -36), hips_r=(0, 0, -10), body=(0, 30, -4), head=(0, 0, 10), hand_r=(28, -26, 84), aim=(-0.2, -0.90, 0.35), hand_l=(28, 26, 76), foot_l=(20, 5, 0, 0), foot_r=(-18, -6, 2, 44), limp=(0,))),
        (1.0, {}),
    ]
    spin = (0.0, 0), (0.16, 42), (0.34, 165), (0.54, 275), (0.74, 378), (1.0, 360)
    held = dict(hips=(-4, 0, -14), hips_r=(0, 6, -30), body=(0, 10, -18), head=(0, -12, 44), hand_r=(28, -22, 116), aim=(0.15, 0.96, 0.05), edge=(0.95, 0, 0.3), hand_l=(32, 30, 108), foot_l=(18, 6, 0, 0), foot_r=(-20, -7, 0, 0))
    # Both hands, all the way round the back
    heavy = [
        (0.0, {}),
        (0.24, dict(hips=(-4, 0, -12), hips_r=(0, 4, -34), body=(0, 2, -26), head=(0, 0, 54), hand_r=(4, -26, 96), aim=(-0.70, -0.60, 0.20), edge=(0, 0.6, 0.8), grip=(1,), foot_l=(14, 6, 0, 0), foot_r=(-20, -7, 0, 0))),
        (0.50, dict(hips=(-12, 0, -8), hips_r=(0, -14, -34), body=(0, -24, -26), head=(0, 10, 54), hand_r=(0, -12, 142), aim=(-0.86, 0.14, -0.36), edge=(0, 1, 0), grip=(1,), foot_l=(20, 6, 10, -20), foot_r=(-22, -7, 0, 0)), "out"),
        (0.60, dict(hips=(18, 0, -26), hips_r=(0, 26, 12), body=(0, 26, 10), head=(0, -38, -16), hand_r=(48, -7, 94), aim=(0.74, 0.05, 0.67), edge=(0, 1, 0), grip=(1,), foot_l=(42, 7, 0, 0), foot_r=(-24, -7, 3, 36)), "fast"),
        (0.72, dict(hips=(20, 0, -32), hips_r=(0, 28, 14), body=(0, 30, 12), head=(0, -42, -18), hand_r=(44, -6, 90), aim=(0.66, 0.05, 0.75), edge=(0, 1, 0), grip=(1,), foot_l=(42, 7, 0, 0), foot_r=(-24, -7, 4, 42)), "out"),
        (0.84, dict(hips=(18, 0, -28), hips_r=(0, 24, 8), body=(0, 26, 6), head=(0, -36, -8), hand_r=(42, -8, 88), aim=(0.70, 0.03, 0.71), edge=(0, 1, 0), grip=(1,), foot_l=(42, 7, 0, 0), foot_r=(-24, -7, 3, 36))),
        (1.0, {}),
    ]
    # Plants his feet and roars.
    cast = [
        (0.0, {}),
        (0.22, dict(hips=(-3, 0, -13), hips_r=(0, 14, -6), body=(0, 26, 0), head=(0, 6, 8), hand_r=(30, -20, 86), aim=(-0.3, 0.1, 0.95), edge=(0.9, 0, 0.3), hand_l=(30, 20, 84))),
        (0.46, dict(hips=(6, 0, -9), hips_r=(0, -4, 4), body=(0, -16, 4), head=(0, -18, -4), hand_r=(10, -50, 114), aim=(0.15, -0.55, 0.82), edge=(1, 0, 0), hand_l=(12, 52, 110), foot_l=(18, 8, 0, 0), foot_r=(-15, -8, 0, 0)), "fast"),
        (0.66, dict(hips=(7, 0, -10), hips_r=(0, -4, 4), body=(0, -20, 4), head=(0, -20, -4), hand_r=(8, -52, 118), aim=(0.1, -0.6, 0.79), edge=(1, 0, 0), hand_l=(10, 54, 114), foot_l=(18, 8, 0, 0), foot_r=(-15, -8, 0, 0))),
        (1.0, {}),
    ]
    roll = thrown((30, -24, 88), (32, 22, 86), side=12)
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-6, 0, -7), hips_r=(0, -4, -4), body=(5, -10, 2), head=(-8, -18, 22), hand_r=(20, -32, 98), hand_l=(24, 40, 92), foot_r=(-16, -6, 0, 0)), "out"),
        (1.0, {}),
    ]
    death = BACKWARDS

    def idle(self, stance, t):
        """Breathes with the whole chest, rolls the shoulder under the sword, spits."""
        b, roll = swing(t), bump(t, 0.50, 0.64, 0.84)
        return plus(stance, hips=(0, 0.6 * b, -0.4 * (1 - math.cos(math.tau * t))), body=(-2.5 * roll, -2.8 * b, 2 * roll), head=(5 * roll, 2.0 * b + 3 * roll, -14 * roll), hand_r=(-1.0 * roll, 0, 1.2 * b + 3.0 * roll), hand_l=(0, 0.5 * b, 0.9 * b))

    def walk(self, stance, t):
        """A door that runs: the sword trails behind him and wants to stay."""
        return self.run(stance, t, hips_r=(0, 0, 0), body=(0, 0, -8), head=(0, 0, 8), hand_r=(-8, -33, 82), aim=(-0.86, -0.30, 0.10), edge=(0, 0.3, 1), hand_l=(16, 30, 90), hips=(0, 0, 0))


class Guardian(Hero):
    """A wall with feet. Everything he does begins and ends behind the shield."""

    stance = dict(hips=(-1, -1.5, -4), hips_r=(-2, 2, -20), body=(2, 3, -6), head=(0, -4, 26), hand_r=(18, -33, 78), aim=(0.72, -0.20, -0.42), edge=(0.5, 0.3, 0.8),
                  hand_l=(32, 20, 90), foot_l=(13, 4, 0, 0), foot_r=(-9, -6, 0, 0), shield=(0, -6, 18))
    gait = dict(lean=8, low=-5.5, drop=3.0, turn=8, sway=2.2, chest=8, arms=8, stride=32, lift=26)
    attack = [
        (0.0, {}),
        (0.20, dict(hips=(1, 0, -9), hips_r=(0, 6, -14), body=(0, 10, 0), head=(0, -12, 14), hand_r=(0, -42, 94), aim=(-0.1, -0.5, 0.86), edge=(0.5, 0.8, 0), hand_l=(42, 12, 92), shield=(0, -4, 4))),
        (0.42, dict(hips=(-8, 0, -7), hips_r=(0, -6, -38), body=(-4, -10, -26), head=(0, 4, 52), hand_r=(-10, -33, 130), aim=(-0.62, -0.25, 0.74), edge=(0.2, 0.9, 0.3), hand_l=(38, 18, 98), foot_r=(-18, -5, 0, 0), shield=(0, -12, 24))),
        (0.50, dict(hips=(-9, 0, -7), hips_r=(0, -7, -41), body=(-5, -12, -28), head=(0, 5, 55), hand_r=(-12, -32, 132), aim=(-0.72, -0.25, 0.64), edge=(0.2, 0.9, 0.3), hand_l=(38, 18, 99), foot_l=(18, 4, 7, -16), foot_r=(-18, -5, 0, 0), shield=(0, -14, 24))),
        (0.60, dict(hips=(14, 0, -15), hips_r=(0, 14, 22), body=(5, 20, 20), head=(0, -24, -30), hand_r=(48, -14, 90), aim=(0.94, 0.20, 0.18), edge=(-0.2, 0.55, 0.8), hand_l=(10, 38, 90), foot_l=(33, 6, 0, 0), foot_r=(-18, -5, 3, 26), shield=(0, 0, 46)), "fast"),
        (0.72, dict(hips=(15, 0, -18), hips_r=(0, 17, 30), body=(6, 24, 26), head=(0, -28, -40), hand_r=(38, 10, 80), aim=(0.66, 0.74, 0.05), edge=(-0.2, 0.3, 0.9), hand_l=(6, 40, 88), foot_l=(33, 6, 0, 0), foot_r=(-18, -5, 4, 30), shield=(0, 0, 52)), "out"),
        (0.86, dict(hips=(10, 0, -11), hips_r=(0, 11, 2), body=(3, 14, 4), head=(0, -18, 2), hand_r=(30, -22, 84), aim=(0.7, 0.1, 0.6), edge=(0.2, 0.9, 0), hand_l=(26, 30, 90), foot_l=(33, 6, 0, 0), foot_r=(-18, -5, 2, 14), shield=(0, -4, 30))),
        (1.0, {}),
    ]
    # Round the edge of the shield
    swing1 = [
        (0.0, {}),
        (0.28, dict(hips=(-3, 0, -9), hips_r=(0, 2, -30), body=(0, 0, -20), head=(0, -2, 46), hand_r=(-8, -42, 106), aim=(-0.50, -0.70, 0.50), edge=(0, 0, 1), hand_l=(40, 12, 92), shield=(0, -4, 10), foot_r=(-14, -6, 0, 0))),
        (0.50, dict(hips=(-4, 0, -10), hips_r=(0, 1, -34), body=(0, -2, -24), head=(0, 0, 52), hand_r=(-12, -42, 106), aim=(-0.66, -0.60, 0.44), edge=(0, 0, 1), hand_l=(40, 12, 92), shield=(0, -4, 10), foot_l=(18, 4, 5, -12), foot_r=(-14, -6, 0, 0))),
        (0.60, dict(hips=(11, 0, -14), hips_r=(0, 10, 12), body=(0, 12, 12), head=(0, -16, -18), hand_r=(48, -18, 96), aim=(0.88, 0.12, 0.45), edge=(0, 0, 1), hand_l=(24, 30, 92), shield=(0, -4, 36), foot_l=(28, 5, 0, 0), foot_r=(-16, -6, 2, 22)), "fast"),
        (0.74, dict(hips=(12, 0, -15), hips_r=(0, 12, 24), body=(0, 14, 22), head=(0, -18, -38), hand_r=(38, 14, 94), aim=(0.45, 0.88, 0.08), edge=(0, 0, 1), hand_l=(8, 38, 92), shield=(0, 0, 52), foot_l=(28, 5, 0, 0), foot_r=(-16, -6, 3, 28)), "out"),
        (1.0, {}),
    ]
    # Out again under the shield arm
    swing2 = [
        (0.0, {}),
        (0.24, dict(hips=(2, 0, -11), hips_r=(0, 8, 20), body=(0, 10, 24), head=(0, -12, -36), hand_r=(28, 14, 86), aim=(0.10, 0.94, -0.08), edge=(0, 0, 1), hand_l=(28, 30, 102), shield=(0, -8, 30), foot_l=(18, 5, 0, 0))),
        (0.50, dict(hips=(0, 0, -12), hips_r=(0, 8, 24), body=(0, 10, 28), head=(0, -12, -42), hand_r=(24, 16, 84), aim=(-0.10, 0.96, -0.10), edge=(0, 0, 1), hand_l=(26, 32, 104), shield=(0, -8, 32), foot_l=(18, 5, 0, 0), foot_r=(-4, -6, 5, -10))),
        (0.60, dict(hips=(11, 0, -12), hips_r=(0, 8, -14), body=(0, 8, -14), head=(0, -12, 26), hand_r=(46, -26, 100), aim=(0.94, -0.22, 0.22), edge=(0, 0, 1), hand_l=(34, 16, 94), shield=(0, -4, 12), foot_l=(-10, 5, 1, 20), foot_r=(22, -6, 0, 0)), "fast"),
        (0.74, dict(hips=(12, 0, -12), hips_r=(0, 8, -28), body=(0, 6, -26), head=(0, -10, 48), hand_r=(16, -52, 104), aim=(0.15, -0.95, 0.25), edge=(0, 0, 1), hand_l=(40, 10, 94), shield=(0, -4, 4), foot_l=(-10, 5, 2, 26), foot_r=(22, -6, 0, 0)), "out"),
        (1.0, {}),
    ]
    # The edge of the shield from above, and the sword behind it
    finisher = [
        (0.0, {}),
        (0.26, dict(hips=(-4, 0, -4), hips_r=(0, -8, 20), body=(0, -14, 18), head=(0, -4, -24), hand_l=(8, 34, 128), shield=(0, -40, 30), hand_r=(12, -42, 84), aim=(-0.20, -0.50, 0.84), edge=(0.5, 0.8, 0), foot_r=(-16, -6, 0, 0))),
        (0.50, dict(hips=(-6, 0, 0), hips_r=(0, -12, 22), body=(0, -20, 20), head=(0, 0, -26), hand_l=(4, 32, 136), shield=(0, -56, 30), hand_r=(0, -40, 92), aim=(-0.50, -0.50, 0.70), edge=(0.5, 0.8, 0), foot_l=(18, 5, 10, -18), foot_r=(-16, -6, 0, 0))),
        (0.60, dict(hips=(16, 0, -26), hips_r=(0, 26, -12), body=(0, 28, -12), head=(0, -38, 22), hand_l=(50, 8, 82), shield=(0, 34, 0), hand_r=(-14, -42, 104), aim=(-0.60, -0.50, 0.60), edge=(0.5, 0.8, 0), foot_l=(36, 6, 0, 0), foot_r=(-22, -6, 2, 36)), "fast"),
        (0.74, dict(hips=(18, 0, -29), hips_r=(0, 28, 10), body=(0, 30, 12), head=(0, -44, -16), hand_l=(28, 30, 76), shield=(0, 20, 34), hand_r=(48, -12, 86), aim=(0.62, 0.10, 0.78), edge=(0, 1, 0.3), foot_l=(36, 6, 0, 0), foot_r=(-22, -6, 3, 42)), "out"),
        (1.0, {}),
    ]
    # The house comes to you
    dashstrike = [
        (0.0, {}),
        (0.22, dict(hips=(-4, 0, -17), hips_r=(0, 14, -26), body=(0, 14, -10), head=(0, -22, 34), hand_l=(28, 12, 98), shield=(0, -12, 6), hand_r=(-8, -38, 82), aim=(0.50, -0.40, 0.20), foot_l=(14, 5, 0, 0), foot_r=(-20, -6, 1, 24))),
        (0.60, dict(hips=(22, 0, -20), hips_r=(0, 26, -18), body=(0, 14, -6), head=(0, -34, 24), hand_l=(50, 2, 104), shield=(0, -22, 2), hand_r=(-20, -38, 84), aim=(0.30, -0.60, 0.10), foot_l=(42, 6, 0, 0), foot_r=(-32, -6, 5, 46)), "fast"),
        (0.76, dict(hips=(21, 0, -18), hips_r=(0, 20, 4), body=(0, 10, 6), head=(0, -26, -6), hand_l=(44, 14, 108), shield=(0, -36, 14), hand_r=(4, -42, 90), aim=(0.70, -0.40, 0.30), foot_l=(42, 6, 0, 0), foot_r=(-26, -6, 3, 36)), "out"),
        (1.0, {}),
    ]
    # Too heavy to roll: he drops behind the shield and lets it slide off
    dodge = [
        (0.0, {}),
        (0.24, dict(hips=(4, 0, -30), hips_r=(0, 22, -30), body=(0, 26, -16), head=(0, -10, 36), hand_l=(34, 4, 112), shield=(0, -34, 2), hand_r=(4, -32, 78), aim=(0.10, -0.80, 0.0), foot_l=(20, 5, 0, 0), foot_r=(-26, -6, 2, 44)), "out"),
        (0.60, dict(hips=(12, 0, -32), hips_r=(0, 28, -34), body=(0, 28, -18), head=(0, -14, 40), hand_l=(36, 2, 112), shield=(0, -38, 0), hand_r=(0, -34, 76), aim=(0.0, -0.85, 0.0), foot_l=(-16, 5, 2, 44), foot_r=(26, -6, 0, 0))),
        (0.82, dict(hips=(3, 0, -14), hips_r=(0, 12, -24), body=(0, 12, -10), head=(0, -12, 30), hand_l=(36, 16, 96), shield=(0, -14, 12), hand_r=(14, -36, 80), foot_l=(0, 5, 0, 10), foot_r=(10, -6, 0, 0))),
        (1.0, {}),
    ]
    held = dict(hips=(3, 0, -18), hips_r=(0, 12, -22), body=(0, 14, -6), head=(0, -16, 24), hand_l=(38, 4, 106), shield=(0, -14, 2), hand_r=(2, -38, 100), aim=(0.84, 0.10, 0.34), edge=(0, 0.3, 1), foot_l=(24, 5, 0, 0), foot_r=(-20, -7, 1, 16))
    # Behind the shield until the last moment, then the blade goes through above it
    heavy = [
        (0.0, {}),
        (0.28, dict(hips=(-6, 0, -18), hips_r=(0, 8, -34), body=(0, 10, -24), head=(0, -12, 52), hand_l=(38, 4, 102), shield=(0, -10, 4), hand_r=(-16, -32, 108), aim=(0.94, 0.10, 0.10), edge=(0, 0.3, 1), foot_l=(18, 5, 0, 0), foot_r=(-20, -6, 0, 10))),
        (0.50, dict(hips=(-9, 0, -20), hips_r=(0, 7, -40), body=(0, 8, -28), head=(0, -10, 60), hand_l=(40, 2, 102), shield=(0, -10, 2), hand_r=(-20, -30, 110), aim=(0.96, 0.14, 0.06), edge=(0, 0.3, 1), foot_l=(24, 5, 4, -12), foot_r=(-22, -6, 0, 10))),
        (0.60, dict(hips=(20, 0, -20), hips_r=(0, 22, 24), body=(0, 18, 24), head=(0, -34, -38), hand_l=(0, 36, 96), shield=(0, 0, 56), hand_r=(56, -10, 112), aim=(0.78, 0.05, 0.62), edge=(0, 0.3, 1), foot_l=(42, 6, 0, 0), foot_r=(-26, -6, 3, 38)), "fast"),
        (0.76, dict(hips=(21, 0, -21), hips_r=(0, 24, 27), body=(0, 20, 26), head=(0, -38, -42), hand_l=(-4, 36, 94), shield=(0, 0, 60), hand_r=(56, -8, 108), aim=(0.74, 0.07, 0.67), edge=(0, 0.3, 1), foot_l=(42, 6, 0, 0), foot_r=(-26, -6, 4, 42)), "out"),
        (1.0, {}),
    ]
    # Shield up. The game holds attacks off with it.
    cast = [
        (0.0, {}),
        (0.18, dict(hips=(-5, 0, -9), hips_r=(0, 0, -26), body=(0, 4, -12), head=(0, -4, 36), hand_l=(26, 20, 98), shield=(0, -16, 22))),
        (0.42, dict(hips=(7, 0, -16), hips_r=(0, 10, -8), body=(0, 14, -2), head=(0, -14, 8), hand_r=(-4, -42, 86), aim=(0.5, -0.5, 0.7), hand_l=(44, 2, 102), foot_l=(24, 5, 0, 0), foot_r=(-20, -6, 1, 16), shield=(0, -14, 4)), "fast"),
        (0.66, dict(hips=(7, 0, -17), hips_r=(0, 10, -8), body=(0, 15, -2), head=(0, -14, 8), hand_r=(-4, -42, 84), aim=(0.5, -0.5, 0.7), hand_l=(44, 2, 101), foot_l=(24, 5, 0, 0), foot_r=(-20, -6, 1, 16), shield=(0, -14, 4))),
        (1.0, {}),
    ]
    roll = thrown((28, -26, 90), (34, 20, 92), shield=(0, -8, 8), tuck=44, high=3, side=6)
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-6, 0, -7), hips_r=(0, -4, -18), body=(4, -6, -6), head=(-6, -14, 28), hand_r=(8, -42, 88), hand_l=(32, 18, 98), foot_r=(-16, -6, 0, 0), shield=(6, -16, 18)), "out"),
        (1.0, {}),
    ]
    death = FORWARDS

    def idle(self, stance, t):
        """Hardly moves. Plates settle when he breathes, and the helm turns slowly to both sides, like a tower."""
        b, look = swing(t), swing(t, 1, 0.0) * abs(swing(t, 1, 0.0))
        return plus(stance, hips=(0, 0, -0.3 * (1 - math.cos(math.tau * t))), body=(0, 1.6 * b, 0.6 * b), head=(0, -1.0 * b, 15 * look), hand_r=(0, 0, 0.9 * b), hand_l=(0, 0, 0.9 * b), shield=(0, 0.8 * b, 0))

    def walk(self, stance, t):
        """A charge: short heavy steps, the shield in front does not move, the sword beside it."""
        c = math.cos(math.tau * t)
        return plus(self.run(stance, t, hips_r=(0, 0, -10), body=(0, 2, 0), head=(0, -2, 10), hand_r=(6, -36, 84), aim=(0.72, -0.30, 0.30), hand_l=(34, 10, 98), shield=(0, -6, 8)), hand_l=(8 * c, 0, 3 * c))


class Assassin(Hero):
    """Low, on the balls of the feet, one blade forward and one hidden along the arm. Never quite still."""

    stance = dict(hips=(-2, -2.0, -13), hips_r=(-3, 12, -24), body=(3, 17, -10), head=(0, -22, 32), hand_r=(14, -24, 84), aim=(0.72, -0.10, -0.46), edge=(0, -0.3, 1),
                  hand_l=(35, 14, 96), foot_l=(18, 2, 0, 0), foot_r=(-17, -6, 0, 12), shield=(0, -12, -42))
    gait = dict(lean=22, low=-10.0, drop=2.2, turn=9, sway=0.8, chest=12, arms=7, stride=40, lift=24)
    # Both blades out to the sides, then across each other through whoever stands there.
    attack = [
        (0.0, {}),
        (0.22, dict(hips=(-6, 0, -21), hips_r=(0, 12, -20), body=(0, 12, -10), head=(0, -22, 28), hand_r=(8, -44, 102), aim=(0.25, -0.9, 0.3), edge=(0, 0, 1), hand_l=(18, 42, 106), shield=(0, -10, 60))),
        (0.46, dict(hips=(-9, 0, -21), hips_r=(0, 6, -12), body=(0, -6, -6), head=(0, -8, 16), hand_r=(-10, -46, 114), aim=(-0.35, -0.9, 0.3), edge=(0, 0, 1), hand_l=(-8, 46, 114), foot_l=(20, 4, 5, -12), foot_r=(-20, -5, 0, 8), shield=(0, -12, 108))),
        (0.60, dict(hips=(22, 0, -23), hips_r=(0, 26, 12), body=(0, 24, 8), head=(0, -38, -14), hand_r=(43, 4, 98), aim=(0.82, 0.56, 0.10), edge=(0, 0, 1), hand_l=(41, -4, 110), foot_l=(42, 5, 0, 0), foot_r=(-20, -5, 4, 36), shield=(0, -10, -36)), "fast"),
        (0.72, dict(hips=(24, 0, -25), hips_r=(0, 28, 16), body=(0, 26, 10), head=(0, -42, -18), hand_r=(30, 15, 96), aim=(0.30, 0.95, 0.05), edge=(0, 0, 1), hand_l=(30, -17, 110), foot_l=(42, 5, 0, 0), foot_r=(-20, -5, 5, 40), shield=(0, -6, -74)), "out"),
        (0.86, dict(hips=(14, 0, -21), hips_r=(0, 22, 0), body=(0, 22, 2), head=(0, -34, 4), hand_r=(30, -8, 94), aim=(0.72, 0.66, 0.15), edge=(0, -0.1, 1), hand_l=(34, 8, 104), foot_l=(42, 5, 0, 0), foot_r=(-20, -5, 2, 24), shield=(0, -12, -52))),
        (1.0, {}),
    ]
    # Right hand across, from low outside
    swing1 = [
        (0.0, {}),
        (0.26, dict(hips=(-6, -2, -21), hips_r=(0, 12, -38), body=(0, 12, -24), head=(0, -20, 58), hand_r=(-12, -38, 88), aim=(-0.20, -0.95, 0.10), edge=(0, 0, 1), hand_l=(32, 8, 104), shield=(0, -20, -60), foot_r=(-20, -6, 0, 10))),
        (0.50, dict(hips=(-7, -2, -22), hips_r=(0, 12, -42), body=(0, 12, -26), head=(0, -20, 64), hand_r=(-16, -38, 88), aim=(-0.35, -0.92, 0.10), edge=(0, 0, 1), hand_l=(32, 6, 104), shield=(0, -20, -60), foot_l=(24, 3, 4, -10), foot_r=(-20, -6, 0, 10))),
        (0.60, dict(hips=(18, 2, -24), hips_r=(0, 22, 18), body=(0, 20, 18), head=(0, -34, -30), hand_r=(46, 0, 100), aim=(0.68, 0.40, 0.62), edge=(0, 0, 1), hand_l=(-8, 32, 92), shield=(0, 30, 50), foot_l=(38, 4, 0, 0), foot_r=(-22, -6, 4, 36)), "fast"),
        (0.74, dict(hips=(19, 3, -24), hips_r=(0, 22, 32), body=(0, 20, 32), head=(0, -34, -54), hand_r=(30, 24, 110), aim=(0.15, 0.95, 0.30), edge=(0, 0, 1), hand_l=(-16, 32, 92), shield=(0, 30, 70), foot_l=(38, 4, 0, 0), foot_r=(-22, -6, 5, 40)), "out"),
        (1.0, {}),
    ]
    # Left hand, the other way, with a step through
    swing2 = [
        (0.0, {}),
        (0.24, dict(hips=(0, 2, -21), hips_r=(0, 14, 32), body=(0, 14, 26), head=(0, -22, -50), hand_l=(-14, 38, 92), shield=(0, 0, 100), hand_r=(30, 6, 104), aim=(0.30, 0.90, 0.30), edge=(0, 0, 1), foot_l=(20, 4, 0, 0), foot_r=(-10, -6, 0, 10))),
        (0.50, dict(hips=(-1, 2, -22), hips_r=(0, 14, 36), body=(0, 14, 30), head=(0, -22, -58), hand_l=(-18, 38, 92), shield=(0, 0, 112), hand_r=(28, 8, 104), aim=(0.20, 0.94, 0.30), edge=(0, 0, 1), foot_l=(20, 4, 0, 0), foot_r=(-2, -6, 5, -6))),
        (0.60, dict(hips=(18, -2, -24), hips_r=(0, 22, -18), body=(0, 20, -18), head=(0, -34, 30), hand_l=(46, 0, 104), shield=(0, -40, -20), hand_r=(-8, -32, 90), aim=(-0.20, -0.90, -0.20), edge=(0, 0, 1), foot_l=(-18, 4, 3, 34), foot_r=(34, -5, 0, 0)), "fast"),
        (0.74, dict(hips=(19, -3, -24), hips_r=(0, 22, -32), body=(0, 20, -32), head=(0, -34, 54), hand_l=(30, -24, 112), shield=(0, -14, -84), hand_r=(-16, -32, 90), aim=(-0.40, -0.85, -0.20), edge=(0, 0, 1), foot_l=(-18, 4, 4, 40), foot_r=(34, -5, 0, 0)), "out"),
        (1.0, {}),
    ]
    # Up, both blades overhead, and down between the shoulders
    finisher = [
        (0.0, {}),
        (0.24, dict(hips=(-6, 0, -32), hips_r=(0, 20, 0), body=(0, 22, 0), head=(0, -30, 6), hand_r=(-10, -32, 78), aim=(-0.60, -0.50, -0.30), hand_l=(-10, 32, 80), shield=(0, 20, 130), foot_l=(14, 5, 0, 0), foot_r=(-20, -6, 1, 26))),
        (0.48, dict(hips=(8, 0, 22), hips_r=(0, -14, 0), body=(0, -26, 0), head=(0, 10, 0), hand_r=(6, -16, 138), aim=(-0.30, 0.0, 0.95), edge=(0, 1, 0), hand_l=(6, 16, 140), shield=(0, -105, 0), foot_l=(4, 4, 22, 40), foot_r=(-16, -5, 24, 60)), "out"),
        (0.60, dict(hips=(20, 0, -32), hips_r=(0, 30, 0), body=(0, 24, 0), head=(0, -42, 0), hand_r=(46, -10, 114), aim=(0.98, 0.05, 0.0), edge=(0, 1, 0), hand_l=(46, 10, 116), shield=(0, 6, 0), foot_l=(40, 6, 0, 0), foot_r=(-22, -6, 2, 48)), "fast"),
        (0.76, dict(hips=(20, 0, -35), hips_r=(0, 32, 0), body=(0, 26, 0), head=(0, -46, 0), hand_r=(42, -16, 110), aim=(0.97, -0.15, 0.05), edge=(0, 1, 0), hand_l=(42, 16, 112), shield=(0, 4, 8), foot_l=(40, 6, 0, 0), foot_r=(-22, -6, 3, 52)), "out"),
        (1.0, {}),
    ]
    # Through him: a thread pulled tight, and both blades are open at the end of it
    dashstrike = [
        (0.0, {}),
        (0.22, dict(hips=(-10, 0, -28), hips_r=(0, 30, -16), body=(0, 24, -8), head=(0, -44, 22), hand_r=(-16, -26, 96), aim=(0.90, 0.10, 0.10), hand_l=(-14, 26, 98), shield=(0, 0, 10), foot_l=(12, 4, 0, 0), foot_r=(-26, -6, 1, 30))),
        (0.50, dict(hips=(8, 0, -30), hips_r=(0, 42, -22), body=(0, 22, -12), head=(0, -54, 30), hand_r=(-20, -26, 98), aim=(0.72, 0.10, 0.62), hand_l=(-4, 26, 104), shield=(0, -30, 20), foot_l=(34, 4, 8, -14), foot_r=(-34, -6, 3, 48))),
        (0.60, dict(hips=(30, 0, -29), hips_r=(0, 50, 4), body=(0, 14, 2), head=(0, -58, -6), hand_r=(48, -6, 122), aim=(0.50, 0.10, 0.86), edge=(0, 0, 1), hand_l=(-22, 34, 112), shield=(0, 0, 130), foot_l=(50, 5, 0, 0), foot_r=(-44, -6, 9, 62)), "fast"),
        (0.78, dict(hips=(28, 0, -28), hips_r=(0, 40, 14), body=(0, 14, 16), head=(0, -48, -28), hand_r=(24, -42, 116), aim=(0.20, -0.95, 0.20), edge=(0, 0, 1), hand_l=(-20, 36, 112), shield=(0, 0, 130), foot_l=(50, 5, 0, 0), foot_r=(-34, -6, 4, 48)), "out"),
        (1.0, {}),
    ]
    # A low roll with the knees at the chest
    dodge = [
        (0.0, {}),
        (0.14, dict(hips=(6, 0, -32), hips_r=(0, 0, 0), body=(0, 38, 0), head=(0, 34, 0), hand_r=(28, -20, 84), aim=(-0.60, -0.60, 0.2), hand_l=(28, 20, 84), shield=(0, 0, 120), foot_l=(12, 3, 0, 0), foot_r=(-20, -5, 2, 44), limp=(0,))),
        (0.34, dict(hips=(8, 0, -22), hips_r=(0, 0, 0), body=(0, 58, 0), head=(0, 50, 0), hand_r=(30, -18, 88), aim=(-0.70, -0.50, 0.2), hand_l=(30, 18, 88), shield=(0, 0, 130), foot_l=(28, 2, 46, 0), foot_r=(24, -2, 44, 0), limp=(1,))),
        (0.54, dict(hips=(6, 0, -41), hips_r=(0, 0, 0), body=(0, 62, 0), head=(0, 46, 0), hand_r=(30, -18, 86), aim=(-0.70, -0.50, 0.2), hand_l=(30, 18, 86), shield=(0, 0, 130), foot_l=(32, 2, 46, 0), foot_r=(28, -2, 44, 0), limp=(1,))),
        (0.72, dict(hips=(0, 0, -36), hips_r=(0, 0, -12), body=(0, 30, -6), head=(0, -8, 18), hand_r=(10, -34, 88), aim=(0.20, -0.90, -0.1), hand_l=(28, 24, 88), shield=(0, 0, 40), foot_l=(22, 4, 0, 0), foot_r=(-20, -6, 2, 44), limp=(0,))),
        (1.0, {}),
    ]
    spin = (0.0, 0), (0.14, 48), (0.34, 185), (0.54, 290), (0.72, 384), (1.0, 360)
    # Both blades crossed before the mask
    held = dict(hips=(-6, 0, -22), hips_r=(0, 10, -14), body=(0, 14, -4), head=(0, -18, 14), hand_r=(34, 6, 116), aim=(0.10, 0.62, 0.76), edge=(1, 0, 0), hand_l=(38, -5, 112), shield=(0, -62, -62), foot_l=(20, 4, 0, 0), foot_r=(-22, -7, 0, 14))
    # Gathers itself like a spring, then both blades upward through the ribs
    heavy = [
        (0.0, {}),
        (0.28, dict(hips=(-8, 0, -34), hips_r=(0, 24, -30), body=(0, 26, -18), head=(0, -36, 44), hand_r=(-16, -24, 72), aim=(0.50, -0.20, -0.50), hand_l=(-6, 26, 76), shield=(0, 20, 20), foot_l=(18, 4, 0, 0), foot_r=(-24, -7, 1, 30))),
        (0.50, dict(hips=(-10, 0, -37), hips_r=(0, 26, -34), body=(0, 28, -20), head=(0, -38, 50), hand_r=(-20, -22, 70), aim=(0.60, -0.10, -0.40), hand_l=(-10, 26, 74), shield=(0, 14, 14), foot_l=(24, 4, 3, -10), foot_r=(-24, -7, 1, 32))),
        (0.60, dict(hips=(20, 0, -14), hips_r=(0, 12, 8), body=(0, 4, 8), head=(0, -22, -12), hand_r=(44, -8, 116), aim=(0.74, 0.05, 0.68), edge=(0, 1, 0), hand_l=(44, 8, 114), shield=(0, -42, 0), foot_l=(40, 5, 0, 0), foot_r=(-24, -7, 5, 48)), "fast"),
        (0.76, dict(hips=(21, 0, -9), hips_r=(0, 6, 10), body=(0, -8, 10), head=(0, -10, -16), hand_r=(24, -30, 138), aim=(0.20, -0.40, 0.90), edge=(0, 1, 0), hand_l=(24, 30, 138), shield=(0, -72, 30), foot_l=(40, 5, 0, 0), foot_r=(-22, -7, 5, 44)), "out"),
        (1.0, {}),
    ]
    # The left hand throws something down in front of him.
    cast = [
        (0.0, {}),
        (0.18, dict(hips=(-6, 0, -17), hips_r=(0, 8, 14), body=(0, 6, 16), head=(0, -14, -24), hand_l=(-4, 36, 130), shield=(0, -80, 20), hand_r=(26, -28, 92))),
        (0.46, dict(hips=(12, 0, -25), hips_r=(0, 24, -20), body=(0, 28, -22), head=(0, -36, 34), hand_l=(46, 8, 86), shield=(0, 30, -10), hand_r=(-6, -38, 98), aim=(-0.3, -0.9, 0.3), foot_l=(30, 4, 0, 0), foot_r=(-20, -5, 2, 26)), "fast"),
        (0.66, dict(hips=(13, 0, -26), hips_r=(0, 25, -24), body=(0, 30, -26), head=(0, -38, 40), hand_l=(42, 2, 80), shield=(0, 36, -20), hand_r=(-10, -38, 100), aim=(-0.4, -0.9, 0.3), foot_l=(30, 4, 0, 0), foot_r=(-20, -5, 2, 28)), "out"),
        (1.0, {}),
    ]
    roll = thrown((28, -20, 88), (28, 20, 88), shield=(0, 0, 90), tuck=58)
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-10, 0, -15), hips_r=(0, 2, 4), body=(8, -4, 12), head=(-10, -20, 4), hand_r=(20, -34, 102), hand_l=(28, 30, 112), foot_r=(-22, -5, 0, 8)), "out"),
        (1.0, {}),
    ]
    death = other_side(BACKWARDS)

    def idle(self, stance, t):
        """The weight goes from foot to foot, the knife turns in the hand, and the beak keeps looking."""
        look = bump(t, 0.10, 0.20, 0.44) - bump(t, 0.55, 0.64, 0.92)
        return plus(stance, hips=(0, 1.8 * swing(t), -1.1 * (1 - math.cos(math.tau * t))), hips_r=(1.6 * swing(t), 0, 0), body=(-1.6 * swing(t), 1.5 * swing(t), 3 * swing(t)), head=(7 * look, 0, 24 * look),
                    hand_r=(1.0 * swing(t), 0, 1.2 * swing(t, 2)), aim=(0, 0.16 * swing(t, 2), 0.10 * swing(t, 2)), hand_l=(-1.5 * swing(t), 0, 1.5 * swing(t, 2)))

    def walk(self, stance, t):
        """Falls forward and never arrives: long low steps, no bounce, both blades behind."""
        return self.run(stance, t, hips=(0, 0, 0), hips_r=(0, 2, 0), body=(0, 6, 0), head=(0, -8, 0), hand_r=(-16, -30, 90), aim=(-0.66, -0.50, -0.20), edge=(0, 0, 1), hand_l=(-16, 30, 90), shield=(0, 14, 146))


ACTORS = dict(hero_mage=Mage, hero_warrior=Warrior, hero_guardian=Guardian, hero_assassin=Assassin)
MORE = {name: dict(CLIPS) for name in ACTORS}
