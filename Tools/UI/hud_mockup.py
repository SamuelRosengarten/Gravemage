"""Shows the HUD over pictures of the game, without the engine.

    python Tools/UI/hud_mockup.py <folder with pictures of the game> [--out folder] [--classes]

Takes the pictures of 1920 x 1080 in the folder in turn. They already have the HUD of their day, which is covered from a place nearby.
Draws with the packed files and the layout of SRPGHudOverlay.cpp and RPGHudPaint.cpp: change both together. --classes: only the sheet of all
classes and states.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

import font
import hud
import hud_layout as at
import mockup  # the packed atlas and its letters
import pixel as px

REPO = Path(__file__).resolve().parents[2]
CREAM, MUTED, RED, GOLD, GREEN = (255, 241, 208), (178, 164, 148), (255, 92, 72), (255, 205, 92), (150, 226, 96)
COLOURS = {"Mana": (120, 186, 255), "Fury": (255, 150, 54), "Resolve": (238, 206, 128), "Energy": (190, 240, 96)}
OATHS = {r["Id"]: r for r in json.loads((REPO / "Content/Data/Oaths.json").read_text(encoding="utf-8-sig"))}
MARGIN = 5


def rise(v, a, b):
    return min(1.0, max(0.0, (v - a) / (b - a)))


def wrap(fonts, text, width, cut):
    """FRPGArtPainter::WrapText."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and font.measure(fonts, cut, trial) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


