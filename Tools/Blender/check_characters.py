"""Checks what the game expects of the characters of the Red Courtyard, without Blender.

    python Tools/Blender/check_characters.py [Mage IronRevenant ...]
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import acting
import animations
import courtiers

# Clips and lengths that URPGVisualComponent and the enemies' timing were made for, and the bones of the first skeletons:
# importing merges into those, so they keep their names, order and parents.
CLIPS = {"Idle": (60, True), "Walk": (20, True), "Attack": (18, False), "Cast": (20, False), "Hit": (10, False), "Death": (28, False)}
BIPED = [("root", None), ("hips", "root"), ("body", "hips"), ("head", "body"), ("arm_l", "body"), ("arm_r", "body"), ("leg_l", "hips"), ("leg_r", "hips")]
QUAD = [("root", None), ("hips", "root"), ("body", "hips"), ("head", "body"), ("tail", "body"), ("leg_fl", "hips"), ("leg_fr", "hips"), ("leg_bl", "hips"), ("leg_br", "hips")]
TRIANGLES = 75000


def difference(a, b, height):
    """Largest rotation in degrees and largest shift in cm between two poses."""
    turn = shift = 0.0
    for bone in a:
        m = acting.matrix(a[bone][0]).T @ acting.matrix(b[bone][0])
        turn = max(turn, math.degrees(math.acos(max(-1.0, min(1.0, (m.trace() - 1) / 2)))))
        shift = max(shift, math.dist(a[bone][1], b[bone][1]) * height)
    return turn, shift


def main():
    problems, total = [], 0
    if animations.ACTIONS != CLIPS:
        problems.append("the clips or their lengths have changed")
    for name, (_, _, tall, _) in courtiers.COURTIERS.items():
        if sys.argv[1:] and name not in sys.argv[1:]:
            continue
        model, rig = courtiers.build(name)
        total += model.triangles()
        bones = [(n, p) for n, _, p in model.bones]
        base = QUAD if ("tail", "body") in bones else BIPED
        if bones[:len(base)] != base:
            problems.append(f"{name}: the first bones are not those of its old skeleton")
        height = model.bounds()[1][2]
        clip = lambda action: acting.clip(model, rig, action, *CLIPS[action])
        idle = clip("Idle")[0]
        rigid = {n for n, _ in bones} - {b for c in model.chains for b in c["bones"]}
        for action, (_, loops) in CLIPS.items():
            poses = clip(action)
            for label, a, b in (("start", poses[0], idle), ("end", poses[-1], poses[0])):
                if action == "Death" and label == "end" or action == "Walk" and label == "start":
                    continue
                turn, shift = difference({b: a[b] for b in a if b in rigid}, b, height)
                if turn > 1 or shift > 0.5:
                    problems.append(f"{name}: {action} is off by {turn:.0f} degrees and {shift:.1f} cm at its {label}")
        stage, actor = acting.Stage(model), acting.ACTORS[rig]()
        feet = [b for b, _ in bones if b.startswith("foot")]
        for action in ("Idle", "Walk", "Attack", "Cast"):
            lows = []
            for frame in range(CLIPS[action][0] + 1):
                world = stage.solve(actor.pose(action, frame / CLIPS[action][0]))
                lows.append(min(world[f][1][2] - stage.rest[f][2] for f in feet))
            if min(lows) < -6 or (action in ("Idle", "Walk") and max(lows) > 6):
                problems.append(f"{name}: the lower foot is between {min(lows):.0f} and {max(lows):.0f} cm in {action}")
        print(f"{name}: {model.triangles()} triangles, {len(bones)} bones, {height:.0f} cm high for a body of {tall}")
    if total > TRIANGLES:
        problems.append(f"{total} triangles are more than {TRIANGLES}")
    print(f"{total} triangles in all")
    for line in problems:
        print("PROBLEM " + line)
    sys.exit(bool(problems))


main()
