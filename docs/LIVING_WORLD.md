# The world answers

Asked for by the user on 2027-01-01: physics and realism. Everything that stands around reacts to attacks, by what it is made of and by what hits it.

**How it works.** Every attack of players, enemies and bosses tells the world where it struck (`FRPGWorldStrike` in `Core/RPGEventSubsystem.h`). `URPGSceneryComponent` knows every prop of the places that are there, finds those within reach, and lets each of them answer. `Content/Data/Scenery.json` says what a prop is by the beginning of its name, so a new land only needs rows.

| | Tree | Bush | Wood | Stone |
| --- | --- | --- | --- | --- |
| Which | pines, red trees, dead and burnt ones | shrubs, brambles, reeds, ferns | crates, barrels, carts, fences, stakes | boulders, rubble, cairns, graves |
| A blow | Shakes, loses leaves and splinters. After enough of them it cracks and falls away from the blow, hits whoever stands under it, and lies there | Shakes. A blade cuts it | Is pushed and tumbles, heavy blows break it | Chips and sparks |
| Fire close by | Smokes for a while. Twice is enough to light it | the same, sooner | the same | Soot |
| Fire on it | Burns from the bottom up for about 15 seconds, turns black, and falls or stays as a burnt one. Jumps over slowly, and never to more than a few | Gone in 4 seconds, leaves ash | Burns for 8 seconds and collapses | Soot |
| Ice | Turns white and stiff for 12 seconds, puts out a fire. A heavy blow shatters it | the same, every blow shatters it | the same | White |
| Lightning | Splinters, and lights it on a direct hit | Lights it | Lights it | Sparks |
| Void | Leans in | Leans in | Is dragged | Leans in |
| Nature | Sprouts for a moment | Grows | Roots | Moss |

- **Recoil:** a caster who sets off something giant is thrown back and rolls. It belongs to the attack (`Recoil` in `Spells.json`).
- **Limits:** walls and ways stay as they are, whatever falls. What is broken stays so until the place is left for good or the next night. At most 24 things move and 14 burn at the same time. No fire costs more than a lamp.
- **Fair:** burning and falling things hurt enemies, not the player.
