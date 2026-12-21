"""Two synthetic acceptance checks. Python 3.10+ and the standard library only."""
import argparse
import csv
import json
from collections import Counter
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
REQUIRED = ('G0', 'G1', 'G2', 'G3')
SWITCH = 'SW0'
RUNS = ('A1', 'B1', 'B2', 'A2')


def read_csv(path, columns):
    with path.open(encoding='utf-8', newline='') as stream:
        rows = csv.reader(stream, strict=True)
        if next(rows, []) != columns:
            raise ValueError(f'{path.name}: wrong columns')
        for line, row in enumerate(rows, 2):
            if len(row) != len(columns):
                raise ValueError(f'{path.name}: row {line} has the wrong length')
            yield row


def coverage(reports):
    """Check prepared verdicts for the four GPUs and switch in this example."""
    reports = list(reports)
    if any(not name or value not in ('PASS', 'FAIL') for name, value in reports):
        raise ValueError('bad device record')
    expected = {*REQUIRED, SWITCH}
    counts = Counter(name for name, value in reports)
    missing = sorted(expected.difference(counts))
    issues = []
    if any(n > 1 for n in counts.values()):
        issues.append('duplicate')
    if set(counts) - expected:
        issues.append('unexpected')
    if any(value == 'FAIL' for _, value in reports):
        issues.append('rejected')
    decision = 'BLOCK' if issues else 'HOLD' if missing else 'PASS'
    return dict(decision=decision, issues=issues, missing=missing,
                gpu_pass_rows=sum(name.startswith('G') and value == 'PASS'
                                  for name, value in reports))


def latency(records):
    """One planned set of 100 requests. A None value is an observed timeout."""
    seen, durations = set(), []
    for rid, ms in records:
        if type(rid) is not int or rid in seen or not 1 <= rid <= 100:
            raise ValueError('invalid or duplicate request ID')
        seen.add(rid)
        if ms is not None:
            if type(ms) is not int or not 0 <= ms < 1000:
                raise ValueError('duration must be a whole number in 0..999 ms')
            durations.append(ms)
    durations.sort()
    n = len(durations)
    rank = (95 * n + 99) // 100
    p95 = durations[rank - 1] if n else None
    on_time = sum(ms <= 200 for ms in durations)
    timeouts = len(seen) - n
    decision = 'HOLD' if len(seen) < 100 else 'BLOCK'
    if len(seen) == 100 and n and p95 <= 200 and on_time >= 95 and timeouts <= 1:
        decision = 'PASS'
    return dict(decision=decision, samples=len(seen), ok=n, on_time=on_time,
                timeouts=timeouts, rank=rank if n else None, p95_ms=p95)


def lab(folder):
    devices = {f'G{i}': [] for i in range(1, 8)}
    for case, name, verdict in read_csv(folder/'gpu.csv', ['case', 'device', 'verdict']):
        if case not in devices:
            raise ValueError('unexpected GPU case')
        devices[case].append((name, verdict))
    timings = {name: [] for name in RUNS}
    for run, rid, outcome, text in read_csv(folder/'latency.csv', ['run', 'request', 'outcome', 'e2e_ms']):
        if run not in timings or not rid.isascii() or not rid.isdecimal():
            raise ValueError('unknown run or invalid request ID')
        if outcome == 'ok' and text.isascii() and text.isdecimal():
            ms = int(text)
        elif outcome == 'timeout' and not text:
            ms = None
        else:
            raise ValueError('use ok with a time or timeout with an empty value')
        timings[run].append((int(rid), ms))
    return {'gpu': {case: coverage(rows) for case, rows in devices.items()},
            'latency': {name: latency(rows) for name, rows in timings.items()}}


def inventory_sweep():
    """Four ordered GPU slots, five possible IDs. The SW0 row always passes."""
    groups = Counter()
    for ids in product((*REQUIRED, 'G4'), repeat=4):
        rows = [(gpu, 'PASS') for gpu in ids] + [(SWITCH, 'PASS')]
        result = coverage(rows)
        if result['gpu_pass_rows'] != 4:
            raise RuntimeError('invalid trial design')
        groups['+'.join(result['issues']) or 'complete'] += 1
    return dict(sorted(groups.items()))


def timeout_sweep():
    """Replace only the last k slow replies in B2 with recorded timeouts."""
    output = []
    for k in range(7):
        values = [155] * 94 + [240] * (6 - k) + [None] * k
        output.append(latency(enumerate(values, 1)))
    return output


def calculate():
    return dict(lab=lab(HERE/'data'), inventory=inventory_sweep(), delay=timeout_sweep())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='print the full result')
    args = parser.parse_args()
    data = calculate()
    if data != json.loads((HERE/'reference.json').read_text(encoding='utf-8')):
        raise SystemExit('Mismatch. Check the source files and test results.')
    if args.json:
        print(json.dumps(data, indent=2, sort_keys=True))
        return
    print('MATCH | J64 Lab synthetic data | 7 GPU cases + 4 latency runs')
    counts = data['inventory']
    total = sum(counts.values())
    print(f"GPU: {total} sequences, {counts['complete']} exact, {total-counts['complete']} blocked")
    print('Timeouts  Completed  Rank  p95(ms)  On time / 100  Decision')
    for row in data['delay']:
        print('{timeouts:8}  {ok:9}  {rank:4}  {p95_ms:7}  {on_time:7} / 100  {decision}'.format(**row))


if __name__ == '__main__':
    main()
