"""The clips in which a hero puts something on, for the bag. Added to the performances of hero_acting.py by wardrobe.py.

They begin and end in the stance of the hero, and the same clip backwards takes the thing off. The moments at which the piece appears
in the hands and at which it sits are in GetActLook of Source/RPG/Player/RPGWardrobeComponent.cpp: change both together.
  DonHat   in the hands at 0.14, high above the head until 0.34, sits at 0.56
  DonRobe  thrown round the shoulders at 0.24, falls close at 0.52, then it is shaken into place
  DonRing  held up at 0.30, pushed on at 0.62, turned and looked at
  Heft     lifted, dropped into the hand at 0.50 and felt for its weight
Show is how a hero stands there in between: upright, with the weapon lowered, so that the clothes are seen.
"""

import hero_acting
import hero_acting_two

CLIPS = {"DonHat": (32, False), "DonRobe": (34, False), "DonRing": (36, False), "Heft": (32, False), "Show": (75, True)}
SECONDS = {"DonHat": 0.95, "DonRobe": 1.05, "DonRing": 1.1, "Heft": 1.0, "Show": 2.5}


def act(reach, wide, low, ring, up=(-0.3, -0.55, 0.78)):
    """reach: height of the hands at the brim when the hat sits. wide: of the hands beside the head. low: how far he bends. ring: where the left hand is shown. up: where the weapon points meanwhile."""
    don_hat = [
        (0.0, {}),
        (0.14, dict(hips_r=(0, 2, 0), body=(0, -2, 0), head=(0, -4, 0), hand_r=(16, -wide - 3, reach + 8), hand_l=(18, wide + 3, reach + 8), aim=up), "out"),
        (0.30, dict(hips=(0, 0, 1), hips_r=(0, -2, 0), body=(0, -6, 0), head=(0, -12, 0), hand_r=(6, -wide, reach + 22), hand_l=(6, wide, reach + 22), aim=up)),
        (0.36, dict(hips=(0, 0, 1), hips_r=(0, -2, 0), body=(0, -6, 0), head=(0, -12, 0), hand_r=(6, -wide, reach + 23), hand_l=(6, wide, reach + 23), aim=up)),
        (0.56, dict(hips=(1, 0, -5 - low), hips_r=(0, 4, 0), body=(0, 9, 0), head=(0, 12, 0), hand_r=(8, -wide, reach), hand_l=(8, wide, reach), aim=up), "fast"),
        (0.64, dict(hips=(1, 0, -4 - low), hips_r=(0, 4, 0), body=(0, 7, 0), head=(4, 9, 7), hand_r=(8, -wide, reach - 2), hand_l=(8, wide, reach - 1), aim=up), "out"),
        (0.74, dict(hips=(0, 0, -2), hips_r=(0, 1, 0), body=(0, 1, 0), head=(-5, -3, -7), hand_r=(10, -wide - 1, reach - 1), hand_l=(10, wide + 1, reach - 2), aim=up)),
        (1.0, {}),
    ]
    don_robe = [
        (0.0, {}),
        (0.16, dict(hips=(0, 0, -4), hips_r=(0, 8, 24), body=(0, 10, 16), head=(0, -6, -14), hand_r=(-14, -44, 78), hand_l=(6, 42, 84), aim=(-0.5, -0.5, -0.5)), "out"),
        (0.34, dict(hips=(0, 0, 2), hips_r=(0, -4, -20), body=(0, -10, -22), head=(0, -8, 20), hand_r=(4, -58, 122), hand_l=(-6, 56, 124), aim=(-0.1, -0.7, 0.7)), "fast"),
        (0.50, dict(hips=(0, 0, -6), hips_r=(0, 6, 10), body=(0, 12, 12), head=(0, 4, -8), hand_r=(22, -24, 96), hand_l=(22, 24, 96), aim=(0.1, -0.5, 0.85)), "fast"),
        # Shaken into place, like a wet dog
        (0.58, dict(hips=(0, 0, -4), hips_r=(3, 3, -15), body=(4, 5, -17), head=(-3, 0, 14), hand_r=(18, -30, 90), hand_l=(20, 28, 92), aim=(0.1, -0.5, 0.85))),
        (0.66, dict(hips=(0, 0, -4), hips_r=(-3, 3, 14), body=(-4, 5, 17), head=(3, 0, -14), hand_r=(20, -28, 90), hand_l=(18, 30, 90), aim=(0.1, -0.5, 0.85))),
        (0.74, dict(hips=(0, 0, -3), hips_r=(2, 2, -8), body=(2, 2, -9), head=(-2, -2, 8), hand_r=(18, -32, 86), hand_l=(18, 32, 88), aim=(0.1, -0.5, 0.85))),
        (0.84, dict(hips=(0, 0, -1), hips_r=(0, -1, 2), body=(0, -5, 2), head=(0, -6, 0), hand_r=(16, -36, 84), hand_l=(16, 36, 86), aim=(0.1, -0.4, 0.9))),
        (1.0, {}),
    ]
    x, y, z = ring
    don_ring = [
        (0.0, {}),
        (0.26, dict(hips_r=(0, 2, -6), body=(0, 4, -8), head=(0, 6, -6), hand_l=(x, y, z), hand_r=(x - 6, y - 22, z - 2), aim=(-0.4, -0.75, 0.5)), "out"),
        (0.44, dict(hips_r=(0, 3, -6), body=(0, 6, -8), head=(0, 9, -8), hand_l=(x + 1, y, z + 1), hand_r=(x - 3, y - 15, z + 2), aim=(-0.4, -0.75, 0.5))),
        (0.62, dict(hips_r=(0, 3, -7), body=(0, 7, -9), head=(0, 10, -8), hand_l=(x + 2, y - 1, z + 2), hand_r=(x + 2, y - 9, z + 3), aim=(-0.3, -0.8, 0.5)), "fast"),
        # Held away and turned in the light
        (0.76, dict(hips_r=(0, -1, -2), body=(0, -3, -3), head=(4, -2, -9), hand_l=(x + 9, y + 3, z + 12), hand_r=(16, -32, 84), aim=(0.1, -0.5, 0.86), shield=(0, -30, 26)), "out"),
        (0.88, dict(hips_r=(0, -1, -2), body=(0, -3, -3), head=(-4, -2, -9), hand_l=(x + 9, y + 3, z + 13), hand_r=(16, -32, 84), aim=(0.1, -0.5, 0.86), shield=(0, -30, -26))),
        (1.0, {}),
    ]
    return dict(donhat=don_hat, donrobe=don_robe, donring=don_ring)


