# M5B — ProDOS IRQ-driven NTP slot player

M5A remains at commit 98dad058 and branch petar/m5-6502-slot-preview. M5B uses actual VIA Timer 1 hardware instead of CPU delays; Shared audio mode only, with MB IOSEL and DEVSEL assigned to the selected same virtual slot. No changes to a2fpga. The player probes left T1, falls back to right T1, rejects both if neither looks idle. Reads IER bit 7 presence, IER/IFR bit 6, ACR bits 6/7. Does not read T1CL while probing (would acknowledge an event). No means to establish exclusive ownership of a polling user; even unarmed counters always decrement in the RTL. Require explicit Y confirmation with no other timer or DOC user; recheck before allocation. Does not discover IOSEL independently from DEVSEL; configure both explicitly. No probing unrelated slots.

ProDOS MLI ALLOC_INTERRUPT $40 then arm only chosen T1 with nominal 20458 latch (+2 clocks, 50Hz at 1.023MHz). Handler tests enabled and pending T1, acknowledges via T1CL, increments bounded pending counter, CLC/RTS if owned, SEC/RTS otherwise. Foreground processes rows, all DOC writes outside IRQ. No raw vector writes, no zero-page scratch. Wait has a bounded CPU-loop timeout; on missing IRQ or ESC, disable only T1, restore ACR and latch, acknowledge T1 and deallocate handler $41 before QUIT. Timer counter phase and prior pending state cannot be restored; do not take over live polling timer. Other VIA registers/IRQ enables preserved. On deallocate failure remain resident and ask reset. IRQ source check uses IER/IFR but does not arbitrate concurrent changes by another program. No T2 use yet. Fixed 50Hz, no BPM changes or arbitrary song loading yet.

Build:
    python players/ntp8-6502/build.py --out build-6502
    python -m pip install py65==1.2.0
    python tests/test_ntp8_via.py build-6502/NTP8.SYSTEM build-6502/song.ntp

M5B test uses py65 real NMOS code with a modeled VIA and minimal MLI dispatcher (not physical FPGA, real ProDOS or cycle-accurate IRQ). GitHub builds SYS artifact. Test on IIe/II+ Shared, normal speed initially, select MB slot, verify candidate left/right message, confirm only after stopping any other music. Four notes RLLR. ESC or natural end stops all DOC voices. M5A remains the software-timed fallback for Native DOC. No hardware validation yet.

Reference: https://prodos8.com/docs/techref/calls-to-the-mli/ and https://prodos8.com/docs/technote/12/ ; a2fpga_core M10 A1 a2e2d6c63b5ddc02793da1664981b7746e012a33 hdl/support/via6522.vhd and hdl/mockingboard/mockingboard.sv.

## M5A historical notes

# M5A — NMOS 6502 slot-native NTP player, first hardware checkpoint

Source baseline: a2fpga_core M10 A1 commit a2e2d6c63b5ddc02793da1664981b7746e012a33. Its Enhanced sound_glu.sv and top.sv expose the DOC GLU via DEVSEL mapped to MOCKINGBOARD_ID (2), only if non-IIgs DIP and Native DOC or Shared selected. Enhanced owns DOC through MB translator; Original also unavailable. In split slot mapping MB IOSEL alone is insufficient: DEVSEL must also be MB. Select actual slot 1..7, no blind probing. Slot base C080+16*slot; offsets 0 control, 1 data, 2 pointer low, 3 high, 4..6 DOC signature, 7=11 mirror version, 8=A2/A3 mode, 9 extension status.

Critical limitation of this snapshot: slot reads use CPU write shadow except E1; E0 is not live IRQ state. doc5503.sv osc_int_r is only assigned on host E0 write, not oscillator events; top.sv IRQ combines MB/VDP/SSC/Uthernet, not DOC. No genuine DOC IRQ service or polling yet. Native IIgs software accesses the physical IIgs GLU and its own real DOC interrupts, which does not prove the FPGA has them. This test uses approximate CPU delay at 1.023MHz, never touches IRQ vectors, and is not proof of tracker timing. Future firmware work requires actual IRQ pending/ack, live E0/HALT readback and routed IRQ with exclusive ownership; no FPGA or MCU modification here.

Pure NMOS instructions, ProDOS SYS load $2000, no zero-page scratch, embedded original-format NTP v0 data interpreted at runtime. Deliberately limited to four tracks, one ideal 256-byte sample at page 1, one pattern/order, untuned 72 notes, volume Cxx, speed F01..F1F, F00, instrument recall. Software delay between ticks adds variable row overhead and depends on CPU speed. Fixed sample layout verified by prepare.py before build; no runtime disk selection, arbitrary original songs, paired loops, streaming, IRQs or remaining effects yet. This is first slot-native playback checkpoint rather than full player.

Build from repo root with ca65/ld65 from cc65 and Python 3:
    python players/ntp8-6502/build.py --out build-6502
    python -m pip install py65
    python tests/test_ntp8_6502.py build-6502/NTP8.SYSTEM build-6502/song.ntp
The GitHub M5 cross-build workflow publishes SYS and fixture as artifact if tests pass. For a custom compatible fixture use --song /path/to/song.ntp. Copy NTP8.SYSTEM to a ProDOS volume as file type $FF (SYS), aux $0000, not BIN. Run from ProDOS launcher. Select actual virtual MB DEVSEL slot. Confirm Y only with no other DOC users: this stops all 32 voices and overwrites waveform page 1, without restoring prior state. ESC stops; code halts all oscillators and QUITs via MLI. First test on unaccelerated IIe/II+, Native DOC, then Shared. Do not toggle audio mode during playback. IIgs DIP/native C03C access is a later distinct backend. Test harness models register writes/readback, not FPGA, PCM or bus timing. No actual audio or physical test yet.
