"""Checks what the game expects of the characters of the Red Courtyard and the Blackwood, without Blender.

    python Tools/Blender/check_characters.py [Mage IronRevenant ...]
"""

import math
import multiprocessing
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import acting
import animations
import characters
import courtiers
import hero_acting

# Clips and lengths that URPGVisualComponent and the enemies' timing were made for, and the bones of the first skeletons:
# importing merges into those, so they keep their names, order and parents.
CLIPS = {"Idle": (60, True), "Walk": (20, True), "Attack": (18, False), "Cast": (20, False), "Hit": (10, False), "Death": (28, False)}
BIPED = [("root", None), ("hips", "root"), ("body", "hips"), ("head", "body"), ("arm_l", "body"), ("arm_r", "body"), ("leg_l", "hips"), ("leg_r", "hips")]
QUAD = [("root", None), ("hips", "root"), ("body", "hips"), ("head", "body"), ("tail", "body"), ("leg_fl", "hips"), ("leg_fr", "hips"), ("leg_bl", "hips"), ("leg_br", "hips")]
BASES = {"Slime": [("root", None), ("hips", "root"), ("head", "hips")], "HollowGrandfather": [("root", None), ("hips", "root"), ("body", "hips"), ("head", "body")],
         **dict.fromkeys(("Broodling", "BroodEgg", "Broodmother", "CrowSwarm", "BoneNeedle", "Strongbox", "Coffin", "OpenGrave", "LampPost", "JawTrap"), [("root", None), ("hips", "root"), ("body", "hips"), ("head", "body")])}
# Of the courtiers together, and of each figure of the Blackwood.
TRIANGLES, FIGURE, BOSS = 75000, 10500, 21000
# Of the sculpted ones since the Red Ford, see sculpted.py.
SCULPTED, SCULPTED_BOSS = 20000, 60000
# The players fill the screen when the bag opens.
HERO, HEROES = 26000, ("Mage", "Warrior", "Guardian", "Assassin", "Reaper", "Summoner", "Ranger", "Alchemist")


def difference(a, b, height):
    """Largest rotation in degrees and largest shift in cm between two poses. A change of scale counts as a shift of its bone."""
    turn = shift = 0.0
    for bone in a:
        m = acting.matrix(a[bone][0]).T @ acting.matrix(b[bone][0])
        turn = max(turn, math.degrees(math.acos(max(-1.0, min(1.0, (m.trace() - 1) / 2)))))
        shift = max(shift, math.dist(a[bone][1], b[bone][1]) * height, math.dist(a[bone][2], b[bone][2]) * height)
    return turn, shift


def check(name):
    """Triangles, a line about the character, and its problems."""
    problems = []
    figure = characters.FIGURES.get(name) or characters.SCULPTED.get(name)
    model, rig = characters.build(name)
    tall = (figure or courtiers.COURTIERS[name])[2]
    count, clips = model.triangles(), animations.actions(rig)
    most = (SCULPTED, SCULPTED_BOSS) if name in characters.SCULPTED else (FIGURE, BOSS)
    if name in characters.SCULPTED:
        missing = [kind for kind in "DNM" if not (characters.BAKED / f"T_{name}_{kind}.png").is_file()]
        if missing:
            problems.append(f"{name}: not painted: {', '.join(missing)}")
    if figure and count > (HERO if name in HEROES else most[tall > 250]):
        problems.append(f"{name}: {count} triangles are too many")
    bones = [(n, p) for n, _, p in model.bones]
    base = BASES.get(name) or (QUAD if ("tail", "body") in bones else BIPED)
    if bones[:len(base)] != base:
        problems.append(f"{name}: the first bones are not those of its old skeleton")
    height = model.bounds()[1][2]
    poses = {action: [animations.sample(model, rig, action, i / frames) for i in range(frames + 1)] for action, (frames, _) in clips.items()}
    idle = poses["Idle"][0]
    rigid = {n for n, _ in bones} - {b for c in model.chains for b in c["bones"]}
    for action, clip in poses.items():
        first = poses["Sleep"][0] if action in ("Sleep", "Wake") and "Sleep" in poses else idle
        last = idle if action == "Wake" else clip[0]
        for label, a, b in (("start", clip[0], first), ("end", clip[-1], last)):
            if action == "Death" and label == "end" or action in ("Walk", "Guard") and label == "start":
                continue
            turn, shift = difference({k: a[k] for k in a if k in rigid}, b, height)
            if turn > 1 or shift > 0.5:
                problems.append(f"{name}: {action} is off by {turn:.0f} degrees and {shift:.1f} cm at its {label}")
    feet = [b for b, _ in bones if b.startswith("foot")] or [f"foot_{name}" for name in getattr(model, "tips", ())]
    if feet:
        stage, actor = acting.Stage(model), acting.ACTORS[rig]()
        for action in ("Idle", "Walk", "Attack", "Cast", *(a for a in clips if a in hero_acting.CLIPS and a not in ("Dodge", "Roll"))):
            lows = []
            for frame in range(clips[action][0] + 1):
                world = stage.solve(actor.pose(action, frame / clips[action][0]))
                lows.append(min(world[f][1][2] - stage.rest[f][2] for f in feet))
            if min(lows) < -6 or (action in ("Idle", "Walk") and max(lows) > 6):
                problems.append(f"{name}: the lower foot is between {min(lows):.0f} and {max(lows):.0f} cm in {action}")
    return count, f"{name}: {count} triangles, {len(bones)} bones, {height:.0f} cm high for a body of {tall}", problems


def main():
    problems = [] if animations.ACTIONS == CLIPS else ["the clips or their lengths have changed"]
    names = [n for n in [*dict.fromkeys([*courtiers.COURTIERS, *characters.FIGURES, *characters.SCULPTED])] if not sys.argv[1:] or n in sys.argv[1:]]
    with multiprocessing.Pool(min(4, len(names))) as pool:
        results = pool.map(check, names, chunksize=1)
    for _, line, found in results:
        print(line)
        problems += found
    total = sum(count for name, (count, _, _) in zip(names, results) if name in courtiers.COURTIERS and name not in characters.SCULPTED)
    if total > TRIANGLES:
        problems.append(f"{total} triangles of the courtiers are more than {TRIANGLES}")
    print(f"{sum(r[0] for r in results)} triangles in all")
    for line in problems:
        print("PROBLEM " + line)
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
