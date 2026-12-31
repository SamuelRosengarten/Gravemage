"""Mock of the game view: puts the sheets together the way Source/RPG/FX does, on the painted floor, at the game's pixel grid.

    python Tools/FX/preview.py                     writes Tools/FX/out/preview.png
    python Tools/FX/preview.py <screenshot.png>    draws a fight over a screenshot of the courtyard, out/court_*.png

The screenshot has to be shot 1 of the lookdev test script: the player at (-60, 1350) and the courtyard's own camera.

One cell is 3 cm, the camera looks 42 degrees down, bright pixels bloom and the frame is cut to 20 brightness steps.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import fxlib as fx
from make_textures import OUT, SHEETS, paint

CELL = 2.96
S, C = np.sin(fx.PITCH), np.cos(fx.PITCH)
FLOOR = Path(__file__).resolve().parents[1] / "Textures" / "out" / "T_floor_flagstone_D.png"
CACHE = {}


class Scene:
    """World X is up the screen, Y right, Z up. The middle of the view is the origin."""

    def __init__(self, width=640, height=360, light=0.2):
        self.w, self.h = width, height
        self.sx, self.sy = np.meshgrid((np.arange(width) + 0.5 - width / 2) * CELL, (height / 2 - np.arange(height) - 0.5) * CELL)
        self.gx, self.gy = self.sy / S, self.sx
        tile = np.asarray(Image.open(FLOOR).convert("RGB"), np.float32) / 255
        n = tile.shape[0]
        u = np.int32(np.floor(self.gy / 620 * n)) % n
        v = np.int32(np.floor(-self.gx / 620 * n)) % n
        self.image = tile[v, u] ** 2.2 * light * np.array([0.62, 0.74, 1.0])

    def shine(self, at, colour, radius, power):
        d = np.sqrt((self.gx - at[0]) ** 2 + (self.gy - at[1]) ** 2 + at[2] ** 2)
        fall = np.clip(1 - (d / radius) ** 2, 0, 1) ** 2
        self.image = self.image * (1 + fall[..., None] * power * np.array(colour))

    def _blend(self, name, frame, u, v, first, second, glow, cover, opacity, tint, window=np.s_[:, :]):
        if name not in CACHE:
            CACHE[name] = np.asarray(Image.open(OUT / f"T_FX_{name}.png"))
        sheet = CACHE[name]
        _, size, columns, _ = SHEETS[name]
        inside = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
        px = np.int32(np.clip(u, 0, 0.999) * size) + frame % columns * size
        py = np.int32(np.clip(v, 0, 0.999) * size) + frame // columns * size
        colour, alpha = paint(sheet[py, px], first, second, glow)
        alpha = alpha * inside[..., None] * opacity
        self.image[window] = self.image[window] * (1 - alpha * cover) + colour * np.array(tint) * alpha

    def sprite(self, name, frame, at, size, first, second=None, glow=1.0, cover=1.0, opacity=1.0, roll=0.0, flip=False, tint=(1, 1, 1)):
        """Faces the camera. size is a number, or width and height. Roll turns clockwise on the screen."""
        wide, high = size if isinstance(size, tuple) else (size, size)
        cx, cy = at[1], at[0] * S + at[2] * C
        dx, dy = self.sx - cx, -(self.sy - cy)
        a = np.radians(roll)
        u = (dx * np.cos(a) + dy * np.sin(a)) / wide + 0.5
        v = (-dx * np.sin(a) + dy * np.cos(a)) / high + 0.5
        self._blend(name, frame, u, 1 - v if flip else v, first, second or first, glow, cover, opacity, tint)

    def between(self, name, frame, a, b, high, first, second=None, **more):
        """Stretched from one world point to another."""
        pa, pb = [np.array([p[1], -(p[0] * S + p[2] * C)]) for p in (a, b)]
        step = pb - pa
        middle = tuple((np.array(a) + np.array(b)) / 2)
        self.sprite(name, frame, middle, (float(np.hypot(*step)), high), first, second, roll=float(np.degrees(np.arctan2(step[1], step[0]))), **more)

    def ground(self, name, frame, at, size, first, second=None, glow=1.0, cover=0.6, opacity=1.0, yaw=0.0, tint=(1, 1, 1)):
        a = np.radians(yaw)
        dx, dy = self.gy - at[1], -(self.gx - at[0])
        u = (dx * np.cos(a) + dy * np.sin(a)) / size + 0.5
        v = (-dx * np.sin(a) + dy * np.cos(a)) / size + 0.5
        self._blend(name, frame, u, v, first, second or first, glow, cover, opacity, tint)

    def telegraph(self, at, extent, fill, first, lane=False, yaw=0.0, opacity=1.0):
        """Same steps as TELEGRAPH in create_fx.py. extent is the radius, or length and half width."""
        a = np.radians(yaw)
        dx, dy = self.gx - at[0], self.gy - at[1]
        px, py = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)
        table = fx.ramp_table()[list(fx.RAMPS).index(first)] ** 2.2
        size = 3.0
        px, py = (np.floor(px / size) + 0.5) * size, (np.floor(py / size) + 0.5) * size
        heat, alpha = np.zeros_like(px), np.zeros_like(px)
        noise = fx.bayer(4)[np.int32(py / size) % 4, np.int32(px / size) % 4]

        def ink(mask, value, strength):
            nonlocal heat, alpha
            heat = np.where(mask & (strength > alpha), value, heat)
            alpha = np.where(mask, np.maximum(alpha, strength), alpha)

        if lane:
            length, half = extent
            edge = np.minimum(np.minimum(px, length - px), half - np.abs(py))
            inside = edge > 0
            front = fill * length
            ink(inside, 0.3, 0.16)
            ink(inside & (px < front) & (noise < 0.42 + 0.3 * px / max(front, 1)), 0.42, 0.42)
            chevron = np.mod(px + np.abs(py) * 0.9 - fill * 160, 66)
            ink(inside & (chevron < 9) & (edge > 9), 0.58, 0.7)
            ink(inside & (np.abs(px - front) < 6), 0.8, 1.0)
            ink(inside & (edge < 5), 0.64, 1.0)
        else:
            d, angle = np.hypot(px, py), np.arctan2(py, px)
            edge = extent - d
            inside = edge > 0
            front = fill * extent
            ink(inside, 0.3, 0.14)
            ink(inside & (d < front) & (noise < 0.25 + 0.5 * (d / max(front, 1)) ** 2), 0.42, 0.42)
            ink(inside & (np.abs(d - front) < 4.5), 0.8, 1.0)
            band = min(26.0, extent * 0.2)
            count = max(8, round(extent * 6.283 / 46))
            sector = np.mod((angle / 6.2832 + fill * 0.1) * count, 1)
            wedge = (edge > band * 0.45) & (edge < band * 1.35) & (np.abs(sector - 0.5) * 2 * 23 < (band * 1.35 - edge) * 0.55)
            ink(wedge, 0.62, 0.9)
            ink(inside & (np.abs(edge - band * 1.6) < 2.5), 0.55, 0.7)
            ink(inside & (edge < 6), 0.66, 1.0)
        colour = table[np.int32(np.clip(heat, 0, 1) * 15 + 0.5)] * 1.15
        alpha = (alpha * opacity)[..., None]
        self.image = self.image * (1 - alpha * 0.75) + colour * alpha

    def shield(self, at, radius, first, second=None, power=1.0):
        """Same steps as SHIELD in create_fx.py."""
        cx, cy = at[1], at[0] * S + at[2] * C
        px, py = (self.sx - cx) / radius, (self.sy - cy) / radius
        d = np.hypot(px, py)
        rim = np.clip(d, 0, 1) ** 7
        noise = fx.Noise(5)
        veins = np.abs(noise.fbm(px * 2.5 + 8, py * 2.5 + 8, 1.0) - 0.5)
        lit = np.clip(0.5 + 0.5 * (px * 0.75 + py * 0.66), 0, 1)
        heat = 0.3 + 0.7 * rim * (0.45 + 0.55 * lit)
        alpha = 0.07 + 1.1 * rim * (0.3 + 0.7 * lit) + (veins < 0.014) * 0.35 * d
        spot = np.hypot(px + 0.38, py - 0.5) < 0.09
        heat, alpha = np.where(spot, 1, heat), np.where(spot, 0.7, alpha)
        table = fx.ramp_table()[list(fx.RAMPS).index(first)] ** 2.2
        colour = table[np.int32(np.clip(heat, 0, 1) * 15 + 0.5)] * 1.5 * power
        alpha = (np.floor(np.clip(alpha, 0, 1) * 8 + 0.5) / 8 * (d < 1))[..., None]
        self.image = self.image * (1 - alpha * 0.35) + colour * alpha

    def body(self, at, height=140.0, colour=(0.03, 0.05, 0.12)):
        """Stand-in for a character."""
        cx, cy = at[1], at[0] * S + height * 0.5 * C
        q = np.hypot((self.sx - cx) / (height * 0.3), (self.sy - cy) / (height * 0.44))
        self.image = np.where((q < 1)[..., None], np.array(colour) * (1.6 - q[..., None]), self.image)

    def result(self):
        light = self.image
        image = light / (1 + 0.18 * light)
        over = np.clip(light - 0.9, 0, 3)
        for radius, share in ((2, 0.2), (7, 0.2)):
            small = Image.fromarray(np.uint8(np.clip(over / 3, 0, 1) * 255)).filter(ImageFilter.GaussianBlur(radius))
            image = image + np.asarray(small, np.float32) / 255 * 3 * share
        image = np.clip(image, 0, 1) ** (1 / 2.2)
        peak = np.maximum(image.max(axis=2, keepdims=True), 1e-3)
        dither = np.tile(fx.BAYER, (self.h // 4 + 1, self.w // 4 + 1))[:self.h, :self.w, None] - 0.5
        return np.clip(image * np.maximum(np.floor(peak * 20 + 0.5 + dither * 0.8), 0.35) / 20 / peak, 0, 1)


def polyline(seed, a, b, step=95.0, jitter=34.0):
    g = np.random.default_rng(seed)
    a, b = np.array(a, float), np.array(b, float)
    count = max(2, int(round(np.linalg.norm(b - a) / step)))
    points = [a + (b - a) * k / count for k in range(count + 1)]
    for p in points[1:-1]:
        p += g.uniform(-jitter, jitter, 3)
    return points


def lightning(s, seed, a, b, first, second=None, high=110):
    g = np.random.default_rng(seed)
    points = polyline(seed, a, b)
    for p, q in zip(points, points[1:]):
        s.sprite("Glow", 0, tuple((p + q) / 2), 170, first, glow=0.5, cover=0, opacity=0.5)
    for p, q in zip(points, points[1:]):
        s.between("Bolt", int(g.integers(4, 16)), p, q, high, first, second, glow=1.5, cover=0.4)
    s.sprite("Glow", 1, tuple(points[-1]), 220, first, glow=1.6, cover=0)


def spells():
    s = Scene()
    # Caster with rune circle, shield, fire comet, lightning and ice, laid out like docs/concepts/quality_target.png
    s.shine((-60, -420, 60), (1.0, 0.7, 0.4), 420, 5)
    s.shine((60, 120, 90), (0.4, 0.7, 1.2), 500, 5)
    s.shine((-190, 60, 60), (0.4, 0.7, 1.2), 420, 5)
    s.shine((330, -60, 90), (1.2, 0.6, 0.2), 420, 6)
    s.ground("Runes", 0, (-60, -420, 0), 250, "Gold", "Fire", glow=0.9)
    s.body((-60, -420, 0))
    s.shield((-60, -420, 75), 105, "Lightning")
    s.sprite("Glow", 0, (330, -60, 90), 330, "Fire", glow=0.7, cover=0, opacity=0.6)
    s.sprite("Comet", 3, (330, -90, 90), 230, "Fire", glow=1.5, cover=0.8, roll=-12)
    s.sprite("Skull", 4, (300, 150, 90), 130, "Bone", "Blood", glow=0.9)
    lightning(s, 3, (-60, -320, 95), (130, 330, 90), "Lightning")
    for k, (px, py, size, row) in enumerate(((-230, 40, 330, 0), (-200, -110, 210, 1), (-290, 210, 190, 3), (-130, 170, 200, 2))):
        s.ground("Aftermath", 1, (px, py, 0), size * 0.95, "Frost", glow=0.8, opacity=0.8, yaw=k * 40)
        s.sprite("Ice", row * 4 + 3, (px, py, size * 0.12), size, "Ice", glow=0.95)
    for k in range(14):
        g = np.random.default_rng(k)
        s.sprite("Sparkle", int(g.integers(0, 12)), (-230 + g.uniform(-120, 160), 40 + g.uniform(-190, 210), g.uniform(20, 190)), 40, "Frost", glow=1.6, cover=0)
    s.sprite("Orb", 2, (330, 520, 90), 110, "Lightning", "Arcane", glow=1.2)
    s.sprite("Arcane", 5, (-330, -560, 90), 190, "Arcane", glow=1.5, cover=0.8)
    return s


def blasts():
    s = Scene()
    for k, (first, second) in enumerate((("Fire", "Fire"), ("Fire", "Frost"), ("Void", "Lightning"), ("Nature", "Nature"))):
        y = -660 + k * 440
        s.shine((180, y, 90), (1, 0.8, 0.6), 420, 3)
        s.ground("Ring", 5, (180, y, 0), 460, first, second, glow=1.2, cover=0.4)
        s.sprite("Explosion", 1 + k * 2, (180, y, 110), 430, first, second, glow=1.1)
        s.ground("Aftermath", 0, (-240, y, 0), 330, first, second)
        s.sprite("Smoke", 5, (-200, y + 60, 130), 230, "Smoke", glow=0.5, opacity=0.8)
        s.sprite("Explosion", 8 + k * 2, (-240, y, 130), 430, first, second, glow=1.0)
    return s


def enemies():
    s = Scene()
    s.telegraph((150, -640, 0), 185, 0.35, "Danger")
    s.telegraph((150, -200, 0), 185, 0.8, "Danger")
    s.telegraph((-250, -760, 0), (620, 38), 0.55, "Danger", True, 90)
    s.telegraph((150, 170, 0), 100, 0.6, "Danger")
    for k, (px, py) in enumerate(((190, 420), (150, 640), (-60, 520))):
        s.ground("Aftermath", 3, (px, py, 0), 230, "Bark", "Nature", cover=0.9)
        s.sprite("Roots", k * 4 + 3, (px, py, 50), 330, "Bark", "Nature", glow=1.0)
    s.sprite("Boulder", 3, (-60, 60, 330), 190, "Rock", "Fire", glow=1.2)
    s.telegraph((-120, 60, 0), 160, 0.7, "Danger")
    for k in range(3):
        at = (-260, 250 + k * 170, 60)
        s.sprite("Wisp", 3 + k, (at[0], at[1] - 95, at[2]), (190, 105), "Blood", glow=1.0)
        s.sprite("Skull", k * 3, at, 125, "Bone", "Blood", glow=0.95)
    s.sprite("Blob", 2, (-330, -40, 60), 90, "Nature", "Void", glow=1.1)
    s.sprite("Comet", 6, (-330, -330, 60), 170, "Fire", glow=1.4)
    s.sprite("Void", 3, (300, -30, 60), 300, "Void", "Arcane", glow=1.2)
    s.sprite("Slash", 2, (-40, -330, 80), 260, "Blood", "Void", glow=1.3, cover=0.6)
    return s


class Court(Scene):
    """The same calls on top of a real frame, with the courtyard's perspective camera."""

    def __init__(self, path, player=(-60.0, 1350.0, 70.0), pitch=33.0, fov=48.0, arm=2450.0, ahead=300.0):
        shot = Image.open(path).convert("RGB")
        self.w, self.h = 960, 540
        self.image = (np.asarray(shot.resize((self.w, self.h), Image.BOX), np.float32) / 255) ** 2.2
        a = np.radians(pitch)
        self.forward, self.up = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)])
        self.right = np.array([0, 1.0, 0])
        self.eye = np.array(player) + np.array([ahead, 0, 0]) - self.forward * arm
        self.focal = self.w / 2 / np.tan(np.radians(fov / 2))
        self.px, self.py = np.meshgrid(np.arange(self.w) + 0.5, np.arange(self.h) + 0.5)
        ray = self.forward + ((self.px - self.w / 2) / self.focal)[..., None] * self.right + ((self.h / 2 - self.py) / self.focal)[..., None] * self.up
        reach = -self.eye[2] / np.minimum(ray[..., 2], -1e-3)
        self.gx, self.gy = self.eye[0] + ray[..., 0] * reach, self.eye[1] + ray[..., 1] * reach
        self.ray, self.level = ray, (self.gx, self.gy)
        # Rough outlines of the characters in the screenshot: middle, half width and half height in its pixels
        self.people = np.zeros((self.h, self.w), bool)
        for x, y, w, h in ((385, 625, 62, 58), (415, 690, 62, 60), (295, 745, 62, 62), (588, 520, 36, 48), (522, 595, 44, 46), (962, 705, 52, 66), (1235, 625, 120, 125)):
            self.people |= np.hypot((self.px * 2 - x) / w, (self.py * 2 - y) / h) < 1

    def floor(self, x, y):
        """World position under a pixel of the full-size screenshot."""
        i, j = min(self.h - 1, int(y / 2)), min(self.w - 1, int(x / 2))
        return float(self.gx[i, j]), float(self.gy[i, j]), 0.0

    def project(self, p):
        d = np.array(p, float) - self.eye
        depth = d @ self.forward
        return self.w / 2 + self.focal * (d @ self.right) / depth, self.h / 2 - self.focal * (d @ self.up) / depth, self.focal / depth

    def sprite(self, name, frame, at, size, first, second=None, glow=1.0, cover=1.0, opacity=1.0, roll=0.0, flip=False, tint=(1, 1, 1), pivot=(0, 0)):
        wide, high = size if isinstance(size, tuple) else (size, size)
        cx, cy, scale = self.project(at)
        a = np.radians(roll)
        # Only the pixels that the picture can reach
        reach = (np.hypot(wide, high) * (0.5 + max(abs(pivot[0]), abs(pivot[1])))) * scale + 2
        x0, x1 = (int(np.clip(cx + way * reach, 0, self.w)) for way in (-1, 1))
        y0, y1 = (int(np.clip(cy + way * reach, 0, self.h)) for way in (-1, 1))
        if x0 >= x1 or y0 >= y1:
            return
        window = np.s_[y0:y1, x0:x1]
        dx, dy = (self.px[window] - cx) / scale, (self.py[window] - cy) / scale
        u = (dx * np.cos(a) + dy * np.sin(a)) / wide + 0.5 + pivot[0]
        v = (-dx * np.sin(a) + dy * np.cos(a)) / high + 0.5 + pivot[1]
        self._blend(name, frame, u, 1 - v if flip else v, first, second or first, glow, cover, opacity, tint, window)

    def between(self, name, frame, a, b, high, first, second=None, **more):
        pa, pb = np.array(self.project(a)), np.array(self.project(b))
        step, scale = pb[:2] - pa[:2], (pa[2] + pb[2]) / 2
        middle = tuple((np.array(a) + np.array(b)) / 2)
        self.sprite(name, frame, middle, (float(np.hypot(*step)) / scale, high), first, second, roll=float(np.degrees(np.arctan2(step[1], step[0]))), **more)

    def ground(self, name, frame, at, size, first, second=None, **more):
        # The floor, or a level above it
        reach = (at[2] - self.eye[2]) / np.minimum(self.ray[..., 2], -1e-3)
        self.gx, self.gy = self.eye[0] + self.ray[..., 0] * reach, self.eye[1] + self.ray[..., 1] * reach
        before = self.image.copy()
        Scene.ground(self, name, frame, at, size, first, second, **more)
        if at[2] < 30:
            # Characters stand in front of what lies on the floor
            self.image = np.where(self.people[..., None], before, self.image)
        self.gx, self.gy = self.level

    def shield(self, at, radius, first, second=None, power=1.0):
        cx, cy, scale = self.project(at)
        self.sx, self.sy, keep = (self.px - cx) / scale + at[1], -(self.py - cy) / scale + at[0] * S + at[2] * C, None
        Scene.shield(self, at, radius, first, second, power)

    def roll_to(self, a, b):
        pa, pb = self.project(a), self.project(b)
        return float(np.degrees(np.arctan2(pb[1] - pa[1], pb[0] - pa[0])))

    def result(self):
        light = self.image
        over = np.clip(light - 0.95, 0, 3)
        image = light
        for radius, share in ((2, 0.16), (8, 0.2)):
            small = Image.fromarray(np.uint8(np.clip(over / 3, 0, 1) * 255)).filter(ImageFilter.GaussianBlur(radius))
            image = image + np.asarray(small, np.float32) / 255 * 3 * share
        return np.clip(image, 0, 1) ** (1 / 2.2)

    def fly(self, name, frame, at, towards, size, *ramps, pivot=(0, 0), **more):
        """Something flying from `at` along the ground direction to `towards`."""
        self.sprite(name, frame, at, size, *ramps, roll=self.roll_to(at, towards), pivot=pivot, **more)


