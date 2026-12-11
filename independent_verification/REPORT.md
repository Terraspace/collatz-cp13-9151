# Independent review: CP13-XA3, level 20, exponent 0.9151

Reviewer: Claude (Anthropic model `claude-opus-5-5`), acting as a skeptical reviewer at the owner's request.
Date: 11 December 2026.
Material reviewed: the source release in `collatz-cp13-9151/` (35 files, all matching its `SHA256SUMS`), and the eleven original level-20 certificates in the owner's run directory `D:\collatz_lab\CP13XA\runs\main\attempts\`. Those were read only and never modified.

This review makes no claim about the Collatz conjecture, and no claim of a record or of priority.

## Verdicts

| Area | Verdict | Basis |
|---|---|---|
| Analytic proof | **PASS** | Every step reconstructed independently (§1). No gap found. Editorial suggestions only (§1.8). |
| Lower exact replay | **PASS** | All 1,162,261,467 rows of the tick-9151 witness replayed with a clean-room verifier. Minimum slack 32 (§2). |
| Upper exact replay | **PASS** | All ten upper witnesses replayed: every row of each, and all 387,420,489 strict lift gaps of each. Minimum row slack 0 (allowed), minimum lift gap 14 (§3). |
| Grid coverage | **PASS** | The upper intervals cover ticks 9152..10000 exactly once, and the lower witness sits at 9151. This is a discrete grid maximum, not a continuous one (§3.3). |
| Reproducibility | **REPAIR** | The replay needs 124 GiB of arrays that exist only on the owner's machine. Dependencies are unpinned, and the supplied checker is capped at level 21 (§5). |
| Literature scope | **PASS** | All five references were checked against their sources. The scope statements are accurate (§6). |

## 0. How this review was done

- I wrote my own verifier (`cleanroom_verify.py`) from the equations in `paper.tex` alone, before opening the supplied generator or checker. Afterwards I read `cp13xa3_verify.py` for comparison: it follows the same residue formulas and I found no defect in it.
- My verifier reads the NPY header with its own parser, not `np.load`. It hashes every byte while streaming. It rejects any entry ≤ 0 and checks that every entry fits in 32 bits before holding the array as int32. It recomputes every index from the residue formulas, and it proves with unbounded Python integers that the int64 row arithmetic cannot overflow before using it.
- The recorded PASS summaries were not used as acceptance criteria. They were compared with my results only afterwards (§2.2).
- `selftest.py` builds small level-9 certificates and checks that the verifier PASSes valid ones and FAILs three kinds of corruption: a broken row, a coefficient one unit too large, and a lift gap of exactly 0. Log: `logs/selftest.log`.

## 1. Analytic proof

### 1.1 Setting and transfer to the ordinary map
U(n) = n/2 for even n and (3n+1)/2 for odd n. Each U step is one or two ordinary Collatz steps: (3n+1)/2 is "3n+1, then halve". So any U-path from n to a is also an ordinary path, the U-predecessor set of a is contained in the ordinary one, and a lower bound for U transfers to the ordinary map. This needs no equality between the two counts. **Correct.**

### 1.2 Inverse branch grammar
For x ≡ 2 (mod 3):
- **EE**, child 4x: U(4x) = 2x and U(2x) = x, and 4x ≡ 2 (mod 3).
- **OE**, for x ≡ 2 (mod 9), child (4x−2)/3: write x = 9k+2. Then y = (2x−1)/3 = 6k+1 is odd and U(y) = x. The child 2y = 12k+2 ≡ 2 (mod 3), and U(2y) = y.
- **O**, for x ≡ 8 (mod 9), child (2x−1)/3: write x = 9k+8. Then y = 6k+5 is odd, U(y) = x, and y ≡ 2 (mod 3).
- For x ≡ 5 (mod 9), the odd predecessor 6k+3 is divisible by 3 and is discarded. Discarding branches only lowers the count, so this is safe.

Child-to-parent ratios: 4 exactly, (4x−2)/(3x) < 4/3, and (2x−1)/(3x) < 2/3. These give the stated factors (3/4)^β and (3/2)^β as *lower* bounds on (y/x)^(−β). **Correct.**

### 1.3 Residue and lift indexing
C_r is stored at index ⌊r/3⌋ for r = 3i+2 < M = 3^20. The radial child's residue is 4r mod M, which is determined by r.

