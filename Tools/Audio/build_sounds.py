"""Cuts every sound of the game out of recordings, following sound_table.py, into Tools/Audio/out with a manifest for import_audio.py.

    python Tools/Audio/fetch_recordings.py                once: gets the recordings (about 1 GB)
    python Tools/Audio/build_sounds.py                    everything, six files at a time, about a minute
    python Tools/Audio/build_sounds.py --only Boss,Step   names that start with these
    python Tools/Audio/build_sounds.py --candidates       writes every candidate for a listening test instead, see below
    python Tools/Audio/build_sounds.py --credits          only rewrites CREDITS.md and Credits.txt and Sounds.txt in Content/Data

Candidates go to <recordings>/../candidates/<Sound>/a.wav, b.wav and so on, all takes of one candidate in a row, with an index.md.
To put another candidate into the game, change the letter behind pick in sound_table.py and build again.

The same table always gives the same files. check_sounds.py measures them.
"""

import argparse
import json
import os
import re
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

# One thread per process, set before numpy starts its own.
for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(variable, "1")

import numpy as np

import studio
from sound_table import AREAS, SOUNDS, SUDDEN
from studio import SR, close_loop, fade, filt, find_repeat, integrated, loudest, master, meet_at_zero, mix, mono, open_recording, repitch, ring_over, samples, slide, start_at_attack, takes

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
RECORDINGS = json.loads((HERE / "recordings.json").read_text(encoding="utf-8"))
LIBRARY = Path(os.environ.get("GRAVEMAGE_RECORDINGS", "D:/GravemageAudio/downloads"))
studio.DECODED = LIBRARY.parent / "decoded"
LAYER = re.compile(r"(?P<key>[a-z0-9-]+?)(?:#(?P<take>\d+)|@(?P<start>[\d.]+)(?:\+(?P<length>[\d.]+))?)?$")


def write(path, x):
    """16 bit with a trace of dither, so that quiet tails fade into noise and not into steps."""
    rng = np.random.default_rng(16)
    data = np.clip(np.round(x * 32767 + rng.uniform(-0.5, 0.5, x.shape) + rng.uniform(-0.5, 0.5, x.shape)), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1 if x.ndim == 1 else 2)
        file.setsampwidth(2)
        file.setframerate(SR)
        file.writeframes(data.tobytes())


def parse(layer):
    first, *words = layer.split()
    found = LAYER.match(first)
    if not found or found["key"] not in RECORDINGS:
        raise ValueError(f"unknown recording in '{layer}'")
    treatment = dict(g=0.0, p=1.0, d=0.0, h=None, l=None, f=None, i=None, s=None, t=None, rev=False)
    for word in words:
        if word == "rev":
            treatment["rev"] = True
        elif word[0] in treatment:
            treatment[word[0]] = float(word[1:])
        else:
            raise ValueError(f"unknown treatment '{word}' in '{layer}'")
    return found, treatment


def cut(layer, stereo, sudden=False):
    """One layer, treated and brought to a common loudness. Returns (signal, gain, delay)."""
    found, do = parse(layer)
    source = open_recording(LIBRARY / RECORDINGS[found["key"]]["file"])
    if found["start"]:
        start = float(found["start"])
        x = source[int(start * SR):int((start + float(found["length"])) * SR) if found["length"] else None]
    else:
        alone = takes(source)
        number = int(found["take"] or 1) - 1
        if number >= len(alone):
            raise ValueError(f"'{layer}': only {len(alone)} sounds stand alone in that recording")
        start, end = alone[number]
        x = source[int(start * SR):int(end * SR)]
    if len(x) < samples(0.02):
        raise ValueError(f"'{layer}' lies behind the end of the recording")
    x = np.array(x if stereo else mono(x), float)
    stages = [("high", do["h"], 0.7)] * bool(do["h"]) + [("low", do["l"], 0.7)] * bool(do["l"])
    x = repitch(filt(x, *stages), do["p"])
    if do["s"]:
        x = slide(x, do["s"])
    if do["rev"]:
        x = x[::-1]
    if sudden and not do["i"]:
        x = start_at_attack(x)
    x = fade(x, do["i"] or 0.0015, do["f"] or 0.02)
    return x * 10 ** ((-18 - loudest(x)) / 20), 10 ** (do["g"] / 20), do["d"]


