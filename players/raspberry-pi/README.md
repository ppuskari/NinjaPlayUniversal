# Raspberry Pi Zero 2 W / Raspberry Pi OS — M3 audio preview

This is a command-line playback path using the native NTP sequencer and DOC scan model. The C99 renderer writes 48 kHz stereo S16_LE PCM, with diagnostics on stderr. ALSA's aplay supplies hardware pacing and buffering; no WAV intermediary. Both resident and streamed instruments use the same sequencer. HDMI card names depend on the OS and display; do not assume a card number. Use the Pi's mini-HDMI port and a powered HDMI display or audio extractor that supports stereo audio.

From the repository root on Raspberry Pi OS:

    sudo apt install build-essential cmake python3 alsa-utils
    cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
    cmake --build build -j2
    ctest --test-dir build --output-on-failure
    aplay -L
    bash players/raspberry-pi/play-ntp.sh /path/to/song.ntp default

Replace default with the HDMI PCM device shown by aplay -L (a plughw or hdmi alias may be appropriate). The third argument is a duration in seconds; 0 or omitted means stop at natural song end, or use Ctrl-C for a repeating song. NPU_PCM_BIN overrides the renderer binary. Pipefail reports errors in either renderer or sink. Default buffer 100ms, period 25ms; tune only after measuring underruns. This is not yet a graphical player, playlist manager or boot-to-player image.

Validation: Linux x86-64 local strict C99 compilation, shell syntax check, and 120-second Space Debris raw output byte-identical to the M2H WAV payload. Offline raw output took ~0.75 seconds in the container, not a Pi benchmark. HDMI playback and real-time underrun behavior have not been tested on a physical Pi. No Pico 2 hardware backend or 6502 binary yet. The entire NTP input is still loaded into host RAM; SD-backed streaming is needed for constrained targets. The Pico 2 has no built-in HDMI port; an external output solution with actual audio support is required, not DVI video alone.
