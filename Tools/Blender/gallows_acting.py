"""Performances of those who live at the Gallows Gate, with the machinery of acting.py. Registered by animations.py."""

import math

import numpy as np

import acting
from acting import bump, ease, plus, swing


def late(t, by=0.1):
    """A swing that follows behind another one, and is at rest when the clip begins."""
    return swing(t, 1, by) - swing(0, 1, by)


class Hangman(acting.Actor):
    """Moves as if somebody still held him up by the neck: on his toes, late in every limb. Only the rope in his hand is awake.

    Cast throws the noose. Attack hauls in whoever is in it, hand over hand, and then pulls it tight.
    """

    speed = 200.0
    seconds = {**acting.Actor.seconds, "Attack": 1.5, "Cast": 1.5, "Walk": 0.8}
    stance = dict(hips=(0, 0, 3), hips_r=(0, 4, -8), body=(4, 7, -4), head=(-6, -4, 10), hand_r=(21, -33, 66), hand_l=(7, 27, 54), foot_l=(5, 1, 2, 26), foot_r=(-6, -1, 3, 30))
    cast = [
        (0.0, {}),
        (0.14, dict(hips=(-4, 0, 1), hips_r=(0, -2, -22), body=(0, -2, -14), head=(-4, -4, 30), hand_r=(4, -44, 92), hand_l=(22, 20, 78))),
        (0.26, dict(hips=(-5, 0, 2), hips_r=(0, -4, -20), body=(0, -6, -14), head=(-4, -4, 30), hand_r=(14, -30, 134), hand_l=(26, 16, 88))),
        (0.34, dict(hips=(-6, 0, 2), hips_r=(0, -5, -22), body=(0, -7, -16), head=(-4, -4, 34), hand_r=(-8, -24, 138), hand_l=(28, 15, 90))),
        (0.42, dict(hips=(-6, 0, 2), hips_r=(0, -5, -24), body=(0, -8, -18), head=(-4, -4, 36), hand_r=(12, -18, 138), hand_l=(29, 14, 92))),
        (0.53, dict(hips=(-9, 0, 0), hips_r=(0, -8, -30), body=(-3, -12, -24), head=(-4, 0, 46), hand_r=(-22, -36, 128), hand_l=(32, 12, 94), foot_r=(-13, -2, 2, 20))),
        (0.60, dict(hips=(14, 0, -7), hips_r=(0, 15, 16), body=(4, 20, 18), head=(-2, -24, -24), hand_r=(50, -12, 102), hand_l=(-4, 36, 70), foot_l=(23, 2, 0, 0), foot_r=(-13, -2, 3, 32)), "fast"),
        (0.72, dict(hips=(15, 0, -8), hips_r=(0, 15, 18), body=(4, 20, 20), head=(-2, -24, -26), hand_r=(52, -10, 100), hand_l=(2, 34, 70), foot_l=(23, 2, 0, 0), foot_r=(-13, -2, 3, 32)), "out"),
        (0.86, dict(hips=(10, 0, -5), hips_r=(0, 10, 6), body=(4, 14, 8), head=(-4, -14, -6), hand_r=(38, -22, 86), hand_l=(8, 30, 62), foot_l=(20, 2, 0, 6), foot_r=(-10, -1, 3, 30))),
        (1.0, {}),
    ]
    attack = [
        (0.0, {}),
        (0.10, dict(hips=(7, 0, -7), hips_r=(0, 10, 10), body=(0, 16, 10), head=(0, -18, -12), hand_r=(50, -8, 92), hand_l=(40, 6, 84), foot_l=(22, 2, 0, 0), foot_r=(-12, -2, 0, 10))),
        (0.22, dict(hips=(-8, 0, -11), hips_r=(0, -10, -14), body=(0, -6, -16), head=(0, -2, 26), hand_r=(8, -34, 84), hand_l=(50, 2, 92), foot_l=(22, 2, 0, 0), foot_r=(-12, -2, 0, 0)), "out"),
        (0.34, dict(hips=(-8, 0, -11), hips_r=(0, -10, 14), body=(0, -6, 16), head=(0, -2, -26), hand_r=(50, -4, 92), hand_l=(8, 34, 84), foot_l=(22, 2, 0, 0), foot_r=(-12, -2, 0, 0)), "out"),
        (0.46, dict(hips=(-9, 0, -11), hips_r=(0, -12, -14), body=(0, -8, -16), head=(0, -2, 26), hand_r=(6, -34, 86), hand_l=(44, 4, 96), foot_l=(22, 2, 0, 0), foot_r=(-12, -2, 0, 0)), "out"),
        (0.54, dict(hips=(4, 0, -6), hips_r=(0, 6, 0), body=(0, 8, 0), head=(0, -14, 0), hand_r=(38, -5, 104), hand_l=(38, 5, 104), foot_l=(22, 2, 0, 0), foot_r=(-12, -2, 0, 10))),
        (0.60, dict(hips=(-7, 0, -8), hips_r=(0, -14, 0), body=(0, -14, 0), head=(0, -18, 0), hand_r=(14, -42, 112), hand_l=(14, 42, 112), foot_l=(20, 2, 0, 0), foot_r=(-12, -2, 0, 0)), "fast"),
        (0.76, dict(hips=(-7, 0, -8), hips_r=(0, -14, 3), body=(0, -14, 4), head=(0, -18, 8), hand_r=(13, -44, 113), hand_l=(13, 44, 113), foot_l=(20, 2, 0, 0), foot_r=(-12, -2, 0, 0))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.24, dict(hips=(-8, 0, 2), hips_r=(6, -14, 16), body=(8, -20, 18), head=(18, -20, -16), hand_r=(2, -44, 88), hand_l=(18, 40, 86), foot_r=(-14, -2, 2, 20)), "out"),
        (0.55, dict(hips=(-5, 0, -2), hips_r=(2, 4, 4), body=(4, 10, 6), head=(-14, 10, 12), hand_r=(14, -34, 68), hand_l=(14, 30, 64), foot_r=(-14, -2, 2, 20))),
        (1.0, {}),
    ]
    # Jerked upwards once, as on the day itself. Then somebody cuts the rope.
    death = [
        (0.0, {}),
        (0.18, dict(hips=(-3, 0, 26), hips_r=(0, -6, 10), body=(0, -14, 6), head=(0, -34, 10), hand_r=(4, -28, 72), hand_l=(4, 28, 72), limp=(1,)), "out"),
        (0.30, dict(hips=(-3, 0, 27), hips_r=(6, -2, -12), body=(0, -6, -8), head=(0, -38, -8), hand_r=(6, -26, 58), hand_l=(6, 26, 56), limp=(1,))),
        (0.52, dict(hips=(-4, 2, -46), hips_r=(0, 22, 4), body=(0, 30, 0), head=(10, 20, 10), hand_r=(14, -34, 60), hand_l=(16, 34, 60), foot_l=(16, 10, 0, 0), foot_r=(-16, -12, 0, 50)), "fast"),
        (0.72, dict(hips=(-2, 12, -58), hips_r=(62, 40, 12), body=(10, 12, 0), head=(-10, 10, 20), hand_r=(34, -30, 84), hand_l=(30, 40, 90), foot_l=(10, 12, 2, 0), foot_r=(-8, 2, 4, 0), limp=(1,))),
        (1.0, dict(hips=(-2, 14, -61), hips_r=(82, 40, 14), body=(8, 10, 0), head=(-18, 12, 24), hand_r=(36, -26, 82), hand_l=(30, 42, 86), foot_l=(8, 10, 0, 0), foot_r=(-10, 2, 0, 0), limp=(1,))),
    ]

    def idle(self, stance, t):
        """Turns slowly to and fro, as they do."""
        jerk = bump(t, 0.60, 0.65, 0.84)
        return plus(stance, hips=(0, 2.4 * swing(t), 1.2 * swing(t, 2) + 1.5 * jerk), hips_r=(2.5 * swing(t), 0, 9 * swing(t)), body=(2 * late(t), -5 * jerk, 4 * late(t)), head=(9 * jerk, -9 * jerk, -6 * swing(t)),
                    hand_r=(3 * late(t), 2 * late(t), 2 * jerk), hand_l=(-3 * late(t), 2 * late(t), 4 * jerk))

    def walk(self, stance, t):
        """Lifted by the neck at every step, set down again a little further on."""
        step, lift = swing(t, 1, 0.25), 0.5 - 0.5 * math.cos(2 * math.tau * t)
        feet = acting.walk_feet(t, 15, 8, (2, 1), (-1, -1), 24)
        feet = {name: (x, y, z + 1.5, pitch * 0.5 + 24) for name, (x, y, z, pitch) in feet.items()}
        return {**plus(stance, hips=(3, 2.5 * swing(t), 4.5 * lift - 2), hips_r=(5 * swing(t), 5, 12 * step), body=(-4 * swing(t), 4, -9 * step), head=(-9 * swing(t, 1, 0.12), -6 - 7 * lift, 5 * step),
                       hand_r=(6 * step, 0, 5 + 3 * lift), hand_l=(-10 * step, 0, 2 + 3 * lift)), **feet}


