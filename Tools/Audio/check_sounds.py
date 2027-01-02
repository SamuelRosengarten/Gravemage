"""Measures and draws what build_sounds.py wrote, for those who cannot listen: levels, clipping, attack, loop seams, spectrograms.

    python Tools/Audio/check_sounds.py                 numbers for everything, problems last
    python Tools/Audio/check_sounds.py --draw Boss     also spectrogram sheets in Tools/Audio/preview (needs Pillow)
    python Tools/Audio/check_sounds.py --crowd         also plays whole fights through the rules of the game, see crowd.py

It also compares the cue names in Source/RPG/Audio with the table, in both directions, and looks for attacks without a voice and for
voices that are too much alike.
"""

import argparse
import json
import os
import re
import wave
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(variable, "1")

import numpy as np

from sound_table import AREAS, SOUNDS, SUDDEN
from studio import SR, integrated, k_weight, level_curve, loudest

HERE = Path(__file__).resolve().parent
CODE = HERE.parents[1] / "Source" / "RPG" / "Audio"
SPELLS = HERE.parents[1] / "Content" / "Data" / "Spells.json"
ENEMIES = HERE.parents[1] / "Content" / "Data" / "Enemies.json"
LIST = HERE.parents[1] / "Content" / "Data" / "Sounds.txt"
# Bosses that have their sounds before they have a row in Enemies.json.
PLANNED_BOSSES = {"HollowGrandfather"}

