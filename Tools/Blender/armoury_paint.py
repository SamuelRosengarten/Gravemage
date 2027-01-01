"""The paints that armoury.py adds to paintwork.py: embers, ice, bark, paper, and marks and blood on top of anything. No Blender."""

import numpy as np

import armoury
import characters
import paintwork
from paintwork import at, ramp
from sculpted import fbm, ridge, step

paintwork.ICES = ramp("0a1c33", "16406a", "2f74a6", "5fadd2", "9ad8ec", "cdf2f9", "f4ffff")
paintwork.BARKS = ramp("0d0a08", "1f1812", "382c1f", "584831", "7b6747", "a08b64", "cbb78d")
paintwork.SAPS = ramp("0c2406", "1e4a0a", "3c8010", "6bbd1c", "a4ea3c", "d8ff86", "f8ffd8")
paintwork.HOTS = ramp("1a0503", "5a0e05", "a82408", "ee5a12", "ffa02c", "ffd870", "fff6cc")
paintwork.COPPERS = ramp("1a0a08", "401a12", "743322", "a5533a", "cc7a55", "e8a880", "fbd8b8")
paintwork.PAPERS = ramp("2a2118", "5a4a36", "8f7a5a", "bfa983", "dccba6", "efe3c6", "fdf8e6")
paintwork.BLOODLIGHT = ramp("1c0206", "4a050e", "8c0a16", "cc1420", "f2343a", "ff7a6c", "ffd0c0")
paintwork.BOWELS = ramp("1a060b", "42121a", "702732", "9c464a", "be6c66", "da9a8c", "f6d4c4")
paintwork.DUSKLIGHT = ramp("12031e", "300a4c", "5a1a86", "8c36c0", "bb66ea", "dca0ff", "f6dcff")


# The material makes light five times as strong as the paint. More than this, and every colour turns white.
LAMP = 0.38


class Spot(paintwork.Spot):
    """A blade turns in the hand, so neither of its sides may be painted as the lower one. Its two bevels differ instead."""

    def __init__(self, *args):
        super().__init__(*args)
        if self.rules.get("flat"):
            self.light += 0.15 * (0.55 * np.abs(self.n[:, 2]) - self.n[:, 2]) - 0.05 * self.n[:, 0] + 0.08 * np.tanh(5 * self.n[:, 1]) - 0.07
        if "light" in self.rules:
            self.light = self.light + self.rules["light"](self.q)


def lit(s):
    """What gives light of its own: embers, crystal, sap."""
    p = s.p
    heat = np.clip(s.light - 0.02 + 0.34 * fbm(p, 4.5, 3, 501), 0, 1)
    if "heat" in s.rules:
        heat = np.clip(heat * s.rules["heat"](s.q), 0, 1)
    s.color = at(s.ramp("HOTS"), heat)
    s.rough[:] = 0.35
    s.glow = LAMP * s.rules.get("glow", 0.35) * step(0.12, 0.7, heat)
    s.relief = 0.1 * fbm(p, 1.0, 2, 502)


def ice(s):
    p = s.p
    crack = step(0.78, 0.96, ridge(p, 11, 511, 2))
    s.color = at(paintwork.ICES, s.light - 0.02 + 0.26 * fbm(s.fibres(6), 2.4, 2, 512))
    s.over(at(paintwork.ICES, s.light + 0.34), 0.6 * crack + 0.4 * s.worn)
    s.over(at(paintwork.ICES, s.light - 0.24), 0.5 * s.deep)
    s.rough = 0.12 + 0.35 * crack
    s.glow = np.where(crack < 0.6, s.rules.get("glow", 0.06), 0.0).astype(np.float32)
    s.relief = 0.1 * crack


def bark(s):
    q, p = s.fibres(7), s.p
    s.color = at(s.ramp("BARKS"), s.light - (0.10 if s.rules.get("flat") else 0.24) + 0.22 * fbm(q, 1.8, 2, 521) + 0.32 * np.clip(s.height, -0.4, 0.4))
    s.over(at(paintwork.MOSSES, s.light + 0.16), 0.55 * step(0.12, 0.42, fbm(p, 9, 3, 522) + 0.2 * s.n[:, 2]))
    s.over(at(s.ramp("BARKS"), s.light + 0.28), 0.6 * s.worn)
    s.rough[:] = 0.86
    s.relief = 0.16 * fbm(q, 0.9, 2, 523)


def paper(s):
    s.color = at(paintwork.PAPERS, s.light + 0.12 + 0.07 * fbm(s.p, 7, 3, 531))
    s.over(at(paintwork.PAPERS, s.light - 0.22), 0.6 * step(0.1, 0.35, fbm(s.p, 9, 3, 532)) + 0.5 * s.deep)
    s.rough[:] = 0.88
    s.thin[:] = 0.16


