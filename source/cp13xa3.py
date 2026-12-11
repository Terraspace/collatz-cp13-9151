"""CP13-XA3 native OpenMP solver driver. No network, model calls or database writes."""
from __future__ import annotations
import argparse, json, hashlib, math, os, shutil, time, uuid, sys, subprocess
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import psutil
import cp13xa3_verify as ev
Q=ev.Q;GRID=ev.GRID
ROOT=Path(__file__).resolve().parent
BASE=ROOT/'CP13XA'/'baseline'
VERSION='cp13xa-local-v1' # ledger compatibility
BACKEND='cp13xa3-native-v1'
EXE=ROOT/'native'/('cp13xa3.exe' if os.name=='nt' else 'cp13xa3')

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

def estimate(level,kernel="stream"):
    R=3**(level-1);L=R//3
    # Stream: two L vectors in both native phases. Cycle: R+L. Jacobi: 2R+L.
    # 256 MiB allowance for overhead; OS file-cache residency is not a hard cap.
    return (16*L if kernel=="stream" else (8 if kernel=="cycle" else 16)*R+8*L)+256*1024**2

def available():
    a=psutil.virtual_memory().available
    # Linux containers can have a lower cgroup limit than host memory.
    try:
        lim=Path('/sys/fs/cgroup/memory.max').read_text().strip()
        if lim!='max':
            # Inactive file cache is reclaimable; count working set conservatively.
            cur=int(Path('/sys/fs/cgroup/memory.current').read_text());stats=dict(x.split() for x in Path('/sys/fs/cgroup/memory.stat').read_text().splitlines())
            a=min(a,max(0,int(lim)-cur+int(stats.get('inactive_file',0))))
    except (OSError,ValueError):pass
    return a

class Operator:
    def __init__(self,level):
        self.level=level;self.R=3**(level-1);self.L=self.R//3
    def bind(self,run,path,lo,hi,args):
        self.run,self.path,self.args=run,path,args
        self.warm='-';self.warm_source='uniform'
        if args.cold:return
        # Prefer an interrupted/completed attempt of this exact scope, then
        # last level checkpoint, then a verified lower potential at a coarser level.
        candidates=[]
        for p in (run/'attempts').glob('*/started.json'):
            if p.parent==path:continue
            r=json.loads(p.read_bytes())
            q=p.parent/'checkpoint.bin'
            if (r['level'],r['lo_tick'],r['hi_tick'])==(self.level,lo,hi) and q.is_file():candidates.append(q)
        cache=run/'native_warm'/f'level_{self.level}.bin'
        if cache.is_file():candidates.append(cache)
        for q in sorted(candidates[:-1] if cache.is_file() else candidates,key=lambda p:p.stat().st_mtime,reverse=True)+([cache] if cache.is_file() else []):
            if q.stat().st_size==8*self.L:
                self.warm=str(q.resolve());self.warm_source=str(q.relative_to(run));return
        if args.cold:return
        # Existing exact lower records have already been checked by the driver.
        records=load_records(run,verify=False)
        records=[r for r in records if r['status']=='certified_lower' and r['level']<=self.level]
        if records:
            r=max(records,key=lambda r:(r['lo_tick'],r['level']))
            q=run/'attempts'/r['id']/'certificate'/'c.npy';k=r['level']
        else:q=run/'baseline'/'c.npy';k=12
        c=np.load(q,mmap_mode='r',allow_pickle=False);l=3**(k-2)
        if self.L%l:raise ValueError('Warm-start scope mismatch')
        # Stream the lifted reduced potential; no dense tile allocation.
        warm=path/'warm_input.bin'
        with warm.open('wb') as f:
            for start in range(0,self.L,262144):
                j=np.arange(start,min(start+262144,self.L),dtype=np.int64)%l
                v=np.minimum(np.minimum(c[j],c[j+l]),c[j+2*l]).astype('<f8')
                f.write(v.tobytes())
        self.warm=str(warm.resolve());self.warm_source=f'lower level {k}: {q.parent.parent.name}'
    def native(self,*args):
        if not EXE.is_file():raise ValueError('Native executable missing; run build_cp13xa3.cmd or build_cp13xa3.sh')
        p=subprocess.run([str(EXE),*map(str,args)],cwd=self.path,stdout=subprocess.PIPE,text=True,check=True)
        return json.loads(p.stdout)
    def iterate(self,coeff,iterations,seconds,margin,initial=None):
        source='-' if self.args.cold else self.warm
        diag=self.native('iterate',self.level,*coeff,iterations,seconds,margin,self.args.threads,self.args.checkpoint_every,source,self.args.kernel)
        diag['warm_source']='uniform' if source=='-' else self.warm_source
        diag['backend']=BACKEND;diag['threads']=self.args.threads;diag['kernel']=self.args.kernel
        (self.path/'warm_input.bin').unlink(missing_ok=True)
        return None,diag
    def exact_candidate(self,d,coeff,kind,scale):
        for name in ('c.npy','d.npy'):(self.path/name).unlink(missing_ok=True)
        self.native('candidate',self.level,*coeff,kind,scale,self.args.threads,self.args.kernel)
        c=self.path/'c.npy'
        w=self.path/'d.npy' if kind=='upper' else None
        return c,w,None
    def cleanup(self,r):
        for name in ('c.npy','d.npy','c.bin','w.bin','warm_input.bin'):(self.path/name).unlink(missing_ok=True)
        q=self.path/'checkpoint.bin'
        if q.exists() and not (r['status']=='unknown' and r['lo_tick']==r['hi_tick']):
            dst=self.run/'native_warm'/f'level_{self.level}.bin';dst.parent.mkdir(exist_ok=True)
            os.replace(q,dst)
        # Keep unresolved singleton and interrupted checkpoints in their attempt dirs.

