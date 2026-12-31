"""Plays whole fights without a game and measures the sum. Used by check_sounds.py --crowd.

It follows the rules that the game uses, read from where they stand: intervals, voices, headroom and crowd damping from
RPGAudioMixer.cpp, groups, distances and priorities from mix_rules.py. The rest is an estimate of the engine: equal power panning,
40 dB of fall-off up to the edge of hearing, and no reverb or limiter behind it.
"""

import re
from collections import defaultdict
from pathlib import Path

import numpy as np

from mix_rules import GROUPS, PRIORITIES, SPACES
from studio import SR, block_loudness, integrated, samples

MIXER = Path(__file__).parents[2] / "Source" / "RPG" / "Audio" / "RPGAudioMixer.cpp"
MUSIC_VOLUME = 0.7
OPEN = {}


def rules():
    code = MIXER.read_text(encoding="utf-8")
    numbers = {name: float(value) for name, value in re.findall(r"constexpr \w+ (\w+) = ([\d.]+)f?;", code)}
    tunings = {name: tuple(map(float, values)) for name, *values in re.findall(r'\{ "(\w+)", ([\d.]+)f, ([\d.]+)f, ([\d.]+)f \}', code)}
    default = tuple(map(float, re.search(r'FTuning\{ "", ([\d.]+)f, ([\d.]+)f, ([\d.]+)f \}', code).groups()))
    return numbers, tunings, default


