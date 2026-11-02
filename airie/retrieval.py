"""Offline policy and transfer retrieval with stable source IDs."""
from pathlib import Path
import hashlib,json,re,sqlite3
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

class Encoder:
    def __init__(self):
        asset=json.loads(Path('configs/assets.json').read_text())['assets'][3]
        folder=Path('models')/asset['revision']
        self.tokenizer=Tokenizer.from_file(str(folder/'tokenizer.json')).compile()
        options=ort.SessionOptions()
        options.intra_op_num_threads=3
        self.model=ort.InferenceSession(str(folder/'onnx/model.onnx'),options,providers=['CPUExecutionProvider'])
        self.cache={}

    def encode(self,texts):
        if not texts or len(texts)>128 or any(len(t)>4096 for t in texts):
            raise ValueError("Invalid embedding batch")
        missing=list(dict.fromkeys(t for t in texts if t not in self.cache))
        for start in range(0,len(missing),16):
            group=missing[start:start+16]
            seqs=[self.tokenizer.encode(t).ids for t in group]
            width=max(map(len,seqs))
            if width>512:
                raise ValueError("Chunk exceeds BGE context")
            ids=np.zeros((len(group),width),dtype=np.int64)
            mask=np.zeros_like(ids)
            for i,seq in enumerate(seqs):
                ids[i,:len(seq)]=seq
                mask[i,:len(seq)]=1
            vectors=self.model.run(None,dict(input_ids=ids,attention_mask=mask,token_type_ids=np.zeros_like(ids)))[0][:,0,:]
            vectors=vectors/np.linalg.norm(vectors,axis=1,keepdims=True)
            if not np.isfinite(vectors).all():
                raise ValueError("Invalid embedding")
            self.cache.update((t,v.copy()) for t,v in zip(group,vectors))
        batch=np.stack([self.cache[t] for t in texts])
        if len(self.cache)>8192:
            self.cache.clear()
        return batch

def chunks(doc,version,text):
    digest=hashlib.sha256(text.encode()).hexdigest()
    for match in re.finditer(r'[^\n]+',text):
        start,end=match.span()
        yield dict(id=f"{doc}@{version}/{digest[:16]}/{start}-{end}",text=match.group(),
                   source=doc,digest=digest,version=version,start=start,end=end)

def fuse(*lists):
    scores={}
    for order in lists:
        for i,k in enumerate(dict.fromkeys(order),1):
            scores[k]=scores.get(k,0)+1/(60+i)
    return sorted(scores,key=lambda k:(-scores[k],k))

class Index:
    def __init__(self,encoder,records):
        self.encoder=encoder
        self.docs={r['id']:r for r in records}
        if len(self.docs)!=len(records) or len(records)>128:
            raise ValueError("Duplicate evidence or batch too large")
        self.db=sqlite3.connect(':memory:')
        self.db.execute("create virtual table docs using fts5(id unindexed,body)")
        self.texts=[r['text'] if 'text' in r else json.dumps(r,sort_keys=True) for r in records]
        self.db.executemany("insert into docs values (?,?)",zip(self.docs,self.texts))

    def rank(self,query):
        if not self.docs:
            return dict(keyword=[],semantic=[],hybrid=[])
        terms=re.findall(r'\w+',query)[:48]
        expr=' OR '.join('"'+t+'"' for t in terms)
        bm=[k for k, in self.db.execute("select id from docs where docs match ? order by rank,id",(expr,))] if terms else []
        vec=self.encoder.encode(self.texts)
        q=self.encoder.encode(["Represent this sentence for searching relevant passages: "+query])[0]
        scores=dict(zip(self.docs,vec@q))
        sem=sorted(self.docs,key=lambda k:(-scores[k],k))
        return dict(keyword=bm,semantic=sem,hybrid=fuse(bm,sem))


def prioritize_codes(docs, query, ranking):
    """Stable partition by an explicit fictional policy code, never by answer text."""
    identifiers=set(re.findall(r'\b[0-9a-f]{12}\b',query.lower()))
    def matches(key):
        prefix=re.match(r'Fictional research policy (\w+) v1\.',docs[key].get('text',''))
        return bool(prefix and prefix[1].lower() in identifiers)
    return sorted(ranking,key=lambda key:not matches(key)) if identifiers else list(ranking)
