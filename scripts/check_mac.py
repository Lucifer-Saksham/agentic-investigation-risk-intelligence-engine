"""AIRIE Gate 0 diagnostics. --sync verifies PyPI wheels before installing in .venv."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from email.parser import BytesParser
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

from preflight import inventory

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/preflight"
WHEELS = OUT / "wheels"
PINS = (ROOT / "configs/mac-candidate.txt").read_text().splitlines()
REQUIRED = {s for s in PINS if re.fullmatch(r"[\w.-]+==[\w.]+", s)}
PIP = [sys.executable, "-m", "pip", "--disable-pip-version-check", "--no-cache-dir"]


def wheel_inventory(directory):
    records = {}
    for file in sorted(directory.glob("*.whl")):
        with ZipFile(file) as wheel:
            meta, = [n for n in wheel.namelist() if n.endswith(".dist-info/METADATA")]
            info = BytesParser().parsebytes(wheel.read(meta))
            notices = [n for n in wheel.namelist() if re.search("license|notice|copying", n, re.I)]
        name = re.sub("[-_.]+", "-", info["Name"].lower())
        pin = name + "==" + info["Version"]
        if pin not in REQUIRED:
            continue
        if pin in records:
            raise ValueError(f"Ambiguous wheels for {pin}")
        with file.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        records[pin] = dict(file=file.name, sha256=digest, notices=notices,
                            license=info.get("License-Expression") or info.get("License") or
                            [v for v in info.get_all("Classifier", []) if v.startswith("License")])
    return records


def sync():
    missing = sorted(REQUIRED - wheel_inventory(WHEELS).keys())
    if missing:
        subprocess.run(PIP + ["download", "--no-deps", "--only-binary=:all:", "--retries", "1",
                              "--dest", str(WHEELS), *missing], check=True)
    records = wheel_inventory(WHEELS)
    lines = []
    for pin in sorted(REQUIRED):
        record = records[pin]
        name, version = pin.split("==")
        with urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=20) as response:
            files = json.load(response)["urls"]
        if not any(f["digests"]["sha256"] == record["sha256"] and not f["yanked"]
                   and f["packagetype"] == "bdist_wheel" for f in files):
            raise ValueError(f"No matching published wheel digest for {pin}")
        lines.append(pin + " --hash=sha256:" + record["sha256"])
    lock = OUT / "verified-mac.txt"
    lock.write_text("\n".join(lines) + "\n")
    subprocess.run(PIP + ["install", "--require-hashes", "--no-index", "--find-links",
                          str(WHEELS), "-r", str(lock)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync", action="store_true")
    args = parser.parse_args()
    if Path(sys.prefix) != ROOT / ".venv" or sys.version_info[:2] != (3, 12):
        sys.exit("Use the project .venv with Python 3.12")
    os.chdir(ROOT)
    WHEELS.mkdir(parents=True, exist_ok=True)
    sync_failed = False
    if args.sync:
        try:
            sync()
        except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as error:
            print("Dependency sync incomplete:", error)
            sync_failed = True
    records = wheel_inventory(WHEELS)
    (OUT / "wheel-audit.json").write_text(json.dumps(records, indent=2))
    missing = sorted(REQUIRED - records.keys())
    print(f"{len(records)}/{len(REQUIRED)} cached. Missing {missing}", flush=True)
    report = inventory()
    checks = {}
    report["checks"] = checks
    report["missing_wheels"] = missing

    def check(name, command):
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=60)
            ok = result.returncode == 0
            detail = (result.stdout + result.stderr).strip()[-500:]
        except (OSError, subprocess.TimeoutExpired) as exc:
            ok, detail = False, str(exc)
        checks[name] = dict(ok=ok, detail=detail)
        print(name, "OK" if ok else "FAIL", detail.splitlines()[-1:] or "")
        return ok

    metal = str(OUT / "metal")
    if check("compiler", ["clang", "-fobjc-arc", "-framework", "Foundation", "-framework",
                          "Metal", "-framework", "MetalPerformanceShaders",
                          "scripts/metal_probe.m", "-o", metal]):
        check("Metal", [metal])
    runtime = str(ROOT / "artifacts/runtime/bin/llama-server")
    check("runtime", [runtime, "--version"])
    check("device enumeration command", [runtime, "--list-devices"])
    check("dependencies", PIP + ["check"])
    check("pins", PIP + ["install", "--dry-run", "--no-index", "--requirement", "configs/mac-candidate.txt"])
    for name, code in {
        "core": "import numpy,scipy,sklearn,fastapi,uvicorn,tokenizers,duckdb,pytest,pydantic;"
                "assert duckdb.sql('select 42').fetchall()==[(42,)]",
        "OpenMP": "import lightgbm as l,numpy as n; x=n.arange(80).reshape(40,2);"
                  "print(l.LGBMClassifier(n_estimators=1,n_jobs=2,verbosity=-1).fit(x,x[:,0]>35).n_features_)",
        "ONNX": "import onnxruntime as o;print(o.get_available_providers());"
                "assert 'CPUExecutionProvider' in o.get_available_providers()",
    }.items():
        check(name, [sys.executable, "-IB", "-c", code])
    (OUT / "checks.json").write_text(json.dumps(report, indent=2))
    print("Review device list, licence notices, rights, Git and asset access separately.")
    return int(sync_failed or bool(missing) or not report["fts5"] or not all(c["ok"] for c in checks.values()))


if __name__ == "__main__":
    sys.exit(main())
