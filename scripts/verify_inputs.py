"""Validate local prerequisites without running any network or model operation."""
from pathlib import Path
import hashlib,json

def verify(file,digest):
    with Path(file).open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=digest:
            raise ValueError(f'Hash mismatch {file}')
    print('verified',file)

def main():
    for line in Path('configs/protocol.sha256').read_text().splitlines():
        digest,file=line.split(maxsplit=1)
        verify(file,digest)
    for file,digest in json.loads(Path('configs/benchmark.json').read_text()).items():
        verify(file,digest)
    for asset in json.loads(Path('configs/assets.json').read_text())['assets']:
        for entry in asset['files']:
            directory=Path('data/raw') if asset['revision']==8 else Path('models')/asset['revision']
            file=directory/entry['path']
            if file.stat().st_size!=entry['bytes']:
                raise ValueError('Length mismatch')
            verify(file,entry['sha256'])
if __name__=='__main__':
    main()
