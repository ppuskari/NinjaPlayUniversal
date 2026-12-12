# M7 A6 — extended effects candidate

Base: hardware-tested M7 A5 player. FPGA A3R1 and MCU M7 A1 unchanged. No prefetch, transport, waveform upload, timing or memory-map redesign. Eight 2 KiB pattern slots retained. Optional effect code occupies unused padding between aligned period-frequency lookup tables.

## Effect semantics

- E3x: per-track nonzero glissando enable; E30 disables. 3xx and 5xy emit the first tuned period not greater than the continuous period (clamped to table endpoints), preserving the underlying continuous slide accumulator. Bounded binary search over 72 entries.
- E4x/E7x: per-track vibrato/tremolo shape. Low two bits select sine, ramp, square, square alias (classic ProTracker). Bit 2 preserves phase across modulation setup rows. Shape 0 with default flag preserves the earlier NTP sine lookup and phase-reset behavior. Other shapes use the existing NTP 0..15 depth convention; ramp magnitude is floor(phase-half-index * depth / 32), reversing the magnitude on the negative half. These are deliberate classic-tracker-compatible extensions, not exact original NTP 1.4 trace equivalence.
- E0 filter and E8 unused remain accepted no-ops. EF invert loop still rejected: destructive sample mutation would violate the shared verified immutable SDRAM snapshot and could interfere with other voices. Needs separate design for resident and streamed waveform updates, explicit bounds, and zero-terminator semantics.
- Earlier local NTP 1.4 traces in docs/m2f1-effects.md and docs/m2f2-modulation.md establish original arpeggio restart behavior and default modulation setup-row phase reset. Do not change these based solely on generic MOD expectations. 5xy and 6xy retain current continuation semantics. 8xx still folds to stereo on the next trigger; resident 9xx remains ignored. ED0/EC0 and other established reference-specific cases unchanged.
- Ninjaforce original documentation https://www.ninjaforce.com/html/products_ninjatrackerplus.php lists E3/E4/E7/EF. Original source archive could not be retrieved during A6. Existing reference C engine is not modified and does not independently certify new effects.

## Tests

Synthetic eight_effect_fixture generates equivalent eight-track resident and streamed songs. Tests compare exact per-track DOC frequency and gain writes for square/ramp/sine, continuous phase, glissando and linear 3/5 slides, disabling glissando, absence of unintended retrigger during portamento, and refusal of EF before DOC writes. Stream startup duplicates initial pitch/gain by design. A5 collision-heavy prefetch, modeled mailbox latency and fault/cleanup tests remain in the suite. User's private real-world tracks are not committed. Test fixtures are original synthetic material.

Real Apple II test: use NTPDIAG.SYSTEM and copy STREAM.EIGHT.EFFECTS.NTP to the SD card; replay ATOMIC2, TWTCOME, CHEER and CYMPFANY to compare LAST TICK PEAK/LATE/SAT/MISS with A5. No claim of physical validation until then.
