"""Pure, read-only operations on validated case envelopes."""
from collections import defaultdict
from dataclasses import replace
from decimal import Decimal
import re
from airie.evidence import Ledger,Fact

TOOLS=('transaction','history','relationships','policy')
def transaction(ledger,q):
    a=ledger.anchor
    keys={'amount':'cents','receiver':'receiver','transaction':'id'}
    if 'name' in q or 'legal' in q:
        return []
    if 'transaction id' in q:
        field='transaction'
    elif 'credited' in q or 'recipient' in q or 'receiver' in q:
        field='receiver'
    elif 'amount' in q or 'pay' in q:
        field='amount'
    else:
        return []
    return [Fact(field,str(a[keys[field]]),(a['id'],))]

def history(ledger,q):
    node=ledger.anchor['sender']
    side='incoming' if 'incoming' in q else 'outgoing'
    op='maximum' if 'maximum' in q else 'count' if 'count' in q else 'total'
    fact=ledger.aggregate(node,side,op)
    return [fact] if fact else []

def relationships(ledger,q):
    x,y=ledger.anchor['sender'],ledger.anchor['receiver']
    adj=defaultdict(list)
    for r in ledger.rows:
        adj[r['sender'],r['receiver']].append(r)
    def fact(value,*rows,field='relationship'):
        return [Fact(field,str(value),tuple(sorted(r['id'] for r in rows)),'calculated')]
    if 'each other' in q:
        both=adj[x,y] and adj[y,x]
        rows=adj[x,y]+adj[y,x]
        return fact('yes' if both else 'no',*rows) if rows else []
    if 'shared' in q:
        shared={v for u,v in adj if u==x and adj[u,v]} & {v for u,v in adj if u==y and adj[u,v]}
        if len(shared)==1:
            v=next(iter(shared))
            return fact(v,adj[x,v][0],adj[y,v][0])
        return []
    if any(w in q for w in ('hop','path','cycle','intermediary')):
        paths=[(a,b) for a in ledger.rows for b in ledger.rows if
            a['sender']==x and a['receiver']==b['sender'] and b['receiver']==y
            and a['minute']<b['minute'] and a['receiver'] not in (x,y)]
        if len(paths)!=1:
            return []
        a,b=paths[0]
        if 'cycle' in q:
            tail=[r for r in adj[y,x] if r['minute']>b['minute']]
            if len(tail)!=1:
                return []
            return fact(tail[0]['id'],a,b,tail[0])
        return fact(a['receiver'],a,b)
    ids=re.findall(r'\b[0-9a-f]{12}\b',q)
    if len(ids)<2:
        return []
    rows=adj[ids[0],ids[1]]
    if not rows:
        return []
    if 'cents' in q:
        return fact(sum(r['cents'] for r in rows if r['currency']=='USD'),
                    *[r for r in rows if r['currency']=='USD'],field='amount')
    latest=max(rows,key=lambda r:(r['minute'],r['id']))
    return fact(latest['minute'] if 'minute' in q else latest['id'],latest)

def policy(ledger,q):
    results=[]
    for row in ledger.policies:
        m=re.match(r'Fictional research policy (\w+) v1\. ([^.]+) = ',row['text'])
        if not m:
            continue
        code,field=m.groups()
        phrase=field.lower()
        if code not in q:
            continue
        if 'confirmed-link' in q:
            if phrase!='queue for confirmed links':
                continue
        elif phrase not in q:
            continue
        f=ledger.policy(code,field)
        if f and f.field!='conflict':
            name='threshold' if 'exceed' in q else 'queue' if 'confirmed-link' in q else 'policy'
            f=replace(f,field=name)
        if f and f not in results:
            results.append(f)
    if any(f.field=='conflict' for f in results):
        return [f for f in results if f.field=='conflict']
    return results if len(results)==1 else []

def combine(facts):
    out={f.field:f for f in facts}
    if 'metric' in out and 'threshold' in out:
        m,t=out['metric'],out['threshold']
        out['exceeds']=Fact('exceeds','yes' if Decimal(m.value)>Decimal(t.value) else 'no',
                            tuple(sorted(m.ids+t.ids)),'calculated')
    return out

def plan(q):
    q=q.lower()
    actions=[]
    if 'anchor' in q and not re.search(r'\b[0-9a-f]{12}\b',q):
        actions.append('transaction')
    if 'incoming' in q or 'outgoing' in q:
        actions.append('history')
    elif any(w in q for w in ('edge','transfer','path','intermediary','shared','cycle','each other',' pay ')) and 'transaction' not in actions:
        actions.append('relationships')
    if 'policy' in q or 'under ' in q or 'specified by' in q or 'per ' in q:
        actions.append('policy')
    return actions

class Registry:
    def __init__(self,case):
        if len(case['records'])>100 or len(case['policies'])>20 or len(case['objective'])>600:
            raise ValueError('Case bound')
        self.ledger=Ledger(case)
        self.query=case['objective'].lower()
        self.handlers=dict(transaction=transaction,history=history,relationships=relationships,policy=policy)

    def execute(self,name):
        if type(name)!=str or name not in self.handlers:
            raise ValueError("Unauthorized tool")
        facts=self.handlers[name](self.ledger,self.query)
        if len(facts)>20 or any(not f.ids or len(f.ids)>20 for f in facts):
            raise ValueError('Evidence limit')
        return facts
