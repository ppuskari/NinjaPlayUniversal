#!/usr/bin/env python3
"""Install launcher/overlays into the exact previous 8 MiB boot image."""
import argparse, hashlib, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from upgrade_m7_a4_diag import audit,install,extract,u
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    old=a.base.read_bytes();d=bytearray(old);_,_,_,before,_=audit(old)
    replacements={}
    if 'A2MEDIA.SYSTEM' in before:
        q=before['A2MEDIA.SYSTEM']
        assert 'MODOLD.SYSTEM' not in before
        replacements['MODOLD.SYSTEM']=(extract(old,q),old[q+16],u(old,q+31))
    for name in ['A2MEDIA.SYSTEM','A2NTP.BIN','A2MOD.BIN','A2RADIO.BIN']:
        assert name=='A2MEDIA.SYSTEM' or name not in before
        replacements[name]=((a.build/name).read_bytes(),0xff if name.endswith('.SYSTEM') else 6,0x2000)
    for name,(data,typ,aux) in replacements.items():install(d,name,data,typ,aux)
    _,_,_,after,_=audit(d)
    assert d[:1024]==old[:1024] and set(after)==set(before)|set(replacements)
    for name,p in before.items():
        if name not in replacements:
            q=after[name]
            assert old[p:p+39]==d[q:q+39] and extract(old,p)==extract(d,q),name
    for name,(data,typ,aux) in replacements.items():
        q=after[name]
        assert extract(d,q)==data and d[q+16]==typ and u(d,q+31)==aux
    assert extract(d,after['NTPDIAG.SYSTEM'])==extract(old,before['NTPDIAG.SYSTEM'])
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_bytes(d)
    print(f'PASS 8 MiB package: {len(before)} -> {len(after)} entries; existing standalone NTPDIAG unchanged; SHA256 {hashlib.sha256(d).hexdigest()}')
if __name__=='__main__':main()
