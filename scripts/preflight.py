"""Read-only local inventory. No network, installs, credential reads or model loads."""
import importlib.metadata as md
import json
import os
import platform
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

def run(*args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=15)
        return p.stdout.strip() if p.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None

def inventory():
    mac = platform.system() == 'Darwin'
    hardware = run('system_profiler', 'SPHardwareDataType') if mac else ''
    def field(key):
        match = re.search(r'^\s*' + re.escape(key) + r':\s*(.+)$', hardware or '', re.M)
        return match[1].strip() if match else None
    memory = run('sysctl', '-n', 'hw.memsize') if mac else None
    if not memory and re.fullmatch(r'\d+ GB', field('Memory') or ''):
        memory = str(int(field('Memory').split()[0]) * 2**30)
    roots = [Path(os.getenv('CODEX_HOME', Path.home()/'.codex')), Path.home()/'.agents']
    found = []
    for root in roots:
        for folder in ['skills','plugins']:
            for pattern in ['SKILL.md','plugin.json']:
                for path in (root/folder).rglob(pattern):
                    if any(s in str(path).lower() for s in ('frontend','professional-product-design','ui-ux-pro-max','build-web-apps')):
                        found.append(str(path).replace(str(Path.home()),'~'))
    versions = {}
    for name in ['torch','mlx','mlx-lm','onnxruntime','tokenizers','numpy','scikit-learn','lightgbm','duckdb','fastapi','playwright']:
        try:
            versions[name] = md.version(name)
        except md.PackageNotFoundError:
            versions[name] = None
    with sqlite3.connect(':memory:') as db:
        try:
            db.execute('create virtual table probe using fts5(body)')
            fts = True
        except sqlite3.Error:
            fts = False
    return dict(os=platform.system(), macos=platform.mac_ver()[0], arch=platform.machine(),
        cpu=(field('Chip') or run('sysctl','-n','machdep.cpu.brand_string')) if mac else platform.processor(),
        ram_bytes=memory,
        free_bytes=shutil.disk_usage(Path(__file__).resolve().parent).free,
        metal=[x.strip() for x in (run('system_profiler','SPDisplaysDataType') or '').splitlines() if 'metal' in x.lower()] if mac else [],
        mps=run(sys.executable,'-B','-c','import torch; print(torch.backends.mps.is_available())') if mac and versions['torch'] else None,
        python=platform.python_version(),venv=sys.prefix!=sys.base_prefix,packages=versions,fts5=fts,
        tools={k:bool(shutil.which(k)) for k in 'python3.12 uv brew cmake clang git gh node npm playwright llama-server llama-cli ollama'.split()},
        design_manifests=sorted(found),git_identity_fields_present=all(bool(run('git','config','--get',x)) for x in ['user.name','user.email']),
        review='Inventory only. Verify identity privately, read skill instructions, check runtime and asset rights before proceeding.')
if __name__ == '__main__':
    print(json.dumps(inventory(),indent=2))
