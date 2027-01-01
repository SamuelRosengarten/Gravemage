"""Performances of the enemies of the Red Ford, with the machinery of acting.py. Registered by animations.py."""

import math

import numpy as np

import acting
from acting import bump, ease, plus, swing


class Drowned(acting.Actor):
    """Heavy with water. Both hands come up slowly, and when they close they do not let go."""

    speed = 120.0
    seconds = {**acting.Actor.seconds, "Attack": 1.5, "Cast": 1.5, "Walk": 0.95}
    stance = dict(hips=(-2, 0, -4), hips_r=(0, 7, 3), body=(3, 15, 0), head=(-5, -13, 6), jaw=(0, 2, 0), hand_r=(25, -25, 72), hand_l=(18, 30, 62), foot_l=(7, 2, 0, 0), foot_r=(-7, -1, 0, 0))
    # Lifts its arms wide like someone who wants to be carried, falls forward and shuts them.
    attack = [
        (0.0, {}),
        (0.24, dict(hips=(-6, 0, -2), hips_r=(0, -2, 0), body=(0, 2, 0), head=(0, -14, 0), jaw=(0, 4, 0), hand_r=(28, -44, 98), hand_l=(28, 44, 98))),
        (0.46, dict(hips=(-10, 0, 0), hips_r=(0, -8, 0), body=(0, -10, 0), head=(0, -12, -6), jaw=(0, 14, 0), hand_r=(22, -56, 122), hand_l=(22, 56, 122))),
        (0.54, dict(hips=(-11, 0, 0), hips_r=(0, -9, 0), body=(0, -12, 0), head=(0, -12, -8), jaw=(0, 18, 0), hand_r=(18, -57, 125), hand_l=(18, 57, 125))),
        (0.60, dict(hips=(20, 0, -10), hips_r=(0, 20, 0), body=(0, 22, 0), head=(0, -34, 0), jaw=(0, 22, 0), hand_r=(56, -20, 96), hand_l=(56, 20, 96), foot_l=(30, 2, 0, 0), foot_r=(-12, -1, 2, 20)), "fast"),
        (0.68, dict(hips=(20, 0, -11), hips_r=(0, 20, 0), body=(0, 20, 0), head=(0, -26, 0), jaw=(0, 2, 0), hand_r=(44, 9, 92), hand_l=(44, -7, 84), foot_l=(30, 2, 0, 0), foot_r=(-12, -1, 2, 20)), "out"),
        (0.82, dict(hips=(18, 0, -11), hips_r=(0, 18, 0), body=(0, 18, 0), head=(0, -22, 8), jaw=(0, 8, 0), hand_r=(42, 8, 90), hand_l=(42, -6, 82), foot_l=(30, 2, 0, 0), foot_r=(-12, -1, 2, 16))),
        (1.0, {}),
    ]
    # The belly heaves twice, then the river comes up.
    cast = [
        (0.0, {}),
        (0.16, dict(hips=(-4, 0, -8), hips_r=(0, 14, 0), body=(0, 26, 0), head=(0, 10, 0), jaw=(0, -6, 0), hand_r=(28, -14, 78), hand_l=(28, 14, 78))),
        (0.28, dict(hips=(-4, 0, -2), hips_r=(0, 2, 0), body=(0, 4, 0), head=(0, -8, 0), jaw=(0, 2, 0), hand_r=(28, -16, 84), hand_l=(28, 16, 84))),
        (0.38, dict(hips=(-5, 0, -9), hips_r=(0, 12, 0), body=(0, 26, 0), head=(0, 12, 0), jaw=(0, -6, 0), hand_r=(28, -13, 78), hand_l=(28, 13, 78))),
        (0.53, dict(hips=(-10, 0, 2), hips_r=(0, -12, 0), body=(0, -20, 0), head=(0, -24, 0), jaw=(0, 6, 0), hand_r=(8, -44, 84), hand_l=(8, 44, 84))),
        (0.60, dict(hips=(12, 0, -8), hips_r=(0, 20, 0), body=(0, 26, 0), head=(0, -32, 0), jaw=(0, 30, 0), hand_r=(-10, -50, 82), hand_l=(-10, 50, 82), foot_l=(20, 3, 0, 0), foot_r=(-9, -1, 0, 8)), "fast"),
        (0.80, dict(hips=(12, 0, -9), hips_r=(0, 20, 0), body=(0, 24, 4), head=(0, -28, 6), jaw=(0, 32, 0), hand_r=(-8, -48, 80), hand_l=(-8, 48, 80), foot_l=(20, 3, 0, 0), foot_r=(-9, -1, 0, 8))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.22, dict(hips=(-9, 0, -3), hips_r=(4, -10, 14), body=(6, -14, 18), head=(-14, -18, 20), jaw=(0, 20, 0), hand_r=(6, -46, 84), hand_l=(22, 42, 92), foot_r=(-15, -2, 0, 0)), "out"),
        (0.55, dict(hips=(-6, 0, -6), hips_r=(2, 2, 8), body=(4, 6, 10), head=(-8, 0, 12), jaw=(0, 8, 0), foot_r=(-15, -2, 0, 0))),
        (1.0, {}),
    ]
    death = [
        (0.0, {}),
        (0.14, dict(hips=(-6, 0, 3), hips_r=(0, -18, 8), body=(6, -26, 10), head=(-8, -32, 8), jaw=(0, 26, 0), hand_r=(4, -52, 104), hand_l=(8, 50, 108), limp=(0.5,)), "out"),
        (0.45, dict(hips=(-36, 0, -52), hips_r=(8, -84, 18), body=(0, 6, 0), head=(0, -12, 14), jaw=(0, 20, 0), hand_r=(6, -52, 112), hand_l=(8, 52, 106), foot_l=(14, 5, 12, 0), foot_r=(5, -5, 4, 0), limp=(1,))),
        (0.58, dict(hips=(-40, 0, -47), hips_r=(6, -74, 22), body=(0, -8, 0), head=(0, 12, 18), jaw=(0, 28, 0), hand_r=(2, -54, 100), hand_l=(4, 54, 96), foot_l=(6, 5, 4, 0), foot_r=(4, -6, 2, 0), limp=(1,))),
        (0.75, dict(hips=(-42, 0, -54), hips_r=(6, -87, 24), body=(0, 0, 4), head=(0, -2, 30), jaw=(0, 22, 0), hand_r=(0, -54, 88), hand_l=(0, 54, 84), foot_l=(3, 6, 0, 0), foot_r=(5, -6, 0, 0), limp=(1,))),
        (1.0, dict(hips=(-42, 0, -54), hips_r=(6, -87, 24), body=(0, 0, 4), head=(0, -2, 32), jaw=(0, 20, 0), hand_r=(0, -54, 86), hand_l=(0, 54, 82), foot_l=(3, 6, 0, 0), foot_r=(5, -6, 0, 0), limp=(1,))),
    ]

    def idle(self, stance, t):
        """Sways like weed in a slow current. Now and then the head falls over."""
        fall = bump(t, 0.35, 0.55, 0.95)
        return plus(stance, hips=(0, 2.2 * swing(t), -0.8 * (0.5 - 0.5 * math.cos(math.tau * t))), hips_r=(2.4 * swing(t), 0, 0), body=(2.5 * swing(t), 2 * (0.5 - 0.5 * math.cos(math.tau * t)), 3 * swing(t)),
                    head=(17 * fall, 4 * fall, -6 * fall), jaw=(0, 7 * fall, 0), hand_r=(2 * swing(t), 0, 2 * swing(t)), hand_l=(-2 * swing(t), 0, 2.5 * swing(t)))

    def walk(self, stance, t):
        """Drags the right foot. The belly goes first and the arms reach."""
        step = swing(t, 1, 0.25)
        feet = acting.walk_feet(t, 17, 7, (1, 1), (-2, -1), 14)
        x, y, z, pitch = feet["foot_r"]
        feet["foot_r"] = (x, y, z * 0.35, pitch * 0.5)
        return {**plus(stance, hips=(2, 3.5 * swing(t), 2.5 * abs(swing(t)) - 2.5), hips_r=(6 * swing(t), 3, 8 * step), body=(-3 * swing(t), 4, -7 * step), head=(-7 * swing(t), -5, 3 * step), jaw=(0, 5 * abs(step), 0),
                       hand_r=(8 + 5 * step, 2, 10 + 3 * swing(t)), hand_l=(10 - 5 * step, -2, 14 - 3 * swing(t))), **feet}


