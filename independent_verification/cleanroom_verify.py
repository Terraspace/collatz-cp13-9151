"""Clean-room exact verifier for CP13-XA3 level-20 certificates.

Written from paper.tex (Sections 3 and 6) only. It does not import or copy the supplied
generator or checker. All acceptance tests are exact integer comparisons.

Usage:  python cleanroom_verify.py <certificate_dir> <receipt.json>

Reads, never writes, the certificate directory.

Lower witness (paper eq. (1)), for every residue r = 2 mod 3 modulo M = 3^20:
    Q*C[r] <= A*C[4r mod M] + {B*Cmin((4r-2)/3 mod R) if r=2 mod 9; 0 if r=5 mod 9; H*Cmin((2r-1)/3 mod R) if r=8 mod 9}
    where Cmin(s) = min_{j=0,1,2} C[s + jR], and C[r] is stored at index floor(r/3).
    Coefficients: A/Q <= (1/4)^beta, B/Q <= (3/4)^beta, H/Q <= (3/2)^beta, beta = tick/10000.
Upper witness (paper eq. (2)) on tick interval [lo, hi]:
    Q*c[r] >= A*c[4r mod M] + {B*d(child) | 0 | H*d(child)}, with d indexed by the child residue s mod R at floor(s/3),
    and min(c[s], c[s+R], c[s+2R]) < d(s) for every s = 2 mod 3 modulo R.
    Coefficients: A/Q >= (1/4)^(lo/10000), B/Q >= (3/4)^(lo/10000), H/Q >= (3/2)^(hi/10000), and A < Q.
"""
import ast, hashlib, json, os, platform, sys, time
import numpy as np

LEVEL, GRID = int(os.environ.get("CP13_LEVEL", "20")), 10000   # env override only for self-tests
M = 3**LEVEL
R = M // 3            # number of residues = 2 mod 3 modulo M; also the child modulus
L = R // 3            # number of residues = 2 mod 3 modulo R
INT64_MAX = 2**63 - 1
INT32_MAX = 2**31 - 1
CHUNK = 1 << 24

def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)

# ---------- exact coefficient tests ----------
def coef_ok(w, Q, u, v, tick, direction):
    """direction 'le': w/Q <= (u/v)^(tick/GRID);  'ge': w/Q >= (u/v)^(tick/GRID). Exact: raise both sides to GRID."""
    lhs = w**GRID * v**tick
    rhs = Q**GRID * u**tick
    return lhs <= rhs if direction == "le" else lhs >= rhs

def best_coef(Q, u, v, tick, direction):
    """Largest w with w/Q <= (u/v)^beta ('le'), or smallest w with w/Q >= (u/v)^beta ('ge'); by bisection on exact tests."""
    lo, hi = 0, 2 * Q
    if direction == "le":
        while hi - lo > 1:
            m = (lo + hi) // 2
            lo, hi = (m, hi) if coef_ok(m, Q, u, v, tick, "le") else (lo, m)
        return lo
    while hi - lo > 1:
        m = (lo + hi) // 2
        lo, hi = (lo, m) if coef_ok(m, Q, u, v, tick, "ge") else (m, hi)
    return hi

