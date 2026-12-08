import io
import json
import pathlib
import subprocess
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
from trace_compare import compare

EXE = sys.argv.pop(1)
GOLD = [dict(cycle=c, op=o, space=s, addr=a, value=v) for c,o,s,a,v in [
    (0,'W','wave',65535,128),(10,'W','reg',0,42),
    (10,'R','reg',0,42),(11,'R','wave',65535,128)]]
def stream(es):
    return io.StringIO(''.join(json.dumps(e)+'\n' for e in es))
class TraceTests(unittest.TestCase):
    def test_c_capture(self):
        capture = subprocess.check_output([EXE], text=True)
        self.assertTrue(compare(stream(GOLD), io.StringIO(capture))['match'])
    def test_mismatch(self):
        other = [dict(e) for e in GOLD]; other[1]['value'] = 43
        self.assertEqual(compare(stream(GOLD), stream(other))['first_difference']['event'], 2)
    def test_length(self):
        self.assertFalse(compare(stream(GOLD), stream(GOLD[:-1]))['match'])
    def test_timing(self):
        other = [dict(e, cycle=e['cycle']+3) for e in GOLD]
        self.assertFalse(compare(stream(GOLD), stream(other))['match'])
        self.assertTrue(compare(stream(GOLD), stream(other), 3)['match'])
        self.assertTrue(compare(stream(GOLD), stream(other), ignore_cycle=True)['match'])
    def test_invalid(self):
        for other in ([], [dict(GOLD[0], value=256)], [GOLD[1], GOLD[0]], [dict(GOLD[0], addr=-1)]):
            with self.subTest(other=other):
                with self.assertRaises(ValueError):
                    compare(stream(other), stream(other))
if __name__ == '__main__': unittest.main()