def write_cert(path,level,lo,hi,kind,coeff,c,d):
    # Only publish a certificate directory after independent exact replay.
    path=Path(path);tmp=path.with_name(path.name+'.tmp-'+uuid.uuid4().hex);tmp.mkdir(parents=True)
    try:
        np.save(tmp/'c.npy',c,allow_pickle=False)
        if d is not None:np.save(tmp/'d.npy',d,allow_pickle=False)
        names=['c.npy']+(['d.npy'] if d is not None else [])
        atomic_json(tmp/'certificate.json',{'version':ev.VERSION,'grid':GRID,'denominator':Q,'kind':kind,'level':level,'lo_tick':lo,'hi_tick':hi,'coefficients':coeff,'sha256':{n:ev.sha_file(tmp/n) for n in names}})
        result=ev.verify(tmp);os.rename(tmp,path);return result
    finally:
        if tmp.exists():shutil.rmtree(tmp)

def write_native_cert(path,level,lo,hi,kind,coeff,c,d):
    # Native candidate already uses NPY. Move it without loading or copying the vector.
    path=Path(path);tmp=path.with_name(path.name+'.tmp-'+uuid.uuid4().hex);tmp.mkdir(parents=True)
    try:
        os.replace(c,tmp/'c.npy')
        if d is not None:os.replace(d,tmp/'d.npy')
        names=['c.npy']+(['d.npy'] if d is not None else [])
        atomic_json(tmp/'certificate.json',{'version':ev.VERSION,'grid':GRID,'denominator':Q,'kind':kind,'level':level,'lo_tick':lo,'hi_tick':hi,'coefficients':coeff,'sha256':{n:ev.sha_file(tmp/n) for n in names}})
        result=ev.verify(tmp);os.rename(tmp,path);return result
    finally:
        if tmp.exists():shutil.rmtree(tmp)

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
    paths=sorted((run/'attempts').glob('*/result.json'))
    if verify and paths:print(f'Replaying {len(paths)} stored attempt records and exact certificates...',flush=True)
    for p in paths:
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

