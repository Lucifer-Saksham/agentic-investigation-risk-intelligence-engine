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
        self.derived=case.get('derived_evidence',[])
        self.objective_id=case.get('objective_id')
        self.derived_facts=case.get('derived_facts',{})
        self.entries={e['id']:e for e in [self.anchor,*self.rows,*self.policies,*self.derived]}
        if len(self.entries)!=len(self.rows)+len(self.policies)+len(self.derived)+1:
            raise ValueError('Ambiguous evidence ID')
        if any(x['minute']>=self.anchor['minute'] for x in self.rows):
            raise ValueError('History crosses observation time')
        if any(type(x['cents'])!=int or x['cents']<0 for x in [self.anchor,*self.rows]):
            raise ValueError('Expected non-negative integer cents')
        for entry in self.derived:
            if (entry.get('kind')!='aggregate_receipt' or not entry.get('scope')
                    or not isinstance(entry.get('row_count'),int) or entry['row_count']<0
                    or not re.fullmatch(r'[0-9a-f]{64}',entry.get('query_digest',''))
                    or not re.fullmatch(r'[0-9a-f]{64}',entry.get('dataset_sha256',''))):
                raise ValueError('Invalid derived evidence receipt')
        receipts={e['id']:e for e in self.derived}
        for key,fact in self.derived_facts.items():
            if (not isinstance(fact,dict) or fact.get('id') not in receipts
                    or receipts[fact['id']].get('objective')!=('outgoing_sum' if key=='outgoing_total' else key)
                    or receipts[fact['id']].get('account')!=self.anchor.get('sender')
                    or str(fact.get('value'))!=str(self.entries[fact['id']].get('value'))
                    or fact.get('row_count')!=self.entries[fact['id']].get('row_count')):
                raise ValueError('Derived fact does not match its evidence receipt')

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
        if (expected is None or not expected.ids or not isinstance(citations,(list,tuple))
                or any(not isinstance(c,str) for c in citations)):
            return False
        return (str(value)==expected.value and all(i in self.entries for i in citations)
                and len(set(citations))==len(citations)
                and tuple(sorted(citations))==tuple(sorted(expected.ids)))
