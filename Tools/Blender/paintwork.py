"""Paints the textures of a sculpted character by rules, out of the raw maps that sculpt.py baked. Plain Python, no Blender.

    python Tools/Blender/paintwork.py Drowned [Broodling ...]

Writes three pictures to Tools/Blender/baked, in the conventions of Tools/Textures/process.py:
    T_<Id>_D   colour. Alpha: 0 solid, up to 0.5 light shines through thin parts, from 0.5 to 1 it glows by itself.
    T_<Id>_N   normal, green pointing down the picture
    T_<Id>_M   occlusion, roughness, metal
Colours are pixel art like the stones: few of them, in clusters of about a centimetre. Relief and shine stay finer.
"""

import multiprocessing
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import bossworks
import characters
import heroes_two_paint
from sculpted import BAKED, cells, fbm, nearest_on_path, perlin, ridge, step

RAW = Path(__file__).resolve().parent / "out" / "raw"
# Side of a cluster of paint in cm. The texels of the flagstones are 1.2 cm wide.
CLUSTER = 0.9


def ramp(*colors):
    """From the deepest shadow to the highest light, as written in any paint program."""
    return np.array([[int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)] for c in colors], np.float32)


DROWNED = ramp("0e1a24", "1b3540", "33585a", "558172", "86a987", "bccb9e", "e9ecc8")
BRUISED = ramp("170d22", "341b42", "5e2f5e", "8c4d74", "b47a86", "d2aaa0", "ecd5c0")
ROTTEN = ramp("0a0812", "1a1224", "2f2138", "4a344a", "6b4c5a", "94706e", "c4a08c")
RAWMEAT = ramp("1c0508", "45090f", "7c1219", "b02a2a", "cf5a4a", "e79479", "f4c5a5")
GORE = ramp("180306", "36060b", "640a12", "96121a", "c42a28", "e8604a", "ffb49a")
BONES = ramp("2c2018", "55412e", "836a4a", "b09a70", "d0c094", "e9dfba", "fbf6de")
LINEN = ramp("10131c", "1f2630", "343f48", "515d60", "717b78", "959b8e", "b8b8a2")
ROPES = ramp("20160f", "3e2c1c", "63492c", "8a6b40", "ae9058", "cbb37a", "e5d3a0")
STONES = ramp("14161f", "272b38", "424859", "62697a", "858c98", "a9adb2", "cdcdc8")
TRESSES = ramp("06070b", "0d1016", "171c24", "262d35", "3b454b", "59666a", "84928f")
WEEDS = ramp("0a140e", "14281a", "234426", "3c6632", "5e8a3e", "88ac50", "b7cc74")
LEECHES = ramp("08060a", "150d14", "281722", "432634", "66404a", "936a6c", "c8a49c")
HORNS = ramp("0e0a0c", "241a19", "443328", "6b543e", "957a5a", "bfa57e", "e6d2aa")
TIMBER = ramp("140f0c", "2a1e16", "463222", "654b31", "866746", "a98a61", "ccb086")
LEATHERS = ramp("0f0a08", "241711", "3f291c", "5d4029", "7e5b3b", "a17d54", "c6a47a")
IRONS = ramp("0c0e15", "1c202c", "323848", "515a6c", "78828f", "a6aeb4", "dadfdc")
RUSTS = ramp("190b08", "38170d", "602a13", "8a431d", "ad632e", "c98a4c", "dfb47e")
BRASSES = ramp("1a0f07", "3c260d", "684615", "966a22", "c29438", "e4c063", "fbe9a6")
MUDS = ramp("0e0907", "1e130d", "322015", "4a3120", "65472f", "836143", "a3825f")
SILKS = ramp("30303e", "50505e", "77767f", "9d9a9c", "bfbab4", "dad5c8", "f3efe0")
EGGS = ramp("2a0f16", "561f28", "8a3c3c", "b9665a", "d99a80", "edc8a6", "fbeecf")
CHITINS = ramp("0b0609", "1f0d14", "3a1720", "5b2530", "824046", "ad6c68", "dca894")
SWOLLEN = ramp("21121c", "43222f", "70424a", "9d6c69", "c29a8b", "dec5ae", "f3e6cd")


CRIMSONS = ramp("12040a", "2c0712", "550c1a", "841622", "ae2a2c", "cf5444", "ea9474")
IVORIES = ramp("2a2228", "4c4242", "776a5e", "a3947c", "c8b99a", "e2d6b8", "f6efd8")
# Of the players, see heroes.py. Each class has one colour that nobody else wears, as in Classes.json.
VIOLETS = ramp("0c0516", "1e0d35", "3a1b5c", "5e3289", "8a55ba", "b88cdf", "e2ccf6")
SHROUDS = ramp("0a0710", "17111f", "282033", "3d334a", "584d66", "7c718a", "aaa2b4")
GILDED = ramp("1c0e04", "452806", "7d4e0c", "b57d18", "e0ac34", "f7d468", "fff0b0")
BANDAGES = ramp("1f1a22", "40363c", "6f6159", "9d8d78", "c4b698", "e0d6b8", "f6f0da")
EMBERS = ramp("1a0505", "430b08", "7e170c", "b92c14", "e24e22", "f58a4e", "ffc79a")
SKINS = ramp("1c1214", "412a28", "6e4a40", "9a7059", "c1987a", "dfbd9c", "f5dec2")
PELTS = ramp("0d0807", "21130f", "3b231b", "59382b", "7b5440", "a07b5f", "c6a888")
STEELS = ramp("11141d", "2b3241", "505b6b", "7f8c99", "abb7be", "d2dadb", "f4f6f0")
OCHRES = ramp("170c04", "3a2107", "6e430c", "a56a12", "d2931f", "eebc46", "fbe096")
SOOTS = ramp("08070a", "121015", "1e1b22", "2e2a33", "443f49", "625c67", "8c8690")
MOSSES = ramp("06090b", "0f1719", "1c2a2b", "2f423f", "4a625a", "71897c", "a6b8a8")
VERDIGRIS = ramp("03140c", "062c1a", "0b5230", "148047", "2bb469", "6ade97", "c4f8d2")
STRAPS = ramp("0e0806", "22140d", "3d2617", "5c3d24", "7f5a37", "a8804f", "d2ad7a")


