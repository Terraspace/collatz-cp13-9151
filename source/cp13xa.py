"""Local CP13-XA solver. No network, model calls, database writes or execution of agent code."""
from __future__ import annotations
import argparse, json, hashlib, math, os, shutil, time, uuid, sys, subprocess
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import psutil
import cp13xa_verify as ev
Q=ev.Q;GRID=ev.GRID
ROOT=Path(__file__).resolve().parent
BASE=ROOT/'CP13XA'/'baseline'
VERSION='cp13xa-local-v1'

def atomic_json(p,o):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    tmp.write_text(json.dumps(o,indent=2,allow_nan=False)+'\n',encoding='utf-8');os.replace(tmp,p)

def coeffs(lo,hi,upper):
    out=[]
    for k,(n,d) in enumerate(ev.BASES):
        tick=hi if upper and k==2 else lo;p,q=ev.exponent(tick)
        w=max(1,int(Q*(n/d)**(p/q)))
        rhs=pow(Q,q)*pow(n,p);den=pow(d,p)
        def cmp(w):return pow(w,q)*den-rhs
        while cmp(w)>0:w-=1
        while cmp(w+1)<=0:w+=1
        if upper and cmp(w)!=0:w+=1
        ev.coefficient_check(w,(n,d),tick,upper);out.append(w)
    return out

def estimate(level):
    # Conservative allowance for permutations, gathers, int64 indexing temporaries,
    # vectors, verifier mmap and Python/NumPy workspaces; not an OS reservation.
    return 112*3**(level-1)+128*1024**2

def available():
    a=psutil.virtual_memory().available
    # Linux containers can have a lower cgroup limit than host memory.
    try:
        lim=Path('/sys/fs/cgroup/memory.max').read_text().strip()
        if lim!='max':a=min(a,max(0,int(lim)-int(Path('/sys/fs/cgroup/memory.current').read_text())))
    except (OSError,ValueError):pass
    return a

class Operator:
    def __init__(self,level):
        self.level=level;self.R=R=3**(level-1);self.L=L=R//3
        self.perms=[]
        # P(i)=4i+2 modulo R. P^j evaluated in chunks to avoid large temporary arrays.
        for j in (1,2,4,8,16):
            m=pow(4,j);b=2*(m-1)//3;p=np.empty(R,dtype=np.int32)
            for start in range(0,R,1048576):
                end=min(R,start+1048576);i=np.arange(start,end,dtype=np.int64)
                p[start:end]=(m*i+b)%R
            self.perms.append(p)
        # x=9k+2: child=12k+2 -> index 4k modulo L.
        # x=9k+8: child=6k+5 -> index 2k+1 modulo L.
        j=np.arange(L,dtype=np.int64)
        self.j2=(4*j%L).astype(np.int32);self.j8=((2*j+1)%L).astype(np.int32)
    def full(self,d,a,b,h):
        c=np.zeros(self.R,dtype=np.float64);c[0::3]=b*d[self.j2];c[2::3]=h*d[self.j8]
        # 32-term geometric sum in 5 doubling passes. Numerical only.
        power=a
        for p in self.perms:
            c+=power*c[p];power*=power
        return c
    def reduce(self,c):return c.reshape(3,self.L).min(axis=0)
    def iterate(self,coeff,iterations,seconds,margin,initial=None):
        a,b,h=[w/Q for w in coeff];d=np.ones(self.L) if initial is None else initial.copy()
        start=time.monotonic();hist=[];why='iteration_limit';lo=hi=0.;it=0
        for it in range(1,iterations+1):
            v=self.reduce(self.full(d,a,b,h))
            if not np.all(np.isfinite(v)) or v.min()<=0:
                why='nonpositive_or_nonfinite_iteration';break
            ratios=v/d;lo=float(ratios.min());hi=float(ratios.max());del ratios
            if it==1 or it%10==0:hist.append([it,lo,hi])
            if lo>1+margin:why='numerical_lower_signal';break
            # Tail bounded above for the exact real resolvent; the float signal is not a proof.
            tail=a**32/(1-a)*max(b,h)*float(d.max())/float(d.min())
            if hi+tail<1-margin:why='numerical_upper_signal';break
            if seconds and time.monotonic()-start>=seconds:why='time_limit';break
            if it<iterations:d=v/v.max()
        hist.append([it,lo,hi]);return d,{'iterations':it,'ratio_min':lo,'ratio_max':hi,'min_normalized_weight':float(d.min()/d.max()),'stop':why,'elapsed_seconds':round(time.monotonic()-start,3),'history':hist[-40:]}
    def exact_candidate(self,d,coeff,kind,scale):
        a,b,h=coeff
        if not np.all(np.isfinite(d)) or d.min()<=0:return None,None,'Invalid numerical weights'
        w=np.maximum(1,np.floor(d/d.max()*scale)).astype('<i8')
        bound=(max(b,h)*int(w.max())+Q-a-1)//(Q-a)+2
        if max(Q*bound,a*bound+max(b,h)*int(w.max())+Q)>np.iinfo(np.int64).max:
            return None,None,'Integer reconstruction overflow bound'
        f=np.zeros(self.R,dtype='<i8');f[0::3]=b*w[self.j2];f[2::3]=h*w[self.j8]
        c=np.full(self.R,bound if kind=='upper' else 0,dtype='<i8')
        offset=Q-1 if kind=='upper' else 0
        for _ in range(32):c=(a*c[self.perms[0]]+f+offset)//Q
        return c,w if kind=='upper' else None,None