def assemble(take, spec, sudden=False):
    """One take before mastering."""
    layers = [layer.strip() for layer in take.split("|")]
    if spec["wrap"]:
        n = samples(spec["wrap"])
        out = np.zeros(n)
        for x, gain, delay in (cut(layer, False) for layer in layers):
            np.add.at(out, (samples(delay) * (delay > 0) + np.arange(len(x))) % n, x * gain)
        return out
    if spec["loop"] == "repeat":
        found, do = parse(layers[0])
        source = open_recording(LIBRARY / RECORDINGS[found["key"]]["file"])
        start = float(found["start"])
        length, alike = find_repeat(source, start, float(found["length"]))
        x = np.array(source[int(start * SR):int((start + length + 2) * SR)], float)
        return ring_over(x, length, do["t"]) if do["t"] else close_loop(x, length, 0.25)
    x = mix([cut(layer, spec["stereo"], sudden) for layer in layers])
    if spec["loop"]:
        # The fades of the layers would leave a hole in the seam.
        edge = samples(0.03)
        return close_loop(x[edge:len(x) - edge], spec["loop"], 0.4 if spec["loop"] < 3 else 1.5)
    return x


def finish(name, take):
    spec = SOUNDS[name]
    loop = bool(spec["loop"] or spec["wrap"])
    raw = assemble(take, spec, bool(SUDDEN.match(name)))
    x = master(raw / np.max(np.abs(raw)), spec["loudness"], loop, music=loop)
    return meet_at_zero(x, 0.9 if spec["loop"] == "repeat" else None) if loop else x


def files(name):
    """(file name, take) of what the game gets."""
    spec = SOUNDS[name]
    chosen = [take for letter in spec["pick"] for take in spec["candidates"][letter]][:9]
    return [(name if len(chosen) == 1 else f"{name}_{index + 1:02d}", take) for index, take in enumerate(chosen)]


def make(job):
    kind, name, arguments = job
    step_aside()
    spec = SOUNDS[name]
    loop = bool(spec["loop"] or spec["wrap"])
    try:
        if kind == "game":
            file_name, take = arguments
            x = finish(name, take)
            write(OUT / f"{file_name}.wav", x)
            level = integrated(x, True) if loop else loudest(x)
            return f"{file_name:28} {len(x) / SR:7.2f} s  {level:6.1f} LUFS  peak {20 * np.log10(np.max(np.abs(x))):5.1f} dB"
        letter, folder = arguments
        parts = []
        for take in spec["candidates"][letter]:
            x = finish(name, take)
            if loop:
                # Heard once round the corner, because the seam matters most.
                x = np.concatenate([x, x[:samples(8.0)]]) if spec["loop"] and len(x) > samples(20) else np.concatenate([x] * max(2, int(6 * SR / len(x))))
                x = fade(x, 0.01, 0.5)
            parts += [x, np.zeros((samples(0.6),) + x.shape[1:])]
        x = np.concatenate(parts[:-1])
        path = Path(folder) / name / f"{letter}.wav"
        path.parent.mkdir(parents=True, exist_ok=True)
        # All candidates are judged at the same comfortable level.
        write(path, x * min(1.0, 0.89 / np.max(np.abs(x))) if loop else x * 0.89 / np.max(np.abs(x)))
        return f"candidate {name} {letter}: {len(spec['candidates'][letter])} takes, {len(x) / SR:.1f} s"
    except Exception as error:
        return f"PROBLEM {name} {arguments}: {error}"


def step_aside():
    """The game and everything else on the PC go first."""
    if os.name == "nt":
        import ctypes
        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetPriorityClass(ctypes.c_void_p(kernel.GetCurrentProcess()), 0x4000)


def sources(chosen):
    """Keys of the recordings in some takes, in order."""
    return list(dict.fromkeys(parse(layer.strip())[0]["key"] for take in chosen for layer in take.split("|")))


def credit(key):
    entry = RECORDINGS[key]
    return f"\"{entry['title']}\" by {entry['author']} ({entry['collection']}), {entry['licence']}, {entry['page']}"


def write_index(folder):
    lines = ["# Candidates for the sounds of the game", "",
             "Every letter is another idea for the same sound. When a file holds several takes in a row, the game plays one of them each time.",
             "Loops are written with their seam in the file.", "",
             "Files that contain Sonniss GDC recordings must not be given to any service that trains AI on what it receives.", ""]
    for name, spec in SOUNDS.items():
        lines += [f"## {name}", "", f"- When: {spec['when']}", f"- Should feel like: {spec['feel']}"]
        lines += [f"- {letter}.wav: " + "; ".join(credit(key) for key in sources(options)) for letter, options in spec["candidates"].items()] + [""]
    (Path(folder) / "index.md").write_text("\n".join(lines), encoding="utf-8")


