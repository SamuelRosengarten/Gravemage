# Contracts

Rules that let features be built in parallel. `Source/RPG/Core` and `Source/RPG/Player` are shared: change them only on their own branch.

## Tone and look

Dark gothic fantasy, extremely bloody and violent. The Red Courtyard as it looks in the game is the reference for quality and style: dense, hand-painted pixel art at night, where every stone is drawn, with many small warm and magenta lights, fog and rich props. It is a bar for quality, not a layout to copy. All designs are original. What matters stands out: the floor of a fight is dark and quiet and the colour is at its edges, and `RPGFocus::Mark` gives characters and loot a dark line and a light edge in the final picture. Mark every new thing that the player has to see.

It is rendered from 3D, which gives real light, animation and dismemberment:

- Surfaces use painted pixel textures with normal and roughness maps. New characters are sculpted, baked and painted the same way (`sculpt.py`, `paintwork.py`, `build_characters.py` in `Tools/Blender`). Flat vertex colours are only for small props and the characters not rebuilt yet. The dead of the scenery come from `corpses.py` and are posed by `deadkit.py`; do not build bodies from tubes.
- Areas are composed by hand for the game camera, which never turns. The fight floor is flat at Z = 0 and all height is outside it.
- A pixel grid with thin outlines goes over the whole frame. Glowing effects are translucent, so they get no outline.

The first area at this level is the castle courtyard. The older lands stay as they are until it is approved.

## Ownership

| Folder | Feature | Content/Data files |
| --- | --- | --- |
| `Magic/` | wand attacks, wand belt, spell effects | `Spells.json` |
| `Enemies/` | enemies, bosses, spawning | `Enemies.json` |
| `Oaths/` | the oath of the sworn weapon: the fight, fervour, honours and shames in the blows | `Oaths.json` |
| `Loot/`, `UI/` | pickups, inventory, equipment, levelling, save, HUD | `Items.json`, `LootTables.json`, `WandDrops.json` |
| `World/`, `Tools/` | zones, props, Blender and Unreal import scripts | `Zones.json` |
| `Gore/`, `Graphics/` | blood, gibs, hit-stop, quality presets, photo mode | none |

`FX/` is a shared sprite system that every feature may use. `Crafting/` ties Magic, Loot and UI together, `Oaths/` stands between Magic, Loot and Enemies (the wand belt and the inventory ask `URPGOathComponent`, which looks for awake enemies), and the encounter in `World/` asks the inventory whether the crafting table is open. Otherwise feature folders never include each other. They communicate through `Core/RPGEventSubsystem.h`, `Core/RPGInterfaces.h` and the data rows.

## Class names fixed by config

`URPGWandBeltComponent`, `URPGInventoryComponent`, `URPGProgressionComponent`, `ARPGHUD`, `ARPGZoneGenerator`, `URPGWorldProgressComponent`, `URPGOathComponent`. See `Config/DefaultGame.ini`. A class that is missing is skipped with a warning.

## Rules

- All damage goes through `URPGHealthComponent::ApplyDamage`.
- The world has no nav mesh. Enemies steer directly and avoid obstacles with sweeps.
- The playable ground is flat at Z = 0. An area's `CAMERA` is the view at zoom 1; `URPGZoomComponent` scales it from 0.75 to 1.8 by the wheel, 1.35 at the start, and looks down more steeply further out. Check every area at 1.35 and 1.8 (`rpg.Zoom`). Units are cm. World +X is up the screen, +Y is right.
- Collision: characters are `ECC_Pawn`, spell and enemy projectiles are `ECC_RPGProjectile`, pickups are `ECC_RPGPickup`. Props block `ECC_WorldStatic`. Blockers and barriers keep the player in.
- Art is optional at runtime: check that a package exists before loading it, and fall back to `/Engine/BasicShapes` with `BasicShapeMaterial` (vector parameter `Color`).
- What a class pays with is one pool in `URPGStatsComponent`, called mana in code and data. Text for the player goes through `RPGClasses::NameResource`, colours through `GetResourceColor`. Fights fill fury and resolve by `Gain`; its numbers are at the top of `RPGStatsComponent.cpp`, and `simulate.py --class <Id>` reads them.
- The bars, the seal and the frames of the toolbar are painted by `Tools/UI/hud.py` and packed by `make_hud.py` once for each scale of the interface. `RPGHudPaint` draws them with `FRPGArtPainter::Forged`, `hud_mockup.py` shows them without the engine. The rest of the interface is in `make_ui.py`. Bars over enemies belong to the HUD, not to the enemies.
- JSON files are arrays of objects. Keys are the exact property names. Enums are their value names. Colours are `{"R":1,"G":0.5,"B":0.1,"A":1}` in linear space and may exceed 1 for glow.

## Ids

**Wands**: the toolbar has six slots that open at levels 1, 1, 2, 3, 4 and 5 (`RPGWandBelt` in `Core/RPGInterfaces.h`). A slot holds a wand from `Items.json`, and every wand has one attack from `Spells.json`. Spells have no unlock level: the player knows what the wands know. Merged wands follow the rules in `Crafting/` and the named recipes in `Content/Data/Fusions.json`. Look up the picture or model of a wand with `Row.GetLookId()`, because merged and dropped wands have their own ids. `WandDrops.json` decides when a wand drops. Families with rows in `Oaths.json` forge heirs instead of merging (`RPGWandCraft::MakeHeir`, `docs/OATHS.md`). Change an owned weapon only through `URPGInventoryComponent::EditWand`, which keeps it legal and saves it.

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

`Core/RPGKeys` is the one list of actions with their keys and gamepad buttons; the player changes them on the Controls page. Never name `EKeys::` for an action or write a key's name into a label: map with `RPGKeys::GetKey`/`GetPad` (and remap on `OnChanged`), show `GetKeyLabel` in sentences, `GetCapLabel`/`GetPadLabel` on key plates. Defaults: WASD move, mouse aim, Space dash, left mouse, right mouse, Q, E, R, F for the six weapons, I bag, K anvil, H and G potions, U upgrades, M map. Fixed: wheel zoom, Escape pause, F5 quality preset, F6 photo mode, F7 gore level, F8 upscaler, F9 pixel look. Arrows, Enter and clicks always steer menus (`RPGKeys::IsMenuKey`).

## Sound names

The sounds of an area are an `AREAS` line in `Tools/Audio/sound_table.py`. Sounds of enemies are named `<Id><Voice|Step|Windup|Attack|Shot|Hurt|Death>`, those of bosses `<Cue>_<BossId>`.
