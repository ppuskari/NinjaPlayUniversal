#!/usr/bin/env python3
"""Run assembled launcher and actual overlay entry/return paths on NMOS py65."""
import sys
from pathlib import Path
from py65.devices.mpu6502 import MPU
class Mem:
    def __init__(self,build,keys,old=False,busy=False,corrupt=False,oversize=False,short=False,close_busy=False):
        self.ram=bytearray(65536);self.keys=list(keys);self.out=[]
        self.files={name:(build/name).read_bytes() for name in ['A2NTP.BIN','A2MOD.BIN','A2RADIO.BIN']}
        if corrupt:
            self.files['A2MOD.BIN']=self.files['A2MOD.BIN'][:7]+b'\x01'+self.files['A2MOD.BIN'][8:]
        if oversize:self.files['A2MOD.BIN']=b'x'*0x4e01
        self.short=short;self.close_busy=close_busy
        prg=(build/'A2MEDIA.SYSTEM').read_bytes()
        self.ram[0x2000:0x2000+len(prg)]=prg
        self.ram[0xbf98]=0 if old else 0xb3
        if busy:self.ram[0xbf59]=0x20
        self.reads=[];self.writes=[];self.opens=[];self.execs=[];self.mli=[];self.opened=None;self.done=False
        # DOC/MB in slot 6, mailbox absent in slot 5: actual NTP signature path.
        self.ram[0xc0e4:0xc0e9]=b'DOC\x11\xa3'
        self.cpu=MPU(memory=self,pc=0x2000);self.cpu.sp=0xff
    def __getitem__(self,a):
        if isinstance(a,slice):return self.ram[a]
        if a==0xc000:return (ord(self.keys[0])|128) if self.keys else 0
        if a==0xc010:
            if self.keys:self.keys.pop(0)
            return 0
        if 0xc080<=a<=0xc0ff:self.reads.append(a)
        return self.ram[a]
    def __setitem__(self,a,v):
        if 0xc080<=a<=0xc0ff:self.writes.append((a,v))
        self.ram[a]=v
    def word(self,p):return int.from_bytes(self.ram[p:p+2],'little')
    def put(self,p,val,n=2):self.ram[p:p+n]=val.to_bytes(n,'little')
    def rts(self,skip=0):
        c=self.cpu;lo=self.ram[0x100+((c.sp+1)&255)];hi=self.ram[0x100+((c.sp+2)&255)]
        c.sp=(c.sp+2)&255;c.pc=((hi<<8|lo)+1+skip)&65535
    def call_mli(self):
        c=self.cpu;ret=self.word(0x100+c.sp+1);cmd=self.ram[ret+1];pb=self.word(ret+2)
        self.mli.append(cmd);rc=0
        if cmd==0xc8:
            assert not self.opened and self.word(pb+3)==0x1400 and not self.ram[0xbf5a]&15
            ptr=self.word(pb+1);name=bytes(self.ram[ptr+1:ptr+1+self.ram[ptr]]).decode()
            self.opens.append(name)
            if name not in self.files:rc=0x46
            else:
                self.opened=name;self.ram[pb+5]=1;self.ram[0xbf5a]|=15
        elif cmd==0xd1:
            assert self.opened and self.ram[pb+1]==1
            self.put(pb+2,len(self.files[self.opened]),3)
        elif cmd==0xca:
            assert self.opened and self.word(pb+2)==0x2000
            data=self.files[self.opened];assert self.word(pb+4)==len(data)<=0x4e00
            if self.short:data=data[:-1]
            self.ram[0x2000:0x2000+len(data)]=data;self.put(pb+6,len(data))
        elif cmd==0xcc:
            assert self.opened
            if self.close_busy:rc=0x56;self.close_busy=False
            else:self.opened=None;self.ram[0xbf5a]&=0xf0
        elif cmd==0x65:
            assert self.opened is None;self.done=True
        else:raise AssertionError(hex(cmd))
        c.a=rc;c.p=(c.p|1) if rc else (c.p&254);self.rts(3)
    def run(self):
        c=self.cpu;first=True
        for _ in range(2000000):
            pc=c.pc
            if self.done:return self
            if pc==0x2000:
                if first:first=False
                else:
                    assert self.ram[0x2003:0x2007]==b'A2U1'
                    assert self.ram[0xbf59]==255 and self.ram[0xbf5a]==0xf0 and not self.opened
                    self.execs.append((self.ram[0x2007],tuple(self.ram[0x0803:0x0809])))
            if pc==0xbf00:self.call_mli()
            elif pc==0xfded:
                self.out.append(chr(c.a&127));self.rts()
            elif pc in (0xc300,0xfe93,0xfe89,0xfc58,0xfdda):self.rts()
            else:c.step()
        raise AssertionError((hex(c.pc),self.keys,''.join(self.out)[-500:],self.opens,self.execs))
def run(build,keys,**kw):return Mem(build,keys,**kw).run()
def main():
    b=Path(sys.argv[1])
    # Real overlays execute, fail closed on absent mailbox, then all return to menu.
    m=run(b,'L5S6M1X2Q3Q')
    assert m.opens==['A2NTP.BIN','A2MOD.BIN','A2RADIO.BIN']
    assert [i for i,_ in m.execs]==[1,2,3]
    assert all(cfg==(5,6,0,0,0,0) for _,cfg in m.execs),m.execs
    assert 0xc0e4 in m.reads and m.reads.count(0xc0d0)>=3 and not m.writes
    assert m.ram[0xbf59]==m.ram[0xbf5a]==0 and not m.keys
    print('PASS real NMOS launcher + NTP/MOD/radio entries, common relocated slots, repeated handoff, return and page release')
    m=run(b,'L4S41XQ');assert not m.opens and 'SLOTS MUST DIFFER' in ''.join(m.out)
    m=run(b,'42QQ',old=True);assert m.execs==[(2,(2,4,1,0,0,2))]
    m=run(b,'41XQ',old=True);assert not m.opens and 'REQUIRE 80 COL' in ''.join(m.out)
    m=run(b,'V3Q',old=True);assert m.execs==[(3,(2,4,1,0,0,1))]
    m=run(b,'',busy=True);assert m.ram[0xbf59]==0x20 and not m.opens
    for kw in [dict(corrupt=True),dict(oversize=True),dict(short=True)]:
        m=run(b,'2XQ',**kw);assert not m.execs and m.opened is None and m.ram[0xbf5a]==0
    m=run(b,'2RQQ',close_busy=True);assert len(m.execs)==1 and m.mli.count(0xcc)==2
    print('PASS same slot refusal, II+ 40/Videx selection, low RAM refusal, wrong ABI/oversize/short image refusal, close retry')
if __name__=='__main__':main()
