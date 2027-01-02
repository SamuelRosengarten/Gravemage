"""Performances of the Ranger and the Alchemist. See hero_acting.py, whose machinery they use: importing this adds them to its lists.

A bow is long along `aim`, and its arrow flies to where `edge` points. It is in the right hand, the arrow in the left one, along +X of `shield`.
The string is let go at 0.60. A flask is held by its neck, its belly is where `aim` points.
"""

import math

import hero_acting
from acting import bump, ease, plus, swing
from hero_acting import BACKWARDS, CLIPS, SIDEWAYS, Hero, deeper, other_side, thrown


def drawn(yaw, pull=1.0, reach=52, lift=0.0, high=117, cant=8.0, chin=(8, 2)):
    """Hands, bow and arrow of somebody whose chest is turned yaw degrees to the left of where he shoots. pull: 0 on the string, 1 at the chin. lift: how far up he aims. cant: how far the bow leans out."""
    y, u, k = math.radians(yaw), math.radians(lift), math.radians(cant)
    way = (math.cos(y) * math.cos(u), -math.sin(y) * math.cos(u), math.sin(u))
    side = (-math.sin(y), -math.cos(y), 0.0)
    up = (-math.cos(y) * math.sin(u), math.sin(y) * math.sin(u), math.cos(u))
    far = lambda by: (chin[0] + way[0] * by, chin[1] + way[1] * by, high + way[2] * by)
    return dict(hand_r=far(reach), hand_l=far((reach - 17) * (1 - pull)), aim=tuple(a * math.cos(k) + b * math.sin(k) for a, b in zip(up, side)), edge=way, shield=(0, -lift, -yaw))


