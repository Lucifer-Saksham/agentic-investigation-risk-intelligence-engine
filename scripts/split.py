"""Audit IBM transfers and define timestamp-complete blocks without modelling."""
import hashlib
import json
from pathlib import Path
import duckdb

source = Path('data/raw/HI-Small_Trans.csv')
with source.open('rb') as file:
    digest = hashlib.file_digest(file, 'sha256').hexdigest()
    file.seek(0)
    header = file.readline().decode().strip()
manifest = json.loads(Path('configs/assets.json').read_text())['assets'][0]
if digest != manifest['files'][0]['sha256'] or header != manifest['schema']:
    raise ValueError("Unrecognized input")
db = duckdb.connect()
db.execute("SET memory_limit='2GB'")
db.execute("SET threads=4")
db.execute("SET temp_directory='artifacts/spill'")
db.execute("""
create temp table edges as
select strptime(t,'%Y/%m/%d %H:%M') ts, b1,a1,b2,a2,
       received,rc,paid,pc,fmt,y::int y
from read_csv(?, header=true, all_varchar=true,
 names=['t','b1','a1','b2','a2','received','rc','paid','pc','fmt','y'])
""",[str(source)])
bad, self_count, total = db.execute("""
select count(*) filter(where ts is null or b1 is null or b2 is null or a1 is null or
a2 is null or rc is null or pc is null or fmt is null or y is null or y not in (0,1)
or not coalesce(regexp_full_match(received,'[0-9]+([.][0-9]+)?'),false)
or not coalesce(regexp_full_match(paid,'[0-9]+([.][0-9]+)?'),false)),
count(*) filter(where (b1,a1)=(b2,a2)),count(*) from edges
""").fetchone()
if bad:
    raise ValueError(f"{bad} invalid records")
dupes = db.execute("select sum(n-1) from (select count(*) n from edges group by ts,b1,a1,b2,a2,received,rc,paid,pc,fmt,y)").fetchone()[0]
cuts = db.execute("""
with g as (select ts, count(*) n from edges group by ts),
s as (select ts, sum(n) over(order by ts) cum from g)
select min(ts) filter(where cum*10>=6*?),min(ts) filter(where cum*10>=7*?),
min(ts) filter(where cum*10>=8*?) from s
""",[total]*3).fetchone()
rows = db.execute("""
select case when ts<=? then 'train' when ts<=? then 'selection'
when ts<=? then 'calibration' else 'sealed' end block_name,
min(ts),max(ts),count(*),sum(y) from edges group by 1 order by 2
""",cuts).fetchall()
if len(rows)!=4 or any(min(n-p,p)<100 for _,_,_,n,p in rows):
    raise ValueError('Insufficient support')
out = dict(sha256=digest,rows=total,invalid=bad,self_transfers=self_count,
           duplicate_excess=dupes,blocks={k:dict(start=str(a),end=str(b),rows=n,positive=p)
           for k,a,b,n,p in rows})
result = json.dumps(out,indent=2)+'\n'
print(result)
path = Path('configs/split.json')
if path.exists() and path.read_text()!=result:
    raise ValueError('Split drift')
path.write_text(result)
