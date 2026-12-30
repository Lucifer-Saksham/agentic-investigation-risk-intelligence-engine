import hashlib
import json
import sys
from types import SimpleNamespace

import pytest

import scripts.verify_inputs as verify_inputs

def sha(path):
    return hashlib.file_digest(path.open('rb'),'sha256').hexdigest()

def tracked_fixture(root):
    (root/'configs').mkdir(parents=True)
    protocol=root/'README.fixture';protocol.write_text('protocol')
    benchmark=root/'benchmark.fixture';benchmark.write_text('benchmark')
    (root/'configs/protocol.sha256').write_text(f'{sha(protocol)}  README.fixture\n')
    (root/'configs/benchmark.json').write_text(json.dumps({'benchmark.fixture':sha(benchmark)}))

def asset_fixture(root):
    assets=[]
    for index in range(4):
        revision=str(index)
        folder=root/'data/raw' if index==0 else root/'models'/revision
        folder.mkdir(parents=True,exist_ok=True)
        path=folder/f'asset-{index}.bin';path.write_bytes(f'asset {index}'.encode())
        assets.append({'revision':revision,'files':[{'path':path.name,'bytes':path.stat().st_size,
                       'sha256':sha(path)}]})
    (root/'configs/assets.json').write_text(json.dumps({'assets':assets}))

def test_development_verification_does_not_require_local_assets(tmp_path,monkeypatch):
    tracked_fixture(tmp_path)
    monkeypatch.setattr(verify_inputs,'ROOT',tmp_path)
    verify_inputs.verify_manifest('dev')

def test_local_profile_omits_historical_qwen_and_validates_active_assets(tmp_path,monkeypatch):
    tracked_fixture(tmp_path);asset_fixture(tmp_path)
    monkeypatch.setattr(verify_inputs,'ROOT',tmp_path)
    calls=[]
    class Cached:
        @staticmethod
        def cache_clear():pass
    runtime=SimpleNamespace(risk=lambda:calls.append('risk'),queue=lambda:calls.append('queue'))
    runtime.risk.cache_clear=Cached.cache_clear
    runtime.queue.cache_clear=Cached.cache_clear
    monkeypatch.setitem(sys.modules,'airie.workspace',runtime)
    verify_inputs.verify_manifest('local')
    assert calls==['risk','queue']

def test_research_profile_requires_historical_model_asset(tmp_path,monkeypatch):
    tracked_fixture(tmp_path);asset_fixture(tmp_path)
    monkeypatch.setattr(verify_inputs,'ROOT',tmp_path)
    (tmp_path/'models/1/asset-1.bin').unlink()
    with pytest.raises(ValueError,match='asset-1.bin'):
        verify_inputs.verify_manifest('research')
