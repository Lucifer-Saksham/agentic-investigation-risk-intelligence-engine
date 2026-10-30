"""Directed multigraph features. Minute ties excluded even for first encounters."""
import duckdb
from pathlib import Path
from airie.data import DB

SQL="""
with marked as (
 select id,src,dst,ts,
 row_number() over(partition by src,dst order by ts,id) first_rank,
 count(*) over(partition by src,dst order by ts range between unbounded preceding and interval 1 minute preceding) pair_count
 from edges
), degree as (
 select *,
 count(*) filter(first_rank=1) over sender out_degree,
 count(*) filter(first_rank=1) over receiver in_degree,
 count(*) over sender sent
 from marked
 window sender as (partition by src order by ts range between unbounded preceding and interval 1 minute preceding),
 receiver as (partition by dst order by ts range between unbounded preceding and interval 1 minute preceding)
)
select id,pair_count,out_degree,in_degree,
 count(*) over(partition by least(src,dst),greatest(src,dst) order by ts
 range between unbounded preceding and interval 1 minute preceding)-pair_count reciprocal,
 coalesce(pair_count/nullif(sent,0),0) concentration
 from degree
"""

class Graph:
    def __init__(self,db,cutoff):
        self.db,self.cutoff=db,cutoff

    def neighborhood(self,node,limit=20):
        if type(limit)!=int or not 1<=limit<=20:
            raise ValueError("Record bound")
        return self.db.execute("""select id,src,dst,ts,paid,pc,received,rc from edges
         where ts<? and (src=? or dst=?) order by ts desc,id limit ?""",
         [self.cutoff,node,node,limit]).fetchall()

    def paths(self,src,dst,depth=2):
        if type(depth)!=int or not 1<=depth<=2:
            raise ValueError("Traversal bound")
        edges=self.neighborhood(src)
        hits=[[r[0]] for r in edges if r[1]==src and r[2]==dst]
        if depth==2:
            end=self.neighborhood(dst)
            hits.extend([r[0],s[0]] for r in edges for s in end
                        if r[1]==src and r[2]==s[1] and s[2]==dst and r[3]<s[3]
                        and r[2] not in (src,dst))
        return hits[:20]

    def shared(self,x,y):
        def outgoing(node):
            return {r[2] for r in self.neighborhood(node) if r[1]==node}
        return sorted(outgoing(x)&outgoing(y))

if __name__=='__main__':
    con=duckdb.connect(str(DB),read_only=True)
    con.execute("set threads=3")
    con.execute("set memory_limit='2GB'")
    con.execute("set temp_directory='artifacts/spill'")
    con.execute(f"copy ({SQL}) to 'data/graph.part.parquet'")
    Path('data/graph.part.parquet').replace('data/graph.parquet')