# ---------- NPY reading: own header parser, streamed SHA-256, exact range checks ----------
def read_npy(path, expect_len):
    size = os.path.getsize(path)
    h = hashlib.sha256()
    with open(path, "rb") as f:
        magic = f.read(6); assert magic == b"\x93NUMPY", "not an NPY file"
        ver = f.read(2); major = ver[0]
        hl_bytes = f.read(2 if major == 1 else 4)
        hl = int.from_bytes(hl_bytes, "little")
        header = f.read(hl)
        h.update(magic + ver + hl_bytes + header)
        hd = ast.literal_eval(header.decode("latin1"))
        info = {"npy_version": f"{ver[0]}.{ver[1]}", "descr": hd["descr"], "fortran_order": hd["fortran_order"],
                "shape": list(hd["shape"]), "file_bytes": size}
        assert hd["descr"] == "<i8", f"dtype {hd['descr']} is not little-endian int64"
        assert hd["fortran_order"] is False
        assert tuple(hd["shape"]) == (expect_len,), f"shape {hd['shape']} != ({expect_len},)"
        data_off = 6 + 2 + len(hl_bytes) + hl
        assert size == data_off + 8 * expect_len, "file size does not match header"
        out32 = np.empty(expect_len, dtype=np.int32)
        vmin, vmax, pos, fits32 = None, None, 0, True
        while pos < expect_len:
            n = min(CHUNK, expect_len - pos)
            buf = f.read(8 * n); assert len(buf) == 8 * n
            h.update(buf)
            a = np.frombuffer(buf, dtype="<i8")
            mn, mx = int(a.min()), int(a.max())
            vmin = mn if vmin is None else min(vmin, mn); vmax = mx if vmax is None else max(vmax, mx)
            if mn <= 0:
                raise AssertionError(f"non-positive entry near index {pos + int(np.argmin(a))}")
            if mx > INT32_MAX:
                fits32 = False
                break
            out32[pos:pos + n] = a
            pos += n
        assert f.read(1) == b"", "trailing bytes after array"
    if not fits32:
        raise AssertionError("values exceed int32; int64 path needed (not required for these files)")
    info.update(min=vmin, max=vmax, sha256=h.hexdigest())
    return out32, info

