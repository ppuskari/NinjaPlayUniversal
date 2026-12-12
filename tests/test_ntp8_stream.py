"""Actual assembled 6502 program, mock ProDOS/VIA and SMM/DOC lease ABI.
Not a physical timing, ROM, SDRAM or audio equivalence test."""
import pathlib,sys,zlib
import test_ntp8_file as base
Original=base.Memory
class StreamMemory(Original):
    def __init__(self,program,song,bind_fail=False,wide_stream=False,**kw):
        super().__init__(program,song,**kw)
        self.args=bytearray(4);self.seq=0;self.rc=0;self.staged=bytearray()
        self.size=0;self.owned=False;self.scanned=False;self.bound=False;self.enabled=False
        self.commands=[];self.descriptors=[];self.active_desc={};self.bind_fail=bind_fail;self.wide_stream=wide_stream
    def __getitem__(self,a):
        if a==0xc0b0:return ord('M')
        if a==0xc0b1:return ord('B')
        if a==0xc0b2:return 1
        if a==0xc0bf:return 0xa5
        if a==0xc0b3:return 2
        if a in (0xc0ba,0xc0bb):return self.seq
        if a==0xc0bc:return self.rc
        if a==0xc0c9:return 0x24|(0x40 if self.enabled else 0)|(0x80 if self.wide_stream else 0)
        if a==0xc0cd:return 0xd1
        return super().__getitem__(a)
    def __setitem__(self,a,v):
        if 0xc0b8<=a<=0xc0bb:self.args[a-0xc0b8]=v;return
        if a==0xc0b5:
            assert self.owned and len(self.staged)<self.size
            self.staged.append(v);return
        if a==0xc0b4:
            arg=int.from_bytes(self.args,'little')
            self.commands.append(v);self.seq=(self.seq+1)&255;self.rc=0
            if v==0x39:self.rc=0x55
            elif v==0x31:
                assert not self.owned;self.owned=True;self.size=arg
            elif v==0x32:
                assert self.size==len(self.staged)==len(self.song)
                assert self.staged==self.song and arg==zlib.crc32(self.song)
            elif v==0x38:self.scanned=True;self.rc=0x54
            elif v==0x3a:
                assert self.scanned and arg==zlib.crc32(self.song)
                if self.bind_fail:self.rc=0xf2
                else:self.bound=True
            elif v==0x3b:
                assert not self.enabled;self.bound=False
            elif v==0x34:
                assert not self.bound;self.owned=False
            else:raise AssertionError(hex(v))
            return
        if a==0xc0ca and v in (0x10,0x20):
            if v==0x10:assert self.bound
            self.enabled=v==0x10;return
        if a==0xc0c1 and self.enabled and not self.ctrl&64 and self.ptr==0xe7:
            assert v<(8 if self.wide_stream else 4), 'descriptor alias'
        if a==0xc0c1 and self.enabled and not self.ctrl&64 and self.ptr==0xf1:
            if not v:self.active_desc.pop(self.reg[0xe7],None)
        if a==0xc0c1 and self.enabled and not self.ctrl&64 and self.ptr==0xf1 and v:
            p=int.from_bytes(self.reg[0xe8:0xeb],'little')
            e=int.from_bytes(self.reg[0xeb:0xee],'little')
            l=int.from_bytes(self.reg[0xee:0xf1],'little')
            assert p<e<=self.size and (v==1 or l+8<=e)
            self.descriptors.append((self.reg[0xe7],p,e,l,v))
            self.active_desc[self.reg[0xe7]]=v
        if a==0xc0c1 and self.enabled and not self.ctrl&64 and 0xa0<=self.ptr<(0xb0 if self.wide_stream else 0xa8) and not v&1:
            if self.ptr&1:assert self.bound and self.active_desc.get((self.ptr-0xa0)//2) and self.reg[0xc0+self.ptr-0xa0]==9
            else:assert (self.ptr-0xa0)//2 not in self.active_desc
        super().__setitem__(a,v)
    def dispatch_mli(self):
        if self.enabled:
            c=self.cpu;sp=c.sp
            ret=self.ram[0x100+((sp+1)&255)]|(self.ram[0x100+((sp+2)&255)]<<8)
            assert self.ram[ret+1] not in (0xca,0xce), "disk access during playback"
        return super().dispatch_mli()
if __name__=="__main__":
    base.Memory=StreamMemory
    program=pathlib.Path(sys.argv[1]).read_bytes()
    song=pathlib.Path(sys.argv[2]).read_bytes()
    m=base.run(program,song,direct=True)
    assert m.commands==[0x39,0x31,0x32,0x38,0x3a,0x3b,0x34],m.commands
    assert not m.owned and not m.bound and not m.enabled
    if song[6]==3:assert m.wave[1024:1280]==song[-256:]
    else:assert not any(m.wave)
    start=9+1+12+15*song[6]+1+1024
    length=int.from_bytes(song[23:26],'little')
    # v2 header 9 + title length 1 + 4*3 tracks = 22; type at 22, length at 23
    second=start+length
    expected=[(0,start,second,start,1),(1,second,second+280,second+23,3),(1,second,second+280,second+23,3)]
    if song[6]==3:expected.append((0,start,second,start,1))
    assert m.descriptors==expected,m.descriptors
    assert m.acks>0 and not m.playback_reads
    bad=base.run(program,song,bind_fail=True)
    assert not bad.writes and not bad.vwrites and not bad.owned
    assert bad.commands[-2:]==[0x3b,0x34]
    print("PASS actual streamed SYS: whole-file CRC, descriptor offsets/loop, no disk during playback, lease cleanup and bind refusal")

    # A4: actual assembled program, original long fixture. Verify cross-64KiB
    # start arithmetic, 900 memory with instrument reuse, plain-note reset,
    # looping sample offset, out-of-range silence and subsequent recovery.
    if length>65536:
        shifted=bytearray(song)
        pattern=start-1024
        def cell(row,track,n=0,i=0,e=0,x=0):
            off=pattern+(row*4+track)*4
            shifted[off:off+4]=bytes((n,i,e,x))
        cell(0,0,37,1,9,255) # start crosses a 64KiB file boundary
        cell(0,1,37,2,9,1)   # within loop extent; repeat remains original
        cell(1,0,38,0,9,0)   # reuse instrument and offset memory
        cell(2,0,39,0)       # normal note resets active offset
        cell(2,1,41,2,9,2)   # beyond playable extent; no descriptor/arm
        cell(3,1,41,0)       # recovery, base start
        shifted=bytes(shifted)
        v=base.run(program,shifted,direct=True)
        assert v.commands==[0x39,0x31,0x32,0x38,0x3a,0x3b,0x34],v.commands
        assert v.descriptors==[
            (0,start+65280,second,start,1),
            (1,second+256,second+280,second+23,3),
            (0,start+65280,second,start,1),
            (0,start,second,start,1),
            (1,second,second+280,second+23,3)
        ],v.descriptors
        assert not v.owned and not v.bound and not v.enabled and not v.playback_reads
        print("PASS A4 9xx: 24-bit carry, independent track offsets, 900 reuse, loop unchanged, safe out-of-range silence, normal-note recovery")
