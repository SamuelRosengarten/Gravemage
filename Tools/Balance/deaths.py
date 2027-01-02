"""Reads what the bots wrote down: what killed them, how long everybody lived, and how many tries a boss took.

    python Tools/Balance/deaths.py                       every Saved/Test/souls_bot_*/log.txt
    python Tools/Balance/deaths.py Saved/Test/x/log.txt  one or more logs

Goals of docs/PLAN.md 4.3 and 4.4: an ordinary enemy lives 4 to 8 seconds, a veteran 15, a captain 30. An average player needs 3 to 8 tries for a boss,
and the fight that is won lasts 2 to 4 minutes.
"""

import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SECONDS = {"OathVeteran": (11, 19), "OathCaptain": (24, 36), "Broodling": (0, 4), "BroodEgg": (0, 8)}


def read(path):
    run = dict(grade="?", died=Counter(), hurt=defaultdict(list), lived=defaultdict(list), tries=Counter(), fights=defaultdict(list), end="did not end")
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        text = line.partition("Autoplay: ")[2]
        if not text:
            continue
        if found := re.match(r"started in \S+, (\w+) player", text):
            run["grade"] = found.group(1)
        elif found := re.match(r"killed by (\S+), level (\d+)", text):
            run["died"][found.group(1)] += 1
        elif found := re.match(r"hurt by (\S+) for \d+, (\d+)% of its life", text):
            run["hurt"][found.group(1)].append(int(found.group(2)))
        elif found := re.match(r"(\w+) lived ([\d.]+) s from its first wound", text):
            run["lived"][found.group(1)].append(float(found.group(2)))
        elif found := re.match(r"try (\d+) at (\w+) (won|lost) after ([\d.]+) s, (\d+)% of its life left", text):
            run["fights"][found.group(2)].append((found.group(3), float(found.group(4)), int(found.group(5))))
        elif found := re.match(r"try (\d+) at (\w+), level", text):
            run["tries"][found.group(2)] = int(found.group(1))
        elif text.startswith(("FINISHED", "FAILED")):
            run["end"] = text
    return run


def main():
    paths = [Path(p) for p in sys.argv[1:]] or sorted((ROOT / "Saved/Test").glob("souls_bot_*/log.txt"))
    if not paths:
        sys.exit("No logs. Run Tools/Test/run.ps1 souls_bot_average first.")
    for path in paths:
        run = read(path)
        print(f"\n{path.parent.name}, {run['grade']}: {run['end']}")
        print(f"  {sum(run['died'].values())} deaths")
        for name, count in run["died"].most_common():
            print(f"    {count:3} by {name}")
        if run["hurt"]:
            print("  wounds: how often, and the share of life that one takes")
            for name, shares in sorted(run["hurt"].items(), key=lambda item: -sum(item[1])):
                print(f"    {len(shares):3} x {statistics.mean(shares):3.0f}%  {name}")
        if run["lived"]:
            print("  seconds from the first wound to the death")
            for name, seconds in sorted(run["lived"].items()):
                low, high = SECONDS.get(name, (4, 8))
                middle = statistics.median(seconds)
                # Bosses are in the list of tries.
                note = "" if name in run["tries"] or low <= middle <= high else f"   should be {low} to {high}"
                print(f"    {middle:5.1f}  {name}, {len(seconds)} of them{note}")
        for boss, tries in run["tries"].items():
            fights = run["fights"][boss]
            won = [seconds for how, seconds, _ in fights if how == "won"]
            best = min((left for _, _, left in fights), default=100)
            print(f"  {boss}: {tries} tries, " + (f"won after {won[0]:.0f} s" if won else f"not won, {best}% of its life left at best"))


if __name__ == "__main__":
    main()
