"""Build an immutable chronological store from the pinned logical CSV records."""
import hashlib
import json
from pathlib import Path
import duckdb

RAW=Path("data/raw/HI-Small_Trans.csv")
DB=Path("data/ledger.duckdb")
SPLIT=json.loads(Path("configs/split.json").read_text())
def build():
    with RAW.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SPLIT["sha256"]:
            raise ValueError("Source changed")
    db=duckdb.connect(str(DB))
    db.execute("set memory_limit='2GB'")
    db.execute("set threads=1")
    db.execute("begin")
    db.execute("""create table transfers as
        select row_number() over() id,strptime(t,'%Y/%m/%d %H:%M') ts,
        b1||':'||a1 src,b2||':'||a2 dst,
        received::decimal(24,6) received,rc,paid::decimal(24,6) paid,pc,fmt,
        y::tinyint label
        from read_csv(?,parallel=false,header=true,all_varchar=true,
        names=['t','b1','a1','b2','a2','received','rc','paid','pc','fmt','y'])
    """,[str(RAW)])
    db.execute("copy (select id,label from transfers order by id) to 'data/labels.parquet'")
    db.execute("alter table transfers drop column label")
    db.execute("create table edges as select * from transfers order by ts,id")
    db.execute("drop table transfers")
    db.execute("create table provenance as select ? digest, ? builder",[SPLIT["sha256"],hashlib.sha256(Path(__file__).read_bytes()).hexdigest()])
    print(db.execute("select count(*),min(id),max(id),max(paid),max(received) from edges").fetchone())
    db.execute("commit")
    db.close()

if __name__=="__main__":
    build()
