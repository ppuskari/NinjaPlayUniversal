#!/usr/bin/env python3
"""Original synthetic v2 stream-only four-track fixture; no third-party songs."""
from pathlib import Path
import math,sys
def fixture(long=True,mixed=False):
    lengths=[65792 if long else 512, 1024]
    start=bytes([2,4,3 if mixed else 2,1,1,0]) # version, tracks, instruments, patterns, orders, title len
    tracks=b''.join(bytes((i&1,0x20+i*2,0x80+i*2)) for i in range(4))
    def u24(v):return v.to_bytes(3,'little')
    def inst(kind,n,pos,loop):
        return bytes((kind,))+u24(n)+u24(pos)+u24(loop)+bytes((48,0,0,9,0))
    instruments=inst(8,lengths[0],0,0)+inst(9,lengths[1],23,257)
    if mixed:instruments+=bytes((5,))+u24(256)+u24(0)+u24(0)+bytes((48,0,4,0,0))
    patt=bytearray(1024)
    def cell(row,track,n=0,i=0,e=0,x=0):
        off=(row*4+track)*4;patt[off:off+4]=bytes((n,i,e,x))
    cell(0,0,37,1);cell(0,1,37,2)
    cell(2,1,41,2);cell(4,0,0,0,12,0)
    cell(5,1,0,0,12,0);cell(6,0,0,0,15,0)
    if mixed:cell(1,0,37,3);cell(3,0,37,1)
    if mixed:lengths.append(256)
    waves=b''.join(bytes(round(128+96*math.sin(2*math.pi*j/64)) for j in range(n)) for n in lengths)
    return b'nfc!'+start+tracks+instruments+b'\0'+patt+waves
def eight_fixture(version=2, patterns=2):
    tracks=8
    header=b'nfc!'+bytes((version,tracks,1,patterns,2 if patterns>1 else 1))
    if version==2:header+=b'\0'
    for t in range(tracks):
        header+=bytes((t&1,0x20+2*t,0x80+2*t)) if version==2 else bytes((t&1,)) if version==0 else bytes((t&1,0x20+2*t))
    if version==0:
        header+=bytes((5,0,1,48,0,4,0))
    else:
        header+=bytes((5,0,1,0,0,0,0,0,0,0,48,0,4,0))
        if version==2:header+=b'\0'
    header+=bytes((0,1)) if patterns>1 else b'\0'
    patt=bytearray(patterns*2048)
    def cell(p,r,t,n=0,i=0,e=0,x=0):
        at=p*2048+r*32+t*4
        patt[at:at+4]=bytes((n,i,e,x))
    for t in range(8):cell(0,0,t,25+t,1)
    cell(0,1,7,0,0,1,1)
    if patterns>1:
        cell(0,2,7,0,0,13,0)
        for t in range(8):cell(1,0,t,37+t,1)
        cell(1,2,7,0,0,15,0)
    else:cell(0,2,7,0,0,15,0)
    return header+patt+bytes([128,160,192,160,128,96,64,96])*32



def eight_a2_fixture(patterns=2, streamed=True, bad_high=False, all_stream=False):
    """Eight tracks: 4 streamed + 4 resident, or cache-bound resident score.
    Original musical arpeggio/chord data. Orders traverse patterns and revisit
    pattern zero after cache eviction. No external music assets.
    """
    assert 1<=patterns<=254
    orders=list(range(patterns))+([0] if patterns>8 else [])
    lengths=[8192,1024,256] if streamed else [256]
    header=b'nfc!'+bytes((2,8,len(lengths),patterns,len(orders),0))
    header+=b''.join(bytes((t&1,0x20+2*t,0x80+2*t)) for t in range(8))
    def inst(kind,n,pos,loop,page,rts):
        return bytes((kind,))+n.to_bytes(3,'little')+pos.to_bytes(3,'little')+loop.to_bytes(3,'little')+bytes((32,0,page,rts,0))
    if streamed:
        header+=inst(8,lengths[0],0,0,0,9)+inst(9,lengths[1],23,257,0,9)
    header+=inst(5,256,0,0,4,0)
    header+=bytes(orders)
    patt=bytearray(patterns*2048)
    def cell(p,r,t,n=0,i=0,e=0,x=0):
        off=p*2048+r*32+t*4;patt[off:off+4]=bytes((n,i,e,x))
    notes=(25,32,37,41,44,49,53,56)
    for pattern in range(patterns):
        for t in range(8):
            instrument=(1+t%2) if streamed and (t<4 or all_stream) else len(lengths)
            if bad_high and t==7:instrument=1
            cell(pattern,0,t,notes[t]+(pattern%3)*2,instrument)
        if patterns<=8:
            # Bring individual notes in first, then all together.
            for t in range(8):
                instrument=(1+t%2) if streamed and (t<4 or all_stream) else len(lengths)
                cell(pattern,2+t*2,t,notes[t],instrument)
            cell(pattern,19,7,0,0,15,0 if pattern==patterns-1 else 6)
            if pattern<patterns-1:cell(pattern,20,7,0,0,13,0)
        else:
            # Short patterns, deliberately force cache misses.
            cell(pattern,2,7,0,0,13,0)
    waves=b''.join(bytes(round(128+80*math.sin(2*math.pi*j/(64 if k<len(lengths)-1 else 256))) for j in range(n)) for k,n in enumerate(lengths))
    return header+patt+waves

