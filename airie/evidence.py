"""Evidence-only arithmetic and policy checks. No case answers or model access."""
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal
import re

@dataclass(frozen=True)
class Fact:
    field:str
    value:str
    ids:tuple[str,...]
    kind:Literal["observed","calculated","policy","prediction"]="observed"

class Ledger:
    def __init__(self,case):
        self.anchor=case['anchor']
        self.rows=case['records']
        self.policies=case['policies']
        self.entries={e['id']:e for e in [self.anchor,*self.rows,*self.policies]}
        if len(self.entries)!=len(self.rows)+len(self.policies)+1:
            raise ValueError('Ambiguous evidence ID')
        if any(x['minute']>=self.anchor['minute'] for x in self.rows):
            raise ValueError('History crosses observation time')
        if any(type(x['cents'])!=int or x['cents']<0 for x in [self.anchor,*self.rows]):
            raise ValueError('Expected non-negative integer cents')

    def aggregate(self,node,direction,measure,currency='USD'):
        col={'incoming':'receiver','outgoing':'sender'}[direction]
        data={r['id']:Decimal(r['cents']) for r in self.rows
              if r[col]==node and r['currency']==currency}
        if not data:
            return None
        op={'total':sum,'count':len,'maximum':max}[measure]
        return Fact('metric',str(op(data.values())),tuple(sorted(data)),'calculated')

    def policy(self,code,field):
        pattern=re.compile(r'Fictional research policy '+re.escape(code)+r' v1\. '+re.escape(field)+r' = ([^.\n]{1,80})\.')
        hits={}
        for row in self.policies:
            match=pattern.match(row['text'])
            if match:
                hits[row['id']]=match.group(1)
        if not hits:
            return None
        if len(set(hits.values()))>1:
            return Fact('conflict','unresolved',tuple(sorted(hits)),'policy')
        return Fact('policy',next(iter(hits.values())),tuple(sorted(hits)),'policy')

    def verify(self,expected,value,citations):
        if expected is None or not expected.ids:
            return False
        return (str(value)==expected.value and all(i in self.entries for i in citations)
                and tuple(sorted(citations))==tuple(sorted(expected.ids)))