# Whatever runs on many legs

def many_legs(stage, world, pose):
    """Every leg stands on its tip, or folds under the body. See crawler_bones in brood.py."""
    model, (turn, at) = stage.model, world["hips"]
    curl, middle = pose["curl"][0], stage.rest["hips"]
    for name, tip in model.tips.items():
        leg, shin, foot = f"leg_{name}", f"shin_{name}", f"foot_{name}"
        tip = stage.rest[foot] = np.array(tip, float)
        out = stage.rest[leg] - middle
        out = acting.unit(np.array([out[0], out[1], 0.0]))
        planted = tip + np.array(pose[f"step_{name}"], float)
        # Like a dead spider: knees out, tips together under the belly
        folded = at + turn @ (out * np.linalg.norm(stage.rest[leg] - middle) * 0.9 + np.array([0, 0, -0.55 * middle[2]]))
        reach = stage.limb(world, leg, shin, foot, planted * (1 - curl) + folded * curl, turn @ (out * (0.5 + curl) + np.array([0.0, 0.0, 1.0])))
        world[foot] = (world[shin][0], reach)
    for side, sign in (("l", 1), ("r", -1)):
        if f"fang_{side}" in stage.rest:
            world[f"fang_{side}"] = (world["head"][0] @ acting.matrix((0, 0, sign * pose["fangs"][0])), stage.place(world, f"fang_{side}"))


