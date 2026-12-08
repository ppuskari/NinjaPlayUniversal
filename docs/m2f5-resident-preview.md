# M2F5 preview — Original resident songs

2026-12-07. M2F3 human listening accepted; IRQ collision fidelity remains unresolved. M2F4 initial candidate 7001889 passed GitHub push workflow 47985670980; local new flow tests passed GCC and Clang ASan/UBSan. The local checkout was reconstructed from repository content because the prior build directories did not persist. Core source blob hashes were verified against GitHub. New validator permits overlapping DOC power-of-two address windows only with disjoint resident payload pages, with eight zero stopper bytes for nonideal short instruments. Full address windows still reserved when selecting a dedicated timer page. This is a conservative policy and is not a physical proof of safe packing at extreme oscillator frequencies. Added positive packed layout test and negative missing-stopper/overlapping-payload tests; GCC strict C99 and Clang sanitizer tests pass locally. Original converter's packed layout explains why previous valid songs were rejected.

## Local playback
Six original resident modules rendered 30 seconds each without failure: Arnesune v0/v2, Spice It Up v0/v2, Blow Blow v0, Conrad v0. Three longer v0/v2 recordings:
- Arnesune v2: 120 seconds, 5,760,000 PCM frames, 5,993 timer IRQs, 999 rows, time limit. B02 jumps back in song. Peak 14288, no clipped PCM samples. First 30 seconds v0/v2 and GCC/Clang ASan/UBSan v2 all byte-identical SHA256 1c3f48362a2460264daef4346f053b85fd70e295470e755da8a0fdd5f0ce894f.
- Spice It Up v2: natural song end 3,614,651 frames (75.305 s), 3,761 timer ticks, 720 rows, peak 14288, no clipping.
- Blow Blow v0: 60-second preview, 2,996 timer ticks, 500 rows, peak 13058, no clipping.
- Synthetic flow fixture (tools/make_m2f4_fixture.py): 185490 frames (3.864375 s), 193 timer ticks, 31 rows, natural end, peak 4641. No new GSplus comparison performed for this fixture.
- Remaining four v2 files have streamed instruments (Conrad, Elysium, Livin' Sanity, Space Debris). Not supported by resident sequencer.

No new controlled reference captures in this session: original GSplus executable/build and trace directories did not persist. These are native playback previews, not reference-equivalence certification. Earlier Arnesune reference WAV used different setup and may omit silence. Full regression workflow for packed-waveform revision and human listening pending. M2F3/F4/F5 preview branches kept separate from stable main M2F2; no a2fpga changes, no original source/music/WAV files committed. Remaining limitations: F00 immediate stop vs reference next-row stop, ED volume write ordering, unsupported E3/E4/E7/EF and GS panning, independent IRQ service rather than intentionally losing timer ticks. Future tasks: controlled full-song reference trace, additional regression coverage, streamed samples and target deployment.

    cmake -S . -B build
    cmake --build build --config Release
    ctest --test-dir build -C Release --output-on-failure
    python tools/make_m2f4_fixture.py flow.ntp
    build/ntp_play flow.ntp flow.wav 15
    build/ntp_play /local/ARNESUNE-v2.ntp arnesune.wav 120