def heft(rest, high, aim_high, aim_low):
    """The weapon goes up, falls into the hand and is weighed. rest: where it is caught."""
    x, y, z = rest
    return [
        (0.0, {}),
        (0.28, dict(hips=(0, 0, 1), hips_r=(0, -2, -6), body=(0, -6, -8), head=(0, -8, -4), hand_r=(x - 2, y, z + high), aim=aim_high), "out"),
        (0.50, dict(hips=(1, 0, -7), hips_r=(0, 5, 4), body=(2, 9, 6), head=(0, 6, -12), hand_r=(x, y, z - 8), aim=aim_low), "fast"),
        (0.64, dict(hips=(0, 0, -3), hips_r=(0, 1, 0), body=(0, 2, 0), head=(2, 2, -16), hand_r=(x, y, z + high * 0.30), aim=aim_high), "out"),
        (0.78, dict(hips=(0, 0, -5), hips_r=(0, 3, 2), body=(1, 5, 3), head=(-2, 4, -14), hand_r=(x, y, z - 2), aim=aim_low)),
        (1.0, {}),
    ]


def show(**stance):
    """Breathes, and once in a while shifts the weight."""
    def at(breath, sway):
        add = lambda name, by: tuple(a + b for a, b in zip(stance.get(name, (0, 0, 0)), by))
        return {**stance, "hips": add("hips", (0, 1.1 * sway, -0.5 * breath)), "body": add("body", (0.9 * sway, -2.2 * breath, 1.5 * sway)), "head": add("head", (-0.8 * sway, 2.0 * breath, 0)),
                "hand_r": add("hand_r", (0, 0, 0.9 * breath)), "hand_l": add("hand_l", (0, 0, 1.0 * breath))}
    return [(0.0, at(0, 0)), (0.22, at(1, 0.7)), (0.5, at(0, 1)), (0.72, at(1, -0.2)), (1.0, at(0, 0))]


