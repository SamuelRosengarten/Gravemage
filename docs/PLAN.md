# Plan: from 4 to 8 or 9 out of 10

Asked for by the user on 2027-01-01 after 0.7, second version: more detail, and **harder, like Dark Souls**. Waits for their yes. Each step ends with a build that they play, and the next one starts from what they say.

## 1. What is wrong, measured

The user plays at 3840 x 2160 on an RTX 3060, setting Ultra, upscaler FSR. Everything so far was tested at 1080p.

| | Now | Goal |
| --- | --- | --- |
| Pixel grid at 4K | every dot is 2 x 2 pixels of the screen | none |
| Frame in the mushroom thicket, 4K Ultra | 80 ms, 12 frames a second | 16 ms, 60 frames |
| The same, two thirds and half of the inner resolution | 46 and 37 ms | |
| The same, half, and effects on High | 29 ms | |
| Seconds for a kill, two bots | 1.3 and 2.6 | 4 to 8 |
| Deaths in 49 fights | 0 | see 4 |
| One monster piece against one point in the tree | +10 to 60% against +3% | the same size |
| Different things to build with | 52 weapons, 24 pieces, 7 hearts, 8 grips | see 5 |

(Measured off screen in the editor with TSR. The packaged game with FSR will differ a little.)

## 2. Resolution and picture

**2.1 The chain.** The world is drawn at an inner size, an upscaler makes it as large as the screen, then comes the finishing pass.
- The finishing pass loses its 1080 rows. It works in real pixels of the screen, whatever the screen is. What stays is what helps to see: the soft dark halo and the thin rim of light around figures, both smooth now and as wide at 1080p as at 4K.
- The hard black line around every stone and blade of grass goes. It made the speckles.
- Inner size follows the screen instead of a fixed share:

| Setting | On 4K | On 1440p | On 1080p | For |
| --- | --- | --- | --- | --- |
| Performance | 1080p | 960p | 720p | 90 frames and more |
| **Balanced, default** | 1270p | 1080p | 900p | 60 frames on an RTX 3060 |
| Quality | 1440p | 1260p | 1080p | 45 to 60 frames |
| Ultra | 2160p | 1440p | 1080p | newer cards |

- New: a limit for frames, and a switch that lowers the inner size for a moment when a fight gets heavy. The first start picks the setting by the card and the screen.
- Every picture I check from now on is taken at 4K.

**2.2 Everything that is still drawn in pixels.** The filter is not the only thing:
- **Attack effects** are sheets of pixel art. They are drawn again smooth, at four times the size, with light and smoke that fade into the ground.
- **Interface:** letters, icons and frames are pixel art made four times larger on a 4K screen. New painted icons at 256, a sharp book letter with a free licence (OFL), and frames drawn for 4K.
- **Blood and gibs:** smooth edges, wet shine, no square drops.

**2.3 More detail where it is seen.** From the camera of the game a hero is about 230 pixels tall at 4K. There, shape and light count more than larger textures. In the forge and the bag the same hero fills the screen, and there textures count.
- Heroes, bosses and weapons: 2K paint and bumps, two to three times the triangles at faces, hands, cloth edges and blades.
- Ordinary monsters and large props: sharper bumps, cavities, edges that are worn.
- Ground: no carpet of grass. Bare earth, stones, roots, leaves, puddles and moss with real height, grass only in clumps. Large patches differ, so that no repeat is seen.

**2.4 Light, the largest step towards `docs/art/target.jpg`.** One strong warm or cold key light for each place, deep blue shadow beside it, mist in layers, light through leaves, glow that colours the ground around it. Fewer lamps, each with a reason.

**2.5 Speed: from 80 to 16 ms.** In this order, each one measured at 4K:
1. Inner size, see 2.1: 80 to about 40.
2. Lights: at most 12 in view, 3 with moving shadows. Old lanes have 40.
3. Shadows kept from frame to frame where nothing moves, grass without shadows of its own.
4. Grass and leaves: fewer layers, less to draw far away.
5. Indirect light at a lower cost, made for a camera that always looks down.
6. Models in three steps of distance, effects with a budget, no stutter when a place is loaded.

