# M2A — deterministic reference fixture

2026-12-07. Existing a2fpga hardware untouched. The owner confirmed the physical IIgs sound GLU works with the FPGA DOC; IIe slot IRQ behavior is not yet tested.

## Local experiment

The previously instrumented pinned GSplus tree was updated with sequential event IDs and explicit call-site dfcyc for IRQ removals. WAV recording in capture mode now includes silent frames and counts them in the RIFF header. The original demo disk was copied; only the Arnesune file payload/EOF and the first NTPprepare argument in NTPCALL were changed. The latter changes channel doubling from 1 to 0. NTPPLAYER remains original. Synthetic MOD: four tracks, one 256-byte eight-cycle sine loop, four successive notes, volume zero three rows after each note starts. Original PHP converter, STREAM_FORBIDDEN. No copyrighted assets included in git.

The experiment used incremental edits on the local emulator; the consolidated patch script and parameterized fixture script in this commit reproduce the edits but have not themselves been rerun from a clean checkout. The capture validator is also new and has not yet been run locally.

## Reproduction

Use clean GSplus commit 41e71031debbde98e66ea5c5c67498e9b4726a6d and local SDL3 3.4.10. Apply tools/patch_gsplus_m2a.py instead of the M1 script, then build using the offline CMake instructions in m1cd-first-playback.md.

    python tools/make_m2a_fixture.py --demo /local/ntp.2mg --converter /local/ntpconverter.php --out /local/m2a
    python tools/patch_gsplus_m2a.py /local/gsplus

Create two disposable run directories with independent copies of ROM03, config.kegs and generated ntp.2mg. Boot using the same M1 flags but NPU_TRACE=trace.csv. Run from each directory separately; output file remains named arnesune.wav for compatibility with the test driver, although its content is synthetic.

    python tools/check_m2a_capture.py /local/run3 /local/run4

## Measured results

Both independent eight-cycle fixture runs were bit-identical:
- 69981 ordered events, 0 timestamp reversals.
- 66016 W (65784 wave RAM, 232 register), 1459 R, 1794 CTL, 356 IRQ+ and 356 IRQ-; all captured IRQs oscillator 31.
- 480619 frames, 48 kHz stereo signed 16-bit PCM, peak 4641, approximately 10.013 seconds.
- Sustained sections 3.0–3.2 s right ~260 Hz, 3.5–3.7 s left ~330 Hz, 4.0–4.2 s left ~390 Hz, 4.4–4.6 s right ~515 Hz; opposite channel zero in these sections. Approximate FFT estimates, not precise pitch certification.
- Trace SHA256 24a094ba6e400a0bb65799b5f69ff7d0ac9b9858bff853382d5a57a8873ec6f0.
- WAV SHA256 b951af404f06ff900691a96275701ac14e7dea0b9d3dc868803ee0134e5ef2b7.
- Earlier one-cycle version also matched across two runs; its low pitch was less suitable for listening.

CSV fields: sequence, dfcyc, op, address/osc, value/count, prior/returned latch, control. Sequence is authoritative operation order. IRQ- uses bus call-site time, IRQ+ still uses emulator global event context rather than exact oscillator sample boundary. R is logged after side effects. No universal monotonicity guarantee for other songs; no sorting. Capture is a deterministic reference for this fixture, not a proof of hardware timing or exact trace/PCM phase alignment. The original demo launcher is modified only in the disposable copy. Do not redistribute the staged disk or original reference code.

Next: M2B C loader, M2C oscillator engine and playback comparison, M2D interrupt and swap tests. Do not add FPGA IRQ logic until IIe slot behavior and existing GLU behavior are verified separately.