class Screen:
    """A picture of the game at its own size. Places are art pixels."""

    def __init__(self, atlas, picture, k):
        self.a, self.k = atlas, k
        self.c = np.dstack([np.asarray(picture.convert("RGB")), np.full(picture.size[::-1], 255, np.uint8)]).copy()
        self.w, self.h = picture.size[0] // k, picture.size[1] // k
        source = 2 if k == 4 else k
        self.up = k // source
        self.sheet = np.asarray(Image.open(REPO / f"Content/UI/hud_x{source}.png").convert("RGBA"))
        self.places = {r[0]: r[1:] for r in json.loads((REPO / "Content/UI/hud.json").read_text())[f"x{source}"]}

    def part(self, name, x, y, x0=0.0, x1=None, y0=0.0, y1=None, tint=(255, 255, 255), alpha=1.0):
        """A sprite of the HUD, or what lies between x0 and x1 and between y0 and y1 of its full picture, in art pixels."""
        if alpha <= 0.01:
            return
        px_, py, w, h, left, top = self.places[name]
        s = self.sheet[py:py + h, px_:px_ + w]
        n = self.k // self.up
        a, b = max(0, round(x0 * n) - left), w if x1 is None else max(0, min(w, round(x1 * n) - left))
        c, d = max(0, round(y0 * n) - top), h if y1 is None else max(0, min(h, round(y1 * n) - top))
        if b > a and d > c:
            s = px.enlarge(px.tint(s[c:d, a:b], tint, min(1.0, alpha)), self.up)
            px.paste(self.c, s, round(x * self.k) + (left + a) * self.up, round(y * self.k) + (top + c) * self.up)

    def loop(self, name, x, y, time, count=hud.FRAMES, rate=7.0, alpha=1.0, **cut):
        """A moving sprite: one picture, and the next one over it as it comes."""
        now = time * rate % count
        self.part(f"{name}_{int(now)}", x, y, alpha=alpha, **cut)
        self.part(f"{name}_{(int(now) + 1) % count}", x, y, alpha=alpha * (now - int(now)), **cut)

    def old(self, name, x, y, tint=(255, 255, 255), alpha=1.0):
        ox, oy = self.a.offsets.get(name, (0, 0))
        px.paste(self.c, px.enlarge(px.tint(self.a[name], tint, alpha), self.k), (x + ox) * self.k, (y + oy) * self.k)

    def text(self, text, x, y, cut="Bold", colour=CREAM, align="left", alpha=1.0):
        w = font.measure(self.a.fonts, cut, text)
        small = px.blank(w + 8, 40)
        font.write(small, self.a.fonts, cut, text, 4, 8, colour, "left", alpha)
        px.paste(self.c, px.enlarge(small, self.k), (x - {"left": 0, "centre": w // 2, "right": w}[align] - 4) * self.k, (y - 8) * self.k)
        return w

    def key(self, name, cx, y):
        if name.startswith("mouse"):
            self.old(name, cx - 5, y + 1)
        else:
            self.old("key_plate", cx - 7, y)
            self.text(name, cx, y + 3, colour=(236, 210, 150), align="centre")

    def smear(self, middle, y, width):
        half = width / 2
        self.part("smear", middle - half, y, x1=half)
        self.part("smear", middle + half - 400, y, x0=400 - half)

    # --- RPGHudPaint.cpp ------------------------------------------------------------------------------------------

    def resource(self, s, x, y):
        t, kind, share = s["time"], s["kind"], s["pool"]
        rx, ry, rw, rh = at.RESOURCE
        name, cx, cy, end = kind.lower(), x + rx, y + ry, rw * share
        px0, py0 = x + hud.PART[0], y + hud.PART[1]
        weak = share * s["most"] < s["cost"]
        dim = dict(tint=(112, 100, 108)) if weak else {}
        if share >= 0.999:
            self.part(f"{name}_glow", px0, py0, tint=COLOURS[kind], alpha=0.5)
        self.part(f"{name}_back", px0, py0)
        if kind == "Mana":
            self.loop("mana_fill", cx, cy - 2, t, x1=end, **dim)
            if 0 < share < 0.97:
                self.loop("mana_front", cx + end - 5, cy, t, **dim)
            self.part("mana_glass", cx, cy)
        elif kind == "Fury":
            hot = 0 if weak else rise(share, 0.3, 0.9)
            self.loop("fury_ember", cx, cy - 2, t, x1=end, **dim)
            self.loop("fury_hot", cx, cy - 2, t, x1=end, alpha=hot)
            if 0 < share < 0.9:
                self.loop("fury_front", cx + end, cy - 2, t, x1=min(16, rw - 14 - end), alpha=0.55 + 0.45 * hot, **dim)
            self.loop("fury_flame", cx, cy - 13, t, rate=9, x1=end, alpha=rise(share, 0.5, 0.9))
        elif kind == "Resolve":
            for i in range(hud.PLATES):
                part = rise(share * hud.PLATES - i, 0, 1)
                self.part(f"plate_{5 if part >= 0.999 else min(4, int(part * 5))}", cx + i * 21, cy, **dim)
        else:
            self.loop("energy_fill", cx, cy - 2, t, rate=14, x1=end, **dim)
            if 0 < share < 0.995:
                self.loop("energy_front", cx + end - 8, cy - 2, t, **dim)

    def player(self, s, x=MARGIN, y=MARGIN):
        """RPGHudPaint::DrawPlayer."""
        t, kind, hero = s["time"], s["kind"], s["hero"]
        low, pulse, hurt = s["health"] < 0.35, 0.5 + 0.5 * np.sin(s["time"] * 6), s.get("since_hurt", 9)
        weak = s["pool"] * s["most"] < s["cost"]
        cx, cy = x + at.CREST[0], y + at.CREST[1]
        if s.get("oath"):
            self.oath_words(s, x, y)
        won = s.get("won", 0.0)
        if won:
            self.part("burst", cx - 60, cy - 60, tint=GOLD, alpha=won)
        glow = (GOLD, won) if won else (GREEN, s["healed"]) if s.get("healed") else (RED, 0.35 + 0.5 * pulse) if low else (RED, 0)
        self.part("block_glow", x - 8, y - 8, tint=glow[0], alpha=glow[1])
        self.part("block_back", x, y)
        self.loop("xp_fill", cx - 40, cy - 40, t, rate=5, y0=40 + at.CHANNEL[1] - 2 * at.CHANNEL[1] * s["xp"])
        self.resource(s, x, y)
        hx, hy, hw, hh = at.HEALTH
        fill, trail = hw * s["health"], hw * max(s["health"], s.get("trail", 0))
        if trail > fill:
            self.loop("health_trail", x + hx, y + hy, t, 4, 3.5, x0=fill, x1=trail)
        self.loop("health_fill", x + hx, y + hy, t, rate=10 if low else 6, x1=fill)
        if 0 < s["health"] < 0.985:
            self.loop("health_front", x + hx + fill - 5, y + hy, t)
        if low:
            self.part("health_cracks", x + hx, y + hy, alpha=0.4 + 0.6 * (1 - s["health"] / 0.35))
        sx, sy = x + at.STONE[0], y + at.STONE[1]
        ready = 1 - s.get("cooling", 0.0)
        self.part("stone_dead", sx - 8, sy - 8)
        if not weak:
            self.part(f"stone_{kind.lower()}", sx - 8, sy - 8, y0=8 + at.STONE_RADIUS * (1 - 2 * ready), alpha=1.0 if ready >= 1 else 0.45)
        self.part("block_glass", x, y)
        self.part(f"frame_{hero}", x, y)
        if low:
            self.part("bleed", x, y, y1=at.HEALTH[1] + at.HEALTH[3] + 32 * (1 - s["health"] / 0.35) + 6)
        lit = not weak and ready >= 1
        if lit:
            self.part("stone_glow", sx - 20, sy - 20, tint=COLOURS[kind], alpha=0.55 + 0.15 * np.sin(t * 2.2))
            self.part(f"eyes_{hero}", x, y, alpha=0.9)
        if s.get("flare"):
            self.part("stone_flare", sx - 32, sy - 20, tint=COLOURS[kind], alpha=s["flare"])
        if s["cost"]:
            self.part("price_short" if weak else "price_mark", x + at.RESOURCE[0] + at.RESOURCE[2] * min(1, s["cost"] / s["most"]) - 4.5, y + at.RESOURCE[1] - 3)
        if hurt < 0.7:
            for i in range(5):
                a = -1.9 + i * 0.55
                self.part(f"drop_{i}", x + hx + fill - 4 + np.cos(a) * 70 * hurt, y + hy + 5 + np.sin(a) * 60 * hurt + 190 * hurt * hurt, alpha=1.5 * (1 - hurt / 0.7))
        for i, (fx, fy) in enumerate(at.FLASKS):
            count = s["flasks"][i]
            if count:
                name = "Health" if i == 0 else kind
                self.part("flask_back", x + fx, y + fy)
                self.loop(f"flask_{name}", x + fx, y + fy, t + i, 4, 3, y0=14 + 19 * s.get("drunk", 0.0))
            self.part("flask_front" if count else "flask_empty", x + fx, y + fy)
            self.text(f"x{count}", x + fx + 27, y + fy + 11, colour=CREAM if count else (116, 104, 104))
            self.key("HG"[i], x + fx + 34, y + fy + 21)
        self.key("mouse_right", x + at.STONE_KEY[0], y + at.STONE_KEY[1])
        if s.get("oath"):
            self.oath(s, x, y)

        mid = x + hx + hw // 2
        now = str(round(s["hp"] * s["health"]))
        left = mid - (font.measure(self.a.fonts, "Bold", now) + 5 + font.measure(self.a.fonts, "Text", f"/ {s['hp']}")) // 2
        w = self.text(now, left, y + hy + 5, colour=(255, 186, 160) if low else (255, 250, 236))
        self.text(f"/ {s['hp']}", left + w + 5, y + hy + 5, "Text", (236, 196, 180))
        self.text(str(round(s["pool"] * s["most"])), x + at.RESOURCE[0] + at.RESOURCE[2] // 2, y + at.RESOURCE[1] + 3, colour=(196, 176, 170) if weak else (255, 250, 236), align="centre")
        self.text(str(s["level"]), x + at.LEVEL[0] + 1, y + at.LEVEL[1] - 8, "Title", align="centre")
        self.old("item_Gold_16", x + at.GOLD[0], y + at.GOLD[1])
        self.text(s["gold"], x + at.GOLD[0] + 18, y + at.GOLD[1] + 4, colour=(240, 200, 116))

    def oath_words(self, s, x, y):
        """RPGHudPaint::DrawWords."""
        row, state, steps = OATHS[s["oath"]], s["state"], s.get("fervour", 0)
        colour = tuple(int(c) for c in np.clip(np.array(hud.to_srgb_ints(row["Color"])), 0, 255))
        broken, warning = state == "Broken", state == "Warning"
        steps = 0 if broken else steps
        if s.get("words", 1.0):
            wx, wy = x + at.SCROLL_AT[0], y + at.SCROLL_AT[1]
            tone = (176, 160, 156) if broken else RED if warning else tuple(int(0.5 * c + 127) for c in colour)
            line = "Broken until the next fight" if broken else row["RuleText"] if warning or steps < 1 else row["PowerText"] if steps >= 3 else f"Kept in {s.get('kept', 1)} of 3 fights"
            lines = [(w, "Bold", tone) for w in wrap(self.a.fonts, row["Words"], at.SCROLL[0] - 28, "Bold")]
            lines += [(w, "Text", (255, 190, 170) if warning else (206, 186, 160)) for w in wrap(self.a.fonts, line, at.SCROLL[0] - 28, "Text")]
            tall = (len(lines) * 14 + 17) * s.get("words", 1.0)
            self.part("scroll", wx, wy, y1=tall)
            for i, (words, cut, c) in enumerate(lines):
                if 13 + i * 14 + 10 <= tall:
                    self.text(words, wx + 14, wy + 13 + i * 14, cut, c)
            self.part("scroll_rod", wx, wy + tall - 4)

    def oath(self, s, x, y):
        """RPGHudPaint::DrawOath."""
        row, state, steps, danger = OATHS[s["oath"]], s["state"], s.get("fervour", 0), s.get("danger", 0.0)
        colour = tuple(int(c) for c in np.clip(np.array(hud.to_srgb_ints(row["Color"])), 0, 255))
        broken, warning = state == "Broken", state == "Warning"
        steps = 0 if broken else steps
        ox, oy = x + at.OATH_AT[0], y + at.OATH_AT[1]
        wx, wy = ox + at.OATH_WAX[0], oy + at.OATH_WAX[1]
        if warning:
            self.part("oath_glow", wx - 26, wy - 26, tint=(255, 70, 40), alpha=0.35 + 0.6 * danger)
        elif steps >= 1:
            self.part("oath_glow", wx - 26, wy - 26, tint=colour, alpha=0.1 + 0.25 * steps)
        self.part("oath_mount_broken" if broken else "oath_mount", ox, oy)
        for i, (dx, dy) in enumerate(at.STEPS):
            full = rise(steps, i, i + 1)
            self.part("ember", wx + dx - 8, wy + dy - 8, tint=colour, alpha=full)
            self.part("ember_core", wx + dx - 8, wy + dy - 8, alpha=0.8 if full >= 1 else 0.0)
        self.part(f"oath_{s['oath']}{'_broken' if broken else ''}", wx - 12, wy - 12)
        if warning:
            self.part("oath_cracks", wx - 15, wy - 15, alpha=0.3 + 0.7 * danger)

    def boss(self, t, share=0.62, trail=0.7):
        length = min(17, max(6, (self.w - 640) // 16)) * 16
        x, y, mid = self.w // 2 - length // 2, 26, self.w // 2
        fy = y + at.BOSS_TOP
        self.part("boss_back", x, fy - 2, x1=length)
        self.part("boss_trail", x, fy, x0=length * share, x1=length * trail)
        self.loop("boss_fill", x, fy, t, 4, 3, x1=length * share)
        self.loop("boss_front", x + length * share - 5, fy, t, 4, 3.5)
        self.part("boss_glass", x, fy, x1=length)
        self.part("boss_rail", x - at.BOSS_CAP, y, x0=at.BOSS_CAP - 4, x1=at.BOSS_CAP + length + 4)
        self.part("boss_left", x - at.BOSS_CAP, y), self.part("boss_right", x + length - 8, y)
        self.part("boss_crest", mid - at.BOSS_CREST[0] // 2, y - 23)
        self.smear(mid, y + 25, 220)
        self.text("Malgrave, the Red Revenant", mid, y + 34, align="centre")

    def foe(self, name, x, y, share, trail):
        w, h = hud.FOES[name]
        self.part(f"{name}_back", x + 7, y + 3), self.part(f"{name}_trail", x + 7, y + 3, x0=w * share, x1=w * trail)
        self.part(f"{name}_fill", x + 7, y + 3, x1=w * share), self.part(f"{name}_frame", x, y)

    def feed(self, rows):
        y = self.h - 30
        for icon, label, colour in rows:
            w = font.measure(self.a.fonts, "Text", label)
            wide, right = max(150, w + 46), self.w - 6
            self.part("strap", right - 220, y, x0=220 - wide)
            self.part("strap_stone", right - 10.4, y + 6, tint=colour)
            self.text(label, right - 18, y + 6, "Text", colour, "right")
            self.old(icon, right - 38 - w, y + 2)
            y -= 22


    # --- RPGNightPaint.cpp ----------------------------------------------------------------------------------------

    def glow(self, middle, y, tint, alpha):
        self.part("moment_glow", middle - 160, y - 65, tint=tint, alpha=alpha)

    def words(self, text, middle, y, colour):
        lines = wrap(self.a.fonts, text, 340, "Text") if text else []
        for i, line in enumerate(lines):
            self.smear(middle, y + i * 15 - 9, font.measure(self.a.fonts, "Text", line) + 90)
        for i, line in enumerate(lines):
            self.text(line, middle, y + i * 15, "Text", colour, "centre")
        return len(lines) * 15

    def name(self, text, middle, y, colour):
        self.part("flourish", middle - at.FLOURISH[0] // 2, y + 20)
        self.text(text, middle, y, "Title", colour, "centre")

    def moment(self, event, age, y):
        middle, colour = self.w // 2, colour_of(event)
        swing = 26 * np.sin(age * 5.4) * np.exp(-age * 0.45)
        toll = abs(np.sin(age * 5.4)) * np.exp(-age * 0.9)
        self.glow(middle, y + 78, (0, 0, 0), 0.8), self.glow(middle, y + 40, colour, 0.45 + 0.55 * toll)
        self.part(f"bell_{min(4, max(0, round(swing / 13) + 2))}", middle - 32, y)
        self.name(event["Name"], middle, y + 66, bright(colour)), self.words(event["Task"], middle, y + 114, CREAM)

    def ending(self, event, won, words, age, y):
        middle, flash = self.w // 2, np.exp(-age * 2.2)
        self.glow(middle, y + 78, (0, 0, 0), 0.8), self.glow(middle, y + 40, GOLD if won else RED, 0.4 + 0.6 * flash if won else 0.18 + 0.5 * flash)
        self.part("bell_3" if won else "bell_cold", middle - 32, y)
        self.name(f"{event['Name']}: {'won' if won else 'lost'}", middle, y + 66, GOLD if won else (198, 84, 74))
        self.words(words, middle, y + 114, CREAM if won else MUTED)

    def clock(self, event, left, time, task=None, paused=False, count=0, goal=0):
        middle, colour = self.w // 2, colour_of(event)
        x, (fx, fy, fw, fh) = middle - at.CLOCK[0] // 2, at.FUSE
        end = fw * left / event["Seconds"]
        self.part("fuse_back", x + fx, fy)
        cord = tuple(int(0.4 * c + 0.6 * 52) for c in colour) if paused else colour
        self.loop("fuse", x + fx, fy, time, 4, 0 if paused else 5, tint=cord, x1=end)
        self.part("clock", x, 0)
        if not paused:
            self.loop("spark", x + fx + end - 12, fy + fh / 2 - 12, time, 4, 9)
        self.text(f"{int(left) // 60}:{int(left) % 60:02d}", middle, fy, colour=MUTED if paused else CREAM, align="centre")
        below = 51 + self.words(task or event["Task"], middle, 51, CREAM)
        for i in range(goal):
            self.part("pip_on" if i < count else "pip_off", middle - goal * 13 // 2 + 1 + i * 13, below - 1)

    def pointer(self, event, px_, py, meters):
        """px_ and py from the middle of the screen."""
        way = np.array([px_, py], float) / np.hypot(px_, py)
        half = np.array([self.w / 2 - 34, self.h / 2 - 34])
        x, y = np.array([self.w, self.h]) / 2 + way * min(half / np.maximum(0.001, np.abs(way)))
        colour = colour_of(event)
        self.part("stone_glow", x - 20, y - 20, tint=colour, alpha=0.7), self.part("pointer_stone", x - 8, y - 8, tint=colour)
        self.part(f"pointer_{round(np.arctan2(way[1], way[0]) / (2 * np.pi) * 16) % 16}", x - 20, y - 20)
        self.text(f"{meters} m", round(x - 30 * way[0]), round(y - 22 * way[1]) - 4, "Text", align="centre")

    def small_sign(self, title, line, rest, time, y):
        middle = self.w // 2
        self.part("lock_glow", middle - 45, y - 24, tint=(255, 162, 79), alpha=0.35 if rest else 0.7)
        self.loop("embers" if rest else "flame", middle - 22, y, time, rate=9), self.part("brazier", middle - 22, y)
        self.smear(middle, y + 42, font.measure(self.a.fonts, "Bold", title) + 100)
        self.text(title, middle, y + 51, colour=GOLD, align="centre"), self.words(line, middle, y + 66, CREAM)

    def seal(self, title, line, seals, broken, age, y):
        middle, since = self.w // 2, age - 0.8
        first, red = middle - seals * 29, (255, 70, 48)
        self.glow(middle, y + 84, (0, 0, 0), 0.8), self.glow(middle, y + 29, (0, 0, 0), 0.8)
        self.glow(middle, y + 29, red, 0.3 * age / 0.8 if since < 0 else 0.25 + 0.75 * np.exp(-since * 2.5))
        for i in range(seals):
            now, left = i == broken - 1, first + i * 58
            gone = i < broken - 1 or now and since >= 0
            if not gone or now:
                self.part("lock_glow", left - 16, y - 16, tint=red, alpha=(0.4 + 0.6 * age / 0.8 if since < 0 else np.exp(-since * 1.8)) if now else 0.28)
            self.part("lock", left, y), self.part("lock_broken" if gone else "lock_seal", left, y)
            if now:
                self.part("lock_light", left, y, alpha=age / 0.8 if since < 0 else np.exp(-since * 1.5))
        if 0 <= since < 1:
            for i in range(5):
                a = i * 1.26 - 2.2
                self.part(f"wax_{i}", first + (broken - 0.5) * 58 - 7 + np.cos(a) * (8 + 110 * since), y + 22 + np.sin(a) * (8 + 90 * since) + 190 * since ** 2, alpha=1.6 * (1 - since))
        if since > -0.1:
            self.name(title, middle, y + 70, (255, 128, 104)), self.words(line, middle, y + 118, CREAM)


EVENTS = {r["Id"]: r for r in json.loads((REPO / "Content/Data/Events.json").read_text(encoding="utf-8-sig"))}


def colour_of(event):
    return tuple(int(c) for c in hud.to_srgb_ints(event["Color"]))


def bright(colour):
    return tuple(int(0.6 * c + 102) for c in colour)


def night_sheet(atlas, pictures, out):
    """What the HUD says about the open world, each cut out of a whole screen at its real size."""
    wager, grave, moon, gallows = (EVENTS[i] for i in ("Wager", "YourGrave", "RedMoon", "Gallows"))
    top = 540 // 4
    cards = [lambda s: s.moment(wager, 0.55, top - 40), lambda s: (s.clock(gallows, 47, 1.0), s.pointer(gallows, 300, -210, 38)),
             lambda s: s.clock(wager, 31, 2.0, "Kill 8 without a wound.", count=5, goal=8), lambda s: (s.clock(grave, 62, 1.0, paused=True), s.pointer(grave, -400, 20, 112)),
             lambda s: s.moment(moon, 1.1, top - 40), lambda s: s.ending(gallows, True, "You cut the rope. Whoever that is, they fight for you until you rest.", 0.5, top - 40),
             lambda s: s.ending(wager, False, "The skull laughs, and everything near it grows stronger.", 0.5, top - 40), lambda s: s.small_sign("The burnt camp", "The watchfire burns.", False, 0.7, top - 40),
             lambda s: s.small_sign("You have rested", "So have they.", True, 0.7, top - 40), lambda s: s.seal("Far away a seal breaks", "3 still hold.", 4, 1, 0.66, top - 40),
             lambda s: s.seal("Far away a seal breaks", "2 still hold.", 4, 2, 1.15, top - 40), lambda s: (s.glow(s.w // 2, top + 23, (0, 0, 0), 0.8), s.name("The drowned fields", s.w // 2, top, CREAM))]
    w, h = 960, 520
    sheet = Image.new("RGB", (w * 3, h * 4))
    for i, draw in enumerate(cards):
        screen = Screen(atlas, pictures[i % len(pictures)], 2)
        draw(screen)
        side = 960 if i == 1 else 0 if i == 3 else 480
        sheet.paste(Image.fromarray(screen.c[..., :3]).crop((side, 0, side + w, h)), (i % 3 * w, i // 3 * h))
    sheet.save(out / "hud_night.jpg", quality=90)


CLASS_OF = {"Mage": ("Mana", 118, 166, 18), "Warrior": ("Fury", 104, 206, 24), "Guardian": ("Resolve", 104, 196, 14), "Assassin": ("Energy", 130, 152, 22)}
STATES = [dict(health=1.0, pool=1.0, xp=0.62, flasks=(5, 3)), dict(health=0.55, trail=0.74, pool=0.5, xp=0.3, cooling=0.5, since_hurt=0.16, flasks=(2, 0), drunk=0.4),
          dict(health=0.16, pool=0.12, xp=0.85, flasks=(0, 1)), dict(health=0.34, pool=0.0, xp=0.05, flasks=(0, 0))]


def state_of(hero, column, **more):
    kind, most, hp, cost = CLASS_OF[hero]
    return dict(hero=hero, kind=kind, most=most, hp=hp, cost=cost, level=(7, 4, 12, 2)[column], gold=("12,540", "1,285", "28", "0")[column], time=0.9 + column * 1.37, **STATES[column]) | more


def clean(picture):
    """The HUD of the old pictures is painted over with what lies next to it."""
    a = np.asarray(picture.convert("RGB")).copy()
    for x0, y0, x1, y1, dx, dy in ((0, 10, 620, 125, 0, 130), (760, 895, 1160, 1078, -400, 0), (700, 40, 1230, 84, 0, 50)):
        a[y0:y1, x0:x1] = a[y0 + dy:y1 + dy, x0 + dx:x1 + dx].copy()
    return Image.fromarray(a)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pictures", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "preview")
    parser.add_argument("--classes", action="store_true", help="only the sheet of all classes and states")
    args = parser.parse_args()
    atlas = mockup.Atlas()
    pictures = [clean(Image.open(p)) for folder in args.pictures for p in sorted(folder.glob("[0-9]*.png")) if Image.open(p).size == (1920, 1080)]
    args.out.mkdir(parents=True, exist_ok=True)

    oaths = [dict(oath="NoRetreat", state="Kept", fervour=3, kept=2, words=0), dict(oath="StrongestFirst", state="Warning", fervour=1.6, danger=0.8), dict(oath="NoHealing", state="Broken"), dict(oath="NoRest", state="Waiting", words=0.6)]
    w, h = 640, 330
    sheet = Image.new("RGB", (w * 4, h * 4))
    for row, hero in enumerate(CLASS_OF):
        for column in range(4):
            screen = Screen(atlas, pictures[(row + column) % len(pictures)], 2)
            screen.player(state_of(hero, column, **(oaths[column] if hero == "Warrior" else {})))
            sheet.paste(Image.fromarray(screen.c[..., :3]).crop((0, 0, w, h)), (column * w, row * h))
    sheet.save(args.out / "hud_classes.jpg", quality=92)
    if args.classes:
        return
    night_sheet(atlas, pictures, args.out)
    for name, hero, size, k in (("1080", "Warrior", (1920, 1080), 2), ("1440", "Mage", (2560, 1440), 3)):
        screen = Screen(atlas, pictures[-1].resize(size, Image.LANCZOS), k)
        for kind, x, y, share, trail in (("foe", 0.26, 0.48, 0.6, 0.8), ("elite", 0.46, 0.28, 0.35, 0.35), ("foe", 0.70, 0.47, 0.2, 0.5)):
            screen.foe(kind, int(screen.w * x), int(screen.h * y), share, trail)
        nx, ny = int(screen.w * 0.5), int(screen.h * 0.4)
        screen.part("splat", nx - 30, ny - 23)
        screen.text("67", nx, ny - 16, "Title", GOLD, "centre"), screen.text("23", nx + 50, ny, align="centre"), screen.text("-12", nx - 60, ny + 30, colour=RED, align="centre")
        more = dict(oath="NoRetreat", state="Kept", fervour=2.4, kept=2) if hero == "Warrior" else {}
        screen.player(state_of(hero, 1, **more)), screen.boss(1.0)
        screen.feed([("item_Gold_16", "Gold x42", GOLD), ("item_HealthPotion_16", "Flask of Red", GREEN)])
        text = "The Oathbroken still keep their watch."
        screen.smear(screen.w // 2, 86, font.measure(atlas.fonts, "Text", text) + 90)
        screen.text(text, screen.w // 2, 95, "Text", align="centre")
        hint = "Your weapon's own attack"
        wide = font.measure(atlas.fonts, "Bold", hint) + 20
        screen.smear(screen.w // 2, screen.h - 40, wide + 110)
        screen.key("mouse_right", screen.w // 2 - wide // 2 + 6, screen.h - 34), screen.text(hint, screen.w // 2 + wide // 2, screen.h - 31, align="right")
        Image.fromarray(screen.c[..., :3]).save(args.out / f"hud_{name}.jpg", quality=92)


if __name__ == "__main__":
    main()