def grave(s):
    """Weathered slate: dark, with pale edges, lichen and rain marks."""
    p = s.p
    s.color = at(paintwork.STONES, s.light - 0.10 + 0.20 * fbm(p, 9, 3, 561) + 0.07 * fbm(p, 1.6, 2, 562))
    s.over(at(paintwork.MOSSES, s.light + 0.12), 0.8 * step(0.06, 0.30, fbm(p, 8, 3, 563)))
    s.over(at(paintwork.WEEDS, s.light + 0.10), 0.7 * step(0.22, 0.42, fbm(p, 6, 3, 564)))
    s.over(at(paintwork.STONES, s.light + 0.24), 0.75 * s.worn)
    s.rough = 0.66 + 0.15 * fbm(p, 2, 2, 565)
    s.relief = 0.10 * fbm(p, 0.9, 2, 566)


def raw(s):
    """Muscle that was in use a moment ago: dark and wet, pale only where a sinew runs through it."""
    q = s.fibres(6)
    s.color = at(paintwork.RAWMEAT, s.light - 0.20 + 0.20 * fbm(q, 1.7, 2, 571))
    s.over(at(paintwork.EGGS, s.light + 0.06), 0.6 * step(0.80, 0.96, ridge(q, 5.5, 572, 1)))
    s.over(at(paintwork.GORE, s.light * 0.6), 0.7 * step(-0.05, 0.25, fbm(s.p, 7, 2, 573)))
    s.rough = 0.16 + 0.12 * fbm(s.p, 2, 2, 574)
    s.relief = 0.10 * fbm(q, 1.1, 2, 575)
    s.thin[:] = 0.2


def bowel(s):
    line = step(0.80, 0.96, ridge(s.p, 5, 581, 2))
    s.color = at(paintwork.BOWELS, s.light - 0.04 + 0.12 * fbm(s.p, 5, 2, 582))
    s.over(at(paintwork.BRUISED, s.light - 0.12), 0.6 * line + 0.5 * step(0.15, 0.4, fbm(s.p, 9, 2, 583)))
    s.rough = 0.12 + 0.08 * fbm(s.p, 2, 2, 584)
    s.relief = 0.08 * line
    s.thin[:] = 0.3


def dressed(plain):
    """Marks and blood on top of any paint. marks are (where, colours, lighter by, {rough, metal, glow})."""
    def brush(s):
        plain(s)
        for where, colors, shift, *more in s.rules.get("marks", ()):
            amount = np.clip(where(s.q), 0, 1).astype(np.float32)
            look = more[0] if more else {}
            s.over(at(getattr(paintwork, colors), s.light + shift), amount, look.get("rough"))
            s.metal = s.metal * (1 - amount) + look.get("metal", 0.0) * amount
            s.glow = np.maximum(s.glow * (1 - amount), LAMP * look.get("glow", 0.0) * step(0.4, 0.8, amount))
        if "wet" in s.rules:
            # Blood that ran and dried: dark at the rim, still wet where there is much of it
            near = s.rules["wet"](s.q).astype(np.float32)
            amount = (near > 0) * np.clip(near * 1.1 + 0.9 * fbm(s.p, 4.5, 3, 541) + 0.6 * fbm(s.p * np.array([0.35, 1, 1], np.float32), 2.2, 2, 542) - 0.16, 0, 1)
            fresh = step(0.46, 0.68, amount)
            s.over(at(paintwork.GORE, s.light * 0.5), 0.88 * step(0.24, 0.42, amount), 0.5)
            s.over(at(paintwork.GORE, s.light * 0.72 + 0.02), 0.95 * fresh, 0.12)
            s.metal = s.metal * (1 - step(0.24, 0.5, amount))
            s.glow = s.glow * (1 - fresh)
            s.relief = s.relief + 0.14 * fresh
    return brush


def ready():
    """Adds the paints of this file to those of paintwork.py."""
    if "lit" not in paintwork.PAINTS:
        paintwork.PAINTS.update(lit=lit, ice=ice, bark=bark, paper=paper, grave=grave, raw=raw, bowel=bowel)
        # An eye keeps its own colour in paintwork.py, whatever lies on it
        for key, plain in list(paintwork.PAINTS.items()):
            paintwork.PAINTS[key] = dressed(plain)


def paint(name):
    paintwork.Spot, paintwork.CLUSTER = Spot, armoury.SETS[name].cluster
    ready()
    chosen = armoury.SETS[name]
    figure = armoury.assemble(name)[0]
    # A set has a few green or violet texels among thousands of brown ones. This way of choosing the palette does not drop them
    figure.choice = paintwork.Image.Quantize.MAXCOVERAGE
    characters.sculpture = lambda _: (figure, 0, chosen.texels, chosen.finest)
    return paintwork.paint(name)
