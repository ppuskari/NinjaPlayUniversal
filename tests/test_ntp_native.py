import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from ntp_inspect import parse
from test_ntp_inspect import fixture

EXE = sys.argv.pop(1)

def fnv(data):
    h = 2166136261
    for b in data:
        h = ((h ^ b) * 16777619) & 0xffffffff
    return h

def expected(data):
    d = parse(data)
    def hx(s): return (s or '').encode('latin-1').hex()
    result = [f"H {d['version']} {len(d['tracks'])} {len(d['instruments'])} {d['patterns']} {len(d['order'])} {d['pattern_offset']} {hx(d['title'])}"]
    for i,t in enumerate(d['tracks']):
        result.append(f"T {t['channel']} {t['stream_page'] or 0} {2*i if t['oscillator'] is None else t['oscillator']} {t['oscillator_count'] or 2}")
    ram = bytearray(65536)
    for i in d['instruments']:
        payload = data[i['offset']:i['offset']+i['length']]
        raw=i['finetune_raw']; signed=(raw&15)-(16 if raw&8 else 0)
        result.append('I '+' '.join(map(str,[i['type'],i['length'],i['repeat_position'] or 0,i['repeat_length'] or 0,i['volume'],raw,signed,i['doc_page'],i['doc_size'],i['offset'],fnv(payload)]))+' '+hx(i['name']))
        if not i['streamed']:
            off=i['doc_page']*256; ram[off:off+len(payload)] = payload
    result += ['O '+bytes(d['order']).hex(), 'P '+str(fnv(data[d['pattern_offset']:d['sample_offset']])), 'D '+str(fnv(ram))]
    return '\n'.join(result)+'\n'

class NativeTests(unittest.TestCase):
    def check_file(self, data, valid=True):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.ntp'; p.write_bytes(data)
            r=subprocess.run([EXE,str(p)],capture_output=True,text=True)
        if valid:
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(r.stdout,expected(data))
        else: self.assertEqual(r.returncode,1,r.stderr)
    def test_versions(self):
        for v in range(3): self.check_file(fixture(v))
    def test_truncation(self):
        for v in range(3):
            data=fixture(v)
            for n in range(len(data)):
                self.check_file(data[:n],False)
    def test_bad_fields(self):
        original=fixture(2)
        for index,value in [(0,0),(4,3),(5,0),(6,0),(7,0),(8,0),(14,8),(16,31),(17,16),(18,255),(19,255),(20,255),(27,65),(29,255),(parse(original)['pattern_offset']-1,1)]:
            b=bytearray(original); b[index]=value
            # page FF with 256 bytes is valid; force length 257 instead
            if index==29: b[18]=1
            self.check_file(b,False)
        self.check_file(original+b'X',False)
    def test_streamed(self):
        b=bytearray(fixture(2)); b[17]=13; b[18:21]=(66000).to_bytes(3,'little'); b.extend(bytes(66000-256)); self.check_file(b)
    def test_finetune(self):
        for raw in range(16):
            b=bytearray(fixture(2)); b[28]=raw; self.check_file(b)
    def test_corpus(self):
        folder=os.environ.get('NPU_NTP_CORPUS')
        if not folder: self.skipTest('private corpus not supplied')
        paths=sorted(Path(folder).glob('*.[nN][tT][pP]'))
        self.assertGreaterEqual(len(paths),10)
        for p in paths:
            with self.subTest(file=p.name): self.check_file(p.read_bytes())

if __name__=='__main__': unittest.main()
