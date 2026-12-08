# M2E — First file-driven resident NTP playback

2026-12-07. Human listening accepted M2D. Portable C sequencer using the M2B loader, logical DOC bus and M2D autonomous scan model. No captured trace, 65816 execution, or hardcoded note timing required. The core itself does not use OS file or audio APIs. Host initializes DOC and master volume, starts sequencer and calls IRQ service promptly; CLI uses 48 kHz PCM and services after each frame. Current supported subset: untuned notes 1–72, resident types 0/4/5, instrument memory, default instrument volume, Cxx, Fxx (speed, tempo, stop), natural pattern/order progression and one-shot end. Advanced effects, nonideal loop/swap instruments, finetune, streaming, channel doubling, and full timing semantics are deferred. Preflight rejects unsupported patterns/instruments before backend writes. Unused unsupported instruments are also rejected. Loader coverage for the original corpus is not equivalent to playback coverage. Output is stereo, not separate surround channels.

Intentional departure from reference: allocate a dedicated unused 256-byte timer page and fill it with 128, instead of relying on page zero and the original GLU address initialization behavior. Preserve sample bytes. Require disjoint waveform allocation and an available timer page. No a2fpga changes.

## Local results

- All eight CTest suites passed in GCC and Clang ASan/UBSan builds, including private corpus loader checks and new synthetic v0 sequencer test (instrument recall, Cxx, F03/F00, F150 timer register, rejection before backend writes).
- Original converter-generated NPU Four Tones v2 NTP played natively: 370019 PCM frames, 385 IRQs, 64 rows, natural song end. Full stereo WAV SHA256 8d97dffa88b912321b684c66cffa5cec2fee31fcced881e67d11e82fb49940a6, identical GCC/sanitizer output.
- Aligned first audible sample: relative note starts 0/23066/46132/69197 (reference 0/23063/46126/69190), maximum difference 7 frames or 0.146 ms. FFT estimates 258.5/327.5/388.5/516 Hz (reference 258.5/327.5/388.5/517 Hz). Peak 4641 both, opposite channel silent during sustained notes. Not bit-exact audio. User listening validation pending.
- CLI writes separate output WAV, optional integer time limit 1..600 seconds, default 120. Use distinct input and output paths. It is not an interactive realtime player. Fresh backend required; arbitrary prior hardware state not validated. More complete note/effect semantics and error handling will be tested in M2F. No original songs have been certified for full native playback.

    cmake -S . -B build
    cmake --build build --config Release
    ctest --test-dir build -C Release --output-on-failure
    build/ntp_play /local/tone.ntp /local/native.wav

No proprietary source, ROMs, songs, generated WAVs or reference traces committed. Cross-platform CI not yet verified.
