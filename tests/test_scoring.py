from experiments.results import assess
from experiments.freeze import generate
from airie.agent import investigate

def test_extra_and_missing():
    c,k=generate('development','sent',0)
    r=investigate(c,'S0')
    assert assess(r,k)['complete']
    r['response']['slots']['extra']=dict(value='invented',citations=['invalid'])
    assert not assess(r,k)['complete']
    c,k=generate('development','missing',0)
    r=investigate(c,'S0')
    assert assess(r,k)['complete']
    r['response']['reason']=''
    assert not assess(r,k)['complete']
