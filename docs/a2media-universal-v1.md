# A2MEDIA Universal 1.0 P8 — first integration candidate
One 80-column launcher and three mutually exclusive NMOS 6502 overlays.
No FPGA, MCU or Debian change. Existing A6R6 standalone NTPDIAG remains
on the same 8 MiB image. Native IIgs 65C816 edition remains a future project.

## Usage
Select A2MEDIA.SYSTEM from the ProDOS selector. L media slot (default 2),
S DOC/MB slot (default 4), M MCU copy (default on), C cycle disk / demand /
prefetch, T explicit stale-timer override. Settings remain in the resident
menu until ProDOS quit; they are not persisted. AUX consent and probe stay
in the NTP engine; if declined it runs disk cache. Select 1 NTP, 2 MOD, 3
Internet radio. Q/Esc returns from module after cleanup; Q/Esc at menu
quits to ProDOS. In NTP playback Escape first stops playback. On II+
select Videx slot 3 or 40-column; V1 only exposes MOD in 40-column mode.
Do not use external console commands to change playback ownership while
a player is active. A7 publish/subscribe remains independent; this build
does not expose A7 capture/publish controls.

## Memory & build
System program starts at $2000, relocates menu to $0800-$13FF (checks
and reserves corresponding ProDOS bitmap bits); $1400-$17FF is a 1 KiB
OPEN buffer owned by ProDOS while open. Files are BIN overlays loaded
into $2000-$6DFF after size, full read, close, and A2U1 mode validation.
They aren't independently launchable SYS programs. Menu stack is restored
when returning; no other active overlay. Each module is freshly loaded.
NTP keeps its original song/cache/IRQ path and verifies/relinquishes its
lease; MOD stops and confirms idle now-playing where supported; radio
requests stop and checks active resource ID. Unknown stop/close state
refuses handoff. Existing no-device error returns to menu.
The launcher will refuse occupied memory and unknown or short modules.
Package builds from exact A6R6 image, preserves other entries (if the
base has A2MEDIA.SYSTEM its old content is retained as MODOLD.SYSTEM).

Source snapshots: a2media.system 40e8d03d3dca422b91bc21c61bc4e9c1ec095523 and
a2fpga_core e96e053f505ef0a87b2e4627ea86867a63269888; NTP source is current A6R6
503538cd50d20fe69bfaac62b37eb31992c8e6c5. Build adapts startup/return
only; standalone upstream player sources remain unchanged. py65 tests
execute actual launcher and module entries with mocked ROM/ProDOS and
absent mailbox; physical playback, real ProDOS file opens, render and
stop/return on each engine require hardware testing. This is a first
integration candidate, not a fully native IIgs release.
