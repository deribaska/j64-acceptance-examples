"""Replay both sweeps using the original J64 Lab 1.0 program, offline."""
import argparse
import csv
import hashlib
import io
import json
from itertools import product
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

import replay

LAB_SHA256 = '1fbb9016d794916f4627539e333fc773e10af9433939cee20e80079017f9136f'


def check(label, actual, expected):
    if actual != expected:
        raise SystemExit(f'Mismatch in {label}')


def run(script, kind, custom=None):
    cmd = [sys.executable, '-I', '-B', '-X', 'utf8', str(script), '--only', kind]
    if custom is not None:
        cmd.extend(['--input', str(custom)])
    result = subprocess.run(cmd, check=True, capture_output=True, timeout=30)
    return json.loads(result.stdout)[kind]


def check_gpu(script, folder):
    expected = {}
    with (folder/'gpu.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['case', 'device', 'verdict'])
        for idx, seq in enumerate(product(['G0','G1','G2','G3','G4'], repeat=4)):
            case = f'S{idx}'
            rows = [(device, 'PASS') for device in (*seq, 'SW0')]
            expected[case] = replay.coverage(rows)
            writer.writerows((case, device, value) for device, value in rows)
    check('625 GPU sequences', run(script, 'gpu', folder), expected)


def check_latency(script, folder, data):
    with (folder/'data/latency.csv').open(encoding='utf-8', newline='') as stream:
        header, *original = csv.reader(stream)
    for k in range(7):
        with (folder/'latency.csv').open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            for name, rid, outcome, duration in original:
                if name == 'B2' and int(rid) > 100-k:
                    check('slow reply', (outcome, duration), ('ok', '240'))
                    outcome, duration = 'timeout', ''
                writer.writerow((name, rid, outcome, duration))
        expected = dict(data['lab']['latency'], B2=data['delay'][k])
        check(f'timeouts={k}', run(script, 'latency', folder), expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, help='local copy of j64-lab-1.0.zip')
    args = parser.parse_args()
    raw = args.archive.read_bytes()
    if hashlib.sha256(raw).hexdigest() != LAB_SHA256:
        raise SystemExit('Unknown archive. Nothing was extracted or run.')
    data = replay.calculate()
    check('companion reference', data,
          json.loads((replay.HERE/'reference.json').read_text(encoding='utf-8')))
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        (folder/'data').mkdir()
        with ZipFile(io.BytesIO(raw)) as z:
            for name in ('lab.py', 'expected.json', 'data/gpu.csv', 'data/latency.csv'):
                (folder/name).write_bytes(z.read(name))
                if name.endswith('.csv'):
                    check(name, z.read(name), (replay.HERE/name).read_bytes())
        script = folder/'lab.py'
        for kind in ('gpu','latency'):
            check(kind, run(script, kind), data['lab'][kind])
        check_gpu(script, folder)
        check_latency(script, folder, data)
    print('MATCH | J64 Lab 1.0 | 11 original cases + 625 GPU sequences + 7 timeout settings')


if __name__ == '__main__':
    main()
