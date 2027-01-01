"""A small renderer for the metal, glass and liquid of the HUD.

Shapes are laid over each other as a height field with a material. Lighting then works like in the game: a warm key light from
the upper left, a cool sky, a magenta light from the lower right as in the courtyard, shadows, dirt in the hollows and bright
worn edges. Everything is drawn once for each scale of the interface, so a pixel of the art is a pixel of the screen.

Lengths are art pixels (units), as in FRPGArtPainter. A Piece of 100 by 20 at scale 3 gives a picture of 300 by 60.
"""

import numpy as np

import pixel as px

SS = 3
KEY = np.array([-0.50, -0.68, 0.54])
KEY = KEY / np.linalg.norm(KEY)
RIM = np.array([0.74, 0.50, 0.45])
RIM = RIM / np.linalg.norm(RIM)

# Colour, how metallic, how smooth, how much the edges wear to bright metal, and how much dirt collects.
MATERIALS = {
    "iron": ((0.052, 0.050, 0.070), 0.95, 0.52, 0.62, 0.8),
    "black": ((0.022, 0.021, 0.032), 0.8, 0.45, 0.35, 0.5),
    "steel": ((0.170, 0.176, 0.215), 1.0, 0.66, 0.55, 0.7),
    "bronze": ((0.235, 0.105, 0.028), 0.95, 0.58, 0.55, 0.9),
    "gold": ((0.52, 0.255, 0.040), 1.0, 0.70, 0.45, 0.6),
    "leather": ((0.16, 0.070, 0.040), 0.0, 0.25, 0.25, 0.5),
    "bone": ((0.66, 0.56, 0.40), 0.0, 0.35, 0.2, 0.9),
    "wax": ((0.50, 0.50, 0.50), 0.0, 0.62, 0.0, 0.3),
    "cork": ((0.36, 0.20, 0.10), 0.0, 0.1, 0.1, 0.6),
    "pit": ((0.022, 0.016, 0.026), 0.0, 0.0, 0.0, 0.0),
}


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, r):
    """Three box blurs are nearly a round one. r in samples."""
    r = int(round(r))
    if r < 1:
        return a
    for _ in range(3):
        for axis in (0, 1):
            pad = [(0, 0)] * a.ndim
            pad[axis] = (r + 1, r)
            c = np.cumsum(np.pad(a, pad, "edge"), axis=axis, dtype=float)
            n = a.shape[axis]
            a = (np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis) - np.take(c, np.arange(0, n), axis)) / (2 * r + 1)
    return a


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c < 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-9), 1 / 2.4) - 0.055)


def to_linear(c):
    c = np.asarray(c, float)
    return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def hexes(text):
    """Colours as in the web, linear."""
    return np.array([to_linear([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]) for c in text.split()])


def ramp(stops, value):
    """Linear colours along a row of stops, value from 0 to 1."""
    at = np.linspace(0, 1, len(stops))
    return np.stack([np.interp(value, at, stops[:, k]) for k in range(3)], -1)


def finish(rgb, alpha, k, film=True):
    """From samples to pixels of the screen: fewer tones with an ordered grain, like the painted world. Film softens what is very bright."""
    h, w = alpha.shape[0] // SS, alpha.shape[1] // SS
    down = lambda a: a.reshape(h, SS, w, SS, -1).mean(axis=(1, 3))
    cover = down(alpha[..., None])[..., 0]
    colour = down(rgb * alpha[..., None]) / np.maximum(cover, 1e-5)[..., None]
    shown = to_srgb(1 - np.exp(-colour * 1.3)) if film else to_srgb(colour)
    light = shown.max(-1, keepdims=True)
    grid = px.BAYER[np.arange(h)[:, None] % 4, np.arange(w)[None, :] % 4][..., None]
    steps = 26
    wanted = np.clip(np.floor(light * steps + 0.5 + grid * 0.8) / steps, 0, 1)
    shown = np.clip(shown * np.where(light > 0.02, wanted / np.maximum(light, 0.02), 1), 0, 1)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = np.uint8(shown * 255 + 0.5)
    out[..., 3] = np.uint8(np.clip(cover, 0, 1) * 255 + 0.5)
    out[out[..., 3] < 6] = 0
    return out


