import hashlib
import json
import pytest
from airie.artifacts import verified_file
from airie.artifacts import runtime_config
from airie.risk import Risk

def digest(path):
    return hashlib.file_digest(path.open('rb'),'sha256').hexdigest()

def test_explicit_artifact_resolution_and_digest(tmp_path):
    artifact=tmp_path/'weights.bin'
    artifact.write_bytes(b'trusted local bytes')
    assert verified_file(tmp_path,'weights.bin',digest(artifact))==artifact.resolve()
    with pytest.raises(ValueError,match='digest mismatch'):
        verified_file(tmp_path,'weights.bin','0'*64)

def test_artifact_resolution_rejects_missing_and_path_escape(tmp_path):
    with pytest.raises(FileNotFoundError):
        verified_file(tmp_path,'missing.bin','0'*64)
    outside=tmp_path.parent/'outside.bin'
    outside.write_bytes(b'outside')
    with pytest.raises(ValueError,match='escapes'):
        verified_file(tmp_path,'../outside.bin',digest(outside))

def test_artifact_resolution_rejects_symlink_escape(tmp_path):
    outside=tmp_path.parent/'outside-link-target'
    outside.write_bytes(b'outside')
    (tmp_path/'linked.bin').symlink_to(outside)
    with pytest.raises(ValueError,match='escapes'):
        verified_file(tmp_path,'linked.bin',digest(outside))

def test_active_fit_manifest_rejects_stale_checkpoint_digest(tmp_path,monkeypatch):
    from pathlib import Path
    monkeypatch.chdir(tmp_path)
    fit=Path('artifacts/fits/fixture');fit.mkdir(parents=True,exist_ok=True)
    (fit/'selected.json').write_text(json.dumps({'method':'graph','leaves':31,'child':200}))
    checkpoint=fit/'graph-17-31-200.joblib';checkpoint.write_bytes(b'trusted fixture')
    cfg={'risk_model':{'fit_directory':str(fit),'selection':{'method':'graph','leaves':31,'child':200},
        'checkpoint':checkpoint.name,'sha256':'0'*64}}
    cfg['risk_model']['sha256']='0'*64
    with pytest.raises(ValueError,match='digest mismatch'):
        Risk.from_config(cfg)

def test_active_fit_manifest_rejects_incompatible_selection(tmp_path,monkeypatch):
    from pathlib import Path
    monkeypatch.chdir(tmp_path)
    fit=Path('artifacts/fits/fixture');fit.mkdir(parents=True,exist_ok=True)
    (fit/'selected.json').write_text(json.dumps({'method':'graph','leaves':31,'child':200}))
    cfg={'risk_model':{'fit_directory':str(fit),'selection':{'method':'graph','leaves':31,'child':200},
        'checkpoint':'graph-17-31-200.joblib','sha256':'0'*64}}
    cfg['risk_model']['selection']={'method':'tabular','leaves':31,'child':200}
    with pytest.raises(ValueError,match='selection mismatch'):
        Risk.from_config(cfg)
