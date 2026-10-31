from airie.retrieval import Index,Encoder,fuse,chunks
import numpy as np
import pytest
from pathlib import Path

def test_offsets_and_fusion():
    text="abc\n\nDEF"
    a,b=chunks("demo",1,text)
    assert text[b['start']:b['end']]=='DEF' and a['id']!=b['id']
    assert fuse(['a','b'],['b','c'])[0]=='b'

@pytest.mark.skipif(not list(Path('models').glob('*/onnx/model.onnx')),reason='local model')
def test_embedding():
    e=Encoder()
    single=e.encode(['financial review'])
    e.cache.clear()
    batch=e.encode(['financial review','a very different and longer scenario'])
    np.testing.assert_allclose(single[0],batch[0],atol=1e-5)
    idx=Index(e,list(chunks('demo',1,'records retention period\nshared recipients')))
    for result in idx.rank('records retention').values():
        assert result[0]==next(iter(idx.docs))
