# CP13-XA3: an exact 0.9151 exponent for Collatz predecessor sets

**Publication revision v0.9151.2 | 12 December 2026**

For each fixed positive integer `a` not divisible by three, the manuscript proves a lower bound `pi_a(X) >= c_a X^0.9151` for sufficiently large `X`, with `c_a > 0`, using an exact finite residue certificate and a direct inverse-tree argument. Here `pi_a` counts distinct positive integers below `X` whose shortcut Collatz orbit reaches `a`; the bound also applies to the ordinary Collatz map.

The level-20 certificate has 1,162,261,467 positive integer weights. Ten exact upper witnesses exclude every higher tick of the 0.0001 exponent grid through 1 for this **fixed finite system**. The original checker and a separately implemented AI-assisted clean-room checker both recorded PASS on all eleven witnesses. The latter also reconstructed the analytic proof. No human peer review, formal proof assistant replay, priority claim, density-one claim or proof of the Collatz conjecture is asserted.

Levels 12–15 were also independently corroborated numerically. Only the eleven level-20 witnesses received the recorded independent exact replay described here. The earlier 0.8501 baseline is included for a small standalone exact replay.

## 1. Evidence and publication status

- [Paper (PDF)](paper.pdf) and [editable LaTeX](paper.tex).
- [Original independent review](independent_verification/REPORT.md), with the reviewer’s verifier, receipts, logs, tests and separate solver preserved byte-for-byte.
- [Review addendum](REVIEW_ADDENDUM.md): corrections to the original review’s continuous-threshold wording and legacy replay runner.
- [Pinned certificate index](evidence/certificate_index.json) and original [solver report](evidence/CP13XA_SOLVER_REVIEW.md).
- [Reproducibility guide](REPRODUCIBILITY.md), [release notes](RELEASE_NOTES.md) and [citation metadata](CITATION.cff).

**Code:** https://github.com/Terraspace/collatz-cp13-9151

**Original certificate dataset (CC BY 4.0):** https://doi.org/10.5281/zenodo.25101833 — version 1.0.0. The source repository does not include the large arrays; the published deposit provides the original witnesses separately.

## 2. Install and quick checks (no large downloads)

64-bit Python is required. The independent replay used Python 3.14.3, NumPy 2.4.4 and psutil 7.2.2. `requirements.txt` pins that environment. Use a compatible 64-bit Python interpreter and matching NumPy wheel. `requirements-minimum.txt` preserves the original less restrictive generator requirements; use it only if the pinned environment is unavailable, and record the actual versions.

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
python -E -B independent_verification/selftest.py
python source/CP13XA/baseline/verify_kl8501.py
```

Expected: `SHA256 PASS`, `RECORDED_PASS_ONLY`, `RECORDED_INDEPENDENT_PASS_ONLY`, `SELFTEST PASS`, and an exact 0.8501 baseline `PASS`. These checks do **not** replay the level-20 weight arrays. The baseline and self-test do perform fresh small exact checks. Never run the original clean-room checker with `python -O`, `-OO`, or `PYTHONOPTIMIZE` set: it uses assertions for essential validations.

## 3. Replay the original level-20 certificates

Download `CP13_9151_metadata.zip` and the eleven attempt-ID certificate ZIPs from the [Zenodo dataset](https://doi.org/10.5281/zenodo.25101833), along with `ARCHIVE_SHA256SUMS.txt` if present in the deposit. Allow sufficient space for both the downloads and extracted files (about 249 GiB combined for the uncompressed archives and arrays, plus overhead). If using only the lower witness, download the metadata and `20261211T162031-f169bb1343.zip` instead.

Before extraction, compare each downloaded ZIP's SHA-256 with the archive inventory (on Linux, run `sha256sum -c ARCHIVE_SHA256SUMS.txt` in the download directory when all archives are present; on Windows, use `Get-FileHash -Algorithm SHA256` on each ZIP and compare to the listed digest). If the archive inventory is unavailable, the extracted data and certificate manifests still provide pinned SHA-256 checks.

Extract the metadata ZIP and all downloaded certificate ZIPs into **the same new data directory**, preserving relative paths. The resulting full layout includes `SHA256SUMS`, `evidence/certificate_index.json` and `certificates/<attempt-id>/certificate.json` alongside `c.npy` (and `d.npy` for upper witnesses). Do not reformat the original manifests or regenerate their files in place. From the source repository, verify the extracted full data inventory using `python check_release.py "PATH_TO_DATA_ROOT"`. That full inventory check requires all eleven certificates; for a lower-only download use the pinned lower-only replay below instead.

Set `--certificates` to the directory that contains the eleven attempt-ID folders. Both the flat archive layout and the original local `attempts/<id>/certificate/` layout are supported. For a full replay using the original exact checker, followed by the independent implementation (replace `PATH_TO_DATA_ROOT` with the extracted directory):

```sh
python verify_milestone.py --certificates "PATH_TO_DATA_ROOT/certificates" --receipt fresh_original.json
python replay_independent.py --certificates "PATH_TO_DATA_ROOT/certificates" --receipts fresh_cleanroom
```

Expected final statuses are `PASS` (mode `fresh_exact_replay`) and `FRESH_INDEPENDENT_PASS`. Choose new receipt paths for every replay; failures stop execution. The wrappers compare each actual manifest hash and fresh result against the pinned index. Do not use the original reviewer’s `replay_all.py` as evidence of a fresh replay: it can skip existing receipts. The new wrapper launches the original checker with assertions enabled and checks its output.

For the lower theorem only, the lower witness (about 8.66 GiB) is sufficient:

```sh
python verify_milestone.py --certificates "PATH_TO_DATA_ROOT/certificates" --lower-only --receipt fresh_lower.json
python replay_independent.py --certificates "PATH_TO_DATA_ROOT/certificates" --lower-only --receipts fresh_lower_cleanroom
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

