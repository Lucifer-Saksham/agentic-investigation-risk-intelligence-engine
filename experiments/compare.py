"""Controlled E6, dev only. Persist every attempt including errors."""
import hashlib,json,sys,time,subprocess
from pathlib import Path
from airie.pilot import pilot
from airie.inference import Runtime
from airie.retrieval import Encoder
from experiments.retrieve import cases

def score(row,gold):
    response=row.get('response',{})
    ok=response.get('disposition')==gold['disposition']
    emitted=bad=links=correct=0
    for name,key in gold['slots'].items():
        got=response.get('slots',{}).get(name,{})
        cites=got.get('citations',[])
        value=str(got.get('value','')).strip()
        match=value==str(key['value'])
        links+=len(cites)
        correct+=len(set(cites)&set(key['citations']))*match
        supported=match and sorted(cites)==key['citations']
        ok=ok and supported
        if value:
            emitted+=1
            bad+=int(not supported)
    return dict(ok=ok,emitted=emitted,bad=bad,links=links,correct=correct)

def main(index):
    inputs,keys=cases('development')
    enc=Encoder()
    manifest={name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in [
        'airie/pilot.py','airie/inference.py','airie/retrieval.py','experiments/compare.py',
        'configs/assets.json','configs/mac.lock','configs/benchmark.json','configs/protocol.sha256']}
    root=Path('artifacts/e6')/hashlib.sha256(json.dumps(manifest).encode()).hexdigest()/str(index)
    root.mkdir(exist_ok=True,parents=True)
    print(root,flush=True)
    with Runtime(index) as runtime:
        for i,(c,k) in enumerate(zip(inputs,keys,strict=True)):
            assert c['id']==k['id']
            out=root/(c['id']+'.json')
            if out.exists():
                json.loads(out.read_text())
                continue
            start=time.monotonic()
            try:
                row=pilot(c,list(k['slots']),runtime,enc)
            except Exception as e:
                row=dict(error=str(e)[:240],seconds=time.monotonic()-start)
            row.update(id=c['id'],score=score(row,k),log=str(runtime.log),load=runtime.load_seconds,
                manifest=manifest,revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
            tmp=out.with_suffix('.part')
            tmp.write_text(json.dumps(row))
            tmp.replace(out)
            print(i+1,row['score']['ok'],round(row['seconds'],2),row.get('error',''),flush=True)
            if i==2 and all('error' in json.loads(p.read_text()) for p in root.glob('*.json')):
                raise RuntimeError('Inspect first three failures')

if __name__=='__main__':
    main(int(sys.argv[1]))