def court_enemies(path):
    """The three enemies of the courtyard."""
    s = Court(path)
    mage = (-60.0, 1350.0, 70.0)
    # Arrow lane and arrows of the archers
    archer = s.floor(615, 575)
    aim = np.degrees(np.arctan2(mage[1] - archer[1], mage[0] - archer[0]))
    s.telegraph(archer, (450, 16), 0.6, "Danger", True, aim)
    for k, (x, y) in enumerate(((800, 720), (815, 780), (850, 830))):
        g = s.floor(x, y)
        at = (g[0], g[1], 60)
        to = (at[0] + 40 * (1 - k), at[1] + 300, 60)
        s.shine(at, (1.3, 0.35, 0.3), 170, 1.2)
        s.sprite("Glow", 0, at, 130, "Blood", glow=0.7, cover=0, opacity=0.5)
        s.fly("Arrow", 3 + k * 4, at, to, 105, "Bone", "Blood", glow=1.05)
    # Knight's swing, cut and dust
    knight = s.floor(440, 800)
    front = (knight[0] + 10, knight[1] + 150, 0)
    s.telegraph(front, 115, 0.85, "Danger")
    s.ground("Slash", 2, (knight[0] + 6, knight[1] + 95, 0), 330, "Physical", "Blood", glow=1.5, cover=0.5, yaw=43)
    # Boss: eruption line of blood crystals, skulls and a shock front
    boss = s.floor(1230, 720)
    line = [(boss[0] - 20 * k, boss[1] + (k * 185 - 1250), 0) for k in range(5)]
    for k, at in enumerate(line[1:4]):
        s.shine((at[0], at[1], 40), (1.6, 0.25, 0.25), 260, 1.6)
        s.ground("Aftermath", 3, at, 300, "Blood", "Blood", glow=1.3, cover=0.85, yaw=70 * k)
    for k, frame in enumerate((3, 6, 9)):
        at = line[1 + k]
        s.sprite("Ice", frame, (at[0], at[1], 0), 300, "Blood", glow=0.95, pivot=(0, 0.31))
    s.telegraph(line[4], 100, 0.55, "Danger")
    for k, (x, y) in enumerate(((1010, 560), (1130, 880), (1420, 860))):
        g = s.floor(x, y + 40)
        at = (g[0], g[1], 65)
        left = k < 2
        to = (at[0] - (0 if k == 0 else 140), at[1] + (-300 if left else 200), 65)
        roll = s.roll_to(at, to)
        s.sprite("Glow", 0, at, 170, "Blood", glow=0.7, cover=0, opacity=0.5)
        s.sprite("Wisp", 2 + k, at, (205, 112), "Blood", glow=1.1, cover=0.7, roll=roll, pivot=(0.42, 0))
        s.sprite("Skull", 3 * k, at, 112, "Bone", "Blood", glow=1.0, roll=180 if left else 0, flip=left)
    return s


