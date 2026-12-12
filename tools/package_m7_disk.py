#!/usr/bin/env python3
"""Install NTPDIAG.SYSTEM into a ProDOS-order 140K or 8MiB disk.
Preserve existing files, directory order and boot blocks. Grow bitmap when
starting from a floppy. No dependency on external disk image tools.
"""
import argparse, hashlib, zipfile
from pathlib import Path

B=512
N=16384
NAME="NTPDIAG.SYSTEM"

def word(d,p): return int.from_bytes(d[p:p+2],"little")
def put(d,p,v): d[p:p+2]=v.to_bytes(2,"little")
def name(d,p): return bytes(d[p+1:p+1+(d[p]&15)]).decode("ascii")
def root(d):
    h=2*B+4
    assert d[h]>>4==15 and d[h+31:h+33]==bytes((39,13))
    assert word(d,h+37)==len(d)//B
    chain=[]; entries={}
    n=2; prev=0
    while n:
        assert 2<=n<len(d)//B and n not in chain
        assert word(d,n*B)==prev
        chain.append(n)
        for i in range(1 if n==2 else 0,13):
            p=n*B+4+i*39
            if d[p]>>4:
                k=name(d,p)
                assert k not in entries
                entries[k]=p
        prev=n;n=word(d,n*B+2)
    assert len(entries)==word(d,h+33)
    return h,chain,entries

def free(d,m,n): return bool(d[m*B+n//8] & (128>>(n%8)))
def flag(d,m,n,avail):
    p=m*B+n//8; bit=128>>(n%8)
    d[p]=(d[p]|bit) if avail else (d[p]&~bit)
def blocks(d,p):
    st=d[p]>>4;k=word(d,p+17)
    eof=int.from_bytes(d[p+21:p+24],"little")
    if st==1: return [k],[k]
    assert st==2 and 0<eof<=256*B
    data=[d[k*B+i]|(d[k*B+256+i]<<8) for i in range((eof+B-1)//B)]
    assert len(set(x for x in data if x))==sum(bool(x) for x in data)
    return [k]+[x for x in data if x],data
def extract(d,p):
    _,data=blocks(d,p)
    return b"".join(bytes(d[n*B:(n+1)*B]) if n else bytes(B) for n in data)[:int.from_bytes(d[p+21:p+24],"little")]

def build(base,program):
    assert len(base) in (280*B,N*B)
    assert 0<len(program)<=256*B
    d=bytearray(base);h,chain,old=root(d)
    assert "PRODOS" in old and "BITSY.BOOT" in old
    m=word(d,h+35);oldn=len(d)//B
    assert 2<=m<oldn
    original_entries={k:bytes(d[p:p+39]) for k,p in old.items() if k!=NAME}
    if oldn!=N:
        oldflags=[free(d,m,n) for n in range(oldn)]
        d.extend(bytes(N*B-len(d)))
        # Put expanded four-block bitmap outside the original floppy.
        newm=oldn
        d[newm*B:(newm+4)*B]=bytes([255])*(4*B)
        for n,a in enumerate(oldflags):flag(d,newm,n,a)
        for n in range(newm,newm+4):flag(d,newm,n,False)
        # Old bitmap stays allocated to preserve all original block ownership.
        m=newm;put(d,h+35,m);put(d,h+37,N)
    if NAME in old:
        p=old[NAME]
        assert d[p+16]==255
        allocated,_=blocks(d,p)
        assert len(allocated)==word(d,p+19)
        for n in allocated:
            assert 2<=n<N and not free(d,m,n) and n not in chain and not m<=n<m+4
            flag(d,m,n,True)
    else:
        p=next((n*B+4+i*39 for n in chain for i in range(1 if n==2 else 0,13) if d[n*B+4+i*39]>>4==0),None)
        assert p is not None,"Root directory full"
        put(d,h+33,len(old)+1)
    count=(len(program)+B-1)//B
    needed=count+(count>1)
    alloc=[n for n in range(2,N) if free(d,m,n)][:needed]
    assert len(alloc)==needed
    for n in alloc:
        flag(d,m,n,False);d[n*B:(n+1)*B]=bytes(B)
    key=alloc[0];data=alloc[1:] if count>1 else alloc
    for i,n in enumerate(data):
        chunk=program[i*B:(i+1)*B]
        d[n*B:n*B+len(chunk)]=chunk
        if count>1:
            d[key*B+i]=n&255;d[key*B+256+i]=n>>8
    d[p:p+39]=bytes(39)
    d[p]=(0x20 if count>1 else 0x10)|len(NAME)
    d[p+1:p+1+len(NAME)]=NAME.encode()
    d[p+16]=255;put(d,p+17,key);put(d,p+19,needed)
    d[p+21:p+24]=len(program).to_bytes(3,"little")
    d[p+29]=0x80;d[p+30]=0xe3;put(d,p+31,0x2000);put(d,p+37,2)
    _,_,new=root(d)
    assert d[:2*B]==base[:2*B]
    assert set(new)==set(original_entries)|{NAME}
    for k,v in original_entries.items(): assert d[new[k]:new[k]+39]==v
    assert extract(d,new[NAME])==program
    assert d[new[NAME]+16]==255 and word(d,new[NAME]+31)==0x2000
    assert all(not free(d,m,n) for n in alloc)
    assert all(not free(d,m,n) for n in [0,1,*chain,*range(m,m+4)])
    print("PASS: 16384 blocks; preserved",len(original_entries),"root entries; SYS $FF AUX $2000;",len(program),"bytes verified")
    print("Catalog:",", ".join(new))
    return d

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--system",type=Path,required=True)
    p.add_argument("--fixture",type=Path,required=True)
    p.add_argument("--out",type=Path,default=Path("disks"))
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    img=a.out/"M7-EIGHT-A1.PO"
    img.write_bytes(build(a.base.read_bytes(),a.system.read_bytes()))
    fixture=a.fixture.read_bytes()
    assert fixture[:6]==b"nfc!"+bytes((2,8))
    assert fixture[7]==2
    readme=("M7 Eight-channel A1\\nBoot M7-EIGHT-A1.PO, launch NTPDIAG.SYSTEM.\\nCopy STREAM.EIGHT.RESIDENT.NTP to SD card, not ProDOS.\\nRequires matching M7 A1 MCU; existing FPGA unchanged.\\nSelect M for MCU copy. Resident eight-channel files only, up to eight patterns.\\n").replace("\\n","\n")
    with zipfile.ZipFile(a.out/"M7-EIGHT-A1.zip","w",zipfile.ZIP_DEFLATED) as z:
        z.write(img,img.name);z.write(a.fixture,a.fixture.name)
        z.writestr("README.txt",readme)
    print("SHA256",hashlib.sha256(img.read_bytes()).hexdigest(),img)
if __name__=="__main__":main()
