"""Performances of the mini bosses of the open land, with the machinery of acting.py. Registered by animations.py.

Next to the usual clips they have Wake, in which they are dazed by their own trick, and Tear, a bow.
"""

import math

import numpy as np

import acting
from acting import bump, ease, plus, swing


def late(t, by=0.1):
    """A swing that follows behind another one, and is at rest when the clip begins."""
    return swing(t, 1, by) - swing(0, 1, by)


# The Bellringer

def ring(stage, world, pose):
    """The bell swings on its beam, and the clapper arrives late. bell: to his left and to the back, in degrees, and how far it has come down."""
    turn, at = world["body"]
    roll, pitch, fall = pose["bell"]
    hung = at + turn @ (stage.rest["bell"] - stage.rest["body"])
    spin = turn @ acting.matrix((roll, pitch, 0))
    if fall > 0:
        # Off the beam and onto his back, mouth down
        down = np.array([at[0] + 24.0, at[1], 109.0])
        hung = hung * (1 - fall) + down * fall
        spin = acting.matrix((roll, pitch, 0))
    world["bell"] = (spin, hung)
    world["clapper"] = (spin @ acting.matrix(pose["clap"]), hung + spin @ (stage.rest["clapper"] - stage.rest["bell"]))


class Bellringer(acting.Actor):
    """Everything he does, he does for the bell. Between two tolls he only walks it from one grave to the next."""

    speed = 205.0
    seconds = {**acting.Actor.seconds, "Attack": 1.6, "Cast": 4.0, "Walk": 0.95, "Death": 1.5, "Wake": 4.0, "Tear": 2.4, "Hit": 0.5}
    stance = dict(hips=(0, 0, -5), hips_r=(0, 2, 0), body=(0, 2, 0), head=(0, -4, 0), jaw=(0, 0, 0), hand_r=(34, -42, 40), hand_l=(32, 42, 42), foot_l=(6, 2, 0, 0), foot_r=(-6, -2, 0, 0), bell=(0, 0, 0), clap=(0, 0, 0))
    # Both fists, with the whole bell behind them.
    attack = [
        (0.0, {}),
        (0.28, dict(hips=(-8, 0, -2), hips_r=(0, -12, 0), body=(0, -22, 0), head=(0, 10, 0), jaw=(0, 20, 0), hand_r=(18, -40, 150), hand_l=(18, 40, 150), bell=(0, 26, 0), clap=(0, 16, 0))),
        (0.50, dict(hips=(-13, 0, 2), hips_r=(0, -16, 0), body=(0, -28, 0), head=(0, 14, 0), jaw=(0, 30, 0), hand_r=(4, -32, 172), hand_l=(4, 32, 172), bell=(0, 38, 0), clap=(0, 24, 0), foot_l=(12, 3, 8, -16))),
        (0.60, dict(hips=(20, 0, -22), hips_r=(0, 20, 0), body=(0, 26, 0), head=(0, -34, 0), jaw=(0, 34, 0), hand_r=(74, -24, 34), hand_l=(74, 24, 34), bell=(0, -34, 0), clap=(0, -26, 0), foot_l=(28, 3, 0, 0), foot_r=(-14, -3, 2, 24)), "fast"),
        (0.72, dict(hips=(22, 0, -27), hips_r=(0, 22, 0), body=(0, 30, 0), head=(0, -38, 0), jaw=(0, 20, 0), hand_r=(70, -24, 28), hand_l=(70, 24, 28), bell=(0, 18, 0), clap=(0, 30, 0), foot_l=(28, 3, 0, 0), foot_r=(-14, -3, 3, 28)), "out"),
        (0.86, dict(hips=(10, 0, -14), hips_r=(0, 12, 0), body=(0, 14, 0), head=(0, -18, 0), hand_r=(52, -36, 36), hand_l=(52, 36, 36), bell=(0, -8, 0), clap=(0, -12, 0), foot_l=(22, 3, 0, 0), foot_r=(-10, -3, 0, 8))),
        (1.0, {}),
    ]
    # Three swings, each higher than the last. On the third the bell stays in the air, and so does he.
    cast = [
        (0.0, {}),
        (0.05, dict(hips=(0, 3, -9), hips_r=(-5, 4, 0), body=(-6, 4, 0), hand_r=(26, -36, 50), hand_l=(26, 36, 50), bell=(-16, 0, 0), clap=(-8, 0, 0))),
        (0.125, dict(hips=(0, -8, -5), hips_r=(8, 2, 0), body=(10, 2, 0), head=(-10, -6, 0), hand_r=(18, -48, 56), hand_l=(28, 38, 58), bell=(34, 0, 0), clap=(20, 0, 0))),
        (0.19, dict(hips=(0, 0, -12), hips_r=(0, 6, 0), body=(0, 8, 0), head=(0, -8, 0), hand_r=(26, -38, 50), hand_l=(26, 38, 50), bell=(0, 0, 0), clap=(-26, 0, 0)), "fast"),
        (0.2625, dict(hips=(0, 9, -5), hips_r=(-11, 2, 0), body=(-14, 2, 0), head=(14, -8, 0), hand_r=(28, -38, 60), hand_l=(16, 50, 58), bell=(-56, 0, 0), clap=(-28, 0, 0)), "out"),
        (0.335, dict(hips=(0, 0, -15), hips_r=(0, 9, 0), body=(0, 11, 0), head=(0, -10, 0), hand_r=(28, -36, 46), hand_l=(28, 36, 46), bell=(0, 0, 0), clap=(34, 0, 0)), "fast"),
        (0.40, dict(hips=(0, -13, -4), hips_r=(15, 0, 0), body=(20, -2, 0), head=(-20, -16, 0), jaw=(0, 18, 0), hand_r=(8, -58, 62), hand_l=(22, 44, 92), foot_l=(6, 8, 15, 8), bell=(98, 0, 0), clap=(30, 0, 0)), "out"),
        (0.50, dict(hips=(0, -14, -3), hips_r=(17, 0, 0), body=(22, -3, 0), head=(-22, -20, 0), jaw=(0, 24, 0), hand_r=(6, -60, 64), hand_l=(20, 46, 98), foot_l=(6, 9, 19, 10), bell=(110, 0, 0), clap=(18, 0, 0))),
        (0.56, dict(hips=(0, -13, -4), hips_r=(15, 0, 0), body=(20, -2, 0), head=(-20, -18, 0), jaw=(0, 24, 0), hand_r=(8, -58, 62), hand_l=(22, 44, 94), foot_l=(6, 8, 14, 8), bell=(96, 0, 0), clap=(12, 0, 0))),
        (0.60, dict(hips=(4, 4, -19), hips_r=(-4, 14, 0), body=(-6, 16, 0), head=(4, -6, 0), jaw=(0, 34, 0), hand_r=(36, -40, 30), hand_l=(36, 42, 30), bell=(-22, 0, 0), clap=(44, 0, 0)), "fast"),
        (0.67, dict(hips=(3, 3, -15), hips_r=(3, 10, 0), body=(5, 12, 0), head=(-4, -8, 0), jaw=(0, 30, 0), hand_r=(34, -42, 34), hand_l=(34, 42, 34), bell=(34, 0, 0), clap=(-40, 0, 0))),
        (0.75, dict(hips=(1, -2, -12), hips_r=(-2, 7, 0), body=(-3, 8, 0), head=(3, -6, 0), bell=(-20, 0, 0), clap=(26, 0, 0))),
        (0.84, dict(hips=(0, 1, -9), hips_r=(1, 4, 0), body=(1, 4, 0), bell=(10, 0, 0), clap=(-12, 0, 0))),
        (0.93, dict(bell=(-4, 0, 0), clap=(5, 0, 0))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.25, dict(hips=(-7, 0, -6), hips_r=(5, -6, 6), body=(6, -8, 8), head=(10, -14, -10), jaw=(0, 26, 0), hand_r=(24, -50, 56), hand_l=(24, 50, 58), bell=(16, 12, 0), clap=(-12, -14, 0)), "out"),
        (0.6, dict(hips=(-4, 0, -8), hips_r=(-2, 3, 2), body=(-2, 4, 2), bell=(-9, -5, 0), clap=(8, 6, 0))),
        (1.0, {}),
    ]
    # His knees give way, and the bell comes down on what is left: a turtle with its head out.
    death = [
        (0.0, {}),
        (0.16, dict(hips=(-4, 0, -2), hips_r=(0, -8, 0), body=(0, -12, 0), head=(0, -24, 0), jaw=(0, 40, 0), hand_r=(10, -60, 96), hand_l=(10, 60, 96), bell=(0, 18, 0), clap=(0, 20, 0)), "out"),
        (0.38, dict(hips=(-16, 0, -38), hips_r=(0, 26, 0), body=(0, 10, 0), head=(0, -30, 0), jaw=(0, 30, 0), hand_r=(44, -52, 76), hand_l=(44, 52, 76), foot_l=(-26, 4, 2, 50), foot_r=(-30, -4, 2, 50), bell=(0, -10, 0.1), clap=(0, 0, 0)), "fast"),
        (0.52, dict(hips=(-26, 0, -47), hips_r=(0, 46, 0), body=(0, 6, 0), head=(0, -22, 0), jaw=(0, 44, 0), hand_r=(38, -62, 118), hand_l=(38, 62, 118), foot_l=(-62, 8, 3, 74), foot_r=(-66, -8, 3, 74), bell=(0, 0, 1), limp=(0.3,)), "fast"),
        (0.60, dict(hips=(-26, 0, -46), hips_r=(0, 44, 0), body=(0, 2, 0), head=(0, -40, 0), jaw=(0, 50, 0), hand_r=(30, -66, 126), hand_l=(30, 66, 126), foot_l=(-64, 10, 10, 80), foot_r=(-68, -10, 10, 80), bell=(10, 6, 1), limp=(0.3,)), "out"),
        (0.74, dict(hips=(-26, 0, -48), hips_r=(0, 48, 0), body=(0, 6, 0), head=(0, -4, 12), jaw=(0, 24, 0), hand_r=(36, -64, 120), hand_l=(36, 64, 120), foot_l=(-66, 12, 1, 78), foot_r=(-70, -12, 1, 78), bell=(-5, -3, 1), limp=(0.3,))),
        (0.88, dict(hips=(-26, 0, -48), hips_r=(0, 48, 0), body=(0, 6, 0), head=(10, 4, 20), jaw=(0, 30, 0), hand_r=(36, -64, 120), hand_l=(36, 64, 120), foot_l=(-66, 12, 1, 78), foot_r=(-70, -12, 1, 78), bell=(2, 1, 1), limp=(0.3,))),
        (1.0, dict(hips=(-26, 0, -48), hips_r=(0, 48, 0), body=(0, 6, 0), head=(12, 4, 22), jaw=(0, 32, 0), hand_r=(36, -64, 120), hand_l=(36, 64, 120), foot_l=(-66, 12, 1, 78), foot_r=(-70, -12, 1, 78), bell=(0, 0, 1), limp=(0.3,))),
    ]
    tear = [
        (0.0, {}),
        (0.20, dict(hips=(-2, 0, -3), hips_r=(0, -6, 0), body=(0, -8, 0), head=(0, 4, 0), hand_r=(38, -30, 92), hand_l=(10, 52, 70))),
        (0.50, dict(hips=(-12, 0, -16), hips_r=(0, 20, 0), body=(0, 24, 0), head=(0, 12, 0), hand_r=(44, 2, 74), hand_l=(-22, 56, 84), foot_l=(18, 2, 0, 0), foot_r=(-16, -4, 0, 10), bell=(0, -30, 0), clap=(0, -20, 0))),
        (0.74, dict(hips=(-12, 0, -17), hips_r=(0, 21, 0), body=(0, 25, 0), head=(0, 14, 0), hand_r=(44, 2, 72), hand_l=(-22, 56, 86), foot_l=(18, 2, 0, 0), foot_r=(-16, -4, 0, 10), bell=(0, -26, 0), clap=(0, 16, 0))),
        (1.0, {}),
    ]

    def wake(self, stance, t):
        """Hands over the candles, and the whole world goes round."""
        fade = bump(t, 0.0, 0.10, 1.0) if t < 0.10 else 1.0 if t < 0.86 else ease((1.0 - t) / 0.14)
        a = math.tau * 3 * t
        held = plus(stance, hips=(7 * math.cos(a), 9 * math.sin(a), -12), hips_r=(8 * math.sin(a), 10 * math.cos(a), 0), body=(9 * math.sin(a - 0.6), 6 + 9 * math.cos(a - 0.6), 10 * math.sin(a * 0.5)),
                    head=(20 * math.sin(a - 1.2), 14 * math.cos(a - 1.2), 0), jaw=(0, 26, 0), foot_l=(0, 6, 0, 0), foot_r=(0, -6, 0, 0), bell=(26 * math.sin(a * 2), 12 * math.cos(a), 0), clap=(-34 * math.sin(a * 2 + 0.8), 0, 0))
        held["hand_r"], held["hand_l"] = (44, -25, 130), (44, 25, 130)
        return {name: tuple(p + (q - p) * fade for p, q in zip(stance[name], held[name])) for name in stance}

    def pose(self, action, t):
        if action == "Wake":
            return self.wake({**acting.DEFAULTS, **self.stance}, t)
        return super().pose(action, t)

    def idle(self, stance, t):
        b = 0.5 - 0.5 * math.cos(math.tau * t)
        look = bump(t, 0.45, 0.58, 0.85)
        return plus(stance, hips=(0, 2.5 * swing(t), -3 * b), hips_r=(2 * swing(t), 0, 0), body=(0, 4 * b, 2 * swing(t)), head=(10 * look, -5 * b, 22 * look), jaw=(0, 8 * b, 0), hand_r=(0, 0, 3 * b), hand_l=(0, 0, 3 * b),
                    bell=(7 * swing(t), 0, 0), clap=(-9 * late(t), 0, 0))

    def walk(self, stance, t):
        """From one leg to the other, and the bell goes the other way."""
        step, thump = swing(t, 1, 0.25), max(0.0, 1 - ((t * 2) % 1.0) * 4)
        feet = acting.walk_feet(t, 27, 15, (2, 3), (2, -3), 24)
        return {**plus(stance, hips=(2, 8 * swing(t), 4 * abs(swing(t)) - 5 * thump - 3), hips_r=(8 * swing(t), 3, 9 * step), body=(-5 * swing(t), 3 + 3 * thump, -11 * step), head=(-3 * swing(t), -4 + 4 * thump, 5 * step), jaw=(0, 6 * thump, 0),
                       hand_r=(16 * step, 0, 3), hand_l=(-16 * step, 0, 3), bell=(-17 * swing(t), 0, 0), clap=(16 * swing(t, 1, -0.1), 0, 0)), **feet}


