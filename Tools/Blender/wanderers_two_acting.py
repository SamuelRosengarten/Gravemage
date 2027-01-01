"""Performances of the Lamplighter, the Choir and the Huntsman, and the jaws of a trap. See wanderer_acting.py.

Next to the usual clips they have Wake, in which they pay for their own trick, and Tear, a bow. Sleep is whatever only this one does.
"""

import math

import numpy as np

import acting
from acting import bump, ease, plus, swing
from wanderer_acting import late


def faded(stance, held, amount):
    amount = max(0.0, min(1.0, amount))
    return {name: tuple(p + (q - p) * amount for p, q in zip(stance[name], held[name])) for name in stance}


# The Lamplighter

class Lamplighter(acting.Actor):
    """Walks as if he had a ladder for each leg. Everything about him is slow but the last third of a blow.

    Attack brings the pole down. Cast swallows a flame. Sleep gives all of them back.
    """

    speed = 250.0
    seconds = {**acting.Actor.seconds, "Attack": 1.6, "Cast": 3.8, "Walk": 1.05, "Death": 1.5, "Wake": 4.0, "Tear": 2.4, "Sleep": 2.4, "Hit": 0.45}
    stance = dict(hips=(0, 0, -6), hips_r=(0, 4, -10), body=(0, 9, -4), head=(0, -6, 12), jaw=(0, 0, 0), hand_r=(34, -38, 104), aim=(0.16, -0.05, 0.98), edge=(-0.98, 0.1, 0.16),
                  hand_l=(20, 34, 92), foot_l=(10, 2, 0, 0), foot_r=(-9, -2, 0, 0))
    attack = [
        (0.0, {}),
        (0.26, dict(hips=(-10, 0, -8), hips_r=(0, -8, -24), body=(0, -12, -16), head=(0, 8, 30), jaw=(0, 14, 0), hand_r=(2, -34, 150), aim=(-0.45, 0.1, 0.88), edge=(-0.88, 0, -0.45), hand_l=(18, -8, 140), grip=(1,), hold=(-34,), foot_r=(-18, -3, 0, 0))),
        (0.50, dict(hips=(-16, 0, -4), hips_r=(0, -14, -30), body=(0, -20, -20), head=(0, 14, 36), jaw=(0, 26, 0), hand_r=(-8, -26, 172), aim=(-0.80, 0.14, 0.58), edge=(-0.58, 0, -0.80), grip=(1,), hold=(-34,), foot_l=(16, 2, 12, -18), foot_r=(-20, -3, 0, 0))),
        (0.60, dict(hips=(24, 0, -18), hips_r=(0, 13, 12), body=(0, 20, 12), head=(0, -24, -16), jaw=(0, 36, 0), hand_r=(58, -18, 96), aim=(0.92, 0.06, -0.38), edge=(0.38, 0, 0.92), grip=(1,), hold=(-34,), foot_l=(38, 4, 0, 0), foot_r=(-22, -3, 4, 28)), "fast"),
        (0.74, dict(hips=(25, 0, -21), hips_r=(0, 15, 14), body=(0, 22, 14), head=(0, -26, -18), jaw=(0, 20, 0), hand_r=(54, -18, 88), aim=(0.90, 0.06, -0.42), edge=(0.42, 0, 0.90), grip=(1,), hold=(-34,), foot_l=(38, 4, 0, 0), foot_r=(-22, -3, 5, 34)), "out"),
        (0.88, dict(hips=(10, 0, -16), hips_r=(0, 12, 0), body=(0, 18, 2), head=(0, -16, 4), hand_r=(44, -32, 98), aim=(0.62, 0, 0.78), edge=(-0.78, 0, 0.62), grip=(0.3,), hold=(-34,), foot_l=(24, 3, 0, 0), foot_r=(-14, -3, 0, 10))),
        (1.0, {}),
    ]
    # Breathes in for as long as there is something to breathe in. What he has in his mouth then is too hot, and one can see it go down.
    cast = [
        (0.0, {}),
        (0.12, dict(hips=(6, 0, -12), hips_r=(0, 12, 0), body=(0, 20, 0), head=(0, -24, 0), jaw=(0, 30, 0), hand_r=(28, -58, 112), hand_l=(38, 50, 120), foot_l=(20, 5, 0, 0), foot_r=(-16, -5, 0, 0))),
        (0.26, dict(hips=(12, 0, -15), hips_r=(0, 12, 0), body=(0, 17, 0), head=(0, -28, 0), jaw=(0, 52, 0), hand_r=(24, -66, 122), aim=(0.05, -0.25, 0.97), hand_l=(52, 46, 138), foot_l=(24, 6, 0, 0), foot_r=(-18, -6, 0, 0))),
        (0.40, dict(hips=(12, 2, -16), hips_r=(3, 13, 0), body=(-3, 18, 0), head=(4, -30, 4), jaw=(0, 58, 0), hand_r=(22, -67, 126), aim=(0.05, -0.28, 0.96), hand_l=(54, 44, 142), foot_l=(24, 6, 0, 0), foot_r=(-18, -6, 0, 0))),
        (0.47, dict(hips=(-4, 0, -6), hips_r=(0, -10, 0), body=(0, -16, 0), head=(0, -26, 0), jaw=(0, 8, 0), hand_r=(10, -58, 128), aim=(0.1, -0.3, 0.95), hand_l=(30, 12, 138), foot_l=(20, 6, 0, 0), foot_r=(-18, -6, 0, 0)), "fast"),
        (0.56, dict(hips=(-5, 0, -5), hips_r=(0, -12, 0), body=(0, -19, 0), head=(0, -30, 0), jaw=(0, 12, 0), hand_r=(8, -58, 130), aim=(0.1, -0.3, 0.95), hand_l=(28, 8, 132), foot_l=(20, 6, 0, 0), foot_r=(-18, -6, 0, 0))),
        (0.60, dict(hips=(4, 0, -18), hips_r=(0, 14, 0), body=(0, 20, 0), head=(0, 18, 0), jaw=(0, 2, 0), hand_r=(28, -48, 104), hand_l=(26, 10, 104), foot_l=(20, 5, 0, 0), foot_r=(-16, -5, 0, 0)), "fast"),
        (0.74, dict(hips=(0, 0, -8), hips_r=(0, -2, 0), body=(0, 2, 0), head=(0, -10, 0), jaw=(0, 16, 0), hand_r=(28, -44, 104), hand_l=(24, 12, 100), foot_l=(16, 4, 0, 0), foot_r=(-12, -4, 0, 0)), "out"),
        (1.0, {}),
    ]
    # It wants out again, and there is only one way.
    sleep = [
        (0.0, {}),
        (0.18, dict(hips=(4, 0, -22), hips_r=(0, 22, 0), body=(0, 26, 0), head=(0, 20, 0), jaw=(0, 6, 0), hand_r=(34, -40, 100), hand_l=(22, 8, 98), foot_l=(18, 8, 0, 0), foot_r=(-14, -8, 0, 0))),
        (0.34, dict(hips=(0, 3, -14), hips_r=(4, 6, 0), body=(5, 4, 8), head=(0, 6, -10), jaw=(0, 14, 0), hand_r=(26, -52, 112), hand_l=(22, 10, 108), foot_l=(18, 9, 0, 0), foot_r=(-14, -9, 0, 0))),
        (0.50, dict(hips=(-6, 0, 2), hips_r=(0, -16, 0), body=(0, -26, 0), head=(0, -34, 0), jaw=(0, 24, 0), hand_r=(4, -76, 150), aim=(0.0, -0.5, 0.87), hand_l=(4, 76, 150), foot_l=(14, 10, 4, 10), foot_r=(-12, -10, 4, 10))),
        (0.60, dict(hips=(12, 0, -20), hips_r=(0, 15, 0), body=(0, 19, 0), head=(0, -34, 0), jaw=(0, 64, 0), hand_r=(8, -84, 120), aim=(0.1, -0.7, 0.7), hand_l=(8, 84, 120), foot_l=(28, 10, 0, 0), foot_r=(-22, -10, 2, 18)), "fast"),
        (0.80, dict(hips=(12, 0, -21), hips_r=(0, 16, 0), body=(0, 19, 0), head=(0, -32, 4), jaw=(0, 58, 0), hand_r=(8, -82, 116), aim=(0.1, -0.7, 0.7), hand_l=(8, 82, 116), foot_l=(28, 10, 0, 0), foot_r=(-22, -10, 2, 18))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.25, dict(hips=(-8, 0, -4), hips_r=(4, -10, 8), body=(4, -14, 10), head=(8, -16, -12), jaw=(0, 24, 0), hand_r=(20, -46, 116), aim=(0.0, -0.2, 0.97), hand_l=(8, 48, 112), foot_r=(-16, -3, 0, 0)), "out"),
        (0.6, dict(hips=(-4, 0, -9), hips_r=(-2, 6, 0), body=(-2, 12, 0), foot_r=(-16, -3, 0, 0))),
        (1.0, {}),
    ]
    # Goes out from the top to the bottom.
    death = [
        (0.0, {}),
        (0.16, dict(hips=(-4, 0, 2), hips_r=(0, -12, 0), body=(0, -24, 0), head=(0, -40, 0), jaw=(0, 60, 0), hand_r=(8, -70, 140), aim=(0.2, -0.6, 0.77), hand_l=(8, 70, 146)), "out"),
        (0.42, dict(hips=(-8, 0, -52), hips_r=(0, 12, 0), body=(0, 10, 0), head=(0, -30, 0), jaw=(0, 44, 0), hand_r=(40, -56, 84), aim=(0.55, -0.7, 0.45), hand_l=(44, 50, 92), foot_l=(-34, 4, 0, 66), foot_r=(-40, -4, 0, 66)), "fast"),
        (0.60, dict(hips=(-10, 0, -54), hips_r=(0, 6, 0), body=(0, 4, 0), head=(0, -36, 10), jaw=(0, 54, 0), hand_r=(34, -60, 82), aim=(0.6, -0.78, 0.15), hand_l=(38, 54, 80), foot_l=(-34, 4, 0, 66), foot_r=(-40, -4, 0, 66))),
        (0.80, dict(hips=(18, 0, -80), hips_r=(0, 76, 0), body=(0, 12, 0), head=(0, -24, 24), jaw=(0, 50, 0), hand_r=(28, -64, 150), aim=(0.5, -0.86, 0.1), hand_l=(28, 60, 158), foot_l=(-50, 8, 2, 78), foot_r=(-54, -8, 2, 78), limp=(0.3,)), "fast"),
        (1.0, dict(hips=(18, 0, -83), hips_r=(0, 82, 0), body=(0, 8, 0), head=(0, -14, 32), jaw=(0, 40, 0), hand_r=(28, -64, 148), aim=(0.5, -0.86, 0.05), hand_l=(28, 60, 156), foot_l=(-50, 8, 2, 78), foot_r=(-54, -8, 2, 78), limp=(0.3,))),
    ]
    tear = [
        (0.0, {}),
        (0.22, dict(hips=(-2, 0, -4), hips_r=(0, -6, 0), body=(0, -6, 0), head=(0, 4, 0), hand_l=(18, 10, 176))),
        (0.50, dict(hips=(-16, 0, -18), hips_r=(0, 28, 0), body=(0, 34, 0), head=(0, 16, 0), hand_l=(-10, 66, 120), hand_r=(38, -46, 100), foot_l=(24, 3, 0, -8), foot_r=(-16, -5, 0, 14))),
        (0.74, dict(hips=(-16, 0, -19), hips_r=(0, 29, 0), body=(0, 35, 0), head=(0, 18, 0), jaw=(0, 14, 0), hand_l=(-10, 68, 122), hand_r=(38, -46, 100), foot_l=(24, 3, 0, -8), foot_r=(-16, -5, 0, 14))),
        (1.0, {}),
    ]

    def choke(self, stance, t):
        """Both hands at the throat, then at the door of the stove. Whatever he says is smoke."""
        fade = ease(min(1.0, t / 0.08)) if t < 0.5 else ease(min(1.0, (1 - t) / 0.14))
        a, cough = math.tau * 2 * t, max(0.0, math.sin(math.tau * 6 * t)) ** 2
        held = plus(stance, hips=(5 * math.cos(a), 8 * math.sin(a), -14 - 6 * cough), hips_r=(6 * math.sin(a), 5 + 10 * cough, 0), body=(8 * math.sin(a - 0.5), 6 + 14 * cough, 8 * math.sin(a)), head=(14 * math.sin(a - 1.0), -18 + 26 * cough, 0), jaw=(0, 20 + 34 * cough, 0))
        held["hand_r"], held["aim"], held["hand_l"] = (40, -40, 106), (0.25, -0.15 + 0.1 * math.sin(a), 0.95), (24, 6, 142 - 26 * (0.5 + 0.5 * math.sin(a)))
        held["foot_l"], held["foot_r"] = (18, 7, 0, 0), (-14, -7, 0, 0)
        return faded(stance, held, fade)

    def pose(self, action, t):
        if action == "Wake":
            return self.choke({**acting.DEFAULTS, **self.stance}, t)
        return super().pose(action, t)

    def idle(self, stance, t):
        b, look = 0.5 - 0.5 * math.cos(math.tau * t), bump(t, 0.40, 0.55, 0.85)
        return plus(stance, hips=(0, 2 * swing(t), -3 * b), hips_r=(1.5 * swing(t), 0, 0), body=(0, 4 * b, 2 * swing(t)), head=(4 * swing(t), -5 * b - 4 * look, -26 * look), jaw=(0, 8 * b + 10 * look, 0), hand_r=(0, 0, 2 * b), hand_l=(3 * swing(t), 0, 3 * b))

    def walk(self, stance, t):
        """The pole goes first, and the legs look for the ground like somebody in the dark."""
        step, rise = swing(t, 1, 0.25), abs(swing(t))
        feet = acting.walk_feet(t, 38, 24, (4, 1), (4, -1), 30)
        return {**plus(stance, hips=(4, 4 * swing(t), 6 * rise - 7), hips_r=(4 * swing(t), 4, 8 * step), body=(-3 * swing(t), 3, -9 * step), head=(-3 * swing(t), -5 + 5 * rise, 5 * step), jaw=(0, 4 * rise, 0),
                       hand_r=(12 * step, 0, 4 * rise), aim=(-0.10 * step, 0, 0), hand_l=(-18 * step, 2, 5)), **feet}