The divided child's residue modulo R = M/3 is also determined by r: replacing x by x+M moves (4x−2)/3 by 4R and (2x−1)/3 by 2R, both multiples of R. Its residue modulo M can be any of the three lifts s, s+R, s+2R, so taking the minimum over the lifts is a valid lower bound.

The paper's compressed forms, P(i) = 4i+2 mod R and child indices 4j mod L and (2j+1) mod L, agree with the residue formulas. My verifier computes them from the residue formulas directly. **Correct.**

### 1.4 Coefficient directions
- Lower witness: A/Q ≤ 4^(−β), B/Q ≤ (3/4)^β and H/Q ≤ (3/2)^β, tested exactly as w^10000·v^t ≤ Q^10000·u^t.
- Upper witness on [ℓ, u]: 4^(−β) and (3/4)^β decrease with β, so they are largest at ℓ, while (3/2)^β increases, so it is largest at u. Hence "A, B at ℓ and H at u, rounded up" dominates the true coefficients across the whole interval.

My verifier also bisects with exact integer tests for the tightest valid integer coefficient. All 33 coefficients in the 11 manifests equal those tightest values (table in §4). **Correct.**

### 1.5 Local mass inequality
m(x) = C_{x mod M}·x^(−β). Dividing row (1) by Q and multiplying by x^(−β) gives m(x) ≤ Σ m(children), using:
- C_child ≥ the lift minimum;
- the ratio bounds from §1.2.

This is an inequality between masses, not an induction on the size of x, so a child smaller than its parent causes no problem. **Correct.**

### 1.6 Cycles, repeated labels and the nonperiodic root
- **Lemma 2:** b = 2^h·a ≡ 2 (mod 3) for every h of the right parity. A periodic b would lie on a cycle through a, and only finitely many of the distinct values 2^h·a can lie on one finite cycle, so a nonperiodic b exists.
- **Lemma 3:** take two root-to-z paths of different lengths p < q. Then U^p(z) = U^q(z) = b, which makes b periodic. With equal lengths, the forward parity word from z is determined. The codes {EE, OE} and {EE, O} are prefix-free, so that word parses into branches in only one way, and the paths are identical.

The only place a cycle could interfere is the self-loop at x = 2: its OE-child is (4·2−2)/3 = 2, because 1 ↔ 2 is a U-cycle. But any vertex of the tree reaches b, so a periodic vertex would make b periodic. No tree vertex is therefore periodic, and this self-loop never occurs. The proof covers this implicitly (§1.8, suggestion 2).

**No hidden assumption about cycles or divergence was found.**

### 1.7 First-exit count and strict cutoff
- For real Z ≥ b, expand the tree until each path first exceeds Z. Internal vertices are distinct integers ≤ Z, so the stopped tree is finite. Each leaf lies in (Z, 4Z], because each child is at most 4 times its parent and that parent is at most Z.
- Expanding never decreases total mass, so the leaf mass is at least m(b). Each leaf's mass is at most C_max·Z^(−β), which gives K ≥ (C_{b mod M}/C_max)·b^(−β)·Z^β.
- With Z = X/5, every leaf is ≤ 4X/5 < X, so the strict cutoff holds. This needs X ≥ 5b.

Hence c_a = (C_{b mod M}/C_max)·(5b)^(−β) and X_a = 5b. The constant is explicit once b is chosen, and for any a known to reach 1 such a b is immediate. **Correct.**

### 1.8 Editorial suggestions (do not affect validity)
1. **Notation clash in Section 6:** the coefficients a = 4^(−β) and b = (3/4)^β reuse the letters for the target a and the root b from Sections 4–5. Rename them, for example α, κ, η.
2. **Lemma 3:** add one sentence saying that no vertex of the retained tree is periodic, citing the 2 → 2 self-loop as the case this excludes.
3. **Theorem 1:** the statement could give X_a = 5b directly. At present it appears only in the proof.
4. **Lemma 4:** say explicitly that the coefficients are positive and that c and d are positive. Both are used, and both are checked by the verifiers.

