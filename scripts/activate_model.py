"""Validate and explicitly activate a compatible model/prediction artifact pair."""
import argparse
import json
from pathlib import Path

import duckdb

from airie.activation import validate_activation
from airie.artifacts import runtime_config
from airie.data import DB,SPLIT

ROOT=Path(__file__).resolve().parents[1]

def expected_ids():
    bounds=SPLIT['blocks']['sealed']
    with duckdb.connect(str(DB),read_only=True) as db:
        return db.execute('''select id from edges where ts>=?::timestamp and ts<=?::timestamp
                             order by ts,id''',[bounds['start'],bounds['end']]).fetchnumpy()['id']

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fit-directory',required=True,help='Explicit directory beneath artifacts/fits')
    parser.add_argument('--checkpoint',required=True,help='Checkpoint filename in that fit directory')
    parser.add_argument('--prediction',required=True,help='Aligned forward .npz artifact beneath the repository')
    parser.add_argument('--dry-run',action='store_true',help='Validate and print without changing runtime.json')
    args=parser.parse_args()
    try:
        record=validate_activation(ROOT,args.fit_directory,args.checkpoint,args.prediction,expected_ids())
        config=runtime_config(ROOT/'configs/runtime.json')
        config['risk_model']=record
        if not args.dry_run:
            destination=ROOT/'configs/runtime.json'
            temporary=destination.with_suffix('.json.tmp')
            temporary.write_text(json.dumps(config,indent=2)+'\n')
            temporary.replace(destination)
        print(json.dumps(dict(activated=not args.dry_run,model=record['provenance']['model_id'],
                              prediction_rows=record['prediction_rows'],
                              feature_schema_sha256=record['provenance']['feature_schema_sha256']),indent=2))
    except Exception as exc:
        parser.exit(2,f'Artifact activation rejected: {type(exc).__name__}\n')

if __name__=='__main__':
    main()
