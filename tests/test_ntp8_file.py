"""Actual assembled 6502 code, modeled ProDOS files and VIA IRQs."""
import pathlib,sys
from py65.devices.mpu6502 import MPU
from test_ntp8_via import Memory as ViaMemory
class Memory(ViaMemory):
    def __init__(self,program,song,fail=None,**kw):
        super().__init__(program,keys=kw.pop("keys",(0xb4,0x8d,0xd9)),**kw)
        self.song=song;self.fail=fail;self.opened=False;self.quit=False
        self.ram[0xfdda]=0x60
        self.read_path=None
    def __getitem__(self,a):
        if a==0xc000 and not self.keys and self.handler is None and self.mli and self.mli[-1] in (0xcc,0x41,0xc8):
            # Supply acknowledgement only after an error/normal return prompt.
            # Actual key request detection uses PC at the standalone key routine.
            if self.cpu and self.cpu.pc==self.key_pc+0: return 0xc1
        return super().__getitem__(a)
    def dispatch_mli(self):
        c=self.cpu;sp=c.sp
        ret=self.ram[0x100+((sp+1)&255)]|(self.ram[0x100+((sp+2)&255)]<<8)
        op=self.ram[ret+1];p=self.ram[ret+2]|(self.ram[ret+3]<<8)
        if op not in (0xc8,0xd1,0xca,0xcc):
            if op==0x65:self.quit=True
            return super().dispatch_mli()
        self.mli.append(op);c.p&=~1
        def word(a):return self.ram[a]|self.ram[a+1]<<8
        if op==0xc8:
            assert self.ram[p]==3 and word(p+3)==0xb000 and not self.opened
            path=word(p+1);self.read_path=bytes(self.ram[path+1:path+1+self.ram[path]])
            assert self.ram[0xbf60:0xbf6e]==b'\xff'*14
            if self.fail=="open":c.p|=1;c.a=0x46
            else:self.opened=True;self.ram[p+5]=2
        else:
            assert self.opened and self.ram[p+1]==2
            if op==0xd1:
                assert self.ram[p]==2
                self.ram[p+2:p+5]=len(self.song).to_bytes(3,"little")
            elif op==0xca:
                assert self.ram[p]==4 and word(p+2)==0x4000 and word(p+4)==len(self.song)
                assert len(self.song)<=0x7000
                n=len(self.song)-(self.fail=="short")
                self.ram[0x4000:0x4000+n]=self.song[:n]
                self.ram[p+6:p+8]=n.to_bytes(2,"little")
            else:
                assert self.ram[p]==1
                self.opened=False
        c.sp=(sp+2)&255;c.pc=(ret+4)&65535;return True
def run(program,song,**kw):
    m=Memory(program,song,**kw);c=MPU(memory=m,pc=0x2000);m.cpu=c
    # locate key routine: LDA C000 / BPL -5 / BIT C010 / AND #7F / RTS
    needle=bytes.fromhex("ad00c010fb2c10c0297f60")
    assert program.count(needle)==1
    m.key_pc=0x2000+program.index(needle)+3 # during LDA memory read PC points after operand? use explicit injection before step instead
    key_entry=0x2000+program.index(needle)
    for _ in range(6000000):
        if c.pc==0xbf00:
            if not m.dispatch_mli():
                assert not m.opened and not any(m.ram[0xbf60:0xbf6e])
                return m
        else:
            if c.pc==key_entry and not m.keys:m.keys.append(0xc1)
            c.step()
        m.advance()
    raise AssertionError("did not QUIT")
def main():
    program=pathlib.Path(sys.argv[1]).read_bytes()
    a=pathlib.Path(sys.argv[2]).read_bytes()
    b=pathlib.Path(sys.argv[3]).read_bytes()
    for song in (a,b):
        m=run(program,song)
        assert m.mli==[0xc8,0xd1,0xca,0xcc,0x40,0x41,0x65],m.mli
        assert m.read_path==b"/PRODOS.2.4.3/TONES.NTP",m.read_path
        page=song[18]*256
        assert m.wave[page:page+256]==song[-256:]
        starts=[(r,x) for r,x in m.events if 0xa0<=r<0xc0 and not x&1]
        assert starts==([(0xa0,16),(0xa2,0),(0xa4,0),(0xa6,16)] if song==a else [(0xa0,16),(0xa6,16)]),starts
        assert m.acks==(109 if song==a else 81),m.acks
    typed=run(program,b,keys=tuple([0xb4]+[ord(c)|128 for c in "ALT.NTP"]+[0x8d,0xd9]))
    assert typed.read_path==b"ALT.NTP"
    for bad,kw in [(a[:-1],{}),(a+b"\0",{}),(b"\0"+a[1:],{}),(a[:20]+b"\x01"+a[21:],{}),(a[:21]+b"\xff"+a[22:],{}),(a,{"fail":"short"}),(a,{"fail":"open"}),(b"x"*0x7001,{})]:
        m=run(program,bad,keys=(0xb4,0x8d),**kw)
        assert not m.writes and not m.vwrites and 0x40 not in m.mli,m.mli
    print("M5C: disk OPEN/EOF/READ/CLOSE, default and typed pathname, order list, waveform, malformed/short/missing/oversized rejection PASS")
if __name__=="__main__":main()
