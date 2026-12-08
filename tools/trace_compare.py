#!/usr/bin/env python3
"""Compare logical DOC event streams. Exit 0 match, 1 mismatch, 2 invalid input."""
import argparse
import itertools
import json
import sys

KEYS = {'cycle', 'op', 'space', 'addr', 'value'}

def events(stream):
    previous = -1
    for lineno, line in enumerate(stream, 1):
        try:
            event = json.loads(line)
            if not isinstance(event, dict) or set(event) != KEYS:
                raise ValueError('wrong event fields')
            c, a, v = (event[k] for k in ('cycle', 'addr', 'value'))
            if any(type(n) is not int for n in (c, a, v)):
                raise ValueError('non-integer numeric field')
            if not (0 <= c <= 2**64-1 and c >= previous and 0 <= v <= 255):
                raise ValueError('invalid cycle or value')
            if event['op'] not in ('R', 'W') or event['space'] not in ('reg', 'wave'):
                raise ValueError('invalid operation or space')
            if not 0 <= a <= (255 if event['space'] == 'reg' else 65535):
                raise ValueError('invalid address')
        except (ValueError, TypeError) as exc:
            raise ValueError(f'line {lineno}: {exc}') from exc
        previous = c
        yield event

def compare(left, right, tolerance=0, ignore_cycle=False):
    if tolerance < 0:
        raise ValueError('negative tolerance')
    first = None
    count = 0
    for index, (a, b) in enumerate(itertools.zip_longest(events(left), events(right)), 1):
        count = index
        same = a is not None and b is not None and all(a[k] == b[k] for k in KEYS - {'cycle'})
        if same and not ignore_cycle:
            same = abs(a['cycle'] - b['cycle']) <= tolerance
        if not same and first is None:
            first = {'event': index, 'expected': a, 'actual': b}
    if count == 0:
        raise ValueError('empty traces cannot establish a match')
    return {'match': first is None, 'events_compared': count, 'first_difference': first}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('expected')
    parser.add_argument('actual')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--cycle-tolerance', type=int, default=0)
    group.add_argument('--ignore-cycle', action='store_true')
    args = parser.parse_args()
    try:
        with open(args.expected, encoding='utf-8') as a, open(args.actual, encoding='utf-8') as b:
            result = compare(a, b, args.cycle_tolerance, args.ignore_cycle)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result['match'] else 1

if __name__ == '__main__':
    sys.exit(main())
