"""Explicit active artifact resolution with containment and digest checks."""
from pathlib import Path
import hashlib
import json

ROOT=Path('.')

def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def contained(root,relative):
    base=Path(root).resolve()
    path=(base/relative).resolve()
    if not path.is_relative_to(base):
        raise ValueError('Artifact path escapes configured root')
    return path

def verified_file(root,relative,expected):
    if not isinstance(expected,str) or len(expected)!=64:
        raise ValueError('Invalid artifact digest configuration')
    path=contained(root,relative)
    if not path.is_file():
        raise FileNotFoundError('Configured artifact is missing')
    if sha256(path)!=expected:
        raise ValueError('Configured artifact digest mismatch')
    return path

def runtime_config(path='configs/runtime.json'):
    record=json.loads(Path(path).read_text())
    if record.get('schema_version')!=1 or not isinstance(record.get('risk_model'),dict):
        raise ValueError('Unsupported runtime artifact manifest')
    return record