def recorded_manifest(path, level, lo, hi, kind, v=None):
    """Metadata integrity only: never read array payloads or replay rows."""
    raw=(path/'certificate.json').read_bytes();m=json.loads(raw)
    def require(ok,msg):
        if not ok:raise ValueError(f'{path}: {msg}')
    require(m.get('version')==ev.VERSION and m.get('grid')==GRID and m.get('denominator')==Q,'Manifest schema mismatch')
    require((m['level'],m['lo_tick'],m['hi_tick'],m['kind'])==(level,lo,hi,kind),'Manifest scope mismatch')
    require(type(level) is int and level>=3 and type(lo) is int and type(hi) is int and 1<=lo<=hi<=GRID,'Invalid scope')
    require(kind in ('lower','upper') and (kind=='upper' or lo==hi),'Invalid kind/scope')
    names=['c.npy']+(['d.npy'] if kind=='upper' else [])
    require(set(m['sha256'])==set(names),'Manifest members mismatch')
    digest=hashlib.sha256(raw).hexdigest()
    if v is not None:
        require(v['status']=='PASS' and (v['level'],v['lo_tick'],v['hi_tick'],v['kind'])==(level,lo,hi,kind),'Recorded verification scope mismatch')
        require(v['certificate_manifest_sha256']==digest and v['denominator']==Q,'Recorded manifest digest or denominator mismatch')
        require(v['rows']==3**(level-1) and 0<v['min_weight']<=v['max_weight'] and v['min_row_slack']>=0,'Invalid recorded row statistics')
        require(v['min_strict_lift_gap']>0 if kind=='upper' else v['min_strict_lift_gap'] is None,'Invalid recorded strict gap')
    for name in names:
        h=m['sha256'][name];require(isinstance(h,str) and len(h)==64 and all(c in '0123456789abcdef' for c in h),'Invalid member digest')
        q=path/name
        with q.open('rb') as f:
            version=np.lib.format.read_magic(f)
            if version==(1,0):shape,order,dtype=np.lib.format.read_array_header_1_0(f)
            elif version==(2,0):shape,order,dtype=np.lib.format.read_array_header_2_0(f)
            else:raise ValueError(f'{q}: unsupported NPY header version')
            n=3**(level-(1 if name=='c.npy' else 2))
            require(shape==(n,) and dtype==np.dtype('<i8') and not order,'Array header mismatch')
            require(q.stat().st_size==f.tell()+8*n,'Array length mismatch')
    return digest


def recorded_records(run):
    records=load_records(run,verify=False)
    recorded_manifest(run/'baseline',12,8501,8501,'lower')
    for r in records:
        if not (type(r['level']) is int and r['level']>=3 and type(r['lo_tick']) is int and type(r['hi_tick']) is int and 1<=r['lo_tick']<=r['hi_tick']<=GRID):
            raise ValueError('Invalid recorded attempt scope: '+r['id'])
        if r['status'].startswith('certified_'):
            recorded_manifest(run/'attempts'/r['id']/'certificate',r['level'],r['lo_tick'],r['hi_tick'],r['status'][10:],r['verification'])
    return records


def ranges(ticks):
    out=[]
    for t in ticks:
        if out and t==out[-1][1]+1:out[-1][1]=t
        else:out.append([t,t])
    return out

def ensure_ram(level,args):
    need=estimate(level,args.kernel);limit=min(int(args.ram_gib*1024**3),int(.70*available())) if args.ram_gib else int(.70*available())
    if need>limit:raise MemoryError(f'Level {level} estimated {need/1024**3:.2f} GiB exceeds safe allowance {limit/1024**3:.2f} GiB; close applications or explicitly choose a lower level')

