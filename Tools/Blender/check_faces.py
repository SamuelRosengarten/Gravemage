"""Checks, without Blender, that the faces of the land's props look outwards: the game does not draw backs. Exits with 1 if not.

A closed piece whose volume is negative is inside out. Open pieces (bark, moss, hollow ends) have no volume: for them, look at
kit_sheet.py, which hides backs as the game does.
"""

import random
import sys

import kit
import kit_forest as forest
import kit_altar as altar
import kit_river as river
import kit_siege as siege
import kit_wilds as wilds
import rpg_mesh as shapes

PROPS = [lambda: kit.pine(11, 640), kit.crate, kit.barrel, lambda: forest.red_tree(1), lambda: forest.bare_tree(3), lambda: forest.boulder(1), lambda: forest.stump(1),
         lambda: forest.fallen_log(1), lambda: forest.roots(1), lambda: forest.brambles(1), lambda: forest.giant_thorn(1), lambda: forest.mushrooms(1), lambda: forest.great_mushroom(1),
         lambda: forest.tent(1), forest.cart, forest.campfire, forest.well, lambda: forest.palisade(1), lambda: forest.barricade(2), lambda: forest.lantern_post(1), lambda: forest.cairn(1),
         lambda: river.menhir(4), lambda: river.trilithon(1), lambda: wilds.saint(1), lambda: wilds.wayside(1),
         kit.brazier, kit.lantern, lambda: kit.rubble(1), kit.gibbet, lambda: kit.spike(1), kit.wheel, lambda: kit.candles(1), lambda: kit.dead_tree(1), forest.signpost, forest.milestone,
         lambda: forest.kerb(1), lambda: forest.hanging_tree(1),
         lambda: forest.impaled(1), forest.flayed_rack, lambda: forest.corpse(0), lambda: siege.gallows_arm(1), lambda: siege.gallows_triple(1), lambda: siege.gallows_mast(1), siege.scaffold,
         lambda: siege.catapult(1), lambda: siege.trebuchet(1), siege.siege_tower, lambda: siege.wagon(1), siege.ram, lambda: siege.stakes(1), lambda: siege.mantlet(1), lambda: siege.pillory(1),
         lambda: siege.stocks(1), lambda: siege.ladder(1), lambda: siege.cage(1), lambda: river.boat(1), lambda: river.deck(1), lambda: river.rail(1), lambda: river.hut(1), lambda: river.hut(2),
         lambda: river.net_catch(1), lambda: river.hung_cocoon(1), lambda: river.eggs(1), lambda: river.mooring(1), lambda: river.gallows(1), wilds.toll_tower, wilds.calvary, wilds.chapel,
         lambda: wilds.wheel_mast(1), lambda: wilds.grave_earth(1), wilds.coach, lambda: wilds.stall(1), lambda: wilds.span(1), wilds.hand_fountain, lambda: altar.pier(1), lambda: altar.mourner(1),
         lambda: altar.sarcophagus(1), lambda: altar.bone_pillar(1), lambda: altar.skull_heap(1), lambda: altar.candelabrum(1), altar.organ, lambda: altar.pew(1)]
CARDS = {"leaf_spray", "pine_bough", "tent_cloth", "the_dead", "reeds", "web", "fish_net"}


def pieces(part):
    """Faces that hang together, by the places of their corners."""
    parent, name = {}, lambda v: tuple(round(c, 3) for c in v)

    def find(k):
        while parent.setdefault(k, k) != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    faces = [(m, tuple(name(part.verts[i]) for i in f)) for f, m in zip(part.faces, part.materials) if m not in CARDS]
    for m, f in faces:
        for q in f[1:]:
            parent[find((m, q))] = find((m, f[0]))
    groups = {}
    for m, f in faces:
        groups.setdefault(find((m, f[0])), []).append(f)
    return [(key[0], group) for key, group in groups.items()]


def main():
    wrong = 0
    for make in PROPS:
        random.seed(1)
        part = make()
        for material, faces in pieces(part):
            edges, places = {}, [q for f in faces for q in f]
            for f in faces:
                for a, b in zip(f, f[1:] + f[:1]):
                    if a != b:
                        edges[a, b] = edges.get((a, b), 0) + 1
            closed = all(edges.get((b, a)) == n for (a, b), n in edges.items())
            middle = tuple(sum(q[k] for q in places) / len(places) for k in range(3))
            volume = 0.0
            for f in faces:
                f = [shapes._sub(q, middle) for q in f]
                for i in range(1, len(f) - 1):
                    volume += sum(a * b for a, b in zip(f[0], shapes._cross(f[i], f[i + 1]))) / 6
            if closed and len(faces) > 2 and volume < -0.5:
                wrong += 1
                print(f"{part.name}: {material} of {len(faces)} faces at {[round(c) for c in middle]} is inside out ({volume:.0f})")
    print(f"{len(PROPS)} props checked, {wrong} closed piece(s) inside out")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
