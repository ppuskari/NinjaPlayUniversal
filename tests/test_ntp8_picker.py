"""M6D A2: real NMOS SYS, directory replies, consecutive DOC leases and timers."""
import pathlib,sys,zlib
import test_ntp8_file as base
from test_ntp8_direct import DirectMemory,DirectAuxMemory
class PickerMixin:
    def __init__(self,program,song,stop_first=False,copy_fail=False,copy_fail_first=False,open_fail_first=False,bad_first=False,abort_busy=0,copy_fail_ack=False,retry_changed=False,bad_second=False,open_fail_all=False,flat_count=0,copy_fail_loads=0,stage_fail_on=(),stage_fail_ack=False,stage_cancel=False,copy_fail_on=(),changed_load=0,**kw):
        super().__init__(program,song,**kw)
        self.ram[0xc300]=0x60
        self.ram[0xbf98]=0xb3
        self.dir_index=0;self.folder="";self.catalog=[]
        self.loads=[];self.dir_opens=[];self.seeks=[]
        self.wave_checks=[];self.phases=[];self.wave_pending=None
        self.copy_checks=[];self.copy_pending=None;self.copy_fail=copy_fail
        self.host_diag=[];self.host_hw=[]
        self.stop_first=stop_first
        self.copy_fail_first=copy_fail_first;self.open_fail_first=open_fail_first
        self.copy_fail_loads=copy_fail_loads
        self.stage_fail_on=set(stage_fail_on);self.stage_fail_ack=stage_fail_ack
        self.stage_cancel=stage_cancel;self.stage_escape_pending=False
        self.copy_fail_on=set(copy_fail_on);self.changed_load=changed_load
        self.stage_fails=0
        self.abort_busy=abort_busy;self.abort_retries=0
        self.open_fail_all=open_fail_all;self.flat_count=flat_count
        self.copy_fail_ack=copy_fail_ack;self.retry_changed=retry_changed
        self.files={"ELYSIUM.NTP":song,"LIVININS.NTP":song,"NTP/ALPHA#D50008":song}
        if flat_count:
            self.files.update({f"BAD{i:02d}.NTP":song for i in range(flat_count)})
        if bad_first:self.files["ELYSIUM.NTP"]=b"BAD!"+song[4:]
        if bad_second:self.files["LIVININS.NTP"]=b"BAD!"+song[4:]
    def __getitem__(self,a):
        if a==0xc000 and self.stage_escape_pending:return 0x9b
        if a==0xc010 and self.stage_escape_pending:
            self.stage_escape_pending=False
            return 0
        if a==0xc0bb and self.stage_fail_ack and self.commands and self.commands[-1]==0x3e and self.rc==0xf2:
            return (self.seq-1)&255
        if a==0xc0bb and self.copy_fail_ack and self.commands and self.commands[-1]==0x48 and self.rc==0xf2:
            return (self.seq-1)&255
        if a==0xc000 and self.handler is not None:
            return 0x9b if self.stop_first and len(self.loads)==1 and self.acks>=2 else 0
        if a==0xc010 and self.handler is not None:
            self.stop_first=False
            return 0
        return super().__getitem__(a)
    def __setitem__(self,a,v):
        if a==0xc010 and self.handler is not None:
            self.stop_first=False
            return
        if a==0xc0b4 and v==0x3e and len(self.loads) in self.stage_fail_on:
            assert self.owned and not self.scanned and not self.bound and not self.enabled and self.handler is None
            self.commands.append(v);self.seq=(self.seq+1)&255;self.rc=0xf2
            self.reply.clear();self.stage_fails+=1
            if self.stage_cancel:self.stage_escape_pending=True
            return
        if a==0xc0b4 and v==0x34 and self.abort_busy:
            self.abort_busy-=1;self.abort_retries+=1
            self.commands.append(v);self.seq=(self.seq+1)&255;self.rc=0xf0
            self.reply.clear();return
        if a==0xc0b4 and v in (0x41,0x40,0x2b,0x23,0x24,0x3d,0x42,0x43,0x44,0x45,0x46,0x47,0x48,0x49,0x4a,0x4b):
            self.commands.append(v);self.seq=(self.seq+1)&255;self.rc=0
            self.reply.clear()
            if v==0x41:self.rc=0x57
            elif v==0x42:self.rc=0x58
            elif v==0x43:
                assert self.path_armed and len(self.path_bytes)==7
                assert self.owned and self.scanned and not self.bound
                off=int.from_bytes(self.path_bytes[:3],'little')
                length=int.from_bytes(self.path_bytes[3:6],'little')
                mode=self.path_bytes[6]
                assert 0<length<=self.size-off and mode in (0,1)
                self.wave_pending=(off,length,mode)
                self.wave_checks.append(self.wave_pending)
                self.path_armed=False
            elif v==0x44:
                off,length,mode=self.wave_pending
                data=self.staged[off:off+length]
                self.rc=0x54 if (all(data) if mode else length>=8 and data[-8:]==bytes(8)) else 0xf2
                self.wave_pending=None
            elif v==0x49:self.rc=0x5a
            elif v==0x4a:self.host_diag.append(tuple(self.args))
            elif v==0x4b:self.host_hw.append(tuple(self.args))
            elif v==0x46:self.rc=0x59
            elif v==0x47:
                assert self.path_armed and len(self.path_bytes)==7
                assert self.owned and self.scanned and not self.enabled and self.handler is not None
                assert all(x&1 for x in self.reg[0xa0:0xc0])
                off=int.from_bytes(self.path_bytes[:3],'little')
                length=int.from_bytes(self.path_bytes[3:5],'little')
                dest=int.from_bytes(self.path_bytes[5:7],'little')
                assert 0<length<=min(32768,self.size-off,65536-dest)
                self.copy_pending=(off,length,dest);self.copy_checks.append(self.copy_pending)
                self.path_armed=False
            elif v==0x48:
                off,length,dest=self.copy_pending
                if self.copy_fail or len(self.loads) in self.copy_fail_on or len(self.loads)<=self.copy_fail_loads or (self.copy_fail_first and len(self.loads)==1):self.rc=0xf2
                else:
                    self.wave[dest:dest+length]=self.staged[off:off+length];self.rc=0x54
                self.copy_pending=None
            elif v==0x45:
                assert self.owned and self.scanned
                self.phases.append(int.from_bytes(self.args,'little'))
            elif v==0x40:
                assert self.path_armed
                self.folder=self.path_bytes.rstrip(b'\0').decode()
                self.dir_opens.append(self.folder)
                self.catalog=([(1,"NTP"),(0,"ELYSIUM.NTP"),(0,"LIVININS.NTP")]
                    if self.folder=="" else [(0,"ALPHA#D50008")] if self.folder=="NTP" else [])
                if self.flat_count and self.folder=="":
                    self.catalog=[(0,f"BAD{i:02d}.NTP") for i in range(self.flat_count)]
                self.path_armed=False;self.dir_index=0
            elif v==0x2b:
                assert self.path_armed and len(self.path_bytes)==2
                self.dir_index=int.from_bytes(self.path_bytes,'little')
                self.seeks.append(self.dir_index)
                self.path_armed=False
                if self.dir_index>len(self.catalog):self.rc=0xe6
            elif v==0x23:
                assert not self.enabled
                if self.dir_index>=len(self.catalog):self.rc=0xd0
                else:
                    kind,name=self.catalog[self.dir_index];self.dir_index+=1
                    b=name.encode();self.reply.extend(bytes([len(b)+1,kind])+b)
            elif v==0x24:self.catalog=[]
            elif v==0x3d:
                assert self.path_armed and not self.owned
                assert int.from_bytes(self.args,'little')==1
                name=self.path_bytes.rstrip(b'\0').decode();self.loads.append(name)
                self.song=self.files[name];self.path_armed=False
                if (self.retry_changed and len(self.loads)==2) or len(self.loads)==self.changed_load:
                    self.song=self.song[:-1]+bytes([self.song[-1]^1])
                if self.open_fail_all or (self.open_fail_first and len(self.loads)==1):
                    self.rc=0xe7;return
                self.owned=True;self.opened=True;self.scanned=False
                self.size=len(self.song);self.staged=bytearray(self.song)
            return
        super().__setitem__(a,v)
