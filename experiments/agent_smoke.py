from airie.agent import investigate
from airie.inference import Runtime
from airie.retrieval import Encoder
from experiments.retrieve import cases
from experiments.compare import score
import json
from pathlib import Path

inputs,keys=cases('development')
encoder=Encoder()
with Runtime(2) as rt:
    for task in ['out_review','conflict']:
        c,k=next((c,k) for c,k in zip(inputs,keys) if k['template']==task)
        row=investigate(c,'S4',rt,encoder)
        print(task,score(row,k)['ok'],[s['tool'] for s in row['trace'] if s['kind']=='tool'],row['response']['disposition'],flush=True)
        with Path('artifacts/agent-smoke.jsonl').open('a') as out:
            print(json.dumps(dict(row,id=c['id'])),file=out)
