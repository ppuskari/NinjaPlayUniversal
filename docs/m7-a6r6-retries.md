# M7 A6R6 — acknowledged staging and sample-copy retries

Parent A6R5 ac3a0230fcbc01f08b2745729b8d98eeedae53e3. Application only.
No MCU, FPGA, radio, network capture or publishing changes.

A6R5 only restaged an acknowledged $48/$F2 sample-copy verification
failure. A failed $3E/$F2 SD-to-SDRAM stage advanced the jukebox after
cleanup. A6R6 retries both independently: one original attempt and five
retries per category, per selected song (at most eleven total attempts
if both budgets exhaust in succession). The exact number of attempts can
be lower on cancellation, unsafe cleanup, changed source, malformed file
or other non-retriable errors.

- Only a matching ACK for $3E/$F2 sets the stage-retry flag. No retries
  for unknown RC, missing/mismatched ACK, open or unrelated command.
- Confirm release through the existing cleanup path before reopening
  the same pathname. Do not query, copy or play a failed stage.
- Stage failure before the first verified snapshot has no trusted CRC;
  verify the fresh snapshot before use. A stage failure during a copy
  retry must not replace the already-pinned CRC and size. The existing
  identity check refuses a changed verified source.
- Continue existing copy retry logic for acknowledged $48/$F2.
- Display STAGING RETRY n/5 and COPY VERIFY FAILED. RESTAGING n/5.
- Escape during a stage or at the retry boundary cancels after cleanup;
  keyboard commands other than Escape are not consumed at that boundary.
- Jukebox skips only after exhausting the applicable retry budget or a
  non-retriable error; unsafe cleanup remains a reset-required stop.

Tests execute the real assembled NMOS player: five stage failures then
success, six stage failures then safe refusal, per-song reset, BUSY cleanup,
ambiguous ACK, cancellation, independent budgets and CRC identity across an
intervening stage failure, in addition to the complete previous regression.
The new disk is produced by replacing only NTPDIAG.SYSTEM on the exact
A6R5 8 MiB fallback image, verifying boot blocks, bitmap, every unrelated
root entry and file content. This is not a replacement of the user's
distinct earlier RC1 volume. The A6R5 setup controls are unchanged.
Hardware confirmation remains required.