# The Tax Collector

def carry(stage, world, pose):
    """The strongbox is where the pose says, seen from his right hand, with its chain in between. hat: from his head into his left hand, 0 to 1."""
    rest = stage.rest
    turn, at = world["palm_r"]
    way = world["body"][0] @ (np.array(pose["box"], float))
    still = rest["box"] - rest["palm_r"]
    spin = acting.align(still, way)
    for name in ("link1", "link2", "box"):
        part = np.linalg.norm(rest[name] - rest["palm_r"]) / np.linalg.norm(still)
        world[name] = (spin, at + way * part)
    lift = pose["hat"][0]
    base, top = world["head"]
    home = top + base @ (rest["hat"] - rest["head"])
    palm, hand = world["palm_l"]
    held = hand + world["body"][0] @ np.array([10.0, 0.0, 2.0])
    world["hat"] = (base @ acting.matrix((0, 70 * lift, -40 * lift)), home * (1 - lift) + held * lift)


def around(turns, high, far=34.0):
    """The box on its way around his head."""
    a = math.tau * turns
    return (far * math.cos(a), far * math.sin(a), high)


class TaxCollector(acting.Actor):
    """On tiptoe, as if the ground cost money. Only the belly moves without permission."""

    speed = 430.0
    seconds = {**acting.Actor.seconds, "Attack": 1.3, "Cast": 1.75, "Walk": 0.5, "Death": 1.5, "Wake": 2.6, "Tear": 1.5, "Hit": 0.4}
    stance = dict(hips=(0, 0, -5), hips_r=(0, 4, -8), body=(0, 4, -6), head=(0, -6, 12), jaw=(0, 0, 0), hand_r=(26, -36, 58), hand_l=(24, 24, 72), foot_l=(6, 1, 1, 10), foot_r=(-5, -1, 1, 14), box=(3, -2, -32), hat=(0,))
    # Everything that has fingers goes forward.
    attack = [
        (0.0, {}),
        (0.30, dict(hips=(-9, 0, -12), hips_r=(0, -8, 14), body=(0, -12, 16), head=(0, 6, -24), jaw=(0, 20, 0), hand_r=(-16, -44, 92), hand_l=(6, 30, 96), box=(-26, -6, -14), foot_l=(8, 2, 0, 0), foot_r=(-14, -2, 0, 0))),
        (0.48, dict(hips=(-12, 0, -14), hips_r=(0, -11, 18), body=(0, -15, 20), head=(0, 8, -30), jaw=(0, 26, 0), hand_r=(-22, -42, 104), hand_l=(4, 30, 102), box=(-28, -8, 8), foot_l=(10, 2, 6, -18), foot_r=(-16, -2, 0, 0))),
        (0.60, dict(hips=(24, 0, -15), hips_r=(0, 28, -18), body=(0, 26, -14), head=(0, -34, 24), jaw=(0, 34, 0), hand_r=(64, -16, 98), hand_l=(66, 16, 92), box=(30, -2, 6), foot_l=(32, 3, 0, 0), foot_r=(-16, -2, 4, 40)), "fast"),
        (0.74, dict(hips=(26, 0, -18), hips_r=(0, 30, -20), body=(0, 28, -16), head=(0, -36, 26), jaw=(0, 24, 0), hand_r=(62, -16, 94), hand_l=(62, 18, 88), box=(24, -2, -20), foot_l=(32, 3, 0, 0), foot_r=(-16, -2, 5, 44)), "out"),
        (0.88, dict(hips=(10, 0, -11), hips_r=(0, 14, -12), body=(0, 12, -8), head=(0, -16, 16), hand_r=(40, -30, 72), hand_l=(36, 24, 78), box=(6, -2, -31), foot_l=(20, 2, 0, 0), foot_r=(-8, -2, 2, 20))),
        (1.0, {}),
    ]
    # Two rounds over the hat for everybody to see, and one at the height of the knees.
    cast = [
        (0.0, {}),
        *[(0.10 + 0.045 * i, dict(hips=(4 * math.cos(math.tau * i / 5), 4 * math.sin(math.tau * i / 5), -8), hips_r=(6 * math.sin(math.tau * i / 5), 4, 0), body=(0, -4, 0), head=(0, -6, 0), jaw=(0, 16, 0), hand_r=(8, -16, 152), hand_l=(12, 44, 88), box=around(i / 5, 6 - 1.2 * i), foot_l=(8, 5, 0, 0), foot_r=(-8, -5, 0, 0))) for i in range(10)],
        *[(0.56 + 0.05 * i, dict(hips=(0, 0, -17), hips_r=(0, 12, 360 * 0 + 0), body=(0, 14, 24 * math.sin(math.tau * i / 5)), head=(0, -16, 0), jaw=(0, 30, 0), hand_r=(34 * math.cos(math.tau * i / 5), 34 * math.sin(math.tau * i / 5) - 8, 76), hand_l=(2, 46, 92), box=around(i / 5, -14, 50), foot_l=(14, 8, 0, 0), foot_r=(-14, -8, 0, 0))) for i in range(6)],
        (0.90, dict(hips=(0, 0, -10), hips_r=(0, 6, -4), body=(0, 8, 0), hand_r=(28, -34, 64), box=(8, 10, -30), foot_l=(10, 3, 0, 0), foot_r=(-9, -3, 0, 6))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.24, dict(hips=(-8, 0, 3), hips_r=(6, -14, 12), body=(6, -16, 10), head=(10, -18, -12), jaw=(0, 34, 0), hand_r=(10, -48, 82), hand_l=(12, 44, 88), box=(-10, -12, -26), foot_l=(8, 1, 8, 20)), "out"),
        (0.6, dict(hips=(-3, 0, -8), hips_r=(-3, 6, 4), body=(-3, 8, 2), box=(8, 4, -30))),
        (1.0, {}),
    ]
    # Onto his back, like a beetle. The legs go on collecting for a moment.
    death = [
        (0.0, {}),
        (0.14, dict(hips=(-4, 0, 6), hips_r=(0, -18, 0), body=(0, -14, 0), head=(0, -20, 0), jaw=(0, 44, 0), hand_r=(6, -60, 108), hand_l=(6, 60, 108), box=(0, -20, 22), foot_l=(6, 3, 6, 20), foot_r=(-4, -3, 6, 20)), "out"),
        (0.36, dict(hips=(-22, 0, -14), hips_r=(0, -84, 6), body=(0, -6, 0), head=(0, 14, 0), jaw=(0, 40, 0), hand_r=(0, -66, 96), hand_l=(0, 66, 96), box=(16, -26, -4), foot_l=(10, 6, 2, 0), foot_r=(6, -6, 2, 0), limp=(1,), hat=(0.4,)), "fast"),
        *[(0.42 + 0.06 * i, dict(hips=(-24, 0, -18), hips_r=(6 * (-1) ** i, -88, 6), body=(0, -2, 0), head=(0, 24, 10 * (-1) ** i), jaw=(0, 24, 0), hand_r=(4, -62, 90), hand_l=(4, 62, 90), box=(6, -30, -4), foot_l=(28 * (i % 2), 6, 20 * (i % 2), 0), foot_r=(28 * ((i + 1) % 2), -6, 20 * ((i + 1) % 2), 0), limp=(1,), hat=(1,))) for i in range(7)],
        (0.90, dict(hips=(-24, 0, -19), hips_r=(0, -88, 8), body=(0, 0, 0), head=(0, 20, 16), jaw=(0, 30, 0), hand_r=(4, -62, 88), hand_l=(4, 62, 88), box=(4, -30, -4), foot_l=(2, 10, 2, 0), foot_r=(6, -12, 4, 0), limp=(1,), hat=(1,))),
        (1.0, dict(hips=(-24, 0, -19), hips_r=(0, -88, 8), body=(0, 0, 0), head=(0, 20, 18), jaw=(0, 30, 0), hand_r=(4, -62, 88), hand_l=(4, 62, 88), box=(4, -30, -4), foot_l=(0, 12, 0, 0), foot_r=(4, -14, 2, 0), limp=(1,), hat=(1,))),
    ]
    # The hat comes off, the nose goes down to the knees, and nobody is thanked.
    tear = [
        (0.0, {}),
        (0.18, dict(hips=(-2, 0, -3), hips_r=(0, -4, 0), body=(0, -6, 0), head=(0, 2, 0), hand_l=(14, 12, 146), hat=(0,))),
        (0.26, dict(hips=(-2, 0, -2), hips_r=(0, -5, 0), body=(0, -7, 0), head=(0, 0, 0), hand_l=(16, 20, 152), hat=(1,))),
        (0.50, dict(hips=(-14, 0, -12), hips_r=(0, 34, 0), body=(0, 34, 0), head=(0, 18, 0), hand_l=(18, 66, 96), hand_r=(-16, -44, 84), box=(-8, -4, -31), foot_l=(20, 2, 0, -10), foot_r=(-14, -4, 0, 20), hat=(1,))),
        (0.72, dict(hips=(-14, 0, -13), hips_r=(0, 36, 0), body=(0, 36, 0), head=(0, 22, 0), jaw=(0, 20, 0), hand_l=(30, 62, 96), hand_r=(-16, -44, 84), box=(-8, -4, -31), foot_l=(20, 2, 0, -10), foot_r=(-14, -4, 0, 20), hat=(1,))),
        (0.88, dict(hips=(-4, 0, -6), hips_r=(0, 4, 0), body=(0, 2, 0), head=(0, -4, 0), hand_l=(14, 14, 146), hat=(1,))),
        (0.94, dict(hips=(-2, 0, -5), hips_r=(0, 2, -4), body=(0, 2, -2), head=(0, -4, 6), hand_l=(18, 20, 120), hat=(0,))),
        (1.0, {}),
    ]
    # On his face, with the rest of him rocking on the belly.
    wake = [
        (0.0, {}),
        (0.10, dict(hips=(16, 0, -14), hips_r=(0, 74, 0), body=(0, 8, 0), head=(0, -40, 0), jaw=(0, 40, 0), hand_r=(28, -52, 128), hand_l=(28, 52, 128), box=(26, -18, 4), foot_l=(-22, 4, 12, 70), foot_r=(-26, -4, 16, 70), limp=(0.7,)), "fast"),
        *[(0.18 + 0.075 * i, dict(hips=(20, 0, -19), hips_r=(4 * (-1) ** i, 82 + 6 * (-1) ** i, 0), body=(0, 2, 0), head=(0, -30 - 14 * (i % 2), 12 * (-1) ** i), jaw=(0, 14 + 20 * (i % 2), 0), hand_r=(24, -54, 124), hand_l=(24, 54, 124), box=(28, -16, 2), foot_l=(0, 4, 4 + 20 * (i % 2), 60), foot_r=(0, -4, 4 + 20 * ((i + 1) % 2), 60), limp=(1,))) for i in range(8)],
        (0.86, dict(hips=(6, 0, -20), hips_r=(0, 40, 0), body=(0, 20, 0), head=(0, -24, 0), hand_r=(40, -30, 60), hand_l=(40, 30, 60), box=(10, -6, -22), foot_l=(-4, 3, 0, 20), foot_r=(-14, -3, 2, 50))),
        (1.0, {}),
    ]

    def idle(self, stance, t):
        """Counts on his fingers, and counts again."""
        b, tick = 0.5 - 0.5 * math.cos(math.tau * t), swing(t, 4)
        return plus(stance, hips=(0, 1.5 * swing(t), -2 * b), body=(0, 3 * b, 2 * swing(t)), head=(6 * swing(t), 4 * b, 8 * swing(t)), jaw=(0, 7 * max(0, tick), 0), hand_r=(0, 0, 2 * b + 0.8 * tick), hand_l=(0, 0, 2 * b), box=(4 * swing(t), 3 * late(t), 0))

    def walk(self, stance, t):
        """All of him goes up and down, and every part at a time of its own."""
        step, bounce = swing(t, 1, 0.25), abs(swing(t))
        feet = acting.walk_feet(t, 30, 24, (3, 0), (3, 0), 46)
        return {**plus(stance, hips=(4, 4 * swing(t), 8 * bounce - 2), hips_r=(7 * swing(t), 14, 14 * step), body=(-6 * swing(t), 6, -18 * step), head=(-4 * swing(t), -14 + 5 * bounce, 8 * step), jaw=(0, 10 + 8 * bounce, 0),
                       hand_r=(20 * step, 0, 16), hand_l=(-10 * step, 0, 12), box=(-16 - 12 * step, -8 + 5 * swing(t), 6 + 10 * bounce)), **feet}


