"""Makes the drawings of pixel.py smooth.

The older drawings of the interface are distance fields that pixel.Art turned into pixels of a few colours. Importing this module first puts
another Art in its place, with the same painters and DETAIL pixels for each unit: colours run into each other instead of stepping, edges are
soft, and the dark line around a shape has a width of its own instead of being one pixel. Import it before any module that draws.

Sprites are arrays of four channels, DETAIL pixels for each unit of the interface. pack() puts them on a sheet with room around them, filled
with their own edge, so that the smaller copies of the texture (mipmaps) do not mix neighbours.
"""

import numpy as np
from PIL import Image, ImageFilter

import pixel as px

DETAIL = 6
SAMPLES = 2
px.SS = DETAIL * SAMPLES
# Around every sprite on a sheet, in pixels
ROOM = 12
LINE = 0.7


def colours(ramp, value):
    """A place between the steps of a ramp, each of which stood for a part of the light."""
    steps = px.RAMPS[ramp].astype(float)
    at = np.clip(value * len(steps) - 0.5, 0, len(steps) - 1)
    low = np.minimum(at.astype(int), len(steps) - 2)
    part = (at - low)[..., None]
    return steps[low] * (1 - part) + steps[low + 1] * part


class FineArt(px.Art):
    def resolve(self, dither=0.0, outline=False, coverage=0.5):
        rgb = np.zeros((*self.mat.shape, 3))
        for m in np.unique(self.mat):
            if m >= 0:
                here = self.mat == m
                rgb[here] = colours(px.NAMES[m], np.clip(self.val[here], 0, 1))
        solid = (self.mat >= 0).astype(float)
        h, w = self.h * DETAIL, self.w * DETAIL
        down = lambda a: a.reshape(h, SAMPLES, w, SAMPLES, -1).mean(axis=(1, 3))
        cover = down(solid[..., None])
        out = np.uint8(np.concatenate([down(rgb * solid[..., None]) / np.maximum(cover, 1e-6), cover * 255], 2) + 0.5)
        return add_outline(out) if outline else out


def spread(alpha, reach):
    """Every shape as much larger as reach, in pixels, with a soft edge. A blur that is made steep again, which keeps corners round."""
    size = int(np.ceil(reach * 2.5)) + 1
    picture = Image.fromarray(np.uint8(np.pad(alpha, size) * 255 + 0.5))
    soft = np.asarray(picture.filter(ImageFilter.GaussianBlur(reach * 0.75)), float) / 255
    return np.clip((soft - 0.06) * 6, 0, 1)[size:-size, size:-size]


def add_outline(rgba, colour=px.OUTLINE, diagonal=False, alpha=255, width=LINE):
    """The dark line of pixel.add_outline, thinner than a unit and round at the corners."""
    a = rgba[..., 3].astype(float) / 255
    behind = spread(a, width * DETAIL) * alpha / 255 * (1 - a)
    total = a + behind
    rgb = (rgba[..., :3] * a[..., None] + np.array(colour) * behind[..., None]) / np.maximum(total, 1e-6)[..., None]
    return np.uint8(np.concatenate([rgb, total[..., None] * 255], 2) + 0.5)


px.Art = FineArt
px.add_outline = add_outline


# --- sheets ---------------------------------------------------------------------------------------------------------

def whole(rgba):
    """Padded below and on the right to whole units."""
    h, w = rgba.shape[:2]
    return np.pad(rgba, ((0, -h % DETAIL), (0, -w % DETAIL), (0, 0)))


def bleed(rgba, rounds=6):
    """Gives invisible pixels the colour of what is next to them. A smaller copy would mix in black otherwise."""
    rgb, a = rgba[..., :3].astype(float), (rgba[..., 3] > 0).astype(float)
    filled = rgb * a[..., None]
    for _ in range(rounds):
        if a.all():
            break
        wide, tall = np.pad(filled, ((1, 1), (1, 1), (0, 0))), np.pad(a, 1)
        near = sum(wide[1 + j:1 + j + a.shape[0], 1 + i:1 + i + a.shape[1]] for j, i in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        count = sum(tall[1 + j:1 + j + a.shape[0], 1 + i:1 + i + a.shape[1]] for j, i in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        new = (a == 0) & (count > 0)
        filled[new] = near[new] / count[new][:, None]
        a[new] = 1
    out = rgba.copy()
    out[..., :3] = np.uint8(filled + 0.5)
    return out


def pack(sprites, width, room=ROOM):
    """Shelves, tallest first. The sheet and the place of each sprite as x, y, width, height in pixels."""
    x = y = shelf = 0
    places = {}
    for name in sorted(sprites, key=lambda k: (-sprites[k].shape[0], -sprites[k].shape[1], k)):
        h, w = (n + 2 * room for n in sprites[name].shape[:2])
        if x + w > width:
            x, y, shelf = 0, y + shelf, 0
        places[name] = (x + room, y + room, w - 2 * room, h - 2 * room)
        # On multiples of 4, so that the first two smaller copies still have whole pixels of it
        x, shelf = x + w + -w % 4, max(shelf, h + -h % 4)
    sheet = px.blank(width, 16 * -(-(y + shelf) // 16))
    for name, (x, y, w, h) in places.items():
        sheet[y - room:y + h + room, x - room:x + w + room] = np.pad(bleed(sprites[name]), ((room, room), (room, room), (0, 0)), "edge")
    return sheet, places


def save(rgba, path):
    """Always four channels: the game does not read others."""
    Image.fromarray(rgba, "RGBA").save(path, optimize=True)


def resized(rgba, w, h):
    """Smooth, with colours counting by how solid they are."""
    a = rgba.astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    parts = [np.asarray(Image.fromarray(a[..., c], "F").resize((w, h), Image.Resampling.LANCZOS)) for c in range(4)]
    alpha = np.clip(parts[3], 0, 1)
    rgb = np.clip(np.dstack(parts[:3]) / np.maximum(alpha, 1e-4)[..., None], 0, 1)
    return np.uint8(np.dstack([rgb, alpha]) * 255 + 0.5)
