import pytest
from airie.agent import investigate
from airie.tools import Registry
from experiments.freeze import generate
from tests_support import FakeModel,FakeEncoder

def test_observation_and_multistep():
    c,gold=generate('development','out_review',0)
    rt=FakeModel(['history','policy','report','answer'])
    result=investigate(c,'S4',rt,FakeEncoder())
    assert result['verified']
    assert result['response']['slots']['metric']['value']==str(gold['slots']['metric']['value'])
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

def test_repeated_action():
    c,_=generate('development','sent',0)
    with pytest.raises(ValueError):
        investigate(c,'S4',FakeModel(['transaction','transaction']),FakeEncoder())

def test_incomplete_plan_withheld():
    c,_=generate('development','out_review',0)
    res=investigate(c,'S4',FakeModel(['history','report','report','answer']),FakeEncoder())
    assert not res['verified']
    assert res['response']['slots']=={}
    assert any(e['kind']=='repair' for e in res['trace'])
