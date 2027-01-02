"""How the Reaper moves. Registers itself with hero_acting.py and dressing.py when animations.py imports it.

His blade lies on the left side of the scythe (+Y of scythes.py) and its point leads: from right to left `edge` looks up, on the way back
he turns it over and `edge` looks down. With `edge` to the left the point comes down in front of him, like that of a pick.
"""

import dressing
import hero_acting
from acting import bump, plus, swing
from hero_acting import CLIPS, Hero, thrown

UP, DOWN, AHEAD = (0, 0, 1), (0, 0, -1), (0, 1, 0)


def free(keys):
    """In his stance both hands are on the scythe. Here he needs one of them."""
    return [(key[0], {**key[1], "grip": (0,)} if key[1] else {}, *key[2:]) for key in keys]


class Reaper(Hero):
    """Hangs on his scythe like a man at the edge of a field that waits for noon. When he moves the scythe goes first, and he is what follows it."""

    seconds = {**Hero.seconds, "Swing1": 0.84, "Swing2": 0.85, "Finisher": 0.85, "DashStrike": 0.82, "Roll": 0.6}
    stance = dict(hips=(-4, -3.5, -5), hips_r=(-5, 7, -8), body=(5, 15, -6), head=(4, -16, 12), hand_r=(27, -17, 94), aim=(0.06, -0.10, 1.0), edge=(-1, 0.25, 0),
                  grip=(1,), hold=(15,), hand_l=(28, 8, 108), foot_l=(12, 3, 0, 0), foot_r=(-9, -5, 0, 0))
    gait = dict(lean=17, low=-7.0, drop=3.2, turn=10, sway=2.4, chest=13, arms=9, stride=38, lift=25)
    # Back and up, then across from the shoulder to the knee, all the way round
    attack = [
        (0.0, {}),
        (0.24, dict(hips=(-6, -2, -8), hips_r=(0, 0, -32), body=(0, -2, -26), head=(0, -4, 54), hand_r=(0, -34, 108), aim=(-0.40, -0.80, 0.50), edge=UP, grip=(1,), hold=(-24,), foot_l=(12, 4, 0, 0), foot_r=(-18, -6, 0, 0))),
        (0.50, dict(hips=(-9, -3, -8), hips_r=(0, -6, -42), body=(0, -10, -34), head=(0, 2, 68), hand_r=(-9, -32, 120), aim=(-0.62, -0.60, 0.55), edge=UP, grip=(1,), hold=(-24,), foot_l=(18, 4, 7, -16), foot_r=(-18, -6, 0, 0))),
        (0.60, dict(hips=(13, 1, -20), hips_r=(4, 18, 20), body=(4, 20, 20), head=(0, -30, -30), hand_r=(43, -8, 88), aim=(0.90, 0.24, 0.36), edge=(0, 0.35, 1), grip=(1,), hold=(-24,), foot_l=(34, 6, 0, 0), foot_r=(-20, -6, 3, 30)), "fast"),
        (0.74, dict(hips=(14, 4, -25), hips_r=(3, 18, 27), body=(6, 24, 54), head=(0, -32, -64), hand_r=(26, 22, 78), aim=(-0.05, 1.0, 0.10), edge=(0, 0.2, 1), grip=(1,), hold=(-22,), foot_l=(34, 6, 0, 0), foot_r=(-20, -6, 5, 40)), "out"),
        (0.88, dict(hips=(7, 2, -14), hips_r=(2, 13, 14), body=(4, 18, 16), head=(0, -22, -18), hand_r=(27, 2, 84), aim=(0.30, 0.62, 0.60), edge=(-0.6, 0, 0.7), grip=(1,), hold=(-14,), foot_l=(34, 6, 0, 0), foot_r=(-20, -6, 2, 18))),
        (1.0, {}),
    ]
    # As one mows: low, from the hips, with the whole back behind it
    swing1 = [
        (0.0, {}),
        (0.22, dict(hips=(-5, -4, -12), hips_r=(-3, 8, -34), body=(0, 12, -28), head=(0, -16, 56), hand_r=(6, -38, 84), aim=(-0.05, -1.0, 0.10), edge=UP, grip=(1,), hold=(-24,), foot_l=(12, 5, 0, 0), foot_r=(-18, -7, 0, 0))),
        (0.48, dict(hips=(-9, -5, -15), hips_r=(-5, 8, -46), body=(-2, 14, -40), head=(0, -18, 78), hand_r=(-8, -37, 86), aim=(-0.55, -0.84, 0.16), edge=UP, grip=(1,), hold=(-24,), foot_l=(18, 5, 5, -12), foot_r=(-19, -7, 0, 0))),
        (0.60, dict(hips=(13, 1, -21), hips_r=(3, 17, 16), body=(3, 20, 16), head=(0, -28, -24), hand_r=(44, -10, 86), aim=(0.94, 0.14, 0.30), edge=UP, grip=(1,), hold=(-25,), foot_l=(34, 7, 0, 0), foot_r=(-20, -7, 3, 30)), "fast"),
        (0.72, dict(hips=(15, 5, -23), hips_r=(3, 16, 30), body=(6, 20, 58), head=(0, -28, -72), hand_r=(24, 24, 90), aim=(-0.20, 0.97, 0.20), edge=UP, grip=(1,), hold=(-22,), foot_l=(34, 7, 0, 0), foot_r=(-20, -7, 6, 42)), "out"),
        (0.84, dict(hips=(12, 5, -18), hips_r=(3, 13, 28), body=(5, 17, 50), head=(0, -24, -62), hand_r=(20, 24, 92), aim=(-0.32, 0.90, 0.30), edge=(-0.3, 0, 1), grip=(1,), hold=(-20,), foot_l=(34, 7, 0, 0), foot_r=(-20, -7, 4, 30))),
        (1.0, {}),
    ]
    # He turns the blade over and takes what was left standing. A step goes with it
    swing2 = [
        (0.0, {}),
        (0.22, dict(hips=(3, 5, -15), hips_r=(4, 14, 36), body=(5, 16, 38), head=(0, -24, -60), hand_r=(20, 22, 92), aim=(-0.25, 0.94, 0.20), edge=(-0.6, 0, -0.7), grip=(1,), hold=(-22,), foot_l=(20, 7, 0, 0), foot_r=(-10, -6, 0, 0))),
        (0.48, dict(hips=(0, 6, -18), hips_r=(5, 14, 46), body=(6, 18, 48), head=(0, -24, -78), hand_r=(14, 24, 90), aim=(-0.55, 0.82, 0.12), edge=DOWN, grip=(1,), hold=(-22,), foot_l=(20, 7, 0, 0), foot_r=(-4, -6, 7, -12))),
        (0.60, dict(hips=(14, -1, -20), hips_r=(-3, 16, -14), body=(-3, 18, -14), head=(0, -26, 24), hand_r=(45, -14, 88), aim=(0.94, -0.10, 0.30), edge=DOWN, grip=(1,), hold=(-25,), foot_l=(-14, 7, 3, 28), foot_r=(30, -7, 0, 0)), "fast"),
        (0.72, dict(hips=(15, -5, -19), hips_r=(-4, 13, -30), body=(-6, 14, -49), head=(0, -22, 68), hand_r=(12, -42, 98), aim=(-0.16, -0.96, 0.26), edge=DOWN, grip=(1,), hold=(-24,), foot_l=(-14, 7, 5, 38), foot_r=(30, -7, 0, 0)), "out"),
        (0.84, dict(hips=(12, -5, -15), hips_r=(-5, 11, -36), body=(-5, 12, -34), head=(0, -18, 58), hand_r=(10, -42, 102), aim=(-0.26, -0.90, 0.36), edge=(-0.4, 0, -0.8), grip=(1,), hold=(-22,), foot_l=(-14, 7, 3, 28), foot_r=(30, -7, 0, 0))),
        (1.0, {}),
    ]
    # Once round himself off the ground, and the blade comes home with everybody in it
    finisher = [
        (0.0, {}),
        (0.20, dict(hips=(-4, 0, -24), hips_r=(0, 10, -44), body=(0, 20, -36), head=(0, -24, 60), hand_r=(0, -38, 84), aim=(-0.20, -0.96, 0.10), edge=UP, grip=(1,), hold=(-24,), foot_l=(14, 5, 0, 0), foot_r=(-17, -6, 0, 12))),
        (0.36, dict(hips=(-3, 0, -28), hips_r=(0, 10, -58), body=(0, 22, -44), head=(0, -26, 74), hand_r=(-8, -38, 84), aim=(-0.50, -0.86, 0.10), edge=UP, grip=(1,), hold=(-24,), foot_l=(14, 5, 0, 0), foot_r=(-17, -6, 1, 24))),
        (0.48, dict(hips=(6, 0, 13), hips_r=(3, 2, 75), body=(0, 2, -6), head=(0, -6, 10), hand_r=(40, -18, 98), aim=(0.96, -0.10, 0.16), edge=UP, grip=(1,), hold=(-25,), foot_l=(8, 5, 14, 30), foot_r=(-10, -5, 22, 50), limp=(1,))),
        (0.60, dict(hips=(10, 0, 2), hips_r=(4, 8, 235), body=(0, 8, 14), head=(0, -12, -18), hand_r=(46, -4, 88), aim=(0.96, 0.10, 0.14), edge=UP, grip=(1,), hold=(-26,), foot_l=(12, 7, 10, 10), foot_r=(-16, -6, 16, 40), limp=(1,))),
        (0.70, dict(hips=(8, 0, -27), hips_r=(3, 22, 378), body=(4, 26, 40), head=(0, -36, -50), hand_r=(30, 18, 82), aim=(0.10, 0.98, 0.10), edge=UP, grip=(1,), hold=(-22,), foot_l=(26, 9, 0, 0), foot_r=(-22, -8, 2, 34), limp=(0,)), "out"),
        # And in
        (0.82, dict(hips=(-2, 0, -22), hips_r=(0, 6, 356), body=(0, 2, 22), head=(0, -12, -20), hand_r=(4, 4, 92), aim=(0.28, 0.92, 0.10), edge=UP, grip=(1,), hold=(-18,), foot_l=(26, 9, 0, 0), foot_r=(-22, -8, 1, 16)), "fast"),
        (1.0, dict(hips_r=(-5, 7, 352))),
    ]
    # The scythe drags behind like a plough, until it does not
    dashstrike = [
        (0.0, {}),
        (0.20, dict(hips=(2, 0, -20), hips_r=(0, 26, -34), body=(0, 20, -24), head=(0, -34, 50), hand_r=(-16, -36, 82), aim=(-0.86, -0.40, 0.10), edge=UP, grip=(0,), hand_l=(28, 12, 96), foot_l=(20, 4, 0, 0), foot_r=(-24, -6, 2, 34))),
        (0.48, dict(hips=(12, 0, -23), hips_r=(0, 36, -42), body=(0, 20, -30), head=(0, -42, 62), hand_r=(-20, -36, 84), aim=(-0.90, -0.34, 0.14), edge=UP, grip=(0,), hand_l=(32, 8, 96), foot_l=(36, 4, 6, -12), foot_r=(-32, -6, 4, 48))),
        (0.60, dict(hips=(25, 2, -21), hips_r=(1, 25, 14), body=(2, 18, 20), head=(0, -36, -28), hand_r=(46, -6, 88), aim=(0.92, 0.16, 0.38), edge=UP, grip=(1,), hold=(-25,), foot_l=(44, 6, 0, 0), foot_r=(-32, -6, 6, 50)), "fast"),
        (0.75, dict(hips=(24, 3, -17), hips_r=(2, 16, 24), body=(4, 10, 56), head=(0, -24, -66), hand_r=(22, 20, 108), aim=(-0.20, 0.86, 0.46), edge=UP, grip=(1,), hold=(-22,), foot_l=(42, 6, 0, 0), foot_r=(-22, -6, 4, 40)), "out"),
        (1.0, {}),
    ]
    # Ducks below it and holds his hat
    dodge = [
        (0.0, {}),
        (0.22, dict(hips=(8, 0, -30), hips_r=(0, 30, 24), body=(0, 30, 18), head=(0, -14, -24), hand_r=(16, -32, 84), aim=(-0.60, -0.70, 0.34), edge=UP, grip=(0,), hand_l=(12, 17, 142), foot_l=(24, 4, 0, 0), foot_r=(-24, -5, 2, 38)), "out"),
        (0.58, dict(hips=(14, 0, -33), hips_r=(0, 36, -24), body=(0, 32, -20), head=(0, -18, 30), hand_r=(6, -38, 84), aim=(-0.74, -0.60, 0.26), edge=UP, grip=(0,), hand_l=(13, 17, 142), foot_l=(-24, 4, 2, 44), foot_r=(32, -5, 0, 0))),
        (0.82, dict(hips=(4, 0, -14), hips_r=(0, 16, -12), body=(0, 20, -10), head=(0, -18, 18), hand_r=(22, -24, 90), aim=(-0.10, -0.30, 0.95), edge=(-0.9, 0, 0.3), grip=(0.3,), hold=(15,), hand_l=(18, 15, 130), foot_l=(-6, 4, 0, 8), foot_r=(16, -5, 0, 0))),
        (1.0, {}),
    ]
    held = dict(hips=(-5, 0, -12), hips_r=(0, 6, -22), body=(0, 10, -14), head=(0, -14, 32), hand_r=(34, -14, 90), aim=(0.14, 0.72, 0.68), edge=(-0.7, 0, 0.7), grip=(1,), hold=(-24,), foot_l=(18, 5, 0, 0), foot_r=(-20, -6, 0, 8))
    # Straight up, and the point straight down, as one opens frozen ground
    heavy = [
        (0.0, {}),
        (0.24, dict(hips=(-4, 0, -14), hips_r=(0, 8, -22), body=(0, 12, -18), head=(0, -14, 36), hand_r=(8, -24, 96), aim=(-0.50, -0.55, 0.66), edge=(-0.3, 0.8, 0), grip=(1,), hold=(-24,), foot_l=(14, 5, 0, 0), foot_r=(-18, -6, 0, 0))),
        (0.50, dict(hips=(-9, 0, 2), hips_r=(0, -16, -14), body=(0, -26, -12), head=(0, 8, 26), hand_r=(4, -11, 142), aim=(-0.80, 0.02, 0.62), edge=AHEAD, grip=(1,), hold=(-22,), foot_l=(20, 5, 12, -22), foot_r=(-20, -6, 1, 14)), "out"),
        (0.60, dict(hips=(17, 0, -24), hips_r=(0, 22, 8), body=(0, 24, 8), head=(0, -34, -12), hand_r=(46, -7, 106), aim=(0.58, 0.02, 0.82), edge=AHEAD, grip=(1,), hold=(-24,), foot_l=(38, 6, 0, 0), foot_r=(-24, -6, 3, 40)), "fast"),
        (0.72, dict(hips=(18, 0, -28), hips_r=(0, 24, 8), body=(0, 28, 8), head=(0, -38, -12), hand_r=(43, -6, 104), aim=(0.52, 0.02, 0.86), edge=AHEAD, grip=(1,), hold=(-24,), foot_l=(38, 6, 0, 0), foot_r=(-24, -6, 4, 46)), "out"),
        # It is stuck. It comes out with something on it
        (0.86, dict(hips=(6, 0, -24), hips_r=(0, 12, 2), body=(0, 12, 2), head=(0, -18, 0), hand_r=(26, -10, 92), aim=(0.70, 0.0, 0.70), edge=AHEAD, grip=(1,), hold=(-22,), foot_l=(38, 6, 0, 0), foot_r=(-24, -6, 2, 24))),
        (1.0, {}),
    ]
    # Takes something out of his own chest and throws it
    cast = [
        (0.0, {}),
        (0.18, dict(hips=(-5, 0, -9), hips_r=(0, 4, -20), body=(0, 20, -12), head=(0, 12, 26), hand_r=(18, -32, 92), aim=(0.10, -0.20, 0.97), edge=(-1, 0, 0), grip=(0,), hand_l=(17, 3, 103))),
        (0.42, dict(hips=(-6, 0, -10), hips_r=(0, 0, -26), body=(0, 24, -14), head=(0, 16, 32), hand_r=(16, -34, 92), aim=(0.05, -0.24, 0.97), edge=(-1, 0, 0), grip=(0,), hand_l=(15, 3, 102))),
        (0.60, dict(hips=(10, 0, -13), hips_r=(0, 10, 6), body=(0, -8, 26), head=(0, -14, -24), hand_r=(4, -40, 96), aim=(-0.10, -0.40, 0.92), edge=(-1, 0, 0), grip=(0,), hand_l=(42, 20, 124), shield=(0, -40, 20), foot_l=(28, 4, 0, 0), foot_r=(-17, -5, 1, 20)), "fast"),
        (0.76, dict(hips=(11, 0, -13), hips_r=(0, 10, 10), body=(0, -12, 28), head=(0, -18, -28), hand_r=(2, -42, 98), aim=(-0.14, -0.44, 0.90), edge=(-1, 0, 0), grip=(0,), hand_l=(36, 28, 132), shield=(0, -60, 20), foot_l=(28, 4, 0, 0), foot_r=(-17, -5, 1, 20)), "out"),
        (1.0, {}),
    ]
    roll = free(thrown((30, -22, 86), (32, 20, 88), side=11, tuck=56))
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-9, 0, -7), hips_r=(0, -8, 12), body=(7, -8, 14), head=(-12, -26, 14), hand_r=(18, -28, 98), aim=(-0.24, -0.30, 0.92), edge=(-1, 0, 0), grip=(0,), hand_l=(22, 36, 116), foot_r=(-20, -5, 0, 0)), "out"),
        (1.0, {}),
    ]
    # Scarecrows do not fall. They are left hanging
    death = [
        (0.0, {}),
        (0.14, dict(hips=(-5, 0, 2), hips_r=(0, -12, 10), body=(8, -22, 10), head=(-10, -26, 10), hand_r=(18, -26, 98), aim=(-0.14, -0.20, 0.96), edge=(-1, 0, 0), hold=(13,), hand_l=(24, 30, 120)), "out"),
        (0.40, dict(hips=(-2, 0, -35), hips_r=(0, 6, -4), body=(0, 10, -6), head=(0, 10, 10), hand_r=(28, -14, 102), aim=(0.10, -0.02, 1.0), edge=(-1, 0, 0), hold=(13,), foot_l=(-24, 4, 0, 74), foot_r=(-30, -5, 0, 74)), "fast"),
        (0.54, dict(hips=(0, 0, -33), hips_r=(3, 2, 0), body=(4, 4, 4), head=(-6, -12, 8), hand_r=(28, -14, 104), aim=(0.02, 0.02, 1.0), edge=(-1, 0, 0), hold=(13,), foot_l=(-24, 4, 0, 74), foot_r=(-30, -5, 0, 74))),
        (0.76, dict(hips=(3, 1, -40), hips_r=(7, 15, 8), body=(10, 40, 8), head=(14, 38, 12), hand_r=(24, -11, 134), aim=(0.62, 0.12, 0.80), edge=(-0.9, 0.3, 0.4), hold=(8,), foot_l=(-24, 4, 0, 78), foot_r=(-30, -5, 0, 78)), "fast"),
        (0.88, dict(hips=(3, 1, -39), hips_r=(5, 13, 7), body=(7, 36, 8), head=(9, 32, 10), hand_r=(25, -11, 131), aim=(0.58, 0.10, 0.82), edge=(-0.9, 0.3, 0.4), hold=(8,), foot_l=(-24, 4, 0, 78), foot_r=(-30, -5, 0, 78))),
        (1.0, dict(hips=(3, 1, -40), hips_r=(6, 15, 8), body=(9, 39, 8), head=(13, 37, 12), hand_r=(24, -11, 133), aim=(0.61, 0.11, 0.80), edge=(-0.9, 0.3, 0.4), hold=(8,), foot_l=(-24, 4, 0, 78), foot_r=(-30, -5, 0, 78))),
    ]

    def idle(self, stance, t):
        """Breathes through the sack. Once in a while the thing in his chest is hungry, and he bends over it."""
        b, pang = swing(t), bump(t, 0.50, 0.57, 0.80)
        return plus(stance, hips=(0, 0.9 * b, -1.0 * pang), hips_r=(0.8 * b, 0, 0), body=(-0.9 * b, 2.6 * b + 6 * pang, 1.4 * b), head=(5 * b, -2.0 * b + 9 * pang, 10 * (swing(t, 1, 0.3) - swing(0, 1, 0.3))),
                    hand_r=(0, 0, 0.5 * b), aim=(0, 0.015 * b, 0))

    def walk(self, stance, t):
        """Long legs that do not belong together, and the scythe rides on his shoulder."""
        return self.run(stance, t, hips_r=(0, 0, 0), body=(0, 4, 0), head=(0, -6, 0), grip=(0,), hand_r=(20, -25, 100), aim=(-0.66, -0.34, 0.68), edge=(-0.5, 0.5, 0.6), hand_l=(14, 27, 88))


hero_acting.ACTORS["hero_reaper"] = Reaper
hero_acting.MORE["hero_reaper"] = {**CLIPS, "Swing1": (25, False), "Swing2": (26, False), "Finisher": (26, False), "DashStrike": (25, False)}
dressing.PLAYS[Reaper] = {**{name: free(keys) for name, keys in dressing.act(137, 19, 1, (34, 13, 104)).items()}, "heft": free(dressing.heft((32, -24, 92), 15, (0.05, -0.15, 0.99), (0.55, -0.15, 0.80))),
                          "show": dressing.show(grip=(0,), hips=(-1, -3.0, -3), hips_r=(-4, 2, -6), body=(5, 7, -2), head=(3, -8, 8), hand_r=(24, -28, 90), aim=(0.0, -0.14, 0.99), edge=(-1, 0.1, 0), hand_l=(12, 27, 78), foot_l=(9, 4, 0, 0), foot_r=(-5, -5, 0, 0))}
