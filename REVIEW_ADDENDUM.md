# Release maintainer's review addendum (11 December 2026)

The original Claude review is retained byte-for-byte under `independent_verification/`, including its SHA256SUMS. All 24 listed review files passed their supplied hashes, and all eleven receipts agree with the original certificate index. The independent reviewer reported PASS for the analytical proof, lower certificate, ten upper witnesses, grid coverage and literature scope. The public reproducibility verdict was REPAIR because the payloads were still local. This release does not represent a new level-20 replay on the maintainer's packaging environment.

## Clarifications

- Section 3.3 and Section 7 of the independent report suggest a continuous threshold in [0.9151, 0.9152). That inference is not established by these witnesses alone. The covered integer tick intervals leave real gaps between adjacent intervals. No global monotonicity of feasibility has been proved here. The paper claims only the discrete maximum (within the grid through one), and individual real intervals certified by the upper witnesses.
- The clean-room checker uses Python assertions for essential checks. Never run it under `python -O`, `-OO`, or with `PYTHONOPTIMIZE` set. The original `replay_all.py` skips existing receipts, does not require successful subprocess exit, and does not inspect fresh receipt status before printing ALL DONE. The new `replay_independent.py` wrapper requires fresh receipts, checks the pinned manifest and compares exact outcomes, and returns failure on any error. The supplied checker is preserved, not rewritten.
- The original review's exact lower and upper passes are unchanged. Same hardware and OS, separately written AI-assisted implementations, no human peer review or formal Lean proof. Level 20 was not independently optimized numerically; levels 12-15 were numerically corroborated. Earlier levels' exact arrays were not independently replayed.
- Dependencies are pinned in `requirements-review.txt` to the reported review environment. The generator's historical minimum dependencies are retained separately in `requirements.txt`.
- No priority assertion. The literature review was limited to the manuscript references.
- Author attribution and license remain owner decisions; no license grant is assumed. The manuscript retains the original project byline pending confirmation.
