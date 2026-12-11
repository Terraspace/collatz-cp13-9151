"""Self-test of cleanroom_verify.py on small synthetic certificates (level 9).
Builds a valid lower and upper witness with the independent float solver, writes them in the same
NPY/manifest layout, and checks the verifier PASSes them and FAILs deliberately corrupted copies."""
import json, os, sys, shutil, subprocess, hashlib, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "solver"))
from solver import setup, eig, F, solve_c
K = 9; os.environ["CP13_LEVEL"] = str(K)
sys.path.insert(0, HERE); import cleanroom_verify as cv
Q = 10**9; S = setup(K); tmp = os.path.join(HERE, "selftest_tmp"); shutil.rmtree(tmp, ignore_errors=True)

def write(dirname, kind, lo, hi, coefs, arrays):
    d = os.path.join(tmp, dirname); os.makedirs(d)
    sha = {}
    for name, a in arrays.items():
        np.save(os.path.join(d, name), a.astype("<i8")); sha[name] = hashlib.sha256(open(os.path.join(d, name), "rb").read()).hexdigest()
    json.dump({"version": "test", "grid": 10000, "denominator": Q, "kind": kind, "level": K, "lo_tick": lo, "hi_tick": hi,
               "coefficients": coefs, "sha256": sha}, open(os.path.join(d, "certificate.json"), "w"))
    return d

def run(d):
    rc = os.path.join(d, "receipt.json")
    subprocess.run([sys.executable, os.path.join(HERE, "cleanroom_verify.py"), d, rc], env=dict(os.environ), check=True,
                   stdout=subprocess.DEVNULL)
    return json.load(open(rc))["status"]

# lower witness a little below the level-9 optimum
lo_tick = 8100
b = lo_tick / 10000
coefs = [cv.best_coef(Q, 1, 4, lo_tick, "le"), cv.best_coef(Q, 3, 4, lo_tick, "le"), cv.best_coef(Q, 3, 2, lo_tick, "le")]
lam, _, dv, _ = eig(S, b, iters=4000, tol=1e-13); assert lam > 1.001, lam
s_ = np.sqrt(lam); fl = F(S, dv, b); c = fl.copy(); an = 4.0**-b / s_      # spread eigenvalue slack over all rows
for p_ in S['pows']: c = c + an * c[p_]; an = an * an
c = np.floor(c / c.min() * 1e7).astype(np.int64)
good = write("lower_ok", "lower", lo_tick, lo_tick, coefs, {"c.npy": c})
bad = c.copy(); bad[len(bad)//2] *= 3
badd = write("lower_bad_row", "lower", lo_tick, lo_tick, coefs, {"c.npy": bad})
badc = write("lower_bad_coef", "lower", lo_tick, lo_tick, [coefs[0] + 1, coefs[1], coefs[2]], {"c.npy": c})
# upper witness well above the optimum
lo, hi = 8600, 8700
uc = [cv.best_coef(Q, 1, 4, lo, "ge"), cv.best_coef(Q, 3, 4, lo, "ge"), cv.best_coef(Q, 3, 2, hi, "ge")]
bu = lo / 10000
lam, _, dv, _ = eig(S, bu, iters=4000, tol=1e-13); assert lam < 0.995, lam
dd = np.ceil(dv / dv.min() * 1e6)
a_, b_, h_ = (x / Q * 1.002 for x in uc)
f = np.zeros(S['R']); f[S['i2']] = b_ * dd[S['j2']]; f[S['i8']] = h_ * dd[S['j8']]
cu = f.copy(); an = a_
for p in S['pows']: cu = cu + an * cu[p]; an = an * an
cu = np.ceil(cu).astype(np.int64)
up = write("upper_ok", "upper", lo, hi, uc, {"c.npy": cu, "d.npy": dd.astype(np.int64)})
dbad = dd.copy(); dbad[5] = cu.reshape(3, -1).min(axis=0)[5]          # lift gap exactly 0 -> must fail (strict)
upb = write("upper_bad_gap", "upper", lo, hi, uc, {"c.npy": cu, "d.npy": dbad.astype(np.int64)})
upc = write("upper_bad_coef", "upper", lo, hi, [uc[0], uc[1], uc[2] - 1], {"c.npy": cu, "d.npy": dd.astype(np.int64)})
res = {k: run(v) for k, v in [("lower_ok", good), ("lower_bad_row", badd), ("lower_bad_coef", badc),
                              ("upper_ok", up), ("upper_bad_gap", upb), ("upper_bad_coef", upc)]}
print(res)
assert res == {"lower_ok": "PASS", "lower_bad_row": "FAIL", "lower_bad_coef": "FAIL",
               "upper_ok": "PASS", "upper_bad_gap": "FAIL", "upper_bad_coef": "FAIL"}
print("SELFTEST PASS"); shutil.rmtree(tmp)