class Fight:
    """Collects what the game would ask for, in order, and then plays it by the rules."""

    def __init__(self, seconds, manifest, sounds, seed=7):
        self.rng = np.random.default_rng(seed)
        self.seconds, self.load = seconds, sounds
        self.cues = defaultdict(list)
        for entry in manifest:
            self.cues[entry["cue"]].append(entry)
        self.requests, self.loops = [], []
        self.numbers, self.tunings, self.default = rules()

    def sound(self, name):
        if name not in OPEN:
            OPEN[name] = self.load(name)
        return OPEN[name]

    def play(self, at, cue, place=(0.0, 0.0), volume=1.0, pitch=1.0):
        self.requests.append((at, len(self.requests), cue, place, volume, pitch))

    def hold(self, cue, start=0.0, end=None, level=1.0, place=None, pitch=1.0):
        self.loops.append((cue, start, end or self.seconds, level, place, pitch))

    def heard(self, entry, place):
        """Left and right gain at a place around the player, in cm. +y is right."""
        if not entry["space"]:
            return 1.0, 1.0
        x, y = place[0] + 260.0, place[1]
        distance = float(np.hypot(x, y))
        radius, falloff = SPACES[entry["space"]]
        beyond = (distance - radius) / falloff
        if beyond >= 1:
            return 0.0, 0.0
        gain = 10 ** (-40 * max(0.0, beyond) / 20)
        side = (y / max(distance, 1.0) + 1) * np.pi / 4
        return gain * np.cos(side), gain * np.sin(side)

    def render(self):
        """Returns effects, music, the number of voices over time and what was refused."""
        n = samples(self.seconds)
        effects, music = np.zeros((n, 2)), np.zeros((n, 2))
        voices, ready, refused = [], {}, defaultdict(int)
        counts = np.zeros(n)
        numbers = self.numbers
        for at, _, cue, place, volume, pitch in sorted(self.requests):
            if cue not in self.cues:
                raise KeyError(f"{cue} is not in the manifest")
            interval, pitch_spread, volume_spread = self.tunings.get(cue, self.default)
            entry = self.cues[cue][self.rng.integers(len(self.cues[cue]))]
            group = entry["group"]
            priority = PRIORITIES.get(group, 1.0)
            alive = [voice for voice in voices if voice["end"] > at]
            if at < ready.get(cue, -1):
                refused["interval"] += 1
                continue
            if len(alive) >= numbers["MaxVoices"] and priority < numbers["ImportantPriority"]:
                refused["voices"] += 1
                continue
            ready[cue] = at + interval
            fresh = sum(at - voice["start"] < numbers["CrowdSeconds"] for voice in alive) if priority < numbers["SoloPriority"] else 0
            gain = numbers["Headroom"] * volume * (1 - self.rng.uniform(0, volume_spread)) / np.sqrt(1 + numbers["CrowdDamping"] * fresh)
            pitch = pitch * (1 + self.rng.uniform(-pitch_spread, pitch_spread))
            source = self.sound(entry["file"])
            length = int(len(source) / pitch)
            voice = dict(start=at, end=at + length / SR, group=group, gain=gain, entry=entry, pitch=pitch, distance=np.hypot(*place), place=place)
            limit, rule = GROUPS[group]
            same = [other for other in alive if other["group"] == group]
            if len(same) >= limit:
                refused["group"] += 1
                if rule == "PREVENT_NEW":
                    continue
                # The new one may be the farthest itself. Then it is the one that goes.
                worst = min(same + [voice], key=lambda v: (-v["distance"], v["start"])) if "FARTHEST" in rule else min(same, key=lambda v: v["start"])
                if worst is voice:
                    continue
                worst["end"] = min(worst["end"], at + 0.04)
            voices.append(voice)

        for voice in voices:
            source = self.sound(voice["entry"]["file"])
            begin, count = samples(voice["start"]) if voice["start"] > 0 else 0, int(round((voice["end"] - voice["start"]) * SR))
            count = min(count, n - begin)
            if count <= 0:
                continue
            spots = np.arange(count) * voice["pitch"]
            left, right = self.heard(voice["entry"], voice["place"])
            whole = count >= int(len(source) / voice["pitch"]) - 2
            fade = np.ones(count)
            if not whole:
                fade[-min(count, 1764):] = np.linspace(1, 0, min(count, 1764))
            for side, gain in enumerate((left, right)):
                channel = source[:, side % source.shape[1]]
                effects[begin:begin + count, side] += np.interp(spots, np.arange(len(source)), channel) * fade * voice["gain"] * gain
            counts[begin:begin + count] += 1

        duck = self.ducking(counts)
        for cue, start, end, level, place, pitch in self.loops:
            entry = self.cues[cue][0]
            source = self.sound(entry["file"])
            begin, stop = int(start * SR), min(n, int(end * SR))
            t = np.arange(stop - begin)
            spots = (t * pitch) % len(source)
            fade = np.minimum(1, np.minimum(t, stop - begin - t) / (0.08 * SR)) if place is not None or start > 0 else 1.0
            bus = numbers["Headroom"] * np.sin(level * np.pi / 2)
            gains = self.heard(entry, place) if place is not None else (1.0, 1.0)
            for side in range(2):
                part = np.interp(spots, np.arange(len(source)), source[:, side % source.shape[1]]) * fade * bus * gains[side]
                if entry["sound_class"] == "Music":
                    music[begin:stop, side] += part * MUSIC_VOLUME * duck[begin:stop]
                else:
                    effects[begin:stop, side] += part
        return effects, music, counts, dict(refused)

    def ducking(self, counts):
        """The music's level, as URPGAudioMixer::Update moves it 60 times a second."""
        low, high, busy = self.numbers["BusyVoices"], self.numbers["MaxVoices"], self.numbers["BusyMusic"]
        step = SR // 60
        level, out = 1.0, []
        for count in counts[::step]:
            wanted = np.interp(count, (low, high), (1.0, busy))
            level += (wanted - level) * min(1.0, (9.0 if wanted < level else 1.3) / 60)
            out.append(level)
        return np.interp(np.arange(len(counts)), np.arange(len(out)) * step, out)


def ring(rng, near=120, far=700):
    angle, distance = rng.uniform(0, 2 * np.pi), rng.uniform(near, far)
    return float(np.cos(angle) * distance), float(np.sin(angle) * distance)


def place_sounds(fight):
    fight.hold("AmbCourtyard", level=0.45)
    fight.hold("MusicBoss")
    for place in ((420.0, -500.0), (300.0, 620.0)):
        fight.hold("FireLoop", place=place)


