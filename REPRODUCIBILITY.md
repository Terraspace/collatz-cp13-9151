# Reproducibility and trust boundary

## Verification modes

| Mode | Command | Meaning |
|---|---|---|
| Distribution integrity | `python check_release.py` | SHA-256 of each listed source file; not a certificate proof. |
| Recorded owner metadata | `python verify_milestone.py --metadata-only` | Reconciles original report, pinned manifests and tick coverage. |
| Recorded clean-room receipts | `python replay_independent.py --recorded-only` | Reconciles the original independent PASS receipts with the pinned index. |
| Fresh baseline / corruption tests | See README section 2 | Replays small exact arrays and tests acceptance/rejection. |
| Fresh original replay | `python verify_milestone.py --certificates certificates --receipt fresh_original.json` | Hashes and checks every original array and row, then compares actual results to the pins. |
| Fresh clean-room replay | `python replay_independent.py --certificates certificates --receipts fresh_cleanroom` | Runs the separately written checker on each original payload, checks process exit and fresh receipt content. |
| Regeneration | See README section 4 | New numerical candidates followed by exact integer checking. Not guaranteed to reproduce identical arrays. |

The original reviewer code is not modified. The release wrapper invokes it with `-E -B`, removes `PYTHONOPTIMIZE` and `CP13_LEVEL` from the subprocess environment, refuses optimized wrapper execution, requires a new receipt directory, checks the manifest hash and contents before accepting a fresh PASS, and compares the actual row count, coefficients, minimum slack and lift gaps to the index. The original historical `replay_all.py` is preserved solely as provenance; it can reuse receipts and should not be used to assert a fresh replay.

## Exact certificate inventory

The immutable index is `evidence/certificate_index.json`. One lower witness covers tick 9151, ten upper witnesses cover ticks 9152–10000. Each full array contains `3^19` little-endian signed int64 weights; each upper witness also contains a reduced `3^18` array. The full array files occupy about 8.66 GiB per witness, reduced arrays about 2.89 GiB. Eleven full arrays and ten reduced arrays total 124.12 GiB (excluding manifests). Files contain NPY headers; preserve those too. The archive manifest hash pins the exact bytes of `certificate.json`, which in turn pins each NPY file hash.

The reported clean-room replay checked 12,784,876,137 rows, 3,874,204,890 strict lift gaps and all 33 rational coefficients, in approximately 41.6 minutes on Windows with 31.9 GiB RAM. The reviewer reported peak memory around 6 GiB. This is not a guarantee of runtime on another machine. The original checker and the clean-room checker have different memory/access patterns.

If only the lower witness is available, use `--lower-only` in either wrapper. Only a full replay supports the original finite-grid optimum. `python check_release.py PATH_TO_DATA_ROOT` verifies the data archive hashes, not mathematical row inequalities. To verify a fresh certificate generated on another system, use the general checker, which accepts independently generated valid arrays rather than requiring the original manifest pin.

## Provenance and reproducibility limits

- The mathematical paper provides the direct mass/counting argument, the exact residue inequalities and the upper-witness contradiction. Review the proof, not merely a PASS string.
- The original review (all 25 files including its own 24-entry hash inventory) is preserved byte-for-byte. See `REVIEW_ADDENDUM.md` for scoped corrections.
- The source release contains no original level-20 arrays; their public archive is https://doi.org/10.5281/zenodo.25101833. The maintainer's packaging environment did not perform a fresh level-20 replay. It did verify the recorded receipts and run smaller exact tests.
- The independent reviewer used the same physical machine as the original generator but separately wrote its numerical and exact checking implementations. No human peer review or proof-assistant formalization is claimed.
- The historical generator supports levels 12–21; the native kernel supports 3–21 for tests. See [scaling model](docs/projection_notes.md) for explicitly hypothetical higher-level estimates; no higher-level feasibility claim is made. The clean-room witness replay is deliberately scoped to level 20; its original small self-test sets its level override internally.
- Original project software is licensed under the [MIT License](LICENSE) (see [licence scope](LICENSING.md)). The archived dataset remains CC BY 4.0. The separately supplied independent review and clean-room implementation are preserved under their existing terms; this licence does not relicense third-party material or the manuscript.

## Archived data layout

The published deposit uses a metadata ZIP and eleven certificate ZIPs, with paths rooted at the same extracted data directory. See [README section 3](README.md#3-replay-the-original-level-20-certificates) for retrieval and verification instructions. The retained `assemble_milestone.py --data-only` script can reproduce the full local archival layout from the original solver run; the public deposit makes that local run unnecessary for replay.
