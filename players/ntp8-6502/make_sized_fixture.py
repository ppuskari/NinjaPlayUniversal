from pathlib import Path
import sys,math,random
out=Path(sys.argv[1])
def make_wave(n,cycles,decay=False):
    return bytes(max(1,min(255,round(128+96*math.sin(math.tau*cycles*j/n)*(math.exp(-4*j/n) if decay else 1)))) for j in range(n))
meta=[(5,256,48,0,1,0),(5,512,44,0,4,9),(0,777,42,0,8,18),(0,2053,50,0,16,36),(5,8192,36,0,32,45),(5,4096,36,0,64,36)]
waves=[make_wave(256,8),make_wave(512,16),make_wave(769,24,True)+bytes(8),make_wave(2045,41,True)+bytes(8),make_wave(8192,256),make_wave(4096,128)]
h=b'nfc!'+bytes([0,4,len(meta),1,1,1,0,0,1])
for ty,n,v,f,pg,sz in meta:h+=bytes([ty,n&255,n>>8,v,f,pg,sz])
p=bytearray(1024)
def cell(r,t,n=0,i=0,e=0,x=0):p[r*16+t*4:r*16+t*4+4]=bytes([n,i,e,x])
for t,(n,i) in enumerate([(25,1),(29,2),(32,3),(37,4)]):cell(0,t,n,i)
for r in (4,8,12,16,20,24):
    cell(r,0,25+(r//4)%5,5 if r==8 else 6 if r==16 else 1)
    cell(r,1,29,2);cell(r,2,32,3);cell(r,3,37,4)
cell(1,0,0,0,15,100);cell(28,0,0,0,15,0)
assert all(len(w)==m[1] for w,m in zip(waves,meta))
(out/'SIZED.NTP').write_bytes(h+b'\0'+p+b''.join(waves))
