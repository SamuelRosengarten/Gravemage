"""Performances of the five great ones, with the machinery of acting.py. Registered by animations.py.

They have all the time in the world: a wind-up that is read from across the clearing, a breath at the top of it, a blow in a
tenth of a second at acting's 0.60, and then the weight of it, which has to be lifted again. Sleep and Wake begin in the same pose.
"""

import math

import numpy as np

import acting
from acting import bump, ease, plus, swing
from brood_acting import STILL, crawl, many_legs, steps
from grown import grown


def late(t, by=0.1):
    """A swing that follows behind another one, and is at rest when the clip begins."""
    return swing(t, 1, by) - swing(0, 1, by)


def breath(t, cycles=1):
    return 0.5 - 0.5 * math.cos(math.tau * cycles * t)


def shiver(t, start, peak, end, rate=14):
    """Trembles between start and end."""
    return bump(t, start, peak, end) * math.sin(math.tau * rate * t)


def felled(angle, **more):
    """The hips of the oak while it tips over backwards around the heels of its roots."""
    a, heel, high = math.radians(angle), 34.0, 66.0
    x, z = heel * math.cos(a) - high * math.sin(a) - heel, heel * math.sin(a) + high * math.cos(a) - high
    return dict(hips=(x, 0, z), hips_r=(0, -angle, 0), limp=(min(1.0, angle / 25),), **more)


class Oak(acting.Actor):
    """Slow, and heavier than anything else. His mouth stays shut until he means it: the fire in it is the warning."""

    speed = 170.0
    seconds = {**acting.Actor.seconds, "Attack": 1.9, "Cast": 1.5, "Death": 1.7, "Sleep": 3.0, "Wake": 2.4, "Walk": 1.2, "Hit": 0.5}
    stance = dict(hand_r=(46, -116, 36), hand_l=(20, 128, 214), body=(0, 3, 0))
    # A tree, for anybody who does not look twice: the face is bowed and the beard lies on the ground
    asleep = dict(hips=(0, 0, -34), hips_r=(0, 2, 0), body=(0, 7, 0), head=(0, 17, 0), hand_r=(52, -96, 80), hand_l=(12, 126, 224),
                  foot_fl=(6, 4, 0, 0), foot_fr=(6, -4, 0, 0), foot_bl=(-6, 4, 0, 0), foot_br=(-6, -4, 0, 0))
    # The arm swings from his right to his left, a hand above the ground, and pulls the whole tree around.
    attack = [
        (0.0, {}),
        (0.10, dict(hips=(6, -4, -8), hips_r=(-2, 4, 6), body=(0, 8, 8), head=(0, 4, -6), jaw=(0, 5, 0), hand_r=(66, -104, 44), hand_l=(30, 124, 206))),
        (0.28, dict(hips=(-6, 8, -6), hips_r=(4, -3, -14), body=(0, -6, -22), head=(0, 4, 28), jaw=(0, 15, 0), hand_r=(-44, -172, 84), hand_l=(48, 112, 200))),
        (0.44, dict(hips=(-13, 13, 2), hips_r=(8, -7, -24), body=(2, -12, -34), head=(0, 5, 48), jaw=(0, 32, 0), hand_r=(-92, -168, 158), hand_l=(64, 96, 190), foot_fr=(-8, 0, 15, 0))),
        (0.53, dict(hips=(-14, 14, 3), hips_r=(9, -8, -26), body=(3, -13, -37), head=(0, 4, 52), jaw=(0, 38, 0), hand_r=(-100, -160, 166), hand_l=(68, 92, 190), foot_fr=(-10, 0, 20, 0))),
        (0.60, dict(hips=(20, 0, -16), hips_r=(-4, 10, 8), body=(0, 16, 10), head=(0, -12, -10), jaw=(0, 42, 0), hand_r=(172, -50, 38), hand_l=(-4, 138, 220), foot_fr=(20, 0, 0, 0)), "fast"),
        (0.67, dict(hips=(20, -12, -15), hips_r=(-8, 9, 30), body=(-3, 14, 44), head=(0, -8, -38), jaw=(0, 34, 0), hand_r=(126, 84, 50), hand_l=(-44, 136, 232), foot_fr=(20, 0, 0, 0), foot_bl=(-6, 0, 9, 0)), "out"),
        (0.78, dict(hips=(14, -15, -18), hips_r=(-9, 8, 30), body=(-3, 17, 42), head=(0, 2, -34), jaw=(0, 12, 0), hand_r=(118, 82, 22), hand_l=(-36, 138, 222), foot_fr=(20, 0, 0, 0))),
        (0.90, dict(hips=(8, -3, -10), hips_r=(-3, 5, 12), body=(0, 11, 14), head=(0, 0, -12), jaw=(0, 4, 0), hand_r=(98, -56, 46), hand_l=(2, 132, 216), foot_fr=(10, 0, 9, 0))),
        (1.0, {}),
    ]
    # The fist goes up through his own crown, and what is down there answers.
    cast = [
        (0.0, {}),
        (0.14, dict(hips=(4, 0, -12), hips_r=(0, 5, 4), body=(0, 12, 4), head=(0, 6, 0), jaw=(0, 4, 0), hand_r=(60, -108, 40), hand_l=(28, 124, 204))),
        (0.36, dict(hips=(-8, 0, 4), hips_r=(2, -5, -6), body=(0, -9, -8), head=(0, -9, 4), jaw=(0, 24, 0), hand_r=(34, -128, 262), hand_l=(14, 128, 226))),
        (0.48, dict(hips=(-15, 0, 10), hips_r=(3, -9, -8), body=(0, -15, -11), head=(0, -17, 8), jaw=(0, 42, 0), hand_r=(0, -102, 356), hand_l=(-8, 130, 240), foot_fl=(0, 0, 12, 0), foot_fr=(0, 0, 18, 0))),
        (0.545, dict(hips=(-16, 0, 11), hips_r=(3, -10, -8), body=(0, -17, -11), head=(0, -18, 8), jaw=(0, 45, 0), hand_r=(-6, -98, 360), hand_l=(-10, 130, 242), foot_fl=(0, 0, 14, 0), foot_fr=(0, 0, 22, 0))),
        (0.60, dict(hips=(16, 0, -26), hips_r=(0, 11, 8), body=(0, 24, 10), head=(0, -18, -8), jaw=(0, 30, 0), hand_r=(146, -62, 46), hand_l=(40, 120, 190), foot_fl=(10, 0, 0, 0), foot_fr=(12, 0, 0, 0)), "fast"),
        (0.66, dict(hips=(14, 0, -20), hips_r=(0, 8, 7), body=(0, 20, 9), head=(0, -10, -6), jaw=(0, 20, 0), hand_r=(142, -66, 52), hand_l=(26, 130, 222), foot_fl=(10, 0, 0, 0), foot_fr=(12, 0, 0, 0)), "out"),
        (0.80, dict(hips=(14, 0, -24), hips_r=(0, 10, 7), body=(0, 22, 9), head=(0, -8, -6), jaw=(0, 8, 0), hand_r=(142, -66, 46), hand_l=(32, 124, 204), foot_fl=(10, 0, 0, 0), foot_fr=(12, 0, 0, 0))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.25, dict(hips=(-12, 3, -4), hips_r=(4, -8, 8), body=(3, -11, 10), head=(-5, -12, 14), jaw=(0, 26, 0), hand_r=(14, -138, 70), hand_l=(-4, 134, 232)), "out"),
        (0.6, dict(hips=(-3, -2, -5), hips_r=(-2, 2, 2), body=(-2, 8, 2), head=(3, 6, 2), jaw=(0, 8, 0), hand_r=(42, -124, 46), hand_l=(22, 124, 206))),
        (1.0, {}),
    ]
    # Something in him gives way. He looks down at it, reaches for a hold, and then two hundred years go over backwards.
    death = [
        (0.0, {}),
        (0.09, dict(hips=(7, 0, -12), hips_r=(0, 8, 0), body=(0, 16, 0), head=(0, 12, 0), jaw=(0, 20, 0), hand_r=(70, -80, 96), hand_l=(44, 110, 180)), "out"),
        (0.24, dict(hips=(0, 5, -2), hips_r=(4, -3, 5), body=(3, -6, 6), head=(0, -12, 4), jaw=(0, 42, 0), hand_r=(84, -96, 190), hand_l=(40, 118, 250), foot_fl=(0, 0, 10, 0))),
        (0.33, felled(12, body=(0, -4, 0), head=(0, -8, 4), jaw=(0, 44, 0), hand_r=(120, -96, 236), hand_l=(66, 110, 270))),
        (0.45, felled(34, body=(0, -5, 0), head=(0, -4, 6), jaw=(0, 40, 0), hand_r=(124, -104, 236), hand_l=(80, 108, 272))),
        (0.60, felled(90, body=(0, -2, 0), head=(0, -8, 10), jaw=(0, 30, 0), hand_r=(64, -150, 262), hand_l=(20, 130, 262)), "fast"),
        (0.68, felled(79, body=(0, 7, 0), head=(0, 14, 10), jaw=(0, 38, 0), hand_r=(76, -152, 190), hand_l=(44, 130, 236)), "out"),
        (0.77, felled(90, body=(0, 0, 0), head=(0, -2, 12), jaw=(0, 24, 0), hand_r=(6, -172, 166), hand_l=(6, 134, 226)), "fast"),
        (0.88, felled(90, body=(0, 2, 0), head=(0, 4, 13), jaw=(0, 30, 0), hand_r=(16, -170, 158), hand_l=(8, 134, 222))),
        (1.0, felled(91, body=(0, 0, 0), head=(0, -2, 14), jaw=(0, 16, 0), hand_r=(-8, -174, 146), hand_l=(-2, 134, 214))),
    ]
    wake = [
        (0.0, asleep),
        (0.10, {**asleep, "hips": (0, 3, -33), "body": (3, 7, 3), "head": (-3, 15, 0)}),
        (0.16, {**asleep, "hips": (0, -4, -31), "body": (-4, 6, -4), "head": (4, 12, 0)}),
        # The eyes come up first. Then the hand out of the ground
        (0.26, {**asleep, "hips": (2, 0, -32), "body": (0, 9, 6), "head": (0, -6, 4), "jaw": (0, 9, 0), "hand_r": (66, -112, 74)}),
        (0.34, {**asleep, "hips": (-4, 3, -28), "body": (2, -4, -14), "head": (0, -8, 16), "jaw": (0, 14, 0), "hand_r": (40, -150, 236)}, "fast"),
        (0.42, dict(hips=(8, 0, -30), hips_r=(0, 9, 4), body=(0, 15, 6), head=(0, -10, -4), jaw=(0, 8, 0), hand_r=(104, -100, 44), hand_l=(30, 124, 200), foot_fl=(6, 4, 0, 0), foot_bl=(-6, 4, 0, 0), foot_br=(-6, -4, 0, 0)), "fast"),
        (0.54, dict(hips=(6, 0, -10), hips_r=(3, 8, 0), body=(0, 15, 0), head=(0, -12, 0), jaw=(0, 12, 0), hand_r=(104, -100, 40), hand_l=(26, 126, 210), foot_fl=(4, 4, 26, 0), foot_br=(-4, -4, 20, 0))),
        (0.63, dict(hips=(0, 0, 2), hips_r=(-3, -2, 0), body=(0, -4, 0), head=(0, -8, 0), jaw=(0, 18, 0), hand_r=(66, -130, 110), hand_l=(10, 132, 232), foot_fr=(2, 0, 24, 0), foot_bl=(0, 0, 18, 0))),
        (0.74, dict(hips=(-10, 0, 6), hips_r=(0, -8, 0), body=(0, -13, 4), head=(0, -20, -8), jaw=(0, 46, 0), hand_r=(0, -174, 236), hand_l=(-20, 136, 256))),
        (0.80, dict(hips=(-9, 2, 5), hips_r=(2, -8, 0), body=(2, -12, -3), head=(0, -19, 9), jaw=(0, 43, 0), hand_r=(2, -172, 230), hand_l=(-18, 136, 252))),
        (0.86, dict(hips=(-9, -2, 5), hips_r=(-2, -7, 0), body=(-2, -12, 3), head=(0, -19, -8), jaw=(0, 46, 0), hand_r=(2, -174, 234), hand_l=(-18, 136, 254))),
        (1.0, {}),
    ]

    def pose(self, action, t):
        if action == "Sleep":
            b = breath(t)
            return plus({**acting.DEFAULTS, **self.stance, **self.asleep}, hips=(0, 0, 2.5 * b), body=(0, -2 * b, 0), head=(0, -2.5 * b, 0), jaw=(0, 3 * b, 0))
        pose = super().pose(action, t)
        if action == "Attack":
            return plus(pose, head=(0, shiver(t, 0.40, 0.52, 0.58, 16) * 1.6, 0), jaw=(0, shiver(t, 0.40, 0.52, 0.58, 16) * 3, 0))
        return pose

    def idle(self, stance, t):
        b, look = breath(t), bump(t, 0.42, 0.58, 0.9)
        return plus(stance, hips=(0, 3 * swing(t), -5 * b), hips_r=(1.6 * swing(t), 0, 0), body=(1.8 * swing(t), 4 * b, 3.5 * swing(t)), head=(5 * look, -5 * b + 4 * look, 16 * look), jaw=(0, 7 * b, 0),
                    hand_r=(4 * swing(t), 0, 5 * b), hand_l=(0, 2 * swing(t), 9 * late(t)))

    def walk(self, stance, t):
        """Two roots at a time, the fist as a crutch. The whole crown rocks with it."""
        step, thump = swing(t, 1, 0.25), max(0.0, 1 - ((t * 2) % 1.0) * 3.0)
        pose = plus(stance, hips=(0, 9 * swing(t), 7 * abs(swing(t)) - 8 * thump), hips_r=(6.5 * swing(t), 5, 7 * step), body=(-4 * swing(t), 6 + 6 * thump, -12 * step), head=(-5 * swing(t), -7 + 7 * thump, 6 * step),
                    jaw=(0, 11 * thump, 0), hand_r=(38 * step, -4, 3 + 30 * max(0.0, swing(t))), hand_l=(-12 * step, 3 * swing(t), 10 - 14 * thump))
        for foot, phase in (("foot_fl", 0.0), ("foot_br", 0.06), ("foot_fr", 0.5), ("foot_bl", 0.56)):
            s = (t + phase) % 1.0
            if s < 0.58:
                pose[foot] = (26 - 52 * s / 0.58, 0, 0, 0)
            else:
                k = (s - 0.58) / 0.42
                pose[foot] = (-26 + 52 * ease(k), 0, 22 * math.sin(math.pi * k), 0)
        return pose


