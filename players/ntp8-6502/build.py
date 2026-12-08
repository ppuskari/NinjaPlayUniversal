#!/usr/bin/env python3
"""Build a ProDOS SYS executable (type FF, aux 0000; load at $2000)."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--out",type=Path,default=Path("build-6502"))
p.add_argument("--song",type=Path)
a=p.parse_args()
src=Path(__file__).resolve().parent
out=a.out.resolve()
out.mkdir(parents=True,exist_ok=True)
cmd=[sys.executable,str(src/"prepare.py"),str(out)]
if a.song: cmd+=["--song",str(a.song.resolve())]
subprocess.run(cmd,check=True)
for name in ("player.s","system.cfg"):
    shutil.copyfile(src/name,out/name)
subprocess.run(["ca65","--cpu","6502","-o","player.o","player.s"],cwd=out,check=True)
subprocess.run(["ld65","-C","system.cfg","-m","player.map","-o","NTP8.SYSTEM","player.o"],cwd=out,check=True)
print("ProDOS SYS $FF:",out/"NTP8.SYSTEM")
