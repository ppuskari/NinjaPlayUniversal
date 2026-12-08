# NinjaPlayUniversal — M0 laboratory

A native NinjaTrackerPlus (NTP) playback project for Apple II, IIgs, desktop and embedded platforms. The initial goal is trace-driven fidelity, not an approximate MOD replayer.

## Build and test (no proprietary dependencies)

```sh
cmake -S . -B build
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

Requires a C99 compiler, CMake 3.16+, and Python 3.8+. The current test fixture is synthetic; no original NTP music has been decoded yet. The C interface records logical DOC bus transactions and delegates reads/writes to a backend. It is not a DOC emulator.

## Milestones

1. M0: portable bus tracing, deterministic comparison, CI and reference inventory.
2. M1: compile and run original NTP v1.4 in a pinned IIgs emulator; collect timestamped DOC traces and PCM.
3. M2: characterize NTP v0/v1/v2 format from converter and assembly; implement bounded parser and independent DOC model.
4. M3: portable C sequencer; compare original and translated logical bus events and audio.
5. M4: real NMOS 6502 ProDOS 8 sequencer; use virtual a2fpga slot device and cycle budgets before hardware testing.
6. M5: Pi Zero HDMI via ALSA, then Pico 2 HDMI via HSTX; maintain desktop WAV backend.

Keep the existing a2fpga production baseline untouched. For the native 6502 player use strict NMOS instructions, no Toolbox or MCU sequencer, and no accelerator. Start with nonstreaming four-track NTP songs and original 64 KiB wave RAM. Use real IIgs captures to resolve disagreements with emulator behavior. See docs/trace.md and docs/reference.md.

Do not commit third-party ROMs, commercial toolchains, songs, or source archives without verifying redistribution rights. Project-wide license selection is pending owner approval.
