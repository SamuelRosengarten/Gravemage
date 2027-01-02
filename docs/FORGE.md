# The forge

Decided by the user on 2027-01-01 after playing 0.6: the anvil with its tabs was bad. Crafting is now the heart of the game. Weapons are put together from parts, and each blow of the chain gets a piece of a monster. Merging stays, and since 0.9 it is a craft of its own: see "The deep merge". Oaths, honours, shames, heirs' temper strikes and the family page are gone. Built on 2027-01-01.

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
- **Merge:** see "The deep merge" below.
- At most one sentence for each thing. Numbers only as more or less, with an arrow.

## The deep merge
Asked for by the user after 0.8: a merge has to feel like making something, and no weapon may beat the game because much was fed to it. `docs/POWER.md` is binding, and this is how it is kept.

**A weapon is its choices.** It keeps what was decided (`Heads`, `Rank`, `Bond`, `Graft`, `Traits`, parts, `Catalyst`, `Finish`, `Skill` in `FRPGWandProps`), and `RPGBond::WorkOut` makes every number from that, at the merge, at every change and whenever a save is loaded. No number ever comes from a parent, so nothing adds up. To change a weapon, change its choices through `EditWand`.

### What the player decides
1. **How the two are bound** (`Bonds.json`). The right button plays differently with each.

| Bond | What it does | What it costs |
| --- | --- | --- |
| Fused | One attack that is both (`RPGSpellFusion`), up to three heads, named recipes | Dearer, and it waits as long as the slower one |
| Chained | The attacks take turns, up to three, each sooner than alone | Breath for each, and after a pause it begins with the first |
| Grafted | The second sleeps. The third blow, a perfect dodge or a kill wakes it for 6 seconds, and the next own attack is the second one, free and at once | Only the fight wakes it, and the first waits a tenth longer |
| Twinned | Both at the same moment | Half as dear again, the longer wait, most strain. What moves the player has to lead |

2. **Which head leads.** It gives the look, the handling and the critical hits, and goes first. Of merged weapons any of the heads can be taken, at least one of each side.
3. **Which traits come along**, three at most, **which heart and grip**, and **which pieces** go into the three blows.
4. **Two hearts become one** with a name and an effect of its own: 21 rows with `MadeOf` in `Parts.json`, one for each pair. Only merged weapons hold one, and whoever has found both hearts can change to it later at the heart socket. Effects are `Burst`, `Wound`, `Hold`, `Jump`, `Pull`, `Echo`, `Pool`, `Ward`, `Cower`, `Drink` in `URPGForgeComponent::AnswerMixed`.
5. **A catalyst** (`Catalysts.json`: the souls of bosses and three rare materials) gives one chosen trait that neither has. The materials fall about every 65 kills, the first after about 24, and never more than two of a kind are carried; the rest is gold.

On the right the new weapon stands between its parents: harm against one and many, price, wait, strain, what is gained and what is **lost**, in red.

### Strain and curses
A weapon bears 4 and one more for each rank. The bond takes 1 to 3, a third head 2, each trait 0 to 3, a mixed heart and a catalyst 1. Over that it is cursed (`Curses.json`), by whatever weighs most, and twice as badly from 3 over. More than 4 over cannot be forged. The window says all of it before the first blow.

### Measure
`RPGBond` estimates what an own attack does in a second against one and against five, with payloads, traits and recipes. `Measure` is the share of its harm that is left to a merged weapon, so that it keeps to 1.15 and 1.35 times the best of its heads alone, and one press to 1.5 times. The same sums are in `Tools/Balance/merge_budget.py`, which also plays every attack out without them. **Run it after every change to attacks, fusions, bonds or traits, and for every new family.** Change an estimate in both places.

### The work of the hands
Into the fire: hold the mouse and let go when it glows. Three rings close around the three blows: strike when they meet. Then water (ready sooner), blood (harder) or oil (cheaper). All of it is worth 5% at most, and nothing can fail. `FRPGForgeAnvil` is the work, `FRPGMergeBoard` the decisions, `SRPGForgePanel` the window around both.

### Ranks and marrow
- A rank is worth 25% harm, and nothing else is worth any. The highest is 1 and one more for each of the four mini bosses that was ever killed, not for the seals of tonight. What bosses leave has the highest rank, everything else one less.
- **Marrow** pays for ranks: 12, 20, 30, 42. It comes from melted weapons (right click twice in the tray) and from what a merge leaves over. Parts are never used up, so they leave none.
- **Taking apart** gives back both parents as they were, the catalyst and the marrow that went into ranks, and takes back what the merge melted. When that has been spent, it says how much is missing.

### Old saves
A weapon with `Rank` 0 is from before. `RPGBond::BringUnderRules` finds its heads in the weapons that are tied into it, binds them as fused, gives it the rank that its power was worth, up to the highest, and as many traits as it bears without a curse. The rest is paid in marrow, and the player is told once. No weapon is lost. Marrow is `URPGSaveGame::Marrow`; the first saves that had any kept it in `FRPGWandProps::Marrow` of a weapon, which is still read.

### New families
Nothing to do: a family merges as soon as its weapons are in `Items.json` and its attacks in `Spells.json`. A new `ERPGSpellShape` needs a line in `GetUse` (both places), in `RPGMergePrivate::CanFollow` when it moves the player, and a rank in `GetCarrierRank`.

Scripts: `rpg.Forge bond|graft|lead|trait|heart|catalyst|heat|strike|quench|rank|melt|apart|say`, `rpg.Marrow`, and the test `deepmerge`.

## The world feeds it
- The first kill of a monster kind always leaves its piece, shown large when it is picked up ("Fang: bites a second time"). After that about one in twelve, for ranks.
- Wanderers and bosses leave their trophy. Chests in far corners hold hearts.
- A new piece that fits an empty blow makes the anvil sign on the screen glow once.

## Limits
- Data first: `Parts.json` holds grips, hearts and pieces. An effect is one of a list in code that later lands can add to.
- No numbers to grind, no gold sink, no crafting materials in the bag. Marrow is one number, and it only pays for ranks.
- Readable from 20 m above: each piece has one picture that is seen when the blow lands.
- Balance: a weapon with three ordinary pieces and a heart is about 40% stronger than a bare one of its level, reactions included. `Tools/Balance/simulate.py` has to know it.

## Who does what
1. Core and combat (lead): data, save, breaking, parts and pieces on weapons, effects, reactions, drops, oaths out.
2. Art: halves of all weapons, hearts, pictures of all parts and pieces, straw man.
3. Scene and input: the forge screen, the book, try it.
4. Sound: pressing in, each reaction, the straw man.
