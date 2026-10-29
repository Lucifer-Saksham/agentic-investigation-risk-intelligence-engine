"""Fetch only IBM HI-Small v8. Never follow a manifest to an arbitrary host."""
from pathlib import Path
import hashlib
import json
import subprocess

root = Path(__file__).resolve().parents[1]
spec = json.loads((root / "configs/assets.json").read_text())["assets"][0]
item, = spec["files"]
name = "HI-Small_Trans.csv"
if item["path"] != name or spec["revision"] != 8:
    raise ValueError("Recheck publisher terms")
url = ("https://www.kaggle.com/api/v1/datasets/download/ealtman2019/"
       "ibm-transactions-for-anti-money-laundering-aml/" + name + "?datasetVersionNumber=8")
folder = root / "data/raw"
folder.mkdir(parents=True, exist_ok=True)
dest = folder / name
path = dest if dest.exists() else dest.with_suffix(".part")
if not path.exists() or path.stat().st_size < item["bytes"]:
    if path == dest:
        raise ValueError("Truncated existing dataset")
    subprocess.run(["curl", "--proto", "=https", "-fsSL", "--retry", "3", "-C", "-",
                    "-o", str(path), url], check=True)
with path.open("rb") as f:
    digest = hashlib.file_digest(f, "sha256").hexdigest()
if path.stat().st_size != item["bytes"] or item["sha256"] not in (None, digest):
    raise ValueError("Data mismatch")
with path.open("rb") as f:
    print(f.readline(512), digest)
    f.seek(0)
    if not f.read(10).startswith(b"Timestamp,"):
        raise ValueError("Expected publisher CSV")
if path != dest:
    path.rename(dest)
