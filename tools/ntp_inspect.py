#!/usr/bin/env python3
"""Bounded structural inspection of NTP v0-v2; no playback semantics."""
import argparse
import json
from pathlib import Path


def parse(data):
    pos = 0
    def take(n):
        nonlocal pos
        if n < 0 or n > len(data)-pos:
            raise ValueError(f'truncated at offset {pos}: need {n} bytes')
        result = data[pos:pos+n]
        pos += n
        return result
    def integer(n=1):
        return int.from_bytes(take(n), 'little')
    def name():
        return take(integer()).decode('latin-1')
    if take(4) != b'nfc!':
        raise ValueError('not an NTP module')
    version, tracks, instruments, patterns, orders = take(5)
    if version > 2 or not 1 <= tracks <= 31 or not all((instruments, patterns, orders)):
        raise ValueError('invalid NTP header')
    title = name() if version == 2 else None
    track_info = []
    for _ in range(tracks):
        channel = integer()
        page = integer() if version else None
        osc = integer() if version == 2 else None
        track_info.append(dict(channel=channel, stream_page=page,
                               oscillator=None if osc is None else osc & 31,
                               oscillator_count=None if osc is None else 1 + (osc >> 7)))
    ins = []
    for _ in range(instruments):
        kind = integer()
        length = integer(3 if version else 2)
        repeat = integer(3) if version else None
        repeat_length = integer(3) if version else None
        volume, finetune, page, size = take(4)
        ins.append(dict(type=kind, streamed=bool(kind & 8), length=length,
                        repeat_position=repeat, repeat_length=repeat_length,
                        volume=volume, finetune_raw=finetune, doc_page=page,
                        doc_size=size, name=name() if version == 2 else None))
    order = list(take(orders))
    if any(p >= patterns for p in order):
        raise ValueError('pattern order out of range')
    pattern_offset = pos
    take(patterns * tracks * 64 * 4)
    sample_offset = pos
    for i in ins:
        i['offset'] = pos
        take(i['length'])
    return dict(version=version, title=title, tracks=track_info, instruments=ins,
                patterns=patterns, order=order, pattern_offset=pattern_offset,
                sample_offset=sample_offset, sample_bytes=pos-sample_offset,
                trailing_bytes=len(data)-pos)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(parse(args.file.read_bytes()), indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(1, f'{exc}\n')

if __name__ == '__main__':
    main()
