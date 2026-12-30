"""Compare the two v1 runs without exporting case data."""
from collections import Counter
from pathlib import Path
import json

from experiments.retrieve import cases
from experiments.results import assess

root = Path('artifacts/stage3-v1/artifacts')
historical = Path('artifacts')


def read(path):
    return json.loads(path.read_text())


def compare():
    summary = {}
    for split in ('development','sealed'):
        name = f'retrieval-{split}.json'
        rows = read(root/name)
        previous = read(historical/name)
        assert all(x['id']==y['id'] for x,y in zip(rows,previous,strict=True))
        summary[split] = dict(
            changed_rankings=sum(x['rankings']!=y['rankings'] for x,y in zip(rows,previous)),
            eligible=sum('hybrid' in r for r in rows))
    for system in ('S0','S1','S2','S3','S4','no_graph'):
        counts = Counter()
        failures = Counter()
        for key in list(cases('sealed'))[1]:
            path = Path('final-v1')/f'sealed-{system}-0'/(key['id']+'.json')
            row = read(root/path)
            previous = read(historical/path)
            counts['changed_response'] += row.get('response')!=previous.get('response')
            counts['timeout'] += row.get('error')=='TimeoutError'
            counts['repair'] += any(x['kind']=='repair' for x in row['trace'])
            if not assess(row,key)['complete']:
                failures[key['template']] += 1
        summary[system] = dict(counts, failures=dict(failures))
    (root/'comparison.json').write_text(json.dumps(summary,indent=2))


if __name__ == '__main__':
    compare()