def write_cert(path,level,lo,hi,kind,coeff,c,d):
    # Check independently before storing, then replay the stored artifact.
    result=ev.check_arrays(level,lo,hi,kind,coeff,c,d)
    path.mkdir(parents=True,exist_ok=False)
    np.save(path/'c.npy',c,allow_pickle=False)
    if d is not None:np.save(path/'d.npy',d,allow_pickle=False)
    names=['c.npy']+(['d.npy'] if d is not None else [])
    atomic_json(path/'certificate.json',{'version':ev.VERSION,'grid':GRID,'denominator':Q,'kind':kind,'level':level,'lo_tick':lo,'hi_tick':hi,'coefficients':coeff,'sha256':{n:ev.sha_file(path/n) for n in names}})
    return ev.verify(path)

def baseline(run):
    run=Path(run);target=run/'baseline'
    if target.exists():
        v=ev.verify(target)
        if (v["level"],v["lo_tick"],v["hi_tick"],v["kind"])!=(12,8501,8501,"lower"):raise ValueError("Baseline scope mismatch")
        return v
    # Original independent CP13 Python-integer verifier, exact unchanged evidence.
    p=subprocess.run([sys.executable,str(BASE/'verify_kl8501.py'),str(BASE/'weights.json')],capture_output=True,text=True,check=True)
    print(p.stdout,flush=True)
    old=json.loads((BASE/'weights.json').read_bytes());c=np.array(old['weights'],dtype='<i8')
    return write_cert(target,12,8501,8501,'lower',old['coefficients'],c,None)

def load_records(run,verify=True):
    records=[]
    for p in sorted((run/'attempts').glob('*/result.json')):
        r=json.loads(p.read_text(encoding='utf-8'))
        if r.get('version')!=VERSION or r.get('id')!=p.parent.name:raise ValueError('Unknown result version or identity: '+str(p))
        if r['status'] in ('certified_lower','certified_upper'):
            if verify:
                v=ev.verify(p.parent/'certificate')
                if v!=r['verification'] or (r['level'],r['lo_tick'],r['hi_tick'],r['status'])!=(v['level'],v['lo_tick'],v['hi_tick'],'certified_'+v['kind']):raise ValueError('Certificate/result mismatch: '+str(p))
        records.append(r)
    for r in records:
        if r['status'] not in ('certified_lower','certified_upper','unknown'):raise ValueError('Unknown attempt classification')
    lowers=[(12,8501)]+[(r['level'],r['lo_tick']) for r in records if r['status']=='certified_lower']
    for r in records:
        if r['status']=='certified_upper' and any(l<=r['level'] and r['lo_tick']<=t<=r['hi_tick'] for l,t in lowers):raise ValueError('Contradictory exact results; stop for independent review')
    return records

def ensure_ram(level,args):
    need=estimate(level);limit=min(int(args.ram_gib*1024**3),int(.70*available())) if args.ram_gib else int(.70*available())
    if need>limit:raise MemoryError(f'Level {level} estimated {need/1024**3:.2f} GiB exceeds safe allowance {limit/1024**3:.2f} GiB; close applications or explicitly choose a lower level')

