"""The cutting room: opens recordings, finds the single takes in them, filters, layers, loops and brings them to their level.

Needs numpy, and ffmpeg on the PATH to open the files. Nothing in here makes a sound of its own. Signals are float arrays at SR, mono
as (n,) and stereo as (n, 2).
"""

import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np

SR = 44100
# Where opened recordings are kept, so that they open at once the next time. None keeps nothing.
DECODED = None


def samples(seconds):
    return max(1, int(round(seconds * SR)))


@lru_cache(maxsize=24)
def open_recording(path):
    """The whole file as (n, 2). Mono recordings come out with two equal sides. Decoded once, when DECODED is a folder."""
    kept = DECODED / f"{Path(path).parent.name} - {Path(path).stem}.npy" if DECODED else None
    if kept and kept.exists():
        return np.load(kept, mmap_mode="r")
    command = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-map", "0:a:0", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    x = np.frombuffer(subprocess.run(command, capture_output=True, check=True).stdout, "<f4").reshape(-1, 2)
    if kept:
        kept.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=kept.parent, suffix=".tmp", delete=False) as file:
            np.save(file, x)
        try:
            Path(file.name).replace(kept)
        except PermissionError:
            # Another process was faster and has it open.
            Path(file.name).unlink()
    return x


def mono(x):
    """The louder side when the sides cancel each other out, otherwise their middle."""
    if x.ndim == 1:
        return x
    middle = x.mean(axis=1)
    sides = np.sqrt(np.mean(x ** 2, axis=0))
    return middle if np.sqrt(np.mean(middle ** 2)) > 0.6 * sides.max() else x[:, int(np.argmax(sides))].copy()


def level_curve(x, window=0.01):
    """RMS in dB every 5 ms."""
    y = mono(x)
    n, hop = samples(window), samples(0.005)
    power = np.concatenate([[0], np.cumsum(y ** 2)])
    starts = np.arange(0, max(1, len(y) - n), hop)
    return 10 * np.log10((power[np.minimum(starts + n, len(y))] - power[starts]) / n + 1e-12)


def takes(x, gate=-34.0, gap=0.12, shortest=0.04):
    """(start, end) in seconds of every sound that stands alone in a recording. gate is relative to its loudest moment."""
    curve = level_curve(x)
    loud = curve > curve.max() + gate
    found, begin, quiet = [], None, 0
    for index, on in enumerate(np.append(loud, np.zeros(int(gap / 0.005) + 1, bool))):
        if on:
            begin = index if begin is None else begin
            quiet = 0
        elif begin is not None:
            quiet += 1
            if quiet * 0.005 >= gap:
                end = index - quiet + 1
                if (end - begin) * 0.005 >= shortest:
                    found.append((max(0.0, begin * 0.005 - 0.004), end * 0.005 + 0.03))
                begin = None
    return found


def start_at_attack(x, below=10.0):
    """Leaves out what comes before the blow, except for the last few milliseconds."""
    curve = level_curve(x, 0.006)
    first = int(np.argmax(curve > curve.max() - below)) * samples(0.005)
    return x[max(0, first - samples(0.004)):]


# Filters. They run as one FFT, which is exact and fast. loop=True makes them wrap around, so that the end of a loop runs into its start.

def fft_size(n):
    """The next size that is a product of 2, 3 and 5."""
    best = 1 << int(np.ceil(np.log2(max(n, 2))))
    for base in (3, 5, 9, 15, 25, 45):
        size = base << max(0, int(np.ceil(np.log2(max(n, 2) / base))))
        best = min(best, size) if size >= n else best
    return best


