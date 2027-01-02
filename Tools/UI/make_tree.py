"""Draws the pictures of the upgrade tree and of the choice of a class.

    python Tools/UI/make_tree.py

Writes Content/UI/tree_atlas_x4.png and class_emblems_x4.png, which UI/Tree/RPGTreeArt.cpp loads at run time. Both are grids of square
cells with FINE pixels for each unit.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fine  # noqa: E402  before pixel.Art is used
import pixel as px  # noqa: E402
from forge import Piece, blur, grid_of, smooth, still  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "Content" / "UI"

# --- tree_atlas.png: 8 columns of 40. RPGTreeArt.h has the same numbers ----------------------------------------------

CELL = 40
COLUMNS = 8
# Sides of the nodes, by kind: the columns of the first five rows.
KINDS = ("Start", "Small", "Notable", "Keystone")
SIZES = {"Start": 28, "Small": 16, "Notable": 22, "Keystone": 28}
ROWS = ("plate", "rim", "fill", "glow", "cursor")
# Icons follow from the sixth row, in the order of ERPGStat, then the star.
ICON = 12
FIRST_ICON_ROW = len(ROWS)
# Pixels for each unit: FRPGUIPicture takes a file that ends in _x4 with four of them.
FINE = 4

# One picture for each value of ERPGStat, in its order, and a star for the start. "#" is light, "+" is shade.
ICONS = [
    # MaxHealth: a heart
    "............ ..##...##... .####.####+. .#########+. .#########+. .########++. ..######++.. ...####++... ....##++.... .....++..... ............ ............",
    # MaxMana: a drop
    ".....#...... .....#...... ....###..... ....###+.... ...#####.... ..######+... ..#.#####+.. ..#.#####+.. ..##.###++.. ...#####+... ....+++..... ............",
    # ManaRegen: a drop with a plus
    "...#........ ...#........ ..###....... ..###....#.. .#####...#.. #.####+.###. #.####+..#.. ##.###+..#.. .#####+..... ..+++....... ............ ............",
    # SpellPower: a sword
    ".........##. ........###. .......###+. ......###+.. .....###+... .#..###+.... .##.##+..... ..###+...... ..###....... .##+##...... ##+..##..... #+.........",
    # CritChance: a bull's eye
    "....####.... ..##++++##.. .#+......+#. .#...##...#. #+..#++#..+# #+.#+##+#.+# #+.#+##+#.+# #+..#++#..+# .#...##...#. .#+......+#. ..##++++##.. ....####....",
    # CritDamage: a burst
    ".....#...... .#...#...#.. ..#.###.#... ...#####.... ..##+++##... ###++.++###. ..##+++##... ...#####.... ..#.###.#... .#...#...#.. .....#...... ............",
    # CooldownReduction: an hourglass
    ".##########. ..#++++++#.. ..#.####.#.. ...#.##.#... ....#..#.... .....##..... ....#..#.... ...#.++.#... ..#.####.#.. ..#######+#. .##########. ............",
    # MoveSpeed: a boot with a wind
    "............ ....###..... ....###..... .##.###..... ....###..... ###.###..... ....####.... .##.######.. ....#######. ....++++++++ ............ ............",
    # Armor: a shield
    ".##########. .####++####. .###+##+###. .##+####+##. .##+####+##. .###+##+###. ..###++###.. ..########.. ...######... ....####.... .....##..... ............",
    # Luck: a clover
    "...##.##.... ..#########. ..####+####. ...###+###.. .##..#+#.##. ####++#++### #########+## .###.#+#.##. .....#...... .....#+..... ......#+.... ............",
    # AttackSpeed: two chevrons
    "............ .##...##.... ..##...##... ...##...##.. ....##...##. .....##...## ....##+..##+ ...##+..##+. ..##+..##+.. .##+..##+... ............ ............",
    # LifeSteal: fangs over a drop
    ".##########. .##++++++##. .##......##. .##......##. ..#......#.. ..#..##..#.. .....##..... ....####.... ...##.###... ...######... ....####.... ............",
    # AreaSize: arrows to all sides
    ".....##..... ....####.... ...##++##... .....##..... .#...##...#. ####.##.#### ####.##.#### .#...##...#. .....##..... ...##++##... ....####.... .....##.....",
    # SummonPower: a skull
    "...######... ..########.. .##########. .##..##..##. .#....#...#. .##..##..##. .#####.####. ..###...###. ...######... ...#.##.#... ...#.##.#... ............",
    # AfflictionPower: a flame
    ".....#...... .....##..... ....###..... ....####.#.. ..#.####.##. ..#####+###. .####++####. .###+..+###. .###+...+##. ..##+..+##.. ...######... ............",
    # PotionPower: a flask
    "....####.... .....##..... .....##..... ....#..#.... ....#..#.... ...#....#... ..#.++++.#.. .#.######.#. .#########+. .#########+. ..#######+.. ............",
    # HealthRegen: a heart with a plus
    "............ .##..##..... ####.###.... ########.... #######..#.. .#####...#.. ..###..#####. ...#.....#.. .........#.. ............ ............ ............",
    # MaxStamina: a lung full of air
    "............ .....##..... .....##..... ..##.##.##.. .####++####. .####++####. ####+..+#### ####+..+#### ####+..+#### .###....###. ..##....##.. ............",
    # StaminaRegen: the same with an arrow up
    "....##...... ....##...... .##.##.##... ###.++.###.. ###+..+###.. ###+..+##.#. ###+..+#.### .##....#.... .........#.. .........#.. .........#.. ............",
    # PostureDamage: a cracked shield
    ".####..####. .###..#####. .####..####. .#####..###. .####..####. .###..#####. ..###..###.. ..####..##.. ...##..##... ....#..#.... .....##..... ............",
    # Poise: a pillar
    "..########.. ...######... ....#+#+.... ....#+#+.... ....#+#+.... ....#+#+.... ....#+#+.... ....#+#+.... ...######... ..########.. .##########. ............",
    # The start: a star
    ".....##..... .....##..... ....####.... ....####.... ############ .##########. ..########.. ...######... ...######... ..###..###.. ..##....##.. .##......##.",
]


def white(alpha, value=1.0):
    """For tinting."""
    return still(np.ones((*alpha.shape, 3)) * np.asarray(value)[..., None] if np.ndim(value) else np.full((*alpha.shape, 3), value), alpha, FINE)


def icon(text):
    """The marks of the small drawing, grown together and with round corners. Light and shade stay apart."""
    rows = [(r + "." * ICON)[:ICON] for r in text.split()]
    assert len(rows) == ICON, text
    marks = np.pad(np.array([[".+#".index(c) for c in row] for row in rows]), (CELL - ICON) // 2)
    n = FINE * 3
    large = lambda mask: np.repeat(np.repeat(mask.astype(float), n, 0), n, 1)
    shape = smooth(0.40, 0.60, blur(large(marks > 0), n * 0.52))
    light = smooth(0.35, 0.65, blur(large(marks == 2), n * 0.45))
    return fine.add_outline(white(shape, 0.40 + 0.60 * light), (6, 4, 8), width=0.55)


def distance(X, Y, kind, size, grow=0.0):
    """The shape of a node as a distance to its edge, in units, negative inside."""
    ax, ay, half = np.abs(X - CELL / 2), np.abs(Y - CELL / 2), size / 2 + grow
    if kind == "Notable":
        return np.maximum(np.maximum(ax, ay) - half, (ax + ay - half * 1.42) / 1.42)
    if kind == "Keystone":
        return np.maximum((ax + ay - half - 0.5) / 1.42, np.maximum(ax, ay) - half + 1)
    return np.hypot(ax, ay) - half


def node_layers(kind):
    size = SIZES[kind]
    X, Y = grid_of(CELL, CELL, FINE)
    d = distance(X, Y, kind, size)
    lit = np.clip(-(X + Y - CELL) / size, -0.6, 0.6)  # from the upper left
    edge = lambda at, soft=0.2: smooth(soft, -soft, at)
    dark = 0.008 + 0.010 * np.clip(-d / (size / 2), 0, 1)
    plate = still(np.stack([dark, dark * 0.9, dark * 1.5], -1), edge(distance(X, Y, kind, size, 1.1)), FINE)
    # White, to be tinted by the branch. Keystones and the start have a second ring.
    p = Piece(CELL, CELL, FINE, 7)
    p.add(np.maximum(distance(p.X, p.Y, kind, size), -distance(p.X, p.Y, kind, size) - 1.9), "steel", 0, 0.95, tint=(255, 255, 255))
    metal = p.render(False)
    grey = np.clip(metal[..., :3].mean(-1, keepdims=True) * 1.5 + 46, 0, 255)
    rim = np.dstack([np.repeat(np.uint8(grey), 3, 2), metal[..., 3]])
    if kind in ("Keystone", "Start"):
        rim = px.paste(rim, white(np.exp(-((d + 3.5) / 0.3) ** 2), 0.35), 0, 0)
    fill = white(edge(d + 1.8), 0.22 + 0.26 * smooth(-0.5, 0.5, lit) + 0.16 * np.exp(-((d + 3.0) / 1.4) ** 2))
    halo = white(np.exp(-np.maximum(d, 0) / 2.2) * 0.75 * (d > -0.4) * smooth(CELL / 2, CELL / 2 - 4, np.maximum(np.abs(X - CELL / 2), np.abs(Y - CELL / 2))))
    # Four corners of a frame around the node: what the keys and the mouse point at.
    half, arm = size / 2 + 3.0, max(4, size // 4)
    x, y = np.abs(X - CELL / 2), np.abs(Y - CELL / 2)
    corner = np.minimum(px.segment(x, y, (half, half), (half - arm, half), 0.75, 0.3), px.segment(x, y, (half, half), (half, half - arm), 0.75, 0.3))
    return {"plate": plate, "rim": rim, "fill": fill, "glow": halo, "cursor": fine.add_outline(white(edge(corner)), (6, 4, 8), width=0.5)}


def tree_atlas():
    icons = [icon(t) for t in ICONS]
    rows = FIRST_ICON_ROW + -(-len(icons) // COLUMNS)
    cell = CELL * FINE
    atlas = px.blank(cell * COLUMNS, cell * rows)
    for column, kind in enumerate(KINDS):
        for row, picture in enumerate(node_layers(kind)[name] for name in ROWS):
            px.paste(atlas, picture, column * cell, row * cell)
    for i, sprite in enumerate(icons):
        px.paste(atlas, sprite, i % COLUMNS * cell, (FIRST_ICON_ROW + i // COLUMNS) * cell)
    return atlas


# --- class_emblems.png: one cell of 64 for each class of Classes.json, in its order ----------------------------------

EMBLEM = 64
# In the order of Classes.json
PORTRAITS = ("Mage", "Warrior", "Guardian", "Assassin", "Summoner", "Reaper", "Ranger", "Alchemist")


def blade(a, foot, tip, width, ramp="steel", bevel=1.6):
    """A pointed blade from foot to tip, lit on one side of its ridge."""
    foot, tip = np.array(foot, float), np.array(tip, float)
    along = (tip - foot) / np.linalg.norm(tip - foot)
    side = np.array((-along[1], along[0])) * width
    neck = tip - along * width * 2.2
    a.solid(px.polygon(a.X, a.Y, [tuple(foot + side), tuple(neck + side), tuple(tip), tuple(neck - side), tuple(foot - side)]), ramp, bevel, 0.66)
    a.put(px.segment(a.X, a.Y, tuple(foot), tuple(neck), 0.6), ramp, 0.38)


def rod(a, p, q, r, ramp="wood", base=0.55, r2=None):
    a.solid(px.segment(a.X, a.Y, p, q, r, r2), ramp, max(r, r2 or r), base)


def gem(a, x, y, r, ramp):
    a.solid(px.circle(a.X, a.Y, x, y, r), ramp, r, 0.72, 0.8)
    a.put(px.circle(a.X, a.Y, x - r * 0.35, y - r * 0.35, r * 0.28), ramp, 1.0)


def mage(a):
    rod(a, (16, 56), (42, 22), 3.2, "wood", 0.55, 2.4)
    rod(a, (17, 50), (24, 57), 2.0, "gold")
    for angle in (-2.5, -1.6, -0.7, 0.2):
        tip = (44 + 13 * np.cos(angle), 18 + 13 * np.sin(angle))
        a.solid(px.segment(a.X, a.Y, (44, 18), tip, 2.6, 0.2), "arcane", 2.6, 0.7)
    gem(a, 44, 18, 8, "arcane")
    rod(a, (38, 27), (45, 30), 1.8, "gold")
    for x, y in ((19, 17), (55, 40), (31, 8)):
        a.put(px.segment(a.X, a.Y, (x - 3, y), (x + 3, y), 0.8), "arcane", 0.95)
        a.put(px.segment(a.X, a.Y, (x, y - 3), (x, y + 3), 0.8), "arcane", 0.95)


def warrior(a):
    blade(a, (24, 40), (56, 6), 6.5)
    rod(a, (15, 32), (34, 51), 2.8, "gold", 0.6)
    rod(a, (22, 43), (11, 54), 3.2, "leather")
    gem(a, 9, 56, 4.2, "gold")
    gem(a, 24.5, 41.5, 3.2, "blood")


def guardian(a):
    body = [(12, 10), (32, 6), (52, 10), (50, 34), (32, 58), (14, 34)]
    d = px.polygon(a.X, a.Y, body)
    a.solid(d, "gold", 3.0, 0.6)
    a.solid(d + 4, "steel", 7.0, 0.52)
    a.put(px.box(a.X, a.Y, 29, 14, 35, 48, 1) , "gold", 0.66)
    a.put(px.box(a.X, a.Y, 19, 22, 45, 28, 1), "gold", 0.66)
    gem(a, 32, 25, 4.5, "blood")
    for x, y in ((17, 14), (47, 14), (32, 52)):
        a.put(px.circle(a.X, a.Y, x, y, 1.6), "gold", 0.95)


def dagger(a, foot, tip, out):
    foot, tip = np.array(foot, float), np.array(tip, float)
    along = (tip - foot) / np.linalg.norm(tip - foot)
    side = np.array((-along[1], along[0]))
    blade(a, foot, tip, 4.2)
    rod(a, tuple(foot - side * 8), tuple(foot + side * 8), 2.0, "iron", 0.62)
    rod(a, tuple(foot - along * 2), tuple(foot - along * 12), 2.6, out)
    gem(a, *(foot - along * 14), 3.0, "poison")


def assassin(a):
    dagger(a, (20, 44), (54, 8), "leather")
    dagger(a, (44, 44), (10, 8), "leather")
    for x, y, r in ((32, 50, 2.6), (32, 57, 1.8)):
        a.put(px.circle(a.X, a.Y, x, y, r), "poison", 0.75)


def summoner(a):
    rod(a, (32, 6), (32, 16), 3.4, "wood")
    a.solid(px.circle(a.X, a.Y, 32, 17, 6), "gold", 3, 0.55)
    bell = [(24, 18), (40, 18), (44, 26), (45, 38), (53, 46), (53, 50), (11, 50), (11, 46), (19, 38), (20, 26)]
    a.solid(px.polygon(a.X, a.Y, bell), "copper", 9.0, 0.55, 0.7)
    a.put(px.box(a.X, a.Y, 11, 46, 53, 50, 1), "gold", 0.62)
    a.solid(px.circle(a.X, a.Y, 32, 55, 5), "iron", 4, 0.55)
    # A skull in the metal.
    a.solid(px.circle(a.X, a.Y, 32, 31, 7.5), "bone", 4, 0.66)
    a.solid(px.box(a.X, a.Y, 28, 35, 36, 41, 1.5), "bone", 2, 0.6)
    for x in (29, 35):
        a.put(px.circle(a.X, a.Y, x, 31, 2.2), "frost", 0.7)
    a.put(px.segment(a.X, a.Y, (32, 34), (32, 36), 0.8), "bone", 0.1)


def reaper(a):
    rod(a, (46, 12), (18, 58), 2.8, "wood")
    edge = px.curve([(48, 14), (30, -2), (4, 18), (4, 36)], 24)
    inner = px.curve([(46, 22), (30, 12), (14, 20), (4, 36)], 24)
    a.solid(px.polygon(a.X, a.Y, edge + inner[::-1]), "steel", 3.0, 0.68)
    a.put(px.polyline(a.X, a.Y, inner, 0.7), "blood", 0.6)
    a.solid(px.circle(a.X, a.Y, 45, 15, 4.5), "iron", 3, 0.6)
    for x, y, r in ((8, 44, 2.4), (10, 51, 1.6)):
        a.put(px.circle(a.X, a.Y, x, y, r), "blood", 0.6)


def ranger(a):
    a.solid(px.polyline(a.X, a.Y, px.curve([(16, 6), (56, 8), (58, 48)], 24), 2.8), "wood", 2.8, 0.6)
    a.put(px.segment(a.X, a.Y, (16, 6), (58, 48), 0.7), "bone", 0.8)
    rod(a, (10, 54), (44, 20), 1.6, "wood", 0.7)
    blade(a, (42, 22), (56, 8), 4.6, "steel", 1.2)
    for dx, dy in ((0, 0), (5, -5)):
        a.solid(px.polygon(a.X, a.Y, [(10 + dx, 54 + dy), (4 + dx, 50 + dy), (10 + dx, 46 + dy), (15 + dx, 49 + dy)]), "blood", 2, 0.6)
        a.solid(px.polygon(a.X, a.Y, [(10 + dx, 54 + dy), (14 + dx, 60 + dy), (18 + dx, 54 + dy), (15 + dx, 49 + dy)]), "blood", 2, 0.5)
    gem(a, 46.5, 17.5, 0.1, "steel")


def alchemist(a):
    rod(a, (32, 10), (32, 26), 6.0, "glass", 0.5)
    a.solid(px.circle(a.X, a.Y, 32, 40, 19), "glass", 9, 0.5, 0.7)
    liquid = (px.circle(a.X, a.Y, 32, 40, 15.5) < 0) & (a.Y > 36 + 2 * np.sin(a.X / 4))
    a.put(liquid, "poison", a.lit(px.circle(a.X, a.Y, 32, 40, 15.5), 8, 0.62))
    for x, y, r in ((27, 46, 3.2), (38, 43, 2.2), (34, 51, 1.6), (33, 31, 1.6), (29, 24, 1.2)):
        a.put(px.circle(a.X, a.Y, x, y, r), "poison", 0.95)
    a.solid(px.box(a.X, a.Y, 24, 9, 40, 14, 1.5), "glass", 2, 0.66)
    a.solid(px.box(a.X, a.Y, 26, 2, 38, 10, 2), "cork", 3, 0.55)
    a.put(px.segment(a.X, a.Y, (20, 32), (19, 42), 1.3), "glass", 1.0)


EMBLEMS = (mage, warrior, guardian, assassin, summoner, reaper, ranger, alchemist)


def portrait(name):
    """The head of a hero, as the altarpiece shows it, on a dark ground and round."""
    import hud
    side = EMBLEM * FINE
    face = np.asarray(Image.open(hud.FORGED / "altar" / f"face_{name}.webp").convert("RGBA")).astype(float)
    solid = face[..., 3:] / 255
    whole = np.dstack([face[..., :3] * solid + np.array((24, 17, 25)) * (1 - solid), np.full(face.shape[:2], 255.0)])
    picture = fine.resized(whole.astype(np.uint8), side, side)
    X, Y = np.meshgrid(*(np.arange(side) + 0.5,) * 2)
    picture[..., 3] = np.uint8(picture[..., 3] * smooth(side * 0.478, side * 0.465, np.hypot(X - side / 2, Y - side / 2)))
    return fine.add_outline(picture, (6, 4, 8), width=0.7)


def class_emblems():
    """Who can be played shows the face, the others the sign that they will have."""
    side = EMBLEM * FINE
    out = px.blank(side * len(EMBLEMS), side)
    for i, draw in enumerate(EMBLEMS):
        if i < len(PORTRAITS):
            picture = portrait(PORTRAITS[i])
        else:
            art = px.Art(EMBLEM)
            draw(art)
            picture = fine.resized(art.resolve(outline=True), side, side)
        px.paste(out, picture, i * side, 0)
    return out


def main():
    for name, paint in (("tree_atlas", tree_atlas), ("class_emblems", class_emblems)):
        picture = paint()
        path = OUT / f"{name}_x{FINE}.png"
        fine.save(picture, path)
        print(f"{path.name}: {picture.shape[1]} x {picture.shape[0]}, {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
