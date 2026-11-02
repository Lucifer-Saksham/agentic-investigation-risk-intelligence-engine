"""Run inside the isolated v1 checkout. Compare every keyed value, ignoring physical order."""
from pathlib import Path
import duckdb
from airie.train import digest

original = Path(__file__).resolve().parents[1] / 'data'
db = duckdb.connect('data/ledger.duckdb', read_only=True)
db.execute("set memory_limit='2GB'")
db.execute("set threads=3")
db.execute("attach ? as prior (read_only)".replace('?', "'" + str(original/'ledger.duckdb').replace("'", "''") + "'"))
for table in ('labels','base','graph','edges'):
    a,b = ('edges','prior.edges') if table=='edges' else (
        f"'data/{table}.parquet'", "'" + str(original/f'{table}.parquet').replace("'", "''") + "'")
    schemas = [db.execute(f'describe select * from {t}').fetchall() for t in (a,b)]
    assert schemas[0]==schemas[1]
    columns = ','.join(row[0] for row in schemas[0])
    differences = ' or '.join(f'x.{k} is distinct from y.{k}' for k in columns.split(','))
    counts = db.execute(f'''select count(*),count(distinct x.id), count(*) filter(where {differences})
        from {a} x full join {b} y using(id)''').fetchone()
    print(table,columns,counts,flush=True)
    assert counts==(5078345,5078345,0)
    if table!='edges':
        print('sha256',digest(f'data/{table}.parquet'))
print(db.execute('''select count(*) from (select src from edges union select dst from edges)''').fetchone())
print(db.execute("""select count(distinct pc),count(distinct rc),count(*) filter(where pc<>rc),
 count(*) filter(where paid!=round(paid,2) or received!=round(received,2)),
 count(*) filter(where length(src)-length(replace(src,':',''))<>1 or length(dst)-length(replace(dst,':',''))<>1)
 from edges""").fetchone())
print(db.execute("""select max(length(split_part("Amount Paid",'.',2))),
 max(length(split_part("Amount Received",'.',2))) from read_csv('data/raw/HI-Small_Trans.csv',all_varchar=true)""").fetchone())
