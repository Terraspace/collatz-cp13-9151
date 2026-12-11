# v0.9151 — 11 December 2026

Final source release for the independently replayed CP13-XA3 level-20 checkpoint. The original large certificate data deposit and DOI are pending.

## Result

- Exact lower witness at tick 9151, minimum row slack 32, and ten upper witnesses covering ticks 9152–10000. Every original level-20 witness was independently replayed and reported PASS.
- The reviewer reconstructed the analytical proof and independently numerically corroborated levels 12–15. The paper incorporates the editorial mathematical clarifications (notation, positivity, nonperiodic vertices, strict cutoff) and reports the exact scope of the review.
- Corrected continuous-threshold language: only grid maximality and the individual real intervals follow from the witnesses; no continuous optimum or novelty claim.

## Reproducibility improvements

- Original independent verifier, report, tests, numerical solver, receipts and logs retained unchanged.
- Fresh-replay wrapper checks pinned manifest hashes, successful subprocess execution, fresh PASS receipts, exact metadata and nonzero strict lift gaps. It disables Python optimization for the assertion-based original checker, and supports a lower-only replay.
- Owner verifier supports original attempts directories and flat archival certificate directories, as well as lower-only replay; metadata-only output remains distinctly labeled.
- Assembly copies only checksum-pinned source files, supports a separate data-only deposit, checks available disk, never writes to original arrays, replays before declaring completion and produces SHA-256 inventory.
- Added cross-platform source integrity checker, release regression tests, pinned dependencies, native build/reproduction instructions, LaTeX source, Git line-ending preservation and citation metadata.

## Limitations

The original reviewer assigned REPAIR to public reproducibility because the arrays were still local. Dependency/replay instructions are improved in this release, but that verdict is not silently changed to PASS: public access to the original payloads and archival DOI remain outstanding. The packaging environment ran small exact and native tests and compared recorded receipts, not the original level-20 payloads. The manuscript retains the project byline; confirm author attribution and licensing before public release. No priority, human peer review, positive density or Collatz conjecture claim.
