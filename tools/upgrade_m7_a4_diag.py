#!/usr/bin/env python3
"""Upgrade the actual 8MiB M6D-A4R2 diagnostic volume, not a new floppy-derived volume.
Usage: python tools/upgrade_m7_a4_diag.py --base M7-EIGHT-A3-DIAG.po --build build-direct --out disks
Original input image remains unmodified. Build and generate fixtures first.
"""
import argparse, hashlib, zipfile
from pathlib import Path
B=512
N=16384

def u(d,p): return int.from_bytes(d[p:p+2],'little')
def w(d,p,v): d[p:p+2]=v.to_bytes(2,'little')
def eof(d,p): return int.from_bytes(d[p+21:p+24],'little')
def catalog(d):
    assert len(d)==B*N
    h=2*B+4
    assert d[h]>>4==15 and d[h+31:h+33]==bytes([39,13]) and u(d,h+37)==N
    m=u(d,h+35); assert 2<=m<=N-4
    e={}; slots=[]; chain=[]; n=2; prev=0
    while n:
        assert 2<=n<N and n not in chain and u(d,n*B)==prev
        chain.append(n)
        for i in range(1 if n==2 else 0,13):
            p=n*B+4+i*39
            if d[p]>>4:
                k=bytes(d[p+1:p+1+(d[p]&15)]).decode('ascii')
                assert k not in e
                e[k]=p
            else:slots.append(p)
        prev=n;n=u(d,n*B+2)
    assert len(e)==u(d,h+33)
    return h,m,chain,e,slots
