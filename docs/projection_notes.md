# Scaling model

Both scenarios are anchored at the recorded level-20 value 0.9151. Let `g_k = 1-beta_k`. The primary scenario uses the least-squares slope of `log(g_k)` over levels 16–20, giving `q = 0.935695093` and `g_(20+h) = 0.0849*q^h`. The observed successive gap ratios are not constant: they range from about 0.9310 to 0.9371. A sensitivity scenario starts with `q_last = g_20/g_19 = 0.937086093` and increases that ratio by 0.001 per additional level: `g_(20+h) = 0.0849*product(q_last + 0.001*j, j=1..h)`. The increment is an illustrative assumption, not a fitted law. Neither scenario is a certified bound, confidence interval, feasibility guarantee or evidence of convergence to one. All RAM figures are allocation estimates, not measured peak usage. With `R=3^(k-1)` and `L=R/3`, stream RAM is `16L + 256 MiB`, Jacobi RAM is `16R + 8L + 256 MiB`, lower payload is `8R` bytes, and upper payload is `8(R+L)` bytes (NPY headers excluded). Disk columns are per certificate, not total sweep usage. The recorded level-20 eleven-witness payload is 124.12 GiB including NPY headers. Temporary files, checkpoints, other attempts, OS cache and verification require additional resources. The driver limits estimated RAM to 70% of available RAM.

**Implementation limit:** the XA3 driver, C++ kernel and exact checker enforce a hard maximum of level 21; level 21 has not been certified here. Levels 22–26 are hypothetical extrapolations requiring audited changes to bounds, indexing, integer arithmetic and file I/O, and fresh tests and verification. The original clean-room replay is scoped to level 20. Increasing a constant or installing more RAM alone is not a validated extension. A 1 TiB server may accommodate level 24 streaming allocations under the memory model, but not level 25; neither runtime nor success is guaranteed.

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