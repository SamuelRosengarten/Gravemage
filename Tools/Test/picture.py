"""Measures why a picture reads well or not, against the goal picture: value, colour, warm against cold, and how well the ground parts from what stands on it.

    python Tools/Test/picture.py <sheet.jpg> <name=picture> ...

Values are perceived brightness (L of Lab, 0 to 100). The interface of the game is left out at the top.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

GOAL = Path(__file__).resolve().parents[2] / "docs" / "art" / "target.jpg"


def blur(a, radius):
    """Three boxes, which is close to a bell."""
    r = max(1, round(radius * 0.9))
    for axis in (0, 1) * 3:
        padded = np.pad(a, [(r + 1, r) if k == axis else (0, 0) for k in (0, 1)], mode="edge").cumsum(axis, dtype=np.float64)
        n = a.shape[axis]
        a = ((np.take(padded, range(2 * r + 1, 2 * r + 1 + n), axis) - np.take(padded, range(0, n), axis)) / (2 * r + 1)).astype(np.float32)
    return a


def lab(image):
    a = np.asarray(image.convert("RGB")).astype(np.float32) / 255
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    x, y, z = (a @ np.array(m, np.float32) for m in ((0.4124, 0.3576, 0.1805), (0.2126, 0.7152, 0.0722), (0.0193, 0.1192, 0.9505)))
    f = lambda t: np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)
    fx, fy, fz = f(x / 0.9505), f(y), f(z / 1.089)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def measure(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    im = im.crop((0, int(h * 0.02), w, h)).resize((960, 540), Image.Resampling.LANCZOS)
    L, a, b = (v.astype(np.float32) for v in lab(im))
    mask = np.ones_like(L, bool)
    mask[:95, :210] = mask[:130, 790:] = False   # bars and small map
    l, chroma, hue = L[mask], np.hypot(a, b)[mask], np.degrees(np.arctan2(b, a))[mask] % 360
    big = blur(L, 28)
    fine = L - blur(L, 3)
    warm = blur(b, 28)
    lit, dark = big[mask] > np.percentile(big[mask], 80), big[mask] < np.percentile(big[mask], 30)
    strong = chroma > 12
    hist = np.histogram(hue[strong], 24, (0, 360), weights=chroma[strong])[0]
    hist = hist / hist.sum()
    row = {
        "middle value": np.median(l), "black, below 10 (%)": (l < 10).mean() * 100, "bright, above 60 (%)": (l > 60).mean() * 100,
        "range of values 5-95": np.percentile(l, 95) - np.percentile(l, 5),
        "big light against big shadow": np.percentile(big[mask], 95) / max(np.percentile(big[mask], 15), 1),
        "noise of small things": np.abs(fine[mask]).mean(), "form over noise": big[mask].std() / np.abs(fine[mask]).mean(),
        "colour strength": chroma.mean(), "warmth of the light": b[mask][lit].mean(), "warmth of the shadow": b[mask][dark].mean(),
        "redness everywhere": a[mask].mean(), "share of its first hue (%)": hist.max() * 100,
        "strong colour (%)": (chroma > 45).mean() * 100,
    }
    return im, L, big, warm, row


def main():
    sheet, *pairs = sys.argv[1:]
    items = [("goal", GOAL)] + [tuple(p.split("=", 1)) for p in pairs]
    rows, strip = {}, []
    for name, path in items:
        im, L, big, warm, row = measure(path)
        rows[name] = row
        # Three values only: what an eye sees before it reads
        three = np.digitize(blur(L, 5), (16, 38)) * 110
        strip.append([im, Image.fromarray(np.uint8(np.clip(L * 2.55, 0, 255))).convert("RGB"), Image.fromarray(np.uint8(np.clip(three, 0, 255))).convert("RGB"),
                      Image.fromarray(np.uint8(np.clip(np.dstack([128 + warm * 4, np.full_like(warm, 110), 128 - warm * 4]), 0, 255)))])
    width = max(len(k) for k in rows["goal"])
    print(" " * width, *(f"{n:>11}" for n in rows))
    for key in rows["goal"]:
        print(f"{key:{width}}", *(f"{r[key]:11.1f}" for r in rows.values()))
    cw, ch = 480, 270
    out = Image.new("RGB", (cw * 4, ch * len(strip)))
    for j, r in enumerate(strip):
        for i, im in enumerate(r):
            out.paste(im.resize((cw, ch)), (i * cw, j * ch))
    out.save(sheet, quality=92)


if __name__ == "__main__":
    main()