# Of the Gallows Gate
LIVID = ramp("0f0c1c", "25203c", "453b5c", "6b6080", "978ca2", "c3b9bd", "e9e2d8")
STRANGLED = ramp("10081c", "281338", "4a2352", "6e3a64", "966074", "c0988c", "e6cfb2")
SALLOW = ramp("120b0f", "2a1d21", "493433", "6b504a", "8a6d5e", "ab907b", "cdb9a2")
PLUMES = ramp("040408", "08090f", "10121c", "1b1f2f", "2d344a", "4d5872", "8d99b0")
# Of the Blood Altar
PORCELAIN = ramp("2c1c2c", "5c4454", "94787f", "c6aaa6", "e6d2c6", "f6e9dc", "fffaf0")
BLUSHED = ramp("2a060c", "6a1a22", "a8484a", "d4857a", "ecb8a2", "f8dcc6", "fff2e2")
# Of the Wanderers, one for each that nobody else wears
GASLIGHTS = ramp("04121c", "0a2c3e", "12526c", "1f7f9b", "45b0c4", "8edce0", "dcfbf6")
COBALTS = ramp("050a1e", "0c1a48", "15307e", "234fb4", "447bdc", "88b2f4", "d8e8ff")
HUNTERS = ramp("070d06", "122810", "224a1c", "3a7428", "62a03c", "9ac860", "daf0a6")


def at(colors, value):
    """Colours along a ramp, for values from 0 to 1."""
    x = np.clip(value, 0, 1) * (len(colors) - 1)
    return np.stack([np.interp(x, np.arange(len(colors)), colors[:, k]) for k in range(3)], axis=1).astype(np.float32)


def mix(a, b, amount):
    amount = np.asarray(amount, np.float32)
    return a + (b - a) * (amount[:, None] if amount.ndim == 1 and np.ndim(a) == 2 else amount)


class Spot:
    """The texels of one part: where they are and how much light and wear they get."""

    def __init__(self, fig, part, position, normal, sky, curve, height):
        self.part, self.rules = part, part["rules"]
        # p is for patterns, which grow with the character. q is where it really is.
        self.q, self.p, self.n, self.sky, self.curve, self.height = position, position / fig.grain, normal, sky, curve, height
        # What a painter would make light: what looks up, stands out, and is not hidden.
        self.light = 0.50 + 0.30 * (sky - 0.62) + 0.34 * curve + 0.15 * normal[:, 2] + 0.05 * normal[:, 0]
        self.worn, self.deep = step(0.20, 0.6, curve), step(0.12, 0.5, -curve)
        self.color = None
        self.rough, self.metal = np.full(len(position), 0.7, np.float32), np.zeros(len(position), np.float32)
        self.thin, self.glow = np.zeros(len(position), np.float32), np.zeros(len(position), np.float32)
        self.relief = np.zeros(len(position), np.float32)
        if part["path"]:
            self.along, self.away, self.share = nearest_on_path(np.array(part["path"]) / fig.grain, self.p)
        else:
            self.along, self.away, self.share = -self.p[:, 2], self.p * (1, 1, 0), np.zeros(len(position), np.float32)

    def ramp(self, usual):
        return globals()[self.rules.get("colors", usual)]

    def fibres(self, stretch):
        return (self.away + np.array([1.0, 0.6, 0.3]) * (self.along / stretch / 1.2)[:, None]).astype(np.float32)

    def over(self, color, amount, rough=None):
        self.color = mix(self.color, color, amount)
        if rough is not None:
            self.rough = mix(self.rough, rough, amount)


# One function for each `paint` of sculpted.py

def flushed(s):
    """Close to the body a limb still has blood in it."""
    if "flush" in s.rules:
        spot, near, far = s.rules["flush"]
        s.over(at(SWOLLEN, s.light + 0.04 + 0.10 * fbm(s.p, 7, 2, 209)), 0.85 * step(far, near, np.linalg.norm(s.q - spot, axis=1) + 0.3 * (far - near) * fbm(s.p, 8, 2, 210)))


def skin(s, usual="DROWNED", veins=0.55):
    p, colors = s.p, s.ramp(usual)
    blotch = fbm(p, 11, 2, 201)
    s.color = at(colors, s.light + 0.08 * fbm(p, 2.4, 2, 202) + 0.14 * blotch)
    s.over(at(BRUISED, s.light + 0.04), 0.9 * step(0.08, 0.26, fbm(p, 15, 2, 203)))
    if "dead" in s.rules:
        # Hands and feet die first
        high, low = s.rules["dead"]
        s.over(at(ROTTEN, s.light * 0.85 - 0.14 + 0.08 * blotch), 0.95 * step(high, low, s.q[:, 2] + 0.2 * (high - low) * blotch))
    flushed(s)
    # Blue lines under it, red where it is thin and folded
    line = step(0.72, 0.93, ridge(p + 3 * fbm(p, 9, 2, 204)[:, None], 9, 205, 2))
    s.over(at(ramp("161c34", "26335a", "3d4f7a", "5a6c92"), s.light), veins * line)
    s.over(at(RAWMEAT, s.light - 0.10), 0.55 * s.deep)
    s.over(at(colors, s.light + 0.28), 0.5 * s.worn)
    s.rough = 0.40 + 0.14 * fbm(p, 2, 2, 206) - 0.10 * line
    s.relief = 0.05 * fbm(p, 0.8, 2, 207) + 0.08 * line - 0.05 * step(0.3, 0.1, cells(p, 1.1, 208)[0])
    s.thin = np.full(len(p), 0.18, np.float32)


def bloated(s):
    skin(s, veins=0.85)
    p = s.p
    stretched = step(0.0, 0.5, fbm(p, 14, 2, 211))
    s.over(at(SWOLLEN, s.light + 0.16), 0.55 * stretched)
    marks = step(0.66, 0.95, ridge(p * np.array([1, 1, 0.35], np.float32), 4.5, 212))
    s.over(at(RAWMEAT, s.light + 0.05), 0.4 * marks * stretched)
    s.rough = s.rough - 0.08