LEGS = [f"{k}{side}" for k in range(1, 5) for side in "lr"]
STILL = {**{f"step_{leg}": (0, 0, 0) for leg in LEGS}, "curl": (0,), "fangs": (4,)}


def steps(only=None, **legs):
    """Channels for some legs: steps(front=(10, 0, 20)) moves both front legs. Y points outwards."""
    groups = dict(front="1", second="2", third="3", back="4", all="1234")
    result = {}
    for name, (x, y, z) in legs.items():
        for k in groups.get(name, name[1:2] if name[0] == "k" else ""):
            for side, sign in (("l", 1), ("r", -1)):
                result[f"step_{k}{side}"] = (x, y * sign, z)
    return result


def crawl(t, stride, lift, carry=0.6):
    """Two groups of four legs take turns, each leg a little after the one behind it."""
    result = {}
    for leg in LEGS:
        k, left = int(leg[0]), leg[1] == "l"
        s = (t + (0.5 if (k % 2 == 0) == left else 0.0) + 0.05 * k) % 1.0
        if s < carry:
            result[f"step_{leg}"] = (stride * (1 - 2 * s / carry), 0, 0)
        else:
            u = (s - carry) / (1 - carry)
            result[f"step_{leg}"] = (-stride + 2 * stride * ease(u), 0, lift * math.sin(math.pi * u))
    return result


