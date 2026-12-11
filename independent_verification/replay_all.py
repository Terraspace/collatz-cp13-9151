"""Replay every pinned level-20 certificate with cleanroom_verify.py, read-only on the run directory."""
import json, os, subprocess, sys, time, platform
HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.environ.get("CP13_RUN_DIR", r"D:\collatz_lab\CP13XA\runs\main\attempts")   # directory holding <id>/certificate/
index = json.load(open(os.path.join(HERE, "..", "evidence", "certificate_index.json")))
ids = [c["id"] for c in index["certificates"]]
only = sys.argv[1:]
for cid in ids:
    if only and cid not in only: continue
    rc = os.path.join(HERE, "receipts", cid + ".json")
    if os.path.exists(rc): print("skip (receipt exists)", cid, flush=True); continue
    print(time.strftime("%H:%M:%S"), "START", cid, flush=True)
    subprocess.run([sys.executable, os.path.join(HERE, "cleanroom_verify.py"), os.path.join(RUN, cid, "certificate"), rc], check=False)
print(time.strftime("%H:%M:%S"), "ALL DONE", flush=True)
