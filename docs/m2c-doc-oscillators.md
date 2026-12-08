# M2C — Native software DOC oscillator model

A portable integer C99 approximation of ES5503 output-rate synthesis, with no emulator code or ROM dependencies at runtime. Register behavior and clock equation were studied against the pinned GSplus reference. All 32 oscillator structures, 64 KiB waveform RAM, Q14 phase, oscillator-count-dependent scan rate, aligned 256..32768 byte wave tables, resolution, free running and one-shot, sampled zero termination, master/voice gain, stereo bit-4 routing and saturating 16-bit PCM. 64-bit step prevents overflow at extreme legal rates. No memory allocation. Use es5503_read/write as npu_bus callbacks.

## Reproduce

    cmake -S . -B build
    cmake --build build --config Release
    ctest --test-dir build -C Release --output-on-failure
    build/doc_replay /local/m2a/run3/trace.csv /local/native.wav

doc_replay consumes sequential M2A CSV events in file order, maps dfcyc to 48kHz frames, executes W and CTL, ignores observational R and IRQ records. Output starts at emulator time zero, rather than the reference recorder start. For listening, trim both recordings to 12000 frames before first nonzero sample through 105600 frames after it. No normalization. Original trace remains local; do not commit copyrighted wave data. No new audio files committed.

## Measured comparison

69981 trace events -> 768824 native frames. Reference first audible sample 139320; native 427691. Alignment offset 288371 frames. Both aligned clips 117600 frames. Note ranges inclusive relative to aligned clip: 12000..29285, 35063..52344, 58126..75411, 81190..98478. Matched exactly across clips. 0.5 Hz FFT grid, Hann window on sustained 0.2-second sections: 258.5/327.5/388.5/517.0 Hz in both, R/L/L/R, zero opposite-channel signal in sections. Peak 4641 in both. 99.9723639456% identical PCM values including silence, Pearson correlation 0.9999657326, RMS error 14.72895 PCM units. Native/reference listening WAVs are not bit-exact; the observed differences may include loop-end sample treatment and subframe scheduling, not yet isolated.

GCC and Clang ASan/UBSan local builds pass all six CTest suites including the private M2B corpus. Native PCM identical between builds before widening step, and final widened-step GCC replay identical to original native output. New extreme step test passed in both builds. Remote CI not yet verified.

## Limits and next phase

This is not a physical-cycle DOC or complete player. Output-rate sampling can skip a terminator between sampled addresses, high frequencies can cross multiple loop boundaries and tiny increments quantize to zero. End-of-wave behavior is approximate. Sync/swap active modes explicitly return error; IRQ generation/acknowledgement and GLU read latch not implemented. Timer oscillator may halt on a zero byte; replay relies on pre-recorded writes, not local timer IRQs. Stereo mapping uses bit 4, not independent 8/16 channel output. Fixed reference clock 28.63636 MHz, no PAL profile. No Raspberry Pi or Pico performance measurement. M2D must implement native scan/timing, IRQ semantics, pairing/swap and timer, validate with isolated fixtures before running native sequencer. a2fpga untouched.
