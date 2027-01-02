"""Colours, surfaces and paints that only the Ranger, the Alchemist and their weapons have. paintwork.py and sculpt.py take them from here.

Both see the same point, so that what is painted and what is raised meet.
"""

import math

import numpy as np

from sculpted import cells, fbm, nearest_on_path, ridge, step


def barbs(away, along):
    """Across a feather: how far from the shaft, and the lines that run out from it to the tip."""
    out = np.linalg.norm(away, axis=1)
    return out, np.sin((along - 0.9 * out) * 5.2)


def surfaces(sculpt):
    def quill(part, p, n):
        along, away, _ = nearest_on_path(part["path"], p)
        out, line = barbs(away, along)
        return 0.34 * step(0.75, 0.15, out) + 0.07 * line * step(0.3, 0.9, out) + 0.10 * fbm(p, 4, 2, 701)

    def vessel(part, p, n):
        return 0.05 * fbm(p, 9, 2, 702)

    def patina(part, p, n):
        near, _, name = cells(p, 4.2, 703)
        return 0.10 * fbm(p, 7, 2, 704) - 0.16 * np.where(name > 0.5, np.clip(1 - near * 2.2, 0, 1), 0)
    return dict(quill=quill, vessel=vessel, patina=patina, ferment=vessel)


def paints(w):
    """w is paintwork.py."""
    ramp, at = w.ramp, w.at
    # An owl at night: cream where it is lit, umber where it is not. And the cloth of a man who has slept in leaves for twenty years.
    w.TAWNYS = ramp("150b07", "352012", "62401f", "966736", "c69857", "e8c98c", "faeecb")
    w.DOWNS = ramp("241a17", "51403a", "87715c", "b9a382", "dcc9a4", "f0e4c6", "fdf8e8")
    w.LODENS = ramp("090b06", "191e0d", "313a18", "525e26", "7b8739", "a8b25a", "d8dc98")
    # Acid and what it does to copper, to an apron and to the man in it
    w.ACIDS = ramp("0a1c04", "1c4206", "3c7a08", "6eb80e", "a8ec22", "d8ff6a", "faffd0")
    w.KETTLES = ramp("1a0a08", "401a12", "743322", "a5533a", "cc7a55", "e8a880", "fbd8b8")
    w.PICKLED = ramp("131510", "2c3322", "4f5a39", "7a8455", "a5aa78", "cccb9f", "eeeacb")
    w.APRONS = ramp("150d0a", "33221a", "5c4230", "8a684a", "b28e68", "d3b68e", "f0dfc0")

    def quill(s):
        """Bars across, a pale shaft, a pale tip that is worn and a dark root."""
        out, line = barbs(s.away, s.along)
        bars = s.rules.get("bars", 4.0)
        wave = np.sin(math.tau * (s.share * bars + 0.05 * out + 0.10 * fbm(s.p, 3, 2, 711) - 0.12 + s.rules.get("phase", 0.0)))
        dark = step(0.05, 0.55, wave) * step(0.0, 0.25, s.share)
        s.color = at(s.ramp("TAWNYS"), s.light - 0.10 + 0.20 * s.share + 0.02 * line + 0.06 * fbm(s.p, 6, 2, 712))
        s.over(at(s.ramp("TAWNYS"), s.light - 0.38), s.rules.get("barred", 0.85) * dark)
        s.over(at(w.DOWNS, s.light + 0.12), 0.75 * step(0.90, 0.98, s.share))
        s.over(at(w.IVORIES, s.light + 0.06), 0.5 * step(0.36, 0.15, out) * step(0.97, 0.8, s.share))
        s.over(at(w.SOOTS, s.light - 0.1), 0.45 * s.deep)
        s.rough = 0.66 + 0.10 * fbm(s.p, 2, 2, 713)
        s.relief = 0.03 * line
        s.thin[:] = 0.12

    def patina(s):
        """Copper that has been hot, wet and never cleaned: bright on the edges, green in the corners."""
        s.color = at(s.ramp("KETTLES"), s.light + 0.02 + 0.07 * fbm(s.p, 6, 2, 721))
        green = step(0.02, 0.34, fbm(s.p, 5, 3, 722) + 0.55 * s.deep + 0.35 * (0.6 - s.sky) - 0.45 * s.worn) * s.rules.get("green", 0.8)
        s.over(at(w.VERDIGRIS, 0.9 * s.light + 0.14), np.clip(0.85 * green, 0, 1))
        s.over(at(s.ramp("KETTLES"), s.light + 0.42), 0.9 * s.worn)
        s.over(at(w.SOOTS, s.light - 0.1), 0.5 * s.deep)
        s.metal = 0.95 * (1 - 0.9 * np.clip(green, 0, 1)) * (1 - 0.6 * s.deep)
        s.rough = 0.30 + 0.40 * np.clip(green, 0, 1) + 0.10 * fbm(s.p, 2, 2, 723)

    def vessel(s):
        """Glass with something in it. colors are those of the liquid, level or fill say where it ends, glow how much light is in it, lighter shifts it."""
        up = np.array(s.rules.get("up", (0, 0, 1)), np.float32)
        high = s.q @ up
        level, deep = s.rules.get("level", 1e9), s.rules.get("depth", 24.0)
        if "fill" in s.rules:
            # Of a weapon, which armoury.py moves about: how far below the surface a point is
            level, high = 0.0, -s.rules["fill"](s.q)
        wet = step(level + 0.35, level - 0.35, high + 0.25 * np.sin(s.q @ np.array((0.9, 0.7, 0.4), np.float32)))
        lighter = s.rules.get("lighter", 0.0)
        t = np.clip((level - high) / deep, 0, 1) if level < 1e8 else 0.35 + 0 * high
        body = at(s.ramp("ACIDS"), 0.80 + lighter - 0.56 * t + 0.16 * fbm(s.p, 5, 3, 731) + 0.20 * (s.light - 0.5))
        near, _, name = cells(s.p, 2.2, 732)
        bubble = step(0.34, 0.24, near) * (name > 0.66)
        body = w.mix(body, at(s.ramp("ACIDS"), np.full(len(high), 0.97 + 0.5 * lighter, np.float32)), 0.8 * bubble)
        # Empty glass is nearly black at night, and dirty
        dry = at(w.STONES, 0.16 + 0.5 * (s.light - 0.5) + 0.10 * fbm(s.p, 5, 3, 733))
        s.color = w.mix(dry, body, wet)
        s.over(at(s.ramp("ACIDS"), np.full(len(high), 0.95 + 0.5 * lighter, np.float32)), 0.85 * wet * step(level - 1.1, level - 0.3, high) if level < 1e8 else 0 * high)
        # A window that is not there, painted where a glass blower would want it
        s.over(np.array((0.93, 1.0, 0.95), np.float32), 0.55 * step(0.955, 0.985, s.n @ np.array((-0.45, 0.45, 0.77), np.float32)))
        s.rough[:] = 0.06
        shine = s.rules.get("glow", 0.0)
        s.glow = (wet * shine * (0.35 + 0.75 * (1 - t))).astype(np.float32)
        s.thin = (0.30 * wet).astype(np.float32)
        if "marks" in s.rules:
            for where, colors, more in s.rules["marks"]:
                here = np.clip(where(s.q), 0, 1)
                s.over(at(getattr(w, colors), 0.5 + more + 0.3 * (s.light - 0.5)), here)
                s.glow = s.glow * (1 - here)

    return dict(quill=quill, patina=patina, vessel=vessel)
