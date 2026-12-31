"""Draws every effect texture of the game into Tools/FX/out. No source images, always the same result.

    python Tools/FX/make_textures.py [sheet ...]     draws all sheets, or only the named ones, and the contact sheet
    python Tools/FX/preview.py                       puts them together in a mock of the game view

Sheets hold no colour. Red is the position on a colour ramp, green says which of the sprite's two elements it belongs to,
blue is a copy of red for reading the files by eye, and alpha is coverage. T_FX_Ramps.png holds the ramps. The material
combines them, so every sheet works for every element and for two elements at once. create_fx.py imports the result.
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import fxlib as fx
from fxlib import Noise, blank, brighten, finish, grid, outline, puff, put, segment, smooth

OUT = Path(__file__).resolve().parent / "out"
TAU = 2 * np.pi


def rng(*seed):
    return np.random.default_rng(seed)


# Fire

def flame(i, n=64):
    """A tongue of fire standing on the bottom edge. Loops."""
    f, (x, y) = blank(n), grid(n)
    noise = Noise(11)
    t = i / 16
    up = (1 - y) / 2
    sway = (noise.fbm(x * 0 + 3, up * 2 - t * 16 / 4, 0.0) - 0.5) * 0.9 * up
    width = 0.52 * np.clip(1.06 - up, 0, 1) ** 0.62 * np.clip(up * 7 + 0.35, 0, 1)
    lick = noise.fbm(x * 2.6 + 7, up * 3.2 - t * 8, 2.0)
    d = np.abs(x + sway) / np.maximum(width, 0.01)
    heat = 1.12 - d * 0.78 - up * 0.62 + (lick - 0.5) * 1.25
    put(f, heat > 0.2, np.clip((heat - 0.1) * 1.05, 0.16, 1))
    f["mix"] = np.where(heat < 0.5, 1.0, 0.0)
    return finish(f)


def comet(i, n=128):
    """Fireball flying to the right with a torn, streaming tail. The head is white-hot. Loops."""
    f, (x, y) = blank(n), grid(n)
    noise = Noise(23)
    t = i / 16
    hx, r = 0.6, 0.27
    back = np.clip((hx - x) / 1.55, 0, 1)
    # Strands of fire: noise stretched along the flight that streams backwards.
    strands = noise.fbm(x * 1.7 + t * 16, y * 6.5 + noise(x * 2 + t * 16, 1.0) * 1.2, 1.0)
    fine = noise.fbm(x * 3.4 + t * 16, y * 13, 5.0, 2)
    bend = 0.16 * np.sin(back * 3.4 + 0.4) * back + (noise(x * 1.1 + t * 16, 9.0) - 0.5) * 0.34 * back
    half = r * (1 - back) ** 0.72 * (0.95 + 0.25 * np.sin(back * np.pi))
    d = np.abs(y - bend) / np.maximum(half, 0.012)
    tail = 1.18 - d * 0.62 - back * 1.05 + (strands - 0.5) * 1.55 + (fine - 0.5) * 0.35
    tail = np.where(x < hx, tail, -1)
    ball = np.hypot((x - hx) / 1.05, y)
    head = 1.38 - ball / r * 0.95 + (strands - 0.5) * 0.5
    heat = np.maximum(tail * 0.92, np.where(ball < r * 1.12, head, -1))
    put(f, heat > 0.2, np.clip(heat * 0.98, 0.2, 1))
    f["mix"] = np.where((heat < 0.46) | (back > 0.62), 1.0, 0.0)
    # Sparks torn off the tail
    for k in range(9):
        g = rng(5, k)
        phase = (g.random() + t) % 1
        px, py = hx - 0.25 - phase * 1.3, (g.random() - 0.5) * (0.5 + phase * 0.7)
        size = 0.034 * (1 - phase) + 0.008
        brighten(f, (np.abs(x - px) < size * 2.2) & (np.abs(y - py) < size), np.full_like(x, 0.85 - phase * 0.35), 1.0 if k % 2 else 0.0)
    return finish(f)


def explosion(i, n=128):
    """Star flash, rolling fireball, then smoke that tears open."""
    f, (x, y) = blank(n), grid(n)
    noise = Noise(31)
    a = (i + 0.5) / 16
    angle, d = np.arctan2(y, x), np.hypot(x, y)
    if i < 2:
        spikes = 0.3 + 0.16 * i + 0.36 * np.abs(np.cos(angle * 4 + 0.4)) ** 7 + 0.2 * np.abs(np.cos(angle * 7 + 1.9)) ** 9
        heat = 1.3 - d / spikes * 0.95
        put(f, (heat > 0.36) & (d < 0.97), np.clip(heat, 0, 1))
        f["mix"] = np.where(heat < 0.55, 1.0, 0.0)
        return finish(f)
    grow = 0.24 + 0.5 * (1 - (1 - a) ** 2.6)
    age = smooth(0.12, 1.0, a)
    # Billows: folded noise gives round lumps with sharp creases, and warping it makes them roll outwards
    u, v = np.cos(angle), np.sin(angle)
    push = 1.6 * (1 - (1 - a) ** 2)
    wx, wy = noise.fbm(x * 2 + 3, y * 2 + 3, a * 2) - 0.5, noise.fbm(x * 2 + 9, y * 2 + 9, a * 2) - 0.5

    def lumps(px, py):
        # Softened at the centre, where there is no outwards
        away = push * 0.5 / np.sqrt(d * d + 0.12)
        px, py = px * (1 - away * 0.62) + wx * 1.1 + 8, py * (1 - away * 0.62) + wy * 1.1 + 8
        return 1 - 0.62 * np.abs(noise(px * 2.6, py * 2.6, a) * 2 - 1) - 0.38 * np.abs(noise(px * 5.6, py * 5.6, a + 4) * 2 - 1)

    lump = lumps(x, y)
    relief = lumps(x - 0.035, y - 0.045) - lump
    tongues = 0.78 + 0.34 * noise(u * 3 + 8, v * 3 + 8, a) + 0.24 * noise(u * 7 + 8, v * 7 + 8, a * 2)
    far = d / (grow * tongues * 0.98)
    body = 1.0 - far + (lump - 0.6) * 0.42
    heat = 0.3 + 0.8 * np.minimum(body, 0.75) * (1 - 0.6 * age) + (lump - 0.66) * 0.95 - age * 0.3 - relief * 2.0 + (1 - age) * 0.1
    # Late, the middle burns out first and only the rolling rim is left
    hollow = smooth(0.42, 1.0, a) * 0.95
    torn = noise.fbm(x * 3.2 + wx * 2.5 + 4, y * 3.2 + wy * 2.5 + a * 1.2, 8.0)
    body = np.where(d > 0.95, -1, body)
    alive = (body > 0.0) & (torn + 0.45 * np.clip(far, 0, 1) > hollow)
    put(f, alive, np.clip(heat, 0.05, 1))
    f["mix"] = np.where(heat < 0.36 + 0.1 * (lump - 0.5), 1.0, 0.0)
    # Embers fly ahead of the cloud
    for k in range(18):
        s = rng(77, k)
        turn, speed = s.random() * TAU, 0.6 + 0.42 * s.random()
        far = speed * (1 - (1 - a) ** 2)
        px, py = np.cos(turn) * far, np.sin(turn) * far + 0.18 * a * a
        size = 0.026 * (1 - a) + 0.004
        brighten(f, (np.abs(x - px) < size) & (np.abs(y - py) < size), np.full_like(x, 1.0 - a * 0.5), 0.0)
    return finish(f)


def smoke(i, n=64):
    """One rolling cloud that thins out."""
    f, (x, y) = blank(n), grid(n)
    noise = Noise(41)
    a = (i + 0.5) / 16
    wobble = noise.fbm(x * 4, y * 4 + a * 2, 2.0)
    g = rng(12)
    for k in range(9):
        turn = k * 2.4 + a * 0.9
        reach = 0.08 + 0.36 * g.random() * (0.6 + 0.6 * a)
        size = (0.4 - 0.12 * g.random()) * (0.62 + 0.42 * a)
        cx, cy = np.cos(turn) * reach, np.sin(turn) * reach * 0.85
        puff(f, x, y, cx, cy, size * 1.06, 0.3 - 0.1 * a, 0.08, 1.0, 0.8, wobble)
        puff(f, x, y, cx, cy, size, 0.4 - 0.1 * a, 0.3, 0.0, 0.8, wobble)
    torn = noise.fbm(x * 3 + 4, y * 3 + a * 2, 6.0)
    f["alpha"] *= torn > smooth(0.3, 1.08, a) * 0.8
    return finish(f)


def ember(i, n=16):
    """Rows are four kinds of spark, columns four stages of burning out."""
    f, (x, y) = blank(n), grid(n)
    kind, stage = i // 4, i % 4
    size = (1 - stage * 0.22)
    if kind == 0:
        d = np.abs(x) + np.abs(y)
        heat = 1.15 - d / (0.75 * size)
    elif kind == 1:
        d = np.maximum(np.abs(x) * 0.55, np.abs(y) * 1.7)
        heat = 1.1 - d / (0.55 * size)
    elif kind == 2:
        heat = 1.1 - np.minimum(np.abs(x) + np.abs(y) * 6, np.abs(y) + np.abs(x) * 6) / (0.95 * size)
    else:
        # A flake of ash with one glowing edge
        d = np.abs(x * 0.8 + y * 0.5) + np.abs(y * 0.9 - x * 0.3)
        heat = np.where(d < 0.7 * size, 0.25 + 0.7 * (x + y < -0.1 + 0.3 * stage), -1)
    put(f, heat > 0.12, np.clip(heat - stage * 0.12, 0.15, 1))
    f["mix"] = np.where(heat < 0.45, 1.0, 0.0)
    return finish(f, dither=0.0)


# Lightning

def bolt_path(g, a, b, rough, depth=5):
    points = [np.array(a, float), np.array(b, float)]
    for level in range(depth):
        fresh = [points[0]]
        for p, q in zip(points, points[1:]):
            step = q - p
            side = np.array([-step[1], step[0]])
            fresh += [p + step * (0.5 + (g.random() - 0.5) * 0.3) + side * (g.random() - 0.5) * rough, q]
        points = fresh
    return points


def draw_bolt(f, x, y, points, core, halo, heat=1.0, taper=False, mix=0.0):
    near, along = np.full_like(x, 9.0), np.zeros_like(x)
    for k, (p, q) in enumerate(zip(points, points[1:])):
        d, t = segment(x, y, p, q)
        closer = d < near
        near = np.where(closer, d, near)
        along = np.where(closer, (k + t) / (len(points) - 1), along)
    scale = (1 - 0.75 * along) if taper else np.ones_like(x)
    brighten(f, near < (core + halo) * scale, np.full_like(x, 0.44 * heat), 1.0)
    brighten(f, near < (core + halo * 0.45) * scale, np.full_like(x, 0.66 * heat), mix)
    brighten(f, near < core * scale, np.full_like(x, heat), mix)


def bolt(i, n=64):
    """A length of lightning from the middle of the left edge to the middle of the right one. The second half has forks."""
    f, (x, y) = blank(n), grid(n)
    g = rng(101, i)
    main = bolt_path(g, (-1.02, 0), (1.02, 0), 0.62, 4)
    if i >= 6:
        for _ in range(1 + (i >= 11)):
            start = main[int(g.integers(3, len(main) - 4))]
            way = -1 if g.random() < 0.5 else 1
            end = start + np.array([0.45 + 0.4 * g.random(), way * (0.55 + 0.35 * g.random())])
            branch = bolt_path(g, start, end, 0.6, 3)
            draw_bolt(f, x, y, branch, 0.028, 0.06, 0.92, True)
            twig = branch[len(branch) // 2]
            draw_bolt(f, x, y, bolt_path(g, twig, twig + np.array([0.3, -way * 0.22]), 0.7, 2), 0.018, 0.045, 0.8, True)
    draw_bolt(f, x, y, main, 0.05, 0.085)
    for p in main[2:-2:5]:
        brighten(f, np.hypot(x - p[0], y - p[1]) < 0.085, np.full_like(x, 1.0), 0.0)
    return finish(f, dither=0.0)


def arcs(i, n=64):
    """Small discharges jumping around a centre, for things that are charged or being shocked."""
    f, (x, y) = blank(n), grid(n)
    g = rng(131, i)
    for k in range(4):
        a, b = g.random() * TAU, 0.7 + g.random() * 1.2
        r0, r1 = 0.3 + 0.35 * g.random(), 0.45 + 0.45 * g.random()
        points = bolt_path(g, (np.cos(a) * r0, np.sin(a) * r0), (np.cos(a + b) * r1, np.sin(a + b) * r1), 0.8, 3)
        draw_bolt(f, x, y, points, 0.03, 0.055, 1.0, k % 2 == 0)
    return finish(f, dither=0.0)


def beam(i, n=64):
    """A ray along X that continues from one edge to the other. Loops."""
    f, (x, y) = blank(n), grid(n)
    noise = Noise(61, 8)
    t = i / 16
    u = (x + 1) * 4
    wave = np.sin(x * np.pi * 2 - t * TAU * 2)
    edge = 0.5 + 0.09 * np.sin(x * np.pi * 3 + t * TAU) + (noise.fbm(u - t * 16, y * 2, 1.0) - 0.5) * 0.5
    d = np.abs(y) / np.maximum(edge, 0.05)
    flow = noise.fbm(u - t * 16, y * 7 + 3, 2.0)
    heat = 1.18 - d * 1.0 + (flow - 0.5) * 0.7 * np.clip(d, 0, 1)
    put(f, heat > 0.28, np.clip(heat, 0.2, 1))
    f["mix"] = np.where(d > 0.55, 1.0, 0.0)
    # Two threads wind around the ray
    for phase in (0, np.pi):
        ribbon = np.abs(y - 0.62 * np.sin(x * np.pi * 2 - t * TAU * 2 + phase) * (0.85 + 0.15 * wave)) < 0.055
        front = np.cos(x * np.pi * 2 - t * TAU * 2 + phase) > -0.35
        brighten(f, ribbon & front, np.full_like(x, 0.8), 1.0)
    return finish(f)


# Ice

GRAIN = Noise(71)


def cluster(seed, n, count, spread, tall, grow):
    f, (x, y) = blank(n), grid(n)
    depth = np.full((n, n), -99.0)
    g = rng(200, seed)
    origin = (0.0, 0.66)
    parts = []
    for k in range(count):
        turn = k * 2.39996 + g.random() * 0.8 + seed
        far = 0.0 if k == 0 else spread * (0.3 + 0.7 * g.random())
        out = np.array([np.cos(turn), np.sin(turn), 0.0])
        lean = 0.1 + far * (1.35 + 0.4 * g.random()) if k else 0.12 * (1 if seed % 2 else -1)
        axis = np.array([out[0] * lean * 0.6, out[1] * lean if k else lean, 1.0])
        height = tall * (1.0 if k == 0 else 0.34 + 0.42 * g.random())
        start = 0.0 if k == 0 else 0.12 * (k % 4)
        reach = float(np.clip((grow - start) / (1 - start), 0, 1))
        if reach > 0:
            parts.append((out * far, axis, height * reach, (0.2 if k == 0 else 0.105 + 0.06 * g.random()) * (0.5 + 0.5 * reach), k * 1.7 + seed))
    for base, axis, height, width, turn in parts:
        fx.crystal(f, depth, x, y, base, axis, height, width, 1.0, origin, turn, GRAIN, mix=1.0 if turn % 3 < 0.9 else 0.0)
    outline(f, 0.14)
    # Frost creeps over the ground around the foot
    gx, gy = x - origin[0], (y - origin[1]) / np.sin(fx.PITCH)
    angle, d = np.arctan2(gy, gx), np.hypot(gx, gy)
    fingers = 0.24 + 0.26 * GRAIN.fbm(np.cos(angle) * 4 + 8, np.sin(angle) * 4 + 8, seed, 2) + 0.1 * np.abs(np.sin(angle * 7 + seed)) ** 6
    rime = GRAIN.fbm(x * 9, y * 14, seed)
    foot = (d < fingers * grow * 1.25) & (f["alpha"] < 0.5) & (y < 0.98) & (rime > 0.3 + 0.32 * smooth(0.15, 0.45, d))
    put(f, foot, 0.52 + 0.7 * (rime - 0.4) + 0.2 * (d < 0.18))
    return f


def ice(i, n=128):
    """Rows are four different clusters, columns are four stages of growth."""
    f = cluster(i // 4, n, (6, 5, 7, 4)[i // 4], (0.42, 0.36, 0.46, 0.3)[i // 4], (1.6, 1.36, 1.45, 1.7)[i // 4], (0.24, 0.62, 0.92, 1.0)[i % 4])
    if i % 4 == 2:
        # The moment it bursts out: splinters in the air
        x, y = grid(n)
        for k in range(16):
            g = rng(260, i, k)
            a, r = -np.pi * g.random(), 0.35 + 0.5 * g.random()
            c = (np.cos(a) * r, 0.5 + np.sin(a) * r)
            d, _ = segment(x, y, c, (c[0] + np.cos(a) * 0.07, c[1] + np.sin(a) * 0.07))
            brighten(f, d < 0.018, np.full_like(x, 0.95))
    return finish(f, levels=9, dither=0.25)


def frost(i, n=128):
    """A burst of cold seen from above: spikes shoot outwards and break into glittering splinters."""
    f, (x, y) = blank(n), grid(n)
    a = (i + 0.5) / 16
    grow = 1 - (1 - a) ** 3
    noise = Noise(81)
    d, angle = np.hypot(x, y), np.arctan2(y, x)
    mist = noise.fbm(x * 3.2, y * 3.2 + a, 3.0)
    cloud = np.abs(d - 0.74 * grow) / (0.24 * (1 - a) + 0.03)
    body = 0.86 - cloud * 0.55 + (mist - 0.5) * 1.1 - a * 0.42
    put(f, body > 0.3, np.clip(body * 0.85, 0.2, 0.8), 1.0)
    for k in range(26):
        g = rng(300, k)
        turn = k * TAU / 26 + (g.random() - 0.5) * 0.2
        speed = 0.62 + 0.36 * g.random()
        tip = speed * grow
        length = (0.44 * (1 - a) + 0.03) * (0.5 + 0.7 * g.random())
        foot = max(0.02, tip - length)
        p, q = (np.cos(turn) * foot, np.sin(turn) * foot), (np.cos(turn) * tip, np.sin(turn) * tip)
        s, t = segment(x, y, p, q)
        wide = (0.05 * (1 - a) + 0.008) * np.sin(np.clip(t * 0.8 + 0.2, 0, 1) * np.pi) ** 0.8
        side = (x - p[0]) * -np.sin(turn) + (y - p[1]) * np.cos(turn)
        put(f, s < wide, np.where(side > 0, 0.98, 0.7) - a * 0.2, 0.0)
    return finish(f, dither=0.3)


def shard(i, n=32):
    """Splinters pointing right. Rows are four shapes, columns show light sliding over the facets."""
    f, (x, y) = blank(n), grid(n)
    kind, step = i // 4, i % 4
    tip, tail, wide, waist = ((0.94, -0.86, 0.3, 0.1), (0.9, -0.6, 0.4, -0.12), (0.95, -0.95, 0.2, 0.3), (0.8, -0.7, 0.46, 0.0))[kind]
    half = np.where(x > waist, (tip - x) / (tip - waist), (x - tail) / (waist - tail)) * wide
    inside = np.abs(y) < half
    upper = y < -half * (0.12 if kind % 2 else -0.12)
    heat = np.where(upper, 0.86, 0.5) + np.where(x > waist, 0.08, -0.08)
    glint = np.abs(x + y * 0.8 - (-0.9 + step * 0.6)) < 0.18
    put(f, inside, np.clip(heat + glint * 0.35, 0, 1))
    f["mix"] = np.where(~upper, 1.0, 0.0)
    outline(f, 0.12)
    return finish(f, dither=0.0)


def sparkle(i, n=32):
    """Glints. Rows are a cross, a diagonal star, a snowflake and a mote with a ring. Columns swell and fade."""
    f, (x, y) = blank(n), grid(n)
    kind, size = i // 4, (0.45, 0.95, 0.7, 0.35)[i % 4]
    d = np.hypot(x, y)
    cross = np.minimum(np.abs(x) + np.abs(y) * 7, np.abs(y) + np.abs(x) * 7)
    u, v = (x + y) * 0.7071, (x - y) * 0.7071
    diagonal = np.minimum(np.abs(u) + np.abs(v) * 7, np.abs(v) + np.abs(u) * 7)
    if kind == 0:
        heat = 1.25 - np.minimum(cross, diagonal * 1.9) / size
    elif kind == 1:
        heat = 1.25 - np.minimum(diagonal * 1.15, cross * 1.4) / size
    elif kind == 2:
        a = np.arctan2(y, x)
        arm = np.abs(np.sin(a * 3)) * d
        twig = np.abs(np.abs(np.sin(a * 3)) * d - np.abs(d - size * 0.55)) < 0.07
        heat = np.where((arm < 0.09) | (twig & (d > size * 0.4)), 1.1 - d / size * 0.5, 0) * (d < size)
    else:
        ring = np.abs(d - size * 0.72)
        heat = np.maximum(1.2 - d / (size * 0.36), np.where(ring < 0.09, 0.62, 0))
    put(f, heat > 0.25, np.clip(heat, 0.2, 1))
    f["mix"] = np.where(heat < 0.6, 1.0, 0.0)
    return finish(f, dither=0.0)


# Arcane and void

def arcane(i, n=128):
    """A dart of raw magic flying to the right: a cut gem, a spiral wake and motes. Loops."""
    f, (x, y) = blank(n), grid(n)
    t = i / 16
    noise = Noise(91)
    hx = 0.42
    back = np.clip((hx - x) / 1.4, 0, 1)
    flow = noise.fbm(x * 2 + t * 16, y * 8, 1.0)
    half = 0.2 * (1 - back) ** 1.1
    wake = 0.95 - np.abs(y) / np.maximum(half, 0.01) * 0.6 - back * 0.72 + (flow - 0.5) * 1.1
    put(f, (wake > 0.24) & (x < hx), np.clip(wake * 0.8, 0.2, 0.9), 0.0)
    for phase, mix in ((0, 1.0), (np.pi, 0.0)):
        wind = back * 9 + t * TAU + phase
        line = np.abs(y - np.sin(wind) * 0.3 * np.sin(np.clip(back * 1.3, 0, 1) * np.pi) ** 0.7)
        brighten(f, (line < 0.036 * (1.25 - back)) & (x < hx) & (back < 0.94), np.where(np.cos(wind) > 0, 0.92, 0.5) - back * 0.2, mix)
    half = np.where(x > hx, (0.95 - x) / (0.95 - hx), (x - 0.02) / (hx - 0.02)) * 0.23
    gem = np.abs(y) < half
    put(f, np.abs(y) < half + 0.05, np.full_like(x, 0.42), 1.0)
    put(f, gem, np.where(y < 0, 0.98, 0.72) + np.where(x > hx, 0.05, -0.14))
    brighten(f, (np.abs(y) < 0.03) & (x > 0.06) & (x < 0.93), np.ones_like(x))
    for k in range(8):
        g = rng(410, k)
        phase = (g.random() + t) % 1
        px, py = 0.2 - phase * 1.1, (g.random() - 0.5) * 0.9 * (0.5 + phase)
        size = 0.05 * (1 - phase) + 0.012
        brighten(f, np.abs(x - px) + np.abs(y - py) < size, np.full_like(x, 0.95 - phase * 0.3), float(k % 2))
    return finish(f)


def orb(i, n=64):
    """A ball of swirling power. Loops."""
    f, (x, y) = blank(n), grid(n)
    t = i / 16
    noise = Noise(95)
    d = np.hypot(x, y)
    z = np.sqrt(np.clip(1 - (d / 0.62) ** 2, 0, 1))
    swirl = np.arctan2(y, x) + d * 3.2
    band = 0.5 + 0.5 * np.sin(swirl * 2 - t * TAU * 2 + noise.fbm(x * 3, y * 3, 1.0) * 3)
    heat = 0.3 + 0.32 * band + 0.42 * z ** 3
    put(f, d < 0.62, heat)
    f["mix"] = np.where(band < 0.4, 1.0, 0.0)
    brighten(f, np.hypot(x + 0.2, y + 0.24) < 0.13, np.ones_like(x), 0.0)
    rim = noise.fbm(np.cos(swirl) * 2 + 5, np.sin(swirl) * 2 + 5 + t * 16, 3.0)
    wisps = (d >= 0.62) & (d < 0.6 + (rim - 0.36) * 1.1)
    put(f, wisps, 0.52 - (d - 0.62) * 0.8, 1.0)
    return finish(f)


def void(i, n=128):
    """A hole in the world: black heart, burning edge, arms of light falling in. Loops."""
    f, (x, y) = blank(n), grid(n)
    t = i / 16
    noise = Noise(97)
    d, angle = np.hypot(x, y), np.arctan2(y, x)
    turn = angle + 2.6 * np.log(np.maximum(d, 0.05)) + t * TAU / 3
    torn = noise.fbm(np.cos(turn) * 2.2 + 8, np.sin(turn) * 2.2 + 8, d * 3 + t * 16)
    arms = np.abs(np.sin(turn * 1.5)) ** 1.6
    heat = 0.18 + arms * 0.72 * np.clip(1.25 - d, 0, 1) + (torn - 0.5) * 0.8
    outer = 0.62 + 0.36 * arms
    put(f, (d < outer) & (heat > 0.24 + 0.55 * np.clip(d - 0.5, 0, 1)), np.clip(heat, 0.12, 0.88))
    f["mix"] = np.where(arms < 0.35, 1.0, 0.0)
    edge = 0.36 + (noise.fbm(np.cos(angle) * 1.6 + 4, np.sin(angle) * 1.6 + 4 + t * 16, 1.0) - 0.5) * 0.1
    put(f, np.abs(d - edge) < 0.075, 0.8 + 0.2 * np.sin(angle * 3 - t * TAU * 2), 0.0)
    put(f, np.abs(d - edge) < 0.03, np.ones_like(x), 0.0)
    put(f, d < edge - 0.03, np.zeros_like(x), 0.0)
    brighten(f, (d < edge - 0.05) & (np.abs(np.sin(turn * 1.5 + 0.6)) > 0.965) & (d > 0.08), np.full_like(x, 0.3), 1.0)
    return finish(f)


def wisp(i, n=64):
    """A torn strand of smoke streaming to the left from the right edge. The tail of skulls. Loops."""
    f, (x, y) = blank(n), grid(n)
    t = i / 16
    noise = Noise(43)
    back = (1 - x) / 2
    bend = (noise(x * 1.5 + t * 16, 2.0) - 0.5) * 1.15 * back
    body = noise.fbm(x * 1.6 + t * 16, y * 3.6, 3.0)
    half = 0.56 * (1 - back) ** 0.8 + 0.05
    heat = 1.05 - np.abs(y - bend) / half * 0.72 - back * 0.66 + (body - 0.5) * 1.7
    put(f, heat > 0.26, np.clip(heat * 0.62, 0.1, 0.72))
    f["mix"] = np.where(heat < 0.5, 1.0, 0.0)
    return finish(f)


# Blows

def slash(i, n=128):
    """A crescent swept clockwise in two frames that hangs in the air and then shreds. The second half is a mirrored, thinner one."""
    f, (x, y) = blank(n), grid(n)
    thin, step = i >= 8, i % 8
    a = (step + 0.6) / 8
    if thin:
        x = -x
    noise = Noise(51)
    d, angle = np.hypot(x * 0.96, y * 1.08), np.arctan2(y, x)
    front = -2.6 + 3.8 * (1 - (1 - a) ** 4.5)
    behind = (front - angle) % TAU
    length = 2.9 * smooth(0.0, 0.3, a + 0.12)
    along = np.clip(behind / length, 0, 1)
    thick = (0.26 if thin else 0.42) * np.sin(np.clip(1 - along, 0, 1) * np.pi * 0.62) ** 1.1 * (1 - 0.35 * a)
    inner = 0.9 - thick
    streaks = noise.fbm(angle * 1.2 + 9, d * 16, 1.0)
    inside = (d < 0.9) & (d > inner) & (behind < length) & (streaks > smooth(0.62, 1.3, a + along * 0.3) * 0.95)
    heat = 1.16 - along * 0.42 - (0.9 - d) / np.maximum(thick, 0.02) * 0.6 - a * 0.3 + (streaks - 0.5) * 0.35
    put(f, inside, np.clip(heat, 0.2, 1))
    f["mix"] = np.where(heat < 0.55, 1.0, 0.0)
    return finish(f)


def ring(i, n=128):
    """A shock front seen from above: a hard bright line with flames torn off behind it."""
    f, (x, y) = blank(n), grid(n)
    a = (i + 0.5) / 16
    grow = 0.14 + 0.8 * (1 - (1 - a) ** 2.4)
    noise = Noise(53)
    d, angle = np.hypot(x, y), np.arctan2(y, x)
    licks = noise.fbm(np.cos(angle) * 5 + 8, np.sin(angle) * 5 + 8, a * 4)
    deep = (0.1 + 0.75 * licks * licks) * (1 - a * 0.8) + 0.02
    inside = grow - d
    heat = 1.05 - np.clip(inside / deep, 0, 1.5) * 0.75 - a * 0.35
    body = (inside > 0) & (inside < deep) & (licks > a * 0.62)
    put(f, body, np.clip(heat, 0.18, 1))
    f["mix"] = np.where(inside > deep * 0.45, 1.0, 0.0)
    line = np.abs(d - grow) < 0.024 + 0.026 * (1 - a)
    brighten(f, line & (licks > a * 0.55), np.full_like(x, 1.0 - a * 0.35), 0.0)
    return finish(f)


def impact(i, n=64):
    """Hit stars. Two rows of a round burst, two rows of a sharp one. Eight frames each."""
    f, (x, y) = blank(n), grid(n)
    sharp, a = i >= 8, (i % 8 + 0.5) / 8
    d, angle = np.hypot(x, y), np.arctan2(y, x)
    grow = 1 - (1 - a) ** 3
    count = 7 if sharp else 11
    if a < 0.32:
        spikes = (0.34 + 0.6 * np.abs(np.cos(angle * 2 + 0.5)) ** 14 + 0.32 * np.abs(np.cos(angle * 3 + 2)) ** 10) * (0.7 + a)
        heat = 1.45 - d / spikes
        put(f, heat > 0.42, np.clip(heat, 0, 1))
    for k in range(count):
        g = rng(500, int(sharp), k)
        turn = k * TAU / count + (g.random() - 0.5) * 0.5
        far = (0.62 + 0.34 * g.random()) * grow
        length = (0.5 if sharp else 0.3) * (1 - a) + 0.02
        p = (np.cos(turn) * max(far - length, 0.04), np.sin(turn) * max(far - length, 0.04))
        q = (np.cos(turn) * far, np.sin(turn) * far)
        s, t = segment(x, y, p, q)
        wide = (0.1 if not sharp else 0.07) * (1 - a) * (t if sharp else 1 - np.abs(t - 0.6)) + 0.012
        brighten(f, s < wide + 0.035, np.full_like(x, 0.5 - a * 0.2), 1.0)
        brighten(f, s < wide, np.full_like(x, 1.0 - a * 0.35), 0.0)
    return finish(f, dither=0.2)


def glow(i, n=64):
    """Round light in dithered steps. Frame 0 is a disc, 1 a star flare, 2 a flat halo, 3 a beam cap."""
    f, (x, y) = blank(n), grid(n)
    d = np.hypot(x, y)
    if i == 0:
        a = np.clip(1 - d, 0, 1) ** 1.9
    elif i == 1:
        a = np.clip(1 - d * 1.3, 0, 1) ** 2 + 0.7 * np.clip(1 - np.abs(x) - np.abs(y) * 10, 0, 1) + 0.4 * np.clip(0.7 - np.abs(y) - np.abs(x) * 10, 0, 1)
    elif i == 2:
        a = np.clip(1 - np.abs(d - 0.68) / 0.3, 0, 1) ** 1.7
    else:
        a = np.clip(1 - np.hypot(x, y * 1.7), 0, 1) ** 1.4
    f["alpha"] = np.clip(a, 0, 1)
    f["heat"] = 0.35 + 0.5 * np.clip(a, 0, 1)
    f["mix"] = np.where(a < 0.25, 1.0, 0.0)
    return finish(f, soft=True)


# Solid things

def skull(i, n=64):
    """A shrieking skull looking right, wrapped in its own fire. First element: bone. Second: the fire. Loops."""
    f, (x, y) = blank(n), grid(n)
    t = i / 16
    noise = Noise(57)
    jaw = 0.07 + 0.07 * (0.5 - 0.5 * np.cos(t * TAU * 2))
    cx, cy = 0.1, -0.12
    d = np.hypot((x - cx) / 0.5, (y - cy) / 0.46)
    fire = noise.fbm(x * 2.2 + t * 16, y * 4, 1.0)
    aura = np.hypot((x - cx + 0.26) / 0.86, (y - cy - 0.06) / 0.76)
    flame_heat = 1.28 - aura + (fire - 0.5) * 1.2 - np.clip(-x, 0, 1) * 0.35
    put(f, flame_heat > 0.32, np.clip(flame_heat * 0.72, 0.14, 0.8), 1.0)
    # Cranium, cheek and upper jaw as one shape, lit from the upper left like everything else but strong on the face
    z = np.sqrt(np.clip(1 - d * d, 0, 1))
    shade = 0.4 + 0.42 * ((x - cx) * 0.25 - (y - cy) * 0.95 + z * 0.42) + 0.12 * z
    muzzle = (np.abs(x - 0.36) < 0.24) & (y > 0.1) & (y < 0.44)
    bone = (d < 1) | muzzle
    outline_mask = (np.hypot((x - cx) / 0.55, (y - cy) / 0.51) < 1) | ((np.abs(x - 0.36) < 0.29) & (y > 0.1) & (y < 0.49))
    put(f, outline_mask, np.full_like(x, 0.05), 0.0)
    put(f, bone, np.clip(shade + np.where(muzzle & (d >= 1), 0.02, 0), 0.25, 0.97), 0.0)
    # Lower jaw drops open
    jy = 0.5 + jaw
    lower = (np.abs(x - 0.32 + (y - jy) * 0.25) < 0.24 - np.clip(y - jy, 0, 1) * 0.5) & (y > jy) & (y < jy + 0.2)
    put(f, (np.abs(x - 0.31) < 0.28) & (y > jy - 0.04) & (y < jy + 0.24) & (y - jy < 0.32 - np.abs(x - 0.3) * 0.5), np.full_like(x, 0.05), 0.0)
    put(f, lower, np.clip(0.66 - (y - jy) * 1.2, 0.2, 1), 0.0)
    # Mouth between them, burning
    mouth = (np.abs(x - 0.36) < 0.2) & (y >= 0.43) & (y <= jy)
    put(f, mouth, np.full_like(x, 0.52), 1.0)
    # Teeth
    for k in range(4):
        tx = 0.2 + k * 0.105
        put(f, (np.abs(x - tx) < 0.036) & (y > 0.38) & (y < 0.48), np.full_like(x, 0.95), 0.0)
        put(f, (np.abs(x - tx + 0.02) < 0.036) & (y > jy - 0.05) & (y < jy + 0.05), np.full_like(x, 0.85), 0.0)
    # Sockets with embers inside, nose, crack and cheekbone
    for ex, ey, rx, ry in ((0.45, 0.0, 0.15, 0.2), (0.06, 0.03, 0.2, 0.22)):
        brow = y - ey > -ry * 0.62 + (ex - 0.29 - (x - 0.29)) * (0.45 if ex > 0.2 else -0.45)
        put(f, (np.hypot((x - ex) / rx, (y - ey) / ry) < 1) & brow, np.full_like(x, 0.02), 1.0)
        put(f, np.hypot(x - ex - 0.03, y - ey - 0.05) < 0.05, np.full_like(x, 0.6), 1.0)
    put(f, (np.abs(x - 0.3) < (y - 0.12) * 0.6) & (y > 0.12) & (y < 0.28), np.full_like(x, 0.03), 0.0)
    for a, b in (((-0.12, -0.52), (-0.05, -0.36)), ((-0.05, -0.36), (-0.14, -0.26)), ((-0.05, -0.36), (0.03, -0.3))):
        s, _ = segment(x, y, a, b)
        put(f, s < 0.018, np.full_like(x, 0.2), 0.0)
    s, _ = segment(x, y, (-0.28, 0.12), (0.12, 0.24))
    put(f, (s < 0.04) & (d < 1), np.full_like(x, 0.4), 0.0)
    return finish(f, dither=0.2)


def roots(i, n=128):
    """Rows are four clumps of thorned roots, columns four stages of bursting out of the ground."""
    f, (x, y) = blank(n), grid(n)
    depth = np.full((n, n), -99.0)
    variant, grow = i // 4, (0.26, 0.66, 0.94, 1.0)[i % 4]
    origin = (0.0, 0.62)
    noise = Noise(63)
    count = (6, 5, 7, 5)[variant]
    # Broken earth first, so that the roots stand in it
    for k in range(20):
        g = rng(610, variant, k)
        a, r = g.random() * TAU, (0.24 + 0.36 * g.random()) * (0.6 + 0.4 * grow)
        px, py = np.cos(a) * r, origin[1] + np.sin(a) * r * 0.62
        size = 0.045 + 0.06 * g.random()
        lump = np.abs(x - px) * 0.8 + np.abs(y - py) + (noise(x * 9, y * 9, k) - 0.5) * 0.05 < size
        put(f, lump, np.clip(0.34 - (y - py) / size * 0.2 - (x - px) / size * 0.08, 0.1, 0.6), 0.0)
    for k in range(count):
        g = rng(620, variant, k)
        a = k * TAU / count + variant + g.random() * 0.5
        out = np.array([np.cos(a), np.sin(a), 0.0])
        first = k == 0
        tall = (1.75 if first else 0.95 + 0.5 * g.random())
        start = out * (0.05 if first else 0.2 + 0.2 * g.random())
        curl = (0.5 + 0.7 * g.random()) * (-1 if k % 2 else 1)
        thick = 0.17 if first else 0.105 + 0.04 * g.random()
        steps = 64
        reach = np.clip(grow * 1.15 - 0.05 * k, 0.12, 1)
        side = np.array([-out[1], out[0], 0])
        for s in np.linspace(0, reach, steps):
            # Rises outwards, then claws back in
            lean = np.sin(s * 2.6) * (0.5 if not first else 0.16) - s * s * 0.3
            p = start + out * lean + side * curl * 0.28 * np.sin(s * 4.4) * s + np.array([0, 0, tall * s * (1 - 0.16 * s)])
            r = thick * (1 - (s / reach) ** 1.7) ** 0.8 * (0.72 + 0.28 * grow) + 0.007
            c = fx.project(p, 1.0, origin)[0]
            # Only the pixels around this link
            box = tuple(slice(max(0, int((v - r + 1) * n / 2)), max(0, int((v + r + 1) * n / 2) + 2)) for v in (c[1], c[0]))
            if box[0].start >= n or box[1].start >= n or box[0].stop == 0 or box[1].stop == 0:
                continue
            part = {key: value[box] for key, value in f.items()}
            near = depth[box]
            dx, dy = (x[box] - c[0]) / r, (y[box] - c[1]) / r
            q = dx * dx + dy * dy
            ball = (q < 1) & (c[2] + r * np.sqrt(np.clip(1 - q, 0, 1)) > near)
            if not ball.any():
                continue
            z = np.sqrt(np.clip(1 - q, 0, 1))
            near[ball] = (c[2] + r * z)[ball]
            # Bark: long ridges that twist around the root, and knots
            ridge = np.abs(np.sin(np.arcsin(np.clip(dx, -1, 1)) * 3.4 + s * 9 + k))
            knots = noise(s * 13 + k * 3, dx * 1.5 + 5, 2.0)
            light = -0.42 * dx - 0.42 * dy + 0.5 * z
            heat = 0.34 + 0.56 * light + 0.26 * (ridge - 0.45) + 0.26 * (knots - 0.5) + 0.1 * s
            put(part, ball, np.clip(heat, 0.05, 0.92), 0.0)
            for key, value in part.items():
                f[key][box] = value
        # Sap glows in a crack along each root
        for s in np.linspace(0.12, reach * 0.8, 26):
            if noise(s * 9 + k, 3.0) > 0.66:
                lean = np.sin(s * 2.6) * (0.5 if not first else 0.16) - s * s * 0.3
                p = start + out * lean + side * curl * 0.28 * np.sin(s * 4.4) * s + np.array([0, 0, tall * s * (1 - 0.16 * s)])
                c = fx.project(p, 1.0, origin)[0]
                r = thick * (1 - (s / reach) ** 1.7) ** 0.8
                spot = (np.abs(x - c[0] - r * 0.25) < 0.014) & (np.abs(y - c[1]) < 0.02) & (depth < c[2] + r * 1.5)
                put(f, spot, np.full_like(x, 0.82), 1.0)
        # Thorns
        for j in range(7):
            s = 0.16 + 0.12 * j
            if s > reach * 0.92:
                break
            lean = np.sin(s * 2.6) * (0.5 if not first else 0.16) - s * s * 0.3
            p = start + out * lean + side * curl * 0.28 * np.sin(s * 4.4) * s + np.array([0, 0, tall * s * (1 - 0.16 * s)])
            c = fx.project(p, 1.0, origin)[0]
            r = thick * (1 - (s / reach) ** 1.7) ** 0.8 + 0.007
            way = -1 if j % 2 else 1
            d, t = segment(x, y, (c[0] + way * r * 0.8, c[1]), (c[0] + way * (r + 0.1), c[1] - 0.075))
            put(f, (d < 0.026 * (1 - t) + 0.004) & (depth < c[2] + 0.2), 0.5 + 0.3 * t, 0.0)
    outline(f, 0.0)
    return finish(f, dither=0.3)


def boulder(i, n=64):
    """A tumbling rock with fire in its cracks. First element: rock. Second: the fire. Loops."""
    f, (x, y) = blank(n), grid(n)
    noise = Noise(67)
    turn = i / 16 * TAU
    r = 0.74
    z = np.sqrt(np.clip(1 - (x * x + y * y) / (r * r), 0, 1))
    px, py, pz = x / r, y / r, z
    # Rolls towards the lower right
    c, s = np.cos(turn), np.sin(turn)
    qy, qz = py * c - pz * s, py * s + pz * c
    q = np.stack([px * 0.94 + qz * 0.34, qy, qz * 0.94 - px * 0.34])
    warp = np.stack([noise.fbm(q[0] * 2.4 + 8 + 3 * k, q[1] * 2.4 + 8, q[2] * 2.4 + 8) - 0.5 for k in range(3)])
    # Big flat faces: the nearest of a set of random directions decides the facet
    g = rng(71)
    faces = g.normal(size=(22, 3))
    faces /= np.linalg.norm(faces, axis=1, keepdims=True)
    dots = np.tensordot(faces, q + warp * 0.55, 1)
    order = np.argsort(dots, axis=0)
    best = order[-1]
    gap = np.take_along_axis(dots, order[-1:], 0)[0] - np.take_along_axis(dots, order[-2:-1], 0)[0]
    normal = faces[best]
    nx = normal[..., 0] * 0.94 - normal[..., 2] * 0.34
    nq = normal[..., 0] * 0.34 + normal[..., 2] * 0.94
    ny, nz = normal[..., 1] * c + nq * s, -normal[..., 1] * s + nq * c
    lumpy = np.hypot(x, y) < r * (0.86 + 0.14 * np.clip(np.take_along_axis(dots, order[-1:], 0)[0], 0, 1) + 0.05 * (noise(q[0] * 3 + 8, q[1] * 3 + 8, q[2] * 3 + 8) - 0.5))
    light = nx * fx.LIGHT[0] + ny * fx.LIGHT[1] + nz * fx.LIGHT[2]
    grain = noise.fbm(q[0] * 5 + 8, q[1] * 5 + 8, q[2] * 5 + 8)
    put(f, lumpy, np.clip(0.4 + 0.42 * light + (grain - 0.5) * 0.4, 0.08, 0.95), 0.0)
    crack = 0.075 * np.clip(noise(q[0] * 1.7 + 4, q[1] * 1.7 + 4, q[2] * 1.7 + 4) - 0.42, 0, 1) / 0.5
    put(f, lumpy & (gap < 0.03), np.full_like(x, 0.1), 0.0)
    put(f, lumpy & (gap < crack), np.full_like(x, 0.62), 1.0)
    put(f, lumpy & (gap < crack * 0.4), np.full_like(x, 0.92), 1.0)
    outline(f, 0.0)
    return finish(f, dither=0.3)


def arrow(i, n=64):
    """A grave arrow flying to the right: barbed iron head, bone shaft, burning feathers. First element: bone. Second: the fire. Loops."""
    f, (x, y) = blank(n), grid(n)
    t = i / 16
    noise = Noise(59)
    # Ghost fire streams off the head and the feathers
    lick = noise.fbm(x * 2.2 + t * 16, y * 6, 1.0)
    back = np.clip((0.7 - x) / 1.65, 0, 1)
    fire = 0.98 - np.abs(y + 0.05 * np.sin(x * 7 + t * TAU)) / (0.1 + 0.22 * back * (1 - back * 0.55)) * 0.55 - back * 0.42 + (lick - 0.5) * 1.5
    put(f, (fire > 0.34) & (x < 0.72), np.clip(fire * 0.72, 0.16, 0.78), 1.0)
    # Shaft, lit from above, tied with cord
    shaft = (np.abs(y) < 0.052) & (x > -0.66) & (x < 0.5)
    put(f, (np.abs(y) < 0.1) & (x > -0.7) & (x < 0.5), np.full_like(x, 0.06))
    put(f, shaft, np.where(y < 0, 0.82, 0.5))
    put(f, shaft & (np.mod(x * 9, 1) < 0.16) & (x > 0.1), np.full_like(x, 0.25))
    # Feathers
    for way in (-1, 1):
        v = y * way
        quill = (x > -0.86) & (x < -0.34) & (v > 0.03) & (v < 0.24 - np.abs(x + 0.68) * 0.32) & (v < (x + 0.95) * 0.9)
        put(f, quill, np.where(np.mod(x * 11 + v * 9, 1) < 0.3, 0.3, 0.62 if way < 0 else 0.48), 1.0)
    # Barbed head
    half = np.where(x > 0.42, (0.95 - x) * 0.42, (x - 0.2) * 1.05)
    head = (np.abs(y) < half) & (x > 0.22) & ~((x < 0.42) & (np.abs(y) < (0.42 - x) * 0.7 + 0.05))
    put(f, (np.abs(y) < half + 0.055) & (x > 0.2) & (x < 0.98), np.full_like(x, 0.05))
    put(f, head, np.where(y < 0, 0.95, 0.55))
    brighten(f, head & (np.abs(np.abs(y) - half) < 0.035) & (x > 0.42), np.full_like(x, 1.0), 1.0)
    return finish(f, dither=0.2)


def fog(i, n=256):
    """A long bank of low mist. Four different ones."""
    f, (x, y) = blank(n), grid(n)
    noise = Noise(301 + i)
    warp = noise.fbm(x * 1.4 + 4, y * 2.4 + 4, 1.0) - 0.5
    veil = noise.fbm(x * 1.7 + warp * 1.6 + 8, y * 4.2 + warp * 2.2 + 8, 3.0, 4)
    bank = np.clip(1 - np.abs(x + warp * 0.3), 0, 1) ** 0.9 * np.clip(1 - np.abs(y + warp * 0.5) * 1.25, 0, 1) ** 1.1
    thick = np.clip(bank * 1.5 * np.clip((veil - 0.3) * 2.6, 0, 1), 0, 1)
    f["alpha"] = np.round(thick * 12) / 12
    f["heat"] = np.clip(0.3 + 0.5 * thick + (veil - 0.5) * 0.3, 0, 1)
    return f


def blob(i, n=64):
    """A lump of spore slime with warts, wobbling. Loops."""
    f, (x, y) = blank(n), grid(n)
    t = i / 16 * TAU
    angle = np.arctan2(y, x)
    r = 0.6 + 0.05 * np.sin(angle * 3 + t) + 0.04 * np.sin(angle * 2 - t * 2)
    d = np.hypot(x, y) / r
    z = np.sqrt(np.clip(1 - d * d, 0, 1))
    light = x * fx.LIGHT[0] + y * fx.LIGHT[1] + z * fx.LIGHT[2]
    put(f, d < 1, np.clip(0.34 + 0.44 * light + 0.3 * np.clip(d - 0.72, 0, 1), 0.1, 1))
    for k in range(7):
        a, far = k * 2.4 + t, 0.28 + 0.05 * k
        cx, cy, size = np.cos(a) * far * 0.9, np.sin(a) * far * 0.8, 0.12 - 0.008 * k
        q = np.hypot(x - cx, y - cy) / size
        put(f, (q < 1.3) & (d < 1), np.full_like(x, 0.2), 1.0)
        put(f, (q < 1) & (d < 1), 0.72 - 0.4 * (y - cy) / size * 0.6, 1.0)
    brighten(f, np.hypot(x + 0.22, y + 0.28) < 0.1, np.ones_like(x), 0.0)
    outline(f, 0.06)
    # Drops that come loose
    for k in range(4):
        phase = (i / 16 + k / 4) % 1
        px, py, size = -0.35 - phase * 0.55, (k - 1.5) * 0.2 + phase * 0.25, 0.09 * (1 - phase) + 0.015
        put(f, np.hypot(x - px, y - py) < size, np.full_like(x, 0.62), 0.0)
    return finish(f, dither=0.3)


# Marks on the ground. Drawn from above, X to the right and Y down. They are 256 texels wide and seen small, so lines are thick.

RUNE_WEIGHT = 0.72


def circle(f, d, radius, width, heat, mix=0.0):
    brighten(f, np.abs(d - radius) < width * RUNE_WEIGHT / 2, np.full_like(d, heat), mix)


def line(f, x, y, a, b, width, heat, mix=0.0):
    d, _ = segment(x, y, a, b)
    brighten(f, d < width / 2, np.full_like(d, heat), mix)


def polar(radius, degrees):
    a = np.radians(degrees)
    return np.cos(a) * radius, np.sin(a) * radius


# Invented letters: strokes between the points of a 3 by 4 grid
GLYPHS = [
    ((0, 0, 0, 3), (0, 1, 2, 0), (0, 2, 2, 3)), ((1, 0, 1, 3), (0, 1, 1, 0), (1, 0, 2, 1), (0, 3, 2, 3)),
    ((0, 0, 2, 0), (2, 0, 0, 2), (0, 2, 2, 3)), ((0, 3, 1, 0), (1, 0, 2, 3), (1, 2, 1, 3)),
    ((0, 0, 0, 2), (2, 1, 2, 3), (0, 2, 2, 1)), ((0, 0, 2, 3), (2, 0, 1, 1), (0, 3, 1, 2)),
    ((1, 0, 1, 2), (0, 1, 2, 1), (0, 3, 1, 2), (1, 2, 2, 3)), ((0, 1, 1, 0), (1, 0, 2, 1), (2, 1, 1, 2), (1, 2, 0, 1), (1, 2, 1, 3)),
]


def glyphs(f, x, y, radius, count, size, seed, heat=0.86, mix=0.0, width=0.03):
    g = rng(700, seed)
    for k in range(count):
        a = TAU * k / count
        out, side = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        for sx, sy, ex, ey in GLYPHS[int(g.integers(len(GLYPHS)))]:
            p = out * (radius + (1.5 - sy) * size / 3) + side * (sx - 1) * size / 3
            q = out * (radius + (1.5 - ey) * size / 3) + side * (ex - 1) * size / 3
            line(f, x, y, p, q, width, heat, mix)


def runes(i, n=256):
    """0 the astrolabe, 1 the seal of three moons, 2 the star gate, 3 the thorn crown of bosses."""
    f, (x, y) = blank(n), grid(n)
    d, angle = np.hypot(x, y), np.arctan2(y, x)
    if i == 0:
        circle(f, d, 0.93, 0.045, 1.0)
        circle(f, d, 0.71, 0.03, 0.8)
        circle(f, d, 0.4, 0.035, 0.92, 1.0)
        glyphs(f, x, y, 0.82, 16, 0.13, 1)
        for k in range(24):
            line(f, x, y, polar(0.71, k * 15), polar(0.64 if k % 2 else 0.58, k * 15), 0.022, 0.7)
        for k in range(8):
            line(f, x, y, polar(0.4, k * 45), polar(0.71, k * 45 + 22.5), 0.024, 0.72, 1.0)
            line(f, x, y, polar(0.4, k * 45), polar(0.71, k * 45 - 22.5), 0.024, 0.72, 1.0)
        for k in range(4):
            c = polar(0.71, k * 90 + 45)
            e = np.hypot(x - c[0], y - c[1])
            put(f, e < 0.075, np.full_like(x, 0.3), 1.0)
            circle(f, e, 0.075, 0.03, 1.0)
        line(f, x, y, polar(0.3, 0), polar(0.3, 180), 0.026, 0.8)
        line(f, x, y, polar(0.3, 90), polar(0.3, 270), 0.026, 0.8)
        circle(f, d, 0.16, 0.03, 1.0)
    elif i == 1:
        circle(f, d, 0.93, 0.035, 0.95)
        circle(f, d, 0.85, 0.022, 0.7, 1.0)
        for k in range(3):
            c = polar(0.5, k * 120 - 90)
            e = np.hypot(x - c[0], y - c[1])
            shifted = np.hypot(x - c[0] * 1.24, y - c[1] * 1.24)
            circle(f, e, 0.33, 0.035, 0.9)
            moon = (e < 0.22) & (shifted > 0.19)
            put(f, moon, np.full_like(x, 0.82), 1.0)
            line(f, x, y, polar(0.85, k * 120 - 30), polar(0.22, k * 120 - 30), 0.026, 0.75, 1.0)
        for k in range(36):
            line(f, x, y, polar(0.85, k * 10), polar(0.93, k * 10 + 5), 0.02, 0.62)
        circle(f, d, 0.17, 0.035, 1.0)
        put(f, d < 0.07, np.ones_like(x))
        glyphs(f, x, y, 0.66, 3, 0.17, 2, 1.0, 0.0, 0.034)
    elif i == 2:
        circle(f, d, 0.93, 0.04, 1.0)
        circle(f, d, 0.76, 0.024, 0.75, 1.0)
        # A seven-pointed star and a turning inner wheel
        for k in range(7):
            line(f, x, y, polar(0.76, k * 360 / 7 - 90), polar(0.76, (k + 3) * 360 / 7 - 90), 0.03, 0.88)
        glyphs(f, x, y, 0.845, 21, 0.1, 3, 0.8, 1.0, 0.024)
        put(f, d < 0.26, np.zeros_like(x))
        f["alpha"] = np.where(d < 0.26, 0, f["alpha"])
        circle(f, d, 0.27, 0.035, 1.0)
        spokes = np.abs(np.sin(angle * 3.5 + d * 5)) < 0.16
        brighten(f, spokes & (d < 0.27) & (d > 0.09), np.full_like(x, 0.85), 1.0)
        put(f, d < 0.06, np.ones_like(x))
    else:
        # Thorns point inwards from a broken double ring, around a slit eye
        circle(f, d, 0.92, 0.055, 0.95)
        broken = np.sin(angle * 5) > -0.75
        brighten(f, (np.abs(d - 0.74) < 0.02) & broken, np.full_like(x, 0.75), 1.0)
        for k in range(10):
            deg = k * 36
            reach = 0.36 if k % 2 else 0.5
            tip, a, b = polar(reach, deg), polar(0.74, deg - 7), polar(0.74, deg + 7)
            line(f, x, y, a, tip, 0.03, 0.9)
            line(f, x, y, b, tip, 0.03, 0.9)
        glyphs(f, x, y, 0.83, 20, 0.115, 4, 0.8, 1.0, 0.026)
        lid = np.abs(y) - 0.2 * np.clip(1 - (x / 0.32) ** 2, 0, 1)
        brighten(f, (np.abs(lid) < 0.02) & (np.abs(x) < 0.33), np.full_like(x, 1.0))
        put(f, (np.abs(x) < 0.055 * np.clip(1 - (y / 0.18) ** 2, 0, 1)), np.full_like(x, 1.0), 1.0)
    # A soft bed of light under the lines
    f = finish(f, dither=0.0)
    return f


def aftermath(i, n=128):
    """What stays on the ground. 0 scorch with embers, 1 frost flower, 2 void scar, 3 cracked earth."""
    f, (x, y) = blank(n), grid(n)
    noise = Noise(83)
    d, angle = np.hypot(x, y), np.arctan2(y, x)
    wild = noise.fbm(x * 4 + 6, y * 4 + 6, i)
    if i == 0:
        rays = 0.52 + 0.4 * noise(np.cos(angle) * 4 + 8, np.sin(angle) * 4 + 8, 2.0)
        burnt = d < rays * (0.72 + 0.5 * wild)
        put(f, burnt, np.clip(0.06 + 0.12 * wild, 0, 0.2))
        veins = np.abs(noise.fbm(x * 3.4 + 3, y * 3.4 + 3, 7.0) - 0.5) < 0.022
        brighten(f, veins & burnt & (d < 0.6), 0.86 - d * 0.6)
    elif i == 1:
        for k in range(12):
            g = rng(810, k)
            turn = k * 30 + (g.random() - 0.5) * 14
            far = 0.62 + 0.3 * g.random()
            line(f, x, y, (0, 0), polar(far, turn), 0.034, 0.78)
            for j in (0.35, 0.55, 0.75):
                c = np.array(polar(far * j, turn))
                for way in (-52, 52):
                    e = c + np.array(polar(0.22 * (1.1 - j), turn + way))
                    line(f, x, y, c, e, 0.024, 0.66, 1.0)
        rime = (d < 0.52 * (0.6 + 0.7 * wild)) & (f["alpha"] < 0.5)
        put(f, rime, 0.36 + 0.34 * wild, 1.0)
    elif i == 2:
        turn = angle + d * 4
        arms = np.abs(np.sin(turn * 2.5))
        put(f, d < 0.35 + 0.5 * arms * wild + 0.1, np.full_like(x, 0.03))
        brighten(f, (np.abs(arms - 0.55) < 0.07) & (d < 0.8) & (d > 0.18) & (wild > 0.42), 0.72 - d * 0.35)
    else:
        for k in range(9):
            g = rng(830, k)
            points = bolt_path(g, (0, 0), polar(0.7 + 0.25 * g.random(), k * 40 + g.random() * 20), 0.42, 3)
            for q, (a, b) in enumerate(zip(points, points[1:])):
                w = 0.075 * (1 - q / len(points)) + 0.014
                s, _ = segment(x, y, a, b)
                put(f, s < w, np.full_like(x, 0.04))
                brighten(f, s < w * 0.36, np.full_like(x, 0.78 - 0.4 * q / len(points)), 1.0)
    return finish(f, dither=0.3)


# name: (drawing function, frame size, columns, rows). The names are the ones in Source/RPG/FX/RPGFXTypes.h.
SHEETS = {
    "Glow": (glow, 64, 2, 2), "Smoke": (smoke, 64, 4, 4), "Flame": (flame, 64, 4, 4), "Comet": (comet, 128, 4, 4),
    "Explosion": (explosion, 192, 4, 4), "Ember": (ember, 16, 4, 4), "Bolt": (bolt, 64, 4, 4), "Arcs": (arcs, 64, 4, 4),
    "Beam": (beam, 64, 4, 4), "Ice": (ice, 192, 4, 4), "Frost": (frost, 192, 4, 4), "Shard": (shard, 32, 4, 4),
    "Sparkle": (sparkle, 32, 4, 4), "Arcane": (arcane, 128, 4, 4), "Orb": (orb, 64, 4, 4), "Void": (void, 192, 4, 4),
    "Wisp": (wisp, 64, 4, 4), "Slash": (slash, 128, 4, 4), "Ring": (ring, 128, 4, 4), "Impact": (impact, 64, 4, 4),
    "Skull": (skull, 64, 4, 4), "Roots": (roots, 192, 4, 4), "Boulder": (boulder, 64, 4, 4), "Blob": (blob, 64, 4, 4),
    "Runes": (runes, 256, 2, 2), "Aftermath": (aftermath, 192, 2, 2), "Arrow": (arrow, 64, 4, 4), "Fog": (fog, 256, 2, 2),
}

# How the contact sheet colours them: first and second ramp
SHOWN = {
    "Glow": ("Fire", "Fire"), "Smoke": ("Smoke", "Smoke"), "Flame": ("Fire", "Fire"), "Comet": ("Fire", "Fire"), "Explosion": ("Fire", "Fire"),
    "Ember": ("Fire", "Fire"), "Bolt": ("Lightning", "Lightning"), "Arcs": ("Lightning", "Lightning"), "Beam": ("Arcane", "Lightning"),
    "Ice": ("Ice", "Ice"), "Frost": ("Frost", "Frost"), "Shard": ("Ice", "Ice"), "Sparkle": ("Frost", "Arcane"), "Arcane": ("Arcane", "Arcane"),
    "Orb": ("Lightning", "Arcane"), "Void": ("Void", "Arcane"), "Wisp": ("Blood", "Blood"), "Slash": ("Blood", "Void"), "Ring": ("Fire", "Fire"),
    "Impact": ("Gold", "Fire"), "Skull": ("Bone", "Blood"), "Roots": ("Bark", "Nature"), "Boulder": ("Rock", "Fire"), "Blob": ("Nature", "Void"),
    "Runes": ("Gold", "Fire"), "Aftermath": ("Fire", "Fire"), "Arrow": ("Bone", "Blood"), "Fog": ("Smoke", "Smoke"),
}


def draw_frame(job):
    name, i = job
    draw, size, _, _ = SHEETS[name]
    f = draw(i, size)
    # A clear border keeps neighbouring frames from bleeding in. Beams and bolts must reach the edge to join up.
    if name not in ("Beam", "Bolt"):
        for edge in (np.s_[0], np.s_[-1], np.s_[:, 0], np.s_[:, -1]):
            f["alpha"][edge] = 0
    return np.uint8(np.clip(np.dstack([f["heat"], f["mix"], f["heat"], f["alpha"]]), 0, 1) * 255 + 0.5)


def pack(name, frames):
    _, size, columns, rows = SHEETS[name]
    sheet = np.zeros((rows * size, columns * size, 4), np.uint8)
    for i, frame in enumerate(frames):
        top, left = i // columns * size, i % columns * size
        sheet[top:top + size, left:left + size] = frame
    Image.fromarray(sheet, "RGBA").save(OUT / f"T_FX_{name}.png")
    print(f"{name}: {columns * size} x {rows * size}, {columns * rows} frames")


def paint(sheet, first, second, glow=1.0):
    """The colouring that the material does. Returns linear colour and coverage."""
    table = fx.ramp_table() ** 2.2
    names = list(fx.RAMPS)
    index = np.int32(sheet[..., 0] / 255 * (fx.SHADES - 1) + 0.5)
    colour = np.where(sheet[..., 1:2] > 127, table[names.index(second)][index], table[names.index(first)][index])
    heat = sheet[..., :1] / 255.0
    return colour * glow * (1 + 1.1 * heat ** 4), sheet[..., 3:] / 255.0


def contact():
    tiles = []
    for name in SHEETS:
        sheet = np.asarray(Image.open(OUT / f"T_FX_{name}.png"))
        colour, alpha = paint(sheet, *SHOWN[name])
        back = np.array([0.012, 0.012, 0.02])
        rgb = np.clip(back * (1 - alpha) + colour * alpha, 0, 1) ** (1 / 2.2)
        tiles.append(Image.fromarray(np.uint8(rgb * 255)).resize((512, 512), Image.NEAREST))
    columns = 6
    rows = -(-len(tiles) // columns)
    page = Image.new("RGB", (columns * 520 + 8, rows * 520 + 8), (40, 40, 48))
    for k, tile in enumerate(tiles):
        page.paste(tile, (8 + k % columns * 520, 8 + k // columns * 520))
    page.save(OUT / "contact_sheet.png")


def main():
    OUT.mkdir(exist_ok=True)
    wanted = sys.argv[1:] or list(SHEETS)
    Image.fromarray(np.uint8(fx.ramp_table() * 255 + 0.5)).save(OUT / "T_FX_Ramps.png")
    jobs = [(name, i) for name in wanted for i in range(SHEETS[name][2] * SHEETS[name][3])]
    # Six workers at most leave the rest of the processor to whatever else is running.
    with ProcessPoolExecutor(max_workers=min(6, max(1, (os.cpu_count() or 2) // 2))) as workers:
        drawn = workers.map(draw_frame, jobs, chunksize=4)
        for name in wanted:
            pack(name, [next(drawn) for _ in range(SHEETS[name][2] * SHEETS[name][3])])
    # create_fx.py reads the layout from here
    layout = {name: {"columns": c, "rows": r} for name, (_, _, c, r) in SHEETS.items()}
    (OUT / "sheets.json").write_text(json.dumps({"ramps": list(fx.RAMPS), "sheets": layout}, indent=1))
    if all((OUT / f"T_FX_{name}.png").is_file() for name in SHEETS):
        contact()


if __name__ == "__main__":
    main()