def area_line(zone, area):
    words = ["area", zone] + [f"bed={cue}:{level:g}" for cue, level in area.get("beds", {}).items()]
    words += [f"spot={cue}" for cue in area.get("spots", [])]
    words += [f"{key}={area[key]}" for key in ("step", "fire", "music", "bossmusic") if key in area]
    return " ".join(words)


def write_counts():
    """Tells the game which sounds there are and how many takes each has, so that leftovers of an earlier choice stay silent,
    and what each area sounds like."""
    lines = [f"{name} {len(files(name))}" + (f" {spec['every']:g}" if spec["every"] else "") for name, spec in SOUNDS.items()]
    lines += [area_line(zone, area) for zone, area in AREAS.items()]
    (HERE.parents[1] / "Content" / "Data" / "Sounds.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def write_credits():
    """CREDITS.md lists every sound. Credits.txt is short, for the players: only what has to be named."""
    used = {name: sources([take for _, take in files(name)]) for name in SOUNDS}
    lines = ["# Where the sounds come from", "",
             "Written by build_sounds.py --credits. Every sound is cut, layered and levelled from these recordings, nothing is synthesised.", "",
             "Licences:", "",
             "- Sonniss GDC: the #GameAudioGDC bundle licence, https://sonniss.com/gdc-bundle-license/. Free for commercial and private games, changes allowed, no credit needed. The recordings may not be passed on as sound files, so they are not in the public repository (Content/Audio is left out), and they may not be used to train AI.",
             "- CC BY 4.0: https://creativecommons.org/licenses/by/4.0/. The credit below is required. All of them were cut, and some layered or changed in pitch.",
             "- Public domain: free of any condition.", "",
             "| Sound | Recordings |", "| --- | --- |"]
    lines += [f"| {name} | " + "<br>".join(credit(key).replace("|", "/") for key in keys) + " |" for name, keys in used.items()]
    (HERE / "CREDITS.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    named = [key for key in dict.fromkeys(key for keys in used.values() for key in keys) if RECORDINGS[key]["licence"].startswith("CC BY")]
    text = ["Music and sounds", ""]
    text += [f"\"{RECORDINGS[key]['title']}\" by {RECORDINGS[key]['author']} ({RECORDINGS[key]['collection']}), edited" for key in named]
    text += ["Licensed under Creative Commons: By Attribution 4.0", "https://creativecommons.org/licenses/by/4.0/", "", "Sound effects from the Sonniss GDC Game Audio Bundles", "https://sonniss.com/gameaudiogdc"]
    (HERE.parents[1] / "Content" / "Data" / "Credits.txt").write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", default="", help="comma separated beginnings of names")
    parser.add_argument("--jobs", type=int, default=6, help="processes to use")
    parser.add_argument("--candidates", action="store_true", help="write every candidate for a listening test instead")
    parser.add_argument("--credits", action="store_true", help="only rewrite the credits")
    options = parser.parse_args()
    write_counts()
    write_credits()
    if options.credits:
        return
    wanted = tuple(filter(None, options.only.split(",")))
    names = [name for name in SOUNDS if not wanted or name.startswith(wanted)]
    OUT.mkdir(exist_ok=True)

    jobs = [("game", name, job) for name in names for job in files(name)]
    if options.candidates:
        folder = str(LIBRARY.parent / "candidates")
        jobs = [("candidate", name, (letter, folder)) for name in names for letter in SOUNDS[name]["candidates"]]
    problems = []
    with ProcessPoolExecutor(options.jobs) as pool:
        for line in pool.map(make, jobs, chunksize=2):
            print(line, flush=True)
            problems += [line] if line.startswith("PROBLEM") else []
    if options.candidates:
        write_index(folder)
        print("\n".join(problems) or f"{len(jobs)} candidates in {folder}")
        return

    known = {file_name: name for name in SOUNDS for file_name, _ in files(name)}
    for path in OUT.glob("*.wav"):
        if path.stem not in known:
            path.unlink()
    entries = [dict(file=file_name, cue=name, sound_class=SOUNDS[name]["sound_class"], group=SOUNDS[name]["group"], space=SOUNDS[name]["space"],
                    loop=bool(SOUNDS[name]["loop"] or SOUNDS[name]["wrap"])) for file_name, name in known.items()]
    (OUT / "manifest.json").write_text(json.dumps(entries, indent=1), encoding="utf-8")
    print(f"{len(known)} files for {len(SOUNDS)} sounds, {sum(path.stat().st_size for path in OUT.glob('*.wav')) / 1e6:.1f} MB")
    print("\n".join(problems) or "No problems.")


if __name__ == "__main__":
    main()