### 1.9 Upper obstruction lemma
Reconstructed independently:
- Suppose v > 0 satisfies the real lower system at some β in [ℓ/10⁴, u/10⁴]. Let e_j be its lift minima and t = max_j e_j/d_j > 0.
- The true coefficients are at most the upper ones, and F̂ is monotone. Together with e ≤ t·d, this gives v ≤ âPv + tF̂(d).
- Subtracting the witness inequality tc ≥ âP(tc) + tF̂(d) gives w := v − tc ≤ âPw. P is a permutation, so if max w > 0 then max w ≤ â·max w < max w, because â < 1. That is a contradiction, so v ≤ tc.
- Then e_j ≤ t·min(c_j, c_{j+L}, c_{j+2L}) < t·d_j for every j, which contradicts the index where t is attained.

The argument needs: A < Q, positive c and d, non-negative row slack, and strictly positive lift gaps. All four are checked. **Correct.**

## 2. Lower exact replay (tick 9151)

### 2.1 Result
Certificate `20261211T162031-f169bb1343`:
- manifest SHA-256 `7ca1cdf23dc475b917053d4de8d6e837d671f1750e85e461bcd4b6d1f7e8c5e2`, which equals the paper and the index;
- `c.npy` SHA-256 `fead69ffda4bf63691ac417bb345107e24e63ab3db1467c94703cf23beebad4d`, which equals the manifest;
- NPY v1.0, `<i8`, C order, shape (1162261467,), and file size consistent with the header;
- coefficients A = 281225632, B = 768543691, H = 1449242665. All three pass the exact ≤ tests, and they are the tightest valid integers;
- all 1,162,261,467 rows checked, split evenly by class: 387,420,489 each for r ≡ 2, 5 and 8 (mod 9);
- weights: minimum 342,581, maximum 1,449,447,411, all positive and below 2³¹;
- **minimum row slack 32**, at index 32,044,303;
- overflow: Q·c_max ≤ 1.45×10¹⁸ and A·c_max + H·c_max ≤ 2.5×10¹⁸, both below 2⁶³ − 1 ≈ 9.22×10¹⁸;
- **Status PASS**, in 216.9 seconds.

### 2.2 Comparison with recorded values (after the fact)
For all 11 certificates, my fresh minimum weight, maximum weight, minimum row slack, minimum lift gap and manifest hash equal the values in `evidence/certificate_index.json` exactly.

## 3. Upper exact replay

### 3.1 Results
Every upper witness passes. In each one:
- the c and d hashes match the manifest;
- the arrays are `<i8`, with c of shape (1162261467,) and d of shape (387420489,);
- all entries are positive and fit in 32 bits;
- A < Q;
- all rows and all 387,420,489 lift gaps were checked.

| Kind | Ticks | Rows checked | c min | c max | d min | d max | Min row slack (index) | Min lift gap | Seconds |
|---|---|---|---|---|---|---|---|---|---|
| lower | 9151 | 1,162,261,467 | 342,581 | 1,449,447,411 | — | — | 32 (32,044,303) | — | 216.9 |
| upper | 9152 | 1,162,261,467 | 341,974 | 1,449,505,832 | 341,990 | 1,000,000,000 | 2 (409,930,230) | 14 | 237.2 |
| upper | 9153–9154 | 1,162,261,467 | 341,278 | 1,449,622,971 | 341,302 | 1,000,000,000 | 0 (649,557,254) | 22 | 236.7 |
| upper | 9155–9157 | 1,162,261,467 | 340,009 | 1,449,798,571 | 340,060 | 1,000,000,000 | 0 (162,953,498) | 43 | 231.1 |
| upper | 9158–9164 | 1,162,261,467 | 337,852 | 1,450,208,844 | 337,921 | 1,000,000,000 | 2 (814,691,850) | 60 | 226.8 |
| upper | 9165–9177 | 1,162,261,467 | 333,188 | 1,450,970,712 | 333,325 | 1,000,000,000 | 2 (973,577,258) | 121 | 223.4 |
| upper | 9178–9204 | 1,162,261,467 | 324,384 | 1,452,554,820 | 324,626 | 1,000,000,000 | 0 (921,330,239) | 228 | 228.6 |
| upper | 9205–9257 | 1,162,261,467 | 307,154 | 1,455,669,458 | 307,614 | 1,000,000,000 | 1 (1,084,216,268) | 430 | 222.8 |
| upper | 9258–9363 | 1,162,261,467 | 275,839 | 1,461,920,640 | 276,638 | 1,000,000,000 | 0 (907,537,634) | 747 | 224.1 |
| upper | 9364–9575 | 1,162,261,467 | 222,477 | 1,474,509,189 | 223,744 | 1,000,000,000 | 2 (287,157,407) | 1183 | 228.4 |
| upper | 9576–10000 | 1,162,261,467 | 144,118 | 1,500,090,504 | 145,717 | 1,000,000,000 | 0 (242,238,891) | 1384 | 225.2 |

