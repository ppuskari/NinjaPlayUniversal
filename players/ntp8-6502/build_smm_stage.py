from pathlib import Path
import subprocess,sys
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
src=Path(__file__).resolve().parent
t=[]
for i in range(256):
    c=i
    for j in range(8):c=(c>>1)^(0xedb88320 if c&1 else 0)
    t.append(c)
(out/"smm_crc.inc").write_text("".join(f"crc_t{k}:\n"+ "\n".join(".byte "+",".join(f"${(v>>(8*k))&255:02x}" for v in t[i:i+16]) for i in range(0,256,16))+"\n" for k in range(4)))
(out/"smm.cfg").write_text('MEMORY { RAM: start=$2000,size=$4000,file=%O; }\nSEGMENTS { CODE: load=RAM,type=rw; }\n')
subprocess.run(["ca65","-I",str(out),str(src/"smm_stage.s"),"-o",str(out/"smm.o")],check=True)
subprocess.run(["ld65","-C",str(out/"smm.cfg"),str(out/"smm.o"),"-o",str(out/"NTP.STAGE.SYSTEM"),"-m",str(out/"smm.map")],check=True)

subprocess.run(["ca65",str(src/"aux_test.s"),"-o",str(out/"aux.o")],check=True)
subprocess.run(["ld65","-C",str(out/"smm.cfg"),str(out/"aux.o"),"-o",str(out/"AUXTEST.SYSTEM"),"-m",str(out/"aux.map")],check=True)
