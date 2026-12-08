from pathlib import Path
import sys,math
out=Path(sys.argv[1])
def wave(n,cycles,env):
    return bytes(max(1,min(255,round(128+80*math.sin(math.tau*cycles*j/n)*env(j/n)))) for j in range(n))
# Two nonideal sustain pairs, plus type4 ideal one-shot and type5 loop.
meta=[(2,509,48,0,2,9),(3,499,48,0,4,9),(6,256,44,0,6,0),(3,251,44,0,7,0),(4,256,40,0,8,0),(5,256,36,0,9,0)]
waves=[wave(501,15,lambda t:min(1,t*12))+bytes(8),wave(491,15,lambda t:.7)+bytes(8),wave(256,8,lambda t:min(1,t*8)),wave(243,7,lambda t:.6)+bytes(8),wave(256,8,lambda t:1-t),wave(256,8,lambda t:.8)]
h=b'nfc!'+bytes([0,4,len(meta),1,1,1,0,0,1])
for ty,n,v,f,pg,sz in meta:h+=bytes([ty,n&255,n>>8,v,f,pg,sz])
p=bytearray(1024)
def cell(r,t,n=0,i=0,e=0,x=0):p[r*16+t*4:r*16+t*4+4]=bytes([n,i,e,x])
cell(0,0,25,1);cell(0,1,29,3);cell(0,2,32,5);cell(0,3,37,6)
cell(4,0,29,0);cell(4,1,32,0);cell(4,2,35,5);cell(4,3,32,6)
cell(8,0,32,1,4,0x24);cell(8,1,37,3);cell(8,2,0,0,9,12)
cell(12,0,0,1);cell(12,1,29,3,14,0xd2);cell(12,2,37,5);cell(12,3,32,6)
cell(16,0,0,0,15,0)
(out/'RETARGET.NTP').write_bytes(h+b'\0'+p+b''.join(waves))
