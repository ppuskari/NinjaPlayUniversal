from pathlib import Path
import sys
from py65.devices.mpu6502 import MPU

class Mem:
    def __init__(self, program, banks, consent=True, gs=False):
        self.ram=bytearray(65536)
        self.ram[0x2000:0x2000+len(program)]=program
        for a in (0xfded,0xfdda,0xfe1f,0xc311):self.ram[a]=0x60
        self.ram[0xbf98]=0xb3
        self.ram[0xfbb3]=6;self.ram[0xfbc0]=0xe0
        self.aux=[bytearray((i^0x5a,((i*3)^0x13)&255)) for i in range(banks)]
        self.original=[bytes(a) for a in self.aux]
        self.bank=0;self.writes=0;self.keys=[0xd9 if consent else 0xce,0xc1]
        self.gs=gs;self.output="";self.c3=0x80
        self.ram[0x3c:0x44]=bytes(range(8))
    def __getitem__(self,a):
        if a==0xc000:return self.keys[0] if self.keys else 0
        if a==0xc010:
            if self.keys:self.keys.pop(0)
            return 0
        if a==0xc017:return self.c3
        return self.ram[a]
    def __setitem__(self,a,v):
        v&=255
        if a==0xc073:self.bank=v;return
        if a==0xc00a:self.c3=0;return
        if a==0xc00b:self.c3=0x80;return
        self.ram[a]=v

def run(program,banks,consent=True,gs=False):
    m=Mem(program,banks,consent,gs)
    c=MPU(memory=m,pc=0x2000)
    for _ in range(2000000):
        if c.pc==0xc311:
            assert c.p&4 and m.c3==0
            r=m.ram;src=r[0x3c]|r[0x3d]<<8;end=r[0x3e]|r[0x3f]<<8;dst=r[0x42]|r[0x43]<<8
            assert end-src==1
            a=m.aux[m.bank%banks]
            if c.p&1:
                assert dst==0x6000
                a[:]=r[src:src+2];m.writes+=1
            else:
                assert src==0x6000
                r[dst:dst+2]=a
            r[0x3c:0x44]=bytes([0xf0]*8)
        elif c.pc==0xfe1f and gs:c.p&=~1
        elif c.pc==0xfded:m.output+=chr(c.a&127)
        elif c.pc==0xfdda:m.output+=f"{c.a:02X}"
        elif c.pc==0xbf00:
            assert m.bank==0 and m.c3==0x80
            assert [bytes(a) for a in m.aux]==m.original
            assert m.ram[0x3c:0x44]==bytes(range(8))
            if consent and not gs:
                assert f"UNIQUE NONZERO BANKS (HEX): ${banks-1:02X}" in m.output,m.output
                assert "RESTORE VERIFIED." in m.output
            else:assert m.writes==0
            return
        c.step()
    raise AssertionError(("timeout",hex(c.pc),m.output))

p=Path(sys.argv[1]).read_bytes()
for banks in (1,4,16,256):run(p,banks)
run(p,16,False)
run(p,16,True,True)
print("PASS actual 6502 AUX1: 64K/256K/1M/16M alias models, restoration, consent and IIgs rejection")
