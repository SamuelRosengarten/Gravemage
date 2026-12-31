"""Fetches the recordings of recordings.json that are not there yet, and checks them. Needs only Python.

    python -I Tools/Audio/fetch_recordings.py

They go to D:/GravemageAudio/downloads, or to the folder in the variable GRAVEMAGE_RECORDINGS, never into the repository. Single files
are read straight out of the official Sonniss archives, so nobody has to load 200 GB. Nothing that is fetched is ever run.
"""

import hashlib
import io
import json
import os
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LIBRARY = Path(os.environ.get("GRAVEMAGE_RECORDINGS", "D:/GravemageAudio/downloads"))
RECORDINGS = json.loads((Path(__file__).resolve().parent / "recordings.json").read_text(encoding="utf-8"))
AGENT = {"User-Agent": "audio-asset-fetcher/1.0"}


def get(url, first=None, last=None):
    """Bytes first to last of a file, or all of it."""
    span = {} if first is None else {"Range": f"bytes={first}-{last}"}
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={**AGENT, **span}), timeout=120) as answer:
                # Without 206 the server is about to send the whole archive.
                if first is None or answer.status == 206:
                    return answer.read()
        except OSError:
            pass
        time.sleep(1 + attempt)
    raise RuntimeError(f"no answer from {url}")


class Remote(io.RawIOBase):
    """A file on a server that zipfile can read. The directory at its end is fetched once."""

    def __init__(self, url):
        with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT, method="HEAD"), timeout=60) as answer:
            self.size = int(answer.headers["Content-Length"])
        self.url, self.place, self.base = url, 0, max(0, self.size - 400000)
        self.end = get(url, self.base, self.size - 1)

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.place

    def seek(self, offset, whence=0):
        self.place = offset + (0, self.place, self.size)[whence]
        return self.place

    def read(self, count=-1):
        count = self.size - self.place if count < 0 else min(count, self.size - self.place)
        start, self.place = self.place, self.place + count
        if count <= 0:
            return b""
        return self.end[start - self.base:self.place - self.base] if start >= self.base else get(self.url, start, self.place - 1)

    def readinto(self, buffer):
        data = self.read(len(buffer))
        buffer[:len(data)] = data
        return len(data)


def fetch(source):
    url, entries = source
    lines = []
    try:
        archive = zipfile.ZipFile(io.BufferedReader(Remote(url), 1 << 20)) if "archive" in entries[0] else None
        for entry in entries:
            data = archive.read(entry["member"]) if archive else get(url)
            if hashlib.sha1(data).hexdigest() != entry["sha1"]:
                lines.append(f"PROBLEM {entry['file']} is not the file that was used before")
                continue
            path = LIBRARY / entry["file"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            lines.append(entry["file"])
    except Exception as error:
        lines.append(f"PROBLEM {url}: {error!r}")
    return lines


def main():
    missing = {}
    for entry in RECORDINGS.values():
        if not (LIBRARY / entry["file"]).exists():
            missing.setdefault(entry.get("archive") or entry["url"], []).append(entry)
    print(f"{len(RECORDINGS)} recordings, {sum(map(len, missing.values()))} to fetch into {LIBRARY}")
    with ThreadPoolExecutor(4) as pool:
        for lines in pool.map(fetch, missing.items()):
            print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main()