def flesh(s):
    q = s.fibres(5)
    s.color = at(RAWMEAT, s.light + 0.02 + 0.22 * fbm(q, 1.5, 2, 221))
    fat = step(0.62, 0.9, ridge(s.p, 4, 222))
    s.over(at(EGGS, s.light + 0.2), 0.55 * fat)
    s.rough = 0.26 + 0.1 * fbm(s.p, 1.5, 2, 223)
    s.relief = 0.10 * fbm(q, 0.9, 2, 224)
    s.thin[:] = 0.25


def gore(s):
    """Blood thick enough to hang."""
    s.color = at(GORE, s.light * 0.8 - 0.02 + 0.2 * fbm(s.fibres(5), 1.6, 2, 231)) * s.rules.get("dark", 1.0)
    s.rough[:] = 0.10
    s.thin[:] = 0.3


def leech(s):
    s.color = at(LEECHES, s.light + 0.14 * np.sin(s.along * 4.2))
    s.rough[:] = 0.14
    s.relief = 0.06 * np.sin(s.along * 4.2)


def bone(s):
    q = s.fibres(7)
    s.color = at(BONES, s.light + 0.06 + 0.12 * fbm(s.p, 3, 3, 241))
    s.over(at(MUDS, s.light + 0.1), 0.7 * step(0.55, 0.95, ridge(q, 2.0, 242)) + 0.5 * s.deep)
    s.over(at(BONES, s.light + 0.28), 0.6 * s.worn)
    s.rough = 0.52 + 0.15 * fbm(s.p, 2, 2, 243)
    s.relief = -0.08 * step(0.6, 0.95, ridge(q, 2.0, 242))


def patterned(s):
    """A second colour where the part says so: the stripe of a surcoat, the halves of a shield."""
    if "pattern" in s.rules:
        s.over(at(globals()[s.rules["second"]], s.light + 0.10 * fbm(s.p, 2, 2, 254)), s.rules["pattern"](s.q).astype(np.float32))


def mail(s):
    s.color = at(IRONS, s.light - 0.10 + 0.10 * fbm(s.p, 4, 2, 361) + 0.9 * np.clip(s.height, -0.25, 0.25))
    rust = step(0.05, 0.4, fbm(s.p, 7, 3, 362)) * 0.7
    s.over(at(RUSTS, s.light), rust)
    s.metal = 0.85 * (1 - rust)
    s.rough = 0.44 + 0.3 * rust


def cloth(s):
    p, q = s.p, s.fibres(4)
    s.color = at(s.ramp("LINEN"), s.light - 0.07 + 0.11 * fbm(q, 4, 2, 251) + 0.03 * fbm(p, 1.2, 2, 252))
    patterned(s)
    # Stains that dried with an edge, a patch here and there, and threads that have gone pale on the folds
    water = fbm(p, 9, 3, 253)
    s.over(at(MUDS, s.light - 0.05), 0.32 * step(0.05, 0.3, water))
    s.over(at(s.ramp("LINEN"), s.light - 0.2), 0.5 * step(0.07, 0.0, np.abs(water - 0.05)))
    s.over(at(s.ramp("LINEN"), s.light + 0.16), 0.45 * s.worn)
    threads = np.maximum(np.sin(p[:, 2] * 7.5), np.sin((p[:, 0] + p[:, 1]) * 7.5))
    s.color = s.color * (1 + 0.05 * threads)[:, None]
    s.relief = 0.035 * threads
    s.rough = 0.82 - 0.2 * step(0.05, 0.3, water)
    s.thin[:] = 0.12


def hair(s):
    q = s.fibres(18)
    s.color = at(s.ramp("TRESSES"), s.light - 0.05 + 0.34 * fbm(q, 0.9, 2, 261) + 0.12 * fbm(s.p, 7, 2, 262))
    s.rough = 0.34 + 0.16 * fbm(q, 0.8, 2, 263)
    s.relief = 0.13 * fbm(q, 0.55, 2, 264)


def feather(s):
    """Black, until the light runs along it. Then it is blue and violet."""
    q = s.fibres(9)
    s.color = at(PLUMES, s.light + 0.02 + 0.26 * fbm(q, 0.8, 2, 371))
    s.over(at(BRUISED, s.light - 0.06), 0.45 * step(0.05, 0.4, fbm(s.p, 7, 2, 372)))
    s.over(at(PLUMES, s.light + 0.3), 0.7 * s.worn)
    s.rough = 0.36 + 0.14 * fbm(q, 1, 2, 373)
    s.relief = 0.10 * fbm(q, 0.5, 2, 374)


def weed(s):
    s.rules = {**s.rules, "colors": "WEEDS"}
    hair(s)
    s.rough[:] = 0.28
    s.thin[:] = 0.4


def silk(s):
    q = s.fibres(10)
    s.color = at(SILKS, s.light + 0.28 * fbm(q, 1.1, 2, 271) + 0.05)
    s.over(at(EGGS, s.light - 0.1), 0.45 * s.deep)
    s.rough = 0.42 + 0.2 * fbm(q, 1, 2, 272)
    s.relief = 0.12 * fbm(q, 0.7, 2, 273)
    s.thin[:] = 0.38


def egg(s):
    """A skin with something in it: pale above, red and lit from within below."""
    p = s.p
    s.color = at(EGGS, s.light + 0.14 + 0.12 * fbm(p, 5, 3, 281))
    line = step(0.66, 0.92, ridge(p + 2 * fbm(p, 6, 2, 282)[:, None], 6.5, 283))
    s.over(at(RAWMEAT, s.light - 0.05), 0.75 * line)
    s.over(at(EGGS, s.light + 0.35), 0.5 * s.worn)
    s.rough = 0.17 + 0.1 * fbm(p, 2, 2, 284)
    s.relief = 0.10 * line
    s.thin[:] = 0.5
    if s.rules.get("lit"):
        # Something in there gives light of its own, where the skin is stretched thinnest
        heart = step(0.95, 0.35, np.linalg.norm(s.q - s.rules["middle"], axis=1) / s.rules["wide"] + 0.35 * fbm(p, 9, 2, 285)) * (1 - 0.85 * line)
        s.over(at(ramp("5a0c16", "9c1c1c", "d8481e", "f58a34", "ffd070"), heart), 0.25 + 0.65 * heart)
        s.glow = s.rules["lit"] * heart * (0.4 + 0.6 * step(0.1, 0.6, heart))