class Broodling(acting.Actor):
    """Never still. Runs, stops, listens, runs."""

    speed = 430.0
    seconds = {**acting.Actor.seconds, "Walk": 0.45, "Attack": 0.8, "Cast": 0.8}
    stance = dict(STILL, hips=(0, 0, -2), jaw=(0, 2, 0))
    attack = [
        (0.0, {}),
        (0.40, dict(hips=(-9, 0, -8), hips_r=(0, -16, 0), head=(0, -12, 0), jaw=(0, 22, 0), tail=(0, 14, 0), **steps(front=(-6, 4, 22), second=(-4, 4, 0)))),
        (0.50, dict(hips=(-11, 0, -9), hips_r=(0, -18, 0), head=(0, -14, 0), jaw=(0, 30, 0), tail=(0, 16, 0), **steps(front=(-7, 5, 26), second=(-5, 4, 0)))),
        (0.60, dict(hips=(20, 0, 9), hips_r=(0, 14, 0), head=(0, -8, 0), jaw=(0, 34, 0), tail=(0, -18, 0), **steps(front=(22, -6, 12), second=(16, 0, 8), third=(8, 0, 6), back=(2, 0, 2))), "fast"),
        (0.72, dict(hips=(18, 0, -4), hips_r=(0, 10, 0), head=(0, 6, 0), jaw=(0, 4, 0), tail=(0, -8, 0), **steps(front=(18, -4, 0), second=(12, 0, 0), third=(7, 0, 0), back=(2, 0, 0))), "out"),
        (1.0, {}),
    ]
    cast = attack
    hit = [
        (0.0, {}),
        (0.25, dict(hips=(-8, 0, -6), hips_r=(10, -14, 12), head=(-10, -18, 14), jaw=(0, 26, 0), tail=(0, 16, 0), **steps(front=(-6, 6, 14))), "out"),
        (1.0, {}),
    ]
    # Turns over and folds up
    death = [
        (0.0, {}),
        (0.25, dict(hips=(-10, 0, 20), hips_r=(70, 0, 20), jaw=(0, 30, 0), curl=(0.3,)), "out"),
        (0.50, dict(hips=(-16, 0, -6), hips_r=(172, 0, 30), jaw=(0, 30, 0), curl=(0.7,)), "fast"),
        (0.62, dict(hips=(-17, 0, 1), hips_r=(166, 0, 32), jaw=(0, 20, 0), curl=(0.45,)), "out"),
        (1.0, dict(hips=(-18, 0, -5), hips_r=(176, 0, 34), jaw=(0, 24, 0), curl=(0.92,))),
    ]

    def idle(self, stance, t):
        listen, twitch = bump(t, 0.2, 0.3, 0.6), bump(t, 0.62, 0.68, 0.8)
        result = plus(stance, hips=(0, 0, 0.8 * swing(t, 3)), hips_r=(0, 2 * swing(t), 4 * twitch), head=(18 * listen, -4 * listen, 14 * twitch), jaw=(0, 5 * abs(swing(t, 4)), 0), tail=(0, 3 * swing(t, 3), 0))
        result["step_1l"] = (4 * listen, 0, 13 * listen)
        result["step_1r"] = (5 * twitch, 0, 11 * twitch)
        return result

    def walk(self, stance, t):
        return {**plus(stance, hips=(0, 1.2 * swing(t), 1.8 * abs(swing(t, 1, 0.1))), hips_r=(3 * swing(t), 4, 4 * swing(t, 1, 0.25)), head=(0, -5, -4 * swing(t, 1, 0.25)), jaw=(0, 8, 0), tail=(0, 5 * swing(t, 2), 0)), **crawl(t, 11, 10)}