Upper row slack of 0 is permitted: Lemma 4 needs c ≥ âPc + F̂(d), not a strict inequality. The strictness the lemma needs is in the lift gaps, and the smallest is 14.

### 3.2 Hashes
| Certificate id | Kind | Manifest SHA-256 | c.npy SHA-256 | d.npy SHA-256 |
|---|---|---|---|---|
| `20261211T162031-f169bb1343` | lower | `7ca1cdf23dc475b917053d4de8d6e837d671f1750e85e461bcd4b6d1f7e8c5e2` | `fead69ffda4bf63691ac417bb345107e24e63ab3db1467c94703cf23beebad4d` | — |
| `20261211T161147-14ce43bc36` | upper | `7ee0c129a436b237f5f7f7294cc1d3e3680ec74f56c2a0d8fc3fdd88a6a4ab8b` | `58b728485b8f9107def44a2b3b291e0ca25a9558c4fa63f8b77dffdfcb764d4d` | `c75b04e9f2c85dc8cd8fa5870ab3151901bc5db468f9b0d2ceb4a738955abf32` |
| `20261211T155831-d57150dabb` | upper | `62c443f3a38d9a8fc3e334e9840626d7e0a337f7204f6e81f912cebfee0d6b36` | `5edb07fe58402d2a1e6c933365a1a2834508a969c1b4220414b65041e9ddde4d` | `23fe7be2331ca808aaadb41d315d1c8e8385287c61a6088587bb93deba02f846` |
| `20261211T154550-c6cdec4c58` | upper | `8ebcdad34f38b15449ddc323db7d822ab4341c5fdb3855fdf954ff319fa3391c` | `5103fbe4bdee1f73f95f0b038c985316e095f5dc7a46250fdc3a7050ca9e1d40` | `82f99e67c2f718494affa8bbf94c39bd500cedcfeddef37b396563dba1a0489b` |
| `20261211T153137-03dd428bb8` | upper | `3204ded824d0db96be14666e7d0db7b350d1c86c16a995af2e14efa19406262a` | `0f879e5f6b1b362fcf2e6cc0efedb26f468244fc1cc2aba374a877063b9366c1` | `f768a663b563ce39eeb0a85d97c958a29591fd416302f3c9279fbf6701e6614b` |
| `20261211T151911-80ab23d435` | upper | `ce3f0a96ab90b8a55d9c15ab69d761f101eaf2de4f4465b02372d7fae010041f` | `4bae916fc3883673cc5c3b0577549ef9fc42efb64074d94390713d98fae02568` | `a941d642fa83eff2211738b8da9ff5dbbfade68fa3cd2eb3f3287d39cad0c621` |
| `20261211T150630-4862f882c0` | upper | `d8b8a8fae552949b616d90e240d6f78ad18fea845cd84e429acccd685c4a7077` | `6720af0cc11232388bd38f16da93fff811f05607b2e8dbd0a4b3d8566c9eb93a` | `f49fa1248792dc9a2a5b114c2a63ae4e281029fd5e515948c2d7831fd9768ec1` |
| `20261211T145202-3cc70223c7` | upper | `0553503429abe2d8cffe797dc23a20201d69b4d917e54abcf6deb2d7115cade2` | `da7086a80db8af91565052cc1ba0be1b06e96bc7aff417b2429b1a33c4a44e54` | `80e1e639aaef8f31659f6bae0d49fa06e38764b28216da291995cb95479010bf` |
| `20261211T144002-6c3dcd7b78` | upper | `d5fcd3e0d6563c91ca1c5667ea83d2b868cc8d9df0ea88c4cda99e0db1d3ae55` | `4c89684439d012678ff7b4347f9103e99d1e935425da218091498cdd2043faf5` | `8d8573cd70bd2e376807cd00c5cedcfd41dd773119d2c5e2a9c46622656e1a00` |
| `20261211T142710-2f11594539` | upper | `1c036ec01d049da22c850528365e3d529000b445412689349ab88cc4d583ed2b` | `c52af2620ae3b9ee01352335df8352c5fa8a114a7642612b64790361c81c3b50` | `2ba598d752cae1b3f5cd7fb4e5972bf143688971236d302cde92e36acbbae02a` |
| `20261211T141254-fd9edc1eef` | upper | `80a81e0f8ada24d358fc78a7e5abbf0f030f20b1e9596d6e09a7d5f5d175b14d` | `f62dc50a72e9fce7bc76e3f5e3aa7e8f337eb1a098fb9315a067d5d82e718cd4` | `a50729e8c6979acfb04c17dadd38db4c96111b5cf86d82dbf29bc902cbda13c4` |

