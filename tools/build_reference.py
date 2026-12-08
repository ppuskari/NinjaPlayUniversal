#!/usr/bin/env python3
"""Rebuild the original NTP reference from a local extracted source directory."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile

REFERENCE = {
    "ninjatrackerplus.s": ("ntpplayer", 34672, "0a0e2ee14a6e27fdc1f42f3ece099ee305b56bdb8825236da4f9c0b3937613bf"),
    "call_player_sample.s": ("ntpcall", 122, "3cb276303c3c9a0ff9fcba918ae0c809b6f3da9fcada66e010149efbd30f5564"),
}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--merlin", type=Path, required=True)
    ap.add_argument("--library", type=Path, required=True)
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="npu-ntp-") as directory:
        work = Path(directory)
        built = {}
        for source, (binary, size, digest) in REFERENCE.items():
            raw = (a.source / source).read_bytes()
            normalized = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
            (work / source).write_bytes(b"                        typ $06\n" + normalized)
            run = subprocess.run([str(a.merlin.resolve()), str(a.library.resolve()), source],
                                 cwd=work, capture_output=True, text=True, errors="replace")
            print(run.stdout, end="")
            print(run.stderr, end="")
            output = work / binary
            if run.returncode != 0 or not output.is_file():
                ap.exit(1, f"assembly failed for {source}\n")
            data = output.read_bytes()
            if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
                ap.exit(1, f"reference mismatch for {binary}\n")
            built[binary] = data
            print(f"PASS {binary}: {size} bytes, SHA256 {digest}")
        for binary, data in built.items():
            (a.out / binary).write_bytes(data)

if __name__ == "__main__":
    main()