The native tests exercise the built executable, compare the cycle and streaming kernels, generate and exactly verify new small witnesses, and check memory estimates. Then, still in `source/`, use a dedicated new run directory on the same disk as the repository:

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

This separate solver writes local NPY arrays and estimates finite thresholds using float64 iteration and bisection. It is not a proof or an exhaustive grid solver. The old READMEs under `source/` are historical provenance; follow the current instructions above instead.

## 5. Scaling outlook

![Recorded exponents and heuristic projections](docs/exponent_projection.png)

| Level | Status | Anchored β | Slowing β | Weights | Stream GiB | Jacobi GiB | Lower GiB | Upper GiB |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|
| 12 | Recorded | 0.8531 | 0.8531 | 177,147 | 0.251 | 0.253 | 0.001 | 0.002 |
| 13 | Recorded | 0.8630 | 0.8630 | 531,441 | 0.253 | 0.259 | 0.004 | 0.005 |
| 14 | Recorded | 0.8724 | 0.8724 | 1,594,323 | 0.258 | 0.278 | 0.012 | 0.016 |
| 15 | Recorded | 0.8812 | 0.8812 | 4,782,969 | 0.274 | 0.333 | 0.036 | 0.048 |
| 16 | Recorded | 0.8892 | 0.8892 | 14,348,907 | 0.321 | 0.499 | 0.107 | 0.143 |
| 17 | Recorded | 0.8966 | 0.8966 | 43,046,721 | 0.464 | 0.998 | 0.321 | 0.428 |
| 18 | Recorded | 0.9032 | 0.9032 | 129,140,163 | 0.891 | 2.495 | 0.962 | 1.283 |
| 19 | Recorded | 0.9094 | 0.9094 | 387,420,489 | 2.174 | 6.985 | 2.887 | 3.849 |
| 20 | Recorded | 0.9151 | 0.9151 | 1,162,261,467 | 6.023 | 20.456 | 8.660 | 11.546 |
| 21 | Projected | 0.9206 | 0.9204 | 3,486,784,401 | 17.569 | 60.867 | 25.979 | 34.638 |
| 22 | Projected | 0.9257 | 0.9252 | 10,460,353,203 | 52.207 | 182.100 | 77.936 | 103.914 |
| 23 | Projected | 0.9304 | 0.9297 | 31,381,059,609 | 156.121 | 545.800 | 233.807 | 311.743 |
| 24 | Projected | 0.9349 | 0.9338 | 94,143,178,827 | 467.864 | 1636.900 | 701.421 | 935.228 |
| 25 | Projected | 0.9391 | 0.9377 | 282,429,536,481 | 1403.093 | 4910.199 | 2104.264 | 2805.685 |
| 26 | Projected | 0.9430 | 0.9412 | 847,288,609,443 | 4208.778 | 14730.098 | 6312.792 | 8417.056 |

