from pathlib import Path
import math,sys
out=Path(sys.argv[1])
def create(name,meta,waves,rows):
    h=b'nfc!'+bytes([0,4,len(meta),1,1,1,0,0,1])
    for page,vol,fine in meta:h+=bytes([5,0,1,vol,fine,page,0])
    p=bytearray(1024)
    for r,t,n,i,e,x in rows:p[r*16+t*4:r*16+t*4+4]=bytes([n,i,e,x])
    assert all(len(w)==256 and all(w) for w in waves)
    (out/name).write_bytes(h+b'\0'+p+b''.join(waves))
sine=bytes(round(128+100*math.sin(j*math.tau/32)) for j in range(256))
tri=bytes(round(128+90*(2/math.pi)*math.asin(math.sin(j*math.tau/32))) for j in range(256))
square=bytes(192 if j%32<16 else 64 for j in range(256))
harm=bytes(round(128+72*math.sin(j*math.tau/32)+24*math.sin(j*math.tau/16)+10*math.sin(j*math.tau*3/32)) for j in range(256))
create('SINE.NTP',[(1,48,0)],[sine],[(0,0,25,1,0,0),(0,3,0,0,15,100),(8,0,29,0,0,0),(16,0,32,0,0,0),(24,0,37,0,0,0),(32,0,0,0,12,0),(34,0,0,0,15,0)])
create('MULTI.NTP',[(1,48,0),(7,40,0),(3,32,3),(11,45,15)],[sine,tri,square,harm],[(0,0,25,1,0,0),(0,3,0,0,15,100),(4,0,29,2,0,0),(8,0,32,3,0,0),(12,0,37,4,0,0),(16,0,25,1,0,0),(16,1,29,2,0,0),(16,2,32,3,0,0),(16,3,37,4,0,0),(20,0,29,0,0,0),(20,1,0,4,0,0),(21,1,0,0,14,0x92),(24,1,32,0,0,0),(24,2,0,0,14,0x57),(25,2,35,0,0,0),(28,3,29,1,14,0xd2),(32,0,0,0,15,0)])