# The Newlyweds

class Bride(acting.Actor):
    """On the tips of her toes, one hand always in somebody else's. The head comes along when it is asked twice.

    Attack pulls the rope tight. Cast swings whoever is on it. Sleep is the waltz, Tear is the flight, Wake is being tied up.
    """

    speed = 340.0
    seconds = {**acting.Actor.seconds, "Attack": 1.65, "Cast": 2.2, "Walk": 0.67, "Death": 1.1, "Wake": 4.0, "Tear": 2.7, "Sleep": 2.4, "Hit": 0.4}
    stance = dict(hips=(0, 0, 1), hips_r=(0, 2, -8), body=(4, 2, -4), head=(-8, 4, 10), jaw=(0, 0, 0), hand_r=(20, -30, 66), hand_l=(14, 27, 70), foot_l=(5, 1, 2, 24), foot_r=(-5, -1, 2, 26))
    # To the throat, a breath, and back with all the weight that is left.
    attack = [
        (0.0, {}),
        (0.16, dict(hips=(5, 0, -4), hips_r=(0, 12, 0), body=(0, 10, 0), head=(0, -14, 0), hand_r=(17, -7, 108), hand_l=(17, 7, 104), foot_l=(14, 2, 0, 0), foot_r=(-9, -2, 0, 10))),
        (0.34, dict(hips=(-7, 0, -6), hips_r=(0, -12, 0), body=(0, -10, 0), head=(0, 18, 0), jaw=(0, 16, 0), hand_r=(24, -8, 104), hand_l=(24, 8, 100), foot_l=(16, 2, 0, 0), foot_r=(-9, -2, 0, 0))),
        (0.52, dict(hips=(-13, 0, -10), hips_r=(0, -20, 0), body=(0, -14, 0), head=(0, 26, 0), jaw=(0, 24, 0), hand_r=(30, -8, 102), hand_l=(30, 8, 98), foot_l=(18, 2, 0, -10), foot_r=(-9, -2, 0, 0))),
        (0.60, dict(hips=(-20, 0, -12), hips_r=(0, -32, 0), body=(0, -22, 0), head=(0, -16, 0), jaw=(0, 40, 0), hand_r=(6, -26, 118), hand_l=(6, 26, 116), foot_l=(18, 2, 2, -24), foot_r=(-12, -2, 0, 0)), "fast"),
        (0.72, dict(hips=(-18, 0, -13), hips_r=(0, -28, 0), body=(0, -18, 0), head=(0, -24, 0), jaw=(0, 30, 0), hand_r=(4, -32, 110), hand_l=(4, 32, 108), foot_l=(18, 2, 2, -20), foot_r=(-12, -2, 0, 0)), "out"),
        (0.88, dict(hips=(-4, 0, -5), hips_r=(0, -6, -4), body=(0, -4, -2), head=(-4, 4, 6), hand_r=(16, -30, 82), hand_l=(14, 28, 84), foot_l=(10, 1, 0, 8), foot_r=(-8, -1, 0, 12))),
        (1.0, {}),
    ]
    # Round and round over the head, leaning against what flies.
    cast = [
        (0.0, {}),
        (0.14, dict(hips=(-4, 0, -6), hips_r=(0, -6, 0), body=(0, -6, 0), hand_r=(34, -6, 100), hand_l=(34, 6, 98), foot_l=(8, 5, 0, 0), foot_r=(-8, -5, 0, 0))),
        *[(0.22 + 0.06 * i, dict(hips=(-7, 0, -8), hips_r=(0, -14, 0), body=(0, -10, 0), head=(0, 6, 0), jaw=(0, 20, 0), hand_r=(38, -6, 104 + 8 * (i % 2)), hand_l=(38, 6, 102 + 8 * (i % 2)), foot_l=(8, 6, 4 * (i % 2), 0), foot_r=(-8, -6, 4 * ((i + 1) % 2), 0))) for i in range(6)],
        (0.60, dict(hips=(10, 0, -8), hips_r=(0, 16, 0), body=(0, 18, 0), head=(0, -18, 0), jaw=(0, 36, 0), hand_r=(46, -12, 92), hand_l=(46, 12, 90), foot_l=(20, 3, 0, 0), foot_r=(-12, -3, 2, 26)), "fast"),
        (0.78, dict(hips=(8, 0, -8), hips_r=(0, 13, 0), body=(0, 14, 0), head=(0, -14, 0), jaw=(0, 20, 0), hand_r=(44, -12, 88), hand_l=(44, 12, 86), foot_l=(20, 3, 0, 0), foot_r=(-12, -3, 2, 24))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.24, dict(hips=(-8, 0, 0), hips_r=(8, -14, 14), body=(8, -18, 14), head=(20, -24, -18), jaw=(0, 30, 0), hand_r=(4, -40, 88), hand_l=(8, 38, 92), foot_r=(-13, -2, 1, 18)), "out"),
        (0.6, dict(hips=(-4, 0, -2), hips_r=(-4, 4, 4), body=(-4, 8, 4), head=(-18, 14, 12), hand_r=(14, -33, 72), hand_l=(12, 30, 74), foot_r=(-10, -2, 1, 20))),
        (1.0, {}),
    ]
    # One hand stays up, for somebody to take it.
    death = [
        (0.0, {}),
        (0.16, dict(hips=(-3, 0, 4), hips_r=(0, -14, 10), body=(0, -18, 8), head=(0, -30, 10), jaw=(0, 36, 0), hand_r=(4, -38, 92), hand_l=(12, 30, 116), limp=(0.6,)), "out"),
        (0.46, dict(hips=(-4, 2, -48), hips_r=(0, 16, 6), body=(0, 20, 0), head=(12, 20, 8), hand_r=(16, -30, 58), hand_l=(22, 26, 118), foot_l=(14, 8, 0, 0), foot_r=(-18, -10, 0, 50)), "fast"),
        (0.72, dict(hips=(-2, -12, -60), hips_r=(-70, 30, -12), body=(-8, 8, 0), head=(-14, 8, -16), hand_r=(28, -30, 84), hand_l=(20, 44, 120), foot_l=(10, 10, 4, 0), foot_r=(-8, -2, 2, 0), limp=(1,))),
        (1.0, dict(hips=(-2, -14, -62), hips_r=(-84, 30, -14), body=(-6, 6, 0), head=(-16, 10, -20), hand_r=(30, -28, 82), hand_l=(16, 50, 104), foot_l=(8, 8, 2, 0), foot_r=(-10, -2, 0, 0), limp=(1,))),
    ]
    # Out at the end of the rope, and then through the air with both arms open.
    tear = [
        (0.0, {}),
        (0.16, dict(hips=(6, 0, 0), hips_r=(0, 20, 0), body=(0, 10, 0), head=(0, -24, 0), hand_r=(34, -10, 104), hand_l=(34, 10, 104), limp=(1,))),
        (0.30, dict(hips=(0, 0, 8), hips_r=(0, -38, 0), body=(0, -12, 0), head=(0, 20, 0), jaw=(0, 20, 0), hand_r=(28, -10, 112), hand_l=(28, 10, 112), foot_l=(0, 2, 4, 0), foot_r=(0, -2, 8, 0), limp=(1,))),
        (0.52, dict(hips=(0, 0, 12), hips_r=(0, -58, 0), body=(0, -14, 0), head=(0, 24, 0), jaw=(0, 30, 0), hand_r=(24, -10, 116), hand_l=(24, 10, 116), foot_l=(4, 3, 4, 0), foot_r=(-4, -3, 10, 0), limp=(1,))),
        (0.60, dict(hips=(0, 0, 2), hips_r=(0, -78, 0), body=(0, -16, 0), head=(0, -14, 0), jaw=(0, 46, 0), hand_r=(2, -58, 112), hand_l=(2, 58, 112), foot_l=(0, 8, 0, 0), foot_r=(0, -8, 6, 0), limp=(1,)), "fast"),
        (0.82, dict(hips=(0, 0, -6), hips_r=(0, -72, 0), body=(0, -10, 0), head=(0, -18, 0), jaw=(0, 46, 0), hand_r=(6, -60, 104), hand_l=(6, 60, 104), foot_l=(6, 10, 4, 0), foot_r=(6, -10, 0, 0), limp=(1,))),
        (0.90, dict(hips=(0, 0, -24), hips_r=(0, -22, 0), body=(0, 8, 0), head=(0, 10, 0), jaw=(0, 20, 0), hand_r=(24, -42, 66), hand_l=(24, 42, 66), foot_l=(20, 5, 0, 0), foot_r=(8, -5, 0, 0), limp=(0.3,))),
        (1.0, {}),
    ]

    def waltz(self, stance, t):
        """One, two, three. The arms hold somebody who is two metres away."""
        beat, a = 0.5 - 0.5 * math.cos(math.tau * 6 * t), math.tau * 2 * t
        fade = min(1.0, t / 0.08, (1 - t) / 0.08)
        held = plus(stance, hips=(0, 3 * math.sin(a), 4 * beat - 3), hips_r=(7 * math.sin(a), -8, 0), body=(-5 * math.sin(a), -10, 0), head=(0, -8, 0), jaw=(0, 18, 0))
        held["hand_r"], held["hand_l"] = (36, -20, 92), (34, 30, 106)
        step = 12 * math.sin(math.tau * 3 * t)
        held["foot_l"], held["foot_r"] = (step, 3, 5 * max(0, math.cos(math.tau * 3 * t)), 24), (-step, -3, 5 * max(0, -math.cos(math.tau * 3 * t)), 24)
        return {name: tuple(p + (q - p) * max(0.0, fade) for p, q in zip(stance[name], held[name])) for name in stance}

    def tied(self, stance, t):
        """Arms at the sides, feet together, and nobody to lean on but each other."""
        fade = min(1.0, t / 0.05) if t < 0.5 else ease(min(1.0, (1 - t) / 0.12))
        a = math.tau * 3 * t
        held = plus(stance, hips=(5 * math.cos(a), 5 * math.sin(a), -3), hips_r=(10 * math.sin(a), 8 * math.cos(a), 0), body=(6 * math.sin(a - 0.5), 4, 14 * math.sin(a * 2)), head=(24 * math.sin(a - 1.0), 16 * math.cos(a - 1.0), 0), jaw=(0, 24, 0))
        held["hand_r"], held["hand_l"] = (2, -17, 64), (2, 17, 64)
        held["foot_l"], held["foot_r"] = (0, -5, 0, 0), (0, 5, 0, 0)
        return {name: tuple(p + (q - p) * max(0.0, fade) for p, q in zip(stance[name], held[name])) for name in stance}

    def pose(self, action, t):
        if action in ("Sleep", "Wake"):
            return (self.waltz if action == "Sleep" else self.tied)({**acting.DEFAULTS, **self.stance}, t)
        return super().pose(action, t)

    def idle(self, stance, t):
        b, look = 0.5 - 0.5 * math.cos(math.tau * t), bump(t, 0.5, 0.62, 0.85)
        return plus(stance, hips=(0, 3 * swing(t), 1.5 * b), hips_r=(3 * swing(t), 0, 7 * swing(t)), body=(-3 * late(t), 2 * b, 3 * late(t)), head=(8 * late(t, 0.2) + 10 * look, -8 * look, 0), jaw=(0, 6 * b, 0), hand_r=(0, 0, 2 * b), hand_l=(0, 2 * late(t), 3 * b))

    def walk(self, stance, t):
        """She glides. What is under the skirt has to hurry."""
        step, rise = swing(t, 1, 0.25), 0.5 - 0.5 * math.cos(2 * math.tau * t)
        feet = acting.walk_feet(t, 24, 9, (2, 0), (2, 0), 30)
        feet = {name: (x, y, z + 1, pitch * 0.5 + 16) for name, (x, y, z, pitch) in feet.items()}
        return {**plus(stance, hips=(3, 2 * swing(t), 2.5 * rise - 2), hips_r=(4 * swing(t), 9, 10 * step), body=(-4 * swing(t), 4, -9 * step), head=(-10 * late(t), -10, 4 * step), hand_r=(8 * step, 0, 8 + 3 * rise), hand_l=(-8 * step, 2, 12 + 3 * rise)), **feet}


