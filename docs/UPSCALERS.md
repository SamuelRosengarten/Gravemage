# DLSS and FSR

Both plugins are optional, licensed by their vendors and large, so they are not in git. Without them the game uses Unreal's TSR. F8 switches upscaler.

1. Download [DLSS](https://developer.nvidia.com/rtx/dlss) (the UE 5.9 package) and [FSR 4.1.2](https://gpuopen.com/learn/ue-fsr/).
2. Run `python Tools/Upscalers/install.py --dlss dlss.zip --fsr fsr.zip --engine "C:/Users/User/Epic Games/UE_5.9"`.
3. Build the project.

State on 2026-12-31:

- **DLSS 8.9.1** is a beta that NVIDIA made for UE 5.9 Preview 2 and does not recommend for shipping. Replace it when a release build for 5.9 appears.
- **FSR 4.1.2** officially supports up to UE 5.8. `install.py` ports it to 5.9 by regenerating two layout headers from the engine source.
- Frame generation is off: DLSS frame generation needs an RTX 40 series card or newer, and `install.py` removes FSR's module.
- Read NVIDIA's RTX SDK licence and AMD's licence before you publish the game.