# Attacks that speak with the voice of their shape and element, on purpose: those sounds are made for them.
OLD_VOICES = {"ArcaneBolt", "Fireball", "FrostNova", "Blink", "ChainLightning", "VoidRift", "ArcaneShield", "MeteorStorm"}
# Their hits are fire, so they burn like fire.
OLD_HITS = OLD_VOICES | {"TyrantStride"}
# Cues that other features ask for by name, see URPGEventSubsystem::OnSoundCue.
ASKED_ELSEWHERE = {"Click", "Hover", "ItemPlace", "MenuOpen", "MenuClose"}
# Cues that have their sounds before any code asks for them: the lines are still missing in files of other owners
# (RPGMageCharacter::RewardDodge and RPGWandBeltComponent::Release).
PLANNED_CUES = {"PerfectDodge", "FinisherWand"}
# 0.9, cut before the C++ asks for them. Behind each group the file and line in Source/RPG where it belongs.
PLANNED_CUES |= {  # Those that are played by now stay here, it does no harm.
    "SigilGathered", "SigilLoosed",                 # Classes/RPGArtMage.cpp:95 AddSigil, :377 SendOut (now FinisherWand)
    "RageStage", "RageFull",                        # Classes/RPGArtWarrior.cpp:83 (now Heartbeat, FireCast)
    "Parry",                                        # Magic/RPGMeleeComponent.cpp:959 (now ArmorHit)
    "ShadowIn", "ShadowOut",                        # Classes/RPGArtAssassin.cpp:209 EnterShadow, :230 LeaveShadow
    "BellToll", "BellSecondToll", "BellKnell",      # Magic/RPGWandBeltComponent.cpp:129 (now SpotBell, BellringerToll)
    "ServantRaise", "ServantSend", "CorpseBurst",   # Classes/RPGArtSummoner.cpp:231, :374, :251; :315 is the tap, now SpotBell
    "ScytheReap", "ScytheReapBack", "ScytheGather", # Magic/RPGMeleeComponent.cpp:480, :429 (now SwingHeavy, FinisherGreatsword)
    "LifePaid", "ReapMark", "ReapHarvest",          # Classes/RPGArtReaper.cpp:187, :84 AddMark, :250
    "RangerDraw", "BowLoose", "BowHeavyShot",       # Classes/RPGArtRanger.cpp:143, Magic/RPGWandBeltComponent.cpp:130, Classes/RPGArtRanger.cpp:276
    "HawkDive",                                     # Classes/RPGArtRanger.cpp:315
    "FlaskThrow", "FlaskBreaks", "PuddleHiss",      # Magic/RPGWandBeltComponent.cpp:131 and Classes/RPGArtAlchemist.cpp:484, then :117 Pour
    "ArtReaction_Firedamp", "ArtReaction_LiveWater", "ArtReaction_BlackIce", "ArtReaction_Steam", "ArtReaction_Harvest",
    "ArtReaction_Fizz",                             # Classes/RPGArtAlchemist.cpp:257 Say, "ArtReaction_" + Reaction
    "ForgeHeat",                                    # Forge/SRPGForgePanel.cpp:768 Anvil.Begin
    "ForgeMiss",                                    # Forge/SRPGForgePanel.cpp:501, a blow with a poor score
    "ForgeStrikeOnePerfect", "ForgeStrikeTwoPerfect", "ForgeStrikeThreePerfect",  # Forge/SRPGForgePanel.cpp:501, score over 0.85
    "ForgeQuench_Water", "ForgeQuench_Blood", "ForgeQuench_Oil",  # Forge/SRPGForgePanel.cpp:518, "ForgeQuench_" + Finish
    "ForgeCurse", "ForgeRank",                      # Forge/SRPGForgePanel.cpp:519 when the result is cursed, :537 (now MergeSuccess)
    "WingsOpen", "WingTurn",                        # Loot/RPGInventoryComponent.cpp:196 and :208, UI/Shell/RPGShellComponent.cpp:553 TurnTo
    "ParchmentShow", "SlotSet",                     # UI/SRPGInventoryPanel.cpp:628, Forge/SRPGForgePanel.cpp:473
    "BonePoint", "WaxSealBreaks",                   # UI/Tree/SRPGUpgradeScreen.cpp:367, UI/Fire/SRPGArtScreen.cpp:89
    "BrookNear", "BrookFar",                        # Audio/RPGAudioSubsystem.cpp:1443, loops at places as UpdateQuiet holds them
    "WindMoor", "WindHeath", "AmbMeadowNight",      # beds for an AREAS line once the land has such places
    "StepGravel", "StepWet",                        # Audio/RPGAudioSubsystem.cpp:919, the ground under the hero
    "LamplighterFadeWindup", "NewlywedsThrowWindup",  # Enemies/RPGLamplighter.cpp:709, Enemies/RPGNewlywed.cpp:358
}
# The lands after the Red Courtyard have no sounds yet. The mixer knows their names and plays nothing.
LANDS = re.compile(r"Step(Grass|Snow|Mud)|BossRoar_(?!RedRevenant)|Amb(Wind|Night|Swamp|Hell|Machine)|Spot(Owl|Rumble|Machine)")
# Seconds until a sudden sound has to be there. The others may swell.
LATEST = 0.06
# Seconds of silence before what answers a blow or a key: nothing within 40 dB of the peak.
SILENT = 0.01
# How far from zero a loop may begin and end, in steps of 16 bit. Unreal warns above 100.
LOOP_ENDS = 90
# Average difference between two spectra in dB, below which two attacks would be mistaken for each other.
# Rhythm is not in it, so this only finds close relatives.
ALIKE = 2.0
# All imported sounds together. The editor packs them to about two thirds. Raised from 94 MB for the blows, the living world,
# the forge and the calm forest, and from 118 MB for the five new classes of 0.9.
BUDGET = 128e6
PACKED = 0.64


def read(path):
    with wave.open(str(path), "rb") as file:
        data = np.frombuffer(file.readframes(file.getnframes()), "<i2") / 32768
        return data.reshape(-1, file.getnchannels())


def seam(x):
    """The step from the last sample to the first against the largest ordinary steps of the loop. Below 1 it is one of them."""
    return np.abs(x[0] - x[-1]).max() / np.quantile(np.abs(np.diff(x, axis=0)).max(axis=1), 0.999)


