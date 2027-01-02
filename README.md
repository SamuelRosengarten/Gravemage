# Gravetoll

A dark gothic action RPG made with Unreal Engine 5.9: painted pixel art rendered from 3D, weapons built from monsters in a forge, and very bloody combat. **For adults: the game is very gory.**

The blood forest is one open land around a mountain, with the castle on top: fifteen places, five bosses, six wandering mini bosses and a creek that runs from the ridge into the red river. There is always more than one way on. Now and then fog or rain comes up, and snow falls on the mountain. The fights are hard: stamina, few flasks, and the blood you lose stays where you died.

There are eight classes: Mage, Warrior, Guardian, Assassin, Summoner, Reaper, Ranger and Alchemist. Each has its own weapons and an art of its own. You fight with one weapon. In the forge each of its three blows takes a piece of a monster you killed, and two weapons can be merged into one. How that works is in [docs/FORGE.md](docs/FORGE.md).

The game was called Gravemage until version 0.8. The C++ module and the project file are still called `RPG`.

![The title screen](docs/pictures/title.jpg)

![The forge, where two weapons become one](docs/pictures/forge.jpg)

![The Red Courtyard](docs/pictures/courtyard.jpg)

![The Blackwood](docs/pictures/blackwood.jpg)

![A watchfire at the old gate](docs/pictures/land.jpg)

![The siege camp at the Gallows Gate](docs/pictures/gallows.jpg)

![Snow on the ridge above the red river](docs/pictures/ridge.jpg)

![Snow before the castle](docs/pictures/castle.jpg)

![The Blood Altar](docs/pictures/altar.jpg)

## Get the demo

Demo builds are published on the [Releases page](https://github.com/SamuelRosengarten/Gravetoll/releases). They run on Windows only, with DirectX 12. The build is not signed, so Windows may warn about an unknown publisher.

## Controls

| Action | Keyboard and mouse |
| --- | --- |
| Walk | W A S D |
| Aim | Mouse |
| Strike | Left mouse |
| Attack of your weapon | Right mouse |
| Art of your class | Q |
| Roll | Space |
| Flasks | H, G |
| Zoom | Mouse wheel |
| Rest at a watchfire | Enter |
| Character and bag | I |
| Forge | K |
| Tree | U |
| Map | M |
| Pause (settings) | Esc |
| Graphics preset, photo mode, gore level, upscaler | F5, F6, F7, F8 |

All keys but Esc, the wheel and the F keys can be changed in the settings.

## Build it yourself

You need Unreal Engine 5.9, Visual Studio with the C++ game development tools, and [Git LFS](https://git-lfs.com).

1. `git lfs install`, then `git clone https://github.com/SamuelRosengarten/Gravetoll.git`.
2. Open `RPG.uproject` and let Unreal build the module, or run, from the folder of the project:

   ```powershell
   & "<UE_5.9>\Engine\Build\BatchFiles\Build.bat" RPGEditor Win64 Development "-Project=$PWD\RPG.uproject" -WaitMutex
   ```

3. Play in the editor. The world is built by code when the game starts, on an empty map.

DLSS and FSR are optional and not included, see [docs/UPSCALERS.md](docs/UPSCALERS.md). [docs/CONTRACTS.md](docs/CONTRACTS.md) explains how the code is organised.

## The sounds are missing

`Content/Audio` is not in this repository. Most sound effects come from the Sonniss GDC Game Audio Bundles, whose licence lets them be used in a game but not passed on as sound files. Building and playing without that folder has not been tested.

To make the sounds again on your own machine:

1. `python -I Tools/Audio/fetch_recordings.py` downloads the recordings from their sources, about 1 GB. They go to `D:/GravemageAudio/downloads`, or to the folder named in the variable `GRAVEMAGE_RECORDINGS`.
2. `python Tools/Audio/build_sounds.py` cuts the game's sounds out of them.
3. Import them with Unreal's command line editor:

   ```powershell
   & "<UE_5.9>\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\RPG.uproject" -run=pythonscript -script="$PWD\Tools\Audio\import_audio.py"
   ```

The recordings and their authors are listed in [Tools/Audio/CREDITS.md](Tools/Audio/CREDITS.md).

## Rights

Copyright (C) 2026 Samuel Rosengarten. All rights reserved. No licence is granted to copy, change or redistribute the code or the art of this game.

Third party work has its own terms, see [NOTICE.md](NOTICE.md).
