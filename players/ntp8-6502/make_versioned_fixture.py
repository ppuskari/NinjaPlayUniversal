"""Encode existing resident v0 fixtures as genuine v1 and v2 files."""
from pathlib import Path
import sys
out=Path(sys.argv[1])
def convert(src,ver,single=False):
    b=(out/src).read_bytes();n=b[6];header=bytearray(b[:9]);header[4]=ver
    if ver==2:header+=bytes([255])+b'M6 named song '+b'X'*241
    for t in range(4):
        header+=bytes([b[9+t],0])
        if ver==2:header.append(2*t|(0 if single and t==2 else 128))
    for i in range(n):
        off=13+7*i
        header+=b[off:off+3]+b'\0'+bytes(6)+b[off+3:off+7]
        if ver==2:
            name=(b'Instrument '+str(i+1).encode()) if i%2 else b'Y'*255
            header+=bytes([len(name)])+name
    return bytes(header)+b[13+7*n:]
(out/'V1SIZED.NTP').write_bytes(convert('SIZED.NTP',1))
(out/'V2SIZED.NTP').write_bytes(convert('SIZED.NTP',2,True))
(out/'V2PAIR.NTP').write_bytes(convert('RETARGET.NTP',2))