# The Broodmother

def on_hands(stage, world, pose):
    """Eight arms. The hands lie flat, peel off the ground from the wrist, and close when nobody holds them open any more."""
    many_legs(stage, world, pose)
    curl = pose["curl"][0]
    heading = acting.matrix((0, 0, pose["hips_r"][2] * 0.4))
    for name, tip in stage.model.tips.items():
        out = np.array((tip[0], tip[1], 0.0)) / math.hypot(tip[0], tip[1])
        lift = pose[f"step_{name}"][2]
        # Fingers hang down while the wrist goes up
        bend = math.radians(min(70.0, max(0.0, lift) * 1.1) * (1 - curl) + 95 * curl)
        axis = np.cross((0, 0, 1.0), out)
        x, y, z = axis
        skew = np.array(((0, -z, y), (z, 0, -x), (-y, x, 0)))
        turn = np.eye(3) + math.sin(bend) * skew + (1 - math.cos(bend)) * skew @ skew
        world[f"paw_{name}"] = (heading @ turn, world[f"foot_{name}"][1])


class Broodmother(acting.Actor):
    """Two of them in one: the bride is slow and gentle, and what she stands on is neither. She rocks the bundle until somebody
    comes too near."""

    speed = 210.0
    seconds = {**acting.Actor.seconds, "Attack": 1.7, "Cast": 1.5, "Walk": 0.9, "Death": 1.6, "Wake": 2.4, "Sleep": 3.0, "Hit": 0.45}
    stance = dict(STILL, body=(0, 2, 0), head=(0, 4, 0), jaw=(0, 0, 0), fangs=(0,), hand_r=(95, -19, 181), hand_l=(95, 19, 198))
    # Over her eggs, all arms folded under her, and the bride has bent over the bundle
    asleep = dict(hips=(-6, 0, -70), hips_r=(0, 2, 0), body=(0, 42, 0), head=(0, 34, 10), tail=(0, -5, 0), hand_r=(95, -19, 181), hand_l=(95, 19, 198),
                  **steps(front=(-10, -14, 0), second=(0, -4, 0), third=(0, -4, 0), back=(14, -12, 0)))
    # She opens her arms. Then the two front hands come down, each as large as a door
    attack = [
        (0.0, {}),
        (0.12, dict(hips=(-8, 0, -16), hips_r=(0, 3, 0), body=(0, 12, 0), head=(0, 12, 0), hand_r=(95, -19, 181), hand_l=(95, 19, 198), **steps(front=(-6, 0, 6)))),
        (0.32, dict(hips=(-30, 0, -16), hips_r=(0, -10, 0), body=(0, 0, 0), head=(0, -14, 0), jaw=(0, 14, 0), tail=(0, 9, 0), fangs=(24,), hand_r=(84, -88, 190), hand_l=(84, 88, 200), **steps(front=(-22, 8, 96), second=(-8, 6, 0)))),
        (0.47, dict(hips=(-42, 0, 6), hips_r=(0, -24, 0), body=(0, -12, 0), head=(0, -18, 0), jaw=(0, 30, 0), tail=(0, 19, 0), fangs=(44,), hand_r=(44, -108, 252), hand_l=(44, 108, 262), **steps(front=(-28, 24, 216), second=(-10, 8, 0)))),
        (0.545, dict(hips=(-45, 0, 10), hips_r=(0, -27, 0), body=(0, -15, 0), head=(0, -18, 0), jaw=(0, 36, 0), tail=(0, 21, 0), fangs=(50,), hand_r=(36, -110, 260), hand_l=(36, 110, 270), **steps(front=(-32, 28, 234), second=(-10, 8, 0)))),
        (0.60, dict(hips=(40, 0, -44), hips_r=(0, 15, 0), body=(0, 22, 0), head=(0, -30, 0), jaw=(0, 42, 0), tail=(0, -13, 0), fangs=(40,), hand_r=(136, -70, 150), hand_l=(136, 70, 156), **steps(front=(54, -30, 0), second=(14, 4, 0))), "fast"),
        (0.68, dict(hips=(36, 0, -36), hips_r=(0, 12, 0), body=(0, 18, 0), head=(0, -26, 0), jaw=(0, 30, 0), tail=(0, 10, 0), fangs=(24,), hand_r=(130, -72, 156), hand_l=(130, 72, 164), **steps(front=(54, -30, 0), second=(14, 4, 0))), "out"),
        (0.80, dict(hips=(32, 0, -42), hips_r=(0, 13, 0), body=(0, 22, 0), head=(0, -18, 0), jaw=(0, 12, 0), tail=(0, -3, 0), fangs=(12,), hand_r=(122, -60, 160), hand_l=(122, 60, 170), **steps(front=(54, -30, 0), second=(14, 4, 0)))),
        (0.91, dict(hips=(10, 0, -20), hips_r=(0, 5, 0), body=(0, 12, 0), head=(0, 0, 0), jaw=(0, 2, 0), hand_r=(102, -30, 178), hand_l=(102, 30, 194), **steps(front=(20, -10, 30), second=(6, 2, 0)))),
        (1.0, {}),
    ]
    # She bends over the bundle as if to sing, and then it is no song
    cast = [
        (0.0, {}),
        (0.18, dict(hips=(-6, 0, -12), hips_r=(0, 4, 0), body=(0, 20, 4), head=(0, 26, 8), tail=(0, -5, 0))),
        (0.30, dict(hips=(-8, 0, -14), hips_r=(0, 5, 0), body=(0, 26, -3), head=(0, 30, -6), tail=(0, -7, 0))),
        (0.47, dict(hips=(-20, 0, 16), hips_r=(0, -13, 0), body=(0, -24, 0), head=(0, -24, 0), jaw=(0, 18, 0), tail=(0, 16, 0), fangs=(30,), hand_r=(34, -124, 214), hand_l=(34, 124, 220), **steps(front=(-4, 8, 30)))),
        (0.545, dict(hips=(-22, 0, 19), hips_r=(0, -15, 0), body=(0, -28, 0), head=(0, -28, 0), jaw=(0, 24, 0), tail=(0, 18, 0), fangs=(34,), hand_r=(26, -128, 226), hand_l=(26, 128, 232), **steps(front=(-4, 10, 40)))),
        (0.60, dict(hips=(24, 0, -18), hips_r=(0, 10, 0), body=(0, 22, 0), head=(0, -32, 0), jaw=(0, 54, 0), tail=(0, -15, 0), fangs=(64,), hand_r=(48, -142, 160), hand_l=(48, 142, 166), **steps(front=(14, 0, 0))), "fast"),
        (0.70, dict(hips=(23, 3, -16), hips_r=(0, 9, 2), body=(0, 19, 6), head=(0, -30, 9), jaw=(0, 56, 0), tail=(0, 6, 0), fangs=(68,), hand_r=(42, -144, 166), hand_l=(42, 144, 172), **steps(front=(14, 0, 0))), "out"),
        (0.80, dict(hips=(20, -3, -14), hips_r=(0, 8, -2), body=(0, 17, -6), head=(0, -27, -9), jaw=(0, 46, 0), tail=(0, -2, 0), fangs=(54,), hand_r=(48, -138, 166), hand_l=(48, 138, 172), **steps(front=(14, 0, 0)))),
        (0.91, dict(hips=(8, 0, -8), hips_r=(0, 4, 0), body=(0, 12, 0), head=(0, 2, 0), jaw=(0, 10, 0), fangs=(14,), hand_r=(88, -60, 176), hand_l=(88, 60, 192), **steps(front=(6, 0, 12)))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.25, dict(hips=(-14, 4, -12), hips_r=(4, -7, 6), body=(5, -16, 14), head=(-8, -18, 18), jaw=(0, 34, 0), tail=(0, 10, 0), fangs=(44,), hand_r=(78, -70, 196), hand_l=(92, 30, 200)), "out"),
        (0.6, dict(hips=(-4, -2, -8), hips_r=(-2, 2, -2), body=(-2, 14, -4), head=(4, 16, -6), jaw=(0, 6, 0), fangs=(8,))),
        (1.0, {}),
    ]
    # The belly gives first. She holds the bundle up, out of reach of all of them, and goes down under it
    death = [
        (0.0, {}),
        (0.12, dict(hips=(-22, 0, 14), hips_r=(5, -17, 5), body=(0, -24, 0), head=(0, -28, 0), jaw=(0, 52, 0), tail=(0, 20, 0), fangs=(66,), hand_r=(30, -126, 250), hand_l=(30, 126, 258), **steps(front=(-14, 26, 130), second=(0, 16, 46))), "out"),
        (0.26, dict(hips=(-8, 6, -22), hips_r=(-7, 2, 8), body=(-4, -4, 0), head=(0, -12, 8), jaw=(0, 30, 0), tail=(0, -9, 0), fangs=(40,), hand_r=(108, -40, 250), hand_l=(104, 34, 262), **steps(front=(0, 24, 0), second=(0, 20, 20), third=(0, 26, 0)))),
        (0.40, dict(hips=(4, 10, -84), hips_r=(-12, 5, 10), body=(-8, 14, 0), head=(0, -20, 14), jaw=(0, 42, 0), tail=(0, 8, 0), fangs=(48,), hand_r=(106, -34, 268), hand_l=(100, 30, 280), curl=(0.03,), **steps(front=(10, 34, 0), second=(0, 36, 0), third=(0, 36, 0), back=(-10, 34, 0))), "fast"),
        (0.50, dict(hips=(4, 10, -74), hips_r=(-10, 3, 10), body=(-6, 10, 0), head=(0, -24, 16), jaw=(0, 34, 0), tail=(0, -5, 0), fangs=(36,), hand_r=(104, -34, 274), hand_l=(98, 30, 286), curl=(0.08,), **steps(front=(10, 34, 12), second=(0, 36, 22), third=(0, 36, 22), back=(-10, 34, 12))), "out"),
        (0.66, dict(hips=(4, 12, -88), hips_r=(-14, 5, 12), body=(-10, 30, 0), head=(0, 6, 22), jaw=(0, 22, 0), tail=(0, -3, 0), fangs=(24,), hand_r=(112, -34, 232), hand_l=(108, 34, 244), curl=(0.22,), **steps(all=(0, 32, 26)))),
        (0.84, dict(hips=(4, 12, -90), hips_r=(-15, 5, 12), body=(-14, 62, 0), head=(0, 24, 28), jaw=(0, 14, 0), tail=(0, -4, 0), fangs=(12,), hand_r=(104, -24, 196), hand_l=(100, 24, 210), curl=(0.46,), **steps(all=(0, 22, 50))), "fast"),
        (1.0, dict(hips=(4, 12, -91), hips_r=(-15, 5, 12), body=(-15, 64, 0), head=(0, 28, 30), jaw=(0, 18, 0), tail=(0, -4, 0), fangs=(8,), hand_r=(102, -24, 192), hand_l=(98, 24, 206), curl=(0.58,), **steps(all=(0, 18, 60)))),
    ]
    wake = [
        (0.0, asleep),
        # The belly stirs, then two hands feel whether the ground is still there, then she lifts her face
        (0.10, {**asleep, "tail": (0, 3, 3)}),
        (0.17, {**asleep, "tail": (0, -7, -3), **steps(front=(4, 0, 34), second=(0, -4, 0), third=(0, -4, 0), back=(14, -12, 0))}),
        (0.25, {**asleep, "head": (0, 8, -12), **steps(front=(16, 8, 0), second=(0, -4, 30), third=(0, -4, 0), back=(14, -12, 0))}),
        (0.36, {**asleep, "hips": (-6, 0, -62), "body": (0, 30, 6), "head": (0, -18, 8), "jaw": (0, 8, 0), **steps(front=(16, 8, 0), second=(0, 4, 0), third=(0, -4, 26), back=(14, -12, 0))}),
        (0.54, dict(hips=(-8, 0, -16), hips_r=(0, 2, 0), body=(0, 14, -4), head=(0, -6, -8), jaw=(0, 0, 0), tail=(0, -8, 0), **steps(front=(6, 4, 0), third=(0, 0, 0)))),
        (0.66, dict(hips=(-24, 0, 14), hips_r=(0, -14, 0), body=(0, -18, 0), head=(0, -20, 0), jaw=(0, 20, 0), tail=(0, 15, 0), fangs=(36,), hand_r=(44, -116, 232), hand_l=(44, 116, 240), **steps(front=(-6, 18, 110)))),
        (0.76, dict(hips=(-26, 3, 16), hips_r=(3, -17, 2), body=(0, -22, 6), head=(0, -24, 8), jaw=(0, 56, 0), tail=(0, 17, 0), fangs=(68,), hand_r=(28, -128, 244), hand_l=(28, 128, 250), **steps(front=(-10, 24, 150)))),
        (0.84, dict(hips=(-24, -3, 14), hips_r=(-3, -15, -2), body=(0, -20, -6), head=(0, -24, -8), jaw=(0, 52, 0), tail=(0, 14, 0), fangs=(62,), hand_r=(32, -128, 240), hand_l=(32, 128, 246), **steps(front=(-8, 22, 130)))),
        (1.0, {}),
    ]

    def pose(self, action, t):
        if action == "Sleep":
            b = breath(t)
            pose = plus({**acting.DEFAULTS, **self.stance, **self.asleep}, hips=(0, 0, 3 * b), tail=(0, 2.5 * b, 0), body=(0, -2 * b, 0), head=(0, -2 * b, 0))
        else:
            pose = super().pose(action, t)
        # The keys are written for a smaller bride
        for name in ("hand_r", "hand_l"):
            x, y, z = pose[name]
            pose[name] = (111.6 + (x - 95) * 1.19, y * 1.19, 180 + (z - 181) * 1.19)
        return pose

    def idle(self, stance, t):
        """Rocks the child. Once she looks up."""
        b, look = breath(t), bump(t, 0.50, 0.62, 0.88)
        rock = swing(t, 2)
        result = plus(stance, hips=(0, 3 * swing(t), -5 * b), hips_r=(1.2 * swing(t), 0, 0), body=(2.5 * rock, 3 * b, 5 * rock), head=(7 * rock + 8 * look, 8 * b - 16 * look, 4 * rock + 10 * look), jaw=(0, 7 * look, 0),
                      tail=(0, 3 * swing(t, 2), 2.5 * swing(t)), fangs=(20 * look,))
        tap = bump(t, 0.10, 0.18, 0.30)
        result["step_1r"] = (8 * tap, 0, 30 * tap)
        return result

    def walk(self, stance, t):
        return {**plus(stance, hips=(0, 6 * swing(t), 8 * abs(swing(t, 1, 0.1)) - 8), hips_r=(3.5 * swing(t), 2, 4.5 * swing(t, 1, 0.25)), body=(-2 * swing(t), 6 + 3 * swing(t, 2), -5 * swing(t, 1, 0.25)), head=(0, -8 - 3 * swing(t, 2), 3 * swing(t, 1, 0.25)),
                       tail=(0, 4 * swing(t, 2, 0.3), 6 * swing(t, 1, 0.5))), **crawl(t, 48, 46)}


