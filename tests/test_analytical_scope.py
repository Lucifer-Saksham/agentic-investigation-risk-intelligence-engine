from datetime import datetime, timedelta
from decimal import Decimal
import duckdb
from airie.workspace import derive_history_facts
from airie.tools import Registry

def ledger():
    db=duckdb.connect()
    db.execute('create table edges(id bigint,ts timestamp,src varchar,dst varchar,paid decimal(24,6),received decimal(24,6),pc varchar,rc varchar)')
    anchor=datetime(2024,1,3,12,0)
    rows=[]
    for i in range(1,26):
        rows.append((i,anchor-timedelta(minutes=26-i),'bankA:a','bankC:c',Decimal('1.01'),Decimal('1.01'),'US Dollar','US Dollar'))
    rows.extend([
        (26,anchor-timedelta(minutes=2),'bankC:c','bankA:a',Decimal('3.02'),Decimal('3.03'),'US Dollar','US Dollar'),
        (27,anchor-timedelta(minutes=1),'bankB:b','bankA:a',Decimal('9.99'),Decimal('9.99'),'Euro','Euro'),
        (28,anchor,'bankB:b','bankA:a',Decimal('8.88'),Decimal('8.88'),'US Dollar','US Dollar'),
        (29,anchor+timedelta(minutes=1),'bankB:b','bankA:a',Decimal('7.77'),Decimal('7.77'),'US Dollar','US Dollar'),
    ])
    # A prior reverse transfer makes the anchor accounts reciprocal.
    rows.append((30,anchor-timedelta(minutes=3),'bankB:b','bankA:a',Decimal('2.00'),Decimal('2.00'),'US Dollar','US Dollar'))
    rows.append((31,anchor-timedelta(minutes=4),'bankA:a','bankB:b',Decimal('1.00'),Decimal('1.00'),'US Dollar','US Dollar'))
    db.executemany('insert into edges values (?,?,?,?,?,?,?,?)',rows)
    db.execute('insert into edges values (100,?,?,?,?,?,?,?)',[anchor,'bankA:a','bankB:b',Decimal('4.00'),Decimal('4.00'),'US Dollar','US Dollar'])
    return db

def test_complete_history_aggregation_excludes_preview_limit_and_invalid_time_currency():
    db=ledger()
    ev,facts=derive_history_facts(db,100,'outgoing','d'*64)
    assert facts['outgoing_total']['value']=='2625'
    assert facts['outgoing_total']['row_count']==26
    assert len(ev)==1 and ev[0]['kind']=='aggregate_receipt'
    assert ev[0]['as_of']=='2024-01-03T12:00:00'
    assert len(ev[0]['query_digest'])==64
    assert ev[0]['dataset_sha256']=='d'*64
    c=dict(id='100',anchor=dict(id='TX-100',minute=10,sender='bankA:a',receiver='bankB:b',cents=400,currency='USD'),
           records=[],policies=[],objective_id='outgoing',objective='Outgoing',derived_evidence=ev,derived_facts=facts)
    result=Registry(c).execute('history')[0]
    assert result.value=='2625' and result.ids==(ev[0]['id'],)
    assert Registry(c).ledger.verify(result,result.value,result.ids)

def test_incoming_and_reciprocal_use_direction_and_full_timestamp():
    db=ledger()
    _,incoming=derive_history_facts(db,100,'incoming','d'*64)
    evidence,mutual=derive_history_facts(db,100,'mutual','d'*64)
    assert incoming['incoming_total']['value']=='503'
    # Prior reverse direction exists; same-timestamp/future-only edges are not needed.
    assert mutual['mutual']['value']=='yes'
    assert mutual['mutual']['row_count']==2
    assert len(evidence[0]['query_digest'])==64

def test_multiple_reciprocal_transfers_are_counted_in_both_directions():
    db=ledger()
    db.execute("insert into edges values (34,timestamp '2024-01-03 11:54:00','bankA:a','bankB:b',1,1,'US Dollar','US Dollar')")
    db.execute("insert into edges values (35,timestamp '2024-01-03 11:53:00','bankB:b','bankA:a',1,1,'US Dollar','US Dollar')")
    evidence,facts=derive_history_facts(db,100,'mutual','d'*64)
    assert facts['mutual']['value']=='yes'
    assert facts['mutual']['row_count']==4
    assert evidence[0]['objective']=='mutual'

def test_reciprocal_no_is_bounded_by_complete_strictly_prior_scope():
    db=ledger()
    db.execute('delete from edges where id in (30,31)')
    db.execute("insert into edges values (32, timestamp '2024-01-03 12:00:00','bankA:a','bankB:b',8,8,'US Dollar','US Dollar')")
    db.execute("insert into edges values (33, timestamp '2024-01-03 12:01:00','bankB:b','bankA:a',8,8,'US Dollar','US Dollar')")
    evidence,facts=derive_history_facts(db,100,'mutual','d'*64)
    assert facts['mutual']['value']=='no'
    assert facts['mutual']['row_count']==0
    assert evidence[0]['query_digest']

def test_zero_row_query_has_explicit_receipt_not_unsubstantiated_missing_data():
    db=ledger()
    db.execute("update edges set src='bankZ:z',dst='bankY:y' where id<100")
    evidence,facts=derive_history_facts(db,100,'outgoing','d'*64)
    assert facts['outgoing_total']['value']=='0'
    assert facts['outgoing_total']['row_count']==0
    assert evidence[0]['dataset_sha256']=='d'*64
    assert evidence[0]['scope'].startswith('All matching')
