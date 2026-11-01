"""One locked pass. Do not print test outcomes while developing independently."""
import hashlib,json,subprocess,time,sys,platform
from pathlib import Path
from airie.agent import investigate
from airie.inference import Runtime
from airie.retrieval import Encoder
from experiments.retrieve import cases
from airie.train import digest

ROOT=Path('artifacts/final-v1')
SYSTEMS=('S0','S1','S2','S3','S4','no_graph')

def verify():
    manifest=json.loads(Path('configs/system-lock.json').read_text())
    for f,h in manifest.items():
        if digest(f)!=h:
            raise ValueError(f'Locked file changed {f}')
    for f,h in json.loads(Path('configs/benchmark.json').read_text()).items():
        if digest(f)!=h:
            raise ValueError('Invalid benchmark input')
    return digest('configs/system-lock.json')

def write(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,sort_keys=True))
    tmp.replace(path)
    path.with_suffix('.sha256').write_text(digest(path))

def run(rt,encoder,part,system,repeat=0):
    fingerprint=verify()
    directory=ROOT/f'{part}-{system}-{repeat}'
    directory.mkdir(parents=True,exist_ok=True)
    inputs=next(cases(part))
    if part=='development':
        inputs=inputs[:10]
    revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    for i,c in enumerate(inputs):
        path=directory/(c['id']+'.json')
        if path.exists():
            if digest(path)!=path.with_suffix('.sha256').read_text() or json.loads(path.read_text())['lock']!=fingerprint:
                raise ValueError('Stale or corrupted result')
            continue
        start=time.monotonic()
        events=[]
        try:
            row=investigate(c,system,rt,encoder,on_step=events.append)
        except Exception as exc:
            row=dict(error=type(exc).__name__,detail=str(exc)[:200],trace=events,seconds=time.monotonic()-start)
        row.update(id=c['id'],system=system,part=part,repeat=repeat,lock=fingerprint,git=revision,
                   architecture=platform.machine(),seed=17,runtime=str(rt.log) if rt else None)
        write(path,row)
        if (i+1)%10==0:
            print(part,system,repeat,i+1,flush=True)

if __name__=='__main__':
    verify()
    encoder=Encoder()
    run(None,encoder,'sealed','S0')
    with Runtime(2) as rt:
        for repeat in range(3):
            run(rt,encoder,'development','S4',repeat)
        for system in ['S4','S3','S2','S1','no_graph']:
            run(rt,encoder,'sealed',system)