Both scenarios are anchored at the recorded level-20 value 0.9151. Let `g_k = 1-beta_k`. The primary scenario uses the least-squares slope of `log(g_k)` over levels 16–20, giving `q = 0.935695093` and `g_(20+h) = 0.0849*q^h`. The observed successive gap ratios are not constant: they range from about 0.9310 to 0.9371. A sensitivity scenario starts with `q_last = g_20/g_19 = 0.937086093` and increases that ratio by 0.001 per additional level: `g_(20+h) = 0.0849*product(q_last + 0.001*j, j=1..h)`. The increment is an illustrative assumption, not a fitted law. Neither scenario is a certified bound, confidence interval, feasibility guarantee or evidence of convergence to one. All RAM figures are allocation estimates, not measured peak usage. With `R=3^(k-1)` and `L=R/3`, stream RAM is `16L + 256 MiB`, Jacobi RAM is `16R + 8L + 256 MiB`, lower payload is `8R` bytes, and upper payload is `8(R+L)` bytes (NPY headers excluded). Disk columns are per certificate, not total sweep usage. The recorded level-20 eleven-witness payload is 124.12 GiB including NPY headers. Temporary files, checkpoints, other attempts, OS cache and verification require additional resources. The driver limits estimated RAM to 70% of available RAM.

**Implementation limit:** the XA3 driver, C++ kernel and exact checker enforce a hard maximum of level 21; level 21 has not been certified here. Levels 22–26 are hypothetical extrapolations requiring audited changes to bounds, indexing, integer arithmetic and file I/O, and fresh tests and verification. The original clean-room replay is scoped to level 20. Increasing a constant or installing more RAM alone is not a validated extension. A 1 TiB server may accommodate level 24 streaming allocations under the memory model, but not level 25; neither runtime nor success is guaranteed.

To regenerate the figure and CSV, install Matplotlib in a separate Python environment with NumPy and run `python docs/generate_projection.py`.

## 6. Build the manuscript

Use a LaTeX distribution with `geometry`, AMS maths, `booktabs`, `graphicx`, `float` and `hyperref`:

```sh
pdflatex -interaction=nonstopmode -halt-on-error paper.tex
pdflatex -interaction=nonstopmode -halt-on-error paper.tex
```

The distributed PDF has been built from this LaTeX source. A local rebuild may differ byte-for-byte (TeX version, timestamps, PDF IDs); do not expect the original PDF checksum to survive rebuilding. Build in a copy or restore the distributed PDF before checking the release hashes.

## 7. Citation and licensing

Cite John Hankinson, *CP13-XA3: Exact Level-20 Collatz Predecessor Certificates for Exponent 0.9151*, dataset version 1.0.0, Zenodo, 2026, https://doi.org/10.5281/zenodo.25101833. For the manuscript and source revision, see [CITATION.cff](CITATION.cff). Original project software is licensed under the [MIT License](LICENSE) (see [licence scope](LICENSING.md)). The archived dataset remains CC BY 4.0. The separately supplied independent review and clean-room implementation are preserved under their existing terms; this licence does not relicense third-party material or the manuscript.

## 8. Claim boundary

The upper witnesses establish a maximum on the specified discrete grid, not a continuous threshold and not an upper bound on other proof methods. They certify individual closed real intervals, with possible gaps between the intervals. The lower bound is sublinear and does not establish positive lower density, density one, universal convergence or exclusion of other cycles. Related results in the literature are acknowledged in the paper; no comprehensive novelty or priority audit is claimed. Independent AI-assisted mathematical reconstruction and software replay are valuable corroboration, not human peer review.
