"""Turns the painted images in Tools/Textures/source into game textures in Tools/Textures/out.

    python Tools/Textures/process.py [name ...]

Tiling paintings become three maps: colour (_D), normal (_N) and occlusion, roughness, height (_M). Everything is
derived from the painting: its dark joints are deep and rough, its light faces stick out. Colours are reduced to a small
palette at the texel density of the pixel grid, so that the result is pixel art and not a shrunken photo.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
KEY = np.array([1.0, 0.0, 1.0])

# name: (texels per side, colours, bump strength, roughness of light faces, roughness of joints)
TILES = {
    "floor_flagstone": (512, 48, 2.6, 0.42, 0.95),
    "wall_brick": (384, 40, 3.0, 0.62, 0.95),
    "wall_trim": (256, 36, 2.6, 0.58, 0.95),
    "roof_tiles": (384, 40, 3.0, 0.5, 0.95),
    "wood_planks": (256, 32, 2.0, 0.6, 0.95),
    "cliff_rock": (512, 40, 3.4, 0.6, 0.95),
    "ground_grass": (384, 40, 2.0, 0.85, 1.0),
    "blood_water": (384, 28, 1.4, 0.08, 0.2),
    "bark_leaves": (256, 32, 2.4, 0.8, 1.0),
    "bark_dead": (256, 32, 3.2, 0.7, 1.0),
    "leaves_red": (256, 32, 2.6, 0.6, 1.0),
    "forest_floor": (512, 48, 2.6, 0.7, 1.0),
    "forest_road": (384, 40, 3.0, 0.38, 0.9),
    "tent_cloth": (256, 32, 1.6, 0.85, 1.0),
    "swamp_mud": (384, 40, 2.4, 0.3, 0.85),
    "wet_planks": (256, 32, 2.4, 0.42, 0.95),
    "thatch": (256, 32, 2.8, 0.8, 1.0),
    "egg_skin": (256, 32, 1.8, 0.16, 0.5),
    "rutted_mud": (384, 40, 2.6, 0.34, 0.9),
    "rusted_iron": (256, 32, 2.6, 0.36, 0.9),
    "scorched_wood": (256, 32, 3.0, 0.55, 1.0),
    "altar_marble": (512, 48, 1.3, 0.16, 0.5),
    "quiet_marble": (512, 24, 0.6, 0.62, 0.78),
    "quiet_slabs": (512, 24, 0.9, 0.7, 0.9),
    "bone_wall": (384, 32, 3.4, 0.5, 0.95),
    "soaked_carpet": (256, 40, 1.4, 0.7, 1.0),
    "gilded_relief": (256, 40, 3.2, 0.24, 0.8),
    "altar_blood": (256, 24, 1.2, 0.08, 0.25),
    "woven_blood": (256, 32, 2.0, 0.3, 0.8),
}
# name: (share of the colour that stays, colour of the rest). Brings a painting into the family of colours around it.
GRADE = {"ground_grass": (0.42, (0.92, 0.98, 1.08))}
# Drawn so that they repeat exactly. Cutting them would only make a seam.
SEAMLESS = {"bark_dead", "leaves_red", "forest_floor", "forest_road", "tent_cloth", "swamp_mud", "wet_planks", "thatch", "egg_skin", "rutted_mud", "rusted_iron", "scorched_wood",
            "altar_marble", "quiet_marble", "quiet_slabs", "bone_wall", "soaked_carpet", "gilded_relief", "altar_blood", "woven_blood"}
# name: (width in texels, colours)
CUTOUTS = {"decal_rune_circle": (1024, 24), "decal_ivy": (384, 32), "window_stained": (192, 40), "door_wood": (256, 40), "leaf_spray": (192, 24), "decal_blood": (192, 16),
           "reeds": (192, 24), "fish_net": (192, 16), "web": (192, 16), "banner_cloth": (256, 32)}
CUTOUTS["water_scum"] = (256, 24)
CUTOUTS |= {"glass_lancets": (512, 48), "glass_cast": (256, 32), "glass_rose": (512, 48), "red_moon": (512, 24)}
FLIPBOOKS = {"fx_flame": 1024, "fx_smoke": 1024}


def load(name):
    image = Image.open(ROOT / "source" / f"{name}.png").convert("RGB")
    side = min(image.size)
    left, top = (image.width - side) // 2, (image.height - side) // 2
    return image.crop((left, top, left + side, top + side))


def to_array(image):
    return np.asarray(image, dtype=np.float32) / 255.0


def to_image(values):
    return Image.fromarray(np.uint8(np.clip(values, 0, 1) * 255 + 0.5))


def luminance(rgb):
    return rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)


def blur(values, radius):
    """Gaussian blur that wraps around, done in the frequency domain."""
    fy = np.fft.fftfreq(values.shape[0])[:, None]
    fx = np.fft.fftfreq(values.shape[1])[None, :]
    kernel = np.exp(-2.0 * (np.pi * radius) ** 2 * (fx ** 2 + fy ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(values) * kernel)).astype(np.float32)


def seam_error(rgb):
    """How much worse the wrap-around edge is than a normal step between neighbouring rows and columns. 1 is seamless."""
    def ratio(a):
        edge = np.abs(a[0] - a[-1]).mean()
        inside = np.abs(np.diff(a, axis=0)).mean() + 1e-5
        return edge / inside
    return max(ratio(rgb), ratio(rgb.transpose(1, 0, 2)))


def crop_to_repeat(rgb, smallest=0.62):
    """Cuts the painting where it repeats best, so that courses and joints continue across the edge.

    Compares a strip at every possible start with a strip at every possible end. A soft blend over a few texels
    then hides what is left.
    """
    for axis in (0, 1):
        a = rgb if axis == 0 else rgb.transpose(1, 0, 2)
        size, strip = a.shape[0], max(4, a.shape[0] // 64)
        small = a[:, ::4].reshape(size, -1)
        starts = range(strip, int(size * 0.3), 2)
        ends = np.arange(int(size * smallest) + strip, size - strip, 2)
        best = (np.inf, 0, size)
        for start in starts:
            head = small[start - strip:start + strip:2]
            error = sum(np.abs(small[ends + k * 2 - strip] - head[k]).mean(axis=1) for k in range(len(head)))
            error = np.where(ends - start >= size * smallest, error, np.inf)
            i = int(error.argmin())
            if error[i] < best[0]:
                best = (error[i], start, int(ends[i]))
        _, start, end = best
        cut = a[start:end].copy()
        ramp = (np.arange(strip) + 0.5)[:, None, None] / strip
        # The rows just after the end are the painting's own continuation. They fade into the first rows.
        cut[:strip] = a[end:end + strip] * (1 - ramp) + cut[:strip] * ramp
        rgb = cut if axis == 0 else cut.transpose(1, 0, 2)
    return rgb


def flatten_light(rgb, amount=0.75):
    """Removes large soft gradients, because the game does the lighting."""
    light = luminance(rgb)
    wide = blur(light, rgb.shape[0] / 10)
    return rgb * ((light.mean() / np.maximum(wide, 0.02)) ** amount)[..., None]


def palette(image, colours):
    return image.quantize(colors=colours, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)


def tile(name):
    size, colours, bump, smooth, rough = TILES[name]
    rgb = to_array(load(name).resize((size * 2, size * 2), Image.LANCZOS))
    before = seam_error(rgb)
    if name not in SEAMLESS:
        rgb = to_array(to_image(crop_to_repeat(rgb)).resize((size * 2, size * 2), Image.LANCZOS))
    rgb = flatten_light(rgb)
    if name in GRADE:
        keep, tint = GRADE[name]
        rgb = np.float32(rgb * keep + luminance(rgb)[..., None] * np.array(tint) * (1 - keep))
    small = to_image(rgb).resize((size, size), Image.BOX)
    colour = palette(small, colours).convert("RGB")
    colour.save(ROOT / "out" / f"T_{name}_D.png")

    light = luminance(to_array(small))
    low, high = np.percentile(light, (3, 97))
    height = np.clip((light - low) / max(high - low, 1e-3), 0, 1)
    # Mostly the shape of whole stones, plus a little of the painted detail.
    height = 0.7 * blur(height, size / 170) + 0.3 * height
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * bump
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * bump
    normal = np.dstack([-dx, -dy, np.ones_like(dx)])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    to_image(normal * 0.5 + 0.5).save(ROOT / "out" / f"T_{name}_N.png")

    occlusion = np.clip(1.0 - 2.2 * np.maximum(blur(height, size / 40) - height, 0), 0.25, 1)
    to_image(np.dstack([occlusion, rough + (smooth - rough) * height, height])).save(ROOT / "out" / f"T_{name}_M.png")
    print(f"{name}: {size} px, seam {before:.1f} -> {seam_error(to_array(small)):.1f}")


def cutout(name):
    """Removes the magenta background, including the pink fringe on the edges."""
    width, colours = CUTOUTS[name]
    image = load(name).resize((width * 2, width * 2), Image.LANCZOS)
    rgb = to_array(image)
    # Magenta is red and blue without green. What is left after taking it away is the object.
    spill = np.clip(np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1], 0, 1)
    alpha = np.clip((1.0 - spill) * 1.6 - 0.45, 0, 1)
    clean = np.clip((rgb - spill[..., None] * KEY) / np.maximum(1.0 - spill, 0.15)[..., None], 0, 1)
    small = to_image(clean).resize((width, width), Image.BOX)
    colour = palette(small, colours).convert("RGB")
    mask = to_image(alpha).resize((width, width), Image.BOX)
    colour.putalpha(mask)
    colour.save(ROOT / "out" / f"T_{name}_D.png")
    print(f"{name}: {width} px, {np.asarray(mask).mean() / 2.55:.0f}% covered")


def flipbook(name):
    """Black background becomes transparency. Every frame is faded out towards its cell border, so that none is cut off."""
    size = FLIPBOOKS[name]
    rgb = to_array(load(name).resize((size, size), Image.LANCZOS))
    cell = size // 4
    ramp = np.clip(np.minimum(np.arange(cell), np.arange(cell)[::-1]) / (cell * 0.06), 0, 1)
    fade = np.tile(np.minimum.outer(ramp, ramp), (4, 4))
    alpha = np.clip(rgb.max(axis=2) * 1.3 - 0.06, 0, 1) * fade
    image = to_image(rgb)
    image.putalpha(to_image(alpha))
    image.save(ROOT / "out" / f"T_{name}_D.png")
    print(f"{name}: {size} px, 16 frames")


def weather(name):
    """Not a painting: three soft noises for the materials. Red says where water gathers, green breaks up its edges, blue shifts colours.

    All are spread evenly from 0 to 1, so that a threshold of 0.8 covers exactly a fifth of the ground.
    """
    from draw import cloud_noise

    def even(values):
        order = np.empty(values.size, np.float32)
        order[values.ravel().argsort()] = np.linspace(0, 1, values.size)
        return order.reshape(values.shape)

    n = 512
    to_image(np.dstack([even(cloud_noise(n, 71, 2.4, 6)), even(cloud_noise(n, 72, 1.9, 3)), even(cloud_noise(n, 73, 2.2, 2))])).save(ROOT / "out" / f"T_{name}_M.png")
    print(f"{name}: {n} px")


def main():
    (ROOT / "out").mkdir(exist_ok=True)
    jobs = {"weather": weather, **dict.fromkeys(TILES, tile), **dict.fromkeys(CUTOUTS, cutout), **dict.fromkeys(FLIPBOOKS, flipbook)}
    missing = []
    for name in sys.argv[1:] or jobs:
        if name == "weather" or (ROOT / "source" / f"{name}.png").is_file():
            jobs[name](name)
        else:
            missing.append(name)
    if missing:
        print("Not painted yet:", ", ".join(missing))


if __name__ == "__main__":
    main()
