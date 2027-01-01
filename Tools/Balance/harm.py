"""Reads the logs of the tests harm_a and harm_b and lists what each part of the forge is worth against a bare weapon."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
found = {}
for lane in "ab":
    log = ROOT / "Saved/Test" / f"harm_{lane}" / "log.txt"
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        hit = re.search(r"Forge: (\d+) harm in ([\d.]+) s, (\d+) men, best chain (\d+) \| (.*)", line)
        if hit:
            name = " ".join(word for word in hit[5].replace("|", "").split() if word not in ("None", "GripHair", "SwordHeadstone", "SwordDoorstop"))
            found.setdefault(name or "bare", []).append((int(hit[1]), int(hit[3])))
bare = sum(harm for harm, _ in found["bare"]) / len(found["bare"])
print(f"bare: {[harm for harm, _ in found['bare']]}")
for name, values in sorted(found.items(), key=lambda item: -item[1][0][0]):
    harm, men = values[0]
    print(f"{100 * harm / bare - 100:+5.0f}%  {harm:4d}  {men} men  {name}")