def attempt(run,op,lo,hi,args):
    ident=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+uuid.uuid4().hex[:10]
    path=run/'attempts'/ident;path.mkdir(parents=True,exist_ok=False)
    r={'version':VERSION,'id':ident,'level':op.level,'lo_tick':lo,'hi_tick':hi,'status':'unknown','settings':{'iterations':args.iterations,'seconds':args.seconds,'scale':args.scale,'margin':args.margin},'diagnostics':[],'errors':[]}
    atomic_json(path/'started.json',r)
    print(f'Level {op.level}, [{lo/GRID:.4f}, {hi/GRID:.4f}]',flush=True)
    # Upper coefficients dominate the full interval; at a singleton their difference
    # from lower coefficients is at most one unit of 1/Q.
    upper=coeffs(lo,hi,True)
    d,diag=op.iterate(upper,args.iterations,args.seconds,args.margin);r['diagnostics'].append({'operator':'upper','coefficients':upper,**diag})
    choices=[]
    if lo==hi and diag['stop']!='numerical_upper_signal':choices.append(('lower',coeffs(lo,hi,False)))
    if diag['stop']!='numerical_lower_signal':choices.append(('upper',upper))
    for kind,co in choices:
        # Save disk space by refusing before constructing a candidate too large to persist.
        need=8*op.R+(8*op.L if kind=='upper' else 0)+1024**2
        if shutil.disk_usage(run).free<need+args.disk_reserve_gib*1024**3:
            r['errors'].append({'kind':kind,'message':'Disk reserve would be breached'});r['resource_stop']='disk_reserve';break
        try:
            c,w,err=op.exact_candidate(d,co,kind,args.scale)
            if err:raise ValueError(err)
            result=ev.check_arrays(op.level,lo,hi,kind,co,c,w)
            result=write_cert(path/'certificate',op.level,lo,hi,kind,co,c,w)
            r['status']='certified_'+kind;r['verification']=result;break
        except (ValueError,OverflowError) as e:r['errors'].append({'kind':kind,'message':str(e)})
        finally:
            if 'c' in locals():del c
            if 'w' in locals():del w
    atomic_json(path/'result.json',r)
    print(f"  {r['status']}: ratios {diag['ratio_min']:.9f} .. {diag['ratio_max']:.9f}, {diag['iterations']} iterations",flush=True)
    return r

def best_at(records,level):
    best=8501 if level>=12 else 0
    for r in records:
        if r['status']=='certified_lower' and r['level']<=level:best=max(best,r['lo_tick'])
    return best

def cover(records,level,lo,hi):
    # A union of exact upper intervals covers the discrete grid, no monotonicity assumption.
    nxt=lo
    for a,b in sorted((r['lo_tick'],r['hi_tick']) for r in records if r['level']==level and r['status']=='certified_upper'):
        if b<nxt:continue
        if a>nxt:break
        nxt=max(nxt,b+1)
        if nxt>hi:return True
    return nxt>hi

def report(run,records,lolevel=12,hilevel=18,top=10000):
    rows=[]
    for level in range(lolevel,hilevel+1):
        best=best_at(records,level)
        upper=[(r['lo_tick'],r['hi_tick']) for r in records if r['level']==level and r['status']=='certified_upper']
        # Count unresolved grid points above the lower certificate, not a continuous supremum.
        remaining=[t for t in range(best+1,top+1) if not any(a<=t<=b for a,b in upper)]
        rows.append({'level':level,'active_weights':3**(level-1),'estimated_ram_gib':round(estimate(level)/1024**3,3),'best_certified_tick':best,'best_certified_beta':best/GRID,'upper_intervals':upper,'unresolved_grid_count':len(remaining),'highest_unresolved_tick':max(remaining,default=None),'grid_maximum_proved_through_tick':top if not remaining and best<=top else None})
    return {'last_resource_stop':json.loads((run/'LAST_RESOURCE_STOP.json').read_bytes()) if (run/'LAST_RESOURCE_STOP.json').exists() else None,'version':VERSION,'grid':GRID,'scope':'Fixed CP13 grammar and finite residue potential only. Inherited lower certificates lift exactly. Upper intervals are level-specific. No global exponent optimum, density-one or Collatz claim.','levels':rows,'attempts':len(records),'certified_lower':sum(r['status']=='certified_lower' for r in records),'certified_upper':sum(r['status']=='certified_upper' for r in records),'unknown':sum(r['status']=='unknown' and r['lo_tick']==r['hi_tick'] for r in records),'interval_splits':sum(r['status']=='unknown' and r['lo_tick']<r['hi_tick'] for r in records),'pending_interrupted':sum(not (p.parent/'result.json').exists() for p in (run/'attempts').glob('*/started.json'))}

