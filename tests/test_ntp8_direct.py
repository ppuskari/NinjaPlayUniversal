"""M6D: actual assembled direct-SD player with mailbox, ProDOS and DOC models."""
import pathlib,sys,zlib
from collections import deque
import test_ntp8_file as base
from test_ntp8_stream import StreamMemory
from test_ntp8_aux import AuxMemory
class DirectMemory(StreamMemory):
    def __init__(self,program,song,bad_reply=False,allow_live_read=False,live_read_fail=False,live_read_delay=0,idle_read_fail=False,**kw):
        super().__init__(program,song,**kw)
        self.reply=deque();self.path_bytes=bytearray();self.path_armed=False
        self.bad_reply=bad_reply;self.source_reads=[]
        self.allow_live_read=allow_live_read;self.live_read_fail=live_read_fail;self.live_source_reads=[]
        self.live_read_delay=live_read_delay;self.idle_read_fail=idle_read_fail;self.idle_reads=[]
    def __getitem__(self,a):
        if a==0xc0b3:return 2|(128 if self.reply else 0)
        if a==0xc0b5:
            assert self.reply
            return self.reply.popleft()
        return super().__getitem__(a)
    def __setitem__(self,a,v):
        if a==0xc0b5 and self.path_armed:
            self.path_bytes.append(v);return
        if a==0xc0b4 and v in (0x3c,0x21,0x3d,0x3e,0x33,0x3f):
            arg=int.from_bytes(self.args,'little')
            self.commands.append(v);self.seq=(self.seq+1)&255;self.rc=0
            self.reply.clear()
            if v==0x3c:self.rc=0x56
            elif v==0x21:self.path_armed=True;self.path_bytes.clear()
            elif v==0x3d:
                assert arg==1 and self.path_armed and self.path_bytes==b'ELYSIUM.NTP\0'
                self.path_armed=False;self.owned=True;self.opened=True
                self.size=len(self.song);self.staged=bytearray(self.song)
            elif v==0x3e:
                assert self.owned;self.scanned=True;self.rc=0x54
            elif v==0x33:
                assert self.scanned
                self.reply.extend(bytes([17,2])+(0x240000).to_bytes(4,'little')+
                    self.size.to_bytes(4,'little')*2+zlib.crc32(self.song).to_bytes(4,'little'))
            elif v==0x3f:
                assert self.scanned and self.owned
                if self.enabled:
                    assert self.allow_live_read and self.bound
                    self.live_source_reads.append(arg)
                    if self.acks:
                        self.idle_reads.append(arg)
                        self.cpu.processorCycles+=self.live_read_delay
                    if self.live_read_fail or (self.idle_read_fail and self.acks):
                        self.rc=0xf2;return
                assert arg<self.size
                self.source_reads.append(arg)
                b=self.song[arg:arg+128]
                self.reply.extend(bytes([len(b)])+(b[:1] if self.bad_reply else b))
            return
        if a==0xc0b4 and v==0x34:
            super().__setitem__(a,v);self.opened=False;return
        super().__setitem__(a,v)
class DirectAuxMemory(DirectMemory,AuxMemory):
    def __setitem__(self,a,v):
        super().__setitem__(a,v)
        if a==0xc0ca and v==0x10:self.opened=False
if __name__=="__main__":
    base.Memory=DirectMemory
    program=pathlib.Path(sys.argv[1]).read_bytes()
    song=pathlib.Path(sys.argv[2]).read_bytes()
    m=base.run(program,song,direct=True)
    assert m.commands[:5]==[0x3c,0x21,0x3d,0x3e,0x33],m.commands
    assert [c for c in m.commands if c!=0x3f][-4:]==[0x39,0x3a,0x3b,0x34],m.commands
    assert not m.owned and not m.bound and not m.enabled
    assert not any(x in (0xc8,0xd1,0xca,0xce,0xcc) for x in m.mli),m.mli
    assert m.acks>0 and m.descriptors and m.source_reads,(m.acks,m.descriptors,m.source_reads,m.mli,m.events[-30:],m.keys,m.writes[-15:],getattr(m,'output',None))
    assert not m.playback_reads
    if song[6]==3:assert m.wave[1024:1280]==song[-256:]
    else:assert not any(m.wave)
    start=9+1+12+15*song[6]+1+1024
    length=int.from_bytes(song[23:26],'little')
    second=start+length
    expected=[(0,start,second,start,1),(1,second,second+280,second+23,3),(1,second,second+280,second+23,3)]
    if song[6]==3:expected.append((0,start,second,start,1))
    assert m.descriptors==expected,m.descriptors
    bad=base.run(program,song,direct=True,bad_reply=True)
    assert not bad.owned and not bad.writes and not bad.vwrites
    assert bad.commands[-1]==0x34
    bind=base.run(program,song,direct=True,bind_fail=True)
    assert not bind.owned and not bind.writes and not bind.vwrites
    assert bind.commands[-2:]==[0x3b,0x34]
    if length>65536:
        shift=bytearray(song);pattern=start-1024
        shift[pattern+2:pattern+4]=bytes((9,255))
        v=base.run(program,bytes(shift),direct=True)
        assert v.descriptors[0]==(0,start+65280,second,start,1)
        assert v.acks>0 and not v.owned
    if length>65536:
        # Seventeen patterns force the AUX cache. Exercise transition to slot 16.
        header=bytearray(song[:start-1024-1]);header[7]=17;header[8]=2
        pattern=bytearray(song[start-1024:start])
        first=bytearray(pattern);first[6*16+2:6*16+4]=bytes((13,0))
        cache_song=bytes(header)+bytes((0,16))+bytes(first)+bytes(15*1024)+bytes(pattern)+song[start:]
        base.Memory=DirectAuxMemory
        aux=base.run(program,cache_song,direct=True,keys=(0xc1,0xd9,0xb4,0x8d,0xd9))
        assert aux.acks>0 and aux.active_moves>0 and aux.descriptors and not aux.owned
        assert aux.bank==0 and aux.c3==128 and not aux.playback_reads
        assert not any(x in (0xc8,0xd1,0xca,0xce,0xcc) for x in aux.mli)
        assert aux.aux[1][0x4000:0x4400]==first
        assert aux.aux[1][0x8000:0x8400]==pattern
        base.Memory=DirectMemory
        print("PASS M6D 17-pattern AUX preload and native prefetch without source reads during playback")
    print("PASS M6D assembled player: direct source snapshot, no host file MLI, resident/streamed descriptors, CRC bind, cleanup, short reply rejection")
