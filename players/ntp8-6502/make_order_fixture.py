#!/usr/bin/env python3
"""Two-pattern order-list test, different waveform and DOC page."""
from pathlib import Path
import sys
import math
from prepare import fixture
b=fixture()
p=bytearray(2048)
# Pattern 1 plays first; F01 makes 64 rows take 1.28 seconds.
p[1024:1028]=bytes((25,1,15,1))
p[1024+16*4:1024+16*4+4]=bytes((0,0,12,0))
# Pattern 0 then plays a note on track 3 and stops.
p[12:16]=bytes((37,1,0,0))
p[16*4:16*4+4]=bytes((0,0,15,0))
header=bytearray(b[:20])
header[7:9]=bytes((2,2))
header[18]=3
wave=bytes(round(128+80*math.sin(i*4*2*math.pi/256)+20*math.sin(i*8*2*math.pi/256)) for i in range(256))
Path(sys.argv[1]).write_bytes(header+bytes((1,0))+p+wave)
