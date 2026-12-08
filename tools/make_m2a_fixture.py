#!/usr/bin/env python3
"""Generate a synthetic MOD, convert locally, and stage a disposable NTP demo disk.
No original binaries, disk images or music are distributed by this script.
"""
import argparse
import hashlib
import math
from pathlib import Path
import struct
import subprocess

def text(s,n):
    return s.encode("ascii").ljust(n,b"\0")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--demo",type=Path,required=True)
    p.add_argument("--converter",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--php",default="php")
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    h=(text("NPU FOUR TONES",20)+text("SINE 256",22)
       +struct.pack(">HBBHH",128,0,48,0,128)+bytes(30*30)
       +bytes([1,0])+bytes(128)+b"M.K.")
    pattern=bytearray(1024)
    for row,track,period in [(0,0,428),(4,1,339),(8,2,285),(12,3,214)]:
        i=(row*4+track)*4
        pattern[i:i+4]=bytes([period>>8,period&255,0x10,0])
        j=((row+3)*4+track)*4
        pattern[j:j+4]=bytes([0,0,0x0c,0])
    mod=out/"tone.mod"
    mod.write_bytes(h+pattern+bytes(round(110*math.sin(i*8*2*math.pi/256))&255
                                   for i in range(256)))
    ntp=out/"tone.ntp"
    if ntp.exists():
        ntp.unlink()
    subprocess.run([a.php,str(a.converter.resolve()),str(mod),"STREAM_FORBIDDEN"],check=True)
    sample=ntp.read_bytes()
    b=bytearray(a.demo.read_bytes())
    if hashlib.sha256(b).hexdigest()!="350843388bde213b10101212fcd6e3f5affa3b4f25b74ea970b0b6ab85d14d97":
        raise ValueError("Fixture supports only the pinned original demo disk")
    base=int.from_bytes(b[24:28],"little")
    def block(n):
        return base+512*n
    entry=block(64)+4+39*9
    if b[entry+1:entry+12]!=b"ARNESUNE.NT" or len(sample)>=24216:
        raise ValueError("Unexpected directory or fixture size")
    key=int.from_bytes(b[entry+17:entry+19],"little")
    if key!=1541:
        raise ValueError("Unexpected sapling key")
    for i in range((len(sample)+511)//512):
        ptr=b[block(key)+i]+256*b[block(key)+256+i]
        if not ptr:
            raise ValueError("Unexpected sparse block")
        b[block(ptr):block(ptr)+512]=sample[i*512:(i+1)*512].ljust(512,b"\0")
    b[entry+21:entry+24]=len(sample).to_bytes(3,"little")
    # Only change the immediate argument of the first NTPprepare call.
    launcher=bytes(b[block(65):block(65)+122])
    sig=bytes.fromhex("a901002200000f")
    if launcher.count(sig)!=1:
        raise ValueError("Unexpected launcher")
    b[block(65):block(65)+122]=launcher.replace(sig,bytes.fromhex("a900002200000f"))
    target=out/"ntp.2mg"
    if target.resolve()==a.demo.resolve():
        raise ValueError("Refusing to overwrite original disk")
    target.write_bytes(b)

if __name__=="__main__":
    main()
