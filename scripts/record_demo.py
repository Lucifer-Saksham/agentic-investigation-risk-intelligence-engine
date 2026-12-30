"""Private authoring tool. No dataset, benchmark inputs or saved workstation reports."""
import hashlib
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
import duckdb
from airie.workspace import OBJECTIVES, Runtime, scoped, investigate, derive_history_facts

# Names, anchor cents, illustrative probability, prior transfers (sender/receiver index, cents),
# policy limits in cents. All amounts settled at par.
scenarios = [
    ("Orion Atlas Birch Reed Delta Vega Coral Luna Pine Cove", 4825000, .942,
     [('20',320000),('03',495000),('40',178000),('05',760000),('61',200000),
      ('17',380000),('81',85000),('19',76000),('10',160000),('01',80000)], [1000000]),
    ("Vale Alder North Bay Finch", 1632500, .876,
     [('20',930000),('03',920000),('04',70000),('21',120000)], [875000,1250000]),
    ("Maple Pearl Fern Wren Peak Ash", 912075, .802,
     [('20',310000),('30',94125),('40',473000),('51',5100)], []),
    ("Mist Slate Ember", 12500000, .718,
     [('01',500000),('01',500000),('12',30000)], [1000000]),
    ("Elm Brook", 825, .456, [], [50000]),
    ("Moon Cedar Tide Hill Lake", 341200, .324,
     [('10',67000),('02',600),('30',21500),('14',80000)], [100000]),
]
docs = {}
cases = {}
reports = []


def record(index, scenario, runtime):
    names, paid, risk, events, limits = scenario
    accounts = ['N:'+name for name in names.split()]
    edge = 81000101 + index * 100
    anchor_time = datetime(2026, 5, 18, 16, 30) - timedelta(minutes=43*index)
    def transfer(j, pair, amount):
        return dict(id=edge+j, src=accounts[int(pair[0])], dst=accounts[int(pair[1])],
                    time=str(anchor_time-timedelta(minutes=j*j*45))[:16],
                    amount=f'{amount//100}.{amount%100:02}',format='Wire' if j%2==0 else 'ACH')
    anchor = dict(transfer(0,'01',paid),risk=risk)
    history = [transfer(j,*event) for j,event in enumerate(events,1)]
    factors = dict(paid_amount=round(2*risk,3), prior_pair_count=-.38 if events else 0,
                   sender_volume=round(.98*risk,3) if events else 0,
                   receiver_degree=.45 if events else 0, bias=-1.6)
    data = cases[edge] = dict(anchor=anchor,history=history,score=dict(
        probability=risk, margin=sum(factors.values()),id='Illustrative only',contributions=factors))
    ledger = [anchor,*history]
    digest = hashlib.sha256(json.dumps(ledger,sort_keys=True).encode()).hexdigest()
    policies = [dict(id=f'{names.split()[0]}-rule-{j+1}', text=f'Fictional research policy a1f1e0000001 v1. USD review threshold in cents = {limit}.')
                for j,limit in enumerate(limits)]
    docs.update({p['id']:p for p in policies})
    db = duckdb.connect()
    db.execute('create table edges(id bigint,src varchar,dst varchar,ts timestamp,paid decimal(24,2),received decimal(24,2),pc varchar,rc varchar)')
    db.executemany("insert into edges values(?,?,?,?,?,?,'US Dollar','US Dollar')",
                   [(t['id'],t['src'],t['dst'],t['time'],t['amount'],t['amount']) for t in ledger])
    for objective in OBJECTIVES:
        case = scoped(data,objective)
        case['policies'] = policies
        receipts,case['derived_facts'] = derive_history_facts(db,edge,objective,digest)
        for receipt in receipts:
            receipt['scope'] = receipt['scope'].replace('IBM HI-Small','fictional')
        case['derived_evidence'] = receipts
        for system,mode in [('S0','deterministic'),('S4','ai_assisted')]:
            result = investigate(case,system,runtime if system=='S4' else None)
            result['trace'] = [{k:e[k] for k in ('kind','tool','elapsed') if k in e} for e in result['trace']]
            reports.append(dict(job=f'demo-{edge}-{system}-{objective}',edge=edge,objective=objective,
                provider_mode='recorded_demo', mode=mode, legacy_verification=None, created=time.time(),
                reviewed=False,execution_status=result['execution_status'],investigation_status=result['investigation_status'],
                coverage=result['coverage'],verification_status='verified' if result['verified'] else 'withheld',
                result=result,policy=policies[0] if policies else dict(id='',text='No applicable rule'),
                prediction=risk,model='Illustrative risk only',evidence=[*ledger,*receipts,*policies],
                scope='Fictional USD ledger · all eligible transfers strictly before the anchor for historical checks. Money fields in cents. Recorded with AIRIE 5c551c3 engine code (S0 deterministic or S4 Qwen 7B).'))
    db.close()
    print(edge, 'recorded',flush=True)


if __name__ == '__main__':
    with Runtime(2) as runtime:
        for i,scenario in enumerate(scenarios):
            record(i,scenario,runtime)
    Path('frontend/recordings.json').write_text(json.dumps(dict(cases=cases,reports=reports,docs=docs),separators=(',',':'))+'\n')
