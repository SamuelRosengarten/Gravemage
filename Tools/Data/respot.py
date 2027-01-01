"""Finds the camp spots of places again after their stage has changed. Other places keep theirs.

    python Tools/Data/respot.py Blackwood WildsFord
"""

import re
import subprocess
import sys
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / "Content" / "Data" / "World_BloodForest.json"
text = FILE.read_bytes().decode()
for name in sys.argv[1:]:
    head = text.index(f'"Id": "{name}"')
    found = re.compile(r'"Spots": \[[^\]]*\],\s*').search(text, head)
    if found and found.start() < text.index('"Watchfires"', head):
        text = text[:found.start()] + text[found.end():]
FILE.write_bytes(text.encode())
raise SystemExit(subprocess.call([sys.executable, str(FILE.parents[2] / "Tools" / "Data" / "world.py"), "--spots"]))
