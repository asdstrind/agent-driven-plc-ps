"""Check the archived Stage40 case locally. Python 3.10+, standard library only."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
E = ROOT / 'evidence' / 'loopback'
PROJECT = ROOT / 'projects'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest(path):
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        digest, name = line.split('  ', 1)
        yield name, digest


def check_projects():
    for name, digest in manifest(PROJECT / 'SHA256SUMS'):
        require(sha((PROJECT / name).read_bytes()) == digest, f'File changed: {name}')
    index = dict(manifest(PROJECT / 'plc' / 'extracted.sha256'))
    with ZipFile(PROJECT / 'plc' / 'Stage40_Twin.zip') as bundle:
        files = [f for f in bundle.infolist() if not f.is_dir()]
        require(len(files) == len(index) == 89, 'Incomplete TIA project')
        require({f.filename for f in files} == set(index), 'TIA directory differs')
        require('Stage40_Twin/Stage40_Twin.ap16' in index, 'No AP16 entry')
        for f in files:
            require(sha(bundle.read(f)) == index[f.filename], f'TIA file changed: {f.filename}')
    with ZipFile(PROJECT / 'ps' / 'Warehouse40_PLC.psz') as study:
        require(len(study.infolist()) == 316 and study.testzip() is None, 'Invalid field PSZ')
    print('PASS  Field archives | 89 files in TIA project | 316 PS16 entries')


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.reader(stream))[1:]


def replay():
    # Work only on the expected seven recorded files, in a fresh temporary directory.
    filenames = {'ps.tsv', 'ua.jsonl', 'start.json', 'options.json', 'ps.json',
                 'exit.txt', 'server-exit.txt'}
    with tempfile.TemporaryDirectory() as tmp:
        run = Path(tmp) / '20-all'
        run.mkdir()
        report = Path(tmp) / 'report'
        with ZipFile(E / 'recording.zip') as archived:
            require(set(archived.namelist()) == {'20-all/' + n for n in filenames},
                    'Unexpected input files')
            for name in filenames:
                (run / name).write_bytes(archived.read('20-all/' + name))
        subprocess.run([sys.executable, '-B', str(ROOT / 'src' / 'ps16' / 'Check.py'),
                        str(run), str(report)], check=True)
        summary = json.loads((report / 'result.json').read_text(encoding='utf-8-sig'))
        for key, value in json.loads((E / 'summary.json').read_text(encoding='utf-8-sig')).items():
            require(summary[key] == value, f'Mismatch: {key}')
        for name in ['routes', 'positions', 'io', 'belts', 'events']:
            # Normalize line endings only. Cell values must still match exactly.
            def read(p):
                return (p / (name + '.csv')).read_text(encoding='utf-8-sig')
            require(read(report) == read(E), f'{name}.csv disagrees with source traces')
        routes = rows(report / 'routes.csv')
        expected = {(f'S{i:02}', direction) for i in range(1, 17) for direction in ('出库', '入库')}
        require(len(routes) == 32 and {(r[1], r[2]) for r in routes} == expected, 'Route coverage')
        require(all(r[-1] == '通过' for r in routes), 'One or more route failures')
        records = rows(report / 'positions.csv')
        for job in routes:
            steps = [int(r[3]) for r in records if r[:3] == job[:3]]
            require(steps == list(range(14)), 'Invalid steps for order ' + job[0])
        require(summary['verdict'] == 'PASS', 'Loopback checks failed')
        print('PASS  Local loopback | 16 slots x 2 directions | 448 steps | 5 tables reproduced')
        loopback = ROOT / 'src' / 'ps16' / 'Warehouse40.psz'
        if loopback.is_file():
            require(sha(loopback.read_bytes()) == summary['PSZ'].lower(), 'Wrong loopback model')
            print('PASS  Local study matches the hash recorded by the original test')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--logs-only', action='store_true', help='No field project files needed')
    args = parser.parse_args()
    if not args.logs_only:
        check_projects()
    replay()