def sweep(run,args):
    records=load_records(run);remaining=args.max_attempts
    for level in range(args.min_level,args.max_level+1):
        best=best_at(records,level)
        if best>=args.max_tick or cover(records,level,best+1,args.max_tick):continue
        try:ensure_ram(level,args)
        except MemoryError as e:
            atomic_json(run/'LAST_RESOURCE_STOP.json',{'level':level,'reason':str(e)})
            raise
        op=Operator(level)
        # Highest-first, interval domination, no assumption of monotonicity in beta.
        # Start with the actual uncovered intervals, including resumed sweeps.
        stack=[];start=None
        for tick in range(best+1,args.max_tick+1):
            if not cover(records,level,tick,tick):
                if start is None:start=tick
            elif start is not None:stack.append((start,tick-1));start=None
        if start is not None:stack.append((start,args.max_tick))
        while stack and remaining>0:
            lo,hi=stack.pop();lo=max(lo,best_at(records,level)+1)
            if lo>hi or cover(records,level,lo,hi):continue
            prev=[r for r in records if (r['level'],r['lo_tick'],r['hi_tick'])==(level,lo,hi)]
            if prev and not prev[-1].get('resource_stop') and not (args.retry_unknown and lo==hi and all(r['status']=='unknown' for r in prev)):
                r=prev[-1]
            else:
                r=attempt(run,op,lo,hi,args);records.append(r);remaining-=1
            if r.get('resource_stop'):
                atomic_json(run/'LAST_RESOURCE_STOP.json',{'level':level,'reason':r['resource_stop'],'attempt':r['id']})
                return report(run,records,args.min_level,args.max_level,args.max_tick)
            if r['status']=='unknown' and lo<hi:
                mid=(lo+hi)//2;stack.append((lo,mid));stack.append((mid+1,hi))
            atomic_json(run/'CP13XA_REPORT.json',report(run,records,args.min_level,args.max_level,args.max_tick))
        del op
        if remaining<=0:break
    return report(run,records,args.min_level,args.max_level,args.max_tick)

def review_packet(run,records):
    overview=report(run,records);unknown=[r for r in records if r['status']=='unknown' and r['lo_tick']==r['hi_tick'] and r['lo_tick']>best_at(records,r['level']) and not cover(records,r['level'],r['lo_tick'],r['hi_tick'])]
    # Compact, deterministic diagnostics. A broad interval split is routine, not a failure.
    priority=sorted(unknown,key=lambda r:(r['level'],r['hi_tick'],r['id']),reverse=True)[:12]
    cert=[r for r in records if r['status']=='certified_lower']
    best=sorted(cert,key=lambda r:(r['lo_tick'],r['level']),reverse=True)[:6]
    body={'overview':overview,'highest_priority_unresolved_singletons':priority,'recent_resource_stops':[r for r in records if r.get('resource_stop')][-3:],'best_exact_lower_records':best,'review_questions':['Check exact coefficient directions, all-lift minima, overflow bounds, and upper witness proof.','For unresolved singleton attempts, distinguish slow iteration, conditioning/rounding, resource bounds and true infeasibility. Propose a concrete local solver improvement, not a change to the grammar.','Investigate a rigorous relation across levels or a theoretical ceiling, without assuming monotonicity in beta.','Do not call an unknown infeasible; do not claim literature priority or Collatz. Do not execute arbitrary agent code on the host.']}
    return '# CP13-XA local solver review packet\n\nOwner-generated local diagnostics; verify certificates separately. No paid requests were made by the solver.\n\n```json\n'+json.dumps(body,indent=2)+'\n```\n'

