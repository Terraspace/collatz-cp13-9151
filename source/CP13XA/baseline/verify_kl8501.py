"""Independent exact verifier for the Collatz fixed-target counting witness.
No third-party dependencies; no network; no model-generated code execution.
"""
import hashlib
import json
from pathlib import Path

def require(condition, message):
    if not condition:
        raise ValueError(message)

def verify(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    require(data["level"] == 12 and data["exponent"] == [8501,10000],
            "Wrong certificate level or exponent")
    M = 3**12
    R = M//3
    L = R//3
    p,q = data["exponent"]
    Q = data["denominator"]
    require(type(Q) is int and Q == 10**9, "Invalid denominator")
    coeff = data["coefficients"]
    require(len(coeff)==3 and all(type(w) is int and w>0 for w in coeff),
            "Invalid coefficients")
    for w,(num,den) in zip(coeff,[(1,4),(3,4),(3,2)]):
        require(w**q * den**p <= Q**q * num**p, "Not a lower coefficient")
    A,B,H = coeff
    c = data["weights"]
    require(len(c)==R and all(type(w) is int and w>0 for w in c),
            "Invalid weight vector")
    digest = hashlib.sha256(",".join(map(str,c)).encode("ascii")).hexdigest()
    require(digest == data["weights_sha256"], "Weight digest mismatch")
    lo = None
    def U(x):
        return (3*x+1)//2 if x%2 else x//2
    for r in range(2,M,3):
        # Use positive representatives, checking the inverse words.
        x = r+M
        z = 4*x
        require(U(U(z))==x and z%3==2, "Bad EE branch")
        slack = A*c[(z%M)//3] - Q*c[r//3]
        if x%9 in (2,8):
            require((2*x-1)%3==0,"Nonintegral odd predecessor")
            y = (2*x-1)//3
            require(y>0 and y%2==1 and U(y)==x,"Bad odd predecessor")
            if x%9==2:
                y=2*y
                require(U(U(y))==x and y%3==2,"Bad OE branch")
                w=B
            else:
                require(y%3==2,"Bad O branch")
                w=H
            i=(y%R)//3
            slack+=w*min(c[i+j*L] for j in range(3))
        require(slack>=0, f"Failed inequality at residue {r}")
        lo=slack if lo is None else min(lo,slack)
    return {"status":"PASS","level":12,"beta":"0.8501","rows":R,
            "min_weight":min(c),"max_weight":max(c),"min_slack":lo,
            "weights_sha256":digest}

if __name__=="__main__":
    import sys
    path=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("weights.json")
    print(json.dumps(verify(path),indent=2))