# The Choir

HEADINGS = (0.0, 120.0, 240.0)


def turned(degrees_, heading):
    """A rotation as the head would feel it that looks in another direction: +Y is always a nod."""
    around = acting.matrix((0, 0, heading))
    return around @ acting.matrix(degrees_) @ around.T


def three_heads(stage, world, pose):
    """head2, head3: as head, for those who look elsewhere. jaw2, jaw3: how far their mouths are open."""
    turn, at = world["body"]
    for k in (2, 3):
        name = f"head{k}"
        world[name] = (turn @ turned(pose[name], HEADINGS[k - 1]), at + turn @ (stage.rest[name] - stage.rest["body"]))
        base, origin = world[name]
        world[f"jaw{k}"] = (base @ turned((0, pose[f"jaw{k}"][0], 0), HEADINGS[k - 1]), origin + base @ (stage.rest[f"jaw{k}"] - stage.rest[name]))


def boys(heads=((0, 0, 0),) * 3, jaws=(0, 0, 0)):
    """The same channels for all three."""
    return dict(head=heads[0], head2=heads[1], head3=heads[2], jaw=(0, jaws[0], 0), jaw2=(jaws[1],), jaw3=(jaws[2],))


def all_boys(head, jaw):
    return boys((head,) * 3, (jaw,) * 3)


