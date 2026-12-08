# M2D — Autonomous DOC scan and IRQ model (2026-12-07)

M2C output-rate renderer remains unchanged; the new `doc_scan` model is a separate integer scan-slot experiment. One slot is 32 master clocks; there are enabled+2 slots per scan, one oscillator per active slot. At each visit the sample address derives from a frequency accumulator and the waveform size/resolution. PCM is sample-and-hold from the oscillator visits; the host can also step individual slots and service an IRQ immediately. The model implements FIFO-ordered pending oscillator IDs (one pending IRQ per oscillator), E0 read/ack and idle last-ID status, control-change IRQ clearing, free-run/one-shot, GSplus-compatible paired swap and sync-start, and IIgs GLU address, data latch, auto-increment and master gain. It is not yet a cycle-verified model of physical ES5503: actual scan order, end-of-wave phase handling, zero frequency, sample-and-hold mixing, sync/AM behavior and IRQ arbitration need comparison to silicon/FPGA. Swap/SYNC tests are synthetic; no isolated original IIgs swap or sync capture yet. GLU model is logical, not bus-cycle timing, and does not implement ADC/busy flags. A host must service IRQs at appropriate boundaries rather than rendering large blocks without callbacks. No a2fpga edits.

## Local verification

- GCC and Clang ASan/UBSan builds: all seven CTest suites pass including the private M2B corpus.
- Oscillator 31, 32 enabled, F9 frequency, 256 nonzero samples: 499 IRQs in 10 seconds; period exactly 17918 slots (527 scans x 34 slots), 49.943423 Hz. IRQ read/ack tested each tick. GSplus M2A capture: 356 IRQ assertions, mean interval 20.020786 ms (~49.9481 Hz); this compares emulator event timestamps, not physical timer accuracy.
- Tests: pending IRQ duplicate suppression and FIFO order; unchanged control write retains pending IRQ, changed control clears; one-shot end starts halted swap partner; partner zero termination restarts first; one-shot zero terminator stops instead of swapping; paired sync-start; GLU read latch, address wrap, E0 fetch acknowledgement; exact rational slot count over one second.
- M2C replay rerun byte-identical to saved prior native raw WAV, so no regression in the established baseline.
- `doc_irq_demo` produces a synthetic 3-second four-tone WAV with 149 autonomous timer IRQs. Host services IRQ after every PCM frame. Note start ticks 13/37/61/85, stop ticks 31/55/79/103. Frequencies measured 258.5/327.5/388.5/516 Hz, R/L/L/R, silent opposite channel in sustained sections, peak 4641. GCC and sanitizer WAVs byte-identical, SHA256 d6c0178e269ce5fa167c1342b505fb9c822278d41c494808488238ec228506f0. This is an IRQ-driven synthetic test, not NTP sequencing or reference trace replay.

    cmake -S . -B build
    cmake --build build --config Release
    ctest --test-dir build -C Release --output-on-failure
    build/doc_irq_demo autonomous.wav

Next: compare isolated reference swap/termination and sync behavior, benchmark scan model against M2C, then implement a minimal resident NTP sequencer using the native timer. Preserve M2C as audio regression baseline and do not alter FPGA IRQ implementation until actual IIe slot tests establish a need.