# Crows

def flock(stage, world, pose):
    """Places every bird of a flock. fly_<i>: place, heading, nose down, lean, and how far the wings are up and folded back."""
    headings = stage.model.headings
    for i, rest_yaw in enumerate(headings):
        x, y, z, yaw, pitch, roll, up, back = pose[f"fly_{i}"]
        turn, still = acting.matrix((roll, pitch, yaw)), acting.matrix((0, 0, rest_yaw)).T
        at = np.array([x, y, z], float)
        bird = f"crow_{i}"
        world[bird] = (turn @ still, at)
        for side, s in ((1, "l"), (-1, "r")):
            wing = f"wing_{i}{s}"
            root = at + turn @ still @ (stage.rest[wing] - stage.rest[bird])
            world[wing] = (turn @ acting.matrix((side * up, 0, side * back)) @ still, root)


class Flock(acting.Actor):
    """Nine birds that think one thought. They never hold still, so no clip of them does."""

    speed = 300.0
    count = 9

    def orbit(self, i, t, turns=1.0, wide=1.0, lift=0.0, flaps=7):
        """Round and round, half of them the other way."""
        way = -1 if i % 4 == 1 else 1
        r = (38, 80, 112)[i % 3] * wide
        a = i * 2.4 + 0.4 + way * math.tau * turns * t
        z = 94 + 40 * math.sin(i * 2.4) + 10 * swing(t, 1, i * 0.37) + lift
        glide = 0.45 if i % 3 == 2 else 1.0
        return (r * math.cos(a), r * 0.95 * math.sin(a), z, math.degrees(a) + 90 * way, -4, -22 * way, 8 + 44 * glide * swing(t, flaps, i * 0.29), 0)

    def ahead(self, i, t):
        """On the way: a loose cloud, every bird in a small loop of its own."""
        x, y, z, *_ = self.orbit(i, 0)
        a = math.tau * (t + i * 0.37)
        return (x * 0.85 + 16 * math.cos(a), y * 0.8 + 13 * math.sin(a), z + 12 * math.sin(a + 1), 14 * math.cos(a), -6 * math.cos(a + 1), -16 * math.cos(a), 8 + 46 * swing(t, 3, i * 0.29), 6)

    def spear(self, i, t):
        """One behind the other, beaks first."""
        lane = (0, -1, 1, 0.5, -0.5, 1, -1, 0.3, -0.3)[i]
        shake = swing(t, 5, i * 0.31)
        return (120 - i * 27, 28 * lane + 4 * shake, 52 + 16 * math.sin(i * 1.9) + 5 * shake, -6 * lane, 7, 30 * shake, 26 + 18 * shake, 52)

    @staticmethod
    def mix(a, b, s):
        turn = (b[3] - a[3] + 180) % 360 - 180
        return tuple(a[3] + turn * s if k == 3 else p + (q - p) * s for k, (p, q) in enumerate(zip(a, b)))

    def bird(self, action, i, t):
        home = self.orbit(i, 0)
        if action == "Idle":
            return self.orbit(i, t)
        if action == "Walk":
            return self.ahead(i, t)
        if action in ("Attack", "Cast"):
            # Up into a tight wheel, a breath, and down
            wheel = self.orbit(i, t, 2.2, 0.50, 78, 6)
            if t < 0.5:
                return self.mix(self.orbit(i, t, 2.2 * min(1.0, t * 3)), wheel, ease(min(1.0, t / 0.34)))
            dive = self.mix(wheel, self.spear(i, t), min(1.0, max(0.0, (t - 0.5 - 0.008 * i) / 0.10)) ** 2)
            return dive if t < 0.84 else self.mix(dive, home, ease((t - 0.84) / 0.16))
        if action == "Hit":
            s = math.sin(math.pi * min(1.0, t)) ** 0.7 if 0 < t < 1 else 0.0
            x, y, z, yaw, *_ = home
            return self.mix(home, (x * 1.9, y * 1.9, z + 24 * math.sin(i * 1.7), yaw + 50, -24, 60 * math.sin(i * 2.1), 60 * swing(t, 3, i * 0.2), 0), s)
        # Dropped out of the air, each where it was
        fall = min(1.0, max(0.0, (t - 0.03 * (i % 5)) / 0.62))
        x, y, z, yaw, *_ = home
        ground = 5 + 2 * (i % 3)
        spin = 1 - (1 - fall) ** 2
        result = (x * (1 + 0.55 * spin), y * (1 + 0.55 * spin), z + (ground - z) * fall ** 2, yaw + 200 * spin * (1 if i % 2 else -1), 60 * math.sin(math.pi * fall), (180 if i % 3 else 20) * spin, 14 + 60 * (1 - fall) * swing(t, 4, i * 0.3), 24 * spin)
        return self.mix(home, result, min(1.0, t / 0.12))

    def pose(self, action, t):
        return {**acting.DEFAULTS, **{f"fly_{i}": self.bird(action, i, t) for i in range(self.count)}}


