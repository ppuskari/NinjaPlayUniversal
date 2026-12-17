#!/usr/bin/env python3
"""Exercise the actual NTP overlay against the existing MCU/DOC/IRQ model."""
import ast, pathlib, sys
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests'))
import test_ntp8_file as base
# The older picker regression is executable at top level; reuse only the
# imports and hardware model definitions, not its standalone setup tests.
source=ROOT/'tests/test_ntp8_picker.py'
tree=ast.parse(source.read_text(),filename=str(source))
nodes=[]
for node in tree.body:
    if isinstance(node,ast.Assign):break
    nodes.append(node)
ns={}
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),'exec'),ns)
class OverlayMemory(ns['PickerMemory']):
    def __init__(self,program,song,**kw):
        super().__init__(program,song,**kw)
        # Resident config contract. Return vector performs simulated MLI QUIT
        # so the existing cycle-accurate-enough test can check engine cleanup.
        self.ram[0x0800:0x0803]=bytes([0x4c,0x10,0x08])
        self.ram[0x0803:0x0809]=bytes([3,4,1,0,0,0])
        self.ram[0x0810:0x0816]=bytes([0x20,0,0xbf,0x65,0x20,0x08])
        self.ram[0x0820:0x0827]=bytes([4,0,0,0,0,0,0])
        self.ram[0xbf59]=255
        self.ram[0xbf5a]=0xf0
base.Memory=OverlayMemory
p=pathlib.Path(sys.argv[1]).read_bytes()
song=pathlib.Path(sys.argv[2]).read_bytes()
m=base.run(p,song,direct=True,keys=(0xc4,0x8d,0xd1),stage_fail_on=(1,),copy_fail_on=(2,))
assert m.loads==['ELYSIUM.NTP']*3 and m.stage_fails==1,m.loads
assert m.acks and m.descriptors and len(m.copy_checks)>=2
assert not m.owned and not m.bound and not m.enabled and m.handler is None
assert m.via[0]['deadline'] is None and not m.via[0]['ifr']&64
assert m.ram[0xbf59]==255 and m.ram[0xbf5a]==0xf0
assert m.mli==[0x40,0x41,0x40,0x41,0x65] or m.mli==[0x40,0x41,0x65],m.mli
print('PASS NTP overlay actual playback, staging/copy recovery, clean DOC/IRQ release and resident-memory preservation')