# The Gatekeeper

class Gatekeeper(acting.Actor):
    """Every move begins in the legs and arrives late. He has all the time in the world: nobody ever left through his gate."""

    speed = 190.0
    seconds = {**acting.Actor.seconds, "Attack": 1.9, "Cast": 1.6, "Walk": 1.15, "Death": 1.6, "Wake": 2.4, "Sleep": 3.0, "Hit": 0.5}
    stance = dict(hips=(0, 0, -16), hips_r=(0, 5, -12), body=(0, 9, -6), head=(0, -8, 16), hand_r=(84, -172, 214), aim=(0.34, -0.30, 0.89), edge=(0.9, -0.2, -0.3), hand_l=(62, 176, 196), foot_l=(28, 12, 0, 0), foot_r=(-24, -12, 0, 0))
    # Hangs in the chains of his own gate, the axe still in the fist that no longer opens.
    asleep = dict(hips=(-6, 0, -30), hips_r=(0, 7, 0), body=(0, 12, 0), head=(0, 30, 8), hand_r=(-36, -192, 500), aim=(0.16, 0.10, -0.98), edge=(0.96, -0.2, 0.15), hand_l=(-36, 196, 506), foot_l=(-10, 4, 0, 0), foot_r=(14, -4, 0, 0))
    # Takes hold of it with both hands, walks it up over his head, stands on his toes below it, and then there is no stopping it.
    attack = [
        (0.0, {}),
        (0.14, dict(hips=(2, 0, -34), hips_r=(0, 12, -24), body=(0, 18, -14), head=(0, -12, 30), hand_r=(96, -92, 214), aim=(0.2, -0.40, 0.9), edge=(0.95, 0.1, 0), grip=(1,), hold=(-72,), foot_l=(34, 14, 0, 0), foot_r=(-36, -14, 0, 0))),
        (0.34, dict(hips=(-22, 0, -14), hips_r=(0, -4, -18), body=(0, -6, -10), head=(0, 0, 24), hand_r=(48, -60, 420), aim=(-0.30, -0.06, 0.95), edge=(0.95, 0, 0.30), grip=(1,), hold=(-72,), foot_l=(34, 14, 0, 0), foot_r=(-42, -14, 0, 0))),
        (0.46, dict(hips=(-38, 0, 2), hips_r=(0, -13, -18), body=(0, -17, -10), head=(0, 6, 26), hand_r=(12, -50, 494), aim=(-0.84, 0.03, 0.54), edge=(0.54, 0, 0.84), grip=(1,), hold=(-72,), foot_l=(40, 14, 22, -14), foot_r=(-42, -14, 0, 0))),
        (0.545, dict(hips=(-44, 0, 6), hips_r=(0, -16, -20), body=(0, -20, -12), head=(0, 7, 30), hand_r=(0, -46, 498), aim=(-0.95, 0.04, 0.28), edge=(0.28, 0, 0.96), grip=(1,), hold=(-72,), foot_l=(42, 14, 34, -20), foot_r=(-42, -14, 4, 14))),
        (0.60, dict(hips=(52, 0, -62), hips_r=(0, 22, 6), body=(0, 32, 6), head=(0, -32, -8), hand_r=(146, -44, 240), aim=(0.80, 0.02, 0.60), edge=(0.60, 0, -0.80), grip=(1,), hold=(-66,), foot_l=(78, 16, 0, 0), foot_r=(-42, -14, 8, 30)), "fast"),
        (0.65, dict(hips=(50, 0, -54), hips_r=(0, 18, 7), body=(0, 27, 7), head=(0, -36, -10), hand_r=(144, -44, 246), aim=(0.84, 0.02, 0.55), edge=(0.55, 0, -0.84), grip=(1,), hold=(-66,), foot_l=(78, 16, 0, 0), foot_r=(-42, -14, 9, 32)), "out"),
        (0.74, dict(hips=(54, 0, -68), hips_r=(0, 24, 8), body=(0, 35, 8), head=(0, -26, -10), hand_r=(140, -42, 232), aim=(0.82, 0.02, 0.58), edge=(0.58, 0, -0.82), grip=(1,), hold=(-66,), foot_l=(78, 16, 0, 0), foot_r=(-42, -14, 8, 30))),
        # It has to be pulled out again
        (0.82, dict(hips=(16, 0, -58), hips_r=(0, 8, -6), body=(0, 24, -4), head=(0, -18, 10), hand_r=(124, -56, 228), aim=(0.84, -0.04, 0.54), edge=(0.54, 0, -0.84), grip=(1,), hold=(-66,), foot_l=(72, 16, 0, 0), foot_r=(-38, -14, 0, 0))),
        (0.92, dict(hips=(8, 0, -30), hips_r=(0, 8, -10), body=(0, 14, -6), head=(0, -14, 14), hand_r=(102, -130, 232), aim=(0.6, -0.2, 0.76), edge=(0.8, 0, -0.6), hand_l=(84, 110, 200), grip=(0.3,), hold=(-60,), foot_l=(46, 14, 10, 0), foot_r=(-30, -12, 0, 0))),
        (1.0, {}),
    ]
    # The left arm with its chain: back, around over his head, and out.
    cast = [
        (0.0, {}),
        (0.16, dict(hips=(-4, 0, -30), hips_r=(0, 8, 24), body=(0, 8, 20), head=(0, -6, -34), hand_l=(-58, 190, 212), hand_r=(104, -120, 222), aim=(0.3, -0.1, 0.95), foot_r=(-32, -12, 0, 0))),
        (0.34, dict(hips=(-22, 0, -12), hips_r=(0, -4, 30), body=(0, -8, 28), head=(0, 0, -46), hand_l=(-86, 176, 380), hand_r=(112, -104, 226), aim=(0.4, 0.1, 0.9), foot_r=(-40, -12, 0, 0))),
        (0.46, dict(hips=(-32, 0, -4), hips_r=(0, -11, 34), body=(0, -15, 34), head=(0, 2, -54), hand_l=(-82, 160, 456), hand_r=(114, -100, 228), aim=(0.45, 0.12, 0.88), foot_l=(28, 12, 14, -10), foot_r=(-40, -12, 0, 0))),
        (0.545, dict(hips=(-35, 0, -2), hips_r=(0, -13, 36), body=(0, -17, 36), head=(0, 2, -58), hand_l=(-90, 154, 452), hand_r=(114, -98, 230), aim=(0.48, 0.13, 0.87), foot_l=(28, 12, 20, -14), foot_r=(-40, -12, 0, 0))),
        (0.60, dict(hips=(44, 0, -44), hips_r=(0, 17, -28), body=(0, 24, -28), head=(0, -26, 36), hand_l=(186, 92, 316), hand_r=(-6, -198, 226), aim=(-0.35, -0.5, 0.78), foot_l=(72, 14, 0, 0), foot_r=(-40, -12, 6, 26)), "fast"),
        (0.68, dict(hips=(46, 0, -48), hips_r=(0, 18, -36), body=(0, 25, -36), head=(0, -27, 46), hand_l=(180, 60, 290), hand_r=(-22, -200, 224), aim=(-0.45, -0.5, 0.72), foot_l=(72, 14, 0, 0), foot_r=(-40, -12, 8, 30)), "out"),
        (0.80, dict(hips=(34, 0, -46), hips_r=(0, 15, -24), body=(0, 22, -24), head=(0, -20, 32), hand_l=(160, 84, 240), hand_r=(0, -198, 220), aim=(-0.25, -0.5, 0.82), foot_l=(72, 14, 0, 0), foot_r=(-38, -12, 2, 12))),
        (0.91, dict(hips=(14, 0, -28), hips_r=(0, 9, -10), body=(0, 14, -8), head=(0, -12, 18), hand_l=(100, 156, 206), hand_r=(56, -184, 218), aim=(0.1, -0.4, 0.9), foot_l=(46, 12, 12, 0), foot_r=(-30, -12, 0, 0))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.25, dict(hips=(-18, 4, -20), hips_r=(2, -6, -2), body=(5, -6, 6), head=(-10, -16, 28), hand_r=(66, -186, 226), hand_l=(38, 192, 222), foot_r=(-32, -12, 0, 0)), "out"),
        (0.6, dict(hips=(-4, -2, -24), hips_r=(0, 8, -10), body=(-2, 13, -4), head=(4, 2, 12), hand_r=(88, -168, 208), hand_l=(68, 172, 190), foot_r=(-32, -12, 0, 0))),
        (1.0, {}),
    ]
    # He hears it before he feels it: they are shouting in there. Onto his knees, both hands at the bars, and then the gallows on his
    # back decides in which direction.
    death = [
        (0.0, {}),
        (0.11, dict(hips=(-24, 0, 0), hips_r=(0, -15, 8), body=(0, -19, 10), head=(0, -28, 4), hand_r=(30, -206, 260), aim=(0.4, -0.7, 0.5), hand_l=(20, 208, 270)), "out"),
        (0.25, dict(hips=(6, 4, -26), hips_r=(0, 8, 4), body=(0, 20, 4), head=(0, 26, 0), hand_r=(104, -128, 206), aim=(0.7, 0.2, -0.3), hand_l=(140, 66, 260))),
        (0.37, dict(hips=(2, 0, -88), hips_r=(0, 4, 0), body=(0, 18, 0), head=(0, 18, 6), hand_r=(74, -186, 200), aim=(0.6, -0.5, -0.3), hand_l=(138, 64, 256), foot_l=(-62, 12, 10, 68), foot_r=(-76, -12, 10, 68)), "fast"),
        (0.44, dict(hips=(2, 0, -81), hips_r=(0, 0, 4), body=(0, 8, 4), head=(0, 4, -4), hand_r=(68, -190, 206), aim=(0.6, -0.5, -0.3), hand_l=(136, 66, 258), foot_l=(-62, 12, 10, 68), foot_r=(-76, -12, 10, 68)), "out"),
        (0.58, dict(hips=(0, 0, -86), hips_r=(0, -4, 4), body=(0, -6, 4), head=(0, -32, 0), hand_r=(58, -194, 204), aim=(0.6, -0.5, -0.3), hand_l=(110, 110, 246), foot_l=(-62, 12, 10, 68), foot_r=(-76, -12, 10, 68))),
        (0.77, dict(hips=(70, 0, -112), hips_r=(6, 80, 6), body=(0, 8, 0), head=(0, -18, 14), hand_r=(60, -200, 330), aim=(0.2, -0.8, 0.5), hand_l=(50, 200, 330), foot_l=(-96, 14, 12, 84), foot_r=(-108, -14, 12, 84), limp=(0.4,)), "fast"),
        (0.84, dict(hips=(72, 0, -102), hips_r=(6, 74, 6), body=(0, 3, 0), head=(0, -6, 16), hand_r=(60, -200, 326), aim=(0.2, -0.8, 0.45), hand_l=(50, 200, 326), foot_l=(-10, 14, 6, 84), foot_r=(-10, -14, 6, 84), limp=(1,)), "out"),
        (0.91, dict(hips=(72, 0, -114), hips_r=(6, 82, 6), body=(0, 6, 0), head=(0, -8, 20), hand_r=(58, -200, 324), aim=(0.2, -0.8, 0.42), hand_l=(48, 200, 324), foot_l=(-10, 14, 0, 84), foot_r=(-10, -14, 0, 84), limp=(1,)), "fast"),
        (1.0, dict(hips=(72, 0, -114), hips_r=(6, 82, 6), body=(0, 6, 0), head=(0, -2, 24), hand_r=(56, -200, 322), aim=(0.2, -0.8, 0.40), hand_l=(44, 200, 320), foot_l=(-10, 14, 0, 84), foot_r=(-10, -14, 0, 84), limp=(1,))),
    ]
    # Pulls at the left chain, and then with everything he has. Then the right one. Then he sees who has come.
    wake = [
        (0.0, asleep),
        (0.10, {**asleep, "head": (0, 8, -6), "body": (0, 10, 2)}),
        (0.16, {**asleep, "hips": (2, 0, -34), "body": (0, 17, 8), "head": (0, 0, -8)}),
        (0.20, {**asleep, "hips": (-6, 0, -31), "body": (0, 10, 4), "head": (0, 4, -14)}),
        (0.25, {**asleep, "hips": (6, 0, -42), "body": (0, 21, 15), "head": (0, -6, -10), "hand_l": (-20, 190, 470)}),
        (0.32, {**asleep, "hips": (16, 0, -38), "hips_r": (0, 11, -16), "body": (0, 24, -22), "head": (0, -12, 12), "hand_l": (132, 140, 250)}, "fast"),
        (0.42, {**asleep, "hips": (10, 0, -44), "hips_r": (0, 9, -10), "body": (0, 22, -18), "head": (0, -10, 24), "hand_l": (96, 170, 204), "hand_r": (-26, -188, 478)}),
        (0.50, dict(hips=(22, 0, -46), hips_r=(0, 14, 14), body=(0, 26, 16), head=(0, -14, -12), hand_r=(132, -146, 236), aim=(0.8, -0.1, -0.2), edge=(0.2, 0, -0.95), hand_l=(70, 184, 200), foot_l=(20, 8, 0, 0), foot_r=(6, -6, 0, 0)), "fast"),
        (0.60, dict(hips=(16, 0, -48), hips_r=(0, 13, 10), body=(0, 26, 12), head=(0, 10, -8), hand_r=(126, -150, 226), aim=(0.8, -0.1, -0.1), edge=(0.1, 0, -0.95), hand_l=(72, 180, 196), foot_l=(24, 10, 0, 0), foot_r=(-4, -8, 0, 0))),
        (0.74, dict(hips=(-18, 0, 4), hips_r=(0, -11, -6), body=(0, -18, 0), head=(0, -24, 4), hand_r=(28, -206, 262), aim=(0.1, -0.55, 0.83), edge=(0.9, 0, 0), hand_l=(20, 212, 280), foot_l=(26, 14, 0, 0), foot_r=(-23, -14, 0, 0))),
        (0.80, dict(hips=(-17, 3, 2), hips_r=(2, -11, 2), body=(2, -17, 5), head=(0, -27, -8), hand_r=(26, -208, 268), aim=(0.06, -0.58, 0.81), edge=(0.9, 0, 0), hand_l=(18, 214, 288), foot_l=(26, 12, 0, 0), foot_r=(-23, -12, 0, 0))),
        (0.87, dict(hips=(-17, -3, 2), hips_r=(-2, -10, -4), body=(-2, -16, -4), head=(0, -27, 8), hand_r=(26, -208, 264), aim=(0.06, -0.58, 0.81), edge=(0.9, 0, 0), hand_l=(18, 214, 284), foot_l=(26, 12, 0, 0), foot_r=(-23, -12, 0, 0))),
        (1.0, {}),
    ]

    def pose(self, action, t):
        if action == "Sleep":
            b = breath(t)
            return plus({**acting.DEFAULTS, **self.stance, **self.asleep}, hips=(0, 0, 3 * b), body=(0, -2.5 * b, 0), head=(0, -3 * b, 0))
        pose = super().pose(action, t)
        if action == "Attack":
            # What it costs to hold that up
            return plus(pose, hand_r=(0, 0, 5 * shiver(t, 0.42, 0.52, 0.58, 12)), body=(0.8 * shiver(t, 0.42, 0.52, 0.58, 12), 0, 0))
        return pose

    def idle(self, stance, t):
        b, look = breath(t), bump(t, 0.40, 0.55, 0.85)
        return plus(stance, hips=(0, 6 * swing(t), -8 * b), hips_r=(1.8 * swing(t), 0, 0), body=(0, 5 * b, 2.5 * swing(t)), head=(5 * look, -3 * b + 6 * look, -26 * look), hand_r=(0, 0, 8 * b), hand_l=(4 * swing(t), 0, 10 * b))

    def walk(self, stance, t):
        """The ground gives way a little under every step, and the beam swings a little longer than he does."""
        step, thump = swing(t, 1, 0.25), max(0.0, 1 - ((t * 2) % 1.0) * 3.5)
        feet = acting.walk_feet(t, 60, 38, (4, 12), (0, -12), 24)
        return {**plus(stance, hips=(4, 17 * swing(t), 17 * abs(swing(t)) - 15 * thump - 8), hips_r=(7.5 * swing(t), 5, 11 * step), body=(-5 * swing(t), 6 + 5 * thump, -15 * step), head=(-3 * swing(t), -6 + 7 * thump, 5 * step),
                       hand_r=(20 * step, 0, 10 - 10 * thump), hand_l=(-38 * step, 0, 8 - 8 * thump)), **feet}


