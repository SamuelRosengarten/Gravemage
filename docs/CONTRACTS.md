# Contracts

Rules that let features be built in parallel. `Source/RPG/Core` and `Source/RPG/Player` are shared: change them only on their own branch.

## Tone and look

Dark gothic fantasy, extremely bloody and violent. The Red Courtyard as it looks in the game is the reference for quality and style: dense, hand-painted pixel art at night, where every stone is drawn, with many small warm and magenta lights, fog and rich props. It is a bar for quality, not a layout to copy. All designs are original. What matters stands out: the floor of a fight is dark and quiet and the colour is at its edges, and `RPGFocus::Mark` gives characters and loot a dark line and a light edge in the final picture. Mark every new thing that the player has to see.

It is rendered from 3D, which gives real light, animation and dismemberment:

- Surfaces use painted pixel textures with normal and roughness maps. New characters are sculpted, baked and painted the same way (`sculpt.py`, `paintwork.py`, `build_characters.py` in `Tools/Blender`). Flat vertex colours are only for small props and the characters not rebuilt yet. The dead of the scenery come from `corpses.py` and are posed by `deadkit.py`; do not build bodies from tubes.
- Areas are composed by hand for the game camera, which never turns. The ground has heights (see Terrain below); rings of bosses, camps, fires and chests lie on flat pads.
- A pixel grid with thin outlines goes over the whole frame. Glowing effects are translucent, so they get no outline.

The first area at this level is the castle courtyard. The older lands stay as they are until it is approved.

- **Weather** (`World/RPGWeather`): clear, fog, or rain that is snow above 15 m. It writes `Weather` (how wet, how much snow, snow line) into `MPC_Stage`. A new outdoor surface in `import_stage.py` passes its colour and roughness through `out_of_doors()`. Try it with `rpg.Weather Clear|Fog|Fall`.

## Ownership

| Folder | Feature | Content/Data files |
| --- | --- | --- |
| `Magic/` | wand attacks, wand belt, spell effects | `Spells.json` |
| `Enemies/` | enemies, bosses, spawning | `Enemies.json` |
| `Forge/` | parts in weapons: what grips, hearts and pieces do to blows, reactions, the smithy, its window, straw men | `Parts.json`, `Trophies.json` |
| `Loot/`, `UI/` | pickups, inventory, equipment, levelling, save, HUD | `Items.json`, `LootTables.json`, `WandDrops.json` |
| `World/`, `Tools/` | zones, props, Blender and Unreal import scripts | `Zones.json` |
| `Gore/`, `Graphics/` | blood, gibs, hit-stop, quality presets, photo mode | none |

`FX/` is a shared sprite system that every feature may use. `Crafting/` ties Magic, Loot and UI together, `Forge/` stands between Magic, Loot and Enemies (the belt asks `RPGForge::ShapeBlow` and `Dress`, and everything else asks `IRPGFightSense` whether there is a fight), the encounter in `World/` asks the inventory whether the crafting table is open, and the progress and the night director in `World/` use the saved record, gold and loot, and the director also knows the Wanderers and the coffin in `Enemies/`. Otherwise feature folders never include each other. They communicate through `Core/RPGEventSubsystem.h`, `Core/RPGInterfaces.h` and the data rows.

## Class names fixed by config

`URPGWandBeltComponent`, `URPGInventoryComponent`, `URPGProgressionComponent`, `ARPGHUD`, `ARPGZoneGenerator`, `URPGWorldProgressComponent`, `URPGForgeComponent`, `URPGForgeViewComponent`, `URPGWardrobeComponent`. See `Config/DefaultGame.ini`. A class that is missing is skipped with a warning.

## Rules

