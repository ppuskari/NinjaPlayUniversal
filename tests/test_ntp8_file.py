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
        self.stale = False
    def dispatch_mli(self):
        c=self.cpu;sp=c.sp
        ret=self.ram[0x100+((sp+1)&255)]|(self.ram[0x100+((sp+2)&255)]<<8)
        op=self.ram[ret+1];p=self.ram[ret+2]|(self.ram[ret+3]<<8)
        if op not in (0xc8,0xd1,0xca,0xcc):
            if op==0x40:assert self.ram[0xbf62:0xbf6e]==b'\xff'*12 and not self.opened
            if op==0x65:self.quit=True
            return super().dispatch_mli()
        self.mli.append(op);c.p&=~1
        def word(a):return self.ram[a]|self.ram[a+1]<<8
        if op==0xc8:
            assert self.ram[p]==3 and word(p+3)==0xb000 and not self.opened
            path=word(p+1);self.read_path=bytes(self.ram[path+1:path+1+self.ram[path]])
            assert not any(self.ram[0xbf62:0xbf6e])
            assert not self.ram[0xbf6e]&0xf0
            if self.fail=="open":c.p|=1;c.a=0x46
            else:
                self.opened=True;self.ram[p+5]=2
                self.ram[0xbf6e]|=0xf0
        else:
            assert self.opened and self.ram[p+1]==2
            if op==0xd1:
                assert self.ram[p]==2
                self.ram[p+2:p+5]=len(self.song).to_bytes(3,"little")
            elif op==0xca:
                assert self.ram[p]==4 and word(p+2)==0x5000 and word(p+4)==len(self.song)
                assert len(self.song)<=0x6000
                n=len(self.song)-(self.fail=="short")
                # Real MLI rejects protected destination pages ($56).
                if any(self.ram[0xbf58+(page>>3)] & (0x80>>(page&7)) for page in range(0x50,0x50+(n+255)//256)):
                    c.p|=1;c.a=0x56
                else:
                    self.ram[0x5000:0x5000+n]=self.song[:n]
                    self.ram[p+6:p+8]=n.to_bytes(2,"little")
            else:
                assert self.ram[p]==1
                self.opened=False
                self.ram[0xbf6e]&=0x0f
        c.sp=(sp+2)&255;c.pc=(ret+4)&65535;return True
def run(program,song,previous=None,stale=False,**kw):
    m=Memory(program,song,**kw);c=MPU(memory=m,pc=0x2000);m.cpu=c
    if previous is not None:
        import copy
        m.via=copy.deepcopy(previous.via)
        # Age any remaining timer after QUIT, including masked one-shots.
        for v in m.via:
            if v['deadline'] is not None:
                v['deadline']=1
        m.advance()
    if stale:
        for v in m.via:v['ifr']|=64
    # locate key routine: LDA C000 / BPL -5 / BIT C010 / AND #7F / RTS
    needle=bytes.fromhex("ad00c010fb2c10c0297f60")
    assert program.count(needle)==1
    key_entry=0x2000+program.index(needle)
    for _ in range(6000000):
        if c.pc==0xbf00:
            if not m.dispatch_mli():
                assert not m.opened and not any(m.ram[0xbf62:0xbf6e])
                return m
        else:
            if c.pc==key_entry and not m.keys:m.keys.append(0xc1)
            # py65 models instruction effects, not every external bus cycle.
            # NMOS indexed stores read the uncorrected page address before writing.
            # Inject the GLU data-port dummy read (other I/O is outside this test).
            op=m.ram[c.pc]
            if op in (0x9d,0x99):
                lo=m.ram[(c.pc+1)&65535];hi=m.ram[(c.pc+2)&65535]
                dummy=(hi<<8)|((lo+(c.x if op==0x9d else c.y))&255)
                if dummy==0xc0c1:
                    _=m[dummy]
            c.step()
        m.advance()
    raise AssertionError(("did not QUIT",hex(c.pc),hex(c.sp),c.processorCycles,m.mli,m.acks,m.t1_events,len(m.events),m.events[-12:],m.keys))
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
        assert m.acks==(109 if song==a else 69),m.acks
        assert m.t1_events==m.acks+1 # masked one-shot expires, latch-high write clears flag
    previous=None
    for i in range(5):
        previous=run(program,a if i%2==0 else b,previous=previous)
        assert previous.mli==[0xc8,0xd1,0xca,0xcc,0x40,0x41,0x65]
        assert {x[0] for x in previous.vwrites}=={0}
        assert previous.via[0]["deadline"] is None and not previous.via[0]["ifr"]&64
        assert previous.via[0]["latch"]==0x1234 and previous.via[0]["ier"]==0x20 and previous.via[0]["acr"]==5
    recovered=run(program,a,stale=True)
    assert recovered.mli==[0xc8,0xd1,0xca,0xcc,0x40,0x41,0x65]
    assert not recovered.via[0]["ifr"]&64 and recovered.via[1]["ifr"]&64
    declined=run(program,a,stale=True,keys=(0xb4,0x8d,0xce))
    assert not declined.vwrites and not declined.writes
    busy=run(program,a,left_busy=True,right_busy=True,stale=True,keys=(0xb4,0x8d))
    assert not busy.vwrites and not busy.writes
    right=run(program,a,left_busy=True)
    assert {x[0] for x in right.vwrites}=={1} and right.via[1]["deadline"] is None
    print("M5C2: five launches on retained VIA state, masked stale recovery, decline, busy rejection, right fallback PASS")
    typed=run(program,b,keys=tuple([0xb4]+[ord(c)|128 for c in "ALT.NTP"]+[0x8d,0xd9]))
    assert typed.read_path==b"ALT.NTP"
    for bad,kw in [(a[:-1],{}),(a+b"\0",{}),(b"\0"+a[1:],{}),(a[:20]+b"\x01"+a[21:],{}),(a[:21]+b"\xff"+a[22:],{}),(a,{"fail":"short"}),(a,{"fail":"open"}),(b"x"*0x6001,{})]:
        m=run(program,bad,keys=(0xb4,0x8d),**kw)
        assert not m.writes and not m.vwrites and 0x40 not in m.mli,m.mli
    print("M5C: disk OPEN/EOF/READ/CLOSE, default and typed pathname, order list, waveform, malformed/short/missing/oversized rejection PASS")
if __name__=="__main__":main()
