# Independent CP13 counting certificate

2026-12-10. Level 12, beta=8501/10000. This is an independently
generated vector (different digest from jobs 265/266), not a claim of
literature priority or an autolab trusted-kernel registration.

## Exact finite witness

Index c by x=2 mod 3 modulo M=3^12. For each residue r, the verifier
checks positive integer c and

    Q*c(r) <= A*c(4r) + extra,

where Q=10^9, A=307743438, B=783050155, H=1411546466.
For r=2 mod 9, extra is B times the minimum over the three lifts
modulo M of (4r-2)/3 modulo M/3. For r=8 mod 9 use H and (2r-1)/3.
For r=5 mod 9 extra is zero. All residues are reduced modulo the
appropriate modulus. The rational coefficients are checked by integer
powers to be lower bounds on (1/4)^beta, (3/4)^beta, (3/2)^beta.

The generator uses approximate floating-point iteration ONLY to propose
lower-ring weights; a 24-term monotone, integer-rounded radial
recursion constructs the final vector. The standalone verifier uses
only exact Python integers and checks all 177147 inequalities directly.
The candidate is not dependent on the numerical convergence argument.

## Infinite counting implication

Write U(n)=n/2 if even, (3n+1)/2 if odd.
For any positive x=2 mod 3 keep 4x (two inverse even shortcuts).
If x=2 mod 9 also keep (4x-2)/3 (one inverse odd then one inverse even).
If x=8 mod 9 also keep (2x-1)/3 (one inverse odd).
These are positive, all congruent to 2 mod 3. Their ratios to x are
at most 4,4/3,2/3. Each child weight is at least its lower-ring lift
minimum. Thus sum of child masses c(child mod M)*child^(-beta)
is at least c(x mod M)*x^(-beta).

For every fixed positive a prime to 3 choose a power-of-two multiple
b=2^h a that is 2 mod 3 and is not periodic under U. Such a b exists:
if a is periodic only finitely many of the distinct multiples can be
on its finite cycle, and if a is nonperiodic none can be periodic.
All retained descendants of b eventually reach a. Distinct inverse
paths yield distinct integers: unequal shortcut lengths to b would
make b periodic; equal lengths have the same deterministic forward
parity word and reverse parsing is unique since the retained inverse
codes at each split are prefix-free (EE and either OE or O, in reverse
traversal order).

For X>=b, stop each path on first reaching a vertex >X. Every internal
vertex is distinct and <=X, so the stopped tree is finite. Every leaf
lies in (X,4X]. Expanding internal vertices never decreases total
mass, hence the number of leaves is at least
    c(b mod M)*b^(-beta) / max(c) * X^beta.
Therefore pi_a(Y)>=K_a Y^0.8501 for all sufficiently large Y, where
K_a>0 depends on a. This implies pi_a(Y)>=Y^0.85 eventually.
This proof needs no universal convergence premise or cycle exclusion.

## Reproduction and scope

Run `python verify_kl8501.py` beside weights.json. The generator is
provided separately for reproducibility; NumPy is only needed for
candidate generation. The finite certificate is independently exact
checked, but this is not a Lean proof or human peer review. No claim
that the exponent is novel or optimal. Stronger public 2026 results
are reported; those external claims are not independently reproduced
by this package.

Source: Krasikov and Lagarias, Acta Arithmetica 109 (2003), 237-258,
https://www.impan.pl/shop/en/publication/transaction/download/product/81918
and our CP13 rounds 80-81, jobs 265-266. The mass proof above checks
the inverse tree directly rather than relying on an LP transcription.