def court_spells(path):
    s = Court(path)
    mage = (-60.0, 1350.0, 70.0)
    boss = s.floor(1230, 720)
    s.shine((-60, 1350, 90), (0.6, 0.8, 1.5), 330, 1.2)
    s.ground("Runes", 0, (-60, 1350, 0), 265, "Gold", "Fire", glow=1.0, cover=0.4)
    lightning(s, 8, (-20, 1420, 105), (boss[0], boss[1] - 20, 150), "Lightning", high=120)
    a = s.floor(700, 700)
    s.shine((a[0], a[1], 90), (1.8, 0.8, 0.3), 480, 2.2)
    s.ground("Ring", 4, a, 520, "Fire", glow=1.1, cover=0.3)
    s.sprite("Explosion", 5, (a[0], a[1], 90), 480, "Fire", glow=1.0, cover=0.8)
    f = s.floor(1250, 420)
    s.shine((f[0], f[1], 90), (1.8, 0.8, 0.3), 380, 1.5)
    s.fly("Comet", 6, (f[0], f[1], 90), (f[0], f[1] + 300, 90), 285, "Fire", glow=1.4, cover=0.8, pivot=(0.3, 0))
    for k, (x, y, size) in enumerate(((330, 560, 330), (520, 520, 260), (250, 700, 250), (430, 640, 340))):
        g = s.floor(x, y)
        s.shine((g[0], g[1], 60), (0.4, 0.8, 1.6), 260, 0.8)
        s.ground("Aftermath", 1, g, size * 1.0, "Frost", glow=0.8, cover=0.4, opacity=0.8, yaw=k * 40)
        s.sprite("Ice", k * 4 + 3, g, size, "Ice", glow=0.95, pivot=(0, 0.31))
    v = s.floor(1500, 640)
    s.ground("Aftermath", 2, v, 800, "Void", "Arcane", glow=1.4, cover=0.6, opacity=0.8)
    s.ground("Runes", 2, v, 700, "Void", "Arcane", glow=0.8, cover=0.3, opacity=0.7)
    s.sprite("Glow", 0, (v[0], v[1], 95), 480, "Void", glow=0.8, cover=0, opacity=0.4)
    s.sprite("Void", 2, (v[0], v[1], 95), 370, "Void", "Arcane", glow=1.2, cover=0.95)
    d = s.floor(1100, 930)
    s.fly("Arcane", 3, (d[0], d[1], 80), (d[0], d[1] + 300, 80), 154, "Arcane", glow=1.5, cover=0.8, pivot=(0.2, 0))
    s.shield((-60, 1350, 70), 105, "Lightning")
    return s


