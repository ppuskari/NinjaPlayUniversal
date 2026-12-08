"""Synthetic file-driven WAV vs raw PCM equivalence, including time limits."""
import pathlib
import subprocess
import sys
import tempfile
import wave

pcm, wav = sys.argv[1:3]
with tempfile.TemporaryDirectory() as d:
    path = pathlib.Path(d)
    song = path / "flow.ntp"
    output = path / "flow.wav"
    subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve().parents[1] /
                    "tools" / "make_m2f4_fixture.py"), str(song)], check=True)
    for seconds in ("1", "15"):
        subprocess.run([wav, str(song), str(output), seconds], check=True)
        raw = subprocess.check_output([pcm, str(song), seconds])
        with wave.open(str(output), "rb") as w:
            assert w.getnchannels() == 2 and w.getsampwidth() == 2 and w.getframerate() == 48000
            expected = w.readframes(w.getnframes())
        assert raw == expected and len(raw) > 0
        if seconds == "1":
            assert len(raw) == 48000 * 4
        else:
            assert len(raw) < 15 * 48000 * 4