def chitin(s):
    p, q = s.p, s.fibres(2.2)
    near, second, name = cells(q, 3.0, 91)
    s.color = at(s.ramp("CHITINS"), s.light + 0.16 * (name - 0.5) + 0.10 * fbm(p, 2, 2, 291))
    s.over(at(CHITINS, s.light - 0.3), 0.7 * step(0.14, 0.02, second - near))
    s.over(at(EGGS, s.light + 0.1), 0.45 * s.worn)
    s.rough = 0.26 + 0.16 * fbm(p, 1.5, 2, 292) + 0.25 * step(0.14, 0.02, second - near)
    s.relief = -0.10 * step(0.14, 0.0, second - near)


def horn(s):
    q = s.fibres(8)
    s.color = at(s.ramp("HORNS"), s.light + 0.16 * fbm(q, 0.9, 2, 301) + 0.22 * (0.35 - s.share))
    s.rough = 0.34 + 0.12 * fbm(q, 1, 2, 302)
    s.relief = 0.06 * fbm(q, 0.6, 2, 303)


def stone(s):
    p = s.p
    s.color = at(STONES, s.light + 0.18 * fbm(p, 4, 3, 311) + 0.06 * fbm(p, 1.1, 1, 312))
    s.over(at(WEEDS, s.light + 0.02), 0.75 * step(0.05, 0.35, fbm(p, 6, 3, 313) + 0.25 * s.n[:, 2]))
    s.over(at(STONES, s.light + 0.3), 0.6 * s.worn)
    s.rough = 0.62 + 0.2 * fbm(p, 2, 2, 314)
    s.relief = 0.08 * fbm(p, 0.8, 2, 315)


def rope(s):
    size = s.rules.get("thick", 1.6)
    s.color = at(ROPES, s.light + 0.25 * fbm(s.fibres(4), 0.8, 2, 321) + 0.10 * fbm(s.p, 5, 2, 322))
    s.over(at(ROPES, s.light - 0.3), 0.6 * step(-0.05, -0.16, s.height / size))
    s.rough[:] = 0.78
    s.relief = 0.05 * fbm(s.fibres(5), 0.4, 1, 323)


def metal(s):
    p = s.p
    s.color = at(s.ramp("IRONS"), s.light + 0.03 + 0.14 * fbm(p, 5, 3, 331))
    scratches = step(0.8, 0.97, ridge(p * np.array([0.35, 1.3, 1.0], np.float32), 2.6, 332, 2))
    rust = step(0.02, 0.34, fbm(p, 6, 4, 333) + 0.35 * s.deep - 0.55 * s.worn) * s.rules.get("rust", 0.8)
    s.over(at(s.ramp("IRONS"), s.light + 0.25), 0.5 * scratches)
    s.over(at(s.ramp("IRONS"), s.light + 0.42), 0.85 * s.worn)
    s.over(at(RUSTS, s.light + 0.16 * fbm(p, 1.4, 2, 334)), rust)
    s.metal = 0.95 * (1 - rust)
    s.rough = 0.36 + 0.12 * fbm(p, 2, 2, 335) + 0.42 * rust - 0.1 * s.worn
    s.relief = -0.06 * scratches + 0.10 * rust * fbm(p, 0.7, 2, 336)


def leather(s):
    p = s.p
    s.color = at(LEATHERS, s.light + 0.14 * fbm(p, 3, 3, 341))
    s.over(at(LEATHERS, s.light + 0.3), 0.7 * s.worn)
    s.rough = 0.55 + 0.15 * fbm(p, 2, 2, 342)
    s.relief = -0.06 * step(0.6, 0.95, ridge(p, 1.5, 343))


def wood(s):
    q = s.fibres(9)
    s.color = at(TIMBER, s.light + 0.3 * fbm(q, 1.0, 2, 351))
    if "base" in s.rules:
        # Painted once. Half of it has come off again.
        bare = s.color
        s.color = at(globals()[s.rules["base"]], s.light + 0.16 * fbm(q, 1.0, 2, 353))
        patterned(s)
        s.over(bare, step(0.10, 0.28, fbm(s.p, 4, 4, 354) + 0.5 * s.worn))
    s.over(at(TIMBER, s.light + 0.3), 0.5 * s.worn)
    s.rough[:] = 0.72
    s.relief = 0.08 * fbm(q, 0.7, 2, 352)


def eye(s):
    color = np.array(s.rules.get("color", (0.80, 0.98, 0.90)), np.float32)
    s.color = np.ones((len(s.p), 1), np.float32) * color
    s.rough[:] = 0.1
    s.glow[:] = s.rules.get("glow", 0.55)


def straight(s, stretch):
    """Fibres along the line between the ends of a part, without the breaks at the joints of its path."""
    if not s.part["path"]:
        return s.fibres(stretch)
    path = np.array(s.part["path"]) / (s.q[0, 0] / s.p[0, 0] if s.p[0, 0] else 1)
    along, away, _ = nearest_on_path(path[[0, -1]], s.p)
    return (away + np.array([1.0, 0.6, 0.3]) * (along / stretch / 1.2)[:, None]).astype(np.float32)


def height_light(s):
    """Painted light: brighter towards the shoulders, darker towards a hem. Half of the small bumps stay out of it, they only make noise."""
    light, z = s.light - 0.18 * s.curve, s.q[:, 2]
    if "lift" in s.rules:
        low, high, amount = s.rules["lift"]
        light = light + amount * step(low, high, z)
    if "fade" in s.rules:
        high, low = s.rules["fade"]
        light = light - 0.24 * step(high, low, z)
    return light