class Groom(Bride):
    """Stiffer, and taller by a hat. He leads, or thinks so."""

    stance = {**Bride.stance, "hips": (0, 0, -1), "hips_r": (0, 3, 8), "body": (-4, 4, 4), "head": (9, 2, -10), "hand_r": (16, -31, 76), "hand_l": (20, 32, 72), "foot_l": (-5, 1, 1, 18), "foot_r": (6, -1, 1, 16)}


def raised(keys, by):
    """The same performance for somebody with longer legs: what the hands do, they do higher up."""
    lift = lambda p: (p[0] * 1.06, p[1] * 1.08, p[2] + by)
    return [(t, {name: lift(value) if name in ("hand_r", "hand_l") else value for name, value in channels.items()}, *kind) for t, channels, *kind in keys]


for _name in ("attack", "cast", "hit", "death", "tear"):
    setattr(Groom, _name, raised(getattr(Bride, _name), 9))


# The coffin

def lid(stage, world, pose):
    """lid: how far it has moved, and how it has turned."""
    turn, at = world["body"]
    x, y, z, roll, pitch, yaw = pose["lid"]
    world["lid"] = (turn @ acting.matrix((roll, pitch, yaw)), at + turn @ (stage.rest["lid"] - stage.rest["body"] + np.array([x, y, z], float)))