class Choir(acting.Actor):
    """Glides, because three who walk at the same time cannot agree on a step. The body is a robe, and the heads are everything.

    Attack screams in three directions. Cast is the breath that they take together. Sleep, Heft and Show are the three notes.
    """

    notes = ("Sleep", "Heft", "Show")
    speed = 190.0
    seconds = {**acting.Actor.seconds, "Attack": 1.7, "Cast": 2.6, "Walk": 1.1, "Death": 1.6, "Wake": 4.0, "Tear": 2.4, "Sleep": 0.95, "Heft": 0.95, "Show": 0.95, "Hit": 0.45}
    stance = dict(hips=(0, 0, 0), hips_r=(0, 0, 0), body=(0, 0, 0), hand_r=(34, -30, 92), hand_l=(34, 30, 92), foot_l=(3, 0, 0, 0), foot_r=(-3, 0, 0, 0), **boys())
    attack = [
        (0.0, {}),
        (0.30, dict(hips=(0, 0, -6), body=(0, -4, 0), hand_r=(18, -44, 120), hand_l=(18, 44, 120), **all_boys((0, -34, 0), 10))),
        (0.50, dict(hips=(0, 0, -9), body=(0, -5, 0), hand_r=(8, -48, 138), hand_l=(8, 48, 138), **all_boys((0, -46, 0), 20))),
        (0.60, dict(hips=(0, 0, 4), body=(0, 4, 0), hand_r=(30, -70, 108), hand_l=(30, 70, 108), **all_boys((0, 26, 0), 56)), "fast"),
        (0.78, dict(hips=(0, 0, 3), body=(0, 3, 0), hand_r=(28, -70, 104), hand_l=(28, 70, 104), **boys(((3, 24, 0), (-3, 27, 0), (3, 22, 0)), (52, 58, 50)))),
        (0.90, dict(hips=(0, 0, 0), **all_boys((0, 8, 0), 14))),
        (1.0, {}),
    ]
    cast = [
        (0.0, {}),
        (0.10, dict(hips=(0, 0, -8), body=(0, 5, 0), hand_r=(40, -22, 84), hand_l=(40, 22, 84), **all_boys((0, 18, 0), 4))),
        (0.40, dict(hips=(0, 0, 8), body=(0, -6, 0), hand_r=(8, -62, 128), hand_l=(8, 62, 128), **all_boys((0, -40, 0), 48))),
        (0.52, dict(hips=(0, 0, 11), body=(0, -8, 0), hand_r=(2, -64, 138), hand_l=(2, 64, 138), **all_boys((0, -48, 0), 30))),
        (0.60, dict(hips=(0, 0, -14), body=(0, 10, 0), hand_r=(46, -44, 66), hand_l=(46, 44, 66), **all_boys((0, 38, 0), 62)), "fast"),
        (0.76, dict(hips=(0, 0, -15), body=(0, 11, 0), hand_r=(44, -46, 62), hand_l=(44, 46, 62), **all_boys((0, 40, 0), 50)), "out"),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.25, dict(hips=(-6, 0, -3), hips_r=(3, -5, 4), body=(4, -8, 6), hand_r=(20, -44, 106), hand_l=(20, 44, 106), **boys(((10, -30, -12), (-12, 22, 10), (10, 26, 14)), (40, 20, 30))), "out"),
        (0.6, dict(hips=(-3, 0, -4), **boys(((-4, 10, 6), (6, -12, 0), (-4, -14, 0)), (10, 14, 8)))),
        (1.0, {}),
    ]
    # One after the other falls silent, and then there is nobody in the robe.
    death = [
        (0.0, {}),
        (0.14, dict(hips=(0, 0, 8), body=(0, -10, 0), hand_r=(6, -62, 140), hand_l=(6, 62, 140), **all_boys((0, -50, 0), 64)), "out"),
        (0.34, dict(hips=(0, 2, -10), body=(3, 2, 0), hand_r=(26, -46, 84), hand_l=(18, 56, 130), **boys(((8, 58, 0), (0, -46, 0), (0, -44, 0)), (20, 60, 60))), "fast"),
        (0.52, dict(hips=(0, 3, -26), body=(5, 6, 0), hand_r=(28, -42, 74), hand_l=(28, 46, 84), **boys(((10, 62, 0), (-8, 60, 0), (0, -50, 0)), (24, 24, 66))), "fast"),
        (0.72, dict(hips=(4, 4, -44), hips_r=(8, 14, 0), body=(6, 12, 0), hand_r=(34, -40, 70), hand_l=(34, 42, 70), foot_l=(-14, 2, 0, 40), foot_r=(-18, -2, 0, 40), **boys(((12, 64, 0), (-10, 64, 0), (10, 58, 0)), (26, 26, 24))), "fast"),
        (1.0, dict(hips=(5, 5, -48), hips_r=(10, 17, 0), body=(6, 14, 0), hand_r=(36, -40, 68), hand_l=(36, 42, 68), foot_l=(-14, 2, 0, 40), foot_r=(-18, -2, 0, 40), **boys(((13, 66, 0), (-11, 66, 0), (12, 62, 0)), (28, 28, 26)))),
    ]
    tear = [
        (0.0, {}),
        (0.20, dict(hips=(0, 0, 3), hand_r=(20, -40, 112), hand_l=(20, 40, 112), **all_boys((0, -14, 0), 4))),
        (0.50, dict(hips=(0, 0, -12), body=(0, 10, 0), hand_r=(-4, -60, 96), hand_l=(-4, 60, 96), **all_boys((0, 46, 0), 0))),
        (0.74, dict(hips=(0, 0, -13), body=(0, 11, 0), hand_r=(-4, -62, 98), hand_l=(-4, 62, 98), **all_boys((0, 49, 0), 0))),
        (1.0, {}),
    ]

    def sing(self, stance, t, who):
        """One note. One of them sings it at the top of his voice, the others hum, and the hands count."""
        loud, held = bump(t, 0.0, 0.38, 1.0), dict(stance)
        sway = 7 * math.sin(math.tau * t)
        held.update(boys(tuple((0 if k == who else sway, -44 * loud if k == who else 16 * loud, 0) for k in range(3)), tuple((64 if k == who else 12) * loud for k in range(3))))
        side = 1 if who % 2 else -1
        return plus(held, hips=(0, 0, 7 * loud), body=(2 * side * loud, 0, 0), hand_r=(-4 * loud, -20 * loud, (44 if side < 0 else 14) * loud), hand_l=(-4 * loud, 20 * loud, (44 if side > 0 else 14) * loud))

    def dizzy(self, stance, t):
        """None of them remembers who began."""
        fade = ease(min(1.0, t / 0.08)) if t < 0.5 else ease(min(1.0, (1 - t) / 0.14))
        a = math.tau * 3 * t
        held = dict(stance)
        held.update(boys(tuple((34 * math.cos(a + k * 2.1), 16 + 34 * math.sin(a + k * 2.1), 0) for k in range(3)), tuple(26 + 16 * math.sin(a + k) for k in range(3))))
        held = plus(held, hips=(6 * math.cos(a * 0.67), 7 * math.sin(a * 0.67), -10), hips_r=(5 * math.sin(a * 0.67), 5 * math.cos(a * 0.67), 0), body=(6 * math.sin(a * 0.67 - 0.6), 6 * math.cos(a * 0.67 - 0.6), 0))
        held["hand_r"], held["hand_l"] = (30, -38 - 6 * math.sin(a), 72), (30, 38 + 6 * math.sin(a), 72)
        return faded(stance, held, fade)

    def pose(self, action, t):
        stance = {**acting.DEFAULTS, **self.stance}
        if action == "Wake":
            return self.dizzy(stance, t)
        if action in self.notes:
            return self.sing(stance, t, self.notes.index(action))
        return super().pose(action, t)

    def idle(self, stance, t):
        b = 0.5 - 0.5 * math.cos(math.tau * t)
        held = plus(stance, hips=(0, 1.5 * swing(t), 2 * b), hand_r=(0, 0, 4 * b), hand_l=(0, 0, 4 * b))
        return plus(held, head=(3 * swing(t), -6 * b, 8 * swing(t)), head2=(3 * late(t, 0.3), 5 * late(t, 0.2), 8 * late(t, 0.1)), head3=(3 * late(t, 0.5), 5 * late(t, 0.6), 8 * late(t, 0.3)), jaw=(0, 8 * b, 0), jaw2=(4 * b,), jaw3=(6 * b,))

    def walk(self, stance, t):
        rise = 0.5 - 0.5 * math.cos(2 * math.tau * t)
        feet = acting.walk_feet(t, 15, 6, (0, 0), (0, 0), 18)
        held = plus(stance, hips=(2, 2.5 * swing(t), 3 * rise - 2), hips_r=(3 * swing(t), 5, 0), body=(-3 * swing(t), 3, 5 * swing(t)), hand_r=(4, -4, 6 + 5 * rise), hand_l=(4, 4, 6 + 5 * (1 - rise)))
        held = plus(held, head=(-5 * swing(t), -6, 0), head2=(-5 * late(t), 5 * swing(t, 2), 0), head3=(-5 * late(t, 0.2), -5 * swing(t, 2), 0), jaw=(0, 10 * rise, 0), jaw2=(8 * (1 - rise),), jaw3=(8 * rise,))
        return {**held, **feet}


