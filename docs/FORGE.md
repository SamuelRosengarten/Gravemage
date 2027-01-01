# The forge

Decided by the user on 2027-01-01 after playing 0.6: the anvil with its tabs was bad. Crafting is now the heart of the game. Weapons are put together from parts, and each blow of the chain gets a piece of a monster. Merging stays. Oaths, honours, shames, heirs' temper strikes and the family page are gone. Built on 2027-01-01.

**In one sentence:** build the weapon with your hands, give each of its three blows a life, and try it at once.

## What a weapon is

| | Comes from | Decides |
| --- | --- | --- |
| **Head** | the weapon it was broken from | its own attack (right mouse), damage, and how the striking end looks |
| **Grip** | the same | tempo and reach of the chain, and how the handle looks |
| **Heart** | bosses, chests, Wanderers, and weapons above Common | the element of all blows, the glow in the blade, and its light on the ground |
| **Blow 1, 2, 3** | monsters | one piece each: what that blow does besides hurting |

- Any head fits any grip of the same class. Every combination has a model: the two halves of the weapons that exist.
- The weapon itself is the head, and its grip is learned the moment it is picked up, so nothing has to be broken. Nothing is ever lost: parts and pieces lie on the wall of the forge, not in the bag, can be taken out again for nothing, and are never used up. A second one of the same kind makes it stronger (rank II, III).
- A weapon starts with the head and grip of its row and empty blows. Old saves: every weapon keeps its attack, and trophies become pieces.

### Grips (`Content/Data/Parts.json`, `"Slot": "Grip"`)
Bone: 18% faster, 8% less damage. Iron: 20% more damage, 12% slower. Rope: 22% more reach. Thorn: critical hits 8% more often. Wax: every third chain gives back a tenth of the pool. Root: blows push half as far and hold for a moment. Silver: dash strikes 40% stronger. Hair: the chain never breaks when you are hit.

### Hearts (`"Slot": "Heart"`)
Ember (fire, burns on), Rime (frost, slows), Spark (lightning, jumps to one more), Hollow (void, pulls a little), Sap (nature, poison), Moon (arcane, a tenth of each blow comes again as light), Blood (physical, a little life for each kill). All blows and trails take the colour.

### Pieces (`"Slot": "Blow"`)
Every ordinary monster has one, and the trophies of bosses and Wanderers are the great ones.

| Piece | From | The blow that has it | Nature |
| --- | --- | --- | --- |
| Fang | ThornWolf | bites a second time, half as strong | Bite |
| Jelly | Slime | leaves a puddle that slows for 3 s | Wet |
| Cap | SporeShroom | leaves a cloud of spores that poisons | Spore |
| Nailed Jaw | Oathbroken | gives a small ward for each one hit | Guard |
| Rib | GraveArcher | sends an arrow on through all behind | Pierce |
| Maw | CarrionHound | makes them bleed for 4 s | Bleed |
| Eel | Drowned | pulls everyone near towards the middle | Pull |
| Door | OathVeteran | is a third wider | Heavy |
| Tongue | OathCaptain | makes them cower: no attack for a second | Toll |
| Knot | Hangman | hangs whoever was hit in the air for a second | Bind |
| Finger | Broodling | webs them to the ground | Bind |
| Thread | SpoolPuppet | ties two together, and they share a third of the harm | Bind |
| Feather | CrowSwarm | sends two crows after the next enemy | Pierce |

The eleven trophies keep their effects (`Trophies.json`), now on the blow they are pressed into.

### Reactions
Two natures that follow each other in the chain answer, whatever the weapon. The element of the heart counts as a nature of every blow. They are not told beforehand: the book of the forge shows a dark page for each, and it lights up when it happens for the first time.

| First | Then | |
| --- | --- | --- |
| Frost | Heavy, Toll | **Shatter**: the frozen burst, and their splinters cut who stands near |
| Spore | Fire | **Firedamp**: the cloud explodes |
| Wet | Lightning, Spark | **Live water**: everyone in the puddle is struck |
| Wet | Frost | **Black ice**: they slide and fall |
| Bleed | Bite | **Feast**: you heal for what you tear out |
| Bind | Heavy | **Quartered**: the bound are torn apart, twice the damage |
| Pull | any finisher | **Gathered harvest**: half as much again for each enemy above two |
| Guard | Toll | **Last bell**: the ward bursts outwards |
| Pierce | Bind | **Pinned**: arrows and crows nail them to the ground |
| the same piece three times | | **Obsession**: the third blow does it three times as strongly |

## The moment
One scene, no tabs. K opens it, and it works anywhere outside of a fight.

- The weapon lies huge on the anvil in three dimensions and turns with the mouse. Lines lead from its head, grip, heart and three blows to six sockets around it. What can be changed glows when the mouse is near.
- Click a socket, and below it lies only what fits there, as large pictures. Hover shows it on the weapon at once, before anything is decided. Drag or click presses it in: the hammer falls, sparks, a sound, the piece sits in the blade.
- On the right stand three lines, one for each blow, in plain words and with a picture of what it does. If two react and the player knows it, the line between them burns.
- **Try it (T):** the window folds away, a straw man on a stake stands in front of you with two more behind it, and you fight with the weapon as long as you like. They show the damage of each chain. K goes back.
- **Merge:** two weapons on the anvil, three hammer blows, and one remains that has the attacks of both heads and any parts and pieces of the two.
- At most one sentence for each thing. Numbers only as more or less, with an arrow.

## The world feeds it
- The first kill of a monster kind always leaves its piece, shown large when it is picked up ("Fang: bites a second time"). After that about one in twelve, for ranks.
- Wanderers and bosses leave their trophy. Chests in far corners hold hearts.
- A new piece that fits an empty blow makes the anvil sign on the screen glow once.

## Limits
- Data first: `Parts.json` holds grips, hearts and pieces. An effect is one of a list in code that later lands can add to.
- No numbers to grind, no gold sink, no crafting materials in the bag.
- Readable from 20 m above: each piece has one picture that is seen when the blow lands.
- Balance: a weapon with three ordinary pieces and a heart is about 40% stronger than a bare one of its level, reactions included. `Tools/Balance/simulate.py` has to know it.

## Who does what
1. Core and combat (lead): data, save, breaking, parts and pieces on weapons, effects, reactions, drops, oaths out.
2. Art: halves of all weapons, hearts, pictures of all parts and pieces, straw man.
3. Scene and input: the forge screen, the book, try it.
4. Sound: pressing in, each reaction, the straw man.
