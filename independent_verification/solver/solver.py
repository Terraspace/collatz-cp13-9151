import numpy as np, sys, time

def setup(k):
    M = 3**k; R = M//3; L = R//3
    r = np.arange(2, M, 3, dtype=np.int64)
    perm = (4*r % M)//3
    i2 = np.flatnonzero(r % 9 == 2); i8 = np.flatnonzero(r % 9 == 8)
    j2 = (((4*r[i2]-2)//3) % R)//3
    j8 = (((2*r[i8]-1)//3) % R)//3
    # powers of the permutation for the doubling solve of c = f + a*c[perm]
    pows = [perm]
    for _ in range(5): p = pows[-1]; pows.append(p[p])
    return dict(k=k, M=M, R=R, L=L, perm=perm, i2=i2, i8=i8, j2=j2, j8=j8, pows=pows)

def coefs(beta): return 4.0**-beta, 0.75**beta, 1.5**beta

def F(S, d, beta):
    a, b, h = coefs(beta); f = np.zeros(S['R'])
    f[S['i2']] = b*d[S['j2']]; f[S['i8']] = h*d[S['j8']]; return f

def solve_c(S, f, beta):
    # c = sum_n a^n P^n f, via doubling: after step t, s covers 2^t terms
    a = coefs(beta)[0]; s = f.copy(); an = a
    for p in S['pows']:          # 6 steps -> 64 terms; a^64 ~ 1e-35
        s = s + an*s[p]; an = an*an
    return s

def liftmin(S, c): return c.reshape(3, S['L']).min(axis=0)

def T(S, d, beta): return liftmin(S, solve_c(S, F(S, d, beta), beta))

def eig(S, beta, d=None, iters=400, tol=1e-10):
    d = np.ones(S['L']) if d is None else d.copy()
    for it in range(iters):
        t = T(S, d, beta); q = t/d
        lo, hi = q.min(), q.max()
        d = t/t.max()
        if hi - lo < tol*hi: break
    return lo, hi, d, it

def margin(S, c, beta):
    """min over rows of (a c[perm] + F(liftmin c)) / c  -- >=1 means c certifies beta (in floats)"""
    a = coefs(beta)[0]
    rhs = a*c[S['perm']] + F(S, liftmin(S, c), beta)
    return (rhs/c).min()

def best_beta(S, lo=0.80, hi=0.95, step=1e-4):
    d = None
    while hi - lo > step:
        mid = (lo+hi)/2
        l, h, d2, it = eig(S, mid, d)
        if l >= 1: lo, d = mid, d2
        elif h < 1: hi = mid; d = d2
        else:  # not resolved, refine more
            l, h, d2, it = eig(S, mid, d2, iters=4000, tol=1e-13)
            if l >= 1: lo, d = mid, d2
            else: hi = mid; d = d2
    return lo, hi, d

if __name__ == "__main__":
    for k in map(int, sys.argv[1:]):
        t0 = time.time(); S = setup(k)
        lo, hi, d = best_beta(S)
        l, h, d, it = eig(S, lo, d, iters=4000, tol=1e-14)
        c = solve_c(S, F(S, d, lo), lo)
        print(f"level {k}: beta* in [{lo:.5f},{hi:.5f}]  float margin of eigvec at lo {margin(S,c,lo):.12f}  "
              f"Cmax/Cmin {c.max()/c.min():.1f}  {time.time()-t0:.0f}s", flush=True)
        np.save(f"{sys.path[0]}/c_level{k}.npy", c); np.save(f"{sys.path[0]}/beta_level{k}.npy", np.array([lo, hi]))
