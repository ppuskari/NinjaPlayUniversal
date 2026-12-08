# M1c/d — First original NTP playback in GSplus

2026-12-07. Source archives supplied by project owner; no third-party assets stored here.

- GSplus commit 41e71031debbde98e66ea5c5c67498e9b4726a6d, archive SHA256 b3e890df56ef3a2a02bc4f6b5413c7d7f79caaaf0c9d08e399b032b1c44d9a40.
- SDL 3.4.10 archive SHA256 30dce54890b17544a35e4521274762016af6ed59c2183b896ef5e6693e97fb6c.
- Unmodified emulator built and linked offline; ROM03 loaded, 9 MiB RAM, 48 kHz audio; demo disk booted to six-song menu (confirmed screenshot).
- Locally patched emulator selected B (Arnesune) at frame 360, released B at frame 365, ended capture at frame 960. Original disk's player executed; default channel doubling attempt, not yet isolated.

## Reproduce locally on Linux

Extract GSplus and SDL source locally. Apply `python tools/patch_gsplus_capture.py /path/to/gsplus` to clean pinned source. Then:

    cmake -G Ninja -S /path/to/gsplus/gsplus/src -B build-gsplus -DFETCHCONTENT_SOURCE_DIR_SDL3=/absolute/path/to/SDL-release-3.4.10 -DSDL_UNIX_CONSOLE_BUILD=ON -DSDL_X11=OFF -DSDL_WAYLAND=OFF
    cmake --build build-gsplus --target gsplus-sdl -j 8

In a disposable run directory put legal ROM03 as ROM and original demo disk copy as ntp.2mg. Create config.kegs containing s5d1 = ntp.2mg (and no slot 7 disk). Run with stdin closed:

    SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy NPU_TRACE=arnesune.csv /absolute/path/to/build-gsplus/gsplus -cfg config.kegs -g_limit_speed 2 </dev/null

This uses the existing core WAV writer before SDL device buffering. The test harness exits after capture rather than waiting for interactive input. Initial local prototype was executed successfully; the consolidated patch script here adds strict anchor checks and an environment gate, but has not itself been executed in CI.

## Corrected capture results

82,113 CSV rows: 78,888 writes (75,050 RAM, 3,838 register), 1,187 reads, 1,462 sound control writes, 288 IRQ additions and 288 removals (all osc 31). 899 E0 register reads. Timer setup observed: F9/00 frequency, volume 0, wave pointer/size 0, E1=3E, BF=08. 48 kHz 16-bit stereo WAV: 275,899 frames, peak 15048 (-6.76 dBFS). First capture had omitted R hook due to an unmatched source anchor; corrected in third run. No audio listening verification, real hardware comparison, or full-song playback test yet.

CSV fields: raw dfcyc, event, address/oscillator, value/count, previous or returned latch, sound control. R records newly fetched logical data in value and CPU-returned prior latch separately. CTL records new and old control values. IRQ records use g_cur_dfcyc rather than function-local bus time. Address must be preserved as 16-bit raw GLU pointer; register target is low 8 bits. Bit 6 of control selects wave RAM. Sequence order is file order. dfcyc uses 16 fractional bits in nominal slow-cycle units; do not assume CPU cycles. 279 timestamp reversals, all CTL -> IRQ- in this run. Do NOT sort or pass raw traces to strict M0 comparator. Resolve nested event timestamps and distinguish request/ack/read order before claiming golden fidelity. The WAV writer can omit silence; exact PCM/event synchronization still needs validation. The corrected trace is a preliminary reference, not yet a canonical golden trace.

Local capture SHA256:
- arnesune.csv ff06e10f7e75762c0c79d8ec98323fad6b1595810121a3e3e937f7c64f876a16
- arnesune.wav 2af6dacb3a7e2e81617d6606e50ebc0dc13baccdc926f9b2470d6fc71d38e5c6

Next: synthetic test song with no doubling, separate sequential event IDs from timestamp domains, validate read latch/IRQ order, compare runs and actual FPGA. Do not commit original song PCM or wave RAM trace (it includes original copyrighted sample data). The independent patch script modifies a local GPLv3 GSplus checkout; preserve upstream license if distributing a modified emulator.
