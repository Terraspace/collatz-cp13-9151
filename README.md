# CP13-XA3: an exact 0.9151 exponent for Collatz predecessor sets

**Source release v0.9151 | 11 December 2026**

For each fixed positive integer `a` not divisible by three, the manuscript proves a lower bound `pi_a(X) >= c_a X^0.9151` for sufficiently large `X`, with `c_a > 0`, using an exact finite residue certificate and a direct inverse-tree argument. Here `pi_a` counts distinct positive integers below `X` whose shortcut Collatz orbit reaches `a`; the bound also applies to the ordinary Collatz map.

The level-20 certificate has 1,162,261,467 positive integer weights. Ten exact upper witnesses exclude every higher tick of the 0.0001 exponent grid through 1 for this **fixed finite system**. The original checker and a separately implemented AI-assisted clean-room checker both recorded PASS on all eleven witnesses. The latter also reconstructed the analytic proof. No human peer review, formal proof assistant replay, priority claim, density-one claim or proof of the Collatz conjecture is asserted.

| Level | Recorded grid maximum | Full weights |
|---:|---:|---:|
| 12 | 0.8531 | 177,147 |
| 13 | 0.8630 | 531,441 |
| 14 | 0.8724 | 1,594,323 |
| 15 | 0.8812 | 4,782,969 |
| 16 | 0.8892 | 14,348,907 |
| 17 | 0.8966 | 43,046,721 |
| 18 | 0.9032 | 129,140,163 |
| 19 | 0.9094 | 387,420,489 |
| **20** | **0.9151** | **1,162,261,467** |

Levels 12–15 were also independently corroborated numerically. Only the eleven level-20 witnesses received the recorded independent exact replay described here. The earlier 0.8501 baseline is included for a small standalone exact replay.

## 1. Evidence and publication status

- [Paper (PDF)](paper.pdf) and [editable LaTeX](paper.tex).
- [Original independent review](independent_verification/REPORT.md), with the reviewer’s verifier, receipts, logs, tests and separate solver preserved byte-for-byte.
- [Review addendum](REVIEW_ADDENDUM.md): corrections to the original review’s continuous-threshold wording and legacy replay runner.
- [Pinned certificate index](evidence/certificate_index.json) and original [solver report](evidence/CP13XA_SOLVER_REVIEW.md).
- [Reproducibility guide](REPRODUCIBILITY.md), [release notes](RELEASE_NOTES.md) and [citation metadata](CITATION.cff).

**GitHub release URL:** pending owner publication (`collatz-cp13-9151`, tag `v0.9151`).

**Certificate archive DOI:** pending deposit. The source release includes the complete mathematical description and original recorded receipts, but not the 124.12 GiB of binary arrays. The original arrays were independently replayed on the owner’s machine; they have not yet been publicly deposited. Until then, a third party can check the small baseline and regenerate candidate certificates, but cannot freshly replay the exact original level-20 payloads from this repository alone. An archive DOI and retrieval instructions will be added without changing the original evidence.

## 2. Install and quick checks (no large downloads)

64-bit Python is required. The independent replay used Python 3.14.3, NumPy 2.4.4 and psutil 7.2.2. `requirements.txt` pins that environment. Packaging tests were also run with Python 3.13 and NumPy 2.3.5 (see `evidence/RELEASE_VALIDATION.txt`). Use a compatible 64-bit Python interpreter and matching NumPy wheel. `requirements-minimum.txt` preserves the original less restrictive generator requirements; use it only if the pinned environment is unavailable, and record the actual versions.

