"""Sample RSS for the local AIRIE model server and its pilot parent only."""
from pathlib import Path
import subprocess,time,json
with Path('artifacts/runtime-memory.jsonl').open('a') as log:
    misses=0
    while misses<6:
        ps=subprocess.check_output(['ps','-axo','pid=,ppid=,rss=,command='],text=True)
        rows={r[0]:r for line in ps.splitlines() if len(r:=line.split(None,3))==4}
        matches=[r for r in rows.values() if r[3].startswith('artifacts/runtime/bin/llama-server -m models/')
                 and 'experiments.compare' in rows.get(r[1],['','','',''])[3]]
        for pid,parent,rss,_ in matches:
            print(json.dumps(dict(time=time.time(),pid=int(pid),server_kib=int(rss),parent_kib=int(rows[parent][2]))),file=log,flush=True)
        misses=0 if matches else misses+1
        time.sleep(2)
