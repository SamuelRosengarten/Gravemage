"""Tries other light for the whole land without a build: each look in each place, in one sheet.

    python Tools/Test/looks.py          writes looks_a.txt and looks_b.txt: play both, then   python Tools/Test/looks.py sheet <out.jpg>
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLACES = {"watchfire": (3760, 8300), "ford": (9140, 33260), "road": (12540, 32560), "heath": (17040, 45700), "ridge": (31440, 7900), "start": (120, 200),
          "siege": (11430, 50820), "castle": (25920, 28600), "courtyard": (37000, 13300), "moor": (21340, 10500), "foot": (19540, 22400), "meadow": (640, 33700),
          "grandfather": (5100, 9250), "broodmother": (8800, 31660)}
BASE = "MoonColor=1.0,0.64,0.34;MoonPitch=-33;ShadowTint=0.97,1.0,1.10;LightTint=1.05,1.0,0.92;Saturation=0.84;HazeColor=0.036,0.030,0.028;SkyColor=0.60,0.78,1.0;FillColor=0.60,0.78,1.0;"
LOOKS = {
    "now": "",
}


def main():
    if sys.argv[1:2] == ["sheet"]:
        from PIL import Image
        w, h = 640, 360
        wide = 3 if len(LOOKS) == 1 else len(LOOKS)   # one look: three places side by side
        out = Image.new("RGB", (w * wide, h * -(-len(PLACES) * len(LOOKS) // wide)))
        for j, place in enumerate(PLACES):
            for i, look in enumerate(LOOKS):
                out.paste(Image.open(ROOT / "Saved" / "Test" / f"looks_{'ab'[list(PLACES).index(place) % 2]}" / f"{place}-{look}.png").convert("RGB").resize((w, h), 3), ((j * len(LOOKS) + i) % wide * w, (j * len(LOOKS) + i) // wide * h))
        out.save(sys.argv[2], quality=90)
        return
    # Two halves, to be played at the same time
    for part, names in enumerate((list(PLACES)[::2], list(PLACES)[1::2])):
        lines, at = ["0 fresh", "1 rpg.Peace 1", "1.5 rpg.God", "2 rpg.Seed 7"], 7.0
        for place in names:
            x, y = PLACES[place]
            lines.append(f"{at:g} rpg.Teleport {x} {y}")
            at += 5
            for look, values in LOOKS.items():
                lines += [f"{at:g} rpg.Look {values or 'Exposure=0.3'}", f"{at + 1.8:g} shot filename=\"@OUT@/{place}-{look}.png\""]
                at += 2.3
        (Path(__file__).parent / f"looks_{'ab'[part]}.txt").write_text("\n".join(["# Written by looks.py", *lines, f"{at + 1:g} quit"]) + "\n", encoding="ascii", newline="\n")
        print(at + 1, "s")


if __name__ == "__main__":
    main()