# The Huntsman

class Huntsman(acting.Actor):
    """Sits very straight for somebody who stands. In the charge he remembers how the horse did it.

    Attack is the charge behind the spear. Cast blows the horn. Sleep sweeps the spear around him. Heft throws the traps.
    """

    speed = 320.0
    seconds = {**acting.Actor.seconds, "Attack": 1.9, "Cast": 2.0, "Walk": 0.8, "Death": 1.5, "Wake": 4.0, "Tear": 2.4, "Sleep": 1.6, "Heft": 1.5, "Hit": 0.4}
    stance = dict(hips=(0, 0, -7), hips_r=(0, 4, -18), body=(0, 7, -6), head=(0, -2, 18), jaw=(0, 0, 0), hand_r=(20, -44, 84), aim=(0.72, -0.10, 0.68), edge=(-0.68, 0, 0.72),
                  hand_l=(24, 34, 86), foot_l=(13, 2, 0, 0), foot_r=(-12, -3, 0, 0))
    low = dict(hand_r=(-16, -38, 92), aim=(0.99, 0.10, -0.06), edge=(0.06, 0, 0.99), hand_l=(34, 2, 92), grip=(0,), hold=(38,))
    thrust = dict(hand_r=(34, -28, 92), aim=(0.99, 0.12, -0.06), edge=(0.06, 0, 0.99), grip=(1,), hold=(30,))
    # Scrapes the ground like an animal, goes down behind the point, and then there are four beats of a gallop on two legs.
    attack = [
        (0.0, {}),
        (0.16, dict(hips=(-8, 0, -12), hips_r=(0, 10, -30), body=(0, 12, -14), head=(0, -18, 40), jaw=(0, 10, 0), **low, foot_l=(22, 3, 0, 0), foot_r=(-20, -4, 0, 0))),
        (0.27, dict(hips=(-12, 0, -14), hips_r=(0, 12, -32), body=(0, 14, -14), head=(0, 10, 40), jaw=(0, 20, 0), **low, foot_l=(4, 3, 14, 40), foot_r=(-20, -4, 0, 0))),
        (0.36, dict(hips=(-10, 0, -15), hips_r=(0, 12, -32), body=(0, 14, -14), head=(0, -20, 40), jaw=(0, 10, 0), **low, foot_l=(26, 3, 0, 0), foot_r=(-20, -4, 0, 0)), "fast"),
        (0.52, dict(hips=(-18, 0, -20), hips_r=(0, 18, -36), body=(0, 20, -16), head=(0, -26, 44), jaw=(0, 26, 0), **low, foot_l=(24, 3, 0, 0), foot_r=(-26, -4, 0, 10))),
        (0.60, dict(hips=(14, 0, -14), hips_r=(0, 24, -14), body=(0, 20, -6), head=(0, -36, 18), jaw=(0, 40, 0), **thrust, foot_l=(40, 3, 6, -10), foot_r=(-36, -3, 8, 60)), "fast"),
        (0.68, dict(hips=(14, 0, -6), hips_r=(0, 24, -14), body=(0, 20, -6), head=(0, -34, 18), jaw=(0, 30, 0), **thrust, foot_l=(-34, 3, 8, 60), foot_r=(40, -3, 8, -10))),
        (0.76, dict(hips=(14, 0, -14), hips_r=(0, 25, -14), body=(0, 20, -6), head=(0, -37, 18), jaw=(0, 40, 0), **thrust, foot_l=(40, 3, 8, -10), foot_r=(-36, -3, 8, 60))),
        (0.84, dict(hips=(14, 0, -6), hips_r=(0, 24, -14), body=(0, 20, -6), head=(0, -34, 18), jaw=(0, 30, 0), **thrust, foot_l=(-30, 3, 8, 50), foot_r=(36, -3, 4, -10))),
        (0.92, dict(hips=(4, 0, -14), hips_r=(0, 12, -18), body=(0, 12, -6), head=(0, -16, 18), hand_r=(28, -38, 88), aim=(0.90, 0, 0.40), edge=(-0.40, 0, 0.90), foot_l=(18, 2, 0, 0), foot_r=(-6, -3, 2, 14))),
        (1.0, {}),
    ]
    # Head back, horn up. Everybody who has ever heard it has run, and that is what it is for.
    cast = [
        (0.0, {}),
        (0.24, dict(hips=(-4, 0, -9), hips_r=(0, -4, -8), body=(0, -6, 0), head=(0, -4, 8), jaw=(0, 20, 0), hand_l=(44, 12, 138), hand_r=(14, -50, 92), aim=(0.3, -0.35, 0.88), edge=(-0.88, 0, 0.3))),
        (0.42, dict(hips=(-6, 0, -7), hips_r=(0, -10, -6), body=(0, -14, 4), head=(0, -16, 2), jaw=(0, 26, 0), hand_l=(44, 6, 150), hand_r=(10, -56, 96), aim=(0.2, -0.45, 0.87), edge=(-0.87, 0, 0.2))),
        (0.60, dict(hips=(-2, 0, -5), hips_r=(0, -15, -4), body=(0, -20, 6), head=(0, -24, -2), jaw=(0, 30, 0), hand_l=(44, 4, 158), hand_r=(4, -62, 104), aim=(0.1, -0.55, 0.83), edge=(-0.83, 0, 0.1), foot_l=(18, 4, 0, 0), foot_r=(-16, -4, 0, 0)), "fast"),
        (0.80, dict(hips=(-2, 0, -6), hips_r=(0, -14, -4), body=(0, -19, 2), head=(0, -22, 2), jaw=(0, 28, 0), hand_l=(44, 4, 156), hand_r=(4, -62, 102), aim=(0.1, -0.55, 0.83), edge=(-0.83, 0, 0.1), foot_l=(18, 4, 0, 0), foot_r=(-16, -4, 0, 0))),
        (1.0, {}),
    ]
    # Once around, at the height of a knee.
    sleep = [
        (0.0, {}),
        (0.30, dict(hips=(-4, 0, -14), hips_r=(0, 6, -46), body=(0, 10, -40), head=(0, -8, 70), jaw=(0, 18, 0), hand_r=(-18, -44, 84), aim=(-0.60, -0.78, 0.0), edge=(0, 0, 1), hand_l=(28, -12, 92), foot_l=(18, 8, 0, 0), foot_r=(-16, -8, 0, 0))),
        (0.50, dict(hips=(-5, 0, -18), hips_r=(0, 8, -52), body=(0, 12, -46), head=(0, -10, 80), jaw=(0, 26, 0), hand_r=(-22, -42, 82), aim=(-0.74, -0.66, 0.0), edge=(0, 0, 1), hand_l=(28, -14, 92), foot_l=(18, 8, 0, 0), foot_r=(-16, -8, 0, 0))),
        (0.60, dict(hips=(4, 0, -22), hips_r=(0, 12, 10), body=(0, 14, 16), head=(0, -18, 0), jaw=(0, 38, 0), hand_r=(46, -12, 74), aim=(0.90, 0.40, -0.10), edge=(0.1, 0, 1), hand_l=(-4, 48, 92), foot_l=(20, 8, 0, 0), foot_r=(-18, -8, 2, 16)), "fast"),
        (0.72, dict(hips=(2, 0, -20), hips_r=(0, 10, 46), body=(0, 12, 46), head=(0, -14, -50), jaw=(0, 26, 0), hand_r=(28, 22, 78), aim=(0.0, 1.0, 0.0), edge=(0, 0, 1), hand_l=(-20, 42, 96), foot_l=(20, 8, 0, 0), foot_r=(-18, -8, 3, 24)), "out"),
        (0.88, dict(hips=(0, 0, -12), hips_r=(0, 6, 4), body=(0, 8, 4), head=(0, -6, 0), hand_r=(28, -26, 84), aim=(0.9, 0.1, 0.4), edge=(-0.4, 0, 0.9), foot_l=(16, 4, 0, 0), foot_r=(-14, -4, 0, 6))),
        (1.0, {}),
    ]
    # From under the coat, underhand, as one feeds an animal.
    heft = [
        (0.0, {}),
        (0.28, dict(hips=(-6, 0, -12), hips_r=(0, 6, 22), body=(0, 8, 28), head=(0, -8, -44), hand_l=(-26, 42, 74), hand_r=(28, -44, 92), foot_l=(-8, 4, 0, 0), foot_r=(14, -4, 0, 0))),
        (0.48, dict(hips=(-9, 0, -15), hips_r=(0, 9, 28), body=(0, 12, 36), head=(0, -12, -56), jaw=(0, 16, 0), hand_l=(-36, 40, 78), hand_r=(30, -42, 96), foot_l=(-10, 4, 0, 0), foot_r=(14, -4, 0, 0))),
        (0.60, dict(hips=(10, 0, -10), hips_r=(0, 2, -18), body=(0, 2, -24), head=(0, -12, 34), jaw=(0, 26, 0), hand_l=(62, 24, 124), hand_r=(0, -56, 88), foot_l=(24, 4, 0, 0), foot_r=(-10, -4, 2, 20)), "fast"),
        (0.76, dict(hips=(9, 0, -9), hips_r=(0, 0, -20), body=(0, -2, -26), head=(0, -6, 36), hand_l=(58, 20, 138), hand_r=(0, -56, 88), foot_l=(24, 4, 0, 0), foot_r=(-10, -4, 2, 20)), "out"),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.25, dict(hips=(-8, 0, -4), hips_r=(4, -8, -6), body=(4, -12, 6), head=(10, -24, 0), jaw=(0, 30, 0), hand_r=(10, -50, 92), aim=(0.6, -0.4, 0.7), hand_l=(12, 46, 98), foot_r=(-18, -4, 0, 0)), "out"),
        (0.6, dict(hips=(-5, 0, -10), hips_r=(-2, 8, -14), body=(-2, 12, -4), foot_r=(-18, -4, 0, 0))),
        (1.0, {}),
    ]
    # The forelegs first, as horses do.
    death = [
        (0.0, {}),
        (0.16, dict(hips=(-6, 0, 2), hips_r=(0, -18, 0), body=(0, -22, 0), head=(0, -38, 0), jaw=(0, 44, 0), hand_r=(6, -66, 130), aim=(0.2, -0.6, 0.77), hand_l=(8, 66, 132), foot_l=(14, 4, 6, 0)), "out"),
        (0.40, dict(hips=(6, 0, -42), hips_r=(0, 22, 0), body=(0, 18, 0), head=(0, 22, 0), jaw=(0, 20, 0), hand_r=(46, -48, 76), aim=(0.7, -0.7, 0.1), hand_l=(46, 48, 76), foot_l=(-22, 4, 0, 62), foot_r=(-28, -4, 0, 62)), "fast"),
        (0.54, dict(hips=(4, 0, -42), hips_r=(0, 12, 0), body=(0, 8, 0), head=(0, -34, 10), jaw=(0, 44, 0), hand_r=(44, -50, 74), aim=(0.7, -0.7, 0.05), hand_l=(44, 50, 74), foot_l=(-22, 4, 0, 62), foot_r=(-28, -4, 0, 62)), "out"),
        (0.76, dict(hips=(8, -22, -58), hips_r=(-74, 20, -10), body=(-6, 10, 0), head=(-10, 16, -14), jaw=(0, 30, 0), hand_r=(44, -40, 104), aim=(0.9, -0.3, 0.3), hand_l=(40, 40, 92), foot_l=(20, 8, 4, 0), foot_r=(0, -2, 2, 0), limp=(1,)), "fast"),
        (1.0, dict(hips=(8, -24, -60), hips_r=(-82, 20, -12), body=(-6, 8, 0), head=(-12, 20, -18), jaw=(0, 24, 0), hand_r=(44, -38, 102), aim=(0.9, -0.3, 0.3), hand_l=(38, 42, 88), foot_l=(14, 6, 2, 0), foot_r=(-4, -2, 0, 0), limp=(1,))),
    ]
    tear = [
        (0.0, {}),
        (0.22, dict(hips=(-2, 0, -5), hips_r=(0, -6, 0), body=(0, -8, 0), head=(0, -10, 0), hand_l=(36, 22, 118), aim=(0.1, -0.1, 0.99), edge=(-0.99, 0, 0.1))),
        (0.50, dict(hips=(-16, 0, -18), hips_r=(0, 24, 0), body=(0, 28, 0), head=(0, 26, 0), hand_l=(8, 20, 96), hand_r=(34, -50, 104), aim=(-0.1, -0.1, 0.99), edge=(-0.99, 0, 0.1), foot_l=(24, 3, 0, 0), foot_r=(-18, -5, 0, 12))),
        (0.74, dict(hips=(-16, 0, -19), hips_r=(0, 25, 0), body=(0, 29, 0), head=(0, 30, 0), hand_l=(8, 20, 96), hand_r=(34, -50, 104), aim=(-0.1, -0.1, 0.99), edge=(-0.99, 0, 0.1), foot_l=(24, 3, 0, 0), foot_r=(-18, -5, 0, 12))),
        (1.0, {}),
    ]

    def caught(self, stance, t):
        """One leg does not come along. He pulls, he bites at it, and he pulls again."""
        fade = ease(min(1.0, t / 0.05)) if t < 0.5 else ease(min(1.0, (1 - t) / 0.12))
        pull, a = abs(math.sin(math.tau * 2.5 * t)) ** 0.7, math.tau * 2 * t
        held = plus(stance, hips=(-26 * pull, 6 * math.sin(a), -12 - 10 * (1 - pull)), hips_r=(6 * math.sin(a), 44 - 46 * pull, 14), body=(6 * math.sin(a), 26 - 34 * pull, 10), head=(20 * math.sin(a * 2.5), 18 - 44 * pull, -12), jaw=(0, 12 + 34 * pull, 0))
        held["hand_l"], held["hand_r"], held["aim"], held["edge"] = (40, 22, 60 + 26 * pull), (10, -56, 92), (0.35, -0.45, 0.82), (-0.82, 0, 0.35)
        held["foot_l"], held["foot_r"] = (24, 2, 0, 0), (-22 - 5 * pull, -6, 0, 0)
        return faded(stance, held, fade)

    def pose(self, action, t):
        if action == "Wake":
            return self.caught({**acting.DEFAULTS, **self.stance}, t)
        return super().pose(action, t)

    def idle(self, stance, t):
        b, toss = 0.5 - 0.5 * math.cos(math.tau * t), bump(t, 0.50, 0.58, 0.72)
        return plus(stance, hips=(0, 1.5 * swing(t), -2 * b), body=(0, 3 * b, 2 * swing(t)), head=(5 * toss, -4 * b - 20 * toss, -14 * swing(t)), jaw=(0, 5 * b + 18 * toss, 0), hand_r=(0, 0, 2 * b), hand_l=(0, 0, 2.5 * b))

    def walk(self, stance, t):
        """A trot. The saddle is the only thing that is used to it."""
        step, bounce = swing(t, 1, 0.25), abs(swing(t))
        feet = acting.walk_feet(t, 32, 22, (3, 1), (3, -1), 36)
        return {**plus(stance, hips=(4, 3 * swing(t), 9 * bounce - 6), hips_r=(4 * swing(t), 8, 14 + 10 * step), body=(-3 * swing(t), 6, 2 - 12 * step), head=(0, -10 + 10 * bounce, -14 + 6 * step), jaw=(0, 8 * bounce, 0),
                       hand_r=(8 * step, 0, 5 * bounce), hand_l=(-10 * step, 0, 6 * bounce)), **feet}


