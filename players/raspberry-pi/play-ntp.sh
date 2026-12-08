#!/usr/bin/env bash
# Raspberry Pi OS / Linux: ALSA handles hardware clock, HDMI negotiation and buffering.
set -euo pipefail
if (( $# < 1 || $# > 3 )); then
    echo 'Usage: play-ntp.sh song.ntp [ALSA device=default] [seconds=0]' >&2
    echo 'List ALSA PCM devices with: aplay -L' >&2
    exit 2
fi
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
player=${NPU_PCM_BIN:-"$root/build/ntp_pcm"}
if [[ ! -x "$player" ]]; then echo "Build ntp_pcm first or set NPU_PCM_BIN: $player" >&2; exit 2; fi
command -v aplay >/dev/null || { echo 'Install alsa-utils (aplay) first.' >&2; exit 2; }
"$player" "$1" "${3:-0}" | aplay -q -D "${2:-default}" -t raw -f S16_LE -c 2 -r 48000 --buffer-time=100000 --period-time=25000
