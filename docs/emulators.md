# Emulators, ports and tools

The emulators in use on Asgard, their default per system, and how far each is checked (marks as in
[features.md](features.md)). Every system, with its ROM folder, extensions and cores, is in
[supported-emulators.md](supported-emulators.md), which the build generates.

Every ROCKNIX system is in the image; these are the ones in use and checked on Asgard. **Menu** is what Home opens
in a game.

| System | Default | Also available | Status | Menu | Notes |
|---|---|---|---|---|---|
| Game Boy / Color | RetroArch (Gambatte) | mednafen, SameBoy, mGBA, SkyEmu, ares... | ✅ | Full | |
| Game Boy Advance | RetroArch (mGBA) | NanoBoyAdvance, GBA DS 1.5.6, mednafen, gpSP, SkyEmu... | ✅ | Full | lowerdeck (bottom-screen companion) touch fix 🧪. GBA DS 🧪 (built, host-tested, not run on a Thor yet): the game on the top screen and its map or HUD on the bottom one for the games it supports (about 64); the in-game menu opens its own menu and does quick save and load; battery saves are `.srm` beside the ROM, shared with RetroArch's mGBA. |
| NES / SNES | RetroArch (Nestopia / Snes9x) | Mesen, FCEUmm, bsnes, mednafen, ares... | ✅ | Full | |
| Nintendo 64 | RetroArch (Mupen64Plus-Next) | gopher64 1.1.42, mupen64plus, ares | ✅ | Full | N64 A on the Thor's A and B on its B (a remap) 🧪. |
| Nintendo DS | melonDS | DraStic, DSperate 3.0.5, RetroArch cores | ✅ | Resume / Quit | One window per screen, no menu bar. RetroArch's DS cores span both screens ✅ (checked on a Thor 2026-11-14; more testing to come). DraStic and SkyEmu draw one window, on the top screen. DraStic's Start, Select, d-pad and touch press fixed for the virtual DualSense 🧪. |
| Nintendo 3DS | Azahar 2127.1 | | ⚠️ | Full | Screens, layout, HD textures, Force 60 Hz, gyro. Alpha Sapphire at auto resolution freezes the Thor (use 2×). Instant menu 🧪. The 3DS's HOME isn't bound (Home is Asgard's menu) 🧪. No geometry shaders on Turnip, as on Android (lighter GPU load, lighting slightly less exact) 🧪. 2127.1 (from 2126.2: faster texture codec, Vulkan Skip Duplicate Frames slowdown fixed) runs on a Thor (2026-11-30); its first runs rebuild the shader cache. Shader JIT is a game/system setting (off by default) 🧪. |
| GameCube / Wii | Dolphin 2609 | RetroArch (Dolphin) | ✅ | Resume / Quit | Wii remote motion from the game's Gyro override (DSU) 🧪. Wii HOME is Home+Select 🧪. The Wii remote's A and B are the Thor's A and B, sideways 1 and 2 in the remote's order, and the upright remote is the default profile 🧪. The Wii pointer stays where the right stick leaves it, and clicking the stick recentres it (the "Wii pointer" setting; "springs back to centre" is the old behaviour) 🧪. GameCube A on the Thor's A (east profile by default) 🧪. NoGUI on Wayland has no pause of its own: the in-game menu freezes it instead (GAME-5; not checked on a Thor yet). |
| Switch | Eden nightly 2026-11-26 | Eden Duo 1.4.1 | ✅ | Full | Docked toggle, speed, overlay, GPU options. Tested: TWEWY, Legends Arceus, Legends Z-A, Violet. `.nsz` unsupported. Eden Duo: live companion windows on the bottom screen; its pause under the in-game menu (F4, patch 0005) is built and host-tested, not checked on a Thor yet. Gyro from the game's Gyro override (DSU), in Eden and Eden Duo 🧪. Eden's thread priorities (GPU, CPU cores, audio) now take effect on Linux 🧪. A game's controller screen counts the handheld pad as one player, and with only that pad Eden's dialog for it doesn't show, so Echoes of Wisdom no longer asks forever, waits on a greyed-out OK or crashes 🧪. Since that nightly Eden reads the pad through SDL3, whose GUID and button numbers its config didn't match, so no button worked in a game; its bindings are now SDL3's, also for an existing install (Link's Awakening on a Thor, 2026-12-05). Eden moved from v0.2.1 to the nightly of 2026-11-26 and Eden Duo from 1.3.2.2 to 1.4.1, on the same Eden base (checked on a Thor 2026-11-30). |
| PlayStation 2 | ARMSX2 2.8.4 | AetherSX2 | ✅ | Its own | |
| PSP | PPSSPP | RetroArch (PPSSPP) | 🧪 | Its own | |
| Dreamcast | Flycast | RetroArch (Flycast) | 🧪 | Its own | Dreamcast A on the Thor's A (printed letters) 🧪. |
| **Steam** | Steam (ARM64 client) | | ✅ | Full | x86 games through FEX + Proton, in a window on the top screen. Pad settings survive reboots; covers and store details fetched. Tested: Baba Is You, Hollow Knight, Undertale. Can't be paused. |
| **PC** (`.desktop` apps) | | | 🧪 | Resume / Quit | Steam plus native apps. An app's `X-Asgard-Emulator=` gives it that emulator's per-game options: native Switch ports (`switch-port`) get Render resolution, 720p or 1080p (PORT-2; host-tested, not yet checked on a Thor); Pocket Native games (`pocket-native`) get its Advanced settings, under Emulator options > Pocket Native (PORT-2; host-tested, not yet checked on a Thor). Peanuts Native games (`peanuts`) get Console mode, Frame rate cap, Display, FSR sharpening, Background pipelines and Game rumble, under Emulator options > Peanuts Native (PORT-2; host-tested, not yet checked on a Thor); the in-game menu's Peanuts Native page changes the first four while the game runs (MENU-2; host-tested, not yet checked on a Thor). |
| Gen1 Recomp | | | ⚠️ | Resume / Quit | Pokémon Red/Blue/Yellow (LÖVE). No input on native Wayland; runs under XWayland. |
| Wind Waker HD | ZeldaWWHDRecomp 0.3.0 | | ✅ | Its own | Wii U GamePad window on the bottom screen. |
| Dusklight | Twilight Princess port (dual-screen fork) | | ✅ | Resume / Quit | Companion on the bottom screen. |
| Lumi-Dex | | | 🧪 | | Pokédex companion on the bottom screen while Brilliant Diamond runs in Eden. |
| **Tools:** Asgard Music | | gmu | ✅ | | Playlists, screens-off playback. |
| **Tools:** Firefox | Firefox ESR (Mozilla's aarch64 build) | | 🧪 | Resume / Quit | Restores its tabs after Quit. Asgard Keyboard on the bottom screen. Launches full screen on the right screens (checked 2026-10-28). |
| **Tools:** Terminal | QTerminal | | 🧪 | Resume / Quit | Asgard Keyboard (Ctrl, Alt, arrows, symbols) on the bottom screen. Launches full screen on the right screens (checked 2026-10-28). |
| **Tools:** Moonlight | moonlight-qt | | 🧪 | Resume / Quit | Game streaming from a PC. Launches full screen on the right screens (checked 2026-10-28). |
| **Tools:** Files | Asgard Files | | 🧪 | | Internal storage, ROMs, SD card: copy, move, rename, delete. Launches full screen on the right screens (checked 2026-10-28). |

