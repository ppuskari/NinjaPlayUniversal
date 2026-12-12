#!/usr/bin/env python3
"""Find real 8-track NTP songs in a local library; no network or file writes.
Uses the existing structural inspector; candidates are not playback-certified.
"""
import argparse
from pathlib import Path
from ntp_inspect import parse

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path)
    ap.add_argument("--a3",action="store_true",help="limit streamed scores to 8 patterns")
    ap.add_argument("--a5",action="store_true",help="report E3/E4/E7 as unsupported for the frozen A5 baseline")
    args=ap.parse_args()
    if not args.root.is_dir():ap.error("root must be a local directory")
    found=[]
    bad=0
    for p in args.root.rglob("*"):
        if not p.is_file() or not (p.name.lower().endswith(".ntp") or p.name.upper().endswith("#D50008")):continue
        try:
            with p.open("rb") as f:
                head=f.read(9)
                if len(head)!=9 or head[:4]!=b"nfc!" or head[5]!=8:continue
                if head[6]>31:continue
                f.seek(0);data=f.read()
            info=parse(data)
            if info["trailing_bytes"]:continue
            ins=info["instruments"]
            streams=sum(i["streamed"] for i in ins)
            if args.a3 and streams and info["patterns"]>8:continue
            if any(i["type"]>9 for i in ins):continue
            # Report unsupported extended effects instead of claiming compatibility.
            cells=data[info["pattern_offset"]:info["sample_offset"]]
            ext=sorted({cells[i+3]>>4 for i in range(0,len(cells),4)
                        if cells[i+2]==14 and cells[i+3]>>4 in ((3,4,7,15) if args.a3 or args.a5 else (15,))})
            effects=sorted({cells[i+2] for i in range(0,len(cells),4) if cells[i+2]>15})
            used=set()
            for j in range(0,len(cells),4):
                n=cells[j+1]
                if 1<=n<=len(ins) and ins[n-1]["streamed"]:used.add(j//4%8+1)
            found.append((bool(ext or effects),info["patterns"]>8,len(data),str(p),
                          info["patterns"],len(ins),streams,",".join(map(str,sorted(used))),
                          ",".join("E%X"%e for e in ext)+(" unknown fx" if effects else "")))
        except (OSError,ValueError,IndexError):bad+=1
    print("PATTERNS  INST  STREAM-INST  BYTES     STREAM-TRACKS  NOTES  FILE")
    for _,_,size,path,patterns,inst,streams,tracks,notes in sorted(found):
        print(f"{patterns:8}  {inst:4}  {streams:11}  {size:8}  {tracks or '-':13}  {notes or '-'}  {path}")
    print(f"{len(found)} structural candidates; {bad} unreadable/malformed 8-track files. Full player preflight still required.")
if __name__=="__main__":main()