Windows (Command Prompt):

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
set PYTHONOPTIMIZE=
python -m pip install -r requirements.txt
```

Linux/macOS shell:

```sh
python3 -m venv .venv
. .venv/bin/activate
unset PYTHONOPTIMIZE
python -m pip install -r requirements.txt
```

Then, from the repository root (all platforms):

```sh
python check_release.py
python verify_milestone.py --metadata-only
python replay_independent.py --recorded-only
python -m unittest discover -s tests -v
python -E -B independent_verification/selftest.py
python source/CP13XA/baseline/verify_kl8501.py
```

Expected: `SHA256 PASS`, `RECORDED_PASS_ONLY`, `RECORDED_INDEPENDENT_PASS_ONLY`, passing release tests, `SELFTEST PASS`, and an exact 0.8501 baseline `PASS`. These checks do **not** replay the level-20 weight arrays. The baseline and self-test do perform fresh small exact checks. Never run the original clean-room checker with `python -O`, `-OO`, or `PYTHONOPTIMIZE` set: it uses assertions for essential validations.

## 3. Replay the original level-20 certificates

When the separate data deposit is available, obtain its immutable manifests and arrays and unpack them so that `certificates/<attempt-id>/certificate.json` and its `c.npy` (and `d.npy` for upper witnesses) are present. Do not reformat the original manifests or regenerate those files in place. Verify the data archive’s SHA256SUMS with `python check_release.py PATH_TO_DATA_ROOT`.

Set `--certificates` to the directory that contains the eleven attempt-ID folders. Both the flat archive layout and the original local `attempts/<id>/certificate/` layout are supported. For a full replay using the original exact checker, followed by the independent implementation:

```sh
python verify_milestone.py --certificates certificates --receipt fresh_original.json
python replay_independent.py --certificates certificates --receipts fresh_cleanroom
```

Expected final statuses are `PASS` (mode `fresh_exact_replay`) and `FRESH_INDEPENDENT_PASS`. Choose new receipt paths for every replay; failures stop execution. The wrappers compare each actual manifest hash and fresh result against the pinned index. Do not use the original reviewer’s `replay_all.py` as evidence of a fresh replay: it can skip existing receipts. The new wrapper launches the original checker with assertions enabled and checks its output.

For the lower theorem only, the lower witness (about 8.66 GiB) is sufficient:

```sh
python verify_milestone.py --certificates certificates --lower-only --receipt fresh_lower.json
python replay_independent.py --certificates certificates --lower-only --receipts fresh_lower_cleanroom
```

These lower-only modes make no grid-optimality replay claim. The original upper witnesses are needed for the full grid result. Fresh regenerated witnesses may have different byte hashes; they are checked with the general checker, not the pinned milestone wrapper.

## 4. Build the native generator and reproduce from scratch

The checker needs no C++ compiler; the XA3 numerical generator does. Use 64-bit GCC with C++20, OpenMP and unsigned `__int128` support. On Windows, install MSYS2 UCRT64 GCC (`pacman -S mingw-w64-ucrt-x86_64-gcc` from the UCRT64 shell). On Linux, install GCC/G++ with OpenMP. macOS is not a tested native build target; use a GCC build with OpenMP if available.

Windows Command Prompt:

```cmd
cd source
build_cp13xa3.cmd
python -m unittest -v test_cp13xa3
```

Linux:

```sh
cd source
sh build_cp13xa3.sh
python -m unittest -v test_cp13xa3
```

Both tests build or exercise the native executable, compare the cycle and streaming kernels, generate and exactly verify new small witnesses, and check memory estimates. Then, still in `source/`, use a dedicated new run directory on the same disk as the repository:

```sh
python cp13xa3.py --run CP13XA/runs/reproduction baseline
python cp13xa3.py --run CP13XA/runs/reproduction preflight --level 20
python cp13xa3.py --run CP13XA/runs/reproduction sweep --min-level 12 --max-level 20 --max-attempts 300 --iterations 240 --seconds 1200 --threads 8 --recorded-history
python cp13xa3.py --run CP13XA/runs/reproduction status
python cp13xa3.py --run CP13XA/runs/reproduction verify-all
python cp13xa3.py --run CP13XA/runs/reproduction review-pack
```

Preflight must pass before the large run. The streaming level-20 generator estimates 6.023 GiB of working allocation (OS cache and overhead extra); the verifier needs additional memory and disk bandwidth. The original eleven final arrays alone require 124.12 GiB; a complete multi-level sweep and its temporary work files require substantially more disk. Allow several hundred GiB, monitor resources and retain all successful attempts. A preflight is not a resource reservation. Do not run two writers against the same run directory.

`--recorded-history` skips historical full payload replays, but new certificates are always exactly checked. `verify-all` forces a fresh check of stored certificates. Omit `--recorded-history` for full historical replay during generation too. A sweep can stop with unresolved ticks or resource limits; inspect its report, increase the attempt/iteration budget if appropriate and resume in the same directory. Never interpret `unknown` as infeasible. Numerical convergence, exact grid outcome and byte-for-byte regenerated arrays are not guaranteed on another machine. Successful new certificates can be verified using `python cp13xa3.py verify PATH_TO_NEW_CERTIFICATE`.

Independent numerical corroboration, from repository root:

```sh
python independent_verification/solver/solver.py 12 13 14 15
```

This separate solver writes local NPY arrays and estimates finite thresholds using float64 iteration and bisection. It is not a proof or an exhaustive grid solver. The old READMEs under `source/` are historical provenance (they mention local lab components not distributed here); follow the current instructions above instead.

## 5. Owner: export the original certificate data for DOI deposit

Stop numerical solver writers. Run from the source repository root on the machine with the original arrays:

```cmd
python assemble_milestone.py --run D:\collatz_lab\CP13XA\runs\main --dest D:\CP13_9151_data --data-only
```

The data-only exporter validates all eleven manifest pins, copies the original bytes to a new staging directory, performs a fresh exact replay, records a receipt and writes SHA256SUMS. It does not modify the run or reuse PASS metadata as a substitute for replay. Allow at least 130 GiB free for the copy; `--zip` adds an uncompressed ZIP64 archive and roughly doubles the space requirement. Choose a new destination; inspect any partial output if a check fails. Without `--data-only` the script also copies the checksum-pinned source files (not `.git`, secrets or untracked/generated files). Use an unchanged release source directory when assembling.

Do not put large NPY files, warm checkpoints or ZIP64 data archives in ordinary Git commits. Deposit the immutable data separately; provider file-size limits, access terms, license and DOI metadata must be confirmed before upload. The data-only output can be verified with `python check_release.py D:\CP13_9151_data` and either replay wrapper pointing to its `certificates` directory.

## 6. Build the manuscript

Use a LaTeX distribution with `geometry`, AMS maths, `booktabs` and `hyperref`:

```sh
pdflatex -interaction=nonstopmode -halt-on-error paper.tex
pdflatex -interaction=nonstopmode -halt-on-error paper.tex
```

The distributed PDF has been built from this LaTeX source. A local rebuild may differ byte-for-byte (TeX version, timestamps, PDF IDs); do not expect the original PDF checksum to survive rebuilding. Build in a copy or restore the distributed PDF before checking the release hashes.

## 7. Publish and cite

Suggested repository: `collatz-cp13-9151`; suggested immutable source tag: `v0.9151`. Extract the ZIP into a clean folder. Preserve file bytes (`.gitattributes` disables line-ending conversion) and check the source hashes before committing. Retain the earlier review tag if it has already been published. Inspect the staged files and confirm author attribution and code/data license before making a public release. No license grant is presumed; the manuscript and citation metadata retain the existing project byline until the owner confirms the final author name(s).

```sh
git init
git add .
git diff --cached --stat
git commit -m "CP13-XA3: independently replayed level-20 certificate (0.9151)"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/collatz-cp13-9151.git
git push -u origin main
git tag v0.9151
git push origin v0.9151
```

Use `CITATION.cff` for citation metadata. The final archive DOI will be added to the README, citation metadata and a dated manuscript revision once deposited; do not rewrite the tagged source release or original receipts. A revised release must have its own refreshed checksum inventory.

## 8. Claim boundary

The upper witnesses establish a maximum on the specified discrete grid, not a continuous threshold and not an upper bound on other proof methods. They certify individual closed real intervals, with possible gaps between the intervals. The lower bound is sublinear and does not establish positive lower density, density one, universal convergence or exclusion of other cycles. Related results in the literature are acknowledged in the paper; no comprehensive novelty or priority audit is claimed. Independent AI-assisted mathematical reconstruction and software replay are valuable corroboration, not human peer review.
