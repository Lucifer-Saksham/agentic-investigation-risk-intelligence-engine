import duckdb
from airie.features import features

def history(order):
    db=duckdb.connect()
    db.execute("create table edges(id int,ts timestamp,src varchar,dst varchar,pc varchar,rc varchar,paid int,received int,fmt varchar)")
    for i,minute,currency in order:
        db.execute("insert into edges values (?,timestamp '2022-09-01'+?*interval 1 minute,'1:a','2:b',?,?,10,9,'transfer')",[i,minute,currency,currency])
    return {row[0]:row[-4:] for row in db.execute(features()).fetchall()}

def test_ties_future_and_currency():
    rows=[(1,0,'USD'),(2,1,'EUR'),(3,1440,'USD'),(4,1440,'EUR')]
    base=history(rows)
    assert base[1]==(0,0,0,0)
    assert base[2]==(1,0,1,0)
    assert base[3]==base[4]==(2,10,2,9)
    expanded=history(list(reversed(rows))+[(5,1441,'USD')])
    assert all(expanded[i]==base[i] for i in base)
    assert expanded[5]==(3,10,3,9)
