"""NMOS 6502 execution test using py65, actual SYS binary + slot mirror model."""
import pathlib
import sys
from py65.devices.mpu6502 import MPU

class Memory:
    def __init__(self, program, signature=True, mode=0xa2, keys=(0xb4,0xd9), e1=True, direct=False, bad_readback=False, assist=False, assist_fail=False):
        self.ram=bytearray(65536)
        self.ram[0x2000:0x2000+len(program)]=program
        self.ram[0xfded]=0x60 # COUT RTS, no ROM image needed
        self.keys=list(keys)
        self.sig=signature
        self.mode=mode
        self.e1=e1
        self.direct=direct;self.bad_readback=bad_readback
        self.assist=assist;self.assist_fail=assist_fail;self.assist_enabled=False;self.assist_commands=[]
        self.direct_valid=False;self.direct_result=0;self.direct_reads=0;self.direct_pending=0
        self.reg=bytearray(256)
        self.wave=bytearray(65536)
        self.ctrl=0;self.ptr=0
        self.writes=[];self.events=[]
    def __getitem__(self,addr):
        if addr==0xc000:return self.keys[0] if self.keys else 0
        if addr==0xc010:
            if self.keys:self.keys.pop(0)
            return 0
        if addr in (0xc0c4,0xc0c5,0xc0c6,0xc0c7,0xc0c8):
            return (68,79,67,17,self.mode)[addr-0xc0c4] if self.sig else 0
        if self.direct:
            if addr==0xc0cd:return 0xd1
            if addr==0xc0c9:return 0x10|(4 if self.assist else 0)|(8 if self.assist_enabled else 0)
            if addr==0xc0ca:
                if self.direct_pending:
                    self.direct_pending-=1
                    return 0x80
                return 0x10 if self.direct_valid else 0
            if addr==0xc0cb:return self.direct_result
        if addr==0xc0c1:
            v = self.wave[self.ptr] if self.ctrl&64 else (0 if self.ptr==0xe1 and not self.e1 else self.reg[self.ptr&255])
            if self.ctrl&32:self.ptr=(self.ptr+1)&65535
            return v
        return self.ram[addr]
    def __setitem__(self,addr,x):
        if self.direct and addr==0xc0ca:
            if x==4 and self.assist:
                self.assist_commands.append(x)
                self.assist_enabled=not self.assist_fail
            elif x==8 and self.assist:
                self.assist_commands.append(x);self.assist_enabled=False
            elif x==2:self.direct_valid=False;self.direct_reads=0
            elif x==1:
                self.direct_result=self.wave[self.ptr]^(1 if self.bad_readback else 0)
                self.direct_valid=True;self.direct_reads+=1;self.direct_pending=2
            return
        if 0xc0c0<=addr<=0xc0c3:
            self.writes.append((addr,x))
            if addr==0xc0c0:self.ctrl=x
            elif addr==0xc0c2:self.ptr=(self.ptr&0xff00)|x
            elif addr==0xc0c3:self.ptr=(self.ptr&255)|(x<<8)
            else:
                if self.ctrl&64:
                    self.wave[self.ptr]=x
                    if self.direct:self.direct_pending=2
                else:
                    self.reg[self.ptr&255]=x
                    self.events.append((self.ptr&255,x))
                if self.ctrl&32:self.ptr=(self.ptr+1)&65535
            return
        if 0xc090<=addr<=0xc0ff:raise AssertionError("unexpected slot write")
        self.ram[addr]=x

def run(program,**kw):
    m=Memory(program,**kw)
    cpu=MPU(memory=m,pc=0x2000)
    for n in range(4000000):
        if cpu.pc==0xbf00:
            assert m.ram[cpu.pc] == 0 # trap MLI entry
            return m,cpu.processorCycles
        cpu.step()
    raise AssertionError("did not QUIT")
def main():
    prog=pathlib.Path(sys.argv[1]).read_bytes()
    song=pathlib.Path(sys.argv[2]).read_bytes()
    m,cycles=run(prog)
    assert m.wave[256:512]==song[1045:]
    assert m.reg[0xe1]==0x3e and all(m.reg[0xa0:0xc0])
    starts=[(r,x) for r,x in m.events if 0xa0<=r<0xc0 and not x&1]
    assert starts==[(0xa0,16),(0xa2,0),(0xa4,0),(0xa6,16)],starts
    for osc,f in zip((0,2,4,6),(161,204,242,322)):
        assert (osc,f&255) in m.events and (osc+32,f>>8) in m.events
        assert (osc+64,135) in m.events and (osc+64,0) in m.events
    assert 2100000<cycles<2400000,cycles
    assert run(prog,mode=0xa3)[0].events==m.events
    for kw in ({"signature":False},{"mode":0xa0},{"mode":0xa1},{"keys":(0xb4,0xce)}):
        assert not run(prog,**kw)[0].writes
    fail,_=run(prog,e1=False)
    assert not any(fail.wave) and all(fail.reg[0xa0:0xc0])
    esc,_=run(prog,keys=(0xb4,0xd9,0x9b))
    assert not any(0xa0<=r<0xc0 and not x&1 for r,x in esc.events)
    print("NMOS SYS: four correct notes, waveform upload, both modes, safe reject/abort; cycles",cycles)
if __name__=="__main__":main()
