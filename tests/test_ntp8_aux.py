"""Actual NMOS player + modeled ROM AUXMOVE and banked IIe RAM.
Model adds conservative copy cycles and checks all MLI calls before timer arm.
Does not model real IIe ROM, interrupt latency or accelerator timing."""
import pathlib,sys
import test_ntp8_file as base
Original=base.Memory
class AuxMemory(Original):
    def __init__(self,program,song,banks=8,gs=False,**kw):
        super().__init__(program,song,**kw)
        self.aux=[bytearray([i+17])*65536 for i in range(banks)]
        self.bank=0;self.c3=128;self.gs=gs
        self.moves=[];self.active_moves=0;self.max_move=0
        self.ram[0xbf98]=0xb3;self.ram[0xfbb3]=6;self.ram[0xfbc0]=0xe0
        self.ram[0xfe1f]=0x60;self.ram[0xc311]=0x60
    def __getitem__(self,a):
        if a in (0xc013,0xc014,0xc016):return 0
        if a==0xc017:return self.c3
        return super().__getitem__(a)
    def __setitem__(self,a,v):
        if a==0xc073:self.bank=v;return
        if a==0xc00a:self.c3=0;return
        if a==0xc00b:self.c3=128;return
        super().__setitem__(a,v)
    def advance(self):
        c=self.cpu
        if c.pc==0xfe1f and self.gs:c.p&=~1
        if c.pc==0xc311:
            assert c.p&4 and self.c3==0
            r=self.ram
            src=r[0x3c]|r[0x3d]<<8;end=r[0x3e]|r[0x3f]<<8
            dst=r[0x42]|r[0x43]<<8;n=end-src+1
            assert 1<=n<=256
            a=self.aux[self.bank%len(self.aux)]
            if c.p&1:a[dst:dst+n]=r[src:src+n]
            else:r[dst:dst+n]=a[src:src+n]
            self.moves.append((self.bank,src,dst,n,bool(c.p&1)))
            if self.handler and self.ram[0xbf64]==255:
                self.active_moves+=1
                assert not self.opened
            self.max_move=max(self.max_move,n)
            r[0x3c:0x44]=bytes([0xf0]*8)
            c.processorCycles+=n*20+120
        super().advance()
if __name__=="__main__":
    base.Memory=AuxMemory
    p=pathlib.Path(sys.argv[1]).read_bytes()
    song=pathlib.Path(sys.argv[2]).read_bytes()
    disk=base.run(p,song)
    aux=base.run(p,song,keys=(0xc1,0xd9,0xb4,0x8d,0xd9))
    assert aux.events==disk.events
    assert aux.acks==disk.acks and aux.t1_events==aux.acks+1,(aux.acks,disk.acks,aux.t1_events)
    assert len(aux.pattern_reads)==65 and not aux.playback_reads
    assert aux.active_moves>0 and aux.max_move==256
    # Demand-only control has no prefetch, but still no file access during playback.
    demand=base.run(p,song,keys=(0xc2,0xd9,0xb4,0x8d,0xd9))
    assert demand.events==disk.events and not demand.playback_reads
    assert demand.bank==0 and demand.c3==128
    assert demand.acks==disk.acks and demand.t1_events==demand.acks+1
    assert demand.active_moves>0
    assert aux.bank==0 and aux.c3==128
    assert aux.aux[0]==bytearray([17])*65536
    pattern_base=9+song[5]+7*song[6]+song[8]
    for i in range(song[7]):
        off=0x4000+(i%32)*1024
        expected=song[pattern_base+i*1024:pattern_base+(i+1)*1024]
        assert aux.aux[1+i//32][off:off+1024]==expected,(i,pattern_base)
        assert demand.aux[1+i//32][off:off+1024]==expected
    # A 64 KiB card aliases every selector: reject before any DOC or VIA write.
    bad=base.run(p,song,banks=1,keys=(0xc1,0xd9,0xb4,0x8d))
    assert not bad.writes and not bad.vwrites and bad.aux[0]==bytearray([17])*65536
    # Declining AUX uses the disk path unchanged.
    declined=base.run(p,song,keys=(0xc1,0xce,0xb4,0x8d,0xd9))
    assert declined.events==disk.events and not declined.moves
    print("PASS AUX cache preload, all pattern reads before playback, 0/64 collision, D04, exact DOC trace, timer counts, alias refusal and disk fallback")