def options(p):
    p.add_argument('--iterations',type=int,default=160);p.add_argument('--seconds',type=float,default=180,help='Approximate per-attempt numerical iteration budget; one iteration can exceed this')
    p.add_argument('--margin',type=float,default=1e-8);p.add_argument('--scale',type=int,default=10**9)
    p.add_argument('--ram-gib',type=float,default=0,help='Additional RAM cap; always limited to 70%% of available memory')
    p.add_argument('--disk-reserve-gib',type=float,default=2)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',type=Path,default=ROOT/'CP13XA'/'runs'/'main');sub=ap.add_subparsers(dest='cmd',required=True)
    sub.add_parser('baseline');p=sub.add_parser('point');p.add_argument('--level',type=int,required=True);p.add_argument('--tick',type=int,required=True);p.add_argument('--hi-tick',type=int);options(p)
    p=sub.add_parser('sweep');p.add_argument('--min-level',type=int,default=12);p.add_argument('--max-level',type=int,default=15);p.add_argument('--max-tick',type=int,default=10000);p.add_argument('--max-attempts',type=int,default=100);p.add_argument('--retry-unknown',action='store_true');options(p)
    sub.add_parser('status');sub.add_parser('review-pack');sub.add_parser('verify-all');p=sub.add_parser('verify');p.add_argument('directory',type=Path)
    a=ap.parse_args();run=a.run.resolve()
    if a.cmd in ('status','review-pack','verify','verify-all'):
        import cp13xa2
        return cp13xa2.main()
    try:
        if a.cmd=='verify':print(json.dumps(ev.verify(a.directory),indent=2));return 0
        run.mkdir(parents=True,exist_ok=True)
        if a.cmd=='baseline':print(json.dumps(baseline(run),indent=2));return 0
        # Single writer lock. A crash can leave the lock: inspect process, then remove manually.
        if a.cmd in ('point','sweep'):
            if not (1<=a.iterations<=100000 and math.isfinite(a.seconds) and a.seconds>=0 and 0<a.margin<.01 and 1<=a.scale<=2*10**9 and math.isfinite(a.ram_gib) and a.ram_gib>=0 and math.isfinite(a.disk_reserve_gib) and a.disk_reserve_gib>=0):raise ValueError('Invalid solver settings')
            lock=run/'RUNNING.lock';fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL);os.write(fd,str(os.getpid()).encode());os.close(fd)
            try:
                baseline(run)
                (run/'LAST_RESOURCE_STOP.json').unlink(missing_ok=True)
                if a.cmd=='point':
                    hi=a.tick if a.hi_tick is None else a.hi_tick;ev.exponent(a.tick);ev.exponent(hi)
                    if not (12<=a.level<=18 and a.tick<=hi):raise ValueError('Invalid point scope')
                    try:ensure_ram(a.level,a)
                    except MemoryError as e:
                        atomic_json(run/'LAST_RESOURCE_STOP.json',{'level':a.level,'reason':str(e)});raise
                    r=attempt(run,Operator(a.level),a.tick,hi,a);atomic_json(run/'CP13XA_REPORT.json',report(run,load_records(run)));print(json.dumps(r,indent=2));return 0
                if not (12<=a.min_level<=a.max_level<=18 and 8501<=a.max_tick<=10000 and a.max_attempts>=1):raise ValueError('Invalid sweep scope')
                result=sweep(run,a);atomic_json(run/'CP13XA_REPORT.json',result);print(json.dumps(result,indent=2));return 0
            finally:lock.unlink(missing_ok=True)
        if (run/'RUNNING.lock').exists():raise ValueError('Solver writer lock exists; stop solver before status/review-pack')
        baseline(run);records=load_records(run);result=report(run,records)
        atomic_json(run/'CP13XA_REPORT.json',result)
        if a.cmd=='review-pack':
            p=run/'CP13XA_SOLVER_REVIEW.md';p.write_text(review_packet(run,records),encoding='utf-8');print(p)
        else:print(json.dumps(result,indent=2))
        return 0
    except (OSError,ValueError,KeyError,TypeError,MemoryError,OverflowError,subprocess.CalledProcessError) as e:
        print('STOP: '+str(e),file=sys.stderr);return 2
    except KeyboardInterrupt:print('Interrupted. Completed attempt records retained.',file=sys.stderr);return 130
if __name__=='__main__':raise SystemExit(main())