def eight_prefetch_fixture():
    """12 patterns in collision-heavy order; unique per-pattern sample
    offsets on track zero expose stale/corrupt cache tags. Each pattern has
    48 ticks (8 rows), enough for 32 incremental slices at 125 BPM."""
    data=bytearray(eight_a2_fixture(12,True,all_stream=True))
    order_base=10+24+45
    orders=(0,8,1,9,2,10,3,11,4,5,6,7,0)
    data[order_base:order_base+len(orders)]=bytes(orders)
    base=order_base+len(orders)
    for p in range(12):
        off=base+p*2048
        data[off+2:off+4]=bytes((9,p+1))
        data[off+2*32+7*4:off+2*32+7*4+4]=bytes(4)
        data[off+7*32+7*4:off+7*32+7*4+4]=bytes((0,0,13,0))
    return bytes(data)

def eight_effect_fixture(streamed=False):
    """A6 original test: square/ramp/continuous vibrato, square/ramp
    tremolo, glissando vs linear portamento, and reference sine."""
    data=bytearray(eight_a2_fixture(1,streamed,all_stream=streamed))
    base=10+24+15*data[6]+1
    data[base:base+2048]=bytes(2048)
    def cell(row,track,n=0,i=0,e=0,x=0):
        at=base+row*32+track*4
        data[at:at+4]=bytes((n,i,e,x))
    for t in range(8):
        cell(0,t,25,2 if streamed else 1)
    for t,param in enumerate((0x42,0x41,0x46,0x72,0x71,0x31,0x30,0x40)):
        cell(1,t,e=14,x=param)
    for t in (0,1,2,3,4,7):
        effect=7 if t in (3,4) else 4
        cell(2,t,e=effect,x=0x8f)
        cell(3,t,e=effect)
    for t in (5,6):
        cell(2,t,37,e=3,x=4)
        cell(3,t,e=5,x=1)
        cell(4,t,e=14,x=0x30)
        cell(5,t,e=3)
    cell(6,7,e=15,x=0)
    return bytes(data)

def four_prefetch_fixture(streamed=True):
    """20 distinct 1KiB patterns, collision-heavy orders including slot 15.
    Unique 9xx offsets or resident pitches prove cache identity."""
    patterns=20
    orders=(0,16,1,17,15,19,2,18,3,4,5,6,7,8,9,10,11,12,13,14,0,15)
    header=b'nfc!'+bytes((2,4,2 if streamed else 1,patterns,len(orders),0))
    header+=b''.join(bytes((t&1,0x20+2*t,0x80+2*t)) for t in range(4))
    def inst(kind,n,pos,loop,page,rts):
        return bytes((kind,))+n.to_bytes(3,'little')+pos.to_bytes(3,'little')+loop.to_bytes(3,'little')+bytes((32,0,page,rts,0))
    if streamed:header+=inst(8,8192,0,0,0,9)
    header+=inst(5,256,0,0,4,0)
    header+=bytes(orders)
    patt=bytearray(patterns*1024)
    for p in range(patterns):
        for t in range(4):
            at=p*1024+t*4
            patt[at:at+4]=bytes((25+p,1 if t==0 or not streamed else 2,9 if streamed and t==0 else 0,p+1 if streamed and t==0 else 0))
        # Four rows at speed 6: 24 ticks for 16 incremental slices.
        patt[p*1024+3*16+12:p*1024+3*16+16]=bytes((0,0,13,0))
    wave=bytes([128,160,192,160,128,96,64,96])
    return header+patt+wave*(1024 if streamed else 0)+wave*32

if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
    (out/'STREAM.NTP').write_bytes(fixture())
    (out/'STREAM.SMALL.NTP').write_bytes(fixture(False))
    (out/'STREAM.MIX.NTP').write_bytes(fixture(False,True))
    (out/'STREAM.EIGHT.RESIDENT.NTP').write_bytes(eight_fixture())
    (out/'STREAM.EIGHT.HYBRID.NTP').write_bytes(eight_a2_fixture())
    (out/'STREAM.EIGHT.CACHE.NTP').write_bytes(eight_a2_fixture(12,False))
    (out/'STREAM.EIGHT.FULL.NTP').write_bytes(eight_a2_fixture(all_stream=True))
    (out/'STREAM.EIGHT.LONG.NTP').write_bytes(eight_a2_fixture(12,True,all_stream=True))
    (out/'STREAM.EIGHT.PREFETCH.NTP').write_bytes(eight_prefetch_fixture())
    (out/'STREAM.EIGHT.EFFECTS.NTP').write_bytes(eight_effect_fixture(True))
    (out/'STREAM.FOUR.PREFETCH.NTP').write_bytes(four_prefetch_fixture())
    (out/'STREAM.FOUR.CACHE.NTP').write_bytes(four_prefetch_fixture(False))
