"""Check locked project files and the selected local asset profile."""
import argparse
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]

def verify(file,digest):
    path=ROOT/file
    with path.open('rb') as stream:
        actual=hashlib.file_digest(stream,'sha256').hexdigest()
    if actual!=digest:
        raise ValueError(f'Hash mismatch for {file}')
    return actual

def verify_manifest(profile):
    for line in (ROOT/'configs/protocol.sha256').read_text().splitlines():
        digest,file=line.split(maxsplit=1)
        verify(file,digest)
    for file,digest in json.loads((ROOT/'configs/benchmark.json').read_text()).items():
        verify(file,digest)
    if profile=='dev':
        return
    assets=json.loads((ROOT/'configs/assets.json').read_text())['assets']
    indices={0,2,3} if profile=='local' else {0,1,2,3}
    for index in sorted(indices):
        asset=assets[index]
        for entry in asset['files']:
            directory=ROOT/'data/raw' if index==0 else ROOT/'models'/asset['revision']
            path=directory/entry['path']
            if not path.is_file() or path.stat().st_size!=entry['bytes']:
                raise ValueError(f'Missing or incorrectly sized local asset: {entry["path"]}')
            verify(path.relative_to(ROOT),entry['sha256'])
    if profile=='local':
        from airie.workspace import queue,risk
        risk.cache_clear();queue.cache_clear()
        risk();queue()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile',choices=('dev','local','research'),default='local')
    args=parser.parse_args()
    try:
        verify_manifest(args.profile)
    except (OSError,ValueError,KeyError,TypeError) as error:
        parser.exit(2,f'Input verification failed: {error}\n')
    print(f'Verified tracked protocol files and {args.profile} input profile.')

if __name__=='__main__':
    main()