# The trap

def snap(stage, world, pose):
    """jaws: 0 lies open, 1 is shut."""
    turn, at = world["body"]
    for side, name in ((1, "jaw_l"), (-1, "jaw_r")):
        world[name] = (turn @ acting.matrix((side * 84 * pose["jaws"][0], 0, 0)), at + turn @ (stage.rest[name] - stage.rest["body"]))


class JawTrap(acting.Actor):
    """Attack and Death shut it, and Death leaves it so."""

    stance = dict(jaws=(0,))
    hit = [(0.0, {}), (0.3, dict(jaws=(0.06,)), "out"), (1.0, {})]
    attack = cast = [(0.0, {}), (0.12, dict(jaws=(1,)), "fast"), (0.18, dict(jaws=(0.9,))), (0.24, dict(jaws=(1,))), (0.8, dict(jaws=(1,))), (1.0, {})]
    death = [(0.0, {}), (0.16, dict(jaws=(1,)), "fast"), (0.24, dict(jaws=(0.88,))), (0.32, dict(jaws=(1,))), (1.0, dict(jaws=(1,)))]

    def idle(self, stance, t):
        return stance

    walk = idle


CLIPS = {"Wake": (120, False), "Tear": (72, False), "Attack": (40, False), "Death": (45, False)}
MORE = {"lamplighter": {**CLIPS, "Cast": (80, False), "Sleep": (60, False)},
        "choir": {**CLIPS, "Cast": (60, False), **dict.fromkeys(("Sleep", "Heft", "Show"), (28, False)), "Death": (48, False)},
        "huntsman": {**CLIPS, "Cast": (50, False), "Sleep": (40, False), "Heft": (40, False)}}
ACTORS = dict(lamplighter=Lamplighter, choir=Choir, huntsman=Huntsman, jawtrap=JawTrap)