class Gatekeeper(acting.Actor):
    """Every move begins in the legs and arrives late. He has all the time in the world: nobody ever left through his gate."""

    speed = 190.0
    seconds = {**acting.Actor.seconds, "Attack": 1.9, "Cast": 1.6, "Walk": 1.15, "Death": 1.6, "Wake": 2.4, "Sleep": 3.0}
    stance = dict(hips=(0, 0, -14), hips_r=(0, 5, -12), body=(0, 9, -6), head=(0, -8, 16), hand_r=(84, -172, 214), aim=(0.34, -0.30, 0.89), edge=(0.9, -0.2, -0.3), hand_l=(62, 176, 196), foot_l=(28, 10, 0, 0), foot_r=(-24, -10, 0, 0))
    # Hangs in the chains of his own gate, the axe still in the fist that no longer opens.
    asleep = dict(hips=(-6, 0, -30), hips_r=(0, 7, 0), body=(0, 12, 0), head=(0, 30, 8), hand_r=(-36, -192, 500), aim=(0.16, 0.10, -0.98), edge=(0.96, -0.2, 0.15), hand_l=(-36, 196, 506), foot_l=(-10, 4, 0, 0), foot_r=(14, -4, 0, 0))
    # Both hands over the head, and down with the weight of a drawbridge.
    attack = [
        (0.0, {}),
        (0.20, dict(hips=(-4, 0, -26), hips_r=(0, 8, -24), body=(0, 14, -14), head=(0, -14, 30), hand_r=(92, -96, 226), aim=(0.1, -0.42, 0.9), edge=(0.95, 0.1, 0), grip=(1,), hold=(-72,), foot_l=(34, 12, 0, 0), foot_r=(-36, -12, 0, 0))),
        (0.42, dict(hips=(-30, 0, -6), hips_r=(0, -8, -16), body=(0, -12, -8), head=(0, 4, 22), hand_r=(26, -52, 484), aim=(-0.62, 0.02, 0.78), edge=(0.78, 0, 0.62), grip=(1,), hold=(-72,), foot_l=(34, 12, 0, 0), foot_r=(-40, -12, 0, 0))),
        (0.54, dict(hips=(-38, 0, 0), hips_r=(0, -13, -18), body=(0, -17, -10), head=(0, 6, 26), hand_r=(8, -48, 494), aim=(-0.90, 0.04, 0.42), edge=(0.42, 0, 0.9), grip=(1,), hold=(-72,), foot_l=(40, 12, 24, -16), foot_r=(-40, -12, 0, 0))),
        (0.60, dict(hips=(46, 0, -56), hips_r=(0, 20, 6), body=(0, 30, 6), head=(0, -30, -8), hand_r=(146, -44, 240), aim=(0.80, 0.02, 0.60), edge=(0.60, 0, -0.80), grip=(1,), hold=(-66,), foot_l=(72, 14, 0, 0), foot_r=(-40, -12, 6, 24)), "fast"),
        (0.70, dict(hips=(50, 0, -66), hips_r=(0, 23, 8), body=(0, 34, 8), head=(0, -34, -10), hand_r=(140, -42, 232), aim=(0.82, 0.02, 0.58), edge=(0.58, 0, -0.82), grip=(1,), hold=(-66,), foot_l=(72, 14, 0, 0), foot_r=(-40, -12, 8, 28)), "out"),
        # It has to be pulled out again
        (0.84, dict(hips=(20, 0, -50), hips_r=(0, 12, 0), body=(0, 26, 2), head=(0, -24, 4), hand_r=(120, -60, 232), aim=(0.84, -0.04, 0.54), edge=(0.54, 0, -0.84), grip=(1,), hold=(-66,), foot_l=(66, 14, 0, 0), foot_r=(-36, -12, 2, 12))),
        (0.93, dict(hips=(8, 0, -26), hips_r=(0, 8, -8), body=(0, 14, -4), head=(0, -14, 12), hand_r=(100, -130, 226), aim=(0.6, -0.2, 0.76), edge=(0.8, 0, -0.6), hand_l=(84, 110, 200), grip=(0.3,), hold=(-60,), foot_l=(44, 12, 8, 0), foot_r=(-28, -10, 0, 0))),
        (1.0, {}),
    ]
    # The left arm with its chain: back, around, and out.
    cast = [
        (0.0, {}),
        (0.24, dict(hips=(-10, 0, -24), hips_r=(0, 4, 22), body=(0, 4, 20), head=(0, -6, -30), hand_l=(-66, 190, 250), hand_r=(104, -120, 222), aim=(0.3, -0.1, 0.95))),
        (0.44, dict(hips=(-26, 0, -6), hips_r=(0, -8, 26), body=(0, -12, 26), head=(0, 2, -40), hand_l=(-58, 176, 440), hand_r=(112, -104, 226), aim=(0.4, 0.1, 0.9), foot_r=(-36, -10, 0, 0))),
        (0.54, dict(hips=(-30, 0, -4), hips_r=(0, -11, 30), body=(0, -15, 30), head=(0, 2, -46), hand_l=(-74, 168, 446), hand_r=(114, -100, 228), aim=(0.45, 0.12, 0.88), foot_r=(-36, -10, 0, 0))),
        (0.60, dict(hips=(34, 0, -34), hips_r=(0, 14, -24), body=(0, 20, -24), head=(0, -24, 30), hand_l=(184, 92, 316), hand_r=(0, -196, 226), aim=(-0.3, -0.5, 0.8), foot_l=(64, 12, 0, 0), foot_r=(-36, -10, 4, 20)), "fast"),
        (0.72, dict(hips=(38, 0, -38), hips_r=(0, 15, -28), body=(0, 22, -28), head=(0, -26, 36), hand_l=(186, 84, 306), hand_r=(-8, -198, 222), aim=(-0.35, -0.5, 0.78), foot_l=(64, 12, 0, 0), foot_r=(-36, -10, 4, 22)), "out"),
        (0.86, dict(hips=(18, 0, -26), hips_r=(0, 9, -6), body=(0, 13, -6), head=(0, -14, 12), hand_l=(112, 150, 236), hand_r=(50, -184, 218), aim=(0.1, -0.4, 0.9), foot_l=(52, 12, 0, 0), foot_r=(-30, -10, 0, 6))),
        (1.0, {}),
    ]
    hit = [
        (0.0, {}),
        (0.25, dict(hips=(-14, 0, -18), hips_r=(0, -4, -4), body=(4, -4, 4), head=(-8, -14, 24), hand_r=(70, -184, 222), hand_l=(44, 190, 214)), "out"),
        (1.0, {}),
    ]
    # Onto his knees, and then the gallows on his back decides in which direction.
    death = [
        (0.0, {}),
        (0.16, dict(hips=(-20, 0, 0), hips_r=(0, -14, 6), body=(0, -18, 8), head=(0, -28, 4), hand_r=(30, -206, 260), aim=(0.4, -0.7, 0.5), hand_l=(20, 208, 270)), "out"),
        (0.40, dict(hips=(0, 0, -88), hips_r=(0, 2, 0), body=(0, 14, 0), head=(0, 10, 6), hand_r=(70, -190, 200), aim=(0.6, -0.5, -0.3), hand_l=(70, 186, 190), foot_l=(-62, 12, 10, 68), foot_r=(-76, -12, 10, 68)), "fast"),
        (0.54, dict(hips=(2, 0, -82), hips_r=(0, 0, 4), body=(0, 2, 4), head=(0, -18, 0), hand_r=(64, -192, 204), aim=(0.6, -0.5, -0.3), hand_l=(60, 190, 200), foot_l=(-62, 12, 10, 68), foot_r=(-76, -12, 10, 68))),
        (0.78, dict(hips=(70, 0, -112), hips_r=(6, 80, 6), body=(0, 8, 0), head=(0, -18, 14), hand_r=(60, -200, 330), aim=(0.2, -0.8, 0.5), hand_l=(50, 200, 330), foot_l=(-96, 14, 12, 84), foot_r=(-108, -14, 12, 84), limp=(0.4,)), "fast"),
        (0.86, dict(hips=(72, 0, -104), hips_r=(6, 75, 6), body=(0, 4, 0), head=(0, -8, 16), hand_r=(60, -200, 326), aim=(0.2, -0.8, 0.45), hand_l=(50, 200, 326), foot_l=(-10, 14, 6, 84), foot_r=(-10, -14, 6, 84), limp=(1,)), "out"),
        (1.0, dict(hips=(72, 0, -114), hips_r=(6, 82, 6), body=(0, 6, 0), head=(0, -6, 20), hand_r=(58, -200, 324), aim=(0.2, -0.8, 0.42), hand_l=(48, 200, 324), foot_l=(-10, 14, 0, 84), foot_r=(-10, -14, 0, 84), limp=(1,))),
    ]
    # One arm tears itself out of the gate, then the other. Then he sees who has come.
    wake = [
        (0.0, asleep),
        (0.12, {**asleep, "head": (0, 10, -6), "body": (0, 10, 2)}),
        (0.22, {**asleep, "hips": (4, 0, -40), "body": (0, 20, 14), "head": (0, -6, -10), "hand_l": (-20, 190, 470)}),
        (0.30, {**asleep, "hips": (14, 0, -36), "hips_r": (0, 10, -14), "body": (0, 22, -18), "head": (0, -12, 10), "hand_l": (120, 150, 260)}, "fast"),
        (0.40, {**asleep, "hips": (10, 0, -42), "hips_r": (0, 9, -10), "body": (0, 22, -16), "head": (0, -10, 20), "hand_l": (96, 170, 210), "hand_r": (-26, -188, 480)}),
        (0.48, dict(hips=(18, 0, -40), hips_r=(0, 12, 12), body=(0, 24, 14), head=(0, -14, -10), hand_r=(130, -150, 240), aim=(0.8, -0.1, -0.2), edge=(0.2, 0, -0.95), hand_l=(70, 184, 200), foot_r=(6, -6, 0, 0)), "fast"),
        (0.66, dict(hips=(-16, 0, 2), hips_r=(0, -10, -6), body=(0, -16, 0), head=(0, -22, 4), hand_r=(28, -206, 262), aim=(0.1, -0.55, 0.83), edge=(0.9, 0, 0), hand_l=(20, 212, 280), foot_l=(24, 14, 0, 0), foot_r=(-22, -14, 0, 0))),
        (0.84, dict(hips=(-16, 0, 0), hips_r=(0, -10, 2), body=(0, -16, 4), head=(0, -26, -6), hand_r=(26, -208, 268), aim=(0.06, -0.58, 0.81), edge=(0.9, 0, 0), hand_l=(18, 214, 288), foot_l=(26, 12, 0, 0), foot_r=(-23, -12, 0, 0))),
        (1.0, {}),
    ]

    def pose(self, action, t):
        if action == "Sleep":
            breath = 0.5 - 0.5 * math.cos(math.tau * t)
            return plus({**acting.DEFAULTS, **self.stance, **self.asleep}, hips=(0, 0, 3 * breath), body=(0, -2.5 * breath, 0), head=(0, -3 * breath, 0))
        return super().pose(action, t)

    def idle(self, stance, t):
        b, look = 0.5 - 0.5 * math.cos(math.tau * t), bump(t, 0.40, 0.55, 0.85)
        return plus(stance, hips=(0, 5 * swing(t), -7 * b), hips_r=(1.5 * swing(t), 0, 0), body=(0, 4.5 * b, 2.5 * swing(t)), head=(4 * look, -3 * b + 5 * look, -24 * look), hand_r=(0, 0, 7 * b), hand_l=(4 * swing(t), 0, 9 * b))

    def walk(self, stance, t):
        """The ground gives way a little under every step."""
        step, thump = swing(t, 1, 0.25), max(0.0, 1 - ((t * 2) % 1.0) * 3.5)
        feet = acting.walk_feet(t, 58, 34, (4, 10), (0, -10), 24)
        return {**plus(stance, hips=(4, 13 * swing(t), 14 * abs(swing(t)) - 12 * thump - 8), hips_r=(5.5 * swing(t), 5, 10 * step), body=(-4 * swing(t), 5 + 4 * thump, -13 * step), head=(-2 * swing(t), -6 + 5 * thump, 4 * step),
                       hand_r=(18 * step, 0, 10 - 8 * thump), hand_l=(-34 * step, 0, 8 - 6 * thump)), **feet}


ACTORS = dict(hangman=Hangman, flock=Flock, gatekeeper=Gatekeeper)
