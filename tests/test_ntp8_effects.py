"""Compare every musical DOC write per oscillator against native C engine."""
import sys,subprocess,pathlib
from test_ntp8_file import run
def main():
    program=pathlib.Path(sys.argv[1]).read_bytes()
    song=pathlib.Path(sys.argv[2]).read_bytes()
    m=run(program,song)
    c=[tuple(map(int,l.split())) for l in subprocess.check_output([sys.argv[3],sys.argv[2]],text=True).splitlines()]
    # ignore timer oscillator and initial/final global HALT outside music.
    # Per-oscillator sequence avoids cross-track setup ordering differences.
    for osc in range(8):
        a=[(r,v) for r,v in m.events if r<224 and r%32==osc]
        b=[(r,v) for r,v in c if r<224 and r%32==osc]
        assert a==b,(osc,len(a),len(b),next(((i,x,y) for i,(x,y) in enumerate(zip(a,b)) if x!=y),None))
    assert m.wave[song[18]*256:(song[18]+1)*256]==song[-256:]
    stop_row=next(i for i in range(64) if song[21+i*16+2:21+i*16+4]==bytes((15,0)))
    assert m.acks==1+6*stop_row,m.acks
    print("Exact per-oscillator register trace against native C engine PASS")
if __name__=="__main__":main()
