"""Independent, exact finite-certificate checker. No solver or AI imports.
Row arithmetic is signed int64 AFTER a Python-integer overflow proof,
otherwise it falls back to unbounded Python integers.
Coefficient bounds are checked with unbounded Python integers.
"""
from __future__ import annotations
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
Q=10**9
GRID=10000
VERSION='cp13xa-cert-v1'
BASES=((1,4),(3,4),(3,2))

def require(ok,msg):
    if not ok: raise ValueError(msg)

def sha_file(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''): h.update(b)
    return h.hexdigest()

def exponent(tick):
    require(type(tick) is int and 1<=tick<=GRID,'Invalid exponent tick')
    g=math.gcd(tick,GRID);return tick//g,GRID//g

def coefficient_check(w,base,tick,upper):
    p,q=exponent(tick);n,d=base
    require(type(w) is int and 0<w<=2*Q,'Invalid coefficient')
    left=pow(w,q)*pow(d,p);right=pow(Q,q)*pow(n,p)
    require(left>=right if upper else left<=right,'Wrong rational coefficient direction')

def check_arrays(level,lo,hi,kind,coeff,c,d=None,chunk=262144):
    require(type(level) is int and 3<=level<=21,'Unsupported level')
    exponent(lo);exponent(hi)
    require(lo<=hi and kind in ('lower','upper'),'Invalid certificate scope')
    require(kind=='upper' or lo==hi,'Lower certificate must be one exponent')
    require(isinstance(coeff,list) and len(coeff)==3,'Invalid coefficients')
    for k,(w,base) in enumerate(zip(coeff,BASES)):
        coefficient_check(w,base,hi if kind=='upper' and k==2 else lo,kind=='upper')
    A,B,H=coeff;require(A<Q,'Radial resolvent requires A<Q')
    R=3**(level-1);L=R//3;M=3*R
    require(c.shape==(R,) and c.dtype==np.dtype('<i8'),'Bad full weight vector shape/dtype')
    cm,cp=int(c.min()),int(c.max());require(cm>0,'Nonpositive full weights')
    if kind=='upper':
        require(d is not None and d.shape==(L,) and d.dtype==np.dtype('<i8'),'Bad reduced weight vector shape/dtype')
        dm,dp=int(d.min()),int(d.max());require(dm>0,'Nonpositive reduced weights')
    else: dp=cp
    # Bound BOTH sums before int64 subtraction; both are nonnegative.
    fast=max(Q*cp,A*cp+max(B,H)*dp)<=np.iinfo(np.int64).max
    slack=None; gap=None
    if not fast:
        for i in range(R):
            r=3*i+2;rhs=A*int(c[((4*r)%M)//3])
            if r%9 in (2,8):
                y=(4*r-2)//3 if r%9==2 else (2*r-1)//3;j=(y%R)//3
                v=min(int(c[j]),int(c[j+L]),int(c[j+2*L])) if kind=='lower' else int(d[j])
                rhs+=(B if r%9==2 else H)*v
            s=rhs-Q*int(c[i]) if kind=='lower' else Q*int(c[i])-rhs
            require(s>=0,f'Row inequality failure at index {i}: {s}');slack=s if slack is None else min(slack,s)
    for start in range(0,R,chunk) if fast else ():
        stop=min(start+chunk,R);i=np.arange(start,stop,dtype=np.int64);r=3*i+2
        # Reconstruct from residues rather than using any solver-generated index arrays.
        rhs=A*c[((4*r)%M)//3]
        for phase,w in ((2,B),(8,H)):
            mask=r%9==phase
            y=((4*r[mask]-2)//3 if phase==2 else (2*r[mask]-1)//3)
            j=(y%R)//3
            if kind=='lower':
                v=np.minimum(np.minimum(c[j],c[j+L]),c[j+2*L])
            else:v=d[j]
            rhs[mask]+=w*v
        s=rhs-Q*c[start:stop] if kind=='lower' else Q*c[start:stop]-rhs
        m=int(s.min());require(m>=0,f'Row inequality failure at index {start+int(s.argmin())}: {m}')
        slack=m if slack is None else min(slack,m)
    if kind=='upper':
        for start in range(0,L,chunk):
            stop=min(start+chunk,L);v=np.minimum(np.minimum(c[start:stop],c[start+L:stop+L]),c[start+2*L:stop+2*L])
            s=d[start:stop]-v;m=int(s.min());require(m>0,f'Upper strict lift gap failure at {start+int(s.argmin())}')
            gap=m if gap is None else min(gap,m)
    return {'status':'PASS','kind':kind,'level':level,'lo_tick':lo,'hi_tick':hi,'rows':R,'min_weight':cm,'max_weight':cp,'min_row_slack':slack,'min_strict_lift_gap':gap,'denominator':Q}

def verify(directory):
    p=Path(directory);m=json.loads((p/'certificate.json').read_text(encoding='utf-8'))
    require(m.get('version')==VERSION and m.get('denominator')==Q and m.get('grid')==GRID,'Certificate schema mismatch')
    kind=m['kind'];require(kind in ('lower','upper'),'Invalid kind')
    names=['c.npy']+(['d.npy'] if kind=='upper' else [])
    require(set(m['sha256'])==set(names),'Certificate member list mismatch')
    for name in names:require(sha_file(p/name)==m['sha256'][name],f'Hash mismatch: {name}')
    c=np.load(p/'c.npy',mmap_mode='r',allow_pickle=False)
    d=np.load(p/'d.npy',mmap_mode='r',allow_pickle=False) if kind=='upper' else None
    try:
        result=check_arrays(m['level'],m['lo_tick'],m['hi_tick'],kind,m['coefficients'],c,d)
    finally:
        # Explicitly release mappings, including on rejected witnesses, for Windows rename/delete.
        if d is not None:d._mmap.close()
        c._mmap.close()
    result['certificate_manifest_sha256']=sha_file(p/'certificate.json')
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('directory');a=ap.parse_args()
    try:print(json.dumps(verify(a.directory),indent=2))
    except (ValueError,OSError,KeyError,TypeError,OverflowError) as e:ap.exit(2,'FAIL: '+str(e)+'\n')