class Coffin(acting.Actor):
    """Keeps still until somebody asks. Death is the lid."""

    stance = dict(lid=(0, 0, 0, 0, 0, 0))
    hit = attack = cast = [(0.0, {}), (0.3, dict(lid=(0, 0, 1.5, 3, 0, 0)), "out"), (0.5, {}), (0.7, dict(lid=(0, 0, 1, -2, 0, 0))), (1.0, {})]
    death = [
        (0.0, {}),
        (0.12, dict(lid=(0, 0, 3, 5, 0, 0)), "out"),
        (0.42, dict(lid=(-10, 30, 44, -60, 6, 8)), "out"),
        (0.74, dict(lid=(-14, 62, -6, -118, 2, 12)), "fast"),
        (0.84, dict(lid=(-14, 66, -1, -108, 2, 12)), "out"),
        (1.0, dict(lid=(-14, 66, -6, -116, 2, 12))),
    ]

    def idle(self, stance, t):
        return stance

    walk = idle


CLIPS = {"Wake": (120, False), "Tear": (72, False)}
MORE = {"bellringer": {**CLIPS, "Cast": (80, False), "Attack": (36, False), "Death": (45, False)},
        "taxcollector": {**CLIPS, "Wake": (78, False), "Tear": (45, False), "Cast": (52, False), "Attack": (36, False), "Death": (45, False)},
        **dict.fromkeys(("bride", "groom"), {**CLIPS, "Tear": (81, False), "Sleep": (72, True), "Cast": (45, False), "Attack": (36, False)})}
ACTORS = dict(bellringer=Bellringer, taxcollector=TaxCollector, bride=Bride, groom=Groom, coffin=Coffin)
