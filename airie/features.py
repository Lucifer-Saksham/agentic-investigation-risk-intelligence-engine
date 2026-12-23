"""Point-in-time features. All window upper bounds exclude the observation minute."""
import hashlib
from pathlib import Path
import duckdb
from airie.data import DB,SPLIT

def features(graph=False):
    cols=["id","ts","paid","received","hour(ts) as hr","isodow(ts) as dow","pc","rc","fmt"]
    for side,ccy,amt in [('src','pc','paid'),('dst','rc','received')]:
        for label,partition,agg in [('frequency',side,'count(*)'),('volume',side+','+ccy,f'sum({amt})')]:
            cols.append(f"coalesce({agg} over(partition by {partition} order by ts range between interval 24 hour preceding and interval 1 minute preceding),0) as {side}_{label}")
    return 'select '+','.join(cols)+' from edges'

def build():
    db=duckdb.connect(str(DB),read_only=True)
    db.execute("set memory_limit='2GB'")
    db.execute("set threads=4")
    db.execute("set temp_directory='artifacts/spill'")
    digest,builder=db.execute("select * from provenance").fetchone()
    if digest!=SPLIT['sha256'] or builder!=hashlib.sha256(Path('airie/data.py').read_bytes()).hexdigest():
        raise ValueError('Ledger provenance changed')
    db.execute(f"copy ({features()} order by ts,id) to 'data/base.part.parquet'")
    Path('data/base.part.parquet').replace('data/base.parquet')
    print(db.execute("select count(*) from 'data/base.parquet'").fetchone())
if __name__=='__main__':
    build()
