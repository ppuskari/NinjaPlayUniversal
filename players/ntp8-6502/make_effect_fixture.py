#!/usr/bin/env python3
from pathlib import Path
import sys,math
from prepare import fixture
b=bytearray(fixture())
b[17]=5
b[21:1045]=bytes(1024)
def cell(row,tr,n=0,i=0,e=0,x=0):
    a=21+16*row+4*tr;b[a:a+4]=bytes((n,i,e,x))
# 4 sections each ~1.2s. No other active tracks while changing effects.
for row in range(8):
    cell(row,0,25 if row==0 else 0,1 if row==0 else 0,0,0x37)
cell(8,0,0,0,12,0)
for row in range(10,18):
    cell(row,1,25 if row==10 else 0,1 if row==10 else 0,1,4)
cell(18,1,0,0,12,0)
for row in range(20,28):
    cell(row,2,37 if row==20 else 0,1 if row==20 else 0,2,4)
cell(28,2,0,0,12,0)
for row in range(30,38):
    cell(row,3,25 if row==30 else 0,1 if row==30 else 0,10,0x03 if row<34 else 0x30)
cell(38,3,0,0,12,0)
cell(40,0,0,0,15,0)
Path(sys.argv[1]).write_bytes(b)
