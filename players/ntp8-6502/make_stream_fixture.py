#!/usr/bin/env python3
"""Original synthetic v2 stream-only four-track fixture; no third-party songs."""
from pathlib import Path
import math,sys
def fixture(long=True):
    lengths=[65792 if long else 512, 1024]
    start=bytes([2,4,2,1,1,0]) # version, tracks, instruments, patterns, orders, title len
    tracks=b''.join(bytes((i&1,0x20+i*2,0x80+i*2)) for i in range(4))
    def u24(v):return v.to_bytes(3,'little')
    def inst(kind,n,pos,loop):
        return bytes((kind,))+u24(n)+u24(pos)+u24(loop)+bytes((48,0,0,9,0))
    instruments=inst(8,lengths[0],0,0)+inst(9,lengths[1],23,257)
    patt=bytearray(1024)
    def cell(row,track,n=0,i=0,e=0,x=0):
        off=(row*4+track)*4;patt[off:off+4]=bytes((n,i,e,x))
    cell(0,0,37,1);cell(0,1,37,2)
    cell(2,1,41,2);cell(4,0,0,0,12,0)
    cell(5,1,0,0,12,0);cell(6,0,0,0,15,0)
    waves=b''.join(bytes(round(128+96*math.sin(2*math.pi*j/64)) for j in range(n)) for n in lengths)
    return b'nfc!'+start+tracks+instruments+b'\0'+patt+waves
if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
    (out/'STREAM.NTP').write_bytes(fixture())
    (out/'STREAM.SMALL.NTP').write_bytes(fixture(False))