def death(fight, at, hit, volume=0.9):
    """HandleDamage and HandleKill for a knight or an archer."""
    place = ring(fight.rng)
    fight.play(at, hit, place, volume)
    if fight.rng.random() < 0.6:
        fight.play(at, "ArmorHit", place, 0.7)
        fight.play(at, "FleshHit", place, 0.42)
        cry = "KnightDeath"
    else:
        fight.play(at, "BoneCrack", place, 0.42)
        fight.play(at, "FleshHit", place, 0.35)
        cry = "ArcherDeath"
    fight.play(at, "GoreBurst", place)
    fight.play(at, "BoneCrack", place)
    fight.play(at, cry, place)
    for _ in range(5):
        fight.play(at + fight.rng.uniform(0.5, 2.6), "BloodDrip", place)


def thirty_at_once(fight):
    place_sounds(fight)
    fight.play(1.0, "WandCast_GraspingRoots", (200, 0), 1.0, 0.84)
    fight.play(1.0, "WandWeight", volume=0.9)
    fight.play(1.04, "FrostNova", (0, 0), 0.75, 0.88)
    for _ in range(30):
        death(fight, 1.05, "HitFrost", 0.8)


def thirty_in_a_second(fight):
    place_sounds(fight)
    fight.play(0.7, "WandGather_CrimsonOath", (0, 0), 1.0, 0.84)
    fight.play(0.9, "WandWeight", volume=0.9)
    fight.hold("WandFly_CrimsonOath", 0.9, 1.6, place=(300.0, 100.0), pitch=0.84)
    for step in range(6):
        fight.play(0.9 + 0.13 * step, "WandErupt_CrimsonOath", (240.0 * step, 40.0 * step), 1.0, 0.84)
    for _ in range(30):
        death(fight, 1.0 + fight.rng.uniform(0, 1), "WandHit_CrimsonOath")


def nails(fight):
    """The fastest wand of the courtyard into a group, for as long as the key is held."""
    place_sounds(fight)
    for cast in range(5):
        at = 0.3 + cast
        fight.play(at, "WandCast_NailSpray")
        fight.hold("WandFly_NailSpray", at, at + 0.29, place=(400.0, 0.0))
        for _ in range(7):
            place = (float(fight.rng.uniform(200, 700)), float(fight.rng.uniform(-150, 150)))
            fight.play(at + place[0] / 2700, "WandHit_NailSpray", place, 0.9)
            fight.play(at + place[0] / 2700, "ArmorHit", place, 0.45)
            fight.play(at + place[0] / 2700, "FleshHit", place, 0.3)


def open_vein(fight):
    place_sounds(fight)
    fight.play(0.5, "WandCast_BloodStream")
    fight.hold("WandFly_BloodStream", 0.5, 5.0, place=(0.0, 0.0))
    for tick in range(37):
        fight.play(0.5 + 0.12 * tick, "WandHit_BloodStream", (350.0, 60.0), 0.6)
    fight.play(5.0, "WandEnd_BloodStream")


def merge(fight):
    fight.hold("AmbCourtyard")
    fight.hold("MusicExplore")
    fight.play(1.0, "MergeCharge")
    fight.play(1.7, "MergeSuccess")
    fight.play(1.7, "ItemPlace")


FIGHTS = {"30 deaths in one frame": thirty_at_once, "30 deaths in one second": thirty_in_a_second, "nails, key held": nails, "Open Vein, key held": open_vein, "a merge at the table": merge}


def check(manifest, sounds):
    problems = []
    print("\nWhole fights                peak    clipped   effects: loudest 0.4 s   average   music under it   voices   refused")
    for name, script in FIGHTS.items():
        fight = Fight(6.0, manifest, sounds)
        script(fight)
        effects, music, counts, refused = fight.render()
        total = effects + music
        peak = np.abs(total).max()
        clipped = np.mean(np.abs(total).max(axis=1) > 1.0) * 100
        print(f"{name:25} {20 * np.log10(peak):6.1f} dB  {clipped:5.2f} %  {block_loudness(effects, hop=0.05).max():19.1f} LUFS  {integrated(effects):7.1f}  {integrated(music):12.1f}  {int(counts.max()):9}   {refused}")
        if peak > 1.0:
            problems.append(f"{name}: the mix passes full scale by {20 * np.log10(peak):.1f} dB")
    return problems