- All damage goes through `URPGHealthComponent::ApplyDamage`.
- In an open world (`docs/WORLD.md`) all walls and the ground are there from the start, but the scenery of a place comes and goes. Never keep a component of a stage, and take the fires, waters and floors of the moment from `URPGEventSubsystem`. `OnZoneEntered` is heard once, `OnPlaceEntered` at every border.
- Enemies get their strength when they are spawned, from `GetEnemyStrength` in `URPGEventSubsystem`: use the row of the enemy, not that of the data, for its numbers. Whoever lives in a camp follows `FRPGCampOrders` instead of sharing a floor.
- Somebody with a name over the health bar says so in `GetTitle` of `IRPGCampMember`. Enemies never touch the player's bag: what the Tax Collector takes and drops goes through `Thief` in `URPGEnemySpawnSubsystem`, bound by the night director.
- What happens in the night is in `NightEvent` of `URPGEventSubsystem` (a `FRPGNightEventView`, unset when nothing happens), and `OnNightEvent` tells when it begins, changes and ends.
- The world has no nav mesh. Enemies steer directly and avoid obstacles with sweeps.
- **Terrain** (since 2027-01-01): the ground goes up and down, and only `RPGTerrain` in `Core/RPGTerrain.h` knows how high it is. Everything that lies, stands, lands or flies over the ground asks it (`GetZ`, `Drop`, `LayFlat`) and never uses 0, `Home.Z`, another actor's Z or a trace. Projectiles keep their height above the ground. Ranges and areas are measured in 2D. Without `Content/Data/Terrain_<Zone>.bin` it is flat. An area's `CAMERA` is the view at zoom 1; `URPGZoomComponent` scales it from 0.75 to 1.8 by the wheel, 1.35 at the start, and looks down more steeply further out. Check every area at 1.35 and 1.8 (`rpg.Zoom`). Units are cm. World +X is up the screen, +Y is right.
- Collision: characters are `ECC_Pawn`, spell and enemy projectiles are `ECC_RPGProjectile`, pickups are `ECC_RPGPickup`. Props block `ECC_WorldStatic`. Blockers and barriers keep the player in.
- Art is optional at runtime: check that a package exists before loading it, and fall back to `/Engine/BasicShapes` with `BasicShapeMaterial` (vector parameter `Color`).
- What a class pays with is one pool in `URPGStatsComponent`, called mana in code and data. Text for the player goes through `RPGClasses::NameResource`, colours through `GetResourceColor`. Fights fill fury and resolve by `Gain`; its numbers are at the top of `RPGStatsComponent.cpp`, and `simulate.py --class <Id>` reads them.
- The interface is always 540 units high, whatever the screen, and nothing snaps to pixels. Letters are `Crimson Text` and `Pirata One` from `Content/UI/Fonts`. Every menu is a wing of one black altarpiece in a field of 960 by 540: draw with `RPGAltar.h` (`Page`, `Slip`, `Slot`, `Button`, and `Frame` last), take the mouse through `RPGAltar::ToField`, and open other wings with `URPGShellComponent::Turn`. Its parts are carved by `Tools/UI/altar.py` and packed by `make_altar.py` into `altar_*.png`; the title screen comes from `Tools/Blender/ui_title.py` and `make_title.py`. What fills the vessels and bars of the HUD and the signs of the night are still in `hud.png` from `hud.py` (`FRPGArtPainter::Forged`), pictures of parts and reactions in `panel_atlas.png` from `make_panels.py`, small signs in `make_ui.py`, and weapons and items are rendered from their models by `Tools/Blender/icons_*.py`. `Tools/UI/mock.py` shows all screens without the engine from the layouts in `mock_altar.py` and `mock_work.py`: change them together with the code, and run `check_altar.py`. Why it looks like this is in `docs/UI.md`. Bars over enemies belong to the HUD, not to the enemies.
- JSON files are arrays of objects. Keys are the exact property names. Enums are their value names. Colours are `{"R":1,"G":0.5,"B":0.1,"A":1}` in linear space and may exceed 1 for glow.

## Ids