**Proof:** one clearing, beside the goal picture, at 4K and 60 frames. The user says yes or what is missing. Only then the whole land.

## 3. The goal: the red thread

- A short opening: Seraphine has sewn the forest shut with the blood of four prisoners. Who wants to leave has to cut her four knots. That is why one goes to each stronghold.
- **The thread** lies on the ground, thin and glowing, from the player to the chosen goal. It is chosen on the map. Without a choice it leads to the nearest knot that one is strong enough for.
- One line at the edge of the screen: what, how far, how dangerous.
- Four lights in the sky, one over each stronghold, seen from everywhere. Each goes out with its boss, and the land around it changes: the river sinks, the hanged are cut down, the fires die.
- Landmarks at each fork, and every road ends at something: a fight, a chest, a piece, a shortcut.
- Shortcuts: gates, ladders and bridges that open from the far side and lead back to a watchfire.

## 4. Harder, like Dark Souls

**Rule:** every death is the player's own mistake and can be seen coming. Hard by danger and patience, not by monsters with endless health.

**4.1 The player**
- **Stamina**, a green bar for everyone. Strikes cost 12 to 35 by the weight of the weapon, the dodge roll 25, blocking costs by the blow. It comes back after 0.6 seconds. Empty means: no dodge. The bar of the class stays for the large attack.
- **Strikes commit.** Once begun they are finished, and there is no walking away from a greatsword. Dodging gets out only before the blow falls.
- **The dodge** becomes a roll: 0.28 seconds untouchable, then 0.2 in which one can be hit. Several in a row get worse.
- **The flask** instead of bags of potions: three sips, later up to eight. A sip takes 0.9 seconds, slows the walk and heals 45%. Only watchfires fill it. Today one can carry 20 of each kind and drink every 1.5 seconds.

**4.2 Blood, levels and death**
- Kills give **blood**. It is spent at watchfires for levels, and for work in the forge.
- Whoever dies leaves all of it at that place and wakes at the last fire, with every camp alive again. One way back to it. Dying before that loses it.
- Travelling between fires only after the first knot is cut.

**4.3 Monsters**
- Fewer and worse: 3 to 6 in a camp instead of up to 9, each of them a danger.
- An ordinary blow takes 20 to 30% of life, a heavy one 45%, a grab more. Today it is about 10 to 15%.
- Each kind learns three or four attacks: a delayed one, a chain, an answer to drinking, an answer to circling. Shields that have to be opened, archers that retreat, brutes that cannot be pushed.
- Two strike at once, a third may shoot. The others circle and wait.
- **Balance of the body:** blows wear it down, and it recovers. When it breaks, the monster kneels for two seconds and can be **executed**, very bloodily. The same happens to the player who blocks for too long.
- Ambushes, traps, and things that lie among the dead until somebody is close.

**4.4 Bosses**
- All five get three phases and 7 to 9 attacks, with delays and chains that punish rolling too early. Mist closes the place. No healing by circling around.
- Goal for a player on the first run: 3 to 8 tries for each, and 2 to 4 minutes for the fight that is won.
- Bodies tell what comes. Red shapes on the ground stay only for what falls from the sky.
- Each boss leaves its soul: spend it for a weapon or a piece that nothing else gives.

**4.5 Levels and the tree**
- At the end of the land half of the strength comes from the tree, a third from the weapon, the rest from pieces.
- About 40 points for each class that are all felt, at least 8 to 12%, and 12 that change how one plays (a second roll, blows that take stamina from the enemy, a last stand).
- Pieces give behaviour, not raw damage. The strongest mixes from now go down by about two thirds.

**4.6 How it is measured.** Bots that see and react like people (0.25 to 0.35 seconds, mistakes) in three grades. An average one has to die 15 to 30 times in the whole land. Every attack has a tell of half a second or more, checked by a script.

## 5. The big crafting patch

| | Now | Then |
| --- | --- | --- |
| Weapons of Warrior, Guardian, Assassin | 11 each | 33 each |
| Weapons of the Mage | 19 | 57 |
| Monster pieces | 24 | 60 |
| Hearts / grips | 7 / 8 | 14 / 16 |
| Engravings, change the attack of the weapon | 0 | 24 |
| Oils, for the next fights | 0 | 12 |
| Hats, robes and rings that take pieces | 0 | all, 45 in all |
| Secret recipes | 0 | 40 |
| Reactions | 10 | 24 |

