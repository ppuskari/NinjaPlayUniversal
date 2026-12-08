"""M5B NMOS CPU + VIA T1 model + ProDOS MLI dispatch shim (not real ROM)."""
import pathlib
import sys
from py65.devices.mpu6502 import MPU
from test_ntp8_6502 import Memory as DocMemory

class Memory(DocMemory):
    def __init__(self,program,left_busy=False,right_busy=False,irq_route=True,alloc_fail=False,**kw):
        super().__init__(program,mode=kw.pop("mode",0xa3),**kw)
        self.via=[dict(ier=0x20,ifr=0,acr=0x05,latch=0x1234,deadline=None),
                  dict(ier=0x02,ifr=0,acr=0x01,latch=0x5678,deadline=None)]
        if left_busy:self.via[0]["ier"]|=0x40
        if right_busy:self.via[1]["acr"]|=0x40
        self.vwrites=[];self.cpu=None;self.irq_route=irq_route;self.alloc_fail=alloc_fail
        self.handler=None;self.mli=[];self.acks=0;self.t1_events=0;self.ack_times=[]
        self.ram[0xfffe:0x10000]=bytes((0,3))
    def via_addr(self,addr):
        return ((addr>>7)&1,addr&15) if (addr&0xff70)==0xc400 else None
    def __getitem__(self,addr):
        q=self.via_addr(addr)
        if q:
            i,r=q;v=self.via[i]
            if r==14:return v["ier"]|128
            if r==13:return v["ifr"]|(128 if v["ifr"]&v["ier"] else 0)
            if r==11:return v["acr"]
            if r==6:return v["latch"]&255
            if r==7:return v["latch"]>>8
            if r==4:
                if v["ifr"]&64:
                    self.acks+=1;self.ack_times.append(self.cpu.processorCycles)
                v["ifr"]&=~64
                return 0
            return 0
        return super().__getitem__(addr)
    def __setitem__(self,addr,value):
        q=self.via_addr(addr)
        if q:
            i,r=q;v=self.via[i]
            self.vwrites.append((i,r,value))
            if r==14:
                if value&128:v["ier"]|=value&127
                else:v["ier"]&=~(value&127)
            elif r==11:v["acr"]=value
            elif r in (4,6):v["latch"]=(v["latch"]&0xff00)|value
            elif r in (5,7):
                v["latch"]=(v["latch"]&255)|(value<<8);v["ifr"]&=~64
                if r==5:v["deadline"]=self.cpu.processorCycles+v["latch"]+2
            else:raise AssertionError("unexpected VIA register write")
            return
        super().__setitem__(addr,value)
    def advance(self):
        now=self.cpu.processorCycles
        for v in self.via:
            if v["deadline"] is not None and now>=v["deadline"]:
                v["ifr"]|=64;self.t1_events+=1
                if v["acr"]&64:v["deadline"]+=v["latch"]+2
                else:v["deadline"]=None
        if self.irq_route and self.handler and any(v["ier"]&v["ifr"]&64 for v in self.via):
            self.cpu.irq()
    def dispatch_mli(self):
        c=self.cpu;sp=c.sp
        ret=self.ram[0x100+((sp+1)&255)]|(self.ram[0x100+((sp+2)&255)]<<8)
        op=self.ram[ret+1];p=self.ram[ret+2]|(self.ram[ret+3]<<8)
        self.mli.append(op)
        if op==0x65:return False
        c.p&=~1
        if op==0x40:
            assert self.ram[p]==2 and self.handler is None
            if self.alloc_fail:c.p|=1
            else:
                self.ram[p+1]=1
                self.handler=self.ram[p+2]|(self.ram[p+3]<<8)
                # Minimal dispatcher preserves registers; real ProDOS has more work.
                self.ram[0x300:0x30e]=bytes([0x48,0x8a,0x48,0x98,0x48,0x20,
                    self.handler&255,self.handler>>8,0x68,0xa8,0x68,0xaa,0x68,0x40])
        elif op==0x41:
            assert self.ram[p]==1 and self.ram[p+1]==1
            assert all(not(v["ier"]&64) or i!=self.vwrites[0][0] for i,v in enumerate(self.via))
            self.handler=None
        else:raise AssertionError(hex(op))
        c.sp=(sp+2)&255;c.pc=(ret+4)&65535
        return True

def run(program,**kw):
    m=Memory(program,**kw);c=MPU(memory=m,pc=0x2000);m.cpu=c
    for _ in range(5000000):
        if c.pc==0xbf00:
            if not m.dispatch_mli():return m
        else:c.step()
        m.advance()
    raise AssertionError("did not QUIT")

def main():
    program=pathlib.Path(sys.argv[1]).read_bytes()
    song=pathlib.Path(sys.argv[2]).read_bytes()
    for side,kwargs in [(0,{}),(1,{"left_busy":True})]:
        m=run(program,**kwargs)
        assert m.mli==[0x40,0x41,0x65]
        assert {x[0] for x in m.vwrites}=={side}
        assert m.wave[256:512]==song[1045:]
        assert [(r,x) for r,x in m.events if 0xa0<=r<0xc0 and not x&1]==[(0xa0,16),(0xa2,0),(0xa4,0),(0xa6,16)]
        assert m.acks==109,(m.acks,m.t1_events)
        assert all(abs((b-a)-20460)<20 for a,b in zip(m.ack_times,m.ack_times[1:]))
        assert m.via[side]["acr"]==(5 if side==0 else 1)
        assert m.via[side]["latch"]==(0x1234 if side==0 else 0x5678)
        assert m.via[side]["ier"]==(0x20 if side==0 else 2)
        assert all(x&1 for x in m.reg[0xa0:0xc0])
    for kw in ({"left_busy":True,"right_busy":True},{"mode":0xa2},{"alloc_fail":True},{"keys":(0xb4,0xce)}):
        m=run(program,**kw)
        assert not m.writes and not m.vwrites
    m=run(program,irq_route=False)
    assert m.mli==[0x40,0x41,0x65] and all(x&1 for x in m.reg[0xa0:0xc0])
    assert not any(0xa0<=r<0xc0 and not x&1 for r,x in m.events)
    m=run(program,keys=(0xb4,0xd9,0x9b))
    assert m.mli==[0x40,0x41,0x65]
    print("M5B: left/right fallback, 109 hardware-model IRQs, no T2/other VIA writes, cleanup, timeout and refusal PASS")
if __name__=="__main__":main()
