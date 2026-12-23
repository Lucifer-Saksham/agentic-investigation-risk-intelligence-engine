# Local research reproduction

The audited platform is Apple Silicon, Python 3.12 and Apple Clang 17. Allow 40 GB of working space. The installation uses public publisher downloads. Do not upload data or derived records. Check LICENCES.md before acquisition. Use a clean local clone for reproduction and leave existing research directories intact.

1. Run `sh scripts/reproduce-mac.sh`. This prepares the private Python environment and pinned Metal server. Use a Git version supporting clone --revision. The wheel lock is for ARM64 macOS Python 3.12. Build-only dependencies are separate.
2. Run `scripts/mac-python scripts/acquire.py` and `scripts/mac-python scripts/split.py`. Verify `shasum -a 256 -c configs/protocol.sha256`.
3. Run `scripts/mac-python experiments/freeze.py` and `scripts/mac-python experiments/audit.py`. This reconstructs synthetic evidence and private answer keys from the frozen design. Keep the evaluator separate from the application.
4. Use the ledger steps in DATA.md for a clean local research volume. Fit only if the exact checkpoints are unavailable. Check restored scores with experiments.development.
5. Run `scripts/mac-python scripts/models.py 3 1 2` and `scripts/mac-python scripts/verify_inputs.py`. Offline execution uses local paths. All listed model files must verify. Tokenizer SHA-256 was recorded after verifying its publisher Git object ID.
6. Run `scripts/mac-python -m pytest -q`. Local embedding tests skip without the weights. Then run `scripts/mac-python -m airie.inference 1` and repeat with 2 to check both load paths sequentially. The server closes after each smoke test.
7. Development search uses `scripts/mac-python -m experiments.retrieve development` and protects an existing output from replacement. Model comparisons use `scripts/mac-python -m experiments.compare 1` then 2. Summarize using `scripts/mac-python -m experiments.summarize artifacts/e6/*/1 artifacts/e6/*/2`. Do not repeat a completed run to improve the score.

The preflight inventory command is specific to the original Mac cache. A new checkout needs the cached wheels for scripts/check_mac.py. Its --sync mode rebuilds that cache after verifying publisher hashes. Use scripts/mac-python as the interpreter. Never treat a command exit status alone as release evidence.