class Ranger(Hero):
    """Stands like a heron: all of him is still, except for what looks."""

    seconds = {**Hero.seconds, "Swing1": 0.61, "Swing2": 0.59, "Finisher": 0.85, "DashStrike": 0.67, "Attack": 0.61}
    stance = dict(hips=(-1, 1.5, -4), hips_r=(2, 5, 16), body=(-3, 8, 12), head=(1, -10, -26), hand_r=(27, -30, 86), aim=(0.16, -0.14, 0.98), edge=(0.88, -0.46, -0.10),
                  hand_l=(25, 14, 88), foot_l=(-9, 3, 0, 0), foot_r=(11, -2, 0, 0), shield=(0, 24, -46))
    gait = dict(lean=13, low=-6.0, drop=2.6, turn=7, sway=1.0, chest=8, arms=7, stride=34, lift=18)
    swing1 = [
        (0.0, {}),
        (0.20, dict(hips=(-2, 1, -6), hips_r=(0, 2, 22), body=(0, 4, 24), head=(0, -6, -44), **drawn(46, 0.0, 46, high=112), foot_l=(-14, 4, 0, 0), foot_r=(16, -2, 0, 0))),
        (0.46, dict(hips=(-4, 1, -7), hips_r=(0, -2, 28), body=(0, -3, 34), head=(4, 3, -60), **drawn(62, 1.0), foot_l=(-16, 4, 0, 0), foot_r=(18, -2, 0, 0)), "out"),
        # A breath, and then nothing of him moves but two fingers
        (0.585, dict(hips=(-5, 1, -7), hips_r=(0, -3, 29), body=(0, -4, 35), head=(5, 4, -62), **{**drawn(64, 1.0, 53), "hand_l": (5, 6, 117)}, foot_l=(-16, 4, 0, 0), foot_r=(18, -2, 0, 0))),
        (0.63, dict(hips=(1, 1, -8), hips_r=(0, 4, 24), body=(0, 4, 42), head=(3, -5, -64), **{**drawn(66, 1.0, 53, cant=20), "hand_l": (-14, 25, 121), "shield": (0, -50, 60)}, foot_l=(-16, 4, 0, 12), foot_r=(18, -2, 0, 0)), "fast"),
        (0.74, dict(hips=(3, 1, -8), hips_r=(0, 6, 22), body=(0, 7, 40), head=(2, -9, -60), **{**drawn(62, 1.0, 50, high=108, cant=34), "hand_l": (-18, 28, 114), "shield": (0, -70, 70)}, foot_l=(-16, 4, 1, 18), foot_r=(18, -2, 0, 0)), "out"),
        (1.0, {}),
    ]
    attack = swing1
    # Down on a knee, the bow lies nearly flat
    swing2 = [
        (0.0, {}),
        (0.20, dict(hips=(0, 1, -18), hips_r=(0, 8, 22), body=(0, 10, 22), head=(0, -16, -42), **drawn(44, 0.0, 44, high=106, cant=45), foot_l=(-22, 4, 0, 40), foot_r=(20, -3, 0, 0)), "out"),
        (0.46, dict(hips=(-2, 1, -27), hips_r=(0, 4, 28), body=(0, 5, 32), head=(8, -6, -58), **drawn(60, 1.0, high=114, cant=52), foot_l=(-26, 4, 0, 62), foot_r=(24, -3, 0, 0)), "out"),
        (0.585, dict(hips=(-3, 1, -28), hips_r=(0, 3, 29), body=(0, 4, 33), head=(9, -5, -60), **{**drawn(62, 1.0, 53, high=114, cant=52), "hand_l": (5, 6, 114)}, foot_l=(-26, 4, 0, 62), foot_r=(24, -3, 0, 0))),
        (0.63, dict(hips=(3, 1, -26), hips_r=(0, 10, 22), body=(0, 10, 40), head=(6, -16, -60), **{**drawn(62, 1.0, 53, high=112, cant=66), "hand_l": (-12, 27, 112), "shield": (0, -30, 70)}, foot_l=(-26, 4, 0, 62), foot_r=(24, -3, 0, 0)), "fast"),
        (0.76, dict(hips=(4, 1, -23), hips_r=(0, 11, 20), body=(0, 12, 36), head=(4, -19, -54), **{**drawn(56, 1.0, 50, high=104, cant=72), "hand_l": (-14, 30, 104), "shield": (0, -40, 70)}, foot_l=(-24, 4, 0, 52), foot_r=(24, -3, 0, 0)), "out"),
        (1.0, {}),
    ]
    # Up to the moon, all the way down, and it throws him back a step
    finisher = [
        (0.0, {}),
        (0.16, dict(hips=(0, 1, -10), hips_r=(0, 8, 8), body=(0, 12, 2), head=(0, -14, -12), hand_r=(28, -26, 92), aim=(0.3, -0.2, 0.93), edge=(0.9, -0.3, -0.2), hand_l=(-10, 17, 136), shield=(0, 70, 0)), "out"),
        (0.32, dict(hips=(-5, 1, 1), hips_r=(0, -8, 30), body=(0, -12, 36), head=(0, 0, -62), **drawn(66, 0.15, 50, lift=48, high=120, cant=4), foot_l=(-16, 5, 0, 0), foot_r=(16, -2, 13, 12))),
        (0.50, dict(hips=(-8, 1, -13), hips_r=(0, -6, 32), body=(0, -7, 42), head=(6, 5, -72), **drawn(74, 1.0, 53, high=118, cant=4), foot_l=(-22, 5, 0, 0), foot_r=(28, -3, 0, 0)), "fast"),
        (0.585, dict(hips=(-10, 1, -15), hips_r=(0, -8, 33), body=(0, -9, 43), head=(7, 7, -74), **{**drawn(76, 1.0, 54, high=118, cant=4), "hand_l": (3, 9, 118)}, foot_l=(-22, 5, 0, 0), foot_r=(28, -3, 0, 0))),
        (0.63, dict(hips=(-15, 1, -7), hips_r=(0, -15, 20), body=(0, -14, 50), head=(2, 8, -68), **{**drawn(72, 1.0, 52, lift=16, high=120, cant=14), "hand_l": (-22, 30, 128), "shield": (0, -60, 90)}, foot_l=(-26, 5, 0, 0), foot_r=(22, -3, 7, -16)), "fast"),
        (0.76, dict(hips=(-16, 1, -13), hips_r=(0, -4, 18), body=(0, -2, 44), head=(0, -2, -60), **{**drawn(62, 1.0, 50, lift=6, high=110, cant=40), "hand_l": (-22, 32, 112), "shield": (0, -40, 90)}, foot_l=(-34, 5, 0, 0), foot_r=(14, -3, 0, 0)), "out"),
        (1.0, {}),
    ]
    # Backwards into the air, and three arrows at whoever stays behind
    dashstrike = [
        (0.0, {}),
        (0.18, dict(hips=(3, 0, -22), hips_r=(0, 16, 18), body=(0, 20, 20), head=(0, -24, -36), **drawn(38, 0.0, 42, high=104, cant=70), foot_l=(-12, 4, 0, 0), foot_r=(16, -3, 0, 0)), "out"),
        (0.44, dict(hips=(-10, 0, 15), hips_r=(0, -20, 26), body=(0, -4, 30), head=(0, 18, -54), **drawn(56, 1.0, 52, lift=-20, high=114, cant=78), foot_l=(18, 4, 22, -14), foot_r=(36, -3, 30, -20), limp=(0.35,)), "out"),
        (0.585, dict(hips=(-13, 0, 18), hips_r=(0, -24, 27), body=(0, -3, 31), head=(0, 22, -56), **{**drawn(58, 1.0, 53, lift=-22, high=114, cant=80), "hand_l": (5, 6, 117)}, foot_l=(20, 4, 24, -14), foot_r=(40, -3, 30, -22), limp=(0.35,))),
        (0.64, dict(hips=(-16, 0, 15), hips_r=(0, -20, 20), body=(0, -4, 40), head=(0, 16, -56), **{**drawn(60, 1.0, 51, lift=-10, high=114, cant=88), "hand_l": (-16, 30, 122), "shield": (0, -30, 90)}, foot_l=(8, 4, 18, 0), foot_r=(30, -3, 24, -12), limp=(0.3,)), "fast"),
        (0.80, dict(hips=(-9, 0, -22), hips_r=(0, 14, 16), body=(0, 20, 20), head=(0, -24, -34), hand_r=(28, -36, 92), aim=(0.1, -0.75, 0.6), edge=(0.9, -0.1, 0.1), hand_l=(-6, 36, 92), shield=(0, 0, 50), foot_l=(-26, 5, 0, 0), foot_r=(14, -3, 0, 0)), "fast"),
        (1.0, {}),
    ]
    # A long slide on one shin, flat as grass
    dodge = [
        (0.0, {}),
        (0.18, dict(hips=(4, 0, -24), hips_r=(0, 10, 16), body=(0, 26, 10), head=(0, -24, -22), hand_r=(8, -40, 96), aim=(-0.7, -0.5, 0.5), edge=(0.5, -0.8, 0.0), hand_l=(28, 20, 80), foot_l=(-26, 4, 2, 46), foot_r=(22, -3, 0, 0)), "out"),
        (0.44, dict(hips=(6, 0, -45), hips_r=(0, -20, 22), body=(0, 8, 14), head=(0, 4, -32), hand_r=(-14, -44, 112), aim=(-0.80, -0.50, 0.32), edge=(0.3, -0.5, 0.8), hand_l=(-10, 44, 92), foot_l=(-14, 8, 4, 78), foot_r=(50, -4, 2, -18))),
        (0.64, dict(hips=(8, 0, -41), hips_r=(0, -2, 20), body=(0, 22, 12), head=(0, -14, -28), hand_r=(0, -42, 104), aim=(-0.6, -0.6, 0.5), edge=(0.5, -0.8, 0.0), hand_l=(10, 42, 84), foot_l=(-20, 7, 2, 76), foot_r=(40, -4, 0, -6))),
        (0.82, dict(hips=(6, 0, -18), hips_r=(0, 18, 16), body=(0, 16, 12), head=(0, -24, -26), hand_r=(24, -34, 90), aim=(0.0, -0.4, 0.9), edge=(0.9, -0.3, 0.0), hand_l=(20, 26, 86), foot_l=(-18, 4, 1, 24), foot_r=(18, -3, 0, 0))),
        (1.0, {}),
    ]
    held = dict(hips=(-4, 1, -7), hips_r=(0, -2, 28), body=(0, -3, 34), head=(4, 3, -60), **drawn(62, 1.0), foot_l=(-16, 4, 0, 0), foot_r=(18, -2, 0, 0))
    # Into the clouds. It comes down by itself.
    heavy = [
        (0.0, {}),
        (0.22, dict(hips=(0, 1, -14), hips_r=(0, 10, 20), body=(0, 14, 18), head=(0, -18, -36), **drawn(38, 0.0, 44, lift=-30, high=108), foot_l=(-16, 4, 0, 0), foot_r=(16, -2, 0, 0))),
        (0.50, dict(hips=(-6, 1, -8), hips_r=(0, -14, 30), body=(0, -16, 36), head=(0, -14, -58), **drawn(66, 1.0, 53, lift=46, high=116), foot_l=(-20, 5, 0, 0), foot_r=(20, -2, 0, 0)), "out"),
        (0.585, dict(hips=(-7, 1, -9), hips_r=(0, -15, 31), body=(0, -18, 37), head=(0, -15, -60), **{**drawn(68, 1.0, 54, lift=47, high=116), "hand_l": (4, 8, 114)}, foot_l=(-20, 5, 0, 0), foot_r=(20, -2, 0, 0))),
        (0.625, dict(hips=(-3, 1, -3), hips_r=(0, -10, 26), body=(0, -12, 44), head=(0, -18, -64), **{**drawn(68, 1.0, 54, lift=52, high=116, cant=20), "hand_l": (-18, 28, 104), "shield": (0, 30, 80)}, foot_l=(-20, 5, 0, 8), foot_r=(20, -2, 0, 0)), "fast"),
        # He watches it go
        (0.80, dict(hips=(-2, 1, -5), hips_r=(0, -6, 22), body=(0, -6, 34), head=(0, -24, -52), **{**drawn(58, 1.0, 50, lift=24, high=108, cant=30), "hand_l": (4, 32, 90), "shield": (0, 40, 30)}, foot_l=(-20, 5, 0, 8), foot_r=(20, -2, 0, 0)), "out"),
        (1.0, {}),
    ]
    # Two fingers to his lips, and then he shows the hawk whom he means
    cast = [
        (0.0, {}),
        (0.24, dict(hips=(-3, 1, -5), hips_r=(0, -4, 8), body=(0, -6, 2), head=(0, 4, -10), hand_r=(22, -36, 80), aim=(0.3, -0.4, 0.86), hand_l=(17, 3, 119), shield=(0, -80, 0)), "out"),
        (0.44, dict(hips=(-4, 1, -7), hips_r=(0, -8, 4), body=(0, -10, -8), head=(0, 4, 4), hand_r=(20, -38, 82), aim=(0.3, -0.5, 0.8), hand_l=(14, 8, 120), shield=(0, -80, 0))),
        (0.60, dict(hips=(7, 1, -10), hips_r=(0, 10, -24), body=(0, 10, -24), head=(0, -18, 44), hand_r=(-6, -40, 86), aim=(-0.4, -0.5, 0.75), edge=(0.7, -0.7, 0), hand_l=(46, 30, 122), shield=(0, -78, 20), foot_l=(18, 4, 0, 0), foot_r=(-14, -3, 1, 20)), "fast"),
        (0.76, dict(hips=(8, 1, -10), hips_r=(0, 11, -26), body=(0, 11, -26), head=(0, -20, 48), hand_r=(-8, -40, 86), aim=(-0.4, -0.5, 0.75), edge=(0.7, -0.7, 0), hand_l=(44, 32, 126), shield=(0, -84, 20), foot_l=(18, 4, 0, 0), foot_r=(-14, -3, 1, 22)), "out"),
        (1.0, {}),
    ]
    roll = thrown((26, -24, 92), (27, 18, 90))
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-9, 0, -6), hips_r=(0, -10, 20), body=(-6, -16, 4), head=(10, -14, -8), hand_r=(18, -38, 102), aim=(-0.2, -0.5, 0.85), hand_l=(18, 34, 110), foot_l=(-18, 4, 0, 0)), "out"),
        (1.0, {}),
    ]
    death = SIDEWAYS

    def idle(self, stance, t):
        """Nothing. And then the head goes round, at once and much too far, like that of an owl."""
        b = swing(t)
        quick = lambda a, c: ease(min(1.0, max(0.0, (t - a) / 0.045))) - ease(min(1.0, max(0.0, (t - c) / 0.045)))
        left, right = quick(0.22, 0.44), quick(0.58, 0.84)
        return plus(stance, hips=(0, 0.5 * b, -0.5 * (1 - math.cos(math.tau * t))), body=(0, 1.6 * b, 1.2 * b), head=(14 * right - 9 * left, -1.6 * b, 58 * left - 36 * right), hand_r=(0, 0, 0.8 * b), hand_l=(0.4 * b, 0, 0.9 * b))

    def walk(self, stance, t):
        """Through a wood at night, without a sound. The bow goes ahead and parts the twigs."""
        return self.run(stance, t, hips=(0, 0, 0), hips_r=(0, 0, 0), body=(0, 8, 4), head=(0, -8, -4), hand_r=(18, -38, 84), aim=(0.62, -0.20, 0.64), edge=(0.72, -0.20, -0.66), hand_l=(6, 28, 84), shield=(0, 30, -10))


