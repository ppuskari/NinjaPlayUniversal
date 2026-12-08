from pathlib import Path
import math,sys
out=Path(sys.argv[1])
# Visit 0 -> 64 -> 0 (same direct-mapped slot) -> 16 -> 17, with
# the second visit to 0 entering a different row using Dxx.
# Order list is 0,64,0,16,17; D04 enters row four of next order.
p=bytearray(65*1024)
def cell(pat,r,t,n=0,i=0,e=0,x=0):
    off=pat*1024+r*16+t*4;p[off:off+4]=bytes([n,i,e,x])
cell(0,0,0,25,1);cell(0,1,0,0,0,13,0)
cell(64,0,1,29,1);cell(64,1,0,0,0,13,4)
cell(0,4,2,32,1);cell(0,5,0,0,0,13,0)
cell(16,0,3,37,1);cell(16,1,0,0,0,13,0)
cell(17,0,0,29,1);cell(17,2,0,0,0,15,0)
# 4 misses: 64,0,16,17 (17 maps slot1), all after initial cached 0.
h=b'nfc!'+bytes([0,4,1,65,5,1,0,0,1,5,0,1,48,0,1,0])
wave=bytes(round(128+88*math.sin(math.tau*8*j/256)) for j in range(256))
(out/'CACHE.NTP').write_bytes(h+bytes([0,64,0,16,17])+p+wave)
