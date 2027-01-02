"""What moves or glows on the altarpiece and is painted, not carved: flames, light, shade. Arrays of colour with four pixels for each unit."""

import numpy as np

from relief import noise, smooth

DETAIL = 4


def grid(w, h):
    k = DETAIL
    return np.meshgrid((np.arange(w * k, dtype=np.float32) + 0.5) / k, (np.arange(h * k, dtype=np.float32) + 0.5) / k)


def out(rgb, alpha):
    return np.uint8(np.clip(np.dstack([rgb, alpha]), 0, 1) * 255 + 0.5)


def flame(i, count):
    """12 by 22. Its foot is at (6, 20)."""
    x, y = grid(12, 22)
    t = i / count
    up = np.clip((20 - y) / 18, 0, 1)
    lean = (np.sin(2 * np.pi * (t + up * 0.7)) * 0.9 + np.sin(2 * np.pi * (2 * t + up * 1.3)) * 0.35) * up ** 1.5
    high = 1 + 0.07 * np.sin(2 * np.pi * (t + 0.2))
    u = up / high
    wide = 3.1 * np.sqrt(np.clip(u, 0, 1) * 4) * np.clip(1 - u, 0, 1) ** 1.05 * 1.05
    d = np.abs(x - 6 - lean) - wide
    body = smooth(0.7, -0.7, d) * (y < 20.4) * smooth(1.02, 0.9, u)
    heart = smooth(0.2, -1.8, d) * smooth(0.05, 0.25, u)
    rgb = np.stack([np.ones_like(x), 0.42 + 0.5 * heart, 0.08 + 0.55 * heart ** 2], -1)
    blue = smooth(0.16, 0.0, u)[..., None]
    rgb = rgb * (1 - 0.6 * blue) + np.array((0.25, 0.35, 0.9)) * 0.6 * blue
    return out(rgb, body * (0.72 + 0.28 * heart) * smooth(0, 0.08, u + 0.02))


def halo(size=64):
    x, y = grid(size, size)
    r = np.hypot(x - size / 2, y - size / 2) / (size / 2)
    return out(np.ones((*x.shape, 3)), np.clip(1 - r, 0, 1) ** 2.2)


def shade(size=64):
    """A soft dark square for what stands over something. Cut into nine with a border of 24."""
    x, y = grid(size, size)
    q = np.hypot(np.maximum(np.abs(x - size / 2) - (size / 2 - 22), 0), np.maximum(np.abs(y - size / 2) - (size / 2 - 22), 0))
    return out(np.zeros((*x.shape, 3)), 0.8 * smooth(22, 0, q) ** 1.5)


def smoke(size=96, seed=3):
    """Soot behind words: 192 by 24, its ends run out."""
    x, y = grid(192, 24)
    ragged = (noise(x * 0.05, y * 0.25, seed, 4) - 0.5)
    a = smooth(0, 46, x) * smooth(192, 146, x) * smooth(12, 4, np.abs(y - 12) + ragged * 9)
    return out(np.full((*x.shape, 3), 0.02), a * 0.78)


def sprites():
    made = {f"flame_{i}": flame(i, 8) for i in range(8)}
    made.update(halo=halo(), shade=shade(), soot=smoke(), white=np.full((16, 16, 4), 255, np.uint8))
    return made
