from pathlib import Path
import sys,math
out=Path(sys.argv[1])
# 31 records; first payload is only 504 bytes in a 1 KiB window.
# Record 2 is packed at page 2, in the first window's unused tail.
# 31st instrument and order table cross the old header boundary.
meta=[(1,504,48,0,0,18)]
meta += [(5,256,32+(i%16),i%16,i+1,0) for i in range(1,31)]
waves=[]
for i,(typ,n,v,f,pg,rts) in enumerate(meta):
    length=n-8 if typ==1 else n
    w=bytes(round(128+80*math.sin(math.tau*8*j/256)) for j in range(length))
    waves.append(w+(bytes(8) if typ==1 else b''))
h=b'nfc!'+bytes([0,4,len(meta),2,27,1,0,0,1])
for typ,n,v,f,pg,rts in meta:h+=bytes([typ,n&255,n>>8,v,f,pg,rts])
p=bytearray(2048)
def cell(pat,r,t,n=0,i=0,e=0,x=0):p[pat*1024+r*16+t*4:pat*1024+r*16+t*4+4]=bytes([n,i,e,x])
cell(0,0,0,25,1);cell(0,0,1,29,2);cell(0,0,2,32,16);cell(0,0,3,37,31)
cell(0,2,0,29,31);cell(0,2,1,32,1)
cell(0,4,0,0,0,13,0)
cell(1,0,0,25,31);cell(1,0,1,29,1);cell(1,0,2,32,2);cell(1,0,3,37,30)
cell(1,4,0,0,0,15,0)
(out/'PACKED.NTP').write_bytes(h+bytes([0,1]+[1]*25)+p+b''.join(waves))
