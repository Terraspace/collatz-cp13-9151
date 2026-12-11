# CP13-XA2 — Super Stonker native solver

Requires the existing CP13XA v1 installation and its baseline files. Extract this ZIP into D:\collatz_lab. No init, no database/schema upgrade, no overwrite of v1 scripts or certificate files. Stop the old solver first. The new driver uses the SAME run directory and certificate schema; do not run both writers simultaneously. All local search is offline.

## Build on Windows (64-bit GCC/OpenMP)
From your usual CMD:

    cd /d D:\collatz_lab
    build_cp13xa2.cmd

If GCC is unavailable, install MSYS2 (e.g. `winget install --id MSYS2.MSYS2 -e`), open its UCRT64 terminal, update packages as MSYS2 directs (`pacman -Syu`), then install `pacman -S --needed mingw-w64-ucrt-x86_64-gcc`. Return to normal CMD and run the build script. It detects C:\msys64\ucrt64\bin\g++.exe. For a custom installation put its 64-bit GCC bin directory on PATH. Static linking is used to avoid a separate OpenMP runtime PATH dependency; if your toolchain lacks static libraries, use dynamic linking by removing `-static` and keep the compiler bin directory on PATH at runtime. No fast-math flags. Linux users may run `./build_cp13xa2.sh`.

Run the offline tests (old v1 Python files required):

    python -m unittest -v test_cp13xa2
    python cp13xa2_install.py
    python -m autolab knowledge-sync

## Generate the missing exact level17 lower certificate

    python cp13xa2.py point --level 17 --tick 8966 --threads 8 --iterations 240 --seconds 1200

The default warm-start is appropriate; add --cold only to benchmark a uniform initial vector. 8 threads is a starting suggestion, not hardware-tuned. Existing exact certificates are replayed before extending the ledger, which can take time with large stored files. The previously overlooked v1 retry switch was --retry-unknown; XA2 defaults to retrying unresolved singleton points. Point explicitly attempts a specified point even if it already has a certificate. In this test environment 8966 passed all rows; large generated weights are not bundled. The command above independently recreates them on your PC.

## Level18 lower seed and full sweep

    python cp13xa2.py point --level 18 --tick 9032 --threads 8 --iterations 240 --seconds 1200
    python cp13xa2.py sweep --min-level 18 --max-level 19 --max-attempts 300 --iterations 240 --seconds 1200 --threads 8

The lower point 9032 passed on Linux; higher ticks have not been fully excluded at level18. Sweep establishes the exact grid maxima only if all higher grid points have certified upper exclusions. Unknown results remain unresolved. Resource stops preserve evidence. Repeat sweep with larger --seconds or --iterations if necessary. --kernel jacobi selects a higher-memory reference-style native kernel; default cycle is recommended. --threads 4/8/16 can be compared; memory bandwidth may saturate. --checkpoint-every 10 is default; higher values reduce write overhead. --cold disables warm starts. Default 70% available-RAM guard is retained; --ram-gib can lower, never raise, the cap. Default disk reserve 2 GiB. Upper files at level19 each ~3.85 GiB, so reserve tens of GiB, preferably around 100 GiB for the whole investigation. Do not delete certificates to make a sweep appear complete.

Status / reports:

    python cp13xa2.py status
    python cp13xa2.py review-pack

Results remain in CP13XA\runs\main. Send CP13XA_REPORT.json and CP13XA_SOLVER_REVIEW.md as usual. Old v1 status works through level18 only; use XA2 for any ledger containing level19 records. If Ctrl+C or hard kill leaves RUNNING.lock, first ensure no solver process remains; then remove only that stale lock and resume. Never delete certificate or result records. A hard kill may leave an unfinished attempt directory; periodic checkpoints from matching scopes are reused. Numerical checkpoints are not proof evidence.

## Optional AI review AFTER dense sweep

    python cp13xa2_review.py
    python -m autolab knowledge-sync
    python -m autolab focus --file CP13XA2_focus.md --rounds 3
    python -m autolab audit-start --file CP13XA2_audit_plan.json
    python -m autolab audit-preflight

Only if preflight passes and owner chooses: `python -m autolab auto --rounds 3 --live --verbose`. If an older audit plan remains active, close it with an explicit owner note before activation. No paid API calls in native solver, installer or review preparation. The planned XA3 recursive/compressed solver is not implemented in this release.

## Validation
Linux GCC/OpenMP built and tested. Native arithmetic selftest sampled 10,000 points per level through 19. Offline regression checks compare kernels with old NumPy and exact verifier, replay original 0.8501 baseline, cover retry and corrupt-witness rejection. Actual cold level17 8966: 67 iterations, 23.404s numerical, 30.36s total; exact PASS. Actual level18 9032: interrupted and resumed, exact PASS, final NPY warm replay 12.35s, max RSS 1,346,948 KiB. No level19 full run in 4 GiB test container. No Windows build or performance measurement. Original owner reports and local logs/manifest hashes archived under CP13XA2/checkpoint. Large weight files are intentionally omitted, regenerate locally. The new certificate math does not establish the unrestricted Collatz conjecture or any literature record.