class Piece:
    """Something forged, w by h units, for one scale of the interface."""

    def __init__(self, w, h, k, seed=1):
        self.w, self.h, self.k, self.seed = w, h, k, seed
        n = k * SS
        self.n = n
        self.X, self.Y = np.meshgrid((np.arange(w * n) + 0.5) / n, (np.arange(h * n) + 0.5) / n)
        shape = self.X.shape
        self.height = np.zeros(shape)
        self.alpha = np.zeros(shape)
        self.kind = np.full(shape, -1)
        self.names = list(MATERIALS)
        self.glow = np.zeros((*shape, 3))
        self.stain = np.zeros(shape)
        self.tint = np.ones((*shape, 3))

    def add(self, distance, material, base=0.0, bevel=1.5, round_=1.0, dent=0.0, tint=None):
        """A solid whose edge is where distance is 0. It rises by bevel from base, as a quarter circle, or as a slope for round_ 0."""
        inside = distance < 0
        t = np.clip(-distance / bevel, 0, 1)
        rise = bevel * (round_ * np.sqrt(1 - (1 - t) ** 2) + (1 - round_) * t)
        if dent:
            rise = rise + dent * (px.noise(self.X, self.Y, self.seed + 7, 4.0) - 0.5)
        self.height[inside] = (base + rise)[inside] if np.ndim(rise) else base + rise
        self.kind[inside] = self.names.index(material)
        self.alpha[inside] = 1
        self.tint[inside] = 1.0 if tint is None else to_linear(np.array(tint) / 255)
        return self

    def carve(self, distance, depth, bevel=0.5):
        """Cuts a groove into whatever is there."""
        t = np.clip(-distance / bevel, 0, 1)
        self.height -= depth * t * (self.alpha > 0)
        return self

    def raise_(self, distance, height, bevel=0.6):
        """The opposite: an ornament of the same material."""
        t = np.clip(-distance / bevel, 0, 1)
        self.height += height * np.sqrt(1 - (1 - t) ** 2) * (self.alpha > 0)
        return self

    def hole(self, distance):
        self.alpha[distance < 0] = 0
        return self

    def light(self, amount, colour):
        """Own light, in linear colour."""
        self.glow += amount[..., None] * np.asarray(colour)
        return self

    def blood(self, amount):
        self.stain = np.maximum(self.stain, amount)
        return self

    def render(self, outline=True):
        n, X, Y = self.n, self.X, self.Y
        floor = np.where(self.alpha > 0, self.height, -1.5)
        # Hammer marks and scratches are part of the surface.
        rough = px.noise(X, Y, self.seed, 2.2, 3) - 0.5
        fine = px.noise(X, Y, self.seed + 3, 0.7, 2) - 0.5
        scratch = np.clip(px.noise(X + Y * 0.6, (Y - X * 0.35) * 7, self.seed + 5, 5.0, 2) - 0.66, 0, 1) * 1.6
        table = [MATERIALS[m] for m in self.names]
        pick = lambda f: np.array([f(t) for t in table])[np.maximum(self.kind, 0)]
        metal, gloss, wear, dirt = pick(lambda t: t[1]), pick(lambda t: t[2]), pick(lambda t: t[3]), pick(lambda t: t[4])
        relief = floor + 0.15 * rough + 0.035 * fine - 0.13 * scratch * metal
        gy, gx = np.gradient(relief, 1 / n)
        normal = np.stack([-gx, -gy, np.ones_like(gx)], -1)
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True)

        near, wide = blur(floor, 0.9 * n / 2), blur(floor, 2.6 * n / 2)
        cavity = np.clip((near - floor) * 0.75 + (wide - floor) * 0.34, 0, 1)
        edge = np.clip((floor - near) * 1.9, 0, 1)
        # Shadows of the higher parts, towards the light.
        shade = np.zeros_like(floor)
        for step in (0.5, 1.0, 1.6, 2.4, 3.4):
            dx, dy = int(round(KEY[0] * step * n)), int(round(KEY[1] * step * n))
            other = np.roll(floor, (-dy, -dx), (0, 1))
            shade = np.maximum(shade, np.clip((other - floor - step * 0.62) * 1.6, 0, 1))
        lit = 1 - 0.78 * shade

        albedo = pick(lambda t: t[0]) * self.tint
        albedo = albedo * (0.82 + 0.75 * (rough + 0.5 * fine))[..., None]
        rust = smooth(0.54, 0.72, px.noise(X, Y, self.seed + 11, 5.5, 4)) * (metal > 0.9) * dirt
        albedo = albedo * (1 - 0.55 * rust[..., None]) + 0.55 * rust[..., None] * np.array([0.20, 0.066, 0.026])
        gloss = gloss * (1 - 0.6 * rust)
        worn = np.clip(edge * (0.45 + 1.1 * px.noise(X, Y, self.seed + 13, 2.0, 2)) * wear, 0, 1)
        bright = np.minimum(albedo * 3.6 + 0.02, 0.9)
        albedo = albedo * (1 - worn[..., None]) + bright * worn[..., None]
        grime = np.clip(cavity * 1.3 * dirt, 0, 0.85)
        albedo = albedo * (1 - grime[..., None]) + grime[..., None] * np.array([0.020, 0.010, 0.014])
        stain = np.clip(self.stain * (0.4 + 1.2 * px.noise(X, Y, self.seed + 17, 1.8, 3)), 0, 1)
        stain = smooth(0.28, 0.55, stain)
        albedo = albedo * (1 - stain[..., None]) + stain[..., None] * np.array([0.115, 0.002, 0.006])
        metal, gloss = metal * (1 - stain), gloss * (1 - stain) + 0.75 * stain

        open_ = 1 - 0.82 * cavity
        key = np.clip(normal @ KEY, 0, 1) * lit
        sky = (0.5 - 0.5 * normal[..., 1]) * open_
        rim = np.clip(normal @ RIM, 0, 1) ** 2 * open_
        warm, cool, magenta = np.array([1.0, 0.86, 0.68]), np.array([0.30, 0.36, 0.62]), np.array([0.62, 0.20, 0.62])
        diffuse = key[..., None] * warm * 1.9 + sky[..., None] * cool * 0.75 + rim[..., None] * magenta * 0.55 + 0.05
        # Metal mirrors a night sky, a bright horizon of torches and the dark ground.
        mirror = 2 * normal[..., 2:3] * normal - np.array([0, 0, 1.0])
        up = -mirror[..., 1]
        world = (smooth(-0.15, 0.25, up) * (1 - smooth(0.35, 0.95, up)) * 1.35 + 0.22 * smooth(0.3, 1, up) + 0.06)[..., None] * np.array([1.0, 0.84, 0.66])
        world = world + (smooth(0.3, 0.9, mirror[..., 0]) * 0.34)[..., None] * magenta
        half = KEY + np.array([0, 0, 1.0])
        half /= np.linalg.norm(half)
        power = 6 + 110 * gloss ** 2
        spark = np.clip(normal @ half, 0, 1) ** power * lit * gloss * 2.6
        mirrored = np.minimum(albedo * 2.1, 1.0)
        rgb = albedo * diffuse * (1 - 0.45 * metal)[..., None]
        rgb = rgb + world * mirrored * (metal * gloss * open_ * (0.35 + 0.65 * lit))[..., None] * 1.25
        rgb = rgb + spark[..., None] * (metal[..., None] * (mirrored * 0.7 + 0.3) + (1 - metal[..., None]) * 0.35) * warm
        rgb = rgb + self.glow
        out = finish(rgb, self.alpha, self.k)
        return ring(out, self.k) if outline else out


