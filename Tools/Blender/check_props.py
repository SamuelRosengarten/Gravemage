"""Checks, without Blender, that props.py matches the prop tables of the game. Exits with 1 on a difference."""

import re
import sys
from pathlib import Path

import props

SOURCE = Path(__file__).resolve().parents[2] / "Source/RPG/World/RPGZoneTheme.cpp"


def read_game_tables():
    """Theme: {prop: (height, blocks)}, read from the Add...(Theme, ...) calls of each Build function."""
    text = SOURCE.read_text(encoding="utf-8")
    functions = {name: body for name, body in re.findall(r"^\tvoid (\w+)\(FTheme& Theme[^\n]*\n\t\{\n(.*?)^\t\}\n", text, re.S | re.M)}
    call = re.compile(r"(?:= |^)Add\(Theme, (Name|TEXT\(\"(\w+)\"\)), [\w:]+, [\w. *]+, [\w. *]+, ([\d.]+)f(, true)?\)", re.M)

    def parse(name, argument=None):
        found = {}
        body = functions[name]
        for match in call.finditer(body):
            found[match.group(2) or argument] = (float(match.group(3)), bool(match.group(4)))
        for helper, given in re.findall(r"\b(Add\w+)\(Theme, (?:TEXT\(\"(\w+)\"\))?", body):
            if helper in functions and helper != name:
                found.update(parse(helper, given))
        return found

    return {name[5:]: parse(name) for name in functions if name.startswith("Build")}


def main():
    problems = []
    game = read_game_tables()
    for theme in sorted(set(game) | set(props.THEMES)):
        ours, theirs = set(props.THEMES.get(theme, {})), set(game.get(theme, {}))
        problems += [f"{theme}: {name} is only in props.py" for name in sorted(ours - theirs)]
        problems += [f"{theme}: {name} is only in RPGZoneTheme.cpp" for name in sorted(theirs - ours)]
        for name in sorted(ours & theirs):
            model = props.build(theme, name)
            height, blocks = game[theme][name]
            top = model.bounds()[1][2]
            if blocks != bool(model.colliders):
                problems.append(f"{theme}: {name} blocks in the game: {blocks}, has colliders: {bool(model.colliders)}")
            if top > height * 1.2 + 10 or top < height * 0.6 - 10:
                problems.append(f"{theme}: {name} is {top:.0f} cm high, the game expects about {height:.0f}")
    for problem in problems:
        print(problem)
    print(f"{sum(len(p) for p in props.THEMES.values())} props checked, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
