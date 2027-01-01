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
    # Pulled up once more, as on the day itself. He reaches for the rope, kicks, and hangs still. Then he falls on his back, and the gallows
    # stands over him again.
    death = [
        (0.0, {}),
        (0.11, dict(hips=(-3, 0, 25), hips_r=(0, -6, 10), body=(0, -14, 6), head=(0, -30, 10), hand_r=(9, -9, 122), hand_l=(9, 10, 124), limp=(1,)), "out"),
        (0.20, dict(hips=(-3, 2, 26), hips_r=(8, -2, -12), body=(0, -10, -8), head=(6, -34, -8), hand_r=(8, -8, 124), hand_l=(8, 11, 122), foot_l=(24, 0, 12, 0), foot_r=(-16, 0, 6, 0), limp=(1,))),
        (0.28, dict(hips=(-3, -2, 25), hips_r=(-8, -4, 12), body=(0, -12, 8), head=(-6, -34, 8), hand_r=(9, -9, 121), hand_l=(8, 9, 125), foot_l=(-16, 0, 6, 0), foot_r=(22, 0, 12, 0), limp=(1,))),
        (0.36, dict(hips=(-3, 0, 26), hips_r=(2, -2, -6), body=(0, -6, -4), head=(0, -30, 0), hand_r=(6, -18, 92), hand_l=(7, 20, 90), foot_l=(8, 0, 3, 0), foot_r=(-6, 0, 2, 0), limp=(1,))),
        (0.47, dict(hips=(-3, 0, 25), hips_r=(0, 0, 6), body=(0, 2, 2), head=(8, 6, 6), hand_r=(4, -22, 55), hand_l=(4, 22, 54), limp=(1,))),
        (0.60, dict(hips=(-4, 0, -40), hips_r=(0, -14, 8), body=(0, 20, 4), head=(10, 26, 10), hand_r=(10, -36, 66), hand_l=(12, 36, 64), foot_l=(18, 8, 0, 0), foot_r=(-8, -8, 0, 40)), "fast"),
        (0.78, dict(hips=(-12, 0, -55), hips_r=(3, -84, 10), body=(0, -2, 0), head=(-8, -20, 26), hand_r=(4, -50, 100), hand_l=(6, 50, 116), foot_l=(12, 9, 8, 0), foot_r=(4, -6, 0, 0), limp=(1,)), "fast"),
        (0.86, dict(hips=(-12, 0, -52), hips_r=(3, -79, 10), body=(0, 4, 0), head=(6, 6, 30), hand_r=(10, -49, 100), hand_l=(12, 49, 114), foot_l=(10, 9, 6, 0), foot_r=(4, -6, 3, 0), limp=(1,)), "out"),
        (1.0, dict(hips=(-12, 0, -56), hips_r=(3, -85, 10), body=(0, 2, 0), head=(-4, -8, 34), hand_r=(0, -52, 98), hand_l=(0, 51, 116), foot_l=(8, 9, 0, 0), foot_r=(2, -6, 0, 0), limp=(1,))),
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
    seconds = {**acting.Actor.seconds, "Attack2": 1.15}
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

    def ring(self, i, t, wide):
        """All around him, beaks inwards."""
        a = math.tau * i / self.count + 0.9 * t
        shake = swing(t, 6, i * 0.31)
        return (18 + wide * math.cos(a), wide * math.sin(a), 62 + 20 * math.sin(i * 2.4) + 0.16 * wide + 4 * shake, math.degrees(a) + 180, 10, 0, 22 + 40 * shake, 10)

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
        if action == "Attack2":
            # Outwards into a wide ring, still for a moment, and then all of them at once into the middle
            if t < 0.5:
                return self.mix(home, self.ring(i, t, 176), ease(min(1.0, t / 0.36)))
            dive = self.mix(self.ring(i, t, 176), (*self.ring(i, t, 26)[:6], 34, 46), min(1.0, max(0.0, (t - 0.5 - 0.004 * (i % 3)) / 0.10)) ** 2)
            return dive if t < 0.68 else self.mix(dive, home, ease((t - 0.68) / 0.32))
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


MORE = {"flock": {"Attack2": (18, False)}}
ACTORS = dict(hangman=Hangman, flock=Flock)