# ---------- row checks, written directly from the residue formulas ----------
def rows(c, kind, A, B, H, Q, d=None):
    cmax = int(c.max())
    dmax = int(d.max()) if d is not None else cmax
    # overflow guard with unbounded Python integers before using int64
    assert Q * cmax <= INT64_MAX and A * cmax + max(B, H) * max(cmax, dmax) <= INT64_MAX, "int64 overflow possible"
    min_slack, argmin = None, None
    counts = {2: 0, 5: 0, 8: 0}
    for start in range(0, R, CHUNK):
        i = np.arange(start, min(start + CHUNK, R), dtype=np.int64)
        r = 3 * i + 2                                   # residue modulo M
        assert int(r[-1]) < M
        cls = r % 9
        p = (4 * r % M) // 3                            # index of C[4r mod M]
        lhs = Q * c[i].astype(np.int64)
        rhs = A * c[p].astype(np.int64)
        for k, coef, child in ((2, B, (4 * r - 2) // 3), (8, H, (2 * r - 1) // 3)):
            sel = cls == k
            s = child[sel] % R                          # child residue modulo R
            assert np.all(s % 3 == 2)
            if kind == "lower":
                lift = np.minimum(np.minimum(c[s // 3], c[(s + R) // 3]), c[(s + 2 * R) // 3]).astype(np.int64)
            else:
                lift = d[s // 3].astype(np.int64)
            rhs[sel] += coef * lift
        for k in counts: counts[k] += int(np.count_nonzero(cls == k))
        slack = (rhs - lhs) if kind == "lower" else (lhs - rhs)
        j = int(np.argmin(slack)); sm = int(slack[j])
        if min_slack is None or sm < min_slack: min_slack, argmin = sm, int(i[j])
        if start % (CHUNK * 16) == 0: log(f"  rows {start:>13,}/{R:,}  running min slack {min_slack}")
    return min_slack, argmin, counts

def lift_gaps(c, d):
    min_gap, argmin = None, None
    for start in range(0, L, CHUNK):
        j = np.arange(start, min(start + CHUNK, L), dtype=np.int64)
        s = 3 * j + 2                                   # residue modulo R
        lifts = np.minimum(np.minimum(c[s // 3], c[(s + R) // 3]), c[(s + 2 * R) // 3]).astype(np.int64)
        gap = d[j].astype(np.int64) - lifts
        k = int(np.argmin(gap)); g = int(gap[k])
        if min_gap is None or g < min_gap: min_gap, argmin = g, int(j[k])
    return min_gap, argmin

def main(cert_dir, receipt):
    t0 = time.time()
    man_path = os.path.join(cert_dir, "certificate.json")
    man_bytes = open(man_path, "rb").read()
    man = json.loads(man_bytes)
    out = {"certificate_dir": cert_dir, "manifest_sha256": hashlib.sha256(man_bytes).hexdigest(),
           "manifest": man, "python": sys.version, "numpy": np.__version__, "platform": platform.platform()}
    kind, lo, hi = man["kind"], man["lo_tick"], man["hi_tick"]
    Q = man["denominator"]; A, B, H = man["coefficients"]
    assert man["level"] == LEVEL and man["grid"] == GRID and kind in ("lower", "upper")
    assert all(isinstance(x, int) and x > 0 for x in (Q, A, B, H))
    # coefficients
    if kind == "lower":
        assert lo == hi
        tests = {"A<=Q(1/4)^b": coef_ok(A, Q, 1, 4, lo, "le"), "B<=Q(3/4)^b": coef_ok(B, Q, 3, 4, lo, "le"),
                 "H<=Q(3/2)^b": coef_ok(H, Q, 3, 2, lo, "le")}
        best = [best_coef(Q, 1, 4, lo, "le"), best_coef(Q, 3, 4, lo, "le"), best_coef(Q, 3, 2, lo, "le")]
    else:
        assert lo <= hi
        tests = {"A>=Q(1/4)^lo": coef_ok(A, Q, 1, 4, lo, "ge"), "B>=Q(3/4)^lo": coef_ok(B, Q, 3, 4, lo, "ge"),
                 "H>=Q(3/2)^hi": coef_ok(H, Q, 3, 2, hi, "ge"), "A<Q": A < Q}
        best = [best_coef(Q, 1, 4, lo, "ge"), best_coef(Q, 3, 4, lo, "ge"), best_coef(Q, 3, 2, hi, "ge")]
    out["coefficient_tests"] = tests
    out["tightest_valid_coefficients"] = best
    out["coefficients_equal_tightest"] = best == [A, B, H]
    log(kind, lo, hi, "coefficient tests", tests)
    # arrays
    c, ci = read_npy(os.path.join(cert_dir, "c.npy"), R)
    out["c"] = ci
    out["c_sha256_matches_manifest"] = ci["sha256"] == man["sha256"]["c.npy"]
    log("  c.npy read", ci)
    d = None
    if kind == "upper":
        d, di = read_npy(os.path.join(cert_dir, "d.npy"), L)
        out["d"] = di
        out["d_sha256_matches_manifest"] = di["sha256"] == man["sha256"]["d.npy"]
        log("  d.npy read", di)
    t1 = time.time()
    ms, am, counts = rows(c, kind, A, B, H, Q, d)
    out["rows_checked"] = sum(counts.values()); out["row_class_counts_mod9"] = counts
    out["min_row_slack"] = ms; out["min_row_slack_at_index"] = am
    if kind == "upper":
        mg, ag = lift_gaps(c, d)
        out["lift_gaps_checked"] = L; out["min_strict_lift_gap"] = mg; out["min_lift_gap_at_index"] = ag
    out["row_seconds"] = round(time.time() - t1, 1); out["total_seconds"] = round(time.time() - t0, 1)
    ok = all(tests.values()) and out["c_sha256_matches_manifest"] and out["rows_checked"] == R and ms >= 0
    if kind == "upper":
        ok = ok and out["d_sha256_matches_manifest"] and out["min_strict_lift_gap"] > 0
    out["status"] = "PASS" if ok else "FAIL"
    json.dump(out, open(receipt, "w"), indent=2)
    log("  RESULT", out["status"], "min slack", ms, "lift gap", out.get("min_strict_lift_gap"), f"{out['total_seconds']}s")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
