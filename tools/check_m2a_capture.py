#!/usr/bin/env python3
"""Compare two independently captured M2A synthetic reference runs."""
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path
import wave

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def inspect(directory):
    trace=directory/"trace.csv"
    wav=directory/"arnesune.wav"
    counts=collections.Counter()
    active=set()
    previous=-1
    reversals=0
    total=0
    ram=0
    with trace.open(newline="") as f:
        for seq,t,op,addr,val,latch,ctl in csv.reader(f):
            seq,t,addr,val,latch,ctl=map(int,(seq,t,addr,val,latch,ctl))
            total+=1
            if seq!=total or t<0 or op not in ("W","R","CTL","IRQ+","IRQ-"):
                raise ValueError("Invalid event sequence")
            reversals+=t<previous
            previous=t
            counts[op]+=1
            ram+=op=="W" and bool(ctl&64)
            if op=="IRQ+":
                if addr in active: raise ValueError("Duplicate IRQ")
                active.add(addr)
            elif op=="IRQ-":
                if addr not in active: raise ValueError("Unpaired IRQ removal")
                active.remove(addr)
    if not total or active: raise ValueError("Empty trace or pending interrupts")
    with wave.open(str(wav),"rb") as w:
        if (w.getnchannels(),w.getsampwidth(),w.getframerate())!=(2,2,48000):
            raise ValueError("Unexpected WAV format")
        frames=w.getnframes()
        if len(w.readframes(frames))!=frames*4:
            raise ValueError("Truncated WAV")
    return dict(events=total,counts=dict(counts),ram_writes=ram,
                timestamp_reversals=reversals,frames=frames,
                trace_sha256=digest(trace),wav_sha256=digest(wav))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("first",type=Path)
    p.add_argument("second",type=Path)
    a=p.parse_args()
    first,second=inspect(a.first),inspect(a.second)
    print(json.dumps({"first":first,"second":second},indent=2))
    if first!=second or first["timestamp_reversals"] or first["events"]!=69981:
        p.exit(1,"M2A fixture mismatch\n")

if __name__=="__main__":
    main()
