# M1b: Reproducible 65816 reference build (2026-12-07)

Merlin32 v1.2 beta 2 source from the user-supplied distribution builds on Linux using `make -f linux_makefile` in Source/. The original NTP sources need LF normalization and an explicit TYP $06 for this version. No playback instruction changes. Use tools/build_reference.py with --merlin, --library, --source and --out, all pointing to local files/directories. Example:

    python tools/build_reference.py --merlin toolchains/local/Merlin32/Source/Merlin32 --library toolchains/local/Merlin32/Library --source reference/local/ntp --out build-reference

The script assembles in a fresh temporary directory, checks binary size and SHA256, and writes outputs only once both checks pass. It handles Merlin32 returning exit code zero even after errors. Tested locally against the supplied original sources and verified both binaries against the extracted DEMOSTUFF files on the original demo disk:
- NTPPLAYER: 34672 bytes, SHA256 0a0e2ee14a6e27fdc1f42f3ece099ee305b56bdb8825236da4f9c0b3937613bf.
- NTPCALL: 122 bytes, SHA256 3cb276303c3c9a0ff9fcba918ae0c809b6f3da9fcada66e010149efbd30f5564.

Both match byte-for-byte. No emulator execution yet.

## Local reference assets

ROM 01: 131072 bytes; ROM 03: 262144 bytes. Both hard drive images: 33553920 bytes each. ProDOS 2.4.3: 143360 bytes. ZIPs inspected; system images have not been booted. Use ROM 03 and a disposable copy of the System 6.0.4 hard drive first. Keep ROMs, source archives, and disk images outside git; no copyrighted binaries are included.

## GSplus

Pin https://github.com/digarok/gsplus/tree/41e71031debbde98e66ea5c5c67498e9b4726a6d (KEGS 1.38 based). The upstream README documents:

    cmake -G Ninja -B build -S gsplus/src
    cmake --build build --target gsplus-sdl

Requires SDL3; fallback fetch is SDL release-3.4.10. Current local environment cannot resolve github.com and pkg-config cannot locate SDL3. GitHub connector can inspect individual files but no local checkout has been established. Need pinned source archive and SDL3 source or installed development package before building locally.

Instrumentation points in gsplus/src/doc.c at the pinned revision:
- doc_write_c03d (line 830): capture pre-increment address, RAM/register selection, data and dfcyc.
- doc_read_c03d (721): returns prior saved latch; updates latch from selected address, may acknowledge E0 IRQ. Record both CPU-returned value and newly fetched logical value. The logical trace and raw port trace are NOT interchangeable.
- doc_write_c03c (813): capture master volume and control.
- doc_add_sound_irq (339), doc_remove_sound_irq (361): capture oscillator identity, pending IRQ ordering and emulator time.
- doc_start_sound (440), doc_sound_end (257), doc_recalc_sound_parms (681): diagnostic oscillator events.
- doc_play (120): investigate PCM boundary, capture final mix separately.

Capture raw dfcyc as an integer and verify its units from the pinned emulator before normalization. Do not treat it as direct 65816 cycles. Add separate schema for raw/latch/IRQ events rather than overloading M0 R/W semantics. Include reset state and all initial writes. Instrumentation must not affect emulated timing or trigger additional sound reads. No hooks compiled or exercised yet.

First test: boot original demo disk with ROM03, enough emulated RAM for song at $100000, load Arnesune, record original playback, then compare rebuilt identical binary. Next use generated synthetic song with channel doubling disabled. Verify physical IIgs timing later. No ORCA/C or Golden Gate required for this milestone.
