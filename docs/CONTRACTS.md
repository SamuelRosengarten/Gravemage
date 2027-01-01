# Contracts

Rules that let features be built in parallel. `Source/RPG/Core` and `Source/RPG/Player` are shared: change them only on their own branch.

## Tone and look

Dark gothic fantasy, extremely bloody and violent. The Red Courtyard as it looks in the game is the reference for quality and style: dense, hand-painted pixel art at night, where every stone is drawn, with many small warm and magenta lights, fog and rich props. It is a bar for quality, not a layout to copy. All designs are original.

It is rendered from 3D, which gives real light, animation and dismemberment:

- Surfaces use painted pixel textures with normal and roughness maps. Flat vertex colours are only for characters and small props.
- Areas are composed by hand for the game camera, which never turns. The fight floor is flat at Z = 0 and all height is outside it.
- A pixel grid with thin outlines goes over the whole frame. Glowing effects are translucent, so they get no outline.

The first area at this level is the castle courtyard. The older lands stay as they are until it is approved.

## Ownership

| Folder | Feature | Content/Data files |
| --- | --- | --- |
| `Magic/` | wand attacks, wand belt, spell effects | `Spells.json` |
| `Enemies/` | enemies, bosses, spawning | `Enemies.json` |
| `Loot/`, `UI/` | pickups, inventory, equipment, levelling, save, HUD | `Items.json`, `LootTables.json`, `WandDrops.json` |
| `World/`, `Tools/` | zones, props, Blender and Unreal import scripts | `Zones.json` |
| `Gore/`, `Graphics/` | blood, gibs, hit-stop, quality presets, photo mode | none |

`FX/` is a shared sprite system that every feature may use. `Crafting/` ties Magic, Loot and UI together, and the encounter in `World/` asks the inventory whether the crafting table is open. Otherwise feature folders never include each other. They communicate through `Core/RPGEventSubsystem.h`, `Core/RPGInterfaces.h` and the data rows.

## Class names fixed by config

`URPGWandBeltComponent`, `URPGInventoryComponent`, `URPGProgressionComponent`, `ARPGHUD`, `ARPGZoneGenerator`, `URPGWorldProgressComponent`. See `Config/DefaultGame.ini`. A class that is missing is skipped with a warning.

## Rules

- All damage goes through `URPGHealthComponent::ApplyDamage`.
- The world has no nav mesh. Enemies steer directly and avoid obstacles with sweeps.
- The playable ground is flat at Z = 0. The camera looks 42 degrees down. Units are cm. World +X is up the screen, +Y is right.
- Collision: characters are `ECC_Pawn`, spell and enemy projectiles are `ECC_RPGProjectile`, pickups are `ECC_RPGPickup`. Props block `ECC_WorldStatic`. Blockers and barriers keep the player in.
- Art is optional at runtime: check that a package exists before loading it, and fall back to `/Engine/BasicShapes` with `BasicShapeMaterial` (vector parameter `Color`).
- JSON files are arrays of objects. Keys are the exact property names. Enums are their value names. Colours are `{"R":1,"G":0.5,"B":0.1,"A":1}` in linear space and may exceed 1 for glow.

## Ids

**Wands**: the toolbar has six slots that open at levels 1, 1, 2, 3, 4 and 5 (`RPGWandBelt` in `Core/RPGInterfaces.h`). A slot holds a wand from `Items.json`, and every wand has one attack from `Spells.json`. Spells have no unlock level: the player knows what the wands know. Merged wands follow the rules in `Crafting/` and the named recipes in `Content/Data/Fusions.json`. Look up the picture or model of a wand with `Row.GetLookId()`, because merged and dropped wands have their own ids. `WandDrops.json` decides when a wand drops.

**Zones**, in journey order: Forest, Snow, Mud, Medieval, Hell, NewAge

| Zone | Enemies | Boss |
| --- | --- | --- |
| Forest | Slime, ThornWolf, SporeShroom | RotTreant |
| Snow | FrostImp, IceGolem | FrostWarden |
| Mud | BogLurker, MudBrute | BogMother |
| Medieval | CursedKnight, CryptArcher | IronRevenant |
| Hell | EmberFiend, HellHound | AshTyrant |
| NewAge | NeonDrone, ChromeStalker | PrismCore |

**Loot tables**: `Loot_Common` (regular enemies), `Loot_Elite` (IceGolem, MudBrute, CursedKnight, ChromeStalker), `Loot_<BossId>` (one per boss)

**Visual ids**: `Mage`, and every enemy and boss id

## Asset paths

- `/Game/Characters/<VisualId>/SK_<VisualId>`, animations `A_<VisualId>_<Idle|Walk|Attack|Cast|Hit|Death>`
- `/Game/Environment/<Zone>/SM_<Zone>_<Prop>`
- `/Game/FX/NS_<Name>`

## Keys

Core: WASD move, mouse aim, Space dash, wheel zoom. Magic: left mouse, right mouse, Q, E, R, F, one per wand. Loot and UI: I inventory, K merging table, H health potion, G mana potion, Escape pause, M map. Graphics: F5 quality preset, F6 photo mode, F7 gore level, F8 upscaler, F9 pixel look.

## Sound names

The sounds of an area are an `AREAS` line in `Tools/Audio/sound_table.py`. Sounds of enemies are named `<Id><Voice|Step|Windup|Attack|Shot|Hurt|Death>`, those of bosses `<Cue>_<BossId>`.
