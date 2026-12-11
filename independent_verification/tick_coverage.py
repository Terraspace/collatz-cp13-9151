"""Check grid coverage from the manifests in the run directory (not from the release index), and that the
release index pins the same manifests (by SHA-256 of the manifest bytes)."""
import json, os, hashlib
RUN = os.environ.get("CP13_RUN_DIR", r"D:\collatz_lab\CP13XA\runs\main\attempts")   # directory holding <id>/certificate/
HERE = os.path.dirname(os.path.abspath(__file__))
index = json.load(open(os.path.join(HERE, "..", "evidence", "certificate_index.json")))
rows = []
for c in index["certificates"]:
    p = os.path.join(RUN, c["id"], "certificate", "certificate.json"); b = open(p, "rb").read(); m = json.loads(b)
    rows.append((m["kind"], m["lo_tick"], m["hi_tick"], c["id"], hashlib.sha256(b).hexdigest() == c["verification"]["certificate_manifest_sha256"]))
lower = [r for r in rows if r[0] == "lower"]; upper = sorted(r for r in rows if r[0] == "upper")
print("lower:", lower)
ticks = []
for k, lo, hi, cid, ok in upper:
    print(f"upper {lo}..{hi}  manifest pinned by index: {ok}"); ticks += list(range(lo, hi + 1))
print("manifests all pinned:", all(r[4] for r in rows))
print("upper ticks:", len(ticks), "distinct:", len(set(ticks)), "min", min(ticks), "max", max(ticks))
print("exact cover of 9152..10000 with no overlap:", sorted(ticks) == list(range(9152, 10001)))
print("lower tick 9151 and upper starts at 9152:", len(lower) == 1 and lower[0][1] == lower[0][2] == 9151)
