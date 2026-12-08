from pathlib import Path
import sys,math
out=Path(sys.argv[1])
meta=[(5,32768,48,0,128,63),(0,777,40,0,4,18)]
waves=[bytes(round(128+88*math.sin(math.tau*1024*j/32768)) for j in range(32768)),bytes(round(128+75*math.sin(math.tau*24*j/769)*math.exp(-3*j/769)) for j in range(769))+bytes(8)]
h=b'nfc!'+bytes([0,4,len(meta),1,1,1,0,0,1])
for ty,n,v,f,pg,sz in meta:h+=bytes([ty,n&255,n>>8,v,f,pg,sz])
p=bytearray(1024)
def cell(r,t,n=0,i=0,e=0,x=0):p[r*16+t*4:r*16+t*4+4]=bytes([n,i,e,x])
cell(0,0,25,1);cell(0,1,29,2);cell(4,2,32,1);cell(4,3,37,2);cell(8,0,0,0,15,0)
(out/'LARGE.NTP').write_bytes(h+b'\0'+p+b''.join(waves))
