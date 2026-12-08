#!/usr/bin/env python3
from pathlib import Path
import sys
from prepare import fixture
b=bytearray(fixture())
b[17]=11
b[21:1045]=bytes(1024)
def c(row,tr,n=0,i=0,e=0,p=0):
    a=21+16*row+4*tr;b[a:a+4]=bytes((n,i,e,p))
# Portamento both directions and remembered rate, then porta + volume.
c(0,0,25,1)
c(1,0,37,0,3,8)
for r in range(2,6):c(r,0,0,0,3,0)
c(6,0,25,0,3,0)
for r in range(7,11):c(r,0,0,0,5,2)
c(11,0,0,0,12,0)
# Vibrato, nibble memory, combined vibrato/volume.
c(13,1,37,1,4,0x7f)
for r,p in [(14,0x00),(15,0x03),(16,0x90),(17,0x0f)]:c(r,1,0,0,4,p)
for r in range(18,24):c(r,1,0,0,6,0x02 if r<21 else 0x20)
c(24,1,0,0,12,0)
# Tremolo with parameter memory and saturation.
c(26,2,32,1,7,0x9f)
for r,p in [(27,0),(28,0x50),(29,0x03),(30,0x0f),(31,0)]:c(r,2,0,0,7,p)
c(32,2,0,0,12,0)
# Four concurrent effects to exercise 1 MHz foreground workload.
c(34,0,25,1,4,0x8f)
c(34,1,32,1,7,0x7f)
c(34,2,37,1,0,0x37)
c(34,3,25,1)
c(35,3,37,0,3,5)
for r in range(35,43):
    c(r,0,0,0,6,0x01)
    c(r,1,0,0,7,0)
    c(r,2,0,0,0,0x37)
    if r>35:c(r,3,0,0,5,0x01)
for tr in range(4):c(43,tr,0,0,12,0)
c(45,0,0,0,15,0)
Path(sys.argv[1]).write_bytes(b)