**5.1 What makes weapons different.** Each family gets kinds with their own chain of blows, so that a new one is a new way to fight and not a new number: for the Warrior greatsword, axe, hammer, spear, chain blade, anchor; for the Guardian sword, mace, short spear, and tower, round and spiked shields; for the Assassin daggers, claws, hooks, needles, throwing blades; for the Mage staffs, wands, books, censers. Each weapon has its own model, attack, sound and one line about whose it was.

**5.2 Forging with the hands**
1. Choose head, grip and heart. 2. Heat: hold the bellows, the metal tells by its colour when it is right. 3. Strike: three to five blows in time, where the metal glows. 4. Quench in water, blood or oil: each does something else. 5. The weapon is lifted up and shown.
- Good work gives up to 12% and a mark of the smith. Bad work never destroys anything.

**5.3 Worth searching for.** Recipes are riddles in the book ("What the ferryman lost, in the hand of the one who waits"). The land holds the answers. Upgrading needs blood and stones from certain places, up to +5, and the boss souls for the last step.

**5.4 The place itself.** Camera moves to each step, sparks and heat in the air, the piece is pressed in by hand, 4K close up, a sound for each step.

## 6. The other four classes

| | Weapons (33 each) | Plays like |
| --- | --- | --- |
| Summoner | bells, lanterns, skulls on chains | raises the dead of the fight, sends them, sacrifices them. Weak alone |
| Reaper | scythes, sickles, flails | pays with life and drinks it back. Strongest when nearly dead |
| Ranger | bows, crossbows, traps | keeps away, pins, rope and pit. Poor when caught |
| Alchemist | flasks, mortars, syringes | changes the ground, mixes puddles, poisons itself to grow |

Each: a body of its own with about 20 clips, portrait, bar, tree, voice, and a bot that can play it. Summoner and Reaper first, then the other two.

## 7. Order, and what the user gets

0. **Room and a new home.** Away: 61 finished worktrees (all merged), what Unreal makes again, old test pictures, demos 0.2 to 0.6 and test copies: about 52 GB on C, 11 GB on D. The project moves to `D:\Games\Gravemage`, is built there once, and only then the old folder goes. The guard on this PC lets only the user delete folders: one file to double-click.
1. **0.7.1, at once:** no pixel grid, right inner size for 4K, new settings. Small and safe.
2. **The clearing** at 4K, for approval.
3. **0.8, the hard one:** whole land in the new look, 60 frames, stamina, blood, flask, new monsters and bosses, tree, red thread.
4. **0.9, the forge:** everything in 5.
5. **0.10:** Summoner and Reaper. **1.0:** Ranger and Alchemist, and a last round over everything.

## 8. Four agents

| | 0.8 | 0.9 | 0.10 and 1.0 |
| --- | --- | --- | --- |
| A, picture | finishing pass, light, speed, effects | models of weapons and pieces | bodies and clips |
| B, land | ground, plants, props, shortcuts, thread | where things are found, recipes in the land | weapon models |
| C, combat | stamina, roll, flask, blood, balance of the body, tree | kinds of weapons, chains, attacks | Summoner, Ranger |
| D, foes | monsters, bosses, bots that measure | forging by hand, armour, interface in 4K | Reaper, Alchemist |

The lead merges, builds and tests together, looks at every picture at 4K, and sends back what does not hold beside the goal picture.

## 9. What is done means
- **Picture:** at 4K beside `docs/art/target.jpg`, and the user says 8 or more.
- **Speed:** 16 ms at 4K Balanced in the five heaviest places, nothing above 25.
- **Hard:** the bots die as often as 4.6 says, and the user says it is hard and fair.
- **Forge:** ten minutes in it without reading anything, and the wish to go out for one more piece.
- Nobody can promise a mark out of ten beforehand. What can be promised: nothing is rolled out over the land before the user has approved one finished piece of it.
