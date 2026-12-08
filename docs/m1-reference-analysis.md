# M1 reference intake — 2026-12-07

Original reference distributions inspected locally, not included in the repository:
- ntpsources.zip SHA256 461260e35dc0b10176c05865d01c4e31694f704c0c3a9e5760fc093623dc52fb
- ntp.2mg SHA256 350843388bde213b10101212fcd6e3f5affa3b4f25b74ea970b0b6ab85d14d97
- ninjatrackerplus_tool222_v1.4.2mg SHA256 631a7ca30738b45bb531148f676de3ed77ef84df6aadcd9d49954e5bc5952226

The ZIP includes format documentation, a standalone Merlin32 65816 player, calling example, PHP converter and table generator. No explicit redistribution license identified in these text sources. Do not commit original archives, extracted files or music without permission.

## Verified architecture

The standalone player does not need the Tool 222 wrapper. The demo loads the player at $0F0000, song at $100000, launcher at $0300 and optional sound effect at $0E0000. The example requests channel doubling, falls back to normal if unsupported, limits volume to 180, and plays once. For first captures deliberately disable doubling and use known volume. Compare against the compiled reference before assuming a rebuilt binary is equivalent.

DOC access: IIgs sound control/data/address at $E1C03C/$E1C03D/$E1C03E-F. Firmware sound IRQ vector at $E1002C, volume at $E100CA and oscillator IRQ state at $E100CC. Instrument logical transactions plus raw timing and IRQ assertion/acknowledgement. Standalone source reserves oscillator **31** for tick timing (a comment incorrectly says 30). Default timer frequency register value is 249, 256-byte waveform at page 0, volume zero, free-running IRQ mode, oscillator enable register $E1=$3E. Default row speed is 6; tempo changes adjust timer oscillator frequency. Other oscillator IRQ jobs handle streamed music samples, instrument transitions and sound effects. For 6502 support, verify IRQ behavior at actual a2fpga slot boundary; polling is not presumed equivalent.

Versions 0/1 allocate two oscillators per track; v2 explicitly stores one/two oscillator allocations. Maximum usable music oscillators 31, with pairing and doubling constraints. Sample data is already DOC-encoded and includes termination bytes when applicable. Stream buffers are 512 bytes, and v1+ sample length and loop fields use 24-bit little-endian values. Preserve original sample bytes. Pattern order is followed by fixed 64-row, 4-byte-per-track pattern cells, then sequential waveform payloads. Inspect actual oscillator allocation rather than assuming two per track.

## Real corpus structural parse

All ten NTP files from the two supplied ProDOS volumes parsed with zero unexplained trailing bytes; all have four tracks.

| Volume | File | Version | Bytes | Streamed instruments |
|---|---|---:|---:|---:|
| Tool222 | ARNESUNE.NTP | 0 | 23948 | 0 |
| Tool222 | BLOWBLOW.NTP | 0 | 36834 | 0 |
| Tool222 | CONRAD.NTP | 0 | 34671 | 0 |
| Tool222 | SPICEITUP.NTP | 0 | 22683 | 0 |
| Demo | ARNESUNE.NTP | 2 | 24216 | 0 |
| Demo | SPICEITUP.NTP | 2 | 23119 | 0 |
| Demo | CONRAD.NTP | 2 | 35695 | 1 |
| Demo | ELYSIUM.NTP | 2 | 130180 | 3 |
| Demo | LIVININS.NTP | 2 | 141206 | 6 |
| Demo | SPACEDEBRIS.NTP | 2 | 347883 | 12 |

ARNESUNE v2 is particularly useful for one- and two-oscillator track handling. BLOWBLOW v0 is a nonstreamed starting point. Space Debris is an advanced streaming and banked-memory test, not an initial unaccelerated IIe requirement.

PHP converter syntax check and command-line invocation passed. A locally generated four-track MOD containing one 256-byte looping sine wave converted successfully using STREAM_FORBIDDEN: v2, 1 pattern, 1 instrument, 1330 bytes, 4 single-oscillator tracks, routing R/L/L/R, zero trailing bytes. No original song or converter output committed. Structural tests for v0/v1/v2 and all truncation boundaries pass; v1 has synthetic coverage only. Parser intentionally reports raw finetune and is not full semantic validation, a C loader or playback engine. Next: add generated MOD fixtures and pinned emulator captures. Merlin32, KEGS and ca65 not installed in the current local environment; no 65816 or 6502 code executed yet.
