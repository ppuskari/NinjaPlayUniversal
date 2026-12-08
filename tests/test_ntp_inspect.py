import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from ntp_inspect import parse


def fixture(version):
    header = b'nfc!' + bytes([version, 1, 1, 1, 1])
    if version == 2: header += b'\x04TEST'
    track = bytes([1]) + (bytes([0]) if version else b'') + (bytes([0]) if version == 2 else b'')
    instrument = bytes([5]) + (256).to_bytes(3 if version else 2, 'little')
    if version: instrument += bytes(3) + (256).to_bytes(3, 'little')
    instrument += bytes([64, 0, 0, 0])
    if version == 2: instrument += b'\x04TONE'
    return header + track + instrument + b'\x00' + bytes([1, 1, 0, 0]) + bytes(63*4) + bytes([128])*256


class NTPTests(unittest.TestCase):
    def test_versions(self):
        for v in range(3):
            with self.subTest(v=v):
                data = fixture(v)
                result = parse(data)
                self.assertEqual(result['version'], v)
                self.assertEqual(result['sample_offset'], len(data)-256)
                self.assertEqual(result['sample_bytes'], 256)
                self.assertEqual(result['trailing_bytes'], 0)
                self.assertEqual(result['title'], 'TEST' if v == 2 else None)
    def test_truncation(self):
        for v in range(3):
            data = fixture(v)
            for n in range(len(data)):
                with self.assertRaises(ValueError): parse(data[:n])
    def test_invalid(self):
        data = bytearray(fixture(2))
        data[4] = 3
        with self.assertRaises(ValueError): parse(data)
        data = bytearray(fixture(2))
        data[parse(data)['pattern_offset']-1] = 1
        with self.assertRaises(ValueError): parse(data)
    def test_trailing(self):
        self.assertEqual(parse(fixture(2)+b'X')['trailing_bytes'], 1)

if __name__ == '__main__': unittest.main()