def ring(rgba, k, colour=(7, 4, 9), alpha=235):
    """The thin dark line that everything in the game has, one pixel of the screen at 1080p."""
    out = rgba
    for step in range(max(1, int(k / 2))):
        solid = np.pad(out[..., 3], 1)
        near = np.maximum.reduce([solid[:-2, 1:-1], solid[2:, 1:-1], solid[1:-1, :-2], solid[1:-1, 2:]]).astype(float) / 255 * alpha
        a = out[..., 3:].astype(float) / 255
        behind = (near / 255)[..., None] * (1 - a)
        total = a + behind
        rgb = (out[..., :3] * a + np.array(colour) * behind) / np.maximum(total, 1e-5)
        out = np.uint8(np.concatenate([rgb, total * 255], -1) + 0.5)
    return out


def still(rgb, alpha, k):
    """Light, liquid and glass: no relief, only colour and how much covers."""
    return finish(rgb, alpha, k, False)


def grid_of(w, h, k):
    n = k * SS
    return np.meshgrid((np.arange(w * n) + 0.5) / n, (np.arange(h * n) + 0.5) / n)


def churn(X, Y, seed, scale, t, octaves=3, keys=4):
    """Noise that changes with time and comes back after t has gone from 0 to 1."""
    at = (t % 1.0) * keys
    first = int(at) % keys
    u = at - int(at)
    u = u * u * (3 - 2 * u)
    a = px.noise(X, Y, seed + first * 31, scale, octaves)
    b = px.noise(X, Y, seed + ((first + 1) % keys) * 31, scale, octaves)
    # Mixing two noises flattens them, so the contrast is put back.
    return 0.5 + (a * (1 - u) + b * u - 0.5) / np.sqrt(u * u + (1 - u) * (1 - u))