def free(d,m,n): return bool(d[m*B+n//8] & (128>>(n%8)))
def flag(d,m,n,a):
    p=m*B+n//8; mask=128>>(n%8)
    d[p]=d[p]|mask if a else d[p]&~mask
def pointers(d,n,count):
    assert 2<=n<N and 0<=count<=256
    return [d[n*B+i]|(d[n*B+256+i]<<8) for i in range(count)]
def alloc(d,p):
    st=d[p]>>4;k=u(d,p+17);count=(eof(d,p)+B-1)//B
    if st==1:
        assert count==1; data=[k];ix=[]
    elif st==2:
        data=pointers(d,k,count);ix=[k]
    elif st==3:
        ix=[k];data=[]
        for i,sub in enumerate(pointers(d,k,(count+255)//256)):
            n=min(256,count-i*256)
            if sub:ix.append(sub);data.extend(pointers(d,sub,n))
            else:data.extend([0]*n)
    else: raise ValueError('Unsupported storage type')
    used=ix+[n for n in data if n]
    assert len(used)==len(set(used))==u(d,p+19) and all(2<=n<N for n in used)
    return used,data
def extract(d,p):
    _,data=alloc(d,p)
    return b''.join(bytes(d[n*B:(n+1)*B]) if n else bytes(B) for n in data)[:eof(d,p)]
def audit(d):
    h,m,chain,e,slots=catalog(d)
    used={0,1,*chain,*range(m,m+4)}
    for k,p in e.items():
        a,_=alloc(d,p)
        assert not used.intersection(a),k
        used.update(a)
    assert all(not free(d,m,n) for n in used)
    return h,m,chain,e,slots
def install(d,name,data,typ,aux):
    assert 1<=len(name)<=15 and 0<len(data)<=256*B
    h,m,chain,e,slots=audit(d)
    if name in e:
        p=e[name]
        if extract(d,p)==data and d[p+16]==typ and u(d,p+31)==aux:return
        old,_=alloc(d,p)
        for n in old:flag(d,m,n,True)
        rec=bytearray(d[p:p+39])
    else:
        assert slots;p=slots[0];rec=bytearray(39)
        rec[29]=0x80;rec[30]=0xe3;w(rec,37,2);w(d,h+33,len(e)+1)
    count=(len(data)+B-1)//B;need=count+(count>1)
    chosen=[n for n in range(2,N) if free(d,m,n)][:need]
    assert len(chosen)==need
    for n in chosen:flag(d,m,n,False);d[n*B:(n+1)*B]=bytes(B)
    key=chosen[0];payload=chosen[1:] if count>1 else chosen
    for i,n in enumerate(payload):
        chunk=data[i*B:(i+1)*B];d[n*B:n*B+len(chunk)]=chunk
        if count>1:d[key*B+i]=n&255;d[key*B+256+i]=n>>8
    rec[:16]=bytes(16);rec[0]=(0x20 if count>1 else 0x10)|len(name)
    rec[1:1+len(name)]=name.encode('ascii');rec[16]=typ
    w(rec,17,key);w(rec,19,need);rec[21:24]=len(data).to_bytes(3,'little');w(rec,31,aux)
    d[p:p+39]=rec
    _,_,_,e,_=audit(d);assert extract(d,e[name])==data
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--base',type=Path,required=True)
    p.add_argument('--build',type=Path,required=True)
    p.add_argument('--out',type=Path,default=Path('disks'))
    a=p.parse_args()
    old=a.base.read_bytes();d=bytearray(old);_,_,_,before,_=audit(old)
    assert 'NTPDIAG.SYSTEM' in before
    player=(a.build/'NTP8.SYSTEM').read_bytes()
    names={'STREAM.NTP':'STREAM.NTP','STREAM.SMALL.NTP':'STREAM.S.NTP','STREAM.MIX.NTP':'STREAM.M.NTP','STREAM.EIGHT.RESIDENT.NTP':'STREAM.8.NTP','STREAM.EIGHT.HYBRID.NTP':'STREAM.8.H.NTP','STREAM.EIGHT.CACHE.NTP':'STREAM.8.C.NTP','STREAM.EIGHT.FULL.NTP':'STREAM.8.F.NTP','STREAM.EIGHT.LONG.NTP':'STREAM.8.L.NTP'}
    songs={k:(a.build/k).read_bytes() for k in names}
    assert songs['STREAM.EIGHT.RESIDENT.NTP'][:6]==b'nfc!\x02\x08'
    install(d,'NTPDIAG.SYSTEM',player,0xff,0x2000)
    for k,v in songs.items():install(d,names[k],v,6,0x2000)
    note=('M7 EIGHT CHANNEL A4\rLAUNCH NTPDIAG.SYSTEM. OTHER SYS FILES ARE HISTORICAL.\rM7 A1 MCU UNCHANGED. A3R1 FPGA REQUIRED FOR FULL 8 STREAM TEST.\rFTP GUARD ON; M FOR MCU COPY.\rCOPY ALL NTP TEST FILES TO CARD SD.\rSTREAM.8.F.NTP = ALL EIGHT STREAMED TRACKS.\rSTREAM.8.H.NTP = FOUR STREAMED + FOUR RESIDENT.\rSTREAM.8.C.NTP = 12 PATTERNS + REVISIT.\rSTREAM.8.NTP = EIGHT RESIDENT.\rSTREAM.NTP / STREAM.S.NTP / STREAM.M.NTP = FOUR TRACK REGRESSION.\rTICK PEAK/LATE/SAT/CACHE MISS ARE HEX.\rCACHE REFILL MAY STALL ON PATTERN BOUNDARIES.\rSTREAM.8.L.NTP = 12 PATTERNS WITH ALL 8 TRACKS STREAMED.\rA4 SUPPORTS LONGER 8 TRACK STREAMED SCORES; REFILL SYNCHRONOUS.\r').encode('ascii')
    install(d,'M7.README',note,4,0)
    _,_,_,after,_=audit(d)
    changed={'NTPDIAG.SYSTEM','M7.README',*names.values()}
    assert d[:1024]==old[:1024] and set(before)<=set(after)
    for k,p in before.items():
        if k not in changed:
            q=after[k];assert d[q:q+39]==old[p:p+39] and extract(d,q)==extract(old,p),k
    assert extract(d,after['NTPDIAG.SYSTEM'])==player
    for k,v in songs.items():assert extract(d,after[names[k]])==v
    a.out.mkdir(parents=True,exist_ok=True);img=a.out/'M7-EIGHT-A4-DIAG.po';img.write_bytes(d)
    with zipfile.ZipFile(a.out/'M7-EIGHT-A4-DIAG.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        z.write(img,img.name)
        for k,v in songs.items():z.writestr('SD-TEST-FILES/'+k,v)
        z.writestr('README.txt',note.decode().replace('\r','\n'))
    print('Verified',len(before),'original entries ->',len(after),'entries; SHA256',hashlib.sha256(d).hexdigest())
if __name__=='__main__':main()