def robe(s):
    """Heavy cloth in long folds. Cleaner than cloth(), so that its colour still reads from far away."""
    q, light = straight(s, 8), height_light(s)
    colors = s.ramp("LINEN")
    s.color = at(colors, light - 0.02 + 0.20 * fbm(q, 2.6, 2, 421) + 0.07 * fbm(s.p, 13, 2, 422))
    if "pattern" in s.rules:
        # Thread that has come off in places
        here = s.rules["pattern"](s.q) * step(0.52, 0.34, fbm(s.p, 5, 3, 424))
    else:
        here = np.zeros(len(s.p), np.float32)
    s.over(at(colors, light - 0.24), 0.40 * s.deep)
    s.over(at(colors, light + 0.16), 0.30 * s.worn)
    if "pattern" in s.rules:
        s.over(at(globals()[s.rules["second"]], light - 0.03 + 0.10 * fbm(s.p, 2, 2, 423)), here)
    s.relief = 0.05 * fbm(s.p, 1.1, 2, 425)
    s.rough[:] = 0.84
    s.thin[:] = 0.10
    if s.rules.get("second") == "GILDED":
        s.metal, s.rough = 0.6 * here, s.rough - 0.42 * here


def hide(s):
    """The skin of somebody who is alive, and has been cut before."""
    p, colors = s.p, s.ramp("SKINS")
    s.color = at(colors, s.light + 0.03 + 0.07 * fbm(p, 6, 2, 431) + 0.03 * fbm(p, 1.6, 2, 432))
    s.over(at(RAWMEAT, s.light + 0.06), 0.20 * step(0.0, 0.4, fbm(p, 9, 2, 433)) + 0.25 * s.deep)
    scar = step(0.80, 0.97, ridge(p * np.array([1, 0.6, 0.45], np.float32), 10, 434, 1)) * step(-0.05, 0.15, fbm(p, 14, 2, 435))
    s.over(at(colors, s.light + 0.24), 0.75 * scar)
    patterned(s)
    s.over(at(colors, s.light + 0.24), 0.45 * s.worn)
    s.rough = 0.50 + 0.12 * fbm(p, 2, 2, 436)
    if "bloodied" in s.rules:
        # Up to the elbows
        high, low = s.rules["bloodied"]
        wet = step(high, low, s.q[:, 2] + 9 * fbm(p * np.array([1, 1, 0.35], np.float32), 4, 2, 437))
        s.over(at(GORE, s.light * 0.85 + 0.02), 0.92 * wet, 0.14)
    s.relief = 0.05 * fbm(p, 0.8, 2, 438) + 0.10 * scar
    s.thin[:] = 0.14


def fur(s):
    q = straight(s, 9)
    s.color = at(s.ramp("PELTS"), s.light - 0.16 * s.curve - 0.02 + 0.30 * fbm(q, 1.2, 2, 441) + 0.14 * fbm(s.p, 9, 2, 442) + 0.22 * np.clip(s.height, -0.8, 0.8) + 0.16 * (s.share - 0.5) * (s.part["path"] is not None))
    s.rough = 0.72 + 0.12 * fbm(q, 1, 2, 443)
    s.relief = 0.14 * fbm(q, 0.6, 2, 444)


def wax(s):
    s.color = at(IVORIES, s.light + 0.20 + 0.06 * fbm(s.p, 3, 2, 451))
    s.rough[:] = 0.34
    s.thin[:] = 0.45


def glass(s):
    s.color = np.ones((len(s.p), 1), np.float32) * np.array(s.rules["color"], np.float32) * (0.35 + 0.6 * np.clip(s.light, 0, 1))[:, None]
    s.rough[:] = 0.08
    s.glow[:] = 0.12


PAINTS = {f.__name__: f for f in (robe, hide, fur, wax, glass, skin, bloated, flesh, gore, leech, bone, cloth, hair, weed, silk, egg, chitin, horn, stone, rope, metal, mail, leather, wood, eye, feather)}


# Of the Blackwood
BARKS = ramp("070406", "140c0c", "23160f", "38241a", "533827", "70503a", "8f6d52")


def bark(s):
    """Grey and dead outside. Where it has split, the wood below is red and wet."""
    q = s.fibres(6)
    s.color = at(s.ramp("BARKS"), s.light + 0.02 + 0.16 * fbm(q, 2.0, 2, 461) + 0.10 * np.clip(s.height, -0.8, 0.5) + 0.07 * fbm(s.p, 12, 2, 462))
    # Whole strips of it have come off and left the pale wood
    bare = step(0.10, 0.30, fbm(s.fibres(10), 7, 2, 463))
    s.over(at(BONES, s.light - 0.10 + 0.14 * fbm(q, 0.9, 2, 464)), 0.16 * bare)
    s.over(at(MOSSES, s.light + 0.02), 0.6 * step(0.08, 0.36, fbm(s.p, 8, 3, 465) + 0.3 * s.n[:, 2] - 0.15) * (1 - bare))
    furrow = step(0.42, 0.95, ridge(q, 4.2, 151))
    bleeding = step(0.02, 0.30, fbm(s.p, 13, 2, 466))
    s.over(at(GORE, s.light * 0.8 + 0.10), 0.85 * furrow * bleeding, 0.22)
    s.over(at(BONES, s.light + 0.04), 0.28 * s.worn)
    s.rough = np.where(furrow * bleeding > 0.4, 0.22, 0.80).astype(np.float32)
    s.relief = 0.10 * fbm(q, 0.8, 2, 467) - 0.10 * furrow


PAINTS["bark"] = bark


# Of the heroes and their clothes, see anatomy.py. Each of them has to be told from the others by its shine alone.

WEATHERED = ramp("0b0c12", "1d212b", "394049", "5f6870", "8b9599", "bcc4c2", "eef0e8")
PITCH = ramp("050406", "0b090d", "131016", "1c1820", "2a252e", "3c3641", "5a5260")
HEMPS = ramp("171015", "30232a", "51413f", "786356", "a18a72", "c9b594", "ebdfc0")


