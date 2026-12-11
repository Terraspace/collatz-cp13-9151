# independent_verification

This is an independent review of CP13-XA3 (level 20, exponent 0.9151), carried out on 11 December 2026. It is self-contained and is meant to be placed in the publication repository as `independent_verification/`.

| Path | Contents |
|---|---|
| `REPORT.md` | The review: verdicts, the mathematical review of every lemma, replay results, hashes, reproducibility and literature findings. |
| `cleanroom_verify.py` | The clean-room exact verifier, written from `paper.tex` alone. Usage: `python cleanroom_verify.py <certificate_dir> <receipt.json>`. |
| `selftest.py` | Self-test. It builds small level-9 certificates and checks that the verifier PASSes valid ones and FAILs three kinds of corruption. |
| `replay_all.py` | Runs the verifier on all 11 certificates listed in `../evidence/certificate_index.json`. Certificate location: `CP13_RUN_DIR`, a directory holding `<id>/certificate/`. |
| `tick_coverage.py` | Checks that the manifests cover the tick grid 9152..10000 exactly once, and that every manifest is pinned by the index. |
| `solver/solver.py` | My separate float64 numerical solver: power iteration with β bisection. It is corroboration only, not proof. Usage: `python solver.py 12 13 14 15`. |
| `receipts/*.json` | One full receipt per certificate. Each records hashes, NPY header facts, exact coefficient tests, min/max values, minimum slack with its index, lift gaps, timings and versions. |
| `logs/replay_all.log` | Complete progress log of the 41.6-minute replay. |
| `logs/selftest.log`, `logs/tick_coverage.log`, `logs/solver_levels_12_15.log` | Logs of the other runs. |
| `logs/environment.txt`, `logs/hardware.txt` | OS, CPU, RAM, Python, NumPy and psutil versions. |
| `SHA256SUMS` | Checksums of every file in this folder. Check with `sha256sum -c SHA256SUMS`. |

Requirements: Python 3.10 or later and NumPy. The review used Python 3.14.3 and NumPy 2.4.4. psutil is needed only to record the environment.

The level-20 arrays (about 124 GiB) are not included. Their SHA-256 hashes are pinned in `REPORT.md` §3.2 and in every receipt.

No claim is made about the Collatz conjecture, nor any claim of a record or of priority.
