# M7 A6R5 — explicit player setup

Parent A6R4 (3f5fbc5c0ae588028ffb6c8d2bc0531689ca649f). App-only;
no A2FPGA, BL616 or A2XBus protocol changes. Keep the known-good RC1 disk.

At launch NTPDIAG shows editable, current values. No bare digit launches
the picker. RETURN validates the selected non-overlapping DEVSEL slots,
DOC V1 Shared ($A3) and MCU capabilities, then opens the directory.
Configuration errors stay in setup; Q or ESC quits. No slot scan.
Inputs are case-insensitive.

* L: media mailbox slot 1-7 (default 3; set 2 for Petar's current board).
* S: DOC/Mockingboard slot 1-7 (default 4). DEVSEL and IOSEL must both be
  Mockingboard; audio mode must be Shared, so the VIA timer is available.
* M: toggle MCU sample copy (Y/N; default N).
* A: AUX with predictive pattern cache; B: AUX demand-only, both require
  the existing machine/ownership consent. D returns to disk/SDRAM cache.
* T: toggle the existing explicitly opted-in stale masked T1 override
  (default N; still not safe to override a timer used by another program).
* RETURN: continue. Q/ESC: quit. An invalid digit or ESC in a slot
  selection cancels that edit, leaving its old value.

For current IIe configuration: M, L, 2, S, 4, RETURN.
Ordering of settings does not matter. Check M=Y, L=2, S=4,
T=N, CACHE=D before proceeding. Settings are session-only, not persisted.
The SD directory and playback controls are unchanged.

Code size is capped at $2000-$6DFF. To recover space, remove vestigial
ProDOS file-open flags/parameter blocks and the no-op close wrapper left
over from the pre-direct-SD loader. The MCU snapshot and IRQ/DOC cleanup
remain in their existing routines, and no sample or timing tables move
relative to the fixed song/cache memory region. Diagnostic messages were
shortened to fit the original code boundary without reducing cache size.

CI builds the actual NMOS SYS and runs the existing picker regressions plus
option-isolation, repeat edits, toggle behavior, lowercase, cancellation,
same-slot error recovery and no writes before confirmation. The workflow
packages an eight-MiB bootable fallback based on the repository's A1 disk,
not the user's exact RC1 volume. To preserve the exact RC1 package:

    python tools/update_ntpdiag.py --base M7-A6R3-RC1.po --system dist/a6r5/NTPDIAG.SYSTEM --out M7-A6R5-RC1.po

The tool verifies catalog, bitmap, boot blocks and unrelated root files, and
never changes the input image. The new player is the only replaced file.
Physical hardware validation remains required.
