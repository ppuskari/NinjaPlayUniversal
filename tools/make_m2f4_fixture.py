#!/usr/bin/env python3
"""Generate the synthetic M2F4 flow/effects listening fixture; no third-party data."""
import argparse
import math
from pathlib import Path
import struct

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    p = bytearray(3*64*2*4)
    def cell(pat, row, tr, n=0, i=0, e=0, arg=0):
        off = (pat*64*2+row*2+tr)*4
        p[off:off+4] = bytes([n,i,e,arg])
    for row,n,e,arg in [(0,25,14,0x60),(2,0,14,0x1f),(3,0,14,0x2f),
                          (4,0,14,0xb8),(5,0,14,0xa8),(6,37,14,0xd3),
                          (7,0,14,0x92),(8,0,14,0xc2),(9,0,14,0x61),
                          (10,32,14,0xe2),(12,0,11,1)]:
        cell(0,row,0,n,1 if row in (0,10) else 0,e,arg)
    cell(1,0,1,29,1,13,0x12)
    cell(2,12,0,25,1)
    cell(2,13,1,37,1)
    cell(2,16,0,0,0,12,0)
    cell(2,17,1,0,0,12,0)
    cell(2,18,0,0,0,15,0)
    b = (b'nfc!'+bytes([0,2,1,3,3,1,0,5])+struct.pack('<H',256)
         +bytes([48,0,0,0])+bytes([0,1,2])+p
         +bytes(round(128+110*math.sin(i*8*2*math.pi/256)) for i in range(256)))
    a.out.write_bytes(b)

if __name__ == '__main__':
    main()
