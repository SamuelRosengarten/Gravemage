"""Heads of the newer classes for the interface, with the light and the camera of ui_portraits.py.

    powershell -File Tools/Blender/quiet.ps1 hero_portraits.py [Reaper Summoner] [--size 384]

Writes Tools/UI/forged/altar/face_<Id>.webp. ui_portraits.py renders as soon as it is imported, so its text is read here without the last line.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
# As HEADS there: how far turned, how much of the height is seen, how high its middle is, how far to the side
HEADS = {"Reaper": (24, 0.44, 0.735, 0.0), "Summoner": (22, 0.43, 0.735, 0.03)}

path = HERE / "ui_portraits.py"
text = path.read_text(encoding="utf-8").rstrip().removesuffix("main()")
space = {"__file__": str(path), "__name__": "ui_portraits"}
exec(compile(text, str(path), "exec"), space)
space["HEADS"].update(HEADS)
at = sys.argv.index("--") + 1 if "--" in sys.argv else len(sys.argv)
if not any(a in space["HEADS"] for a in sys.argv[at:]):
    sys.argv[at:at] = ([] if "--" in sys.argv else ["--"]) + list(HEADS)
space["main"]()
