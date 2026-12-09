import pathlib,sys,zlib
from py65.devices.mpu6502 import MPU
class Mem:
    def __init__(self,program,source,fail=False,checkpoint_fail=False):
        self.ram=bytearray(65536);self.ram[0x2000:0x2000+len(program)]=program
        self.ram[0xfded]=self.ram[0xfdda]=0x60
        self.source=source;self.pos=0;self.keys=[ord(c)|128 for c in "/OTHER/SONG.NTP\r"]
        self.seq=0;self.ack=0;self.result=0;self.arg=bytearray(4);self.upload=bytearray()
        self.commands=[];self.ops=[];self.opened=False;self.owned=False;self.fail=fail
        self.size=0;self.path=None;self.checkpoint_fail=checkpoint_fail;self.scan_pos=0
    def __getitem__(self,a):
        if a==0xc000:return self.keys[0] if self.keys else 0
        if a==0xc010:
            if self.keys:self.keys.pop(0)
            return 0
        if a==0xc0b0:return 77
        if a==0xc0b1:return 66
        if a==0xc0b2:return 1
        if a==0xc0b3:return 3
        if a==0xc0ba:return self.seq
        if a==0xc0bb:return self.ack
        if a==0xc0bc:return self.result
        return self.ram[a]
    def __setitem__(self,a,v):
        v&=255
        if 0xc0b8<=a<=0xc0bb:self.arg[a-0xc0b8]=v;return
        if a==0xc0b5:
            assert self.owned and len(self.upload)<self.size
            self.upload.append(v);return
        if a==0xc0b4:
            self.commands.append(v);self.seq=(self.seq+1)&255;self.ack=self.seq;self.result=0
            n=int.from_bytes(self.arg,"little")
            if v==0x30:self.result=0x53
            elif v==0x31:
                assert n==len(self.source) and not self.owned;self.size=n;self.owned=True
            elif v==0x36:
                assert self.owned and n==len(self.upload)
                self.result=0xf2 if self.checkpoint_fail else 0
            elif v==0x38:
                self.scan_pos+=1024
                self.result=0x54 if self.scan_pos>=len(self.source) else 0
            elif v==0x32:
                assert self.owned and bytes(self.upload)==self.source
                assert n==zlib.crc32(self.source);self.result=0xf2 if self.fail else 0
            elif v==0x34:
                assert self.owned;self.owned=False
            else:raise AssertionError(v)
            return
        self.ram[a]=v
    def mli(self,c):
        r=self.ram;sp=c.sp;ret=r[0x100+((sp+1)&255)]|(r[0x100+((sp+2)&255)]<<8)
        op=r[ret+1];p=r[ret+2]|(r[ret+3]<<8);self.ops.append(op)
        def word(x):return r[x]|r[x+1]<<8
        c.p&=~1
        if op==0xc8:
            assert not self.opened and word(p+3)==0xb000
            q=word(p+1);self.path=bytes(r[q+1:q+1+r[q]]);self.opened=True;r[p+5]=1
        elif op==0xd1:assert self.opened;r[p+2:p+5]=len(self.source).to_bytes(3,"little")
        elif op==0xca:
            assert self.opened;dest=word(p+2);n=word(p+4)
            assert dest==0x6000 and 1<=n<=256 and self.pos+n<=len(self.source)
            r[dest:dest+n]=self.source[self.pos:self.pos+n];self.pos+=n;r[p+6:p+8]=n.to_bytes(2,"little")
        elif op==0xcc:assert self.opened;self.opened=False
        elif op==0x65:assert not self.opened and not self.owned;return False
        else:raise AssertionError(hex(op))
        c.sp=(sp+2)&255;c.pc=(ret+4)&65535;return True
def run(program,src,fail=False,checkpoint_fail=False):
    m=Mem(program,src,fail,checkpoint_fail);c=MPU(memory=m,pc=0x2000)
    key_entry=0x2000+program.index(bytes.fromhex("ad00c010fb2c10c0297f60"))
    for i in range(8000000):
        if c.pc==key_entry and not m.keys:m.keys.append(0xc1)
        if c.pc==0xbf00:
            if not m.mli(c):
                if checkpoint_fail:
                    assert m.commands==[0x30,0x31,0x36,0x34] and m.pos==4096,m.commands
                else:
                    expected=[0x30,0x31]+[0x36]*(len(src)//4096)+[0x32]+([] if fail else [0x38]*((len(src)+1023)//1024))+[0x34]
                    assert m.commands==expected,m.commands
                    assert m.pos==len(src)
                assert m.path==b"/OTHER/SONG.NTP"
                return
        else:c.step()
    raise AssertionError(("timeout",hex(c.pc),len(m.upload),m.commands))
p=pathlib.Path(sys.argv[1]).read_bytes()
run(p,bytes(i&255 for i in range(65539)))
run(p,b'nfc!'+bytes(range(19)),True)
run(p,bytes(i&255 for i in range(65539)),checkpoint_fail=True)
print("PASS actual NMOS 6502 stage uploader: alternate-volume pathname, 24-bit length, >64KiB, CRC32, release on commit/failure")
