#!/usr/bin/env python3
"""Replace only NTPDIAG.SYSTEM on a flat 8 MiB ProDOS diagnostic image.

Source image is immutable; verify directory, allocation and every unrelated
root-file payload before writing a separate output. Input may be the user's RC1
volume or the repository's earlier fallback boot volume; never imply equivalence.
"""
import argparse
import hashlib
from pathlib import Path
from upgrade_m7_a4_diag import audit, install, extract, u

def update(old, program):
    assert 0 < len(program) <= 0x4e00
    d = bytearray(old)
    _, _, _, before, _ = audit(old)
    assert "NTPDIAG.SYSTEM" in before
    assert old[before["NTPDIAG.SYSTEM"] + 16] == 0xff
    install(d, "NTPDIAG.SYSTEM", program, 0xff, 0x2000)
    _, _, _, after, _ = audit(d)
    assert d[:1024] == old[:1024] and set(before) == set(after)
    for name, p in before.items():
        q = after[name]
        if name != "NTPDIAG.SYSTEM":
            assert old[p:p+39] == d[q:q+39], name
            assert extract(old, p) == extract(d, q), name
    p = after["NTPDIAG.SYSTEM"]
    assert extract(d, p) == program
    assert d[p+16] == 0xff and u(d, p+31) == 0x2000
    print("Verified", len(after), "root entries; 8 MiB; SYS", len(program), "bytes")
    return d

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", required=True, type=Path)
    p.add_argument("--system", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    if a.out.resolve() in (a.base.resolve(), a.system.resolve()):
        p.error("output must be a separate file")
    data = update(a.base.read_bytes(), a.system.read_bytes())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_bytes(data)
    print("SHA256", hashlib.sha256(data).hexdigest())
if __name__ == "__main__":
    main()