# Malgrave

class Lord(acting.Ruler):
    """One hand for the sword and one for the cup, and he has never spilled a drop that he did not mean to."""

    seconds = {**acting.Ruler.seconds, "Attack": 1.7, "Cast": 1.35, "Hit": 0.5, "Death": 1.4, "Walk": 0.8}
    stance = {**acting.Ruler.stance, "hand_l": (36, 42, 98), "shield": (0, -11, 0)}
    attack = [
        (0.0, {}),
        (0.12, dict(hips=(3, 0, -12), hips_r=(0, 9, -12), body=(0, 14, -6), head=(0, -14, 16), hand_r=(24, -54, 62), aim=(0.6, -0.6, -0.5), hand_l=(38, 44, 98), shield=(0, -22, 0))),
        (0.32, dict(hips=(-6, 0, 2), hips_r=(0, -8, -26), body=(2, -14, -22), head=(0, 2, 42), jaw=(0, 10, 0), hand_r=(-14, -58, 146), aim=(-0.45, -0.45, 0.78), edge=(0.8, 0, 0.6), hand_l=(44, 34, 112), shield=(0, 20, 0), foot_r=(-16, -6, 0, 6))),
        (0.46, dict(hips=(-12, 0, 5), hips_r=(0, -14, -30), body=(3, -22, -27), head=(0, 7, 48), jaw=(0, 24, 0), hand_r=(-22, -40, 168), aim=(-0.86, -0.12, 0.48), edge=(0.5, 0, 0.85), hand_l=(48, 28, 116), shield=(0, 32, 0), foot_l=(20, 5, 14, -18), foot_r=(-17, -6, 0, 12))),
        (0.545, dict(hips=(-14, 0, 7), hips_r=(0, -16, -32), body=(3, -25, -29), head=(0, 8, 51), jaw=(0, 32, 0), hand_r=(-27, -36, 169), aim=(-0.95, -0.06, 0.28), edge=(0.3, 0, 0.95), hand_l=(49, 26, 117), shield=(0, 36, 0), foot_l=(22, 5, 20, -22), foot_r=(-17, -6, 2, 18))),
        (0.60, dict(hips=(22, 0, -24), hips_r=(0, 25, 16), body=(0, 38, 14), head=(0, -40, -18), jaw=(0, 42, 0), hand_r=(56, -18, 66), aim=(0.96, 0.05, -0.28), edge=(0.3, 0, 0.95), hand_l=(-16, 66, 104), shield=(20, -58, 0), foot_l=(42, 7, 0, 0), foot_r=(-17, -6, 5, 36)), "fast"),
        (0.66, dict(hips=(22, 0, -19), hips_r=(0, 22, 17), body=(0, 33, 16), head=(0, -40, -20), jaw=(0, 30, 0), hand_r=(54, -14, 70), aim=(0.97, 0.08, -0.22), edge=(0.22, 0, 0.97), hand_l=(-18, 66, 108), shield=(24, -52, 0), foot_l=(42, 7, 0, 0), foot_r=(-17, -6, 5, 38)), "out"),
        (0.78, dict(hips=(23, 0, -27), hips_r=(0, 27, 15), body=(0, 42, 13), head=(0, -46, -10), jaw=(0, 8, 0), hand_r=(50, -16, 58), aim=(0.94, 0.05, -0.36), edge=(0.36, 0, 0.94), hand_l=(-10, 64, 100), shield=(8, -66, 0), foot_l=(42, 7, 0, 0), foot_r=(-17, -6, 5, 36))),
        (0.90, dict(hips=(8, 0, -12), hips_r=(0, 12, -8), body=(0, 20, -4), head=(0, -18, 14), hand_r=(28, -44, 72), aim=(0.84, -0.3, -0.4), edge=(0.5, 0.6, 0.6), hand_l=(26, 48, 96), shield=(0, -30, 0), foot_l=(26, 5, 7, 0), foot_r=(-14, -5, 0, 12))),
        (1.0, {}),
    ]
    # He drinks to you. Then he shares it
    cast = [
        (0.0, {}),
        (0.16, dict(hips=(0, 0, -4), hips_r=(0, 2, 2), body=(0, 4, 8), head=(0, 0, -14), jaw=(0, 18, 0), hand_r=(28, -44, 104), aim=(0.12, -0.1, -1), edge=(0.2, 0.95, 0), hand_l=(40, 8, 122), shield=(0, -38, -20))),
        (0.28, dict(hips=(-3, 0, 0), hips_r=(0, -4, 4), body=(0, -10, 10), head=(0, -24, -10), jaw=(0, 34, 0), hand_r=(30, -42, 112), aim=(0.1, -0.1, -1), edge=(0.2, 0.95, 0), hand_l=(34, 8, 134), shield=(0, -62, -20))),
        (0.44, dict(hips=(-8, 0, 3), hips_r=(0, -10, 22), body=(0, -17, 18), head=(0, -12, -26), jaw=(0, 16, 0), hand_r=(30, -40, 121), aim=(0.1, -0.1, -1), edge=(0.2, 0.95, 0), hand_l=(-2, 50, 168), shield=(0, 26, 0), foot_r=(-15, -5, 0, 10))),
        (0.545, dict(hips=(-10, 0, 4), hips_r=(0, -12, 25), body=(0, -19, 21), head=(0, -12, -30), jaw=(0, 24, 0), hand_r=(30, -40, 123), aim=(0.1, -0.1, -1), edge=(0.2, 0.95, 0), hand_l=(-8, 52, 172), shield=(0, 28, 0), foot_r=(-15, -5, 0, 12))),
        (0.60, dict(hips=(12, 0, -14), hips_r=(0, 16, -18), body=(0, 24, -18), head=(0, -28, 22), jaw=(0, 42, 0), hand_r=(38, -36, 90), aim=(0.1, -0.05, -1), edge=(0.2, 0.95, 0), hand_l=(66, 14, 102), shield=(0, 84, -10), foot_l=(26, 5, 0, 0), foot_r=(-15, -5, 3, 26)), "fast"),
        (0.68, dict(hips=(13, 0, -15), hips_r=(0, 17, -26), body=(0, 25, -26), head=(0, -28, 32), jaw=(0, 34, 0), hand_r=(38, -36, 90), aim=(0.1, -0.05, -1), edge=(0.2, 0.95, 0), hand_l=(56, -14, 92), shield=(0, 96, -26), foot_l=(26, 5, 0, 0), foot_r=(-15, -5, 3, 28)), "out"),
        (0.84, dict(hips=(7, 0, -9), hips_r=(0, 10, -18), body=(0, 15, -14), head=(0, -18, 26), jaw=(0, 8, 0), hand_r=(32, -42, 92), aim=(0.3, -0.2, -0.9), edge=(0.3, 0.9, 0), hand_l=(44, 18, 92), shield=(0, 20, 0), foot_l=(22, 5, 2, 0), foot_r=(-14, -5, 1, 14))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.22, dict(hips=(-10, 0, -5), hips_r=(0, -9, 6), body=(6, -20, 10), head=(-10, -26, 28), jaw=(0, 36, 0), hand_r=(4, -58, 88), aim=(0.4, -0.85, -0.1), edge=(0.5, 0.8, 0), hand_l=(18, 60, 122), shield=(-16, 24, 0), foot_r=(-20, -6, 0, 0)), "out"),
        (0.6, dict(hips=(-4, 0, -12), hips_r=(0, 6, -8), body=(4, 20, 0), head=(-4, 12, 14), jaw=(0, 12, 0), hand_r=(12, -54, 76), aim=(0.6, -0.7, -0.4), edge=(0.5, 0.8, 0), hand_l=(34, 44, 88), shield=(0, -26, 0), foot_r=(-20, -6, 0, 0))),
        (1.0, {}),
    ]
    # Down on his knees. One last toast, and the arm is no longer strong enough for it
    death = [
        (0.0, {}),
        (0.12, dict(hips=(-12, 0, 2), hips_r=(0, -14, 6), body=(5, -26, 8), head=(-8, -32, 22), jaw=(0, 46, 0), hand_r=(0, -58, 96), aim=(0.3, -0.85, 0.1), edge=(0.5, 0.8, 0), hand_l=(10, 62, 128), shield=(-20, 30, 0), foot_r=(-20, -6, 0, 0)), "out"),
        (0.30, dict(hips=(0, 0, -34), hips_r=(0, 2, 0), body=(0, 8, 0), head=(0, 4, 0), jaw=(0, 24, 0), hand_r=(38, -14, 104), aim=(0.1, 0, -1), edge=(0, 1, 0), hand_l=(34, 44, 88), shield=(0, -12, 0), foot_l=(-18, 4, 0, 72), foot_r=(-22, -4, 0, 72)), "fast"),
        (0.36, dict(hips=(0, 0, -31), hips_r=(0, 0, 0), body=(0, 2, 0), head=(0, -6, 0), jaw=(0, 16, 0), hand_r=(38, -14, 108), aim=(0.1, 0, -1), edge=(0, 1, 0), hand_l=(36, 44, 98), shield=(0, -4, 0), foot_l=(-18, 4, 0, 72), foot_r=(-22, -4, 0, 72)), "out"),
        (0.54, dict(hips=(-1, 0, -34), hips_r=(0, -3, 6), body=(0, -12, 10), head=(0, -26, -14), jaw=(0, 30, 0), hand_r=(38, -14, 110), aim=(0.1, 0, -1), edge=(0, 1, 0), hand_l=(20, 44, 156), shield=(0, 14, 0), foot_l=(-18, 4, 0, 72), foot_r=(-22, -4, 0, 72))),
        (0.64, dict(hips=(-1, 0, -35), hips_r=(0, -3, 6), body=(2, -11, 10), head=(4, -24, -12), jaw=(0, 20, 0), hand_r=(38, -14, 109), aim=(0.1, 0, -1), edge=(0, 1, 0), hand_l=(22, 46, 150), shield=(10, 26, 0), foot_l=(-18, 4, 0, 72), foot_r=(-22, -4, 0, 72))),
        (0.76, dict(hips=(3, 0, -38), hips_r=(0, 12, 0), body=(0, 32, 8), head=(6, 24, 6), jaw=(0, 32, 0), hand_r=(40, -12, 94), aim=(0.1, 0, -1), edge=(0, 1, 0), hand_l=(34, 52, 58), shield=(60, 40, 0), foot_l=(-18, 4, 0, 72), foot_r=(-22, -4, 0, 72)), "fast"),
        (0.82, dict(hips=(3, 0, -37), hips_r=(0, 10, 0), body=(0, 28, 8), head=(6, 26, 8), jaw=(0, 26, 0), hand_r=(40, -12, 96), aim=(0.1, 0, -1), edge=(0, 1, 0), hand_l=(34, 52, 62), shield=(70, 30, 0), foot_l=(-18, 4, 0, 72), foot_r=(-22, -4, 0, 72)), "out"),
        (1.0, dict(hips=(3, 0, -38), hips_r=(2, 13, 0), body=(3, 38, 9), head=(10, 38, 10), jaw=(0, 30, 0), hand_r=(40, -12, 91), aim=(0.1, 0, -1), edge=(0, 1, 0), hand_l=(32, 54, 54), shield=(80, 30, 0), foot_l=(-18, 4, 0, 72), foot_r=(-22, -4, 0, 72))),
    ]

    def idle(self, stance, t):
        """Turns the cup in his fingers, and looks into it."""
        b, look = breath(t), bump(t, 0.46, 0.62, 0.9)
        return plus(stance, hips=(0, 1.6 * swing(t), -1.6 * b), hips_r=(1.2 * swing(t), 0, 0), body=(0, 4 * b, 3 * swing(t) + 5 * look), head=(0, -4 * b + 16 * look, 4 * swing(t) - 34 * look), jaw=(0, 7 * b, 0),
                    hand_r=(0, 0, 2 * b), aim=(0, 0.04 * swing(t), 0.04 * swing(t)), hand_l=(3 * look, -3 * look, 3 * b + 5 * look), shield=(4 * swing(t, 2), 3 * swing(t, 2, 0.25) - 3 - 3 * b, 0))

    def walk(self, stance, t):
        pose = super().walk(stance, t)
        step = swing(t, 1, 0.25)
        # Whatever the rest of him does, the cup stays level
        return {**pose, "hand_l": (36 - 3 * step, 42, 98 + 2 * swing(t, 2)), "shield": (6 * swing(t) + 0.0, -14 - 4 * max(0.0, 1 - ((t * 2) % 1.0) * 3.5), 6 * step)}


