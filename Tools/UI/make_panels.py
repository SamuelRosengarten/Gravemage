"""Draws the art of the bag, the forge and the watchfire and packs it for the game.

    python Tools/UI/make_panels.py                     everything: Content/UI/panel_atlas.png and panel_atlas.json
    python Tools/UI/make_panels.py --only slot_ plate  only the sprites whose names begin like this, the rest stays as it was

FRPGPanelArt loads both files at run time. Frames are in ornaments.py, the parts of weapons are renders (forge_pictures.py).
"""

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fine  # noqa: E402  before everything that draws
import forge_pictures  # noqa: E402
import make_ui  # noqa: E402
import ornaments  # noqa: E402
import pixel as px  # noqa: E402
import things  # noqa: E402
import wands  # noqa: E402

WIDTH = 4096
# What stands for an empty place
GHOSTS = {"Hat": "HatFelt", "Robe": "RobeApprentice", "Ring": "RingCopper", "Wand": "SwordVerdict"}


def sign(name):
    return ornaments.signs()[name]


def button(name):
    return ornaments.buttons()[name]


def element(name):
    """A drop of light in the colour of an element, 11 units."""
    X, Y = ornaments.grid_of(11, 11, fine.DETAIL)
    d = np.abs(X - 5.5) + np.abs(Y - 5.5) - 4.3
    light, deep = (px.RAMPS[wands.ELEMENT_RAMP[name]][i] for i in (-3, 2))
    return ornaments.ring(ornaments.flat(ornaments.mix(light, deep, np.clip((X + Y) / 13 - 0.25, 0, 1)), ornaments.smooth(0.15, -0.15, d)), 3)


def jobs():
    out = {name: (entry, None) for name, entry in ornaments.panel_jobs().items()}
    out.update({name: ((sign, name), None) for name in ("up", "down", "plus", "becomes", "check")})
    out.update({name: ((button, name), None) for name in ("button", "button_hover", "button_press", "button_off")})
    out.update({f"ghost_{kind}": ((things.shadow, name), (40, 40)) for kind, name in GHOSTS.items()})
    out.update({f"pip_{name}": ((element, name), None) for name in wands.ELEMENT_RAMP})
    return out


def picture(array):
    return array


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", nargs="*", help="beginnings of names")
    args = parser.parse_args()
    parts = {name: ((picture, array), (40, 40)) for name, array in forge_pictures.sprites().items()}
    make_ui.build({**jobs(), **parts}, "panel_atlas", args.only, WIDTH)


if __name__ == "__main__":
    main()
