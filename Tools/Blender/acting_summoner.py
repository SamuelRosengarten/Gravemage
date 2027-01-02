"""How the Summoner moves. Registers itself with hero_acting.py and dressing.py when animations.py imports it.

Her bells have the handle in the hand and the mouth at the far end of `aim`. A toll is a throw that is stopped: the arm is out at the blow,
and what comes after it is the bell swinging back. She is small and carries a coffin, so it is the coffin that decides where she goes.
"""

import dressing
import hero_acting
from acting import bump, plus, swing
from hero_acting import CLIPS, Hero, thrown

FRONT = (1, 0, 0)


class Summoner(Hero):
    """Bent, patient, one hand always open for the next one. The bell is up beside her ear, so that she hears it first."""

    seconds = {**Hero.seconds, "Swing1": 0.70, "Swing2": 0.76, "Finisher": 0.85, "DashStrike": 0.63, "Roll": 0.6}
    stance = dict(hips=(3, -1.5, -5), hips_r=(-2, 8, -12), body=(3, 17, -6), head=(-2, -20, 16), hand_r=(19, -27, 100), aim=(0.24, -0.22, 0.95), edge=FRONT,
                  hand_l=(29, 19, 78), foot_l=(8, 3, 0, 0), foot_r=(-5, -2, 0, 0))
    gait = dict(lean=14, low=-6.5, drop=2.6, turn=8, sway=2.6, chest=9, arms=5, stride=27, lift=13)
    # Drawn back to the other shoulder, flung out, and stopped
    attack = swing1 = [
        (0.0, {}),
        (0.26, dict(hips=(-2, 2, -9), hips_r=(0, 8, 16), body=(0, 14, 20), head=(0, -20, -28), hand_r=(20, 6, 112), aim=(-0.10, 0.62, 0.78), edge=FRONT, hand_l=(8, 30, 82))),
        (0.48, dict(hips=(-4, 3, -10), hips_r=(0, 6, 22), body=(0, 12, 26), head=(0, -18, -36), hand_r=(16, 11, 116), aim=(-0.34, 0.70, 0.62), edge=FRONT, hand_l=(4, 31, 84), foot_l=(12, 3, 4, -10))),
        (0.60, dict(hips=(9, -1, -13), hips_r=(0, 14, -12), body=(0, 16, -12), head=(0, -26, 20), hand_r=(44, -18, 104), aim=(0.80, -0.10, 0.60), edge=(0.6, 0, -0.8), hand_l=(-4, 32, 88), foot_l=(24, 4, 0, 0), foot_r=(-13, -3, 1, 20)), "fast"),
        (0.68, dict(hips=(9, -2, -12), hips_r=(0, 12, -18), body=(0, 13, -18), head=(0, -22, 30), hand_r=(38, -25, 112), aim=(0.52, -0.52, 0.68), edge=(0.8, 0, -0.5), hand_l=(-2, 32, 90), foot_l=(24, 4, 0, 0), foot_r=(-13, -3, 2, 24)), "out"),
        # The bell swings on without her
        (0.80, dict(hips=(7, -2, -10), hips_r=(0, 11, -14), body=(0, 14, -14), head=(0, -22, 24), hand_r=(33, -25, 106), aim=(0.66, -0.16, 0.72), edge=(0.8, 0, -0.5), hand_l=(8, 29, 86), foot_l=(24, 4, 0, 0), foot_r=(-13, -3, 1, 14))),
        (1.0, {}),
    ]
    # Under the arm and up again on the other foot. Somebody below has heard it
    swing2 = [
        (0.0, {}),
        (0.26, dict(hips=(0, -2, -14), hips_r=(0, 16, -24), body=(0, 22, -20), head=(0, -30, 40), hand_r=(2, -36, 72), aim=(-0.50, -0.55, -0.62), edge=FRONT, hand_l=(30, 14, 92), foot_l=(14, 3, 0, 0))),
        (0.48, dict(hips=(-3, -3, -17), hips_r=(0, 18, -30), body=(0, 24, -24), head=(0, -32, 48), hand_r=(-6, -35, 68), aim=(-0.72, -0.38, -0.58), edge=FRONT, hand_l=(31, 11, 94), foot_l=(14, 3, 0, 0), foot_r=(-4, -3, 5, -10))),
        (0.60, dict(hips=(9, 1, -6), hips_r=(0, 4, 12), body=(0, 2, 14), head=(0, -18, -20), hand_r=(38, -13, 124), aim=(0.48, 0.10, 0.88), edge=(0.9, 0, -0.4), hand_l=(-4, 33, 76), foot_l=(-10, 3, 1, 22), foot_r=(20, -4, 0, 0)), "fast"),
        (0.69, dict(hips=(8, 2, -4), hips_r=(0, 0, 18), body=(0, -5, 20), head=(0, -12, -30), hand_r=(27, -8, 134), aim=(0.05, 0.32, 0.95), edge=(1, 0, 0), hand_l=(-6, 33, 76), foot_l=(-10, 3, 2, 28), foot_r=(20, -4, 0, 0)), "out"),
        (0.80, dict(hips=(7, 1, -7), hips_r=(0, 5, 12), body=(0, 6, 12), head=(0, -18, -18), hand_r=(28, -14, 124), aim=(0.34, -0.06, 0.94), edge=(1, 0, 0), hand_l=(6, 30, 78), foot_l=(-10, 3, 1, 16), foot_r=(20, -4, 0, 0))),
        (1.0, {}),
    ]
    # Both hands, off the ground with coffin and all, and the mouth of the bell goes into the earth
    finisher = [
        (0.0, {}),
        (0.24, dict(hips=(-3, 0, -18), hips_r=(0, 14, -8), body=(0, 20, -4), head=(0, -26, 12), hand_r=(18, -10, 96), aim=(0.20, 0.0, 0.98), edge=FRONT, grip=(1,), hold=(-8,), foot_l=(12, 4, 0, 0), foot_r=(-12, -4, 0, 14))),
        (0.48, dict(hips=(4, 0, 14), hips_r=(0, -14, -4), body=(0, -22, -2), head=(0, -10, 6), hand_r=(8, -8, 138), aim=(-0.42, 0.0, 0.90), edge=FRONT, grip=(1,), hold=(-8,), foot_l=(8, 4, 14, 28), foot_r=(-16, -4, 16, 50)), "out"),
        (0.60, dict(hips=(14, 0, -26), hips_r=(0, 24, 2), body=(0, 26, 2), head=(0, -38, -4), hand_r=(42, -6, 104), aim=(0.86, 0.0, -0.34), edge=(0.34, 0, 0.86), grip=(1,), hold=(-8,), foot_l=(28, 6, 0, 0), foot_r=(-18, -5, 2, 42)), "fast"),
        (0.70, dict(hips=(15, 0, -31), hips_r=(0, 27, 2), body=(0, 29, 2), head=(0, -44, -4), hand_r=(40, -6, 102), aim=(0.88, 0.0, -0.28), edge=(0.28, 0, 0.88), grip=(1,), hold=(-8,), foot_l=(28, 6, 0, 0), foot_r=(-18, -5, 3, 48)), "out"),
        (0.76, dict(hips=(13, 0, -25), hips_r=(0, 21, -2), body=(3, 23, -3), head=(0, -36, 2), hand_r=(40, -8, 104), aim=(0.94, -0.1, -0.20), edge=(0.2, 0, 0.94), grip=(1,), hold=(-8,), foot_l=(28, 6, 0, 0), foot_r=(-18, -5, 2, 42))),
        (0.84, dict(hips=(13, 0, -27), hips_r=(0, 22, 2), body=(-2, 24, 2), head=(0, -36, 0), hand_r=(38, -8, 92), aim=(0.80, 0.0, -0.30), edge=(0.3, 0, 0.9), grip=(0.8,), hold=(-8,), foot_l=(28, 6, 0, 0), foot_r=(-18, -5, 2, 40))),
        (1.0, {}),
    ]
    # Pulled along by it, as if somebody at the other end had called
    dashstrike = [
        (0.0, {}),
        (0.22, dict(hips=(-5, 0, -14), hips_r=(0, 12, -28), body=(0, 16, -16), head=(0, -24, 40), hand_r=(-10, -32, 92), aim=(-0.50, -0.40, 0.70), edge=FRONT, hand_l=(32, 8, 92), foot_l=(12, 3, 0, 0), foot_r=(-16, -3, 0, 14))),
        (0.46, dict(hips=(6, 0, -16), hips_r=(0, 24, -32), body=(0, 20, -18), head=(0, -34, 46), hand_r=(-14, -32, 92), aim=(-0.60, -0.36, 0.64), edge=FRONT, hand_l=(33, 6, 94), foot_l=(28, 3, 5, -12), foot_r=(-24, -3, 2, 36))),
        (0.60, dict(hips=(20, 0, -17), hips_r=(0, 30, 10), body=(0, 20, 10), head=(0, -44, -18), hand_r=(46, -10, 112), aim=(0.74, 0.0, 0.66), edge=(0.66, 0, -0.74), hand_l=(-18, 28, 100), foot_l=(38, 4, 0, 0), foot_r=(-30, -3, 6, 48)), "fast"),
        (0.76, dict(hips=(19, 0, -17), hips_r=(0, 25, 14), body=(0, 18, 14), head=(0, -38, -24), hand_r=(38, -10, 118), aim=(0.34, 0.14, 0.92), edge=(0.9, 0, -0.3), hand_l=(-12, 30, 98), foot_l=(38, 4, 0, 0), foot_r=(-25, -3, 3, 40)), "out"),
        (1.0, {}),
    ]
    # Once around, low, with the coffin between herself and them. He complains
    dodge = [
        (0.0, {}),
        (0.18, dict(hips=(3, 0, -20), hips_r=(0, 16, 30), body=(0, 26, 16), head=(0, -12, 10), hand_r=(20, -8, 92), aim=(0.30, 0.50, 0.80), hand_l=(22, 12, 92), foot_l=(12, 4, 11, 0), foot_r=(-10, -4, 10, 10), limp=(0.6,))),
        (0.42, dict(hips=(6, 0, -23), hips_r=(0, 12, 160), body=(0, 32, 12), head=(0, -8, 8), hand_r=(18, -6, 92), aim=(0.20, 0.60, 0.76), hand_l=(20, 10, 92), foot_l=(10, 4, 22, 0), foot_r=(-4, -4, 24, 0), limp=(1,))),
        (0.64, dict(hips=(6, 0, -23), hips_r=(0, 14, 282), body=(0, 30, 6), head=(0, -14, 6), hand_r=(20, -14, 94), aim=(0.30, 0.20, 0.92), hand_l=(24, 16, 88), foot_l=(12, 4, 22, 0), foot_r=(-6, -4, 24, 0), limp=(1,))),
        (0.82, dict(hips=(4, 0, -15), hips_r=(0, 14, 340), body=(0, 22, -2), head=(0, -20, 12), hand_l=(30, 24, 82), foot_l=(14, 3, 0, 0), foot_r=(-10, -3, 0, 10), limp=(0,))),
        (1.0, dict(hips_r=(-2, 8, 348))),
    ]
    held = dict(hips=(-1, 0, -13), hips_r=(0, 10, -20), body=(0, 18, -10), head=(0, -24, 28), hand_r=(32, -10, 102), aim=(0.20, 0.30, 0.93), hand_l=(36, 16, 102), foot_l=(16, 4, 0, 0), foot_r=(-16, -4, 0, 8))
    # Lifts it slowly, as high as she can. It is the silence before it that frightens them
    heavy = [
        (0.0, {}),
        (0.30, dict(hips=(0, 0, -2), hips_r=(0, 0, -16), body=(0, 0, -8), head=(0, -22, 18), hand_r=(12, -22, 126), aim=(0.0, -0.10, 1.0), edge=FRONT, hand_l=(26, 24, 66))),
        (0.50, dict(hips=(0, 0, 1), hips_r=(0, -4, -18), body=(0, -6, -8), head=(0, -26, 18), hand_r=(8, -20, 136), aim=(-0.14, -0.10, 1.0), edge=FRONT, hand_l=(28, 27, 62), foot_l=(10, 3, 3, -8))),
        (0.60, dict(hips=(8, 0, -14), hips_r=(0, 16, 4), body=(0, 20, 6), head=(0, -30, -6), hand_r=(42, -15, 104), aim=(0.78, 0.0, 0.62), edge=(0.6, 0, -0.8), hand_l=(34, 22, 116), foot_l=(24, 3, 0, 0), foot_r=(-15, -3, 1, 22)), "fast"),
        (0.70, dict(hips=(8, 0, -13), hips_r=(0, 14, 6), body=(0, 16, 6), head=(0, -28, -8), hand_r=(38, -18, 112), aim=(0.46, -0.30, 0.84), edge=(0.8, 0, -0.5), hand_l=(32, 26, 126), foot_l=(24, 3, 0, 0), foot_r=(-15, -3, 2, 26)), "out"),
        (0.82, dict(hips=(7, 0, -12), hips_r=(0, 14, 2), body=(0, 17, 2), head=(0, -28, 0), hand_r=(36, -18, 106), aim=(0.66, 0.06, 0.74), edge=(0.8, 0, -0.5), hand_l=(32, 24, 118), foot_l=(24, 3, 0, 0), foot_r=(-15, -3, 1, 14))),
        (1.0, {}),
    ]
    # Get up. All of you
    cast = [
        (0.0, {}),
        (0.20, dict(hips=(0, 0, -18), hips_r=(0, 20, 10), body=(0, 26, 12), head=(0, -26, -16), hand_l=(34, 12, 56), shield=(0, 20, 0), hand_r=(4, -34, 96), aim=(-0.10, -0.30, 0.94), foot_l=(18, 4, 0, 0), foot_r=(-14, -3, 1, 20))),
        (0.44, dict(hips=(0, 0, -20), hips_r=(0, 22, 12), body=(0, 28, 14), head=(0, -28, -18), hand_l=(33, 11, 53), shield=(0, 24, 0), hand_r=(2, -34, 96), aim=(-0.14, -0.30, 0.94), foot_l=(18, 4, 0, 0), foot_r=(-14, -3, 1, 20))),
        (0.60, dict(hips=(3, 0, 1), hips_r=(0, -2, 2), body=(0, -6, 6), head=(0, -24, -8), hand_l=(32, 20, 130), shield=(0, -50, 0), hand_r=(4, -36, 108), aim=(0.05, -0.34, 0.94), foot_l=(18, 4, 0, 0), foot_r=(-14, -3, 1, 12)), "fast"),
        (0.78, dict(hips=(3, 0, 2), hips_r=(0, -4, 2), body=(0, -10, 6), head=(0, -24, -8), hand_l=(28, 23, 136), shield=(0, -62, 0), hand_r=(4, -37, 110), aim=(0.02, -0.38, 0.92), foot_l=(18, 4, 0, 0), foot_r=(-14, -3, 1, 12)), "out"),
        (1.0, {}),
    ]
    roll = thrown((26, -16, 86), (28, 14, 84), aim=(0.2, -0.8, 0.5), side=8, tuck=48, high=4)
    hit = [
        (0.0, {}),
        (0.2, dict(hips=(-6, 0, -9), hips_r=(0, 0, 10), body=(5, 2, 16), head=(-10, -28, 10), hand_r=(12, -32, 92), aim=(-0.20, -0.50, 0.80), hand_l=(28, 26, 112), foot_r=(-15, -3, 0, 0)), "out"),
        (1.0, {}),
    ]
    # Sits down on it, lies down on it, and folds her hands. She has done this for others so often
    death = [
        (0.0, {}),
        (0.16, dict(hips=(-6, 0, 1), hips_r=(0, -14, 4), body=(3, -12, 6), head=(0, -22, 6), hand_r=(10, -36, 104), aim=(-0.10, -0.60, 0.78), hand_l=(14, 36, 106), limp=(0.3,)), "out"),
        (0.44, dict(hips=(-26, 0, -38), hips_r=(4, -78, 6), body=(0, 4, 0), head=(0, 4, 4), hand_r=(16, -34, 108), aim=(0.10, -0.80, 0.56), hand_l=(16, 34, 108), foot_l=(16, 4, 12, 0), foot_r=(6, -4, 6, 0), limp=(1,)), "fast"),
        (0.56, dict(hips=(-28, 0, -35), hips_r=(2, -84, 5), body=(0, 0, 0), head=(0, -6, 4), hand_r=(24, -20, 98), aim=(0.20, -0.30, 0.90), hand_l=(24, 18, 98), foot_l=(6, 2, 4, 0), foot_r=(2, -2, 2, 0), limp=(1,))),
        (0.80, dict(hips=(-28, 0, -38), hips_r=(2, -88, 5), body=(0, 2, 0), head=(0, 6, 4), hand_r=(23, -3, 88), aim=(0.10, 0.22, 0.96), hand_l=(22, 5, 92), foot_l=(3, 1, 0, 0), foot_r=(3, -1, 0, 0), limp=(1,))),
        (1.0, dict(hips=(-28, 0, -38), hips_r=(2, -88, 5), body=(0, 2, 0), head=(0, 8, 14), hand_r=(23, -3, 87), aim=(0.10, 0.22, 0.96), hand_l=(22, 5, 91), foot_l=(3, 1, 0, 0), foot_r=(3, -1, 0, 0), limp=(1,))),
    ]

    def idle(self, stance, t):
        """Nods to somebody, then listens to what the coffin has to say about it."""
        b, listen = swing(t), bump(t, 0.40, 0.52, 0.84)
        return plus(stance, hips=(0, 0.6 * b, 0), hips_r=(0, 0, 3 * listen), body=(2 * listen, 2.2 * b - 3 * listen, 1.2 * b + 5 * listen), head=(-9 * listen, -2.0 * b + 4 * listen, 30 * listen),
                    hand_r=(0, 0, 0.9 * b + 2 * listen), aim=(0, 0.05 * swing(t, 2), 0), hand_l=(0.8 * b, 0.6 * b, 1.6 * b))

    def walk(self, stance, t):
        """Small quick steps under a wide skirt, one hand over the mouth of the bell. Nobody is to wake too early."""
        return self.run(stance, t, hips_r=(0, 0, 0), body=(0, 8, 0), head=(0, -10, 0), hand_r=(20, -17, 84), aim=(0.36, 0.34, 0.86), hand_l=(20, 20, 86))


hero_acting.ACTORS["hero_summoner"] = Summoner
hero_acting.MORE["hero_summoner"] = {**CLIPS, "Swing1": (21, False), "Swing2": (23, False), "Finisher": (26, False), "DashStrike": (19, False)}
dressing.PLAYS[Summoner] = {**dressing.act(128, 16, 0, (33, 12, 96)), "heft": dressing.heft((28, -24, 86), 15, (0.10, -0.15, 0.98), (0.60, -0.10, 0.78)),
                            "show": dressing.show(hips=(2, -1.5, -3), hips_r=(-2, 4, -6), body=(3, 10, 0), head=(-2, -12, 6), hand_r=(20, -28, 92), aim=(0.16, -0.26, 0.95), edge=FRONT, hand_l=(26, 22, 80), foot_l=(7, 4, 0, 0), foot_r=(-4, -2, 0, 0))}
