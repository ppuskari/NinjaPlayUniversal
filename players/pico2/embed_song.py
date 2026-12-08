#!/usr/bin/env python3
"""Convert a local, immutable NTP file into a const flash-resident C array."""
import argparse
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("source",type=Path)
p.add_argument("output",type=Path)
a=p.parse_args()
data=a.source.read_bytes()
if not data.startswith(b"nfc!") or len(data)>2*1024*1024:
    raise SystemExit("Expected an NTP file (max 2 MiB embedded experiment)")
with a.output.open("w",encoding="ascii") as f:
    f.write("#include <stddef.h>\n#include <stdint.h>\nconst uint8_t npu_song_image[]={\n")
    for i in range(0,len(data),16):
        f.write("  "+",".join("0x%02x"%b for b in data[i:i+16])+",\n")
    f.write("};\nconst size_t npu_song_image_size=sizeof(npu_song_image);\n")