# Seraphine
#
# Channels of her own, next to those of acting.py:
#     hem      how far the hem has been left behind (x, y), how far it has turned around her in degrees, and how much wider it lies
#     ripple   height and phase of a wave that runs around the hem
#     wings    how far the unfinished gown is opened (-1 folded forward, 1 wide), and how far it is raised in degrees
#     hand2, hand3, turn2, turn3   see six_arms()

HEMS = 8


def six_arms(stage, world, pose):
    """What cloth() does, and the four arms that were sewn to her. hand2 is the pair above, hand3 the one below. turn is for what they hold."""
    cloth(stage, world, pose)
    chest, middle = world["body"]
    for pair, lift in ((2, 0.55), (3, -0.25)):
        for s, side in (("l", 1), ("r", -1)):
            palm = f"palm{pair}_{s}"
            target = middle + chest @ (np.array(pose[f"hand{pair}_{s}"], float) - stage.rest["body"])
            reach = stage.limb(world, f"arm{pair}_{s}", f"fore{pair}_{s}", palm, target, chest @ np.array([-0.5, side * 0.8, lift]))
            x, y, z = pose[f"turn{pair}"]
            world[palm] = (chest @ acting.matrix((side * x, y, side * z)), reach)


def cloth(stage, world, pose):
    """The hem of a gown that lies on the floor, and the two wings of the one that was never finished."""
    dx, dy, turn, wide = pose["hem"]
    high, phase = pose["ripple"]
    hips = world["hips"][1] - stage.rest["hips"]
    for k in range(HEMS):
        bone = f"hem_{k}"
        rest = stage.rest[bone]
        a = math.tau * k / HEMS
        lift = high * (0.5 + 0.5 * math.sin(a + math.tau * phase))
        out = np.array([math.cos(a), math.sin(a), 0.0]) * (wide + 0.5 * lift)
        spin = acting.matrix((0, 0, turn))
        world[bone] = (spin, spin @ (rest + out) + np.array([hips[0] * 0.55 + dx, hips[1] * 0.55 + dy, lift]))
    # The waist of the gown follows her lean only in part, or a wide skirt would dip into the floor
    world["waist"] = (acting.matrix([a * 0.4 for a in pose["hips_r"]]), stage.place(world, "waist"))
    body = world["body"][0]
    world["shroud"] = (body, stage.place(world, "shroud"))
    opened, raised = pose["wings"]
    for side, s in ((1, "l"), (-1, "r")):
        world[f"shroud_{s}"] = (body @ acting.matrix((side * raised * 0.5, 0, -side * 26 * (1 - opened) * 0.5)), stage.place(world, f"shroud_{s}"))
        world[f"span_{s}"] = (world[f"shroud_{s}"][0] @ acting.matrix((side * raised * 0.5, 0, -side * 26 * (1 - opened) * 0.5)), stage.place(world, f"span_{s}"))


