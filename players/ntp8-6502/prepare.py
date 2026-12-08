#!/usr/bin/env python3
"""Generate or validate the restricted NTP v0 fixture and NMOS 6502 table."""
import argparse
from pathlib import Path
import math

PERIOD = [1712,1616,1524,1440,1356,1280,1208,1140,1076,1016,960,906,
          856,808,762,720,678,640,604,570,538,508,480,453,
          428,404,381,360,339,320,302,285,269,254,240,226,
          214,202,190,180,170,160,151,143,135,127,120,113,
          107,101,95,90,85,80,75,71,67,63,60,56,
          53,50,47,45,42,40,37,35,33,31,30,28]
def fixture():
    p=bytearray(1024)
    def cell(row,track,n=0,i=0,e=0,x=0):
        off=(row*4+track)*4
        p[off:off+4]=bytes((n,i,e,x))
    for k,n in enumerate((25,29,32,37)):
        cell(2+k*4,k,n,1)
        cell(5+k*4,k,0,0,12,0)
    cell(18,0,0,0,15,0)
    wave=bytes(round(128+110*math.sin(j*8*2*math.pi/256)) for j in range(256))
    return b'nfc!'+bytes([0,4,1,1,1,1,0,0,1,5,0,1,48,0,1,0,0])+p+wave
def validate(b):
    if len(b)!=1301 or b[:9]!=b'nfc!\0\4\1\1\1':
        raise ValueError("need v0, four tracks, one instrument, one pattern/order")
    if any(c>1 for c in b[9:13]) or b[13:16]!=bytes((5,0,1)) or b[16]>64 or b[17:21]!=bytes((0,1,0,0)):
        raise ValueError("need stereo routes, 256-byte ideal untuned loop at page 1, order 0")
    if not all(b[1045:]):
        raise ValueError("loop must contain no zero terminators")
    for i in range(21,1045,4):
        n,ins,e,x=b[i:i+4]
        if n>72 or ins>1 or not ((e==0 and x==0) or e==12 or (e==15 and x<32)):
            raise ValueError("unsupported note, instrument or effect")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    p.add_argument("--song",type=Path)
    a=p.parse_args()
    b=a.song.read_bytes() if a.song else fixture()
    validate(b)
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"song.ntp").write_bytes(b)
    values=[(113500627+(1645*v)//2)//(1645*v) for v in PERIOD]
    (a.out/"frequency.inc").write_text("freq_lo: .byte "+",".join(str(v&255) for v in values)+
                                    "\nfreq_hi: .byte "+",".join(str(v>>8) for v in values)+"\n")
if __name__=="__main__":
    main()