def wool(s):
    """Heavy and dull: no shine at all, a weave that is seen from near, bald along the folds, wet and dirty at the hem."""
    q, light, colors = straight(s, 7), height_light(s), s.ramp("LINEN")
    light = light - 0.10 * s.curve + 0.42 * (s.sky - 0.66)
    s.color = at(colors, light - 0.07 + 0.05 * fbm(q, 2.6, 2, 471) + 0.07 * fbm(s.p, 14, 2, 472))
    here = np.zeros(len(s.p), np.float32)
    if "pattern" in s.rules:
        here = s.rules["pattern"](s.q) * step(0.56, 0.38, fbm(s.p, 4, 3, 473))
        s.over(at(globals()[s.rules["second"]], light - 0.01 + 0.10 * fbm(s.p, 1.6, 2, 474)), here)
    s.over(at(colors, light + 0.14), 0.30 * s.worn * step(0.0, 0.3, fbm(s.p, 6, 2, 475)))
    s.over(at(colors, light - 0.26), 0.5 * s.deep)
    around = np.arctan2(s.p[:, 1], s.p[:, 0]) * np.maximum(4.0, np.hypot(s.p[:, 0], s.p[:, 1]))
    weave = np.sin(s.p[:, 2] * 9.0) * np.sin(around * 9.0)
    s.color = s.color * (1 + 0.07 * weave)[:, None]
    s.relief = 0.040 * weave + 0.05 * fbm(s.p, 0.7, 2, 476)
    s.rough, s.thin[:] = 0.90 + 0.06 * fbm(s.p, 3, 2, 477), 0.06
    if s.rules.get("second") in ("GILDED", "BRASSES"):
        s.metal, s.rough = 0.75 * here, s.rough - 0.50 * here


def cured(s):
    """Dark and greasy in the middle, pale where it has cracked and where it bends."""
    p, colors = s.p, s.ramp("LEATHERS")
    near, second, name = cells(p + 0.8 * fbm(p, 3, 2, 165)[:, None], 2.6, 166)
    dry = step(-0.15, 0.2, fbm(p, 8, 2, 167))
    crack = dry * step(0.13, 0.03, second - near)
    s.color = at(colors, s.light - 0.10 + 0.06 * (name - 0.5) * dry + 0.12 * fbm(p, 5, 2, 481))
    s.over(at(colors, s.light - 0.30), 0.35 * crack)
    s.over(at(colors, s.light + 0.18), 0.45 * s.worn)
    patterned(s)
    s.rough = 0.44 + 0.26 * dry - 0.10 * s.worn + 0.08 * fbm(p, 2, 2, 482)
    s.relief = 0.05 * fbm(p, 0.55, 2, 483) - 0.10 * crack


def plate(s):
    """Steel that is oiled, used and never polished: bright along every edge, black in every corner."""
    p, colors = s.p, s.ramp("WEATHERED")
    rusty = s.rules.get("rust", 0.35)
    s.color = at(colors, s.light - 0.02 + 0.07 * fbm(p, 7, 2, 491))
    fine = step(0.86, 0.99, ridge(p * np.array([0.3, 1.5, 1.1], np.float32), 1.7, 492, 2))
    old = step(0.10, 0.42, fbm(p, 5, 4, 493) + 0.45 * s.deep + 0.25 * (0.55 - s.sky) - 0.5 * s.worn) * rusty * 1.8
    old = np.clip(old, 0, 1)
    s.over(at(colors, s.light + 0.22), 0.4 * fine)
    s.over(at(RUSTS, s.light - 0.02 + 0.16 * fbm(p, 1.2, 2, 494)), old)
    s.over(at(SOOTS, s.light - 0.10), 0.65 * s.deep)
    s.over(at(colors, s.light + 0.46), 0.9 * s.worn)
    s.metal = 0.97 * (1 - old) * (1 - 0.6 * s.deep)
    s.rough = 0.33 + 0.10 * fbm(p, 3, 2, 495) + 0.45 * old + 0.22 * s.deep + 0.08 * fine
    s.relief = -0.03 * fine + 0.10 * old * fbm(p, 0.6, 2, 496)


def living(s):
    """Skin with blood below it: red on knuckles, nose and ears, blue where it is thin, old cuts across it."""
    p, colors = s.p, s.ramp("SKINS")
    s.color = at(colors, s.light + 0.01 + 0.05 * fbm(p, 5, 2, 501))
    s.over(at(RAWMEAT, s.light + 0.16), 0.16 * step(-0.05, 0.35, fbm(p, 7, 2, 502)) + 0.16 * s.worn)
    s.over(at(BRUISED, s.light + 0.02), 0.22 * s.deep + 0.14 * step(0.15, 0.4, fbm(p, 9, 2, 503)))
    scar = step(0.86, 0.98, ridge(p * np.array([1, 0.6, 0.45], np.float32), 11, 504, 1)) * step(0.0, 0.2, fbm(p, 13, 2, 505))
    s.over(at(colors, s.light + 0.26), 0.7 * scar)
    patterned(s)
    for spot, radius, amount in s.rules.get("rosy", ()):
        s.over(at(RAWMEAT, s.light + 0.12), amount * step(radius, radius * 0.3, np.linalg.norm(s.q - np.array(spot, np.float32), axis=1)))
    s.rough = 0.46 + 0.10 * fbm(p, 1.5, 2, 506) - 0.06 * s.worn
    s.relief = 0.035 * fbm(p, 0.45, 2, 507) + 0.06 * scar
    s.thin[:] = 0.16


def white(s):
    """Of an eye."""
    red = step(0.80, 0.97, ridge(s.p, 1.3, 511))
    s.color = at(IVORIES, s.light + 0.14)
    s.over(at(RAWMEAT, s.light + 0.1), 0.5 * red + 0.4 * step(0.5, 0.25, s.sky))
    s.rough[:] = 0.10