### 3.3 Coverage and what it establishes
Checked from the manifests themselves (`tick_coverage.py`, log `logs/tick_coverage.log`):
- the upper ticks cover 9152..10000: 849 ticks, each exactly once;
- the single lower witness is at 9151;
- every manifest's SHA-256 equals the value pinned in the release index.

What this does and does not establish:
- **Discrete grid maximum:** 9151/10000 is the largest tick at which this finite system is feasible. "This system" means level 20, the three retained branch rules, and the minimum over lifts.
- **Continuous threshold of the same system:** it lies in [0.9151, 0.9152). The witnesses don't locate it more precisely, and the paper rightly makes no claim about it.
- **True predecessor exponent:** these results say nothing about an upper bound on it. The upper witnesses only show that this particular finite system cannot certify more. A larger level, or a different tree, can.

## 4. Coefficients (exact)

| Kind | Ticks | A | B | H | All exact tests pass | Equal to tightest valid integers |
|---|---|---|---|---|---|---|
| lower | 9151 | 281225632 | 768543691 | 1449242665 | yes | yes |
| upper | 9152 | 281186649 | 768521583 | 1449301429 | yes | yes |
| upper | 9153–9154 | 281147671 | 768499474 | 1449418962 | yes | yes |
| upper | 9155–9157 | 281069731 | 768455259 | 1449595279 | yes | yes |
| upper | 9158–9164 | 280952862 | 768388940 | 1450006770 | yes | yes |
| upper | 9165–9177 | 280680356 | 768234220 | 1450771277 | yes | yes |
| upper | 9178–9204 | 280174974 | 767946964 | 1452360387 | yes | yes |
| upper | 9205–9257 | 279128241 | 767350699 | 1455484814 | yes | yes |
| upper | 9258–9363 | 277084901 | 766181600 | 1461753849 | yes | yes |
| upper | 9364–9575 | 273042986 | 763848741 | 1474373039 | yes | yes |
| upper | 9576–10000 | 265135178 | 759204312 | 1500000000 | yes | yes |

For the lower witness, "tightest" means the largest integer w with w ≤ Q·(u/v)^β. For the upper witnesses, it means the smallest integer w with w ≥ Q·(u/v)^ℓ for A and B, and w ≥ Q·(3/2)^u for H. The last H value is exactly 1.5×10⁹, since (3/2)^1·Q is an integer.

## 5. Numerical corroboration and reproducibility

### 5.1 Separate numerical solver
`solver/solver.py` is my own float64 implementation. It works by power iteration on the reduced operator d ↦ liftmin((I − aP)⁻¹F(d)), with bisection on β. It is not a proof; agreement is corroboration only.

| Level | Solver β* bracket | Recorded grid maximum | Seconds |
|---|---|---|---|
| 12 | [0.85310, 0.85317] | 0.8531 | 13 |
| 13 | [0.86299, 0.86306] | 0.8630 | 60 |
| 14 | [0.87244, 0.87251] | 0.8724 | 236 |
| 15 | [0.88123, 0.88130] | 0.8812 | 739 |

These values agree to the tick. Sharpe's public repository also reports 0.853, 0.863, 0.8724 and 0.8812 for levels 12–15.

**Level 20 was not solved numerically.** My solver keeps several full-length float64 and index arrays, which needs well over 32 GiB at R = 1.16×10⁹. As weak corroboration only: fitting levels 15–19 (the gap to 1 shrinks about 6.5% per level) predicts about 0.915 at level 20, which agrees with 0.9151.

### 5.2 Commands and environment
Run in `independent_verification/`, which is this folder, on the machine that holds the original run. Environment from `logs/environment.txt`:
- Windows 10 (build 19045), AMD Ryzen Threadripper 1950X (16 cores, 32 threads), 31.9 GiB RAM;
- Python 3.14.3, NumPy 2.4.4, psutil 7.2.2.