**Wands**: the player holds one weapon from `Items.json` with two attacks (`RPGWandBelt` in `Core/RPGInterfaces.h`): a quick strike, which is the attack of the first weapon of the class, and its own from `Spells.json`. All others lie in the bag to be forged into it. Spells have no unlock level: the player knows what the wands know. Merged wands follow the rules in `Crafting/` and the named recipes in `Content/Data/Fusions.json`. Look up the picture or model of a wand with `Row.GetLookId()`, because merged and dropped wands have their own ids. `WandDrops.json` decides when a wand drops. All families merge through `RPGMerge::Make`, and `RPGBond::WorkOut` makes every number of a weapon from its choices (heads, bond, rank, traits, finish): never write a number into one. Which attack the right button does next is asked from `RPGForge::GetOwnAttack`. After a change to attacks, fusions or bonds `python Tools/Balance/merge_budget.py` has to pass. `Oaths.json` and the oath fields of a weapon are only read for old saves. Change an owned weapon only through `URPGInventoryComponent::EditWand`, which works it out again and saves it.

**Blows**: the left button runs a chain of three blows and a dash strike for each family, all numbers in `Content/Data/Combos.json` (`Magic/RPGCombo`). `RPGCombo::MakeRow` turns a blow into a spell row before the oaths see it. After a change run `python Tools/Data/check_combos.py` (damage per second within 10 % of the old strike) and `python Tools/Test/combat.py` (writes `combat_<class>.txt`). Heroes may have the clips `Swing1`, `Swing2`, `Finisher`, `DashStrike`, `Dodge`, `Guard` and `Heavy`, with the blow at `BlowFraction`; `URPGVisualComponent::PlayBlow` falls back to `Attack` or `Cast`. While a blow deals its damage `ARPGFXField::Blow` says its kind, weight, way and the death it asks for, which Gore and the hit flash read. Trails follow the weapon bone (`FX/RPGBladeTrailComponent`): white edges are the player's, red ones the enemies'. `RPGMeleeFX::Crescent` draws the light of a cut; `python Tools/FX/bench.py` shows effects without the engine. Only `ARPGGoreField` changes the speed of the game: ask through `OnHitStop` or `ARPGFXField::OnSlowMotion`. A dash is protected by `OnFilterDamage`, not by `SetInvulnerable`, so that it knows what it dodged. `Recoil` in `Spells.json` throws the caster back by so many cm: a step, or a roll from 180 on.

**Servants**: whoever fights for the player is a pawn of the player's team and puts itself into `Servants` of `URPGEventSubsystem` (`Classes/RPGServant`). Enemies pick one of them through `RPGEnemyCombat::TurnToServant`, and whatever strikes an area or flies also asks `FindOthers`. `FindTarget` is always the player.

**The world under attack**: `OnWorldStruck` in `URPGEventSubsystem` tells once about each blow that lands or passes (`FRPGWorldStrike`: place, direction, radius, arc, elements, force, and what was hit when a shot ran into something solid). Magic says it through `RPGSpellCombat::StrikeWorld` (`HitArea` does so itself), enemies and bosses through `RPGEnemyCombat::StrikeWorld` for heavy blows, charges and hazards. Nothing is done while nobody listens.

**Sounds of the world**: `URPGEventSubsystem::PlayCue` plays at the hero, `PlayCueAt` at a place, and fades with the distance.

**Living scenery**: `World/RPGSceneryComponent` on the zone generator answers `OnWorldStruck`. `Content/Data/Scenery.json` says by parts of model names what a prop is (tree, bush, wood, cloth, flesh, stone), how tough it is and how long it burns; a new model with a known name answers by itself. Props stay instanced until something happens to them. `M_RPG_Touch` lies over what burns or is frozen. Test with `rpg.Strike <Element> [Force] [Radius] [Ahead] [Arc]`. Design: `docs/LIVING_WORLD.md`.

**The forge** (`docs/FORGE.md`): a weapon is its own row (the head), a grip, a heart and one piece in each of its three blows (`FRPGWandProps::Grip`, `Heart`, `Pieces`). Parts are rows of `Parts.json` and `Trophies.json`, found by `URPGForgeComponent::CollectParts` from the enemies in their row, and never used up. Put one in with `URPGInventoryComponent::SetPart`. What it does is in `Forge/RPGForgeComponent` (`AnswerPiece`, `React`); natures and reactions are in `RPGForge::GetReactions`. `ARPGForgeScene` is the smithy far above the world, `SRPGForgePanel` the window around it, `RPGForgeModel` puts a weapon together from its parts. Scripts use `rpg.Part` and `rpg.Forge`. `Tools/Test/harm_a`, `harm_b` and `Tools/Balance/harm.py` measure what each part is worth.

