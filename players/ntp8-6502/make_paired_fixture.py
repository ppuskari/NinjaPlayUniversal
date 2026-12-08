from pathlib import Path
import math,sys
out=Path(sys.argv[1])
def wave(n,cycles,env):
    return bytes(max(1,min(255,round(128+88*math.sin(math.tau*cycles*j/n)*env(j/n)))) for j in range(n))
# Type 2 -> 7: partial attack then ideal sustain. Type 1: same-wave swap.
# Type 6 -> 7: full-window attack then ideal sustain.
meta=[(2,509,48,0,2,9),(7,512,48,0,4,9),(1,333,40,0,6,9),(6,256,44,0,8,0),(7,256,44,0,9,0),(5,256,35,0,10,0)]
waves=[wave(501,15,lambda t:min(1,t*16)*(.75+.25*(1-t)))+bytes(8),wave(512,16,lambda t:.72),wave(325,10,lambda t:.6+.4*math.sin(math.pi*t))+bytes(8),wave(256,8,lambda t:min(1,t*12)),wave(256,8,lambda t:.65),wave(256,8,lambda t:.7)]
h=b'nfc!'+bytes([0,4,len(meta),1,1,1,0,0,1])
for ty,n,v,f,pg,sz in meta:h+=bytes([ty,n&255,n>>8,v,f,pg,sz])
p=bytearray(1024)
def cell(r,t,n=0,i=0,e=0,x=0):p[r*16+t*4:r*16+t*4+4]=bytes([n,i,e,x])
cell(0,0,25,1);cell(0,1,29,3);cell(0,2,32,4);cell(0,3,37,6)
cell(1,3,0,0,15,100)
cell(4,0,29,0);cell(4,1,0,0,10,1);cell(4,2,35,0);cell(4,3,25,6)
cell(8,0,32,1,4,0x24);cell(8,1,32,3);cell(8,2,0,0,14,0x92);cell(8,3,29,6)
cell(12,0,0,3);cell(12,1,29,1,14,0xd2);cell(12,2,37,4);cell(12,3,32,6)
cell(16,0,37,6);cell(16,1,32,3);cell(16,2,29,1);cell(16,3,25,4)
cell(20,0,25,4);cell(20,1,29,6);cell(20,2,32,3);cell(20,3,37,1)
cell(24,0,0,0,12,0);cell(24,1,0,0,12,0);cell(24,2,0,0,12,0);cell(24,3,0,0,12,0)
cell(26,0,0,0,15,0)
assert all(len(w)==m[1] for w,m in zip(waves,meta))
(out/'PAIRED.NTP').write_bytes(h+b'\0'+p+b''.join(waves))