def court_ambient(path):
    """Fog, embers over the fires and dust, with the numbers of ARPGFXField::SpawnAmbient."""
    s = Court(path)
    g = np.random.default_rng(4)
    for k in range(16):
        x, y = g.uniform(-600, 700), g.uniform(500, 2700)
        wide = g.uniform(620, 1050)
        s.sprite("Fog", int(g.integers(4)), (x, y, 60), (wide, wide * 0.42), "Smoke", glow=1.5, cover=0.7, opacity=0.5 * g.uniform(0.3, 1), flip=bool(g.integers(2)), tint=(0.6, 0.75, 1.25))
    fires = ((330, 740, "Void"), (-430, 900, "Void"), (-550, 1880, "Void"), (20, 420, "Fire"), (330, 1220, "Void"))
    for x, y, ramp in fires:
        for k in range(12):
            age = g.uniform(0, 1)
            s.sprite("Ember", (0 if k % 2 else 8) + int(age * 4), (x + g.uniform(-60, 60), y + g.uniform(-50, 50) + age * 50, 110 + age * 230), g.uniform(20, 38) * (1 - age * 0.4), ramp, glow=2.0, cover=0.2, opacity=1 - age * 0.4)
    for k in range(60):
        s.sprite("Ember", 2 if k % 2 else 10, (g.uniform(-500, 600), g.uniform(500, 2600), g.uniform(20, 260)), g.uniform(13, 21), "Gold", glow=1.2, cover=0.1, opacity=0.8 * g.uniform(0.2, 1))
    return s