def void(s):
    s.color = np.full((len(s.p), 3), 0.012, np.float32)
    s.rough[:] = 0.95 if s.rules.get("dull") else 0.12


def locks(s):
    """Hair: dark at the root, and the light runs along it."""
    q = straight(s, 12)
    s.color = at(s.ramp("TRESSES"), s.light - 0.20 * s.curve - 0.10 + 0.26 * fbm(q, 0.7, 2, 521) + 0.26 * np.clip(s.share, 0, 1) * (s.part["path"] is not None) + 0.10 * fbm(s.p, 8, 2, 522))
    s.rough = 0.48 + 0.14 * fbm(q, 0.7, 2, 523)
    s.relief = 0.10 * fbm(q, 0.45, 2, 524)
    s.thin[:] = 0.08


PAINTS.update(wool=wool, cured=cured, plate=plate, living=living, white=white, void=void, locks=locks)
PAINTS.update(bossworks.paints(sys.modules[__name__]))
PAINTS.update(heroes_two_paint.paints(sys.modules[__name__]))


# What happened to all of it

def wounds(fig, s, fuse):
    for cut in fig.gashes:
        if not fuse or (cut["only"] and cut["only"] != fuse):
            continue
        along, away, share = nearest_on_path(cut["points"], s.q)
        r = np.linalg.norm(away, axis=1) / (cut["width"] * (0.35 + 0.65 * np.sin(np.pi * np.clip(share, 0, 1))))
        here = (share > -0.02) & (share < 1.02)
        s.over(at(BRUISED, s.light - 0.05), here * 0.8 * step(2.6, 1.3, r))
        s.over(at(RAWMEAT, s.light + 0.16), here * 0.9 * step(1.55, 1.15, r), 0.3)
        s.over(at(GORE, 0.55 - 0.45 * step(0.9, 0.3, r)), here * step(1.0, 0.8, r), 0.12)
        if cut["stitches"]:
            thread = here * step(0.62, 0.36, np.abs((along / cut["stitches"]) % 1 - 0.5) * cut["stitches"]) * step(2.2, 1.9, r)
            s.over(at(ROPES, s.light + 0.3), thread, 0.8)
            s.relief = s.relief + 0.5 * thread


def stains(fig, s):
    p = s.q
    streaks = fbm(s.p * np.array([1, 1, 0.22], np.float32), 2.6, 2, 401)
    edge = fbm(s.p, 3.5, 3, 402)
    amount = np.zeros(len(p), np.float32)
    for spot, radius, strength in fig.stains:
        d = p - np.array(spot, np.float32)
        # It runs down further than it flew up
        d[:, 2] = np.where(d[:, 2] < 0, d[:, 2] * 0.55, d[:, 2] * 1.2)
        near = 1 - np.linalg.norm(d, axis=1) / radius
        amount = np.maximum(amount, strength * np.clip(near * 1.5 + 0.55 * edge + 0.75 * streaks - 0.05, 0, 1) * (near > -0.15))
    fresh = step(0.50, 0.72, amount)
    s.over(at(GORE, s.light * 0.55), 0.85 * step(0.22, 0.45, amount), 0.55)
    s.over(at(GORE, s.light * 0.8 + 0.03), 0.95 * fresh, 0.11)
    s.relief = s.relief + 0.12 * fresh
    s.metal = s.metal * (1 - step(0.3, 0.6, amount))


def splashes(fig, s):
    """What stains() does, for those who are looked at from near: soaked in the middle, runs that end in a drop, a spray around it, and a dark edge where it dried."""
    p, cloth = s.q, s.part["paint"] in ("wool", "robe", "cloth", "locks", "fur")
    runs, edge = fbm(s.p * np.array([1, 1, 0.13], np.float32), 1.9, 2, 401), fbm(s.p, 3.0, 3, 402)
    near_drop, _, name = cells(s.p * np.array([1, 1, 0.55], np.float32), 2.1, 403)
    drop = step(0.30, 0.20, near_drop + 0.18 * name)
    amount, spray = np.zeros(len(p), np.float32), np.zeros(len(p), np.float32)
    for spot, radius, strength in fig.stains:
        d = p - np.array(spot, np.float32)
        below = d[:, 2] < 0
        d[:, 2] = np.where(below, d[:, 2] * np.where(runs > 0.12, 0.42, 0.85), d[:, 2] * 1.2)
        near = 1 - np.linalg.norm(d, axis=1) / radius
        amount = np.maximum(amount, strength * np.clip(near * 1.55 + 0.55 * edge + 0.5 * runs * below - 0.12, 0, 1) * (near > -0.1))
        spray = np.maximum(spray, strength * step(-0.95, 0.1, near) * (name < 0.15 + 0.6 * np.clip(near + 0.9, 0, 1)))
    amount = np.maximum(amount, 0.95 * drop * (spray > 0.3) * step(0.2, 0.6, spray))
    soaked, dry = step(0.52, 0.66, amount), step(0.26, 0.42, amount)
    s.over(at(GORE, s.light * 0.42), 0.80 * dry, 0.62)
    s.over(at(GORE, s.light * (0.55 if cloth else 0.72) + 0.02), 0.94 * soaked, 0.24 if cloth else 0.07)
    s.relief = s.relief * (1 - 0.6 * soaked) + 0.10 * soaked
    s.metal = s.metal * (1 - step(0.3, 0.6, amount))


def mud(fig, s):
    """Whoever walks through a swamp wears it."""
    top = getattr(fig, "mud", 0)
    if top:
        depth = step(0.35, -0.15, (s.q[:, 2] - top * 0.35) / top + 0.30 * fbm(s.p, 6, 3, 411) - 0.15 * s.deep)
        s.over(at(MUDS, s.light + 0.05 + 0.12 * fbm(s.p, 2, 2, 412)), 0.9 * depth, 0.32)
        s.relief = s.relief + 0.25 * depth * fbm(s.p, 1.5, 2, 413)
        s.metal = s.metal * (1 - depth)


