# M2B — Native NTP loader

2026-12-07. Portable C99, no allocation, OS APIs or dependencies in the loader. The caller supplies a stable contiguous input buffer and a song structure. Names, order, patterns and sample data are borrowed spans; no duplicated song payload. This is a memory-backed loader, not an SD-backed streaming reader. On Pico 2, a large song plus DOC RAM, HDMI and other state may exceed SRAM; a future reader backend must avoid buffering an entire large module.

Decode versions 0/1/2, implicit two-oscillator allocation in v0/v1, explicit allocation in v2, 16-/24-bit lengths, loop metadata, signed finetune nibble and pattern cells. Reserve oscillator 31 and reject overlapping track allocations. Resident sample placement copies raw bytes including zero terminators; streamed samples remain in the source buffer. Unwritten DOC RAM is untouched. Strict framing rejects trailing data. Full semantic validation of note/effect ranges, loop relationships, waveform alignment, reserved stream buffer overlap and actual streaming are not implemented; do not use parsed fields directly to drive hardware without sequencer validation.

## Local verification

Both GCC strict C99 and Clang ASan/UBSan builds passed all five CTest suites (doc_bus, trace_comparator, ntp_structure, ntp_native, ntp_api). Native test compares metadata, sample hashes, all pattern cells and DOC image hash with independent Python structural parser. Truncation at every byte of each version fixture; malformed header, invalid oscillator, bad order, resident overflow, streamed sample >64K, all 16 signed finetune nibbles, C API bounds, preservation of unrelated RAM. Private corpus: ten original songs plus NPU Four Tones passed. Version 1 tested with synthetic fixture only.

The 256 resident sample bytes and addresses emitted by the original GSplus NPU Four Tones capture (last 256 wave writes) match the C-produced DOC RAM exactly. Unexpected finding: the 256 preceding writes of value 0x80 target FE00-FEFF, not 0000-00FF. Original setup_docram enters 8-bit accumulator mode and clears only sound_address low byte; high byte retains prior GLU state in this run. Do not assert that the reference always fills page zero. Timer initialization is separate from resident sample loading; M2C/M2D must validate actual timer waveform and address state. No waveform synthesis, IRQ delivery, effect execution or new audio in M2B.

## Build and exercise

    cmake -S . -B build
    cmake --build build --config Release
    ctest --test-dir build -C Release --output-on-failure

For original song corpus testing set NPU_NTP_CORPUS to a local directory containing the extracted NTP files, then run CTest. The private corpus is skipped by default in CI. Run ntp_dump song.ntp [doc-image.bin] to print fields, checksums and optionally write a 64 KiB image based on zero-initialized RAM. The image is resident payload only; not a snapshot of the entire running emulator DOC.

No third-party assets committed. No a2fpga changes. Cross-platform GitHub CI remains to be verified.