class Alchemist(Hero):
    """Has slept badly since he found out what sleep is made of. Everything on him slops, and he is always a little behind it."""

    seconds = {**Hero.seconds, "Swing1": 0.67, "Swing2": 0.67, "Finisher": 0.85, "DashStrike": 0.57, "Attack": 0.67, "Walk": 0.52}
    stance = dict(hips=(-2, 1, -3), hips_r=(2, 6, 8), body=(-2, 14, 4), head=(3, -20, -12), hand_r=(19, -37, 70), aim=(0.34, -0.22, -0.91), edge=(0.9, 0, 0.3),
                  hand_l=(27, 20, 88), foot_l=(-3, 4, 0, 0), foot_r=(8, -4, 0, 0))
    gait = dict(lean=6, low=-4.0, drop=3.0, turn=13, sway=4.2, chest=17, arms=12, stride=27, lift=18)
    # Over the shoulder
    swing1 = [
        (0.0, {}),
        (0.24, dict(hips=(-6, -1, -6), hips_r=(0, -4, -24), body=(0, -2, -24), head=(0, -6, 42), hand_r=(-8, -38, 110), aim=(-0.50, -0.35, 0.78), hand_l=(38, 12, 98), foot_l=(12, 4, 0, 0), foot_r=(-16, -5, 0, 0)), "out"),
        (0.48, dict(hips=(-8, -1, -7), hips_r=(0, -9, -30), body=(0, -10, -30), head=(0, 0, 52), hand_r=(-16, -34, 116), aim=(-0.72, -0.10, 0.68), hand_l=(40, 8, 100), foot_l=(18, 4, 7, -12), foot_r=(-16, -5, 0, 0))),
        (0.60, dict(hips=(9, 1, -9), hips_r=(0, 12, 16), body=(0, 16, 18), head=(0, -24, -28), hand_r=(42, -14, 108), aim=(0.94, 0.05, 0.34), hand_l=(-8, 36, 82), foot_l=(24, 5, 0, 0), foot_r=(-16, -5, 2, 24)), "fast"),
        (0.74, dict(hips=(12, 2, -11), hips_r=(0, 18, 28), body=(0, 24, 30), head=(0, -34, -50), hand_r=(30, 4, 70), aim=(0.50, 0.45, -0.74), hand_l=(-16, 36, 86), foot_l=(24, 5, 0, 0), foot_r=(-16, -5, 4, 34)), "out"),
        (1.0, {}),
    ]
    attack = swing1
    # From the other hip, as one throws out dishwater
    swing2 = [
        (0.0, {}),
        (0.24, dict(hips=(-1, 2, -10), hips_r=(0, 10, 28), body=(0, 20, 30), head=(0, -24, -48), hand_r=(16, 16, 66), aim=(-0.10, 0.70, -0.70), hand_l=(-4, 36, 84), foot_l=(-14, 4, 0, 0), foot_r=(14, -5, 0, 0)), "out"),
        (0.48, dict(hips=(-3, 3, -12), hips_r=(0, 10, 34), body=(0, 22, 36), head=(0, -24, -58), hand_r=(10, 20, 66), aim=(-0.45, 0.72, -0.52), hand_l=(-8, 36, 86), foot_l=(-14, 4, 0, 0), foot_r=(16, -5, 6, -10))),
        (0.60, dict(hips=(9, -2, -7), hips_r=(0, 6, -14), body=(0, 6, -16), head=(0, -14, 28), hand_r=(44, -20, 98), aim=(0.90, -0.25, 0.36), hand_l=(6, 42, 92), foot_l=(-14, 5, 2, 24), foot_r=(24, -5, 0, 0)), "fast"),
        (0.74, dict(hips=(10, -4, -5), hips_r=(0, 0, -30), body=(0, -6, -32), head=(0, -4, 54), hand_r=(18, -46, 116), aim=(0.10, -0.72, 0.68), hand_l=(14, 40, 96), foot_l=(-14, 5, 4, 34), foot_r=(24, -5, 0, 0)), "out"),
        (1.0, {}),
    ]
    # With both hands, and with a hop, because it is heavy
    finisher = [
        (0.0, {}),
        (0.20, dict(hips=(1, 0, -19), hips_r=(0, 16, -12), body=(0, 26, -10), head=(0, -30, 20), hand_r=(20, -18, 60), aim=(0.20, 0.30, -0.93), grip=(1,), hold=(13,), foot_l=(8, 5, 0, 0), foot_r=(-10, -5, 0, 0)), "out"),
        (0.46, dict(hips=(-5, 0, 7), hips_r=(0, -14, -4), body=(0, -22, -2), head=(0, -6, 6), hand_r=(4, -13, 134), aim=(-0.72, 0.20, 0.66), grip=(1,), hold=(13,), foot_l=(14, 5, 10, 16), foot_r=(-14, -5, 7, 34)), "out"),
        (0.52, dict(hips=(-5, 0, 9), hips_r=(0, -16, -4), body=(0, -25, -2), head=(0, -6, 6), hand_r=(1, -12, 135), aim=(-0.82, 0.20, 0.54), grip=(1,), hold=(13,), foot_l=(18, 5, 12, 6), foot_r=(-14, -5, 8, 36))),
        (0.60, dict(hips=(14, 0, -16), hips_r=(0, 20, 4), body=(0, 24, 2), head=(0, -34, -4), hand_r=(45, -9, 106), aim=(0.92, 0.12, 0.38), grip=(0.9,), hold=(13,), foot_l=(32, 6, 0, 0), foot_r=(-20, -5, 2, 36)), "fast"),
        (0.74, dict(hips=(17, 0, -24), hips_r=(0, 30, 10), body=(0, 34, 8), head=(0, -52, -12), hand_r=(38, -14, 72), aim=(0.50, 0.10, -0.86), hand_l=(38, 22, 74), foot_l=(32, 6, 0, 0), foot_r=(-22, -5, 4, 46)), "out"),
        (0.86, dict(hips=(10, 0, -14), hips_r=(0, 18, 8), body=(0, 22, 6), head=(0, -34, -12), hand_r=(28, -28, 70), aim=(0.4, -0.1, -0.9), hand_l=(28, 30, 86), foot_l=(32, 6, 0, 0), foot_r=(-14, -5, 2, 24))),
        (1.0, {}),
    ]
    # He slips. He says that he meant to.
    dashstrike = [
        (0.0, {}),
        (0.24, dict(hips=(-2, 0, -14), hips_r=(0, 8, -34), body=(0, 16, -32), head=(0, -20, 58), hand_r=(-16, -38, 78), aim=(-0.70, -0.60, -0.30), hand_l=(32, 8, 84), foot_l=(16, 5, 0, 0), foot_r=(-20, -5, 0, 10)), "out"),
        (0.48, dict(hips=(2, 0, -16), hips_r=(0, 6, -42), body=(0, 14, -38), head=(0, -18, 70), hand_r=(-22, -36, 84), aim=(-0.82, -0.52, -0.10), hand_l=(32, 4, 86), foot_l=(28, 5, 7, -24), foot_r=(-22, -5, 0, 20))),
        (0.60, dict(hips=(14, 2, -18), hips_r=(0, 8, 20), body=(0, 10, 24), head=(0, -20, -36), hand_r=(44, -10, 78), aim=(0.88, 0.20, -0.34), hand_l=(-18, 44, 104), foot_l=(36, 7, 0, 0), foot_r=(-24, -6, 3, 38)), "fast"),
        (0.76, dict(hips=(14, 4, -20), hips_r=(0, 2, 44), body=(0, 2, 44), head=(0, -8, -76), hand_r=(28, 22, 86), aim=(0.10, 0.95, -0.10), hand_l=(-26, 36, 112), foot_l=(36, 7, 0, 0), foot_r=(-20, -6, 4, 40)), "out"),
        (1.0, {}),
    ]
    # Head over heels, and the kettle with him
    dodge = [
        (0.0, {}),
        (0.16, dict(hips=(6, 0, -22), hips_r=(0, 0, 4), body=(0, 36, 0), head=(0, 28, 0), hand_r=(28, -24, 74), aim=(0.2, -0.95, 0.1), hand_l=(30, 20, 70), foot_l=(12, 4, 0, 0), foot_r=(-18, -5, 2, 40), limp=(0,))),
        (0.34, dict(hips=(8, 0, -8), hips_r=(0, 0, 4), body=(0, 48, 0), head=(0, 40, 0), hand_r=(30, -24, 82), aim=(0.0, -1.0, 0.1), hand_l=(32, 20, 80), foot_l=(24, 2, 36, 0), foot_r=(20, -2, 34, 0), limp=(1,))),
        (0.54, dict(hips=(6, 0, -26), hips_r=(0, 0, 4), body=(0, 52, 0), head=(0, 40, 0), hand_r=(32, -24, 80), aim=(0.1, -1.0, 0.1), hand_l=(32, 20, 78), foot_l=(28, 2, 36, 0), foot_r=(24, -2, 34, 0), limp=(1,))),
        (0.74, dict(hips=(0, 0, -28), hips_r=(0, 0, 6), body=(0, 32, 0), head=(0, -6, -6), hand_r=(24, -32, 74), aim=(0.1, -0.7, -0.6), hand_l=(28, 28, 74), foot_l=(18, 5, 0, 0), foot_r=(-16, -6, 2, 44), limp=(0,))),
        (1.0, {}),
    ]
    spin = (0.0, 0), (0.16, 42), (0.34, 165), (0.54, 275), (0.74, 378), (1.0, 360)
    held = dict(hips=(-5, 0, -9), hips_r=(0, -2, -14), body=(0, 6, -12), head=(0, -14, 24), hand_r=(8, -40, 106), aim=(-0.2, -0.3, 0.93), hand_l=(36, 16, 100), foot_l=(14, 5, 0, 0), foot_r=(-14, -5, 0, 0))
    # Shaken well, twice, away from the face. Then away from everybody.
    heavy = [
        (0.0, {}),
        (0.14, dict(hips=(-2, 0, -6), body=(0, 10, 0), head=(6, -22, -8), hand_r=(28, -16, 104), aim=(0.1, 0.1, 1.0), grip=(0.8,), hold=(18,))),
        (0.22, dict(hips=(-2, 0, -11), body=(0, 16, 0), head=(8, -22, -8), hand_r=(28, -16, 82), aim=(0.2, 0.1, 1.0), grip=(0.8,), hold=(18,)), "fast"),
        (0.30, dict(hips=(-2, 0, -5), body=(0, 8, 0), head=(8, -24, -8), hand_r=(28, -16, 108), aim=(0.1, 0.1, 1.0), grip=(0.8,), hold=(18,)), "fast"),
        (0.38, dict(hips=(-2, 0, -12), body=(0, 16, 0), head=(8, -22, -8), hand_r=(28, -16, 84), aim=(0.2, 0.1, 1.0), grip=(0.8,), hold=(18,)), "fast"),
        (0.50, dict(hips=(-10, 0, -6), hips_r=(0, -14, -28), body=(0, -20, -26), head=(0, 6, 46), hand_r=(-14, -32, 122), aim=(-0.80, 0.0, 0.58), hand_l=(40, 12, 106), foot_l=(20, 5, 12, -18), foot_r=(-20, -5, 0, 0)), "out"),
        (0.60, dict(hips=(14, 1, -15), hips_r=(0, 20, 16), body=(0, 22, 18), head=(0, -36, -28), hand_r=(44, -12, 110), aim=(0.90, 0.05, 0.42), hand_l=(-14, 38, 84), foot_l=(34, 6, 0, 0), foot_r=(-20, -5, 3, 34)), "fast"),
        (0.74, dict(hips=(16, 2, -19), hips_r=(0, 26, 28), body=(0, 30, 30), head=(0, -46, -48), hand_r=(28, 6, 68), aim=(0.40, 0.50, -0.76), hand_l=(-20, 36, 90), foot_l=(34, 6, 0, 0), foot_r=(-20, -5, 5, 44)), "out"),
        (1.0, {}),
    ]
    # A small one, from the left hand. He does not look.
    cast = [
        (0.0, {}),
        (0.26, dict(hips=(-4, 2, -7), hips_r=(0, 0, 24), body=(0, 2, 24), head=(0, -8, -42), hand_l=(-8, 36, 112), hand_r=(28, -24, 74), aim=(0.3, 0.0, -0.95), foot_l=(-14, 4, 0, 0), foot_r=(14, -4, 0, 0)), "out"),
        (0.48, dict(hips=(-6, 2, -8), hips_r=(0, -5, 30), body=(0, -4, 30), head=(0, -4, -52), hand_l=(-16, 34, 118), hand_r=(28, -22, 76), aim=(0.3, 0.0, -0.95), foot_l=(-14, 4, 0, 0), foot_r=(18, -4, 5, -10))),
        (0.60, dict(hips=(9, -1, -10), hips_r=(0, 12, -16), body=(0, 16, -18), head=(0, -20, 30), hand_l=(46, 12, 106), hand_r=(-4, -40, 74), aim=(-0.3, -0.5, -0.8), foot_l=(-14, 4, 2, 24), foot_r=(24, -4, 0, 0)), "fast"),
        (0.74, dict(hips=(11, -2, -11), hips_r=(0, 15, -26), body=(0, 20, -28), head=(0, -24, 48), hand_l=(36, -2, 82), hand_r=(-10, -40, 78), aim=(-0.4, -0.5, -0.75), foot_l=(-14, 4, 3, 32), foot_r=(24, -4, 0, 0)), "out"),
        (1.0, {}),
    ]
    roll = thrown((27, -24, 78), (29, 20, 76), tuck=44, high=10)
    # The kettle wants to fall, and he wants to stay
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-10, 0, -5), hips_r=(0, -16, 10), body=(0, -14, 6), head=(-10, -22, -4), hand_r=(16, -44, 92), aim=(0.2, -0.7, -0.6), hand_l=(18, 42, 112), foot_r=(-4, -4, 9, -20), foot_l=(-14, 5, 0, 0)), "out"),
        (1.0, {}),
    ]
    death = deeper(other_side(BACKWARDS), -8)

    def idle(self, stance, t):
        """Counts something on his fingers, gets another number each time, and hiccups when the kettle does."""
        b, hic, look = swing(t), bump(t, 0.60, 0.635, 0.74), bump(t, 0.12, 0.24, 0.50)
        return plus(stance, hips=(0, 1.0 * b, -0.7 * (1 - math.cos(math.tau * t)) + 2.2 * hic), body=(0, 1.6 * b - 7 * hic, 1.5 * b), head=(-7 * look, -2 * b - 9 * hic + 8 * look, 18 * look),
                    hand_r=(0, 0, 0.6 * b + 2 * hic), aim=(0.05 * swing(t, 2), 0.06 * b, 0), hand_l=(1.4 * swing(t, 3) * look, 1.0 * b, 1.5 * b + 1.8 * swing(t, 4) * look + 4 * hic))

    def walk(self, stance, t):
        """A kettle on two legs that is late."""
        return self.run(stance, t, hips=(0, 0, 0), hips_r=(0, 0, 0), body=(0, 12, 0), head=(0, -16, 0), hand_r=(14, -40, 74), aim=(0.20, -0.45, -0.86), hand_l=(16, 38, 88))