def court_crowd(path):
    """Can the knights still be seen? RPGFX::FrostNova on the left group and three meteors on the right one, mid-effect."""
    s = Court(path)
    g = np.random.default_rng(2)
    cx, cy, _ = s.floor(560, 690)
    s.shine((cx, cy, 90), (0.4, 0.8, 1.6), 700, 1.0)
    s.ground("Frost", 6, (cx, cy, 0), 460 * 2.2, "Frost", glow=1.1, cover=0.4, opacity=0.8)
    s.ground("Aftermath", 1, (cx, cy, 0), 920, "Frost", glow=1.0, cover=0.7, opacity=0.45)
    spots = []
    for ring in range(3):
        for k in range(4 + ring * 3):
            a = np.radians(360 * (k + 0.5 * ring) / (4 + ring * 3) + g.uniform(-9, 9))
            r = 460 * (0.36 + 0.27 * ring)
            spots.append((cx + np.cos(a) * r, cy + np.sin(a) * r, g.uniform(115, 160) + 14 * ring))
    for x, y, size in sorted(spots, reverse=True):
        s.sprite("Ice", int(g.integers(4)) * 4 + 3, (x, y, 0), size, "Ice", cover=0.95, opacity=0.62, pivot=(0, 0.33))
    # Meteors land every 0.25 s: one has just flashed, the others are 0.38 and 0.5 s old
    for k, (x, y, frame) in enumerate(((1200, 640, 5), (1330, 760, 11), (1130, 760, 14))):
        at = s.floor(x, y)
        s.ground("Ring", (4, 11, 15)[k], at, 250 * 1.3 * 2.13, "Fire", glow=1.0, cover=0.3, opacity=(0.7, 0.3, 0.05)[k])
        s.sprite("Explosion", frame, (at[0], at[1], 40 + 40 + 10 * k), 250 * 2.02, "Fire", glow=1.05, cover=0.6, opacity=(0.39, 0.16, 0.05)[k])
    return s


