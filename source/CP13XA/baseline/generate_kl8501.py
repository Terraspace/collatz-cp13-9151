"""Generate candidate weights (NumPy required); final verifier is integer-only."""
import hashlib, json
from pathlib import Path
import numpy as np
from verify_kl8501 import verify

M=3**12
R=M//3
L=R//3
Q=10**9
A,B,H=307743438,783050155,1411546466
r=np.arange(2,M,3,dtype=np.int64)
perm=(4*r%M)//3
i2=np.flatnonzero(r%9==2)
i8=np.flatnonzero(r%9==8)
j2=(((4*r[i2]-2)//3)%(M//3))//3
j8=(((2*r[i8]-1)//3)%(M//3))//3
d=np.ones(L)
for step in range(1,100):
    f=np.zeros(R)
    f[i2]=(B/Q)*d[j2]
    f[i8]=(H/Q)*d[j8]
    c=f.copy()
    for _ in range(23):
        c=f+(A/Q)*c[perm]
    v=c.reshape(3,L).min(axis=0)
    if (v/d).min()>1.000001:
        break
    d=v/v.min()
else:
    raise RuntimeError("No numerical candidate")
d=[max(1,int(v*Q)) for v in d]
f=[0]*R
for i,j in zip(i2.tolist(),j2.tolist()): f[i]=B*d[j]
for i,j in zip(i8.tolist(),j8.tolist()): f[i]=H*d[j]
perm=perm.tolist()
c=[0]*R
for _ in range(24):
    c=[(A*c[j]+f[i])//Q for i,j in enumerate(perm)]
doc={"level":12,"exponent":[8501,10000],"denominator":Q,
     "coefficients":[A,B,H],"weights":c,
     "weight_order":"increasing residue r=3*i+2 modulo 3^12",
     "weights_sha256":hashlib.sha256(",".join(map(str,c)).encode("ascii")).hexdigest()}
path=Path(__file__).with_name("regenerated_weights.json")
path.write_text(json.dumps(doc,separators=(",",":")),encoding="utf-8")
print(json.dumps(verify(path),indent=2))
