#!/usr/bin/env python3
"""Patch the existing M7 A4 diagnostic volume with the A4R1 SYS only."""
import argparse
import hashlib
import zipfile
from pathlib import Path
from upgrade_m7_a4_diag import audit, install, extract, u

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--build",type=Path,required=True)
    p.add_argument("--out",type=Path,default=Path("disks"))
    a=p.parse_args()
    old=a.base.read_bytes()
    d=bytearray(old)
    _,_,_,before,_=audit(old)
    assert "NTPDIAG.SYSTEM" in before and "STREAM.8.L.NTP" in before
    player=(a.build/"NTP8.SYSTEM").read_bytes()
    note=extract(old,before["M7.README"])
    note=note.replace(b"M7 EIGHT CHANNEL A4\r",b"M7 EIGHT CHANNEL A4R1\r")
    note+=b"ACKNOWLEDGED COPY F2: HALT, CLEANUP, RESTAGE SAME CRC AND SIZE ONCE.\r"
    install(d,"NTPDIAG.SYSTEM",player,0xff,0x2000)
    install(d,"M7.README",note,4,0)
    _,_,_,after,_=audit(d)
    assert set(before)==set(after) and old[:1024]==d[:1024]
    for name,p0 in before.items():
        p1=after[name]
        if name not in ("NTPDIAG.SYSTEM","M7.README"):
            assert old[p0:p0+39]==d[p1:p1+39] and extract(old,p0)==extract(d,p1),name
    assert extract(d,after["NTPDIAG.SYSTEM"])==player
    assert d[after["NTPDIAG.SYSTEM"]+16]==0xff and u(d,after["NTPDIAG.SYSTEM"]+31)==0x2000
    a.out.mkdir(parents=True,exist_ok=True)
    image=a.out/"M7-EIGHT-A4R1-DIAG.po"
    image.write_bytes(d)
    with zipfile.ZipFile(a.out/"M7-EIGHT-A4R1-DIAG.zip","w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        z.write(image,image.name)
        z.writestr("README.txt",note.decode("ascii").replace("\r","\n"))
        for name in sorted(a.build.glob("STREAM*.NTP")):
            z.write(name,"SD-TEST-FILES/"+name.name)
    print("Verified",len(after),"entries; player",len(player),"bytes; SHA256",hashlib.sha256(d).hexdigest())
if __name__=="__main__":main()