def attempt(run,op,lo,hi,args):
    ident=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+uuid.uuid4().hex[:10]
    path=run/'attempts'/ident;path.mkdir(parents=True,exist_ok=False)
    r={'version':VERSION,'id':ident,'level':op.level,'lo_tick':lo,'hi_tick':hi,'status':'unknown','settings':{'iterations':args.iterations,'seconds':args.seconds,'scale':args.scale,'margin':args.margin,'kernel':args.kernel,'threads':args.threads,'checkpoint_every':args.checkpoint_every,'history_policy':'recorded' if args.recorded_history else 'replay'},'diagnostics':[],'errors':[],'backend':BACKEND}
    atomic_json(path/'started.json',r)
    need=8*op.R+32*op.L+16*1024**2
    if shutil.disk_usage(run).free<need+args.disk_reserve_gib*1024**3:
        r['resource_stop']='disk_reserve';r['errors'].append({'kind':'resource','message':'Insufficient disk for native scratch, checkpoints and certificate'})
        atomic_json(path/'result.json',r);return r
    try:ensure_ram(op.level,args)
    except MemoryError as e:
        r['resource_stop']=str(e);atomic_json(path/'result.json',r);return r
    op.bind(run,path,lo,hi,args)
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
            candidate_start=time.monotonic()
            c,w,err=op.exact_candidate(d,co,kind,args.scale)
            if err:raise ValueError(err)
            r.setdefault('timings',{})['candidate_seconds']=time.monotonic()-candidate_start
            print('  hashing and exact-verifying candidate...',flush=True)
            verify_start=time.monotonic()
            result=write_native_cert(path/'certificate',op.level,lo,hi,kind,co,c,w)
            r['timings']['hash_and_verify_seconds']=time.monotonic()-verify_start
            r['status']='certified_'+kind;r['verification']=result;break
        except (ValueError,OverflowError,subprocess.CalledProcessError) as e:r['errors'].append({'kind':kind,'message':str(e)})
        finally:
            if 'c' in locals():del c
            if 'w' in locals():del w
    atomic_json(path/'result.json',r)
    op.cleanup(r)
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

def report(run,records,lolevel=12,hilevel=None,top=10000,mode="recorded"):
    if hilevel is None:hilevel=max([12]+[r["level"] for r in records])
    rows=[]
    for level in range(lolevel,hilevel+1):
        best=best_at(records,level)
        upper=[(r['lo_tick'],r['hi_tick']) for r in records if r['level']==level and r['status']=='certified_upper']
        # Count unresolved grid points above the lower certificate, not a continuous supremum.
        remaining=[t for t in range(best+1,top+1) if not any(a<=t<=b for a,b in upper)]
        rows.append({'level':level,'active_weights':3**(level-1),'estimated_ram_gib':round(estimate(level)/1024**3,3),'jacobi_ram_gib':round(estimate(level,'jacobi')/1024**3,3),'best_certified_tick':best,'best_certified_beta':best/GRID,'upper_intervals':upper,'unresolved_grid_count':len(remaining),'highest_unresolved_tick':max(remaining,default=None),'unresolved_intervals':ranges(remaining),'recorded_upper_coverage_complete':not remaining and best<=top,'exact_grid_maximum_tick':best if not remaining and best<=top else None,'grid_maximum_proved_through_tick':top if not remaining and best<=top else None})
    return {'last_resource_stop':json.loads((run/'LAST_RESOURCE_STOP.json').read_bytes()) if (run/'LAST_RESOURCE_STOP.json').exists() else None,'version':VERSION,'backend':BACKEND,'grid':GRID,'verification_mode':mode,'verification_note':'Recorded PASS results; no fresh payload hashes or row replay' if mode=='recorded' else 'All baseline and stored certificates replayed in this invocation','scope':'Fixed CP13 grammar and finite residue potential only. Inherited lower certificates lift exactly. Upper intervals are level-specific. No global exponent optimum, density-one or Collatz claim.','levels':rows,'attempts':len(records),'certified_lower':sum(r['status']=='certified_lower' for r in records),'certified_upper':sum(r['status']=='certified_upper' for r in records),'unknown':sum(r['status']=='unknown' and r['lo_tick']==r['hi_tick'] for r in records),'interval_splits':sum(r['status']=='unknown' and r['lo_tick']<r['hi_tick'] for r in records),'pending_interrupted':sum(not (p.parent/'result.json').exists() for p in (run/'attempts').glob('*/started.json'))}

def sweep(run,args):
    records=recorded_records(run) if args.recorded_history else load_records(run);remaining=args.max_attempts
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
                return report(run,records,12,max([args.max_level]+[r["level"] for r in records]),args.max_tick)
            if r['status']=='unknown' and lo<hi:
                mid=(lo+hi)//2;stack.append((lo,mid));stack.append((mid+1,hi))
            atomic_json(run/'CP13XA_REPORT.json',report(run,records,12,max([args.max_level]+[r["level"] for r in records]),args.max_tick))
        del op
        if remaining<=0:break
    return report(run,records,12,max([args.max_level]+[r["level"] for r in records]),args.max_tick)

