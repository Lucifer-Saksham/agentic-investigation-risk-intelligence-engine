import pytest
from airie.agent import investigate
from airie.tools import Registry,objective_plan
from experiments.freeze import generate
from tests_support import FakeModel,FakeEncoder

def test_observation_and_multistep():
    c,gold=generate('development','out_review',0)
    rt=FakeModel(['history','policy','report','answer'])
    result=investigate(c,'S4',rt,FakeEncoder())
    assert result['verified']
    assert result['investigation_status']=='complete'
    assert result['response']['slots']['metric']['value']==str(gold['slots']['metric']['value'])
    assert result['investigation_status']=='complete'
    assert result['coverage']['required']==['metric','threshold','exceeds']
    assert result['coverage']['supported']==['metric','threshold','exceeds']
    assert 'metric' in rt.prompts[1]
    assert result['tokens']<=1024
    assert sum(e['kind']=='tool' for e in result['trace'])==2

def test_invalid():
    c,_=generate('development','sent',0)
    for action in ['shell','../../secret','select *',None,True]:
        with pytest.raises(ValueError):
            Registry(c).execute(action)
    with pytest.raises(ValueError):
        investigate(c,'S4',FakeModel(['shell']),FakeEncoder())
    with pytest.raises(InterruptedError):
        investigate(c,'S0',cancel=lambda:True)
    with pytest.raises(TimeoutError):
        investigate(c,'S0',seconds=0)

def test_unverified():
    c,_=generate('development','missing',0)
    res=investigate(c,'S4',FakeModel(['transaction','report','answer']),FakeEncoder())
    assert not res['verified'] and res['response']['disposition']=='missing'
    assert res['investigation_status']=='unsupported'
    assert res['investigation_status']=='unsupported'

def test_repeated_action():
    c,_=generate('development','sent',0)
    with pytest.raises(ValueError):
        investigate(c,'S4',FakeModel(['transaction','transaction']),FakeEncoder())

def test_incomplete_plan_withheld():
    c,_=generate('development','out_review',0)
    res=investigate(c,'S4',FakeModel(['history','report','report','answer']),FakeEncoder())
    assert not res['verified']
    assert set(res['response']['slots'])=={'metric'}
    assert res['investigation_status']=='partial'
    assert any(e['kind']=='repair' for e in res['trace'])

def test_credited_account_is_supported_without_wording_exception():
    c,gold=generate('development','received',0)
    facts=Registry(c).execute('transaction')
    assert len(facts)==1
    assert facts[0].field=='receiver'
    assert facts[0].value==str(gold['slots']['receiver']['value'])
    assert facts[0].ids==tuple(gold['slots']['receiver']['citations'])
    assert objective_plan('credited_account',c['objective'])==['transaction']
    assert objective_plan('mutual','irrelevant wording')==['relationships']

def test_structured_objective_rejects_unknown_identifier():
    c,_=generate('development','sent',0)
    c['objective_id']='sql'
    with pytest.raises(ValueError,match='Unsupported investigation objective'):
        Registry(c)