```
python selftest.py                           # about 12 s   -> logs/selftest.log
python replay_all.py                         # 41.6 min     -> receipts/*.json, logs/replay_all.log
python tick_coverage.py                      # under 1 s    -> logs/tick_coverage.log
cd solver && python solver.py 12 13 14 15    # 17.5 min     -> logs/solver_levels_12_15.log
```

`replay_all.py` reads the certificates from `CP13_RUN_DIR`, which defaults to the owner's run path, and runs `cleanroom_verify.py <certificate_dir> <receipt>` once per certificate. Each certificate took 217–237 s on one core, with peak memory of about 6 GiB.

### 5.3 Reproducibility findings (REPAIR)
1. **The payloads are not public.** The 124 GiB of arrays exist only on the owner's machine. Until they're hosted with these hashes, a third party cannot replay them. The release is honest about this, through `ASSEMBLY_STATUS.txt` and the README.
2. **Same machine.** My replay ran on the same machine and OS as the generation. The code is independent, but the hardware and the NumPy build are not.
3. **Unpinned dependencies.** `requirements.txt` gives only `numpy>=1.24` and `psutil>=5.9`. Pin the versions actually used.
4. **Level cap.** `cp13xa3_verify.py` rejects levels above 21 (`3<=level<=21`), which will need raising for level 22 and beyond.
5. **Generator inputs.** The generator's warm start (`native_warm\level_20.bin`) isn't in the release. It isn't needed for verification, but full regeneration can't be reproduced without it.
6. **Integer range.** The level-20 weights reach 1.50×10⁹, about 70% of the signed 32-bit limit, although the files store int64. At the observed growth of about 1.5× per level, any 32-bit buffer in the native code would overflow at level 21 or 22 unless the weights are rescaled. Audit the C++ before scaling up.

## 6. Literature and scope
- **Krasikov & Lagarias (2003),** Acta Arith. 109, 237–258: correctly cited as the classical 0.84.
- **Sharpe, GitHub `msharpe248/collatz`:** exists. It reports Lean-checked certificates for levels 12–14 and an exponent of 0.895 at level 17. Its level 12–15 values (0.853, 0.863, 0.8724, 0.8812) match this paper's history table. The paper's description "related 2026 results" is fair.
- **Mazur, "Certified x^0.90 lower bounds…", v2, 17 July 2026 (ProofAtlas):** title, version and date match. The claims are x^0.90 and c·x^0.901, Lean-checked using `native_decide` for a level-18 certificate. The paper's level-18 value of 0.9032 is consistent with that.
- **Mazur, positive lower density (September 2026):** exists, as cited. It is Lean-formalized and AI-assisted, and not yet peer reviewed. It was checked earlier in this review series.
- **Lau, "Explicit positive lower density for the Collatz Conjecture", Hexagon 2610.00249 v2:** the author is Kenny Lau. The version history dates v2 to 21 October 2026, although the page header shows 14 October. The citation's date matches the history.
- **Scope statements:** accurate.
  - The paper claims no priority. It notes that positive-density results, if accepted, are asymptotically stronger, and that the bound does not imply positive density, density one, or convergence.
  - There is no inaccurate novelty claim. On my reading, 0.9151 exceeds the exponents reported in the cited sources (0.895 and 0.901). The paper doesn't claim this, and it shouldn't be called a record without a fuller literature search.

## 7. Missing evidence and unresolved issues
- No replay on independent hardware or by a human reviewer. Both the generator and the two verifiers are AI-written.
- Python and NumPy int64 arithmetic is trusted. The overflow guard is proved with Python integers for every certificate.
- Level 20 has not been solved numerically by an independent solver (§5.1).
- The recorded results for levels 16–19, including their upper witnesses, were not replayed.
- There is no Lean or other formal proof of the counting argument or the upper lemma.
- The continuous threshold in [0.9151, 0.9152) is unresolved. The paper claims nothing about it.

## 8. Files in this folder
See `README.md`. Integrity of this folder: `SHA256SUMS`. The verifier's SHA-256 is `675c081fd077e987f1afd2c7ef578a07cdf980ebbd1c22cfb77c88cf83f40225` (`cleanroom_verify.py`).
