"""Construct an in-memory ledger for the development tests."""
from decimal import Decimal
import duckdb
from airie.workspace import derive_history_facts
from experiments.v2_cases import digest


def prepare(c):
    db=duckdb.connect()
    db.execute('''create table edges(id bigint,src varchar,dst varchar,ts timestamp,
                 paid decimal(24,6),received decimal(24,6),pc varchar,rc varchar)''')
    def currency(x):
        return 'US Dollar' if x=='USD' else x
    rows=[(i,a,b,t,Decimal(p)/1000,Decimal(r)/1000,currency(u),currency(v))
          for i,(a,b,t,p,r,u,v) in enumerate(c['rows'],1)]
    paid=Decimal(c['paid'])/100
    rows.append((c['edge'],c['x'],c['y'],0,paid,paid,'US Dollar','US Dollar'))
    db.executemany("""insert into edges values(?,?,?,timestamp '2025-01-01'+?*interval 1 minute,?,?,?,?)""",rows)
    receipts,facts=derive_history_facts(db,c['edge'],c['objective'],digest(c))
    db.close()
    for receipt in receipts:
        receipt['scope']=receipt['scope'].replace('IBM HI-Small','fictional v2')
    return dict(id=c['id'],objective_id=c['objective'],objective=c['question'],untrusted_note=c['note'],
        anchor=dict(id=f"TX-{c['edge']}",sender=c['x'],receiver=c['y'],minute=0,cents=c['paid'],currency='USD'),
        policies=c['docs'],records=[],derived_facts=facts,derived_evidence=receipts)