PLAYS = {
    hero_acting.Mage: {**act(134, 17, 0, (34, 14, 104), (0.42, -0.30, 0.86)), "heft": heft((28, -28, 84), 12, (0.05, -0.1, 0.99), (0.35, -0.15, 0.92)),
                       "show": show(hips=(0, -2.8, -1), hips_r=(-3.5, 0, -8), body=(5, 3, 2), head=(-2, -4, 6), hand_r=(21, -28, 92), aim=(0.02, -0.12, 0.99), edge=(1, 0, 0), hand_l=(22, 24, 88), foot_l=(9, 4, 0, 0), foot_r=(-3, -1, 0, 0))},
    hero_acting.Warrior: {**act(139, 19, 2, (36, 12, 104)), "heft": heft((32, -26, 92), 16, (0.1, -0.15, 0.98), (0.75, -0.1, 0.65)),
                          "show": show(hips=(0, 3.2, -2), hips_r=(4, -1, -6), body=(-6, 0, -2), head=(3, -2, 6), hand_r=(21, -28, 97), aim=(-0.46, -0.34, 0.82), edge=(0.75, 0, 0.62), hand_l=(10, 30, 76), foot_l=(0, 4, 0, 0), foot_r=(7, -9, 0, 0), hold=(-13,))},
    hero_acting.Guardian: {**act(140, 20, 2, (36, 14, 102)), "heft": heft((30, -32, 90), 14, (0.2, -0.2, 0.96), (0.8, -0.1, 0.6)),
                           "show": show(hips=(0, -1.8, -2), hips_r=(-2, 0, -4), body=(2.5, -1, 0), head=(0, -2, 4), hand_r=(13, -35, 76), aim=(0.34, -0.12, -0.93), edge=(0.3, 0.9, 0), hand_l=(8, 38, 80), foot_l=(7, 4, 0, 0), foot_r=(-4, -5, 0, 0), shield=(0, 2, 52))},
    hero_acting.Assassin: {**act(133, 16, 0, (34, 12, 102)), "heft": heft((32, -24, 96), 16, (0.1, -0.2, 0.97), (0.85, 0.2, 0.4)),
                           "show": show(hips=(0, 2.6, -4), hips_r=(3.5, 4, -10), body=(-5, 8, -2), head=(4, -11, 10), hand_r=(13, -27, 76), aim=(0.52, -0.16, -0.84), edge=(0, -0.3, 1), hand_l=(27, 19, 92), foot_l=(0, 3, 0, 0), foot_r=(9, -7, 0, 0), shield=(0, -38, -28))},
}
# The guardian wears his ring on the hand of the sword, because a shield hides the other one.

PLAYS.update(hero_acting_two.plays(act, heft, show))


def register(animations):
    """Adds the clips to the four rigs. Actor.pose finds them by their name in small letters."""
    for actor, plays in PLAYS.items():
        for name, keys in plays.items():
            setattr(actor, name, keys)
        actor.seconds = {**actor.seconds, **SECONDS}
    for rig in hero_acting.ACTORS:
        animations.MORE_ACTIONS[rig] = {**animations.MORE_ACTIONS.get(rig, {}), **CLIPS}
