"""Create an aligned app-score artifact without consulting sealed labels or metrics."""
import argparse
import json
from pathlib import Path

import duckdb
import numpy as np

from airie.activation import REQUIRED_INPUTS,score_batch,validate_checkpoint
from airie.artifacts import contained,sha256
from airie.data import DB,SPLIT

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fit-directory',required=True)
    parser.add_argument('--checkpoint',required=True)
    parser.add_argument('--output',help='Optional unique .npz path below artifacts/forward-v1')
    args=parser.parse_args()
    try:
        candidate=validate_checkpoint(ROOT,args.fit_directory,args.checkpoint)
        output_name=args.output or ('artifacts/forward-v1/'+candidate['checkpoint'].stem+
                                    '-'+candidate['checkpoint_sha'][:12]+'.npz')
        output=contained(ROOT,output_name)
        forward=contained(ROOT,'artifacts/forward-v1')
        if not output.is_relative_to(forward) or output.suffix!='.npz':
            raise ValueError('Score output must be a .npz file beneath artifacts/forward-v1')
        if output.exists() or output.with_suffix('.json').exists():
            raise FileExistsError('Refusing to overwrite an existing score artifact')
        output.parent.mkdir(parents=True,exist_ok=True)
        bounds=SPLIT['blocks']['sealed']
        db=duckdb.connect(str(DB),read_only=True)
        db.execute('set threads=2')
        db.execute("set memory_limit='1200MB'")
        query='''select b.*,g.* exclude(id) from 'data/base.parquet' b
                 join 'data/graph.parquet' g using(id) join edges e using(id)
                 where e.ts>=?::timestamp and e.ts<=?::timestamp order by e.ts,e.id'''
        cursor=db.execute(query,[bounds['start'],bounds['end']])
        columns=[item[0] for item in cursor.description]
        if columns.count('id')!=1:
            raise ValueError('Feature artifact has an ambiguous transaction identifier')
        batches=[];count=0
        while True:
            values=cursor.fetchmany(50000)
            if not values:break
            rows=[dict(zip(columns,row,strict=True)) for row in values]
            ids,raw,probability=score_batch(candidate['bundle'],rows)
            batches.append((ids,raw,probability));count+=len(ids)
        db.close()
        if count!=SPLIT['blocks']['sealed']['rows']:
            raise ValueError('Scored population does not match the sealed temporal block')
        ids=np.concatenate([batch[0] for batch in batches])
        raw=np.concatenate([batch[1] for batch in batches])
        probability=np.concatenate([batch[2] for batch in batches])
        if len(np.unique(ids))!=count:
            raise ValueError('Scored population contains duplicate identifiers')
        temporary=output.with_name(output.name+'.part')
        with temporary.open('wb') as stream:
            np.savez(stream,ids=ids,raw=raw,p=probability)
        temporary.replace(output)
        record=dict(model=candidate['checkpoint_sha'],scores=sha256(output),
                    threshold=candidate['bundle']['threshold'],
                    inputs={name:sha256(ROOT/name) for name in REQUIRED_INPUTS},
                    population_rows=count,score_scope='sealed temporal IDs; labels and evaluation metrics not loaded')
        sidecar=output.with_suffix('.json')
        temp_meta=sidecar.with_name(sidecar.name+'.part')
        temp_meta.write_text(json.dumps(record,indent=2)+'\n')
        temp_meta.replace(sidecar)
        print(json.dumps(dict(output=str(output.relative_to(ROOT)),rows=count,
                              sha256=record['scores'],model=record['model']),indent=2))
    except Exception as exc:
        parser.exit(2,f'Score artifact creation failed: {type(exc).__name__}\n')

if __name__=='__main__':
    main()