def biquad(kind, freq, q, w):
    """Frequency response of the classic audio cookbook filters, at angular frequencies w. Peak uses q as (width, dB)."""
    gain = 0.0
    if kind == "peak":
        q, gain = q
    w0 = 2 * np.pi * min(freq, SR * 0.49) / SR
    cos, alpha = np.cos(w0), np.sin(w0) / (2 * q)
    a = 10 ** (gain / 40)
    b0, b1, b2, a0, a1, a2 = {
        "low": ((1 - cos) / 2, 1 - cos, (1 - cos) / 2, 1 + alpha, -2 * cos, 1 - alpha),
        "high": ((1 + cos) / 2, -(1 + cos), (1 + cos) / 2, 1 + alpha, -2 * cos, 1 - alpha),
        "peak": (1 + alpha * a, -2 * cos, 1 - alpha * a, 1 + alpha / a, -2 * cos, 1 - alpha / a),
    }[kind]
    z = np.exp(-1j * w)
    return (b0 + b1 * z + b2 * z * z) / (a0 + a1 * z + a2 * z * z)


def shape(x, response, loop=False):
    n = len(x)
    size = n if loop else fft_size(n + SR // 2)
    h = response(2 * np.pi * np.arange(size // 2 + 1) / size)
    return np.fft.irfft(np.fft.rfft(x, size, axis=0) * (h[:, None] if x.ndim == 2 else h), size, axis=0)[:n]


def filt(x, *stages, loop=False):
    """filt(x, ("low", 800, 0.7), ("high", 60, 0.7)): one after the other."""
    def response(w):
        h = np.ones(len(w), complex)
        for stage in stages:
            h = h * biquad(*stage, w)
        return h
    return shape(x, response, loop) if stages else x


def repitch(x, factor):
    """Faster and higher, or slower and lower, like a tape."""
    if abs(factor - 1) < 1e-6:
        return x
    if factor > 1:
        # What would end up above the highest frequency has to go first.
        x = filt(x, ("low", SR * 0.45 / factor, 0.7), ("low", SR * 0.45 / factor, 0.7))
    spots = np.arange(0, len(x) - 1, factor)
    if x.ndim == 1:
        return np.interp(spots, np.arange(len(x)), x)
    return np.stack([np.interp(spots, np.arange(len(x)), x[:, side]) for side in range(2)], axis=1)


def slide(x, factor):
    """Speed that changes steadily from normal at the start to factor at the end, like a tape that is being stopped."""
    if factor > 1:
        x = filt(x, ("low", SR * 0.45 / factor, 0.7))
    # The place in the recording is the sum of the speeds up to now.
    count = int((len(x) - 1) * 2 / (1 + factor))
    spots = np.cumsum(np.linspace(1, factor, count))
    spots = spots[spots < len(x) - 1]
    if x.ndim == 1:
        return np.interp(spots, np.arange(len(x)), x)
    return np.stack([np.interp(spots, np.arange(len(x)), x[:, side]) for side in range(2)], axis=1)


def fade(x, begin=0.002, end=0.03):
    x = x.copy()
    a, b = min(samples(begin), len(x) // 2), min(samples(end), len(x) // 2)
    up, down = np.linspace(0, 1, a) ** 1.0, np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    if a:
        x[:a] *= up if x.ndim == 1 else up[:, None]
    if b:
        x[-b:] *= down if x.ndim == 1 else down[:, None]
    return x


def mix(layers):
    """layers: (signal, gain, start in seconds)."""
    out = np.zeros((max(len(x) + samples(at) for x, _, at in layers),) + layers[0][0].shape[1:])
    for x, gain, at in layers:
        start = samples(at) if at > 0 else 0
        out[start:start + len(x)] += x * gain
    return out


# Loops

def close_loop(x, seconds, cross):
    """Lets the sound that would follow the end fade out over the start. x has to be longer than the loop."""
    n, c = samples(seconds), samples(cross)
    c = min(c, len(x) - n)
    if c < 32:
        raise ValueError(f"too short for a loop of {seconds} s: {len(x) / SR:.2f} s")
    ramp = np.linspace(0, np.pi / 2, c)
    up, down = np.sin(ramp), np.cos(ramp)
    # The more alike the two are, the more they add up. This keeps the level where it was.
    a, b = mono(x[:c]), mono(x[n:n + c])
    alike = float(np.dot(a, b) / np.sqrt(np.dot(a, a) * np.dot(b, b) + 1e-12))
    level = 1 / np.sqrt(1 + 2 * max(0.0, alike) * up * down)
    up, down = (up * level, down * level) if x.ndim == 1 else ((up * level)[:, None], (down * level)[:, None])
    out = x[:n].copy()
    out[:c] = x[:c] * up + x[n:n + c] * down
    return out


def ring_over(x, seconds, tail):
    """For music that starts again on a downbeat: it begins at full strength, while the last notes still ring under it."""
    n, c = samples(seconds), samples(tail)
    c = min(c, len(x) - n)
    out = x[:n].copy()
    out[:c] += x[n:n + c] * (np.cos(np.linspace(0, np.pi / 2, c)) ** 2)[:, None]
    # The cut itself lies in front of the beat. Two milliseconds of fading hide it.
    k = samples(0.002)
    ramp = np.linspace(0, 1, k)[:, None]
    out[:k] = x[:k] * ramp + x[n:n + k] * (1 - ramp) + x[n:n + k] * ramp * (np.cos(np.linspace(0, np.pi / 2, c)) ** 2)[:k, None]
    return out


def best_place(pattern, other):
    """Where pattern fits best into other, and how well, from 0 to 1."""
    size = fft_size(len(other) + len(pattern))
    count = len(other) - len(pattern) + 1
    match = np.fft.irfft(np.fft.rfft(other, size) * np.conj(np.fft.rfft(pattern, size)), size)[:count]
    energy = np.concatenate([[0], np.cumsum(other ** 2)])
    match = match / np.sqrt((energy[len(pattern):len(pattern) + count] - energy[:count]) * np.dot(pattern, pattern) + 1e-12)
    return int(np.argmax(match)), float(match.max())


def beats(y, hop=64):
    """How strongly something new begins, every 1.5 ms."""
    frames = np.lib.stride_tricks.sliding_window_view(y, 1024)[::hop] * np.hanning(1024)
    level = np.log(np.abs(np.fft.rfft(frames, axis=1))[:, 1:300] + 1e-2)
    return np.convolve(np.maximum(0, np.diff(level, axis=0)).sum(axis=1), np.hanning(7), "same")


def find_repeat(x, start, length, search=0.06):
    """For music: the exact distance, near length, after which it goes on as it did at start. By the waveform where the same recording
    comes back, otherwise by the beat. Returns seconds and how alike the waveforms are."""
    y = mono(x)
    begin, reach = int(start * SR), samples(search)
    first = begin + int(length * SR) - reach
    low = filt(y[begin:first + samples(12)], ("low", 1500, 0.7))
    place, alike = best_place(low[:samples(1.5)], low[first - begin:first - begin + samples(1.5) + 2 * reach])
    if alike < 0.7:
        hop = 64
        place = best_place(*(beats(part, hop) - np.mean(beats(part, hop)) for part in (y[begin:begin + samples(8)], y[first:first + samples(8) + 2 * reach])))[0] * hop
    return (first + place - begin) / SR, alike


def meet_at_zero(x, reach=None):
    """Turns a closed loop so that it begins and ends in a zero crossing. Inside the loop nothing changes, and the slope goes on as it was.
    reach keeps the start of music within so many seconds."""
    level = np.abs(x) if x.ndim == 1 else np.max(np.abs(x), axis=1)
    seam = np.maximum(level, np.roll(level, 1))
    if reach:
        seam[samples(reach):len(seam) - samples(reach)] = 1.0
    x = np.roll(x, -int(np.argmin(seam)), axis=0)
    # Both sides of dense stereo are never at zero together. The tiny rest fades out within five milliseconds on either side of the seam.
    k = samples(0.005)
    down = np.cos(np.linspace(0, np.pi / 2, k)) ** 2
    rest = np.atleast_1d((x[0] + x[-1]) / 2)[None, :] * down[:, None]
    rest = rest[:, 0] if x.ndim == 1 else rest
    x[:k] -= rest
    x[-k:] -= rest[::-1]
    return x


# Level

def k_weight(x, loop=False):
    """The ear's weighting from ITU-R BS.1770: a shelf above 1.5 kHz and a high-pass at 38 Hz."""
    def response(w):
        z = np.exp(-1j * w)
        shelf = (1.53512485958697 - 2.69169618940638 * z + 1.19839281085285 * z * z) / (1 - 1.69065929318241 * z + 0.73248077421585 * z * z)
        cut = (1 - 2 * z + z * z) / (1 - 1.99004745483398 * z + 0.99007225036621 * z * z)
        # The filters are given at 48 kHz. At 44.1 kHz their corners move by 8 percent, which changes the result by under 0.1 dB.
        return shelf * cut
    return shape(x, response, loop)


def block_loudness(x, window=0.4, hop=0.1, loop=False):
    """Loudness in LUFS of every window. Sounds shorter than the window count as if followed by silence."""
    y = k_weight(np.concatenate([x, np.zeros((samples(window),) + x.shape[1:])]) if not loop else x, loop)
    power = np.concatenate([[0], np.cumsum(y ** 2 if y.ndim == 1 else np.sum(y ** 2, axis=1))])
    n, step = min(samples(window), len(power) - 1), samples(hop)
    starts = np.arange(0, max(1, len(power) - 1 - n), step)
    return -0.691 + 10 * np.log10((power[starts + n] - power[starts]) / n + 1e-12)


def integrated(x, loop=False):
    blocks = block_loudness(x, loop=loop)
    blocks = blocks[blocks > -70]
    if not len(blocks):
        return -99.0
    mean = lambda b: 10 * np.log10(np.mean(10 ** (b / 10)))
    return mean(blocks[blocks > mean(blocks) - 10])


def loudest(x, loop=False):
    return float(np.max(block_loudness(x, hop=0.02, loop=loop)))


def limit(x, ceiling, loop=False, window=0.003):
    """Look-ahead limiter: never exceeds the ceiling and never bends the waveform."""
    level = np.abs(x) if x.ndim == 1 else np.max(np.abs(x), axis=1)
    if level.max() <= ceiling:
        return x
    n = samples(window) | 1
    padded = np.pad(level, n, mode="wrap" if loop else "edge")
    held = np.max(np.lib.stride_tricks.sliding_window_view(padded, n), axis=1)
    gain = np.minimum(1.0, ceiling / np.maximum(held, 1e-9))
    smooth = np.hanning(n + 2)[1:-1]
    gain = np.convolve(gain, smooth / smooth.sum(), mode="valid")
    start = (len(gain) - len(level)) // 2
    gain = gain[start:start + len(level)]
    return x * (gain if x.ndim == 1 else gain[:, None])


def trim(x, floor=0.01):
    """Cuts silence off both ends, once it is 40 dB down. The start gets a fade too short to soften the attack."""
    level = np.abs(x) if x.ndim == 1 else np.max(np.abs(x), axis=1)
    alive = np.nonzero(level > floor * level.max())[0]
    x = x[max(0, alive[0] - 40):min(len(x), alive[-1] + samples(0.01))]
    return fade(x, 24 / SR, min(0.15, len(x) / SR / 4))


def master(x, loudness, loop=False, music=False, ceiling=0.89):
    """Removes DC and rumble, then brings the sound to its loudness without passing the ceiling."""
    x = filt(x, ("high", 28, 0.7), loop=loop)
    x = x - x.mean(axis=0)
    if not loop:
        x = trim(x)
    measure = integrated if music else loudest
    for _ in range(4):
        x = limit(x * 10 ** ((loudness - measure(x, loop)) / 20), ceiling, loop)
    if not loop:
        # Only the fades keep the ends at zero, so they go last.
        x = trim(x)
    return x
