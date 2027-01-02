"""Cuts the pictures of the title screen for the game out of what Tools/Blender/ui_title.py took, and paints the sky behind them.

    python Tools/UI/make_title.py [--draft]

Writes Content/UI/title_sky.jpg, title_lady.png, title_castle.png and title_front.png. --draft takes the drafts and writes into Tools/UI/out.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import relief as rl  # noqa: E402

HERE = Path(__file__).resolve().parent
DRAFT = "--draft" in sys.argv
CONTENT = HERE / "out" if DRAFT else HERE.parents[1] / "Content" / "UI"
MOON = (640, 176, 148)   # where it stands in the field of 960 by 540, and how large
HAZE = np.array((0.30, 0.050, 0.045), np.float32)


def sky(w=1920, h=1080):
    """A night of torn clouds around a moon of blood."""
    k = w / 960
    x, y = np.meshgrid((np.arange(w, dtype=np.float32) + 0.5) / k, (np.arange(h, dtype=np.float32) + 0.5) / k)
    mx, my, mr = MOON
    far = np.hypot(x - mx, y - my)
    # Clouds drawn out sideways and bent around the moon
    bend = 26 * (rl.noise(x * 0.008, y * 0.014, 2, 4) - 0.5)
    cloud = rl.noise(x * 0.0075 + bend * 0.05, y * 0.022 + bend * 0.07, 7, 7, 0.55)
    thin = rl.noise(x * 0.016 + 9, y * 0.055 + bend * 0.1, 11, 6, 0.6)
    cover = rl.smooth(0.40, 0.72, cloud * 0.72 + thin * 0.28)
    glow = np.exp(-np.clip(far - mr, 0, None) / 120)
    wide = np.exp(-np.clip(far - mr, 0, None) / 420)
    picture = np.array((0.010, 0.012, 0.030)) * (1 - y / 700)[..., None]
    picture = picture + np.array((0.060, 0.006, 0.014)) * wide[..., None] + np.array((0.34, 0.036, 0.022)) * (glow ** 2)[..., None]
    picture = picture + np.array((0.085, 0.012, 0.016)) * (rl.smooth(250, 470, y) * 0.8)[..., None]
    # Stars where the sky is open
    stars = np.random.default_rng(3).random((h, w)) > 0.99965
    picture += (stars * rl.smooth(mr * 1.5, mr * 2.6, far) * (1 - cover))[..., None] * np.array((0.7, 0.62, 0.7))
    # The moon: seas, craters, a bright rim on the left
    u, v = (x - mx) / mr, (y - my) / mr
    seas = rl.smooth(0.42, 0.66, rl.noise(u * 1.7 + 5, v * 1.7, 21, 6, 0.55))
    fine = rl.noise(u * 9, v * 9, 22, 5)
    face = np.array((0.80, 0.17, 0.075)) * (1.06 - 0.50 * seas + 0.34 * (fine - 0.5))[..., None] * (1 - 0.34 * np.clip(u * 0.7 + v * 0.5, -0.4, 1))[..., None]
    rng = np.random.default_rng(8)
    for _ in range(26):
        a, d, n = rng.uniform(0, 6.28), rng.uniform(0, 0.9), rng.uniform(0.02, 0.11)
        q = np.hypot(u - np.cos(a) * d, v - np.sin(a) * d) / n
        face *= (1 + 0.28 * np.exp(-((q - 1) * 5) ** 2) - 0.16 * rl.smooth(1, 0.6, q))[..., None]
    face *= (0.72 + 0.28 * np.sqrt(np.clip(1 - u * u - v * v, 0, 1)))[..., None]
    disc = rl.smooth(mr + 0.6, mr - 0.6, far)[..., None]
    picture = picture * (1 - disc) + face * disc
    # Clouds are dark, and burn at their edges near the moon
    edge = np.clip(cover * (1 - cover) * 4, 0, 1)
    dark = np.array((0.022, 0.010, 0.020)) + np.array((0.14, 0.014, 0.016)) * (glow * 0.55)[..., None]
    veil = cover * (0.90 - 0.55 * disc[..., 0] * rl.smooth(mr, 0, far))
    picture = picture * (1 - veil[..., None]) + dark * veil[..., None] + np.array((0.95, 0.24, 0.11)) * (edge * glow ** 1.5 * 0.42)[..., None]
    picture *= (1 - 0.50 * rl.smooth(300, 760, np.hypot(x - mx, (y - my) * 1.3)))[..., None]
    picture += np.random.default_rng(1).normal(0, 0.004, picture.shape)
    return Image.fromarray(np.uint8(np.clip(picture, 0, 1) ** (1 / 2.1) * 255))


def layer(name, width, haze=0.0, sink=None, lift=1.0, sides=0.0):
    """haze: how far the red air lies over it. sink: the share of its height below which it fades into the mist."""
    source = HERE / "out" / f"title_{name}.webp" if DRAFT else HERE / "forged" / "title" / f"{name}.webp"
    picture = Image.open(source).convert("RGBA")
    if picture.width != width:
        picture = picture.resize((width, round(picture.height * width / picture.width)), Image.Resampling.LANCZOS)
    a = np.asarray(picture).astype(np.float32) / 255
    colour = (a[..., :3] ** 2.2) * lift
    down = np.linspace(0, 1, a.shape[0], dtype=np.float32)[:, None, None]
    thick = np.clip(haze * (0.55 + 0.9 * down), 0, 1)
    colour = colour * (1 - thick) + HAZE * 0.55 * thick
    alpha = a[..., 3]
    if sink:
        alpha = alpha * rl.smooth(1.0, sink, down[..., 0])
    if sides:
        # The cloak is lost in the night to both sides
        off = np.abs(np.linspace(-1, 1, a.shape[1], dtype=np.float32))[None, :] + 0.10 * (rl.noise(*np.meshgrid(np.arange(a.shape[1]) * 0.006, np.arange(a.shape[0]) * 0.006), 4, 4) - 0.5)
        colour = colour * (1 - 0.86 * rl.smooth(0.34, sides, off))[..., None]
        alpha = alpha * rl.smooth(0.99, sides - 0.10, off)
    return Image.fromarray(np.uint8(np.clip(np.dstack([np.clip(colour, 0, 1) ** (1 / 2.2), alpha]), 0, 1) * 255))


def main():
    sky().save(CONTENT / "title_sky.jpg", quality=92)
    layer("seraphine", 1920, 0.03, 0.84, 1.10, 0.86).save(CONTENT / "title_lady.png", optimize=True)
    layer("castle", 1920, 0.10, None, 1.2).save(CONTENT / "title_castle.png", optimize=True)
    layer("near", 2048, 0.0, None, 1.15).save(CONTENT / "title_front.png", optimize=True)
    for name in ("sky.jpg", "lady.png", "castle.png", "front.png"):
        print("title_" + name, (CONTENT / ("title_" + name)).stat().st_size // 1024, "KB")


main()