class Broodmother(acting.Actor):
    """The belly is a weight that she drags behind her. The one in front is quick, the rest follows."""

    speed = 210.0
    seconds = {**acting.Actor.seconds, "Attack": 1.7, "Cast": 1.5, "Walk": 0.9, "Death": 1.6, "Wake": 2.4, "Sleep": 3.0}
    stance = dict(STILL, body=(0, 3, 0), head=(0, -3, 0), jaw=(0, 2, 0), hand_r=(112, -62, 148), hand_l=(118, 56, 156))
    # Lies over her eggs as the stage shows her: belly down, legs folded high, the head on the ground between the arms.
    asleep = dict(hips=(-6, 0, -76), hips_r=(0, 2, 0), body=(0, 58, 0), head=(0, 10, 12), jaw=(0, -4, 0), tail=(0, -6, 0), fangs=(0,), hand_r=(130, -46, 190), hand_l=(128, 52, 196),
                  **steps(front=(-22, -24, 0), second=(0, -8, 0), third=(0, -8, 0), back=(22, -22, 0)))
    # Gathers itself, and the two front legs come down together. Also what she jumps with.
    attack = [
        (0.0, {}),
        (0.28, dict(hips=(-26, 0, -34), hips_r=(0, -6, 0), body=(0, 12, 0), head=(0, -16, 0), jaw=(0, 8, 0), tail=(0, 8, 0), fangs=(18,), hand_r=(66, -82, 190), hand_l=(66, 82, 190), **steps(front=(-14, 0, 0)))),
        (0.46, dict(hips=(-36, 0, 2), hips_r=(0, -19, 0), body=(0, -12, 0), head=(0, -14, 0), jaw=(0, 22, 0), tail=(0, 15, 0), fangs=(34,), hand_r=(38, -110, 262), hand_l=(38, 110, 262), **steps(front=(-10, 14, 150), second=(-10, 0, 0)))),
        (0.54, dict(hips=(-38, 0, 6), hips_r=(0, -21, 0), body=(0, -15, 0), head=(0, -14, 0), jaw=(0, 26, 0), tail=(0, 16, 0), fangs=(38,), hand_r=(32, -112, 268), hand_l=(32, 112, 268), **steps(front=(-12, 18, 164), second=(-10, 0, 0)))),
        (0.60, dict(hips=(34, 0, -36), hips_r=(0, 12, 0), body=(0, 22, 0), head=(0, -26, 0), jaw=(0, 30, 0), tail=(0, -10, 0), fangs=(30,), hand_r=(142, -74, 128), hand_l=(142, 74, 128), **steps(front=(44, -22, 0), second=(10, 0, 0))), "fast"),
        (0.70, dict(hips=(32, 0, -38), hips_r=(0, 12, 0), body=(0, 20, 0), head=(0, -24, 0), jaw=(0, 16, 0), tail=(0, 7, 0), fangs=(14,), hand_r=(138, -74, 126), hand_l=(138, 74, 126), **steps(front=(44, -22, 0), second=(10, 0, 0))), "out"),
        (0.82, dict(hips=(24, 0, -26), hips_r=(0, 8, 0), body=(0, 14, 0), head=(0, -18, 0), jaw=(0, 8, 0), fangs=(8,), hand_r=(130, -70, 136), hand_l=(130, 70, 136), **steps(front=(40, -18, 0), second=(8, 0, 0)))),
        (1.0, {}),
    ]
    # Lifts the front one high, opens her, and lets all of them scream.
    cast = [
        (0.0, {}),
        (0.26, dict(hips=(-12, 0, -22), hips_r=(0, 5, 0), body=(0, 26, 0), head=(0, 14, 0), jaw=(0, -6, 0), tail=(0, -6, 0), fangs=(0,), hand_r=(92, -30, 176), hand_l=(92, 30, 176))),
        (0.48, dict(hips=(-18, 0, 12), hips_r=(0, -10, 0), body=(0, -20, 0), head=(0, -26, 0), jaw=(0, 20, 0), tail=(0, 12, 0), fangs=(26,), hand_r=(14, -124, 214), hand_l=(14, 124, 214))),
        (0.54, dict(hips=(-19, 0, 14), hips_r=(0, -11, 0), body=(0, -23, 0), head=(0, -28, 0), jaw=(0, 24, 0), tail=(0, 14, 0), fangs=(30,), hand_r=(8, -128, 220), hand_l=(8, 128, 220))),
        (0.60, dict(hips=(20, 0, -14), hips_r=(0, 8, 0), body=(0, 20, 0), head=(0, -30, 0), jaw=(0, 36, 0), tail=(0, -12, 0), fangs=(52,), hand_r=(36, -138, 170), hand_l=(36, 138, 170)), "fast"),
        (0.72, dict(hips=(20, 2, -12), hips_r=(0, 8, 2), body=(0, 18, 5), head=(0, -28, 7), jaw=(0, 38, 0), tail=(0, 4, 0), fangs=(56,), hand_r=(32, -140, 174), hand_l=(32, 140, 174)), "out"),
        (0.84, dict(hips=(16, -2, -10), hips_r=(0, 6, -2), body=(0, 15, -5), head=(0, -24, -7), jaw=(0, 30, 0), fangs=(44,), hand_r=(44, -130, 168), hand_l=(44, 130, 168))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.25, dict(hips=(-12, 3, -8), hips_r=(3, -5, 5), body=(4, -14, 12), head=(-8, -16, 16), jaw=(0, 24, 0), tail=(0, 8, 0), fangs=(30,), hand_r=(74, -100, 186), hand_l=(84, 96, 196)), "out"),
        (1.0, {}),
    ]
    # Rears up, all legs at once, and comes down dead. They fold over her last.
    death = [
        (0.0, {}),
        (0.18, dict(hips=(-26, 0, 20), hips_r=(6, -20, 6), body=(0, -26, 0), head=(0, -30, 0), jaw=(0, 38, 0), tail=(0, 18, 0), fangs=(56,), hand_r=(10, -130, 262), hand_l=(10, 130, 262), **steps(front=(-10, 30, 150), second=(0, 20, 60))), "out"),
        (0.40, dict(hips=(6, 10, -84), hips_r=(-12, 4, 10), body=(-10, 40, 0), head=(0, 6, 20), jaw=(0, 30, 0), tail=(0, -8, 0), fangs=(40,), hand_r=(128, -84, 150), hand_l=(128, 84, 150), curl=(0.04,), **steps(front=(20, 40, 0), second=(0, 40, 0), third=(0, 40, 0), back=(-10, 40, 0))), "fast"),
        (0.50, dict(hips=(4, 10, -74), hips_r=(-10, 2, 10), body=(-8, 34, 0), head=(0, 0, 22), jaw=(0, 30, 0), tail=(0, 5, 0), fangs=(36,), hand_r=(126, -84, 156), hand_l=(126, 84, 156), curl=(0.1,), **steps(front=(20, 40, 10), second=(0, 40, 20), third=(0, 40, 20), back=(-10, 40, 10))), "out"),
        (0.62, dict(hips=(4, 12, -88), hips_r=(-14, 4, 12), body=(-12, 52, 0), head=(0, 12, 26), jaw=(0, 26, 0), tail=(0, -4, 0), fangs=(30,), hand_r=(132, -76, 176), hand_l=(132, 80, 180), curl=(0.2,), **steps(all=(0, 34, 24)))),
        (1.0, dict(hips=(4, 12, -90), hips_r=(-15, 4, 12), body=(-14, 62, 0), head=(0, 18, 30), jaw=(0, 24, 0), tail=(0, -4, 0), fangs=(22,), hand_r=(130, -60, 206), hand_l=(130, 72, 206), curl=(0.55,), **steps(all=(0, 20, 60)))),
    ]
    wake = [
        (0.0, asleep),
        (0.14, {**asleep, "body": (0, 54, 0), "head": (0, -8, -10), "jaw": (0, 10, 0), "fangs": (12,)}),
        (0.30, {**asleep, "hips": (-6, 0, -66), "body": (0, 40, 8), "head": (0, -24, 10), "jaw": (0, 16, 0), "fangs": (20,), "hand_r": (122, -70, 168), "hand_l": (128, 60, 180)}),
        (0.50, dict(hips=(-10, 0, -20), hips_r=(0, -4, 0), body=(0, 16, 0), head=(0, -18, 0), jaw=(0, 12, 0), tail=(0, 10, 0), fangs=(18,), hand_r=(92, -96, 170), hand_l=(92, 96, 170), **steps(front=(-10, -8, 30), third=(0, 0, 18)))),
        (0.66, dict(hips=(-20, 0, 14), hips_r=(0, -12, 0), body=(0, -22, 0), head=(0, -28, 0), jaw=(0, 30, 0), tail=(0, 14, 0), fangs=(46,), hand_r=(10, -128, 226), hand_l=(10, 128, 226), **steps(front=(0, 20, 70)))),
        (0.84, dict(hips=(-16, 0, 10), hips_r=(0, -9, 0), body=(0, -18, 4), head=(0, -30, 6), jaw=(0, 38, 0), tail=(0, 10, 0), fangs=(54,), hand_r=(18, -130, 220), hand_l=(18, 130, 220), **steps(front=(4, 20, 60)))),
        (1.0, {}),
    ]

    def pose(self, action, t):
        if action == "Sleep":
            breath = 0.5 - 0.5 * math.cos(math.tau * t)
            return plus({**acting.DEFAULTS, **self.stance, **self.asleep}, hips=(0, 0, 3 * breath), tail=(0, 2.5 * breath, 0), head=(0, -2 * breath, 0))
        return super().pose(action, t)

    def idle(self, stance, t):
        b, look = 0.5 - 0.5 * math.cos(math.tau * t), bump(t, 0.45, 0.58, 0.85)
        result = plus(stance, hips=(0, 3 * swing(t), -5 * b), hips_r=(1.2 * swing(t), 0, 0), body=(0, 4 * b, 5 * swing(t)), head=(13 * look, -3 * b, 12 * look), jaw=(0, 7 * b, 0), tail=(0, 3 * swing(t, 2), 2.5 * swing(t)),
                      fangs=(10 * look + 5 * abs(swing(t, 3)),), hand_r=(6 * swing(t), 0, 8 * b), hand_l=(-6 * swing(t), 0, 7 * b))
        tap = bump(t, 0.10, 0.18, 0.30)
        result["step_1r"] = (8 * tap, 0, 34 * tap)
        return result

    def walk(self, stance, t):
        return {**plus(stance, hips=(0, 5 * swing(t), 6 * abs(swing(t, 1, 0.1)) - 6), hips_r=(2.5 * swing(t), 2, 3.5 * swing(t, 1, 0.25)), body=(0, 8 + 3 * swing(t, 2), -5 * swing(t, 1, 0.25)), head=(0, -9 - 3 * swing(t, 2), 3 * swing(t, 1, 0.25)),
                       jaw=(0, 8, 0), tail=(0, 3.5 * swing(t, 2, 0.3), 5 * swing(t, 1, 0.5)), fangs=(8,), hand_r=(12 * swing(t), 0, 10), hand_l=(-12 * swing(t), 0, 10)), **crawl(t, 46, 42)}


