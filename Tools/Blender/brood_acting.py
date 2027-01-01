"""Performances of the enemies of the Red Ford, with the machinery of acting.py. Registered by animations.py."""

import math

import numpy as np

import acting
from acting import bump, ease, plus, swing


class Drowned(acting.Actor):
    """What monster_acting.py builds on. Heavy with water. Both hands come up slowly, and when they close they do not let go."""

    speed = 120.0
    seconds = {**acting.Actor.seconds, "Attack": 1.5, "Cast": 1.5, "Walk": 0.95}
    stance = dict(hips=(-2, 0, -4), hips_r=(0, 7, 3), body=(3, 15, 0), head=(-5, -13, 6), jaw=(0, 2, 0), hand_r=(25, -25, 72), hand_l=(18, 30, 62), foot_l=(7, 2, 0, 0), foot_r=(-7, -1, 0, 0))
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
    seconds = {**acting.Actor.seconds, "Walk": 0.45, "Attack": 0.8, "Attack2": 0.85, "Cast": 0.8}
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
    # Up on its hind fingers, and then everything that has a nail comes down
    attack2 = [
        (0.0, {}),
        (0.14, dict(hips=(4, 0, -7), hips_r=(0, 8, 0), head=(0, 8, 0), jaw=(0, -2, 0), tail=(0, -10, 0))),
        (0.42, dict(hips=(-8, 0, 9), hips_r=(0, -44, 0), head=(0, 22, 0), jaw=(0, 34, 0), tail=(0, 34, 0), **steps(front=(-2, 10, 50), second=(6, 12, 36), third=(-3, 3, 0)))),
        (0.53, dict(hips=(-9, 0, 11), hips_r=(0, -50, 0), head=(0, 26, 12), jaw=(0, 40, 0), tail=(0, 40, 0), **steps(front=(-4, 14, 56), second=(4, 15, 42), third=(-3, 3, 0)))),
        (0.60, dict(hips=(15, 0, -9), hips_r=(0, 18, 0), head=(0, 4, 0), jaw=(0, 30, 0), tail=(0, -22, 0), **steps(front=(21, -12, 0), second=(26, -8, 0), third=(8, 0, 0), back=(4, 0, 0))), "fast"),
        (0.70, dict(hips=(14, 0, -12), hips_r=(0, 20, 0), head=(0, 12, 0), jaw=(0, -6, 0), tail=(0, 6, 0), **steps(front=(20, -12, 0), second=(25, -8, 0), third=(8, 0, 0), back=(4, 0, 0))), "out"),
        (0.84, dict(hips=(6, 0, -2), hips_r=(0, 4, 0), head=(0, -6, 0), jaw=(0, 10, 0), **steps(front=(9, -4, 8), second=(14, -4, 0), third=(5, 0, 5), back=(2, 0, 0)))),
        (1.0, {}),
    ]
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

    def pose(self, action, t):
        if action == "Attack2":
            return acting.blend(self.attack2, {**acting.DEFAULTS, **self.stance}, t)
        return super().pose(action, t)

    def idle(self, stance, t):
        listen, twitch = bump(t, 0.2, 0.3, 0.6), bump(t, 0.62, 0.68, 0.8)
        result = plus(stance, hips=(0, 0, 0.8 * swing(t, 3)), hips_r=(0, 2 * swing(t), 4 * twitch), head=(18 * listen, -4 * listen, 14 * twitch), jaw=(0, 5 * abs(swing(t, 4)), 0), tail=(0, 3 * swing(t, 3), 0))
        result["step_1l"] = (4 * listen, 0, 13 * listen)
        result["step_1r"] = (5 * twitch, 0, 11 * twitch)
        return result

    def walk(self, stance, t):
        return {**plus(stance, hips=(0, 1.2 * swing(t), 1.8 * abs(swing(t, 1, 0.1))), hips_r=(3 * swing(t), 4, 4 * swing(t, 1, 0.25)), head=(0, -5, -4 * swing(t, 1, 0.25)), jaw=(0, 8, 0), tail=(0, 5 * swing(t, 2), 0)), **crawl(t, 11, 10)}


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


MORE = {"broodling": {"Attack2": (18, False)}}
ACTORS = dict(broodling=Broodling, egg=Egg)
