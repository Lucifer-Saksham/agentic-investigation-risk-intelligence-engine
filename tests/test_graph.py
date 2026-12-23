import duckdb
import pytest
from airie.graph import Graph,SQL

def test_multigraph():
    db=duckdb.connect()
    db.execute("""create table edges as select id,src,dst,
        timestamp '2022-01-01'+t*interval 1 minute ts,1 paid,'USD' pc,1 received,'USD' rc
        from (values(1,'a','b',1),(2,'a','b',1),(3,'b','c',2),
        (4,'b','a',2),(5,'a','b',3),(6,'c','b',4),(7,'a','c',5)) v(id,src,dst,t)""")
    g=Graph(db,'2022-01-01 00:05')
    assert sorted(g.paths('a','c'))==[[1,3],[2,3]]
    assert g.shared('a','c')==['b']
    assert not g.paths('c','a')
    with pytest.raises(ValueError):
        g.paths('a','c',3)
    rows={r[0]:r[1:] for r in db.execute(SQL).fetchall()}
    assert rows[1]==rows[2]==(0,0,0,0,0)
    assert rows[5]==(2,1,1,1,1)
    assert rows[4][3]==2

def test_graph_oracle():
    import random
    rng=random.Random(7)
    db=duckdb.connect()
    db.execute('create table edges(id int,ts timestamp,src int,dst int)')
    events=[(i,rng.randrange(15),rng.randrange(5),rng.randrange(5)) for i in range(120)]
    db.executemany("insert into edges values (?,timestamp '2020-01-01'+?*interval 1 minute,?,?)",events)
    calculated={row[0]:row[1:] for row in db.execute(SQL).fetchall()}
    for i,t,x,y in events:
        past=[(a,b) for _,minute,a,b in events if minute<t]
        sent=[b for a,b in past if a==x]
        incoming={a for a,b in past if b==y}
        count=sent.count(y)
        assert calculated[i]==(count,len(set(sent)),len(incoming),
            past.count((y,x)) if x!=y else 0,count/len(sent) if sent else 0)
