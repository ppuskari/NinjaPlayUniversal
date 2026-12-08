"""Compare every musical DOC write per oscillator against native C engine."""
import sys,subprocess,pathlib
from test_ntp8_file import run
def main():
    program=pathlib.Path(sys.argv[1]).read_bytes()
    song=pathlib.Path(sys.argv[2]).read_bytes()
    retarget=pathlib.Path(sys.argv[2]).name in ('RETARGET.NTP','V2PAIR.NTP')
    m=run(program,song,direct=retarget,assist=retarget)
    ref=subprocess.run([sys.argv[3],sys.argv[2]],text=True,capture_output=True,check=True)
    c=[tuple(map(int,l.split())) for l in ref.stdout.splitlines()]
    # ignore timer oscillator and initial/final global HALT outside music.
    # Per-oscillator sequence avoids cross-track setup ordering differences.
    for osc in range(8):
        a=[(r,v) for r,v in m.events if r<224 and r%32==osc]
        b=[(r,v) for r,v in c if r<224 and r%32==osc]
        assert a==b,(osc,len(a),len(b),next(((i,x,y) for i,(x,y) in enumerate(zip(a,b)) if x!=y),None))
    v=song[4];pos=9
    if v==2:pos+=1+song[pos]
    pos+=song[5]*(1+bool(v)+(v==2))
    lengths=[];pages=[]
    for i in range(song[6]):
        lengths.append(int.from_bytes(song[pos+1:pos+(4 if v else 3)],'little'))
        pages.append(song[pos+(12 if v else 5)]*256)
        pos+=14 if v else 7
        if v==2:pos+=1+song[pos]
    start=len(song)-sum(lengths)
    for i,n in enumerate(lengths):
        page=pages[i]
        assert m.wave[page:page+n]==song[start:start+n],(i,page,n)
        start+=n
    if pathlib.Path(sys.argv[2]).name in ('MULTI.NTP','SINE.NTP','SIZED.NTP','PAIRED.NTP','PACKED.NTP','LARGE.NTP','V1SIZED.NTP','V2SIZED.NTP'):
        d=run(program,song,direct=True)
        assert d.events==m.events and d.direct_reads==sum(lengths),(d.direct_reads,len(d.events),len(m.events),d.ptr,d.direct_result)
        assert d.wave==m.wave
        failed=run(program,song,direct=True,bad_readback=True)
        assert failed.direct_reads==1 and not any(160<=r<192 and not v&1 for r,v in failed.events)
        print('Direct physical-readback model: success and fail-closed mismatch PASS')
    if pathlib.Path(sys.argv[2]).name=='PAIRED.NTP':
        assert any(r==0xa1 and v==0x11 for r,v in m.events)
        assert any(r==0xa3 and v==7 for r,v in m.events)
        assert any(r==0xa2 and v==6 for r,v in m.events)
        # A sustain record is not a playable instrument; nonideal type-3
        # needs hardware end-event visibility and is explicitly rejected.
        for off,val in [(13+7,3),(13+14,7),(13+28,2),(13+7+6,0x80)]:
            bad=bytearray(song);bad[off]=val
            rejected=run(program,bytes(bad))
            assert not rejected.writes and not rejected.vwrites,(off,val)
    if pathlib.Path(sys.argv[2]).name=='PACKED.NTP':
        assert song[6]==31
        assert any(r==0x80 and v==song[18+7*30] for r,v in m.events)
        for off,val in [(18+7,0),(6,32),(18+7,1)]:
            bad=bytearray(song);bad[off]=val
            rejected=run(program,bytes(bad))
            assert not rejected.writes and not rejected.vwrites,(off,val)
        bad=bytearray(song);bad[len(song)-sum(lengths)+lengths[0]-1]=128
        rejected=run(program,bytes(bad))
        assert not rejected.writes and not rejected.vwrites
    if pathlib.Path(sys.argv[2]).name=='LARGE.NTP':
        assert len(song)>0x6000 and lengths[0]==32768
        from test_ntp8_file import expected_mli
        assert d.mli==expected_mli(song)
        rejected=run(program,song,direct=True,fail='upload_short')
        assert not any(160<=r<192 and not v&1 for r,v in rejected.events)
        assert not rejected.opened and rejected.handler is None
        print('Large staged file, 32 KiB physical waveform and post-consent short-read cleanup PASS')
    if retarget:
        assert m.assist_commands==[4,8] and not m.assist_enabled
        assert m.direct_reads==sum(lengths)
        assert any(r==0xa0 and v==0x1e for r,v in m.events)
        assert any(r==0xa1 and v==0x17 for r,v in m.events)
        assert any(r==0xa2 and v==0x0e for r,v in m.events)
        refused=run(program,song,direct=True)
        assert not refused.writes and not refused.vwrites
        assert not refused.opened and refused.handler is None
        failed=run(program,song,direct=True,assist=True,assist_fail=True)
        assert failed.assist_commands==[4,8] and not failed.assist_enabled
        assert not any(160<=r<192 and not v&1 for r,v in failed.events)
        print('A2 capability negotiation, type2/3 and type6/3 register sequence, explicit disable and fail-closed gate PASS')
    if pathlib.Path(sys.argv[2]).name=='CACHE.NTP':
        assert song[7]==65
        assert len(m.pattern_reads)==65+4,m.pattern_reads
        assert len(m.playback_reads)==4,m.playback_reads
        assert max(m.playback_reads)>65535
        assert not m.opened and m.handler is None
        broken=bytearray(song);broken[pos+song[8]+64*1024+1]=255
        rejected=run(program,bytes(broken))
        assert not rejected.writes and not rejected.vwrites
        failed=run(program,song,fail='cache_short')
        assert failed.playback_reads and not failed.opened and failed.handler is None
        print('65-pattern cache: preflight, high-offset seek, collision reload, short-read stop PASS')
    extra=4 if pathlib.Path(sys.argv[2]).name=='EXTENDED.NTP' else 0
    assert m.acks==int(ref.stderr.strip())+extra,(m.acks,ref.stderr)
    assert m.t1_events==m.acks+1
    if pathlib.Path(sys.argv[2]).name=='EXTENDED.NTP':
        expected=[(2557500+b//2)//b-2 for b in (64,150,100)]
        writes=m.vwrites
        actual=[writes[i][2]|(writes[i+1][2]<<8) for i in range(len(writes)-1) if writes[i][1]==4 and writes[i+1][1]==5]
        assert actual==[0x4fea,*expected,0x20],actual
        print('Variable tempo latch writes and clean final expiration PASS')
    print("Exact per-oscillator register trace against native C engine PASS")
if __name__=="__main__":main()