def review_packet(run,records,mode="recorded"):
    overview=report(run,records,mode=mode);unknown=[r for r in records if r['status']=='unknown' and r['lo_tick']==r['hi_tick'] and r['lo_tick']>best_at(records,r['level']) and not cover(records,r['level'],r['lo_tick'],r['hi_tick'])]
    # Compact, deterministic diagnostics. A broad interval split is routine, not a failure.
    priority=sorted(unknown,key=lambda r:(r['level'],r['hi_tick'],r['id']),reverse=True)[:12]
    cert=[r for r in records if r['status']=='certified_lower']
    best=sorted(cert,key=lambda r:(r['lo_tick'],r['level']),reverse=True)[:6]
    body={'overview':overview,'highest_priority_unresolved_singletons':priority,'recent_resource_stops':[r for r in records if r.get('resource_stop')][-3:],'best_exact_lower_records':best,'upper_certificate_index':[{'id':r['id'],'level':r['level'],'lo_tick':r['lo_tick'],'hi_tick':r['hi_tick'],'verification':r['verification']} for r in records if r['status']=='certified_upper'],'review_questions':['Check exact coefficient directions, all-lift minima, overflow bounds, and upper witness proof.','For unresolved singleton attempts, distinguish slow iteration, conditioning/rounding, resource bounds and true infeasibility. Propose a concrete local solver improvement, not a change to the grammar.','Investigate a rigorous relation across levels or a theoretical ceiling, without assuming monotonicity in beta.','Do not call an unknown infeasible; do not claim literature priority or Collatz. Do not execute arbitrary agent code on the host.']}
    return '# CP13-XA local solver review packet\n\nOwner-generated local diagnostics; verify certificates separately. No paid requests were made by the solver.\n\n```json\n'+json.dumps(body,indent=2)+'\n```\n'

