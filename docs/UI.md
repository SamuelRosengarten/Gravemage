# The interface, made anew

Asked for by the user on 2027-01-01: "a crazy good looking UI for the character and the minimap and the map and everything else". Until now: flat dark boxes with a thin gold line, small text, empty space, a map that is nearly black, a tree of thin lines. Only the forge and the character have presence, because they show a thing and not a table.

## Idea: the altarpiece
Everything belongs to one object: a **black altarpiece**, carved, burnt, mended with bone and silver, with wax and dried blood in its corners. Opening any menu opens its wings. One menu with wings for Character, Forge, Tree, Map and Book, to be turned with the shoulder buttons or Tab, always in the same frame and with the same place for the same thing. No screen is a box that floats in the air.

- **Each screen shows one great thing**, lit like a painting: the hero, the weapon, the tree, the land. Words stand beside it, never over it.
- **Materials, not lines.** Carved wood, tarnished silver, bone, parchment, leather, wax, with light from one side, rendered in Blender like `hud.png`. Gold is rare: it means "this is yours to take". Red means blood, life and danger, and is no button colour.
- **Three sizes of letters**, and no more: a title in the black letter, names, and text. Nothing below 22 pixels high at 4K for what has to be read, 30 for what matters. Numbers that are compared stand in one column.
- **Calm middle, rich edge.** Ornament lives at the rim and the corners, where nobody reads.
- **It moves.** Wings open, wax drips, candles flicker, the chosen thing comes closer, a new thing shines once. 0.15 to 0.25 s, never in the way of the next key.
- **Original.** Not the concept picture of the user, and no copy of Diablo or Elden Ring.

## Screens
| Screen | The great thing | What is new |
| --- | --- | --- |
| HUD | The fight | Top left stays (the user's decision), smaller, quieter, one silhouette with depth. Health reads at a glance: a wide vessel of blood whose surface moves. Stamina and resource slimmer. Art of the class as a seal with its charge. The bottom of the screen stays empty |
| Small map | The land | A round window of carved silver with the painted land in it, signs that differ by shape and not only by colour, a mark for north |
| Map | The land as a painted panel in the altarpiece | Parchment and paint at four pixels a unit. What is unknown is unpainted wood with a faint drawing, not black. Bosses as small painted portraits with their seal, heights as shading |
| Character | The hero, full height | Slots around the body where they are worn, with a line to the part. Stats in three groups: lives, strikes, moves. Comparison beside the thing that is looked at: better and worse at once |
| Forge | The weapon | On the anvil in the middle, with silver threads to its six places; what it does stands on parchment at the right. A merge shows the new weapon between its parents, green where it is better and red where it is worse. Heat is a trough of coals with two golden claws, a blow is a ring that closes on a golden one |
| Book | What blows say to each other | Two leaves of parchment; what was not seen yet is an empty niche |
| Title | Seraphine before the blood moon, over her castle | Four layers that move against each other, mist, embers; the name carved in bone |
| Tree | A carved tree of bone with sap of blood, which fills as it grows | Branches have pictures of their own. Great nodes are medallions. The paths of the art are three great branches at the top |
| Watchfire | The fire | A shrine with five doors: grow stronger, tree, art, rest, travel. What cannot be done is behind bars |
| Boss bar, pick-ups, messages, hints, death, pause, settings, title, class choice | - | Same materials, same letters. Eight classes as eight painted saints in the altarpiece |

## How it is checked
At 3840 x 2160 (`ui4k`) and at 1920 x 1080. Side by side with the picture of the screen before. Read from two metres away, without colours (grey), with mouse, keys and gamepad. The HUD costs at most 0.4 ms, a menu at most 1 ms.

## How it is made
Pictures of it: `docs/art/ui/`. Words that belong to one thing stand on **parchment** in ink, numbers and lists stand on **dark oak**. Hands of bone hold the wings open. What is under the hand catches fire along its edge (embers in burnt wood), what is chosen has golden claws. Worth is told by light and by the number of stones in the rim of a slot.

| What | Where |
| --- | --- |
| Carving: heights, materials, wear | `Tools/UI/relief.py`, scenes in `altar.py`, the tree in `altar_tree.py` |
| Light | `Tools/Blender/ui_relief.py` (processor only), faces of bosses and heroes `ui_portraits.py` |
| Sheets for the game | `python Tools/UI/make_altar.py`: `altar_0.png` to `altar_3.png`, `altar.json`, `altar_boards.jpg`, `altar_tree.jpg`, `altar_sap.png`, `altar_tree.json` |
| The map | `python Tools/UI/make_world_map.py`, two minutes, nothing to change by hand when places move. Things on it: `map_things.py` |
| Design pictures | `python Tools/UI/mock.py <Saved/Test> <out> character map tree altarhud altarfire altarclass --height 2160` |
| Check after every change | `python Tools/UI/check_altar.py`: names that the code asks for and the sheets do not have, sizes, places of the tree |
| In the game | `UI/Art/RPGAltar.h` is the kit, `FRPGArtPainter::Carved` draws one part, `UI/Map/RPGMapSheet` the land |

To change a scene: `python Tools/UI/altar.py draft <scene>`, look at `Tools/UI/out`, then `draw <scene>` and `make_altar.py`. A new wing: paint everything, `RPGAltar::Frame` last, mouse through `RPGAltar::ToField`, other wings through `URPGShellComponent::Turn`. A screen that is no wing gives the frame a `Title`.
