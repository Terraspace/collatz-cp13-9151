# Super Stonker XA3 + XA4/XA5 research starter

Extract into D:\collatz_lab. This is an additive overlay: cp13xa.py, cp13xa2.py, their executables and all existing certificates remain unchanged. New XA3 executable/driver share the same ledger and lock. Never run XA2 and XA3 writers concurrently. No API calls or autolab database changes are made by the numerical tools.

## 1. Build and test (Windows cmd)

    cd /d D:\collatz_lab
    build_cp13xa3.cmd
    python -m unittest -v test_cp13xa3
    python cp13xa3.py status
    python cp13xa3.py preflight --level 20

Use MSYS2 UCRT64 GCC as for XA2. Linux: sh build_cp13xa3.sh. Native level range 3..21; driver search 12..21. GCC unsigned 128-bit modular multiplication fixes jump overflow at level 21. New verifier is the existing independent-of-generator XA2 checker with its level range extended; it is NOT a clean-room third implementation. The certificate format, exact inequalities and coefficient rules are unchanged.

Stream kernel groups all three lifted cycles over the reduced permutation, each block writing disjoint reduced indices. Both numerical and reconstruction phases use two L-sized arrays; reconstruction traverses the full cycle three times, emitting one contiguous slab per pass. It deliberately trades extra reconstruction arithmetic for lower RAM and sequential I/O. Candidate output is byte-identical to the dense cycle algorithm for the same checkpoint in tested cases. Float iteration partition differs; exact checking remains required. The 32-term lookahead is not a proof. Estimated stream allocation = 16*L + 256 MiB, L=3^(k-2). OS file-cache residency, Python overhead and Windows throughput can differ; preflight is not a reservation. Level 20/21 full-sized runs have NOT been tested in this environment.

## 2. Level 20

First preserve your L19 milestone, including its actual arrays. With enough RAM and disk, run a singleton pilot:

    python cp13xa3.py point --level 20 --tick 9150 --iterations 240 --seconds 1200 --threads 8 --recorded-history
    python cp13xa3.py status

9150 is an empirical near-boundary probe, not a proved feasible exponent. Then sweep:

    python cp13xa3.py sweep --min-level 20 --max-level 20 --max-attempts 300 --iterations 240 --seconds 1200 --threads 8 --recorded-history
    python cp13xa3.py status
    python cp13xa3.py review-pack

The optional --recorded-history uses prior PASS records with manifest/header/size checks rather than fresh historical payload replay. Use only if you accept the prior locally verified ledger; omit for full historical replay before extending. All NEW certificates always have their hashes and every row independently checked before publication. `verify-all` forces fresh replay of all stored certificates (slow). `status` and `review-pack` stay metadata-only. Solver still keeps 70% of currently available RAM as the safe allowance. No level 21 launch until level 20 succeeds and preflight passes. For Windows problems, report stdout, stderr, and free RAM; do not delete certificate directories. Fallback --kernel cycle or jacobi requires much more RAM.

## 3. XA4 analysis (separate cmd, preferably before/after the heavy solver)

    set OPENBLAS_NUM_THREADS=1
    set OMP_NUM_THREADS=1
    python cp13xa4.py --min-level 12 --max-level 15 --ranks 4 8 16 32 --backoff 0 5 20 100 --save-models

Reads highest recorded lower certificate at each level, writes CP13XA4\XA4_ANALYSIS.json and optional NPZ cores. No edits to certificates, no calls to models. Includes raw/log TT-SVD and log-refinement-factor TT-SVD, singular spectra, relative errors, exact all-row failures/minimum slack for rounded candidates and a held-out previous-factor prediction. Factor models require the actual parent, so are not standalone compression. This is a dense empirical analysis (initial max level 17 and memory guard), not a compressed verifier. Use higher ranks later if evidence warrants it. Do not run heavy XA4 or sandbox workloads simultaneously with L20 if RAM is tight. Upload XA4_ANALYSIS.json and usual CP13XA_REPORT.json / CP13XA_SOLVER_REVIEW.md after each phase. The included pilot covers archived L12-14; no compressed candidate passed.

## 4. Optional researcher (XA5)

We have enough context now; the researcher is useful for exact mathematical derivations rather than running the dense solver. The package includes a six-task pinned audit and append-only corpus installer. Stop the existing AI lab, back up its database and inspect its existing review hold before starting. Do not reinitialize or change its budget. Acknowledge the prior checkpoint only after owner inspection, using the existing review command/help if needed. Then:

    python xa45_install.py
    python -m autolab knowledge-sync
    python -m autolab audit-clear --note "Archive prior audit; begin XA4/5 symbolic refinement; no prior acceptance changed"
    python -m autolab focus --file XA45_focus.md --rounds 6
    python -m autolab audit-start --file XA45_audit_plan.json
    python -m autolab audit-preflight
    python -m autolab review-status

If no prior active audit exists, continue; stop on other errors. Verify existing budget, three-round review cadence, and pinned audit preflight. Only if everything passes and you want paid researcher calls:

    python -m autolab auto --rounds 6 --live --verbose

Do not bypass review/budget holds. No live calls made in preparing this package. Installer synthetic test only; actual local audit preflight remains required. After review, export report, manuscript and proof audit as usual. The scope is fixed-grammar symbolic certificates, not general Collatz convergence or literature priority.