class PickerMemory(PickerMixin,DirectMemory):pass
class PickerAuxMemory(PickerMixin,DirectAuxMemory):pass
base.Memory=PickerMemory
p=pathlib.Path(sys.argv[1]).read_bytes()
song=pathlib.Path(sys.argv[2]).read_bytes()
def run(keys,**kw):
    return base.run(p,song,direct=True,keys=tuple(ord(k)|128 if isinstance(k,str) else k for k in keys),**kw)
m=run(["S","4",0x8d,"D",0x8d,0x8d,"Q"])
assert m.loads==["ELYSIUM.NTP"]*2,m.loads
assert m.mli==[0x40,0x41,0x40,0x41,0x65],m.mli
assert not m.owned and not m.bound and not m.enabled and m.handler is None
assert m.dir_opens==[""],m.dir_opens
assert m.acks>0 and len(m.descriptors)>=6
assert m.via[0]["deadline"] is None and not m.via[0]["ifr"]&64
assert m.via[0]["latch"]==0x1234 and m.via[0]["ier"]==0x20 and m.via[0]["acr"]==5
assert not m.playback_reads
# Render the modeled ROM output, treating COUT form feed as screen clear.
def screens(m):
    out=[""]
    for pc,a in m.rom_output:
        if pc==0xfdda:out[-1]+=f"{a:02X}"
        elif a==0x8c:out.append("")
        else:out[-1]+=chr(a&127)
    return out
import re
def stats(screen):
    return re.findall(r"LAST TICK PEAK/LATE/SAT/MISS: ([0-9A-F]{2} [0-9A-F]{4} [0-9A-F]{2} [0-9A-F]{4})",screen)