class Egg(acting.Actor):
    """Beats like a heart. Cast is the hatching, Hit the blow that it takes."""

    stance = {}
    seconds = {**acting.Actor.seconds, "Death": 0.5}
    cast = attack = [
        (0.0, {}), (0.15, dict(hips_r=(5, 0, 0), head=(-9, 0, 0))), (0.28, dict(hips_r=(-6, 0, 0), head=(10, 0, 0))), (0.40, dict(hips_r=(7, 4, 0), head=(-13, 0, 0))),
        (0.52, dict(hips_r=(-7, 0, 0), head=(14, -8, 0))), (0.60, dict(hips_r=(0, 4, 0), head=(0, 26, 0)), "fast"), (1.0, {}),
    ]
    hit = [(0.0, {}), (0.25, dict(hips_r=(0, -9, 0), head=(0, -16, 0)), "out"), (0.55, dict(hips_r=(0, 4, 0), head=(0, 8, 0))), (1.0, {})]
    death = [(0.0, {}), (0.3, dict(hips_r=(8, -14, 0), head=(0, -34, 0)), "out"), (1.0, dict(hips=(0, 0, -6), hips_r=(10, -30, 0), head=(0, -58, 20)))]

    def idle(self, stance, t):
        beat = bump(t, 0.02, 0.1, 0.24) + 0.6 * bump(t, 0.24, 0.32, 0.46) + bump(t, 0.52, 0.6, 0.74) + 0.6 * bump(t, 0.74, 0.82, 0.96)
        return plus(stance, hips_r=(1.5 * beat, 0, 0), head=(5 * beat * swing(t), 4 * beat, 0))

    walk = idle


class Oathbound(acting.Hollow):
    """The old performance of the Oathbroken in a body with the proportions of a man: longer legs, higher shoulders, a smaller head."""

    OLD, NEW = (0, 46, 84, 127, 200), (0, 66, 110, 140, 225)

    def pose(self, action, t):
        pose = super().pose(action, t)
        for name in ("hand_r", "hand_l"):
            x, y, z = pose[name]
            pose[name] = (x * 1.08, y * 1.02, float(np.interp(z, self.OLD, self.NEW)))
        for name in ("foot_l", "foot_r"):
            x, y, z, pitch = pose[name]
            pose[name] = (x * 1.3, y, z * 1.25, pitch)
        pose["hips"] = tuple(a * b for a, b in zip(pose["hips"], (1.3, 1.2, 1.42)))
        return pose


ACTORS = dict(oathbound=Oathbound, drowned=Drowned, broodling=Broodling, egg=Egg, broodmother=Broodmother)