**Zones**, in journey order: Forest, Snow, Mud, Medieval, Hell, NewAge

| Zone | Enemies | Boss |
| --- | --- | --- |
| Forest | Slime, ThornWolf, SporeShroom | RotTreant |
| Snow | FrostImp, IceGolem | FrostWarden |
| Mud | BogLurker, MudBrute | BogMother |
| Medieval | CursedKnight, CryptArcher | IronRevenant |
| Hell | EmberFiend, HellHound | AshTyrant |
| NewAge | NeonDrone, ChromeStalker | PrismCore |

**Loot tables**: `Loot_Common` (regular enemies), `Loot_Elite` (IceGolem, MudBrute, CursedKnight, ChromeStalker), `Loot_<BossId>` (one per boss) A table says what an enemy may leave, `URPGLootSubsystem` how often: one thing at most for a corpse, something to wear about every 27 kills and never a piece the player has, a potion about every 7 while there are fewer than five, gold in piles of 25 or more, and materials only as their worth in gold.

**Visual ids**: `Mage`, and every enemy and boss id

## Asset paths

- `/Game/Characters/<VisualId>/SK_<VisualId>`, animations `A_<VisualId>_<Idle|Walk|Attack|Cast|Hit|Death>`
- `/Game/Environment/<Zone>/SM_<Zone>_<Prop>`
- `/Game/FX/NS_<Name>`

## Keys

**Clothes**: `Player/RPGWardrobeComponent` shows what the inventory says is worn, and flies the camera to the hero while the bag is open (`IsShown`, also true in the forge: no HUD, no click for the game). A new piece is a row in `Items.json` with a model in `Tools/Blender/clothes.py`. `wardrobe.py` writes the heroes again, so run it after every `build_characters.py`.

**Bows and flasks** (`Tools/Blender/bows.py`, `flasks.py`, `weapons_two.py`): a bow is long along +X and shoots to +Z, and all strings run between x = 56 and -56 at z = -17, so that any halves fit. Its arrow is `SM_Weapon_<Id>_Off`, along +X in the left hand. A flask is held by its neck, its belly is at +X and hangs down. Sheets: `hero_sheet_two.py`.

`Core/RPGKeys` is the one list of actions with their keys and gamepad buttons; the player changes them on the Controls page. Never name `EKeys::` for an action or write a key's name into a label: map with `RPGKeys::GetKey`/`GetPad` (and remap on `OnChanged`), show `GetKeyLabel` in sentences, `GetCapLabel`/`GetPadLabel` on key plates. Defaults: WASD move, mouse aim, Space dash, left mouse strike, right mouse the weapon's own attack, I bag, K anvil, H and G potions, U upgrades, M map. Fixed: wheel zoom, Escape pause, F5 quality preset, F6 photo mode, F7 gore level, F8 upscaler, F9 pixel look. Arrows, Enter and clicks always steer menus (`RPGKeys::IsMenuKey`).

## Sound names

The sounds of an area are an `AREAS` line in `Tools/Audio/sound_table.py`. Sounds of enemies are named `<Id><Voice|Step|Windup|Attack|Shot|Hurt|Death>`, those of bosses `<Cue>_<BossId>`.

After a change to walls or floors of an open place run the layout, `Tools/Data/respot.py`, then the layout again, so that the grass knows the camps.

**Attacks of enemies** are rows of `Content/Data/EnemyAttacks.json`, played by one state machine in `RPGEnemyCharacter`; only the special patterns of bosses are in C++. `Tools/Balance/check_attacks.py` has to find nothing wrong after each change. A camp whose `NoticeRange` is between 0 and 330 lies among the dead. Red marks on the ground are only for what falls from above. `rpg.Attack <Id|All> [Name]` forces one. Bosses leave souls (`Soul*` in `Items.json`).
