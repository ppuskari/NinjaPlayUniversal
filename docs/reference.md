# Reference inventory and first capture plan

Original NTP documentation: https://www.ninjaforce.com/html/products_ninjatrackerplus.php
Download section linked there: use the original source distribution, demo disk, and Tool 222 v1.4. Converter is PHP; reference engine is Merlin32 assembly. Source and exact file-layout details still need to be inspected. Keep reference assets in reference/local/ and record SHA-256 and upstream URL.

Candidates:
- https://github.com/digarok/senseiplay — P8 reference player
- https://kegs.sourceforge.net/ — KEGS IIgs reference emulator
- https://github.com/digarok/gsplus — modern KEGS-based emulator
- https://github.com/AppleWin/AppleWin — IIe system integration
- https://github.com/mnaberez/py65 — NMOS CPU tests
- https://github.com/cc65/cc65 — 6502 cross assembler
- https://www.brutaldeluxe.fr/products/crossdevtools/merlin/ — Merlin32
- https://goldengate.gitlab.io/ — Golden Gate and licensed ORCA tools
- https://github.com/fliperama86/pico_hdmi — candidate RP2350 HDMI backend; benchmark and verify license/audio support before adopting

## Capture order
1. Pin emulator/source versions, import legal ROM and boot image locally, build original NTP demo and record successful run.
2. Identify actual DOC read/write, oscillator IRQ, tick and waveform RAM paths in the pinned emulator; instrument logical transactions rather than raw CPU port writes only.
3. Start with a nonstreaming four-track test file, then isolate pitch, default RLLR routing, loop modes, arpeggio, tempo and interrupt-driven swaps. Compare against physical ROM 03 IIgs output.
4. Use actual a2fpga RTL/firmware slot register definitions to design virtual card; do not infer slot protocol from DOC register offsets.

No third-party code is included in this initial snapshot. No emulator or Apple II binary has been built here yet.