def seam_jump(x):
    """How much the level changes across the seam, in dB, over a third of a second on each side."""
    n = min(SR // 3, len(x) // 3)
    level = lambda y: 10 * np.log10(np.mean(y ** 2) + 1e-12)
    return level(x[:n]) - level(x[-n:])


def silence(x):
    """Seconds until anything is heard at all."""
    level = np.abs(x).max(axis=1)
    return float(np.argmax(level > 0.01 * level.max())) / SR


def attack(x):
    """Seconds until the sound comes within 6 dB of its loudest moment."""
    curve = level_curve(x)
    return float(np.argmax(curve > curve.max() - 6) * 0.005)


def colour(x):
    """Weighted level in thirds of an octave from 60 Hz to 12 kHz, without the overall loudness."""
    power = np.abs(np.fft.rfft(k_weight(x.mean(axis=1)[:3 * SR]), 1 << 17)) ** 2
    edges = (60 * 2 ** (np.arange(24) / 3) * (1 << 17) / SR).astype(int)
    level = 10 * np.log10(np.add.reduceat(power, edges)[:-1] + 1e-12)
    level = np.maximum(level - level.max(), -40)
    return level - level.mean()


def centre(x):
    """Where the ear finds the middle of the sound, in Hz."""
    y = k_weight(x.mean(axis=1)[:10 * SR])
    power = np.abs(np.fft.rfft(y)) ** 2
    return float(np.exp(np.sum(power[1:] * np.log(np.fft.rfftfreq(len(y), 1 / SR)[1:])) / np.sum(power[1:])))


def measure(entry):
    path = HERE / "out" / f"{entry['file']}.wav"
    if not path.exists():
        return dict(entry, missing=True)
    x = read(path)
    flat = x[:, 0] if x.shape[1] == 1 else x
    return dict(entry, seconds=len(x) / SR, channels=x.shape[1], level=integrated(flat, True) if entry["loop"] else loudest(flat), peak=float(np.abs(x).max()),
                dc=float(np.abs(x.mean(axis=0)).max()), centre=centre(x), attack=attack(x), silence=silence(x), ends=float(max(np.abs(x[0]).max(), np.abs(x[-1]).max())),
                seam=float(seam(x)) if entry["loop"] else 0.0, jump=float(seam_jump(x)) if entry["loop"] else 0.0,
                width=float(np.std(x[:, 0] - x[:, 1]) / np.std(x)) if x.shape[1] == 2 else 0.0,
                colour=colour(x) if entry["file"].startswith("Wand") else None, size=path.stat().st_size)


def judge(sound):
    name = sound["file"]
    if sound["peak"] >= 0.98:
        yield f"{name} clips"
    if sound["dc"] > 0.01:
        yield f"{name} has a DC offset of {sound['dc']:.4f}"
    if sound["loop"] and sound["seam"] > 1:
        yield f"{name} clicks at its seam"
    if sound["loop"] and sound["ends"] * 32768 > LOOP_ENDS:
        yield f"{name} ends at {sound['ends'] * 32768:.0f} instead of a zero crossing"
    if sound["loop"] and abs(sound["jump"]) > 7:
        yield f"{name} changes its level by {sound['jump']:.0f} dB at its seam"
    if not sound["loop"] and sound["ends"] > 0.002:
        yield f"{name} starts or ends with a click"
    if sound["channels"] == 2 and sound["space"]:
        yield f"{name} is stereo but placed in the world"
    if SUDDEN.match(name) and not sound["loop"] and sound["attack"] > LATEST:
        yield f"{name} comes {sound['attack'] * 1000:.0f} ms late"
    if SUDDEN.match(name) and not sound["loop"] and sound["silence"] > SILENT:
        yield f"{name} begins with {sound['silence'] * 1000:.0f} ms of silence"


def spectrogram(x, width, height, size=2048):
    """Log frequency from 30 Hz to 18 kHz upwards, brightness over 80 dB."""
    mono = x.mean(axis=1)
    mono = np.concatenate([mono, np.zeros(max(0, size - len(mono)))])
    starts = np.linspace(0, len(mono) - size, width).astype(int)
    frames = np.abs(np.fft.rfft(mono[starts[:, None] + np.arange(size)] * np.hanning(size), axis=1))
    bins = np.geomspace(30, 18000, height + 1) * size / SR
    rows = []
    for low, high in zip(bins[:-1], bins[1:]):
        a, b = int(low), max(int(low) + 1, int(np.ceil(high)))
        rows.append(frames[:, a:b].max(axis=1))
    level = 20 * np.log10(np.array(rows[::-1]) + 1e-9)
    return np.clip((level - level.max() + 80) / 80, 0, 1)


def draw(path, items, columns, width, height):
    from PIL import Image, ImageDraw
    rows = -(-len(items) // columns)
    wave_height = height // 3
    sheet = Image.new("RGB", (columns * (width + 8), rows * (height + wave_height + 24)), (12, 12, 16))
    pen = ImageDraw.Draw(sheet)
    for index, (name, x) in enumerate(items):
        left, top = (index % columns) * (width + 8), (index // columns) * (height + wave_height + 24)
        v = spectrogram(x, width, height)
        rgb = np.stack([np.clip(v * 1.6, 0, 1), np.clip(v * 1.8 - 0.6, 0, 1), np.clip(0.25 * np.sin(v * 3.1) + np.clip(v * 3 - 2, 0, 1), 0, 1)], axis=2)
        sheet.paste(Image.fromarray((rgb * 255).astype(np.uint8)), (left, top + 16))
        pen.text((left + 2, top + 2), f"{name}  {len(x) / SR:.2f} s", fill=(230, 220, 200))
        mono = x.mean(axis=1)
        edges = np.linspace(0, len(mono), width + 1).astype(int)
        base = top + 16 + height + wave_height // 2
        for column in range(width):
            part = mono[edges[column]:max(edges[column] + 1, edges[column + 1])]
            pen.line((left + column, base - part.max() * wave_height / 2, left + column, base - part.min() * wave_height / 2), fill=(120, 170, 220))
    sheet.save(path)


def asked_by_data(used):
    """Cues that the code puts together: what an area names, the voices of the enemies, and a boss's own version of a common sound."""
    rows = json.loads(ENEMIES.read_text(encoding="utf-8"))
    foes = {row["Id"] for row in rows} | {row.get("VisualId", row["Id"]) for row in rows} | PLANNED_BOSSES
    asked = {foe + moment for foe in foes for moment in ("Voice", "Step", "Windup", "Attack", "Shot", "Hurt", "Death")}
    asked |= {f"{cue}_{foe}" for cue in used for foe in foes}
    for area in AREAS.values():
        asked |= set(area.get("beds", {})) | set(area.get("spots", [])) | {area[key] for key in ("step", "fire", "music", "bossmusic") if key in area}
    return asked


def compare_names():
    """The code names cues with Cue("Name") or, for families such as Pickup + rarity, with JoinCue("Pickup", ...). The mixer loads
    what Content/Data/Sounds.txt lists."""
    used, families, known = set(), set(), set()
    for path in CODE.glob("*.cpp"):
        text = path.read_text(encoding="utf-8")
        used |= set(re.findall(r'\bCue\("([A-Za-z_]+)"\)', text))
        families |= set(re.findall(r'\bJoinCue\("([A-Za-z_]+)"', text))
        block = re.search(r"Names\[\] = \{(.*?)\};", text, re.S)
        known |= set(re.findall(r'"([A-Za-z_]+)"', block.group(1))) if block else set()
    # The other features ask through the event subsystem.
    for path in CODE.parent.rglob("*.cpp"):
        for call in re.findall(r"\b(?:PlayCue(?:At)?|RPGArt::Cue)\(([^;]*)\);", path.read_text(encoding="utf-8")):
            # Not the ends of names that are put together, as in Id + TEXT("Voice").
            used |= set(re.findall(r'(?<!\+ )TEXT\("([A-Za-z_]+)"\)', call))
        # Or through a table of cues, such as the notes of the Choir.
        for table in re.findall(r"\w*Cues\[\w*\] = \{(.*?)\};", path.read_text(encoding="utf-8")):
            used |= set(re.findall(r'TEXT\("([A-Za-z0-9_]+)"\)', table))
    cues = set(SOUNDS)
    listed = {line.split()[0] for line in LIST.read_text(encoding="utf-8").splitlines() if line and not line.startswith("area ")}
    wanted = {name for name in used | known if not LANDS.fullmatch(name) and not LANDS.match(name)}
    data = asked_by_data(used)
    problems = [f"the game asks for {name}, which has no sound" for name in sorted(wanted - cues)]
    problems += [f"{name} is missing in Sounds.txt, run build_sounds.py" for name in sorted(cues - listed)]
    problems += [f"an area asks for {name}, which has no sound" for area in AREAS.values()
                 for name in [*area.get("beds", {}), *area.get("spots", []), *(area[key] for key in ("step", "fire", "music", "bossmusic") if key in area)] if name not in cues]
    problems += [f"no sound starts with {family}" for family in sorted(families) if not any(cue.startswith(family) for cue in cues)]
    return problems + [f"nothing in the code plays {cue}" for cue in sorted(cues - used - ASKED_ELSEWHERE - PLANNED_CUES - data) if not cue.startswith(tuple(families) or "?")]


def wand_voices():
    """Every attack needs something to say when it is cast and when it hits, and no voice may name an attack that does not exist."""
    attacks = {row["Id"] for row in json.loads(SPELLS.read_text(encoding="utf-8"))}
    voices = defaultdict(set)
    for cue in SOUNDS:
        part = re.fullmatch(r"Wand(Gather|Cast|Fly|Erupt|End|Hit)_(\w+)", cue)
        if part:
            voices[part[1]].add(part[2])
    problems = [f"Wand{part}_{name} names an attack that does not exist" for part, names in voices.items() for name in names - attacks]
    problems += [f"{name} has no voice when it is cast" for name in attacks - OLD_VOICES - voices["Gather"] - voices["Cast"]]
    return problems + [f"{name} has no voice when it hits" for name in attacks - OLD_HITS - voices["Hit"]]


def compare_voices(measured):
    """The attacks that sound most alike, among all casts and among all hits."""
    problems = []
    for family in ("WandCast_", "WandHit_", "WandErupt_"):
        voices = defaultdict(list)
        for sound in measured:
            if sound["cue"].startswith(family):
                voices[sound["cue"]].append(sound["colour"])
        means = {name: np.mean(colours, axis=0) for name, colours in voices.items()}
        pairs = sorted((np.abs(a - b).mean(), left, right) for left, a in means.items() for right, b in means.items() if left < right)
        print(f"most alike among {family}: " + ", ".join(f"{left[len(family):]} and {right[len(family):]} {gap:.1f} dB" for gap, left, right in pairs[:3]))
        problems += [f"{left} and {right} sound alike" for gap, left, right in pairs if gap < ALIKE]
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--draw", help="comma separated beginnings of names to draw")
    parser.add_argument("--crowd", action="store_true", help="play whole fights through the rules of the game and measure the sum")
    options = parser.parse_args()
    manifest = json.loads((HERE / "out" / "manifest.json").read_text(encoding="utf-8"))
    with ProcessPoolExecutor(4) as pool:
        measured = list(pool.map(measure, manifest, chunksize=8))

    problems = [f"{sound['file']}.wav is missing" for sound in measured if "missing" in sound]
    measured = [sound for sound in measured if "missing" not in sound]
    groups = defaultdict(list)
    for sound in measured:
        groups[sound["group"]].append(sound)
        note = f"  seam {sound['seam']:.2f}, {sound['jump']:+.1f} dB" if sound["loop"] else f"  attack {sound['attack'] * 1000:4.0f} ms"
        stereo = f"  width {sound['width']:.2f}" if sound["channels"] == 2 else ""
        print(f"{sound['file']:28} {sound['seconds']:7.2f} s {sound['channels']} ch  {sound['level']:6.1f} LUFS  peak {20 * np.log10(sound['peak']):5.1f} dB  centre {sound['centre']:5.0f} Hz{note}{stereo}")
        problems += judge(sound)

    print("\nBy group             files   quietest   average   loudest LUFS   highest peak")
    for group, entries in sorted(groups.items()):
        levels = [sound["level"] for sound in entries]
        print(f"{group:20} {len(entries):5} {min(levels):10.1f} {np.mean(levels):9.1f} {max(levels):9.1f} {20 * np.log10(max(sound['peak'] for sound in entries)):19.1f} dB")
    size = sum(sound["size"] for sound in measured)
    print(f"\n{size / 1e6:.1f} MB as WAV, about {size * PACKED / 1e6:.0f} MB imported")
    if size * PACKED > BUDGET:
        problems.append("the sounds are over their budget")

    if options.draw:
        chosen = [(sound["file"], read(HERE / "out" / f"{sound['file']}.wav")) for sound in measured if sound["file"].startswith(tuple(options.draw.split(",")))]
        loops = {sound["file"] for sound in measured if sound["loop"]}
        (HERE / "preview").mkdir(exist_ok=True)
        for page in range(0, len(chosen), 30):
            draw(HERE / "preview" / f"sheet_{page // 30 + 1}.png", chosen[page:page + 30], 6, 250, 120)
        seams = [(f"{name}: end into start", np.vstack([x[-SR:], x[:SR]])) for name, x in chosen if name in loops]
        if seams:
            draw(HERE / "preview" / "seams.png", seams, 3, 480, 130)

    problems += compare_voices(measured) + compare_names() + wand_voices()
    if options.crowd:
        import crowd
        problems += crowd.check(manifest, lambda name: read(HERE / "out" / f"{name}.wav"))
    print("\n".join(["", *problems]) if problems else "\nNo problems.")


if __name__ == "__main__":
    main()
