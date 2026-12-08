#!/usr/bin/env python3
"""Extended-effects trace fixture and recognizable public-domain melody."""
from pathlib import Path
import sys,math
from prepare import fixture
out=Path(sys.argv[1])
header=bytearray(fixture()[:20])
def make(name,orders,p,header=header,wave=None):
    h=bytearray(header);h[7]=len(p);h[8]=len(orders)
    if wave is None:wave=bytes(round(128+110*math.sin(j*8*2*math.pi/256)) for j in range(256))
    (out/name).write_bytes(h+bytes(orders)+b''.join(p)+wave)
def cell(p,r,t,n=0,i=0,e=0,x=0):
    off=r*16+t*4;p[off:off+4]=bytes((n,i,e,x))
p=[bytearray(1024) for _ in range(3)]
c=lambda *args:cell(p[0],*args)
c(0,0,25,1);c(0,1,0,0,15,4)
c(1,0,0,0,14,0x13)
c(2,0,0,0,14,0x25)
c(3,0,29,0,14,0x57)
c(4,0,0,0,14,0xa7)
c(5,0,0,0,14,0xb3)
c(6,0,0,0,14,0x60)
c(7,0,32,0,14,0x92)
c(8,0,0,0,14,0x62)
c(9,0,0,0,14,0xc2)
c(10,0,37,1,14,0xd2)
c(11,0,0,0,14,0xe2);c(11,1,32,1,4,0x8f)
c(12,0,0,0,15,32)
c(13,0,0,0,14,0x90);c(13,1,0,0,15,150)
c(14,0,0,0,9,0x42)
c(15,0,0,0,14,0x00)
c(16,0,0,0,14,0x80)
c(17,0,0,0,13,0x12)
cell(p[1],12,1,29,1)
cell(p[1],13,1,0,0,15,100)
cell(p[1],14,0,0,0,11,2)
cell(p[2],0,2,32,1)
cell(p[2],1,2,0,0,14,0xc0)
cell(p[2],2,2,35,1,14,0xd0)
cell(p[2],3,0,0,0,15,0)
cell(p[2],3,3,25,1) # F00 must not skip other tracks
make("EXTENDED.NTP",[0,1,2],p)
# Ode to Joy: opening melody, one harmonic loop.
# NTP pitch table note 25=C; waveform uses 8 cycles per page.
p=[bytearray(1024) for _ in range(2)]
mel=[29,29,30,32,32,30,29,27,25,25,27,29,29,27,27,
     29,29,30,32,32,30,29,27,25,25,27,29,27,25,25]
row=0
for k,n in enumerate(mel):
    length=3 if k in (14,29) else 2
    pi,r=divmod(row,64);cell(p[pi],r,0,n,1,12,54)
    # A gentle volume ramp and cut provide articulation on the loop.
    pi,r=divmod(row+1,64);cell(p[pi],r,0,0,0,14,0xb8)
    if k%4==0:
        pi,r=divmod(row,64);cell(p[pi],r,1,13 if k<12 or k>=16 else 20,1,12,24)
        cell(p[pi],r,2,20 if k<12 or k>=16 else 15,1,12,16)
    row+=length
pi,r=divmod(row,64);cell(p[pi],r,0,0,0,15,0)
# 100 BPM with six ticks/row => 0.15 s rows, quarter note 0.30s.
cell(p[0],0,3,0,0,15,100) # 0.15s row, quarter 0.30s
wave=bytes(round(128+72*math.sin(j*8*2*math.pi/256)+24*math.sin(j*16*2*math.pi/256)+10*math.sin(j*24*2*math.pi/256)) for j in range(256))
assert all(wave)
make("JOY.NTP",[0,1],p,wave=wave)
