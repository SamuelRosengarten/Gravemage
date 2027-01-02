# Better looking and faster: the plan after 0.9

Asked for by the user on 2027-01-02: way better graphics, way better models, and speed at the same time. The user said yes on 2027-01-02. The first part comes from reading `Saved/Test/costs` (thicket, 4K Balanced, build 0.7.1) and from laying our grove beside `docs/art/target.jpg`.

**Decided by the user on 2027-01-02: only the environment, the land and its models. Heroes and monsters stay as they are.** What is written below about figures waits until they ask for it.

## Where a frame goes (26 ms)
| Part | ms |
| --- | --- |
| MegaLights, all lamps | 6.8 |
| Upscaling to 4K with FSR | 4.0 |
| Shadow of the moon, filtered | 2.2 |
| Asking the card what is hidden, one query for each thing | 1.25 |
| Mist, glow and other see-through things | 1.2 |
| **All models drawn (base pass)** | **1.2** |
| Depth of field, in the middle of the game | 0.8 |
| `M_RPG_Pixelate`, which now only draws outlines | 0.65 |
| Lumen, beside the rest on the second queue | 9.0 |

So triangles are cheap and light is dear. Models can become far richer; their price shows up in shadows and in the ray tracing scene, which already goes over its budget in the log on screen.

## Speed first, in this order, each measured alone at 4K
1. Profile 0.9 again in five places. The table above is one version old.
2. Hidden things by the depth picture (`r.HZBOcclusion 1`) instead of single queries. About 1 ms.
3. No depth of field while playing, only in the bag and the forge. About 0.8 ms.
4. FSR against TSR against DLSS, speed and picture. The package has no DLSS, because it is a beta that NVIDIA does not want shipped: for the user's own copy it may be used.
5. Lamps: at most 12 in view, smaller reach. 2 to 3 ms.
6. Small plants and rubbish out of the ray tracing scene and out of the shadows.
7. Nanite for stone, wood, ground and weapons. Not for leaves that are cut out of a picture or bend in the wind: for these Epic says it is dear. Real leaf shapes instead.

Goal: 14 ms after this, of which 2 are spent on the look.

## What the goal picture has and we do not
1. **One warm light against cold shadow.** Ours is blue and purple everywhere. Each place gets one key light, the rest goes down.
2. **Ground that shows.** Theirs is earth and stones with plants at the edges; ours is an even carpet of red plants. Half the plants away, stones and roots with real height.
3. **Quiet colours.** Only blood, mushrooms, spells and the hero may be strong. The red plants and the blue of the Mage are too loud.
4. **Small forms.** Ours are smooth large shapes with a pattern on them: thorns are plain cones, cloth has no folds or seams. At 4K the hero is blurred.

## Models
- Three sizes of form in everything: silhouette, parts, wear (chips, stitches, grain, folds).
- As many painted pixels for each centimetre of a model as the screen shows at the nearest zoom. Measure it, then choose 1K or 2K.
- Heroes and bosses 60,000 to 120,000 triangles, monsters 40,000, trees and great props 50,000 with Nanite. Three steps of distance for whatever moves.
- Order: what is on the screen most. Mage, his wand, three monsters of the Blackwood, oak, arch, boulder, thorns, ground. Then the other heroes and bosses, then the other kits.

## The proof, before anything is rolled out
The clearing at (2700, 6900) was approved after 0.8 and is close to the goal picture. **The rest of the land falls behind it.** So the proof is the grove with its fire at (4020, 8300), an ordinary place, at 4K and 16 ms. Three rounds at most. The user says yes, or what is missing. Only then the land, kit by kit.

## Light, solved on 2027-01-02
The user: in our ordinary places "everything blends together". Measured with `Tools/Test/picture.py` against the goal picture: our light was blue (-9 to -28, goal +15), our shadows too (-15 to -20, goal -1), colours twice as strong (23 to 26, goal 14), hardly anything bright (1 to 4% of the picture, goal 12%). The cause: a strong blue moon and a blue light without shadows over all of the land, and blue lamps hung into the stages on top.

Now: `CALM` in `Tools/Blender/openwood.py` is one warm low sun that falls in patches through leaves (`M_RPG_Canopy`, a light function; `Canopy`, `CanopySize`, `CanopyOpen` of the look), shadows of dark neutral sky, colours at 0.84. Each place has its own sun. Old road: 29% black, contrast 4.6, colours 15, against 30, 4.4 and 14 in the goal. It costs no time: 15.8 to 18.8 ms.
- Change light: LOOK of the module, then `python Tools/Data/relight.py`. Nothing has to be built.
- Try light in the game: `Tools/Test/looks.py`. Judge it: `picture.py`. Do monsters stand out: test `fight_light` at 4K.

## Measured on 2027-01-02 (`Tools/Test/speed.py`, grove of the clearing, 4K)
The user plays Quality with FSR: 26.4 ms. The editor has DLSS and the package had none, so all times before this day were too good for the package.

| Inner picture | DLSS | FSR | TSR |
| --- | --- | --- | --- |
| 50% | 17.2 | 18.2 | 18.0 |
| 59% | 20.2 | 22.0 | 22.0 |
| 67% | 23.5 | 25.3 | 25.7 |

Done: DLSS with 0.85 of the rows and in the user's own copy only (`package.ps1 -Dlss`), hidden things by the depth picture, no depth of field while playing. Five places at Balanced: 18.5 to 21.8 before, 15.7 to 17.8 after. Single ways that bring less than 1 ms each: lamps with one sample 0.7, mist 0.6, outlines 0.6 (they could be drawn before the upscaling), see-through things 0.8. Lumen without ray tracing is slower.

## After the new models (0.9.3)

- Nanite for all solid models: clearing 20.2 instead of 20.3 ms, so it stays off.
- `r.LumenScene.SurfaceCache.CardCaptureRefreshFraction` 0.125 to 0.02: 1.4 ms less, and the worst frames 23.3 to 19.0 ms.
- Dark places got more sky and a little more exposure of their own, so that the black share stays near the 30% of the goal picture.

## Jobs that share no files
| | Job | Needs the PC |
| --- | --- | --- |
| A | Speed, steps 1 to 7 | tests, builds |
| B | Ground, plants, light of the grove | Blender, import |
| C | Oak, arch, boulder, thorns | Blender |
| D | Mage, wand, three monsters: stopped, not wanted now | |

Blender and Unreal run only when the user does not play. At most two Blenders at a time.
