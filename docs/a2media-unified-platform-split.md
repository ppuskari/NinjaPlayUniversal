# A2MEDIA unified frontend — proposed platform split

Goal: one consistent 80-column media environment with MOD, native NTP,
Internet radio and A2XBus audio sources/sinks. Preserve the tested playback
engines. Do not merge fragile time-critical code merely to reduce app count.

## Common control model

- One setup for relocatable mailbox slot and DOC/Mockingboard slot,
  storage/cache policy, MCU copy, transport status and device mode.
- Discover explicit capability/ABI signatures at configured slots, not
  arbitrary I/O scans. Preserve the independent A6R5 setup choices.
- Common catalog browsing, now-playing display, pause/stop, previous/next,
  single/repeat/folder jukebox and source mode. Show unsupported operations
  rather than silently dispatching commands to a different engine.
- MOD engine: existing BL616 MOD jukebox via A2MEDIA mailbox. No host
  replayer or duplication of audio.
- NTP engine: current native NMOS NinjaPlay CPU sequencer, virtual Shared
  DOC and VIA timer on II+/IIe. Exclusive lease, stage/copy verification,
  cache and cleanup remain authoritative. Do not let MOD or incoming
  remote audio take its DOC ownership while it is playing.
- Radio or Windows capture input: current A2RADIO resource RPCs, station
  catalog, MCU TCP audio receive path and Debian A2XBus gateway.
- Publishing: control and status for the separate A7 local-core PCM
  stream once a verified mailbox ABI exists. Do not assume the console's
  v/V controls are already callable from ProDOS.
- One active playback transport at first; stop/acknowledge release of the
  previous engine before switching. Publishing remains an orthogonal
  opt-in monitoring function; no network PCM feedback.

## Edition 1 — II Plus / IIe (NMOS 6502, 64K baseline)

Use ProDOS 8, standard 80-column firmware on IIe, external Videx-compatible
slot-3 output on II Plus as presently used, optionally 40-column fallback
for no 80-column card. Do not require AUX, enhanced 65C02 or IIe-specific
switches in the baseline. AUX caching remains optional and validated on
IIe. Current NinjaPlay SYSTEM is nearly 20 KiB and its fixed song/cache
region begins at $6E00; a naive static link of A2MEDIA and A2RADIO would
overrun the playback workspace.

First build an A2MEDIA.SYSTEM 80-column launcher that dispatches existing
tested mode binaries via a minimal versioned config/return contract.
Subsequently use overlays with mutually exclusive code/data ownership;
keep NTP's hot sequencer, IRQ, cache and memory map intact. Define a safe
ProDOS loader and return trampoline, explicitly own/free pages, preserve
ZP/ROM state, no assumed free RAM. Phase 1 may require a return to the
launcher after a mode exits rather than overlay switching during playback.
Test on 64K NMOS II+ and IIe hardware at 1 MHz before optimizing.

## Edition 2 — IIgs (native 65816, GS/OS)

Shared media-control ABI and catalog logic, separate 65816 frontend with
GS/OS event loop, 80-column text mode first, optional later desktop UI.
Use more main memory for catalog, buffers and asynchronous work rather
than porting the IIe limitations. Native IIgs Ensoniq GLU/DOC backend needs
independent verification: current A7 virtual slot DOC access is gated off
in GS mode, so the II+/IIe Shared-slot sequencer cannot simply be assumed
valid on IIgs. Determine native GS DOC ownership, timing, IRQ and capture
path; validate at 1/2.8 MHz and protect other sound users. Preserve
GNO/ME/Manager background compatibility as a later separate milestone.

## Ownership and deliverables

Start from the current relocatable A2MEDIA branch
(petar/m8-relocatable-mailbox-a1, src/a2media_m2.s), NinjaPlay A6R6 and
A2RADIO A5 source (clients/a2radio-prodos/a2radio.s at A7). Freeze the
individual known-good builds; first ship integrated frontend dispatch,
then replace screen duplication and introduce shared C/assembly protocol
definitions. Each step must retain the existing 8 MiB boot-volume
packaging and physical regression tests. No implementation in this
document; the 65C816 design and overlay memory/return contract are next
work items.