def paint(name):
    fig, *_ = characters.sculpture(name)
    with np.load(RAW / f"{name}.npz") as data:
        raw = {key: data[key] for key in data.files}
    size, index = int(raw["size"]), raw["index"]
    position, normal = raw["position"], raw["normal"].astype(np.float32)
    sky, curve, height = (raw[k].astype(np.float32) for k in ("sky", "curve", "height"))
    count = len(index)
    color, relief = np.zeros((count, 3), np.float32), np.zeros(count, np.float32)
    rough, metal_, thin, glow = (np.zeros(count, np.float32) for _ in range(4))

    def brush(number, chosen):
        part = fig.parts[number]
        s = Spot(fig, part, position[chosen], normal[chosen], sky[chosen], curve[chosen], height[chosen])
        PAINTS[part["paint"]](s)
        s.color = s.color * np.array(part["tint"], np.float32)
        if part["paint"] not in ("eye", "white", "void"):
            wounds(fig, s, part["fuse"])
            mud(fig, s)
            (splashes if getattr(fig, "near", False) else stains)(fig, s)
        # Painted shadow: cold in the gaps, as if by hand
        gap = step(0.42, 0.06, s.sky)
        s.color = s.color * mix(np.ones(3, np.float32), np.array([0.42, 0.38, 0.52], np.float32), gap[:, None] * (1 - s.glow[:, None]))
        color[chosen], relief[chosen] = s.color, s.relief
        rough[chosen], metal_[chosen], thin[chosen], glow[chosen] = s.rough, s.metal, s.thin, s.glow

    # Handfuls of texels that fit into the cache of a processor core, several at a time
    order = np.argsort(raw["part"], kind="stable")
    ends = np.searchsorted(raw["part"][order], np.arange(len(fig.parts) + 1))
    jobs = [(number, order[a:min(a + 20000, ends[number + 1])]) for number in range(len(fig.parts)) for a in range(ends[number], ends[number + 1], 20000)]
    with ThreadPoolExecutor(6) as pool:
        for _ in pool.map(lambda job: brush(*job), jobs):
            pass

    # Clusters: every cube of space gets the mean colour of what lies in it
    pure = color.copy()
    grid = np.floor(position / getattr(fig, "cluster", CLUSTER)).astype(np.int64)
    grid -= grid.min(axis=0)
    span = grid.max(axis=0) + 1
    _, cluster = np.unique(grid[:, 0] * span[1] * span[2] + grid[:, 1] * span[2] + grid[:, 2], return_inverse=True)
    weight = np.bincount(cluster)
    color = np.stack([np.bincount(cluster, color[:, k]) / weight for k in range(3)], axis=1)[cluster]
    flat = Image.fromarray(np.uint8(np.clip(color, 0, 1) * 255 + 0.5)[None, :, :])
    color = np.asarray(flat.quantize(colors=fig.palette, method=getattr(fig, "choice", Image.Quantize.MEDIANCUT), kmeans=getattr(fig, "means", 0), dither=Image.Dither.NONE).convert("RGB"), np.float32)[0] / 255
    # Eyes are only a few texels wide and would take the colour of the face
    color = np.where(glow[:, None] > 0.5, pure, color)

    def sheet(values, empty):
        picture = np.full((size * size, values.shape[1]), np.nan, np.float32)
        picture[index] = values
        picture = picture.reshape(size, size, -1)
        # The colour runs over the seams, so that no gap shows in the distance
        for _ in range(8):
            hole = np.isnan(picture[..., 0])
            total, near = np.zeros_like(picture), np.zeros((size, size, 1), np.float32)
            for axis, way in ((0, 1), (0, -1), (1, 1), (1, -1)):
                moved = np.roll(picture, way, axis)
                there = ~np.isnan(moved[..., :1])
                total += np.where(there, moved, 0)
                near += there
            picture = np.where(hole[..., None] & (near > 0), total / np.maximum(near, 1), picture)
        return np.where(np.isnan(picture), np.array(empty, np.float32), picture)

    bumps = sheet(relief[:, None], [0])[..., 0]
    places = np.full((size * size, 3), np.nan, np.float32)
    places[index] = position
    places = places.reshape(size, size, 3)
    texel = float(np.nanmedian(np.linalg.norm(places[:, 1:] - places[:, :-1], axis=2)))
    slope_x, slope_y = ((np.roll(bumps, -1, axis) - np.roll(bumps, 1, axis)) / (2 * texel) for axis in (1, 0))
    tangent = sheet(raw["tangent"].astype(np.float32), [0, 0, 1])
    tangent = np.dstack([tangent[..., 0] - np.clip(slope_x, -0.8, 0.8), tangent[..., 1] - np.clip(slope_y, -0.8, 0.8), np.maximum(tangent[..., 2], 0.05)])
    tangent /= np.linalg.norm(tangent, axis=2, keepdims=True)

    special = np.where(glow > 0, 0.5 + 0.5 * np.clip(glow, 0, 1), 0.5 * np.clip(thin, 0, 0.98))
    # Steps that nobody sees make the files half as large
    coarse = lambda values, levels: np.round(values * levels) / levels
    save = lambda kind, values: Image.fromarray(np.uint8(np.clip(values, 0, 1) * 255 + 0.5)).save(BAKED / f"T_{name}_{kind}.png", optimize=True)
    save("D", sheet(np.column_stack([color, special]), [0.1, 0.1, 0.1, 0]))
    save("N", coarse(tangent * 0.5, 84) + 0.5)
    save("M", coarse(sheet(np.column_stack([np.clip(0.18 + 0.95 * sky, 0, 1), np.clip(rough, 0.06, 1), np.clip(metal_, 0, 1)]), [1, 0.7, 0]), 36))
    return f"{name}: {size} px, {1 / texel:.1f} texels per cm, {sum((BAKED / f'T_{name}_{k}.png').stat().st_size for k in 'DNM') / 1048576:.1f} MB"


if __name__ == "__main__":
    wanted = sys.argv[1:] or list(characters.SCULPTED)
    with multiprocessing.Pool(min(4, len(wanted))) as pool:
        for line in pool.imap_unordered(paint, wanted):
            print(line)