def options(p):
    p.add_argument('--iterations',type=int,default=160);p.add_argument('--seconds',type=float,default=180,help='Approximate per-attempt numerical iteration budget; one iteration can exceed this')
    p.add_argument('--margin',type=float,default=1e-8);p.add_argument('--scale',type=int,default=10**9)
    p.add_argument('--ram-gib',type=float,default=0,help='Additional RAM cap; always limited to 70%% of available memory')
    p.add_argument('--disk-reserve-gib',type=float,default=2)
    p.add_argument('--threads',type=int,default=max(1,psutil.cpu_count(logical=False) or 1))
    p.add_argument('--checkpoint-every',type=int,default=10)
    p.add_argument('--kernel',choices=['stream','cycle','jacobi'],default='stream')
    p.add_argument('--recorded-history',action='store_true',help='Use historical recorded PASS + manifest/header checks, not fresh payload replay; new certificates always replayed')
    p.add_argument('--cold',action='store_true',help='Ignore numerical warm starts for a cold benchmark')

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',type=Path,default=ROOT/'CP13XA'/'runs'/'main');sub=ap.add_subparsers(dest='cmd',required=True)
    sub.add_parser('baseline');p=sub.add_parser('point');p.add_argument('--level',type=int,required=True);p.add_argument('--tick',type=int,required=True);p.add_argument('--hi-tick',type=int);options(p)
    p=sub.add_parser('sweep');p.add_argument('--min-level',type=int,default=12);p.add_argument('--max-level',type=int,default=15);p.add_argument('--max-tick',type=int,default=10000);p.add_argument('--max-attempts',type=int,default=100);p.add_argument('--retry-unknown',action=argparse.BooleanOptionalAction,default=True);options(p)
    p=sub.add_parser('preflight');p.add_argument('--level',type=int,default=20);p.add_argument('--kernel',choices=['stream','cycle','jacobi'],default='stream');sub.add_parser('status');sub.add_parser('review-pack');sub.add_parser('verify-all');p=sub.add_parser('verify');p.add_argument('directory',type=Path)
    a=ap.parse_args();run=a.run.resolve()
    try:
        if a.cmd=='preflight':
            if not 12<=a.level<=21:raise ValueError('Unsupported level')
            R=3**(a.level-1);L=R//3;need=estimate(a.level,a.kernel);avail=available();disk=shutil.disk_usage(ROOT).free
            print(json.dumps({'level':a.level,'kernel':a.kernel,'rows':R,'reduced_rows':L,'estimated_ram_gib':need/1024**3,'available_ram_gib':avail/1024**3,'safe_ram_gib':.70*avail/1024**3,'upper_certificate_gib':8*(R+L)/1024**3,'free_disk_gib':disk/1024**3,'ram_pass':need<=.70*avail,'disk_pass':disk>=8*R+32*L+16*1024**2+2*1024**3},indent=2));return 0 if need<=.70*avail and disk>=8*R+32*L+16*1024**2+2*1024**3 else 2
        if a.cmd=='verify':print(json.dumps(ev.verify(a.directory),indent=2));return 0
        run.mkdir(parents=True,exist_ok=True)
        if a.cmd=='baseline':print(json.dumps(baseline(run),indent=2));return 0
        # Single writer lock. A crash can leave the lock: inspect process, then remove manually.
        if a.cmd in ('point','sweep'):
            if not (1<=a.threads<=256 and 1<=a.checkpoint_every<=100000 and 1<=a.iterations<=100000 and math.isfinite(a.seconds) and a.seconds>=0 and 0<a.margin<.01 and 1<=a.scale<=2*10**9 and math.isfinite(a.ram_gib) and a.ram_gib>=0 and math.isfinite(a.disk_reserve_gib) and a.disk_reserve_gib>=0):raise ValueError('Invalid solver settings')
            lock=run/'RUNNING.lock';fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL);os.write(fd,str(os.getpid()).encode());os.close(fd)
            try:
                baseline(run)
                (run/'LAST_RESOURCE_STOP.json').unlink(missing_ok=True)
                if a.cmd=='point':
                    hi=a.tick if a.hi_tick is None else a.hi_tick;ev.exponent(a.tick);ev.exponent(hi)
                    if not (12<=a.level<=21 and a.tick<=hi):raise ValueError('Invalid point scope')
                    try:ensure_ram(a.level,a)
                    except MemoryError as e:
                        atomic_json(run/'LAST_RESOURCE_STOP.json',{'level':a.level,'reason':str(e)});raise
                    recorded_records(run) if a.recorded_history else load_records(run) # explicit historical policy
                    r=attempt(run,Operator(a.level),a.tick,hi,a)
                    if r.get('resource_stop'):atomic_json(run/'LAST_RESOURCE_STOP.json',{'level':a.level,'reason':r['resource_stop'],'attempt':r['id']})
                    atomic_json(run/'CP13XA_REPORT.json',report(run,load_records(run,verify=False)));print(json.dumps(r,indent=2));return 2 if r.get('resource_stop') else 0
                if not (12<=a.min_level<=a.max_level<=21 and 8501<=a.max_tick<=10000 and a.max_attempts>=1):raise ValueError('Invalid sweep scope')
                result=sweep(run,a);atomic_json(run/'CP13XA_REPORT.json',result);print(json.dumps(result,indent=2));return 0
            finally:lock.unlink(missing_ok=True)
        lock=run/'RUNNING.lock';fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL);os.write(fd,str(os.getpid()).encode());os.close(fd)
        try:
            mode='replayed' if a.cmd=='verify-all' else 'recorded'
            records=recorded_records(run)
            if mode=='replayed':
                baseline(run);records=load_records(run)
            result=report(run,records,mode=mode)
            atomic_json(run/'CP13XA_REPORT.json',result)
            if a.cmd in ('review-pack','verify-all'):
                p=run/'CP13XA_SOLVER_REVIEW.md';p.write_text(review_packet(run,records,mode),encoding='utf-8');print(p)
            print(json.dumps(result,indent=2));return 0
        finally:lock.unlink(missing_ok=True)
    except (OSError,ValueError,KeyError,TypeError,MemoryError,OverflowError,subprocess.CalledProcessError) as e:
        print('STOP: '+str(e),file=sys.stderr);return 2
    except KeyboardInterrupt:print('Interrupted. Completed attempt records retained.',file=sys.stderr);return 130
if __name__=='__main__':raise SystemExit(main())