persist=run(["S","4",0x8d,"D",0x8d,"D",0x8d,"U","Q"],bad_second=True)
assert persist.loads==["ELYSIUM.NTP","LIVININS.NTP"],persist.loads
visible=screens(persist)
seen=[v for screen in visible for v in stats(screen)]
assert len(seen)>=3 and len(set(seen))==1 and stats(visible[-1])==[seen[0]],visible
assert "LAST ERROR STAGE/RC:" in visible[-1],visible[-1]
print("PASS M7 A4R2: last tick summary survives screen clear, navigation and next-song format failure")
assert m.phases==[10,11,12,1,2,3]*2,m.phases
assert m.wave_checks and len(m.wave_checks)%2==0
assert m.wave_checks[:len(m.wave_checks)//2]==m.wave_checks[len(m.wave_checks)//2:]
j=run(["S","4",0x8d,"D","J","Q"])
assert j.loads==["ELYSIUM.NTP","LIVININS.NTP"],j.loads
assert j.mli==m.mli and j.descriptors==m.descriptors and j.acks==m.acks
s=run(["S","4",0x8d,"D","J","Q"],stop_first=True)
assert s.loads==["ELYSIUM.NTP"] and not s.owned
for opts in (dict(open_fail_first=True),dict(bad_first=True,abort_busy=3)):
    recovered=run(["S","4",0x8d,"D","J","Q"],**opts)
    assert recovered.loads==["ELYSIUM.NTP","LIVININS.NTP"],recovered.loads
    assert not recovered.owned and not recovered.bound and recovered.handler is None
    assert recovered.mli==[0x40,0x41,0x65],recovered.mli
    assert recovered.acks>0 and recovered.abort_retries==opts.get("abort_busy",0)
print("PASS jukebox skips open/format failure, retries explicit busy release, then plays next file")
# A6R6: stage $3e/F2 retries are independent of sample-copy retries.
# Every attempt releases the SDRAM snapshot before starting the same path again.
stage5=run(["S","4",0x8d,"D",0x8d,"Q"],stage_fail_on=range(1,6),abort_busy=3)
assert stage5.loads==["ELYSIUM.NTP"]*6 and stage5.stage_fails==5
assert stage5.commands.count(0x34)==9 and stage5.abort_retries==3
assert stage5.mli==[0x40,0x41,0x65] and stage5.acks>0
assert not stage5.owned and not stage5.bound and not stage5.enabled and stage5.handler is None
assert stage5.descriptors==m.descriptors[:len(stage5.descriptors)]
stage_screen="\n".join(screens(stage5))
assert all(f"STAGING RETRY {i}/5" in stage_screen for i in range(1,6)),stage_screen
assert "STAGING RETRY 6/5" not in stage_screen
stage6=run(["S","4",0x8d,"D",0x8d,"Q"],stage_fail_on=range(1,7))
assert stage6.loads==["ELYSIUM.NTP"]*6 and stage6.stage_fails==6
assert not stage6.writes and not stage6.vwrites and not stage6.descriptors
assert stage6.commands.count(0x34)==6 and not stage6.owned and stage6.handler is None
# Failed first track skips after six attempts; next gets its own full retry budget.
stage_juke=run(["S","4",0x8d,"D","J","Q"],stage_fail_on=range(1,12))
assert stage_juke.loads==["ELYSIUM.NTP"]*6+["LIVININS.NTP"]*6
assert stage_juke.stage_fails==11 and stage_juke.acks and stage_juke.mli==[0x40,0x41,0x65]
assert not stage_juke.owned and stage_juke.handler is None
# Ambiguous ACK never retries; Escape pending during a failed stage cancels
# only after release and does not consume the queued picker Q.
for opts in (dict(stage_fail_ack=True),dict(stage_cancel=True)):
    fail=run(["S","4",0x8d,"D",0x8d,"Q"],stage_fail_on=(1,),**opts)
    assert fail.loads==["ELYSIUM.NTP"] and fail.stage_fails==1
    assert not fail.writes and not fail.vwrites and not fail.owned and fail.handler is None
    assert "STAGING RETRY " not in "\n".join(screens(fail)) or not re.search(r"STAGING RETRY [1-5]/5","\n".join(screens(fail)))
print("PASS A6R6: five stage retries, sixth-attempt success/exhaustion, new song budget, safe release, ACK refusal and Escape")

# R4: FTP/storage pressure may reject every load. Reaching EOF must leave
# the player in the interactive picker, not automatically restart or hang.
all_failed=run(["S","4",0x8d,"D","J","Q"],open_fail_all=True)
assert all_failed.loads==["ELYSIUM.NTP","LIVININS.NTP"],all_failed.loads
assert not all_failed.owned and all_failed.handler is None and not all_failed.enabled
assert "LAST ERROR STAGE/RC:" in screens(all_failed)[-1],screens(all_failed)[-1]
assert "SKIP FAILED SONG. CHECK FTP GUARD." in "\n".join(screens(all_failed))
final_failed=run(["S","4",0x8d,"D","J","Q"],bad_second=True)
assert final_failed.loads==["ELYSIUM.NTP","LIVININS.NTP"]
assert "LAST ERROR STAGE/RC:" in screens(final_failed)[-1]
assert not final_failed.owned and final_failed.handler is None
# Exact page and multi-page exhaustion: all tracks attempted once, then
# restore a visible page (offset 0 or 12) and honor the user's Q.
for count in (12,24,25):
    exhausted=run(["S","4",0x8d,"J","Q"],flat_count=count,open_fail_all=True)
    assert exhausted.loads==[f"BAD{i:02d}.NTP" for i in range(count)],exhausted.loads
    assert "LAST ERROR STAGE/RC:" in screens(exhausted)[-1]
    assert exhausted.seeks[-1]==((count-1)//12)*12,exhausted.seeks
    assert not exhausted.owned and exhausted.handler is None
# Only acknowledged F0 may be retried after the bounded cleanup budget.
# Operator R retries the release, stops the playlist, then Q exits safely.
recovered=run(["S","4",0x8d,"D","J","R","Q"],bad_first=True,abort_busy=17)
assert recovered.loads==["ELYSIUM.NTP"],recovered.loads
assert recovered.abort_retries==17 and not recovered.owned and not recovered.bound
assert recovered.handler is None and not recovered.enabled
assert "R RETRY IF BUSY" in "\n".join(screens(recovered))
print("PASS M7 A6R4: all failed, final failed, exact page EOF, multi-page EOF and explicit busy-release recovery")
n=run(["S","4",0x8d,0x8d,0x8d,"B","Q"])
assert n.loads==["NTP/ALPHA#D50008"] and n.dir_opens==["","NTP",""]
assert not n.host_diag,n.host_diag
b=run(["S","4",0x8d,"D",0x8d,"Q"],bind_fail=True)
assert not b.owned and not b.writes and not b.vwrites
x=run(["S","4",0x8d,"D",0x8d,"Q"],bad_reply=True)
assert not x.owned and not x.writes and not x.vwrites
busy=run(["S","4",0x8d,"D",0x8d,"Q"],left_busy=True,right_busy=True)
assert not busy.owned and not busy.writes and not busy.vwrites
stale=run(["S","4",0x8d,"D",0x8d,"Q"],stale=True)
assert not stale.writes and not stale.vwrites and not stale.owned
t=run(["T","S","4",0x8d,"D",0x8d,"Q"],stale=True)
assert t.acks>0 and not t.owned
# Mutate loop content while preserving a valid source CRC in the model.
start=9+1+12+15*song[6]+1+1024
length=int.from_bytes(song[23:26],'little')
second=start+length
assert (second,280,1) in m.wave_checks,m.wave_checks
corrupt=bytearray(song);corrupt[second+20]=0
bad=base.run(p,bytes(corrupt),direct=True,keys=(0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
assert not bad.writes and not bad.vwrites and not bad.owned and not bad.bound
assert bad.phases==[10,11,12,1],bad.phases
# Exercise raw MOD panning, then documented discrete NTP channels.
# First and third notes use opposite physical HDMI sides. The note-less
# command persists until next trigger; never write a stale HALT mirror.
pattern=start-1024
def pan_song(raw):
    data=bytearray(song)
    # Track 1: note-trigger left, no-note right, next note right.
    data[pattern+6:pattern+8]=bytes((8,0))
    data[pattern+16+6:pattern+16+8]=bytes((8,128 if raw else 1))
    return bytes(data)
for raw in (True,False):
    pan=base.run(p,pan_song(raw),direct=True,keys=(0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
    starts=[v for r,v in pan.events if r==0xa3 and not v&1]
    assert pan.acks>0 and not pan.owned and len(starts)==2,starts
    assert starts[0]&16 and not starts[1]&16,starts
    assert pan.descriptors==m.descriptors[:len(pan.descriptors)]
print("PASS A4 8xx parser, persistent note-trigger panning and phase submarkers")
if song[6]==3:
    copied=run(["M","S","4",0x8d,"D",0x8d,"Q"])
    assert copied.copy_checks==[(len(song)-256,256,1024)],copied.copy_checks
    assert copied.wave==m.wave and copied.descriptors==m.descriptors[:len(copied.descriptors)]
    assert copied.phases==[10,11,12,1,2,3]
    failed=run(["M","S","4",0x8d,"D",0x8d,"Q"],copy_fail=True)
    assert not failed.owned and not failed.bound and not failed.enabled and not failed.acks
    assert failed.loads==["ELYSIUM.NTP"]*6 and len(failed.host_diag)==6,failed.loads
    assert failed.copy_checks and not failed.descriptors
    assert failed.host_diag and failed.host_diag[0][0]==7 and failed.host_diag[0][2:]==(0x48,0xf2),failed.host_diag
    assert failed.host_hw and len(failed.host_hw[0])==4,failed.host_hw
    assert not copied.host_diag,copied.host_diag
    recovered=run(["M","S","4",0x8d,"D","J","Q"],copy_fail_first=True,abort_busy=3)
    assert recovered.loads==["ELYSIUM.NTP","ELYSIUM.NTP","LIVININS.NTP"],recovered.loads
    assert not recovered.owned and not recovered.bound and recovered.handler is None
    assert recovered.host_diag[0][0]==7 and recovered.host_diag[0][2:]==(0x48,0xf2)
    assert recovered.abort_retries==3 and recovered.acks>0
    ambiguous=run(["M","S","4",0x8d,"D",0x8d,"Q"],copy_fail=True,copy_fail_ack=True)
    assert ambiguous.loads==["ELYSIUM.NTP"] and not ambiguous.owned and not ambiguous.bound and not ambiguous.acks
    changed=run(["M","S","4",0x8d,"D",0x8d,"Q"],copy_fail_first=True,retry_changed=True)
    assert changed.loads==["ELYSIUM.NTP"]*2 and len(changed.copy_checks)==1 and not changed.owned and not changed.bound and not changed.acks
    assert changed.mli==[0x40,0x41,0x65],changed.mli
    fifth=run(["M","S","4",0x8d,"D",0x8d,"Q"],copy_fail_loads=5)
    assert fifth.loads==["ELYSIUM.NTP"]*6 and fifth.acks>0,fifth.loads
    assert not fifth.owned and not fifth.bound and fifth.handler is None
    assert len(fifth.host_diag)==5,fifth.host_diag
    # Exhaust first song's budget; second song gets a fresh counter.
    # Five failed stages do not consume any of the five sample-copy retries.
    both=run(["M","S","4",0x8d,"D",0x8d,"Q"],stage_fail_on=range(1,6),copy_fail_on=range(6,11))
    assert both.loads==["ELYSIUM.NTP"]*11 and both.stage_fails==5
    assert len(both.copy_checks)==6 and both.acks
    assert both.wave==copied.wave and both.descriptors==copied.descriptors
    assert not both.owned and not both.bound and both.handler is None
    both_screen="\n".join(screens(both))
    assert all(f"COPY VERIFY FAILED. RESTAGING {i}/5" in both_screen for i in range(1,6))
    # A stage error between copy retries must not forget the validated CRC.
    identity=run(["M","S","4",0x8d,"D",0x8d,"Q"],copy_fail_first=True,stage_fail_on=(2,),changed_load=3)
    assert identity.loads==["ELYSIUM.NTP"]*3 and identity.stage_fails==1
    assert len(identity.copy_checks)==1 and not identity.descriptors and not identity.owned
    assert "RETRY SOURCE CHANGED" in "\n".join(screens(identity))
    print("PASS A6R6: independent copy budget and identity pin across intervening stage failure")
    skipped=run(["M","S","4",0x8d,"D","J","Q"],copy_fail_loads=6)
    assert skipped.loads==["ELYSIUM.NTP"]*6+["LIVININS.NTP"],skipped.loads
    assert skipped.acks>0 and not skipped.owned and not skipped.bound and skipped.handler is None
    print("PASS A6R4: five full restages, sixth attempt success or clean skip, ambiguous ACK no retry, changed source refusal")
    print("PASS A4 opt-in MCU resident copy and abort before timer on failed verification")
print("PASS M6D A3 MCU predicates, exact 24-bit loop extent and malformed sample refusal before DOC write")
print("PASS M6D A2 picker: immediate play, two consecutive leases/timer restores, folder navigation, sequential jukebox, ESC cancels, refused bind/short read/busy timer, explicit stale override")

# M7 A1: original resident-only 8-track fixture, 2KiB patterns,
# pattern break into second pattern and independent high-track effects.
def eight_fixture(version=2, patterns=2):
    tracks=8
    header=b'nfc!'+bytes((version,tracks,1,patterns,2 if patterns>1 else 1))
    if version==2:header+=b'\0'
    for t in range(tracks):
        header+=bytes((t&1,0x20+2*t,0x80+2*t)) if version==2 else bytes((t&1,)) if version==0 else bytes((t&1,0x20+2*t))
    if version==0:
        header+=bytes((5,0,1,48,0,4,0))
    else:
        header+=bytes((5,0,1,0,0,0,0,0,0,0,48,0,4,0))
        if version==2:header+=b'\0'
    header+=bytes((0,1)) if patterns>1 else b'\0'
    patt=bytearray(patterns*2048)
    def cell(p,r,t,n=0,i=0,e=0,x=0):
        at=p*2048+r*32+t*4
        patt[at:at+4]=bytes((n,i,e,x))
    for t in range(8):cell(0,0,t,25+t,1)
    cell(0,1,7,0,0,1,1)
    if patterns>1:
        cell(0,2,7,0,0,13,0)
        for t in range(8):cell(1,0,t,37+t,1)
        cell(1,2,7,0,0,15,0)
    else:cell(0,2,7,0,0,15,0)
    return header+patt+bytes([128,160,192,160,128,96,64,96])*32

if song[6]==3:
    for version in (0,1,2):
        eight=base.run(p,eight_fixture(version),direct=True,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
        assert eight.mli==[0x40,0x41,0x65],eight.mli
        assert not eight.owned and not eight.bound and eight.handler is None
        assert eight.copy_checks and eight.copy_checks[0][1:]==(256,1024),eight.copy_checks
        starts=[r-0xa0 for r,v in eight.events if 0xa0<=r<0xc0 and not v&1]
        assert set(range(0,16,2))<=set(starts),starts
        assert starts.count(14)>=2,starts
        assert not eight.host_diag,eight.host_diag
        assert all(v&1 for v in eight.reg[0xa0:0xc0])
    print("PASS M7 A1: v0/v1/v2 eight resident channels, high-track flow, MCU copy, cleanup")
    import importlib.util
    spec=importlib.util.spec_from_file_location("m7_fixture",pathlib.Path(__file__).resolve().parents[1]/"players/ntp8-6502/make_stream_fixture.py")
    gen=importlib.util.module_from_spec(spec);spec.loader.exec_module(gen)
    hybrid=base.run(p,gen.eight_a2_fixture(),direct=True,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
    assert hybrid.mli==[0x40,0x41,0x65],hybrid.mli
    assert {d[0] for d in hybrid.descriptors}==set(range(4)),hybrid.descriptors
    starts={r-0xa0 for r,v in hybrid.events if 0xa0<=r<0xc0 and not v&1}
    assert {1,3,5,7,8,10,12,14}<=starts,starts
    assert not hybrid.owned and not hybrid.bound and not hybrid.host_diag
    assert not any(r==0xe7 and v>=4 for r,v in hybrid.events)
    cached=base.run(p,gen.eight_a2_fixture(12,False),direct=True,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
    assert cached.mli==[0x40,0x41,0x65],cached.mli
    starts=[r-0xa0 for r,v in cached.events if 0xa0<=r<0xc0 and not v&1]
    assert starts.count(14)==13,starts
    assert not cached.owned and not cached.bound and not cached.host_diag
    for invalid in (gen.eight_a2_fixture(bad_high=True),):
        rejected=base.run(p,invalid,direct=True,keys=(0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
        assert not rejected.writes and not rejected.vwrites and not rejected.owned
    print("PASS M7 A2: eight-track hybrid, 12-pattern cache + revisit, no high descriptor alias, safe reject")

    full=base.run(p,gen.eight_a2_fixture(all_stream=True),direct=True,wide_stream=True,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
    assert full.mli==[0x40,0x41,0x65],full.mli
    assert {d[0] for d in full.descriptors}==set(range(8)),full.descriptors
    starts={r-0xa0 for r,v in full.events if 0xa0<=r<0xc0 and not v&1}
    assert set(range(1,16,2))<=starts,starts
    assert not full.owned and not full.bound and not full.enabled and not full.host_diag
    old=base.run(p,gen.eight_a2_fixture(all_stream=True),direct=True,keys=(0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
    assert not old.writes and not old.vwrites and not old.owned
    # Exercise upper descriptor clearing for mixed resident/streamed voices.
    mixed=base.run(p,gen.eight_a2_fixture(bad_high=True),direct=True,wide_stream=True,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
    assert {0,1,2,3,7}=={d[0] for d in mixed.descriptors},mixed.descriptors
    assert not mixed.owned and not mixed.bound and not mixed.host_diag
    print("PASS M7 A3: all eight native stream descriptors and legacy refusal")

    # M7 A4: cache refill while the DOC lease is active. All eight tracks
    # must be sequenced in all 12 patterns plus the revisit of pattern 0.
    for all_stream in (False,True):
        long_song=gen.eight_a2_fixture(12,True,all_stream=all_stream)
        long=base.run(p,long_song,direct=True,wide_stream=True,allow_live_read=True,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
        assert long.mli==[0x40,0x41,0x65],long.mli
        assert set(d[0] for d in long.descriptors)==set(range(8 if all_stream else 4)),long.descriptors
        assert len(long.live_source_reads)>=16,long.live_source_reads
        assert sum(d[0]==0 for d in long.descriptors)==13,long.descriptors
        assert not long.owned and not long.bound and not long.enabled and not long.host_diag
        assert long.handler is None
    fault=base.run(p,long_song,direct=True,wide_stream=True,allow_live_read=True,live_read_fail=True,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
    assert fault.live_source_reads and not fault.owned and not fault.bound and not fault.enabled and fault.handler is None
    # After abort the browser legitimately reopens its catalog. Verify
    # ordered unbind/abort immediately after the failing read diagnostics.
    i=fault.commands.index(0x3b)
    assert fault.commands[i:i+2]==[0x3b,0x34] and fault.commands[i-3:i]==[0x3f,0x4a,0x4b],fault.commands
    assert fault.host_diag and fault.host_hw
    # Old FPGA still refuses upper streamed tracks, even in cached score.
    old=base.run(p,long_song,direct=True,keys=(0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
    assert not old.writes and not old.vwrites and not old.owned
    print("PASS M7 A4: cached hybrid/full streams, live reads under lease, revisit, fail-closed on refill error")

    # A5: actual program handles modulo-eight collisions without replacing
    # the playing pattern; unique 9xx offsets verify order and cache identity.
    predictable=gen.eight_prefetch_fixture()
    pref=base.run(p,predictable,direct=True,wide_stream=True,allow_live_read=True,live_read_delay=3072,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
    expected_orders=(0,8,1,9,2,10,3,11,4,5,6,7,0)
    start=10+24+45+len(expected_orders)+12*2048
    assert [d[1] for d in pref.descriptors if d[0]==0]==[start+256*(n+1) for n in expected_orders],pref.descriptors
    assert len(pref.descriptors)==len(expected_orders)*8 and not pref.host_diag and not pref.owned and pref.handler is None
    counters=stats(screens(pref)[-1])[-1].split()
    print("A5 predictable cache counters:",counters)
    assert int(counters[3],16)<=1,counters
    assert int(counters[0],16)<=2 and int(counters[2],16)==0,counters
    assert pref.idle_reads, "no actual in-play reads"
    # An acknowledged failure during a speculative fill must halt, release
    # timer and lease, and never publish/use the partial pattern.
    badpf=base.run(p,predictable,direct=True,wide_stream=True,allow_live_read=True,idle_read_fail=True,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
    assert badpf.idle_reads and badpf.acks>0 and len(badpf.descriptors)==8
    assert badpf.host_diag and badpf.host_hw and not badpf.owned and not badpf.enabled and not badpf.bound and badpf.handler is None
    # A late Bxx replaces the predicted next-order target. Use a unique
    # start offset to prove that the selected order and content are correct.
    jump=bytearray(predictable)
    patbase=10+24+45+len(expected_orders)
    jump[patbase+7*32+7*4:patbase+7*32+7*4+4]=bytes((0,0,11,3))
    jump[10+24+45+len(expected_orders)-1]=7
    jumped=base.run(p,bytes(jump),direct=True,wide_stream=True,allow_live_read=True,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
    jump_orders=(0,)+expected_orders[3:-1]+(7,)
    assert [d[1] for d in jumped.descriptors if d[0]==0]==[start+256*(n+1) for n in jump_orders],jumped.descriptors
    assert not jumped.host_diag and not jumped.owned and jumped.handler is None
    print("PASS M7 A5: collision-heavy order, unique streamed offsets, bounded demand miss, clean playback")

    # A6: exact emitted per-track DOC frequency/gain values. Resident and
    # streamed cases must keep the same pitch/effect semantics.
    def freq(period):
        return (113500627+(1645*period)//2)//(1645*period)
    def freq_trace(m,osc):
        lo=[v for r,v in m.events if r==osc]
        hi=[v for r,v in m.events if r==osc+32]
        assert len(lo)==len(hi),(osc,lo,hi)
        return [a+256*b for a,b in zip(lo,hi) if a or b]
    def gain_trace(m,osc):
        return [v for r,v in m.events if r==osc+64 and v]
    def gain(vol):return min(64,max(0,vol))*180//64
    period=428
    sq=[15,15,15,15,-15]
    ramp=[0,3,7,11,-14]
    sine=[0,11,15,11,0]
    for streamed in (False,True):
        data=gen.eight_effect_fixture(streamed)
        fx=base.run(p,data,direct=True,wide_stream=True,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
        # All tracks are paired. Streamed pitch is emitted to both
        # registers by doc_write_pair; observe the base oscillator.
        for t,deltas in ((0,sq*2),(1,ramp*2),(2,sq+[-15,-15,-15,15,15]),(7,sine*2)):
            expected=[freq(period)]*(2 if streamed else 1)+[freq(period-d) for d in deltas]
            actual=freq_trace(fx,t*2)
            assert actual==expected,(streamed,t,expected,actual)
        for t,deltas in ((3,sq*2),(4,ramp*2)):
            actual=gain_trace(fx,t*2)
            expected=[gain(32)]*(2 if streamed else 1)+[gain(32+d) for d in deltas]
            assert actual==expected,(streamed,t,expected,actual)
        smooth=[period-4*i for i in range(1,16)]
        quant=[404]*6+[381]*4+smooth[10:]
        assert freq_trace(fx,10)==[freq(period)]*(2 if streamed else 1)+list(map(freq,quant)),freq_trace(fx,10)
        assert freq_trace(fx,12)==[freq(period)]*(2 if streamed else 1)+list(map(freq,smooth)),freq_trace(fx,12)
        assert not fx.host_diag and not fx.owned and not fx.bound and fx.handler is None
        starts=[r for r,v in fx.events if 0xa0<=r<0xb0 and not v&1]
        for t in (5,6):
            assert starts.count(0xa0+2*t+(1 if streamed else 0))==1,starts
        # Unsupported EF still fails closed before the first DOC write.
        bad=bytearray(data);off=10+24+15*bad[6]+1
        bad[off+32+2:off+32+4]=bytes((14,0xff))
        invalid=base.run(p,bytes(bad),direct=True,wide_stream=True,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,0x8d,0xd1))
        assert not invalid.writes and not invalid.vwrites and not invalid.owned
    print("PASS M7 A6: E3 tuned glissando preserves slide accumulator; E4/E7 square/ramp, phase memory, sine and EF refusal")

    # A6R1: the same actual binary must reach the mailbox at any configured
    # non-DOC slot. No reads/writes to unselected expansion device ranges.
    class RelocatedPicker(PickerMemory):
        def __init__(self,program,song,media_slot=2,bad_marker=False,**kw):
            super().__init__(program,song,**kw)
            self.media_base=0xc080+16*media_slot
            self.media_accesses=[]
            self.foreign_reads=[]
            self.foreign_writes=[]
            self.bad_marker=bad_marker
        def __getitem__(self,a):
            if self.media_base<=a<self.media_base+16:
                self.media_accesses.append(("r",a))
                if a==self.media_base+15 and self.bad_marker:return 0
                return super().__getitem__(0xc0b0+a-self.media_base)
            if 0xc090<=a<=0xc0ff and not 0xc0c0<=a<=0xc0cf:
                self.foreign_reads.append(a)
                return 0
            return super().__getitem__(a)
        def __setitem__(self,a,v):
            if self.media_base<=a<self.media_base+16:
                self.media_accesses.append(("w",a))
                return super().__setitem__(0xc0b0+a-self.media_base,v)
            if 0xc090<=a<=0xc0ff and not 0xc0c0<=a<=0xc0cf:
                self.foreign_writes.append((a,v))
                raise AssertionError(("foreign slot write",hex(a),v))
            return super().__setitem__(a,v)
    base.Memory=RelocatedPicker
    # Exercise every media slot except slot 4 (occupied by the selected DOC).
    for slot in (1,2,3,5,6,7):
        alt=run(["L",str(slot),"M","S","4",0x8d,"D",0x8d,"Q"],media_slot=slot,wide_stream=True)
        assert alt.loads==["ELYSIUM.NTP"] and alt.descriptors and alt.acks
        assert alt.copy_checks==copied.copy_checks and alt.descriptors==copied.descriptors
        assert alt.events==copied.events,(slot,len(alt.events),len(copied.events))
        assert not alt.owned and not alt.bound and alt.handler is None
        assert alt.media_accesses and not alt.foreign_reads and not alt.foreign_writes
    # Selection is repeatable before play, no operand keeps the old nibble.
    repatched=run(["L","7","L","2","M","S","4",0x8d,"D",0x8d,"Q"],media_slot=2,wide_stream=True)
    assert repatched.descriptors==copied.descriptors and not repatched.foreign_reads
    # Missing/wrong marker, same slot, or Escape before any selection:
    # never issue any mailbox commands or destructively touch DOC.
    for keys,kw in ((["L","2","S","4",0x8d,"Q"],{"bad_marker":True}),(["L","4","S","4",0x8d,"Q"],{}),([0x9b],{})):
        denied=run(keys,media_slot=2,**kw)
        assert not denied.commands and not denied.writes and not denied.vwrites
        assert not any(op=="w" for op,_ in denied.media_accesses)
    # A6R5: every option is independent; only RETURN validates/opens.
    # Re-edit a slot, cancel numeric prompt, flip both toggles, then quit.
    edits=run(["S","7","L","2","M","M","T","T","S",0x9b,"S","4","Q"],media_slot=2)
    assert not edits.commands and not edits.media_accesses and not edits.foreign_reads
    assert not edits.writes and not edits.vwrites and not edits.loads
    assert "L MEDIA=2 S DOC=4 M MCU COPY=N" in "\n".join(screens(edits))
    # Wrong or bare digit must not launch or overwrite another setting.
    edits=run(["S","8","L","0","4","Q"],media_slot=2)
    assert not edits.commands and not edits.media_accesses and not edits.foreign_reads
    # Slot order is arbitrary and changing M twice returns to host upload.
    host=run(["s","4","m","m","l","2",0x8d,"D",0x8d,"Q"],media_slot=2,wide_stream=True)
    assert host.loads==["ELYSIUM.NTP"] and not host.copy_checks and host.events==copied.events
    assert not host.foreign_reads and not host.foreign_writes
    enabled=run(["S","4","L","2","M",0x8d,"D",0x8d,"Q"],media_slot=2,wide_stream=True)
    assert enabled.copy_checks==copied.copy_checks and enabled.events==copied.events
    assert not enabled.foreign_reads and not enabled.foreign_writes
    # Same-slot validation is recoverable without relaunch or toggling M.
    corrected=run(["M","L","4",0x8d,"L","2",0x8d,"D",0x8d,"Q"],media_slot=2,wide_stream=True)
    assert corrected.copy_checks==copied.copy_checks and corrected.events==copied.events
    assert "SLOTS MUST DIFFER." in "\n".join(screens(corrected))
    assert not corrected.foreign_reads and not corrected.foreign_writes
    base.Memory=PickerMemory
    print("PASS A6R5 setup: independent options, lowercase, toggle, cancel, explicit continue, same-slot recovery")
    print("PASS M7 A6R1: six relocated mailbox slots, repatching, strict no-write refusal, exact audio/lease regression")

    # A6R2: relocated slot 2, no AUX, sixteen 1KiB cache slots.
    # Distinct descriptors and resident pitch traces cover every order,
    # including modulo-16 collisions, slot 15 and revisits after eviction.
    orders=(0,16,1,17,15,19,2,18,3,4,5,6,7,8,9,10,11,12,13,14,0,15)
    four=gen.four_prefetch_fixture()
    base.Memory=RelocatedPicker
    def four_run(data,**kw):
        return base.run(p,data,direct=True,media_slot=2,allow_live_read=True,
                        keys=(0xcc,0xb2,0xcd,0xd3,0xb4,0x8d,0xc4,0x8d,0xd1),**kw)
    good=four_run(four,live_read_delay=3072)
    sample_base=10+12+30+len(orders)+20*1024
    assert [d[1] for d in good.descriptors if d[0]==0]==[sample_base+256*(n+1) for n in orders],good.descriptors
    assert good.idle_reads and good.handler is None and not good.owned and not good.bound and not good.enabled
    assert not good.host_diag and not good.foreign_reads and not good.foreign_writes
    assert good.mli==[0x40,0x41,0x65],good.mli
    counters=stats(screens(good)[-1])[-1].split()
    print("A6R2 four-track cache counters:",counters)
    assert int(counters[3],16)<=1 and int(counters[0],16)<=2 and int(counters[2],16)==0,counters
    resident4=four_run(gen.four_prefetch_fixture(False))
    periods=[428,404,381,360,339,320,302,285,269,254,240,226,214,202,190,180,170,160,151,143]
    assert freq_trace(resident4,0)==[freq(periods[n]) for n in orders],freq_trace(resident4,0)
    assert resident4.mli==[0x40,0x41,0x65] and not resident4.host_diag and not resident4.owned and resident4.handler is None
    failed4=four_run(four,idle_read_fail=True)
    assert failed4.idle_reads and failed4.host_diag and len(failed4.descriptors)==1
    assert not failed4.owned and not failed4.bound and not failed4.enabled and failed4.handler is None
    # Explicit late Bxx redirect invalidates speculative target.
    jump4=bytearray(four)
    order_base=10+12+30
    patbase=order_base+len(orders)
    jump4[patbase+3*16+12:patbase+3*16+16]=bytes((0,0,11,3))
    jump4[order_base+20]=8 # avoid repeating Bxx on revisit of p0
    jumped4=four_run(bytes(jump4))
    expected=(0,)+orders[3:20]+(8,15)
    assert [d[1] for d in jumped4.descriptors if d[0]==0]==[sample_base+256*(n+1) for n in expected],jumped4.descriptors
    assert not jumped4.host_diag and not jumped4.owned and jumped4.handler is None
    base.Memory=PickerMemory
    print("PASS M7 A6R2: four-track 20-pattern resident/streamed cache, slot 15, redirected prefetch, idle-fault cleanup, slot 2 relocation, no AUX")

    # A6R3: finite E6x loop, repeated pattern at different order positions,
    # forward Bxx, backward Bxx to previously unvisited row zero, then
    # D00 reentry into a visited order. J must advance; R/RETURN must not.
    def looping_fixture(tracks,patterns):
        orders=(0,1,0,2,3)
        header=b'nfc!'+bytes((2,tracks,1,patterns,len(orders),0))
        header+=b''.join(bytes((t&1,0x20+2*t,0x80+2*t)) for t in range(tracks))
        header+=bytes((5,0,1,0,0,0,0,0,0,0,48,0,4,0,0))
        header+=bytes(orders)
        row=tracks*4;pattern=row*64
        cells=bytearray(patterns*pattern)
        def cell(p,r,t,n=0,i=0,e=0,x=0):
            at=p*pattern+r*row+t*4
            cells[at:at+4]=bytes((n,i,e,x))
        cell(0,0,0,25,1)
        cell(0,1,0,26,1)
        cell(0,1,tracks-1,e=14,x=0x60)
        cell(0,2,tracks-1,e=14,x=0x62)
        cell(0,3,tracks-1,e=13,x=0)
        cell(1,0,0,30,1)
        cell(1,1,tracks-1,e=11,x=3)
        cell(2,0,0,32,1)
        cell(2,1,tracks-1,e=11,x=2)
        cell(3,0,tracks-1,e=15,x=0)
        return header+cells+bytes([128,160,192,160,128,96,64,96])*32

    expected=[freq(n) for n in (428,404,404,404,320,285,428,404,404,404)]
    # Track-0 base oscillator starts once per note. Capture exact pitch
    # sequence, rather than counting pattern IDs or total duration.
    for tracks,patterns in ((4,4),(4,20),(8,4),(8,12)):
        data=looping_fixture(tracks,patterns)
        once=base.run(p,data,direct=True,wide_stream=True,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,0xca,0xd1))
        assert once.loads==["ELYSIUM.NTP","LIVININS.NTP"],once.loads
        assert freq_trace(once,0)==expected*2,(tracks,patterns,freq_trace(once,0),expected)
        assert once.mli==[0x40,0x41,0x40,0x41,0x65] and not once.host_diag
        assert not once.owned and not once.bound and once.handler is None

    class LoopControl(PickerMemory):
        def __init__(self,*a,repeat=False,**kw):
            super().__init__(*a,**kw)
            self.repeat=repeat;self.injected=0;self.key_pending=False
            self.event_index=0;self.starts=0
        def __getitem__(self,a):
            if a==0xc000 and self.handler is not None:
                # Wait beyond first-pass boundary. Then N for first R
                # song, S for second (or single RETURN song).
                if self.event_index!=len(self.events):
                    self.starts+=sum(r==0xa0 and not v&1 for r,v in self.events[self.event_index:])
                    self.event_index=len(self.events)
                if self.starts>=11*(self.injected+1):
                    self.key_pending=True
                    return 0xce if self.repeat and not self.injected else 0xd3
            if a==0xc010 and self.handler is not None and self.key_pending:
                self.injected+=1;self.key_pending=False
            return super().__getitem__(a)
    base.Memory=LoopControl
    for repeat,keycode in ((True,0xd2),(False,0x8d)):
        keep=base.run(p,looping_fixture(4,4),direct=True,repeat=repeat,keys=(0xcd,0xd3,0xb4,0x8d,0xc4,keycode,0xd1))
        assert keep.loads==(["ELYSIUM.NTP","LIVININS.NTP"] if repeat else ["ELYSIUM.NTP"]),keep.loads
        assert keep.injected==(2 if repeat else 1)
        assert freq_trace(keep,0)[:len(expected)]==expected
        assert len(freq_trace(keep,0))>len(expected)
        assert not keep.owned and not keep.bound and keep.handler is None
    base.Memory=PickerMemory
    print("PASS M7 A6R3: once jukebox across both channel counts/cache paths, E6x and repeated patterns, forward/backward first visit, repeat/RETURN manual controls")