def court_cut(path):
    """RPGFX::Cut, frame by frame, next to each other."""
    s = Court(path)
    for k in range(8):
        x, y, _ = s.floor(330 + 430 * (k % 4), 600 + 230 * (k // 4))
        radius = 115
        s.telegraph((x, y, 0), radius, 0.99, "Danger", opacity=0.6)
        s.ground("Slash", k, (x, y - radius * 0.55, 60), radius * 3.0, "Physical", "Blood", glow=1.5, cover=0.5, yaw=58 if k % 2 else 28)
    return s


def draw(job):
    name, *more = job
    return globals()[name](*more).result()


if __name__ == "__main__":
    shot = sys.argv[1] if len(sys.argv) > 1 else None
    names = [("court_enemies", shot), ("court_spells", shot), ("court_ambient", shot), ("court_crowd", shot), ("court_cut", shot)] if shot else [("spells",), ("blasts",), ("enemies",)]
    with ProcessPoolExecutor(max_workers=5) as workers:
        views = list(workers.map(draw, names))
    if shot:
        for (name, _), view in zip(names, views):
            image = Image.fromarray(np.uint8(view * 255))
            image.resize((image.width * 2, image.height * 2), Image.NEAREST).save(OUT / f"{name}.png")
    else:
        page = Image.fromarray(np.uint8(np.concatenate(views) * 255))
        page.resize((page.width * 3, page.height * 3), Image.NEAREST).save(OUT / "preview.png")
