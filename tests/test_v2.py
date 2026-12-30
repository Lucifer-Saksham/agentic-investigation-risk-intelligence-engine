from copy import deepcopy

import duckdb
import pytest
from pydantic import ValidationError

from airie.agent import investigate
from airie.graph import SQL
from airie.retrieval import Index,prioritize_codes
from airie.workspace import Input
from experiments.v2_cases import example,validate,GROUPS
from experiments.v2_run import prepare
from experiments.v2_score import score
from tests_support import FakeEncoder,FakeModel


@pytest.mark.parametrize('group',GROUPS)
def test_development_oracle_and_structured_outcome(group):
    for i in range(2):
        case,key=example('dev',group,i)
        validate(case,key)
        if group=='invalid':
            with pytest.raises(ValidationError):
                Input(objective=case['objective'])
            continue
        result=investigate(prepare(case),'S0')
        assert score(result,key)['complete']
        assert result['verified']==(key['disposition']=='answer')


def test_adversarial_claims_and_scoring():
    case,key=example('dev','above',0)
    result=investigate(prepare(case),'S0')
    for bad in [None,{},dict(response=[]),dict(response={'slots':{'metric':None}})]:
        assert not score(bad,key)['complete']
    for attack in ('duplicate','wrong','unsupported','extra','malformed','omission','fake','partial','coverage'):
        changed=deepcopy(result)
        slots=changed['response']['slots']
        if attack=='duplicate':
            slots['metric']['citations']*=2
        elif attack=='wrong':
            slots['metric']['citations']=slots['threshold']['citations']
        elif attack=='unsupported':
            slots['metric']['value']='not supported'
        elif attack=='extra':
            slots['payment']=slots['metric']
        elif attack=='malformed':
            slots['metric']['citations']=[{}]
        elif attack=='omission':
            del slots['threshold']
        elif attack=='fake':
            slots['metric']['citations']=['made up']
        elif attack=='partial':
            changed['verified']=False
        else:
            changed['coverage']['missing']=['metric']
        assert not score(changed,key)['complete']


def test_structured_conflict_outside_top_five_and_invalid_model_action():
    case,key=example('dev','disputed',0)
    c=prepare(case)
    with pytest.raises(ValueError):
        investigate(c,'S4',FakeModel(['transaction']),FakeEncoder())
    result=investigate(c,'S4',FakeModel(['history','policy','conflict']),FakeEncoder())
    assert score(result,key)['complete'] and not result['verified']
    c['derived_facts']['outgoing_total']['id']=c['anchor']['id']
    with pytest.raises(ValueError):
        investigate(c,'S0')


def test_policy_duplicates_empty_and_identifier():
    with pytest.raises(ValueError):
        Index(FakeEncoder(),[{'id':'same'}]*2)
    assert Index(FakeEncoder(),[]).rank('missing')['hybrid']==[]
    docs={'a':{'text':'mention a1f1e0000001'},'b':{'text':'Fictional research policy a1f1e0000001 v1. X'}}
    assert prioritize_codes(docs,'code a1f1e0000001',list(docs))==['b','a']


def test_graph_order_future_loops_and_unseen():
    rows=[(1,0,'a','a'),(2,0,'a','b'),(3,0,'a','b'),(4,1,'a','a'),(5,1,'z','q')]
    def calculate(values):
        with duckdb.connect() as db:
            db.execute('create table edges(id int,ts timestamp,src varchar,dst varchar)')
            db.executemany("insert into edges values (?,timestamp '2022-01-01'+?*interval 1 minute,?,?)",values)
            return {r[0]:r[1:] for r in db.execute(SQL).fetchall()}
    base=calculate(rows)
    assert base[4]==(1,2,1,0,1/3) and base[5]==(0,0,0,0,0)
    later=calculate([(6,2,'b','a'),*reversed(rows)])
    assert all(base[k]==later[k] for k in base)