def pairs(above, below, turn2=(0, 0, 0), turn3=(0, 0, 0)):
    """Channels for the borrowed arms, the same on both sides."""
    flip = lambda p: (p[0], -p[1], p[2])
    return dict(hand2_l=above, hand2_r=flip(above), hand3_l=below, hand3_r=flip(below), turn2=turn2, turn3=turn3)


READY = pairs((-4, 124, 372), (34, 132, 238))
# As the arms of a puppet when nobody plays with it
LIMP = pairs((30, 110, 250), (40, 104, 204), (0, -66, 0), (0, 10, 0))


class Weaver(acting.Actor):
    """She does not walk, she is drawn along, and the gown follows a moment later. Only the hands are quick, and the four that are not
    hers are never quite together with her own."""

    speed = 200.0
    seconds = {**acting.Actor.seconds, "Attack": 1.5, "Cast": 1.5, "Walk": 1.1, "Death": 1.6, "Wake": 2.4, "Sleep": 3.0, "Tear": 2.0, "Hit": 0.5}
    stance = dict(hips=(0, 0, 0), hips_r=(0, 2, 0), body=(0, 4, 0), head=(0, -2, 0), hand_r=(50, -78, 236), hand_l=(44, 84, 222), hem=(0, 0, 0, 0), ripple=(3, 0), wings=(0.4, 0))
    # On her knees before the loom. What holds her arms up are her own threads.
    asleep = dict(hips=(0, 0, -112), hips_r=(0, 3, 0), body=(0, 10, 0), head=(4, 34, 10), hand_r=(4, -112, 368), hand_l=(4, 112, 374), hem=(0, 0, 0, 26))
    # A needle out of the air behind her, and into the floor.
    attack = [
        (0.0, {}),
        (0.22, dict(hips=(-6, 0, -6), hips_r=(0, 0, -14), body=(0, -2, -16), head=(0, -4, 26), hand_r=(-22, -92, 318), hand_l=(66, 52, 262), hem=(4, 0, 6, 0))),
        (0.46, dict(hips=(-16, 0, 4), hips_r=(0, -7, -20), body=(0, -13, -24), head=(0, 4, 40), hand_r=(-40, -62, 384), hand_l=(88, 34, 292), hem=(10, 0, 14, 2), ripple=(5, 0.1), wings=(0.9, 10))),
        (0.54, dict(hips=(-19, 0, 6), hips_r=(0, -9, -22), body=(0, -16, -26), head=(0, 6, 44), hand_r=(-46, -56, 388), hand_l=(92, 30, 296), hem=(12, 0, 16, 2), ripple=(6, 0.12), wings=(1, 14))),
        (0.60, dict(hips=(30, 0, -24), hips_r=(0, 13, 18), body=(0, 25, 20), head=(0, -24, -28), hand_r=(96, -26, 218), hand_l=(-30, 104, 250), hem=(-16, 0, -12, 4), ripple=(16, 0.5), wings=(-0.2, -8)), "fast"),
        (0.72, dict(hips=(32, 0, -28), hips_r=(0, 15, 22), body=(0, 29, 24), head=(0, -27, -34), hand_r=(90, 6, 200), hand_l=(-34, 106, 246), hem=(-8, 0, -18, 6), ripple=(10, 0.75), wings=(-0.1, -6)), "out"),
        (0.86, dict(hips=(18, 0, -14), hips_r=(0, 9, 8), body=(0, 15, 8), head=(0, -14, -12), hand_r=(70, -40, 212), hand_l=(8, 98, 230), hem=(-2, 0, -6, 3), ripple=(4, 0.9))),
        (1.0, dict(ripple=(3, 1))),
    ]
    # Both hands go up to where the threads come from, and haul.
    cast = [
        (0.0, {}),
        (0.26, dict(hips=(4, 0, -18), hips_r=(0, 5, 0), body=(0, 14, 0), head=(0, 8, 0), hand_r=(56, -22, 250), hand_l=(56, 22, 250), hem=(0, 0, 0, 4))),
        (0.46, dict(hips=(-10, 0, 8), hips_r=(0, -6, 0), body=(0, -14, 0), head=(0, -24, 0), hand_r=(20, -64, 408), hand_l=(20, 64, 408), hem=(6, 0, 0, -3), ripple=(5, 0.0), wings=(0.9, 16))),
        (0.54, dict(hips=(-13, 0, 11), hips_r=(0, -7, 0), body=(0, -17, 0), head=(0, -27, 0), hand_r=(14, -68, 412), hand_l=(14, 68, 412), hem=(8, 0, 0, -4), ripple=(6, 0.0), wings=(1, 20))),
        (0.60, dict(hips=(20, 0, -34), hips_r=(0, 10, 0), body=(0, 22, 0), head=(0, -20, 0), hand_r=(50, -114, 226), hand_l=(50, 114, 226), hem=(-8, 0, 0, 14), ripple=(14, 0.25), wings=(-0.1, -10)), "fast"),
        (0.72, dict(hips=(21, 0, -38), hips_r=(0, 11, 0), body=(0, 24, 0), head=(0, -24, 4), hand_r=(38, -122, 220), hand_l=(38, 122, 220), hem=(-4, 0, 0, 15), ripple=(8, 0.5), wings=(0, -8)), "out"),
        (0.86, dict(hips=(12, 0, -20), hips_r=(0, 7, 0), body=(0, 13, 0), head=(0, -14, 0), hand_r=(46, -102, 226), hand_l=(44, 104, 222), hem=(0, 0, 0, 7), ripple=(3, 0.7))),
        (1.0, dict(ripple=(3, 1))),
    ]
    # Takes hold of the cloth in front of her, tears it apart over her head and stands there in it.
    tear = [
        (0.0, {}),
        (0.18, dict(hips=(10, 0, -30), hips_r=(0, 8, 0), body=(0, 30, 0), head=(0, 16, 0), hand_r=(60, 26, 268), hand_l=(64, -24, 254), hem=(0, 0, 0, 8), wings=(-1, -20))),
        (0.34, dict(hips=(12, 0, -36), hips_r=(0, 9, 4), body=(0, 34, 6), head=(0, 20, -8), hand_r=(58, 32, 264), hand_l=(62, -30, 250), hem=(0, 0, 0, 10), wings=(-1, -24))),
        (0.46, dict(hips=(-14, 0, 14), hips_r=(0, -8, 0), body=(0, -20, 0), head=(0, -30, 0), hand_r=(-8, -120, 366), hand_l=(-8, 120, 366), hem=(8, 0, 0, -4), ripple=(20, 0.2), wings=(1, 30)), "fast"),
        (0.60, dict(hips=(-17, 0, 17), hips_r=(0, -9, 3), body=(0, -23, 4), head=(0, -34, 8), hand_r=(-14, -124, 372), hand_l=(-14, 124, 372), hem=(10, 0, 0, -4), ripple=(12, 0.6), wings=(1, 34)), "out"),
        (0.78, dict(hips=(-16, 0, 16), hips_r=(0, -8, -3), body=(0, -21, -4), head=(0, -33, -8), hand_r=(-12, -124, 368), hand_l=(-12, 124, 368), hem=(8, 0, 0, -2), ripple=(8, 0.85), wings=(1, 30))),
        (1.0, dict(ripple=(3, 1))),
    ]
    hit = [
        (0.0, {}),
        (0.25, dict(hips=(-12, 0, -4), hips_r=(3, -5, 8), body=(5, -13, 10), head=(-10, -12, 16), hand_r=(30, -104, 262), hand_l=(18, 110, 254), hem=(6, 0, 4, 0), ripple=(5, 0.3)), "out"),
        (1.0, dict(ripple=(3, 1))),
    ]
    # Every thread in her is pulled at once. Then nobody holds her any more, and the gown comes down around her.
    death = [
        (0.0, {}),
        (0.16, dict(hips=(-16, 0, 22), hips_r=(0, -11, 0), body=(0, -28, 0), head=(0, -38, 10), hand_r=(-20, -126, 346), hand_l=(-20, 126, 346), hem=(0, 0, 0, -14), ripple=(10, 0.2), wings=(1, 34)), "out"),
        (0.30, dict(hips=(-18, 0, 24), hips_r=(4, -12, 8), body=(6, -30, 8), head=(10, -40, 16), hand_r=(-10, -122, 366), hand_l=(-26, 124, 340), hem=(0, 0, 0, -14), ripple=(12, 0.7), wings=(1, 36))),
        (0.52, dict(hips=(6, 4, -118), hips_r=(6, 6, 10), body=(6, 18, 6), head=(6, 20, 10), hand_r=(44, -92, 236), hand_l=(38, 98, 232), hem=(0, 0, 10, 34), ripple=(18, 1.0), wings=(0.4, -20)), "fast"),
        (0.62, dict(hips=(8, 6, -108), hips_r=(10, 8, 14), body=(12, 12, 8), head=(14, 6, 16), hand_r=(50, -84, 224), hand_l=(44, 96, 220), hem=(0, 0, 10, 38), ripple=(6, 1.2), wings=(0.3, -30)), "out"),
        (0.84, dict(hips=(22, 16, -136), hips_r=(24, 30, 26), body=(18, 40, 10), head=(14, 16, 26), hand_r=(78, -74, 262), hand_l=(66, 88, 256), hem=(0, 0, 14, 46), wings=(0.2, -44)), "fast"),
        (1.0, dict(hips=(24, 18, -140), hips_r=(26, 32, 28), body=(20, 44, 10), head=(16, 20, 32), hand_r=(80, -72, 264), hand_l=(68, 86, 258), hem=(0, 0, 14, 48), wings=(0.2, -46))),
    ]
    # The head first. She tears one arm down and then the other, and gets up in one piece, as if on a string.
    wake = [
        (0.0, asleep),
        (0.14, {**asleep, "head": (-4, 10, -8), "body": (0, 8, 2)}),
        (0.26, {**asleep, "hips": (4, 0, -108), "body": (0, 12, 10), "head": (0, -16, -14), "hand_l": (0, 116, 378)}),
        (0.33, {**asleep, "hips": (8, 0, -100), "hips_r": (0, 6, -8), "body": (0, 18, -14), "head": (0, -14, 10), "hand_l": (70, 74, 240)}, "fast"),
        (0.44, {**asleep, "hips": (4, 0, -92), "hips_r": (0, 4, 4), "body": (0, 14, 6), "head": (0, -14, 0), "hand_l": (58, 88, 224), "hem": (0, 0, 0, 22)}),
        (0.50, dict(hips=(8, 0, -74), hips_r=(0, 7, 10), body=(0, 17, 14), head=(0, -16, -12), hand_r=(74, -72, 240), hand_l=(54, 92, 222), hem=(0, 0, 0, 18), ripple=(10, 0.2)), "fast"),
        (0.70, dict(hips=(-12, 0, 16), hips_r=(0, -7, 0), body=(0, -15, 0), head=(0, -26, 0), hand_r=(6, -122, 306), hand_l=(6, 122, 306), hem=(4, 0, 0, -6), ripple=(12, 0.7), wings=(0.9, 14))),
        (0.86, dict(hips=(-11, 0, 14), hips_r=(0, -6, 2), body=(0, -13, 3), head=(0, -28, 6), hand_r=(4, -124, 312), hand_l=(4, 124, 312), hem=(3, 0, 0, -5), ripple=(6, 0.9), wings=(0.9, 12))),
        (1.0, dict(ripple=(3, 1))),
    ]

    # The borrowed arms have keys of their own, a little late
    others = {
        "Attack": [
            (0.0, {}),
            (0.16, pairs((14, 112, 340), (54, 96, 224), (0, 12, 0))),
            (0.36, pairs((-52, 122, 392), (10, 146, 250), (10, -24, 0), (0, -20, 20))),
            (0.545, pairs((-66, 112, 404), (-8, 152, 262), (14, -40, 0), (0, -34, 34))),
            (0.60, pairs((116, 58, 296), (92, 92, 206), (-8, 22, 0), (0, 14, -16)), "fast"),
            (0.67, pairs((120, 46, 276), (96, 82, 200), (-10, 30, 0), (0, 18, -22)), "out"),
            (0.80, pairs((108, 60, 282), (84, 100, 208), (-6, 20, 0), (0, 12, -10))),
            (1.0, {}),
        ],
        "Cast": [
            (0.0, {}),
            (0.20, pairs((34, 80, 330), (72, 54, 222), (0, 16, 0), (0, 10, -20))),
            (0.42, pairs((-24, 150, 410), (4, 150, 318), (26, -50, 0), (0, -50, 20))),
            (0.545, pairs((-32, 156, 420), (-4, 154, 334), (34, -66, 0), (0, -62, 26))),
            (0.60, pairs((66, 134, 276), (86, 128, 184), (4, 8, 0), (0, 22, 10)), "fast"),
            (0.68, pairs((62, 140, 264), (78, 138, 180), (4, 14, 0), (0, 26, 14)), "out"),
            (0.84, pairs((30, 130, 320), (54, 134, 212), (0, 6, 0), (0, 10, 4))),
            (1.0, {}),
        ],
        "Tear": [
            (0.0, {}),
            (0.34, pairs((58, 44, 326), (84, 30, 236), (-10, 30, -20), (0, 0, -40))),
            (0.47, pairs((-40, 158, 410), (-6, 160, 292), (40, -60, 0), (0, -30, 40)), "fast"),
            (0.62, pairs((-46, 158, 416), (-12, 162, 300), (46, -70, 0), (0, -36, 44)), "out"),
            (0.80, pairs((-42, 158, 410), (-10, 160, 294), (42, -62, 0), (0, -32, 40))),
            (1.0, {}),
        ],
        "Hit": [(0.0, {}), (0.28, pairs((-34, 142, 392), (4, 150, 270), (20, -30, 10), (0, -24, 20)), "out"), (1.0, {})],
        # They let go of her before she falls
        "Death": [
            (0.0, {}),
            (0.13, pairs((-50, 150, 408), (-10, 158, 306), (44, -60, 0), (0, -50, 40)), "out"),
            (0.28, pairs((-40, 156, 398), (4, 154, 300), (60, -40, 20), (0, -60, 20))),
            (0.48, pairs((24, 142, 268), (34, 132, 180), (10, -20, 0), (0, 10, 30)), "fast"),
            (0.62, pairs((20, 146, 290), (30, 138, 190), (20, -30, 10), (0, 0, 40)), "out"),
            (0.82, {**pairs((20, 142, 330), (40, 134, 262), (30, -96, 30), (0, -60, 50)), "hand2_r": (10, -104, 392), "hand3_r": (-10, -96, 358)}, "fast"),
            (1.0, {**pairs((22, 142, 326), (42, 134, 256), (32, -98, 30), (0, -62, 52)), "hand2_r": (10, -100, 396), "hand3_r": (-10, -92, 362)}),
        ],
        "Wake": [
            (0.0, LIMP),
            (0.16, {**LIMP, "hand3_r": (44, -112, 216)}),
            (0.24, {**LIMP, "hand3_r": (70, -92, 236), "hand3_l": (44, 116, 220)}),
            (0.34, {**LIMP, "hand3_r": (60, -116, 232), "hand3_l": (64, 110, 236), "hand2_l": (0, 132, 330), "turn2": (0, -14, 0), "turn3": (0, 0, 0)}),
            (0.48, pairs((10, 120, 350), (60, 110, 226), (0, 4, 0))),
            (0.68, pairs((-40, 154, 408), (-4, 156, 290), (36, -54, 0), (0, -30, 30))),
            (0.84, pairs((-36, 154, 404), (0, 154, 284), (34, -50, 0), (0, -26, 28))),
            (1.0, {}),
        ],
    }

    def pose(self, action, t):
        pose = self.her(action, t)
        if action in self.others:
            pose.update(acting.blend(self.others[action], READY, t))
        elif action == "Sleep":
            b = breath(t)
            pose.update(plus({**READY, **LIMP}, hand2_r=(0, 0, 3 * b), hand2_l=(0, 0, 3 * b), hand3_r=(0, 0, 2 * b), hand3_l=(0, 0, 2 * b)))
        else:
            # The needles go up and down in turn, the shears open the air, and the spool turns
            deep, slow = (1.0, swing(t)) if action == "Idle" else (0.5, swing(t, 1, 0.1) - swing(0, 1, 0.1))
            stitch = lambda p: deep * (swing(t, 2, p) - swing(0, 2, p))
            pose.update(plus(READY, hand2_r=(10 * stitch(0), 4 * slow, 13 * stitch(0.25)), hand2_l=(10 * stitch(0.5), 4 * slow, 13 * stitch(0.75)), hand3_r=(6 * stitch(0.1), 0, 6 * slow), hand3_l=(8 * slow, 5 * stitch(0.3), 5 * stitch(0.6)),
                             turn2=(0, 7 * slow, 0), turn3=(0, 6 * slow, 9 * stitch(0.2))))
        return pose

    def her(self, action, t):
        if action == "Sleep":
            breath = 0.5 - 0.5 * math.cos(math.tau * t)
            return plus({**acting.DEFAULTS, **self.stance, **self.asleep}, hips=(0, 0, 3 * breath), body=(0, -3 * breath, 0), head=(0, -4 * breath, 0))
        return super().pose(action, t)

    def idle(self, stance, t):
        """Her fingers never stop. The cloth breathes with whatever is in it."""
        b, look = 0.5 - 0.5 * math.cos(math.tau * t), bump(t, 0.42, 0.56, 0.86)
        return plus(stance, hips=(0, 3 * swing(t), -4 * b), hips_r=(1.2 * swing(t), 0, 2 * swing(t)), body=(0, 3.5 * b, 3 * swing(t)), head=(9 * look, -3 * b + 3 * look, 16 * look), hand_r=(4 * swing(t, 2), 5 * swing(t), 9 * b + 3 * swing(t, 3)),
                    hand_l=(-4 * swing(t, 2), 5 * swing(t), 7 * b - 3 * swing(t, 3)), ripple=(0, t), hem=(0, 0, 1.5 * swing(t), 0), wings=(0.25 * swing(t), 6 * swing(t)))

    def walk(self, stance, t):
        """Drawn forward by the chest, in one long pull after the other."""
        pull = 0.5 - 0.5 * math.cos(math.tau * 2 * t)
        return plus(stance, hips=(8 + 5 * pull, 5 * swing(t), 5 * pull - 3), hips_r=(2.5 * swing(t), 6, 5 * swing(t)), body=(-2 * swing(t), 6 - 4 * pull, -6 * swing(t)), head=(0, -8 + 3 * pull, 2 * swing(t)), hand_r=(-18 + 8 * swing(t), -10, 4 * pull), hand_l=(-14 - 8 * swing(t), 10, 4 * pull),
                    hem=(-20 - 7 * swing(t, 2, 0.1), 4 * swing(t, 1, -0.12), 4 * swing(t, 1, -0.1), 0), ripple=(6, t), wings=(-0.5 + 0.2 * swing(t, 2), 6 * swing(t, 1, 0.1)))


# Twice as many frames where there is twice as much to see. The game stretches a clip to the time it needs
SLEEPS = {"Sleep": (90, True), "Wake": (90, False), "Attack": (36, False), "Cast": (36, False), "Death": (51, False)}
MORE = {**dict.fromkeys(("oak", "broodmother", "gatekeeper"), SLEEPS), "weaver": {**SLEEPS, "Tear": (60, False)}, "lord": {name: SLEEPS[name] for name in ("Attack", "Cast", "Death")}}
ACTORS = dict(oak=Oak, broodmother=Broodmother, gatekeeper=Gatekeeper, weaver=Weaver, lord=grown(Lord, (0, 58, 112, 162, 230), (0, 70, 118, 156, 222), (1.02, 0.98), 1.12, (1.1, 1.1, 1.2)))