ACTORS = dict(hero_ranger=Ranger, hero_alchemist=Alchemist)
hero_acting.ACTORS.update(ACTORS)
# As long as the game plays them, in frames of a 30th of a second
hero_acting.MORE.update(hero_ranger={**CLIPS, "Finisher": (26, False), "DashStrike": (20, False)}, hero_alchemist={**CLIPS, "Swing1": (20, False), "Swing2": (20, False), "Finisher": (26, False), "DashStrike": (17, False)})


def plays(act, heft, show):
    """What dressing.py needs to know of them."""
    return {
        Ranger: {**act(134, 18, 0, (34, 12, 103)), "heft": heft((28, -28, 90), 12, (0.1, -0.15, 0.98), (0.6, -0.2, 0.75)),
                 "show": show(hips=(0, 2.0, -1), hips_r=(3, 0, 8), body=(-4, 2, 4), head=(2, -3, -10), hand_r=(20, -33, 88), aim=(0.10, -0.16, 0.98), edge=(0.85, -0.5, 0), hand_l=(18, 24, 82), foot_l=(-4, 3, 0, 0), foot_r=(7, -3, 0, 0), shield=(0, 40, -30))},
        Alchemist: {**act(125, 18, 0, (34, 14, 94)), "heft": heft((30, -26, 80), 14, (0.1, -0.1, 0.98), (0.5, -0.1, 0.85)),
                    "show": show(hips=(0, 1.5, -1), hips_r=(3, 2, 4), body=(-3, 7, 2), head=(2, -10, -6), hand_r=(16, -38, 70), aim=(0.20, -0.20, -0.96), edge=(0.9, 0, 0.2), hand_l=(26, 24, 84), foot_l=(-2, 4, 0, 0), foot_r=(6, -4, 0, 0))},
    }
