"""Fresh, fail-closed replay with the original clean-room checker. No solver or network calls."""
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path
from verify_milestone import inventory, certificate_dir
ROOT=Path(__file__).resolve().parent

def require(ok, msg):
    if not ok: raise ValueError(msg)

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text(encoding='utf-8'))

def compare(r, e):
    v=e['verification']; m=r['manifest']
    require(r['status']=='PASS' and r['manifest_sha256']==v['certificate_manifest_sha256'], 'PASS or manifest mismatch')
    require((m['kind'],m['level'],m['lo_tick'],m['hi_tick'],m['grid'],m['denominator'])==(v['kind'],20,v['lo_tick'],v['hi_tick'],10000,v['denominator']), 'Scope mismatch')
    require((r['rows_checked'],r['c']['min'],r['c']['max'],r['min_row_slack'])==(v['rows'],v['min_weight'],v['max_weight'],v['min_row_slack']), 'Row or range mismatch')
    require(r['c_sha256_matches_manifest'] is True and r['c']['sha256']==m['sha256']['c.npy'], 'c digest mismatch')
    require(r['row_class_counts_mod9']==dict.fromkeys(['2','5','8'],3**18), 'Row class mismatch')
    require(len(r['coefficient_tests'])==(3 if v['kind']=='lower' else 4) and all(x is True for x in r['coefficient_tests'].values()) and r['coefficients_equal_tightest'] is True and m['coefficients']==r['tightest_valid_coefficients'], 'Coefficient mismatch')
    require(r['c']['shape']==[3**19] and r['c']['descr']=='<i8' and r['c']['fortran_order'] is False, 'Full array shape or dtype mismatch')
    if v['kind']=='upper':
        require(r['d']['shape']==[3**18] and r['d']['descr']=='<i8' and r['d']['fortran_order'] is False and r['d']['min']>0, 'Reduced array shape, dtype or positivity mismatch')
        require(r['d_sha256_matches_manifest'] is True and r['d']['sha256']==m['sha256']['d.npy'], 'd digest mismatch')
        require(r['lift_gaps_checked']==3**18 and r['min_strict_lift_gap']==v['min_strict_lift_gap'] and r['min_strict_lift_gap']>0, 'Lift mismatch')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--certificates',type=Path,default=ROOT/'certificates',help='Directory holding <id>/certificate.json (or <id>/certificate/certificate.json)')
    ap.add_argument('--receipts',type=Path,help='New output directory; required for fresh replay')
    ap.add_argument('--recorded-only',action='store_true',help='Compare supplied Claude receipts, without reading arrays')
    ap.add_argument('--lower-only',action='store_true',help='Only the theorem witness, not grid optimality')
    args=ap.parse_args()
    require(sys.flags.optimize==0,'Do not use Python optimization for verification')
    entries=inventory(ROOT)
    require(len(entries)==11 and len({e['id'] for e in entries})==11,'Unexpected inventory')
    require(sorted(t for e in entries if e['verification']['kind']=='upper' for t in range(e['verification']['lo_tick'],e['verification']['hi_tick']+1))==list(range(9152,10001)),'Upper tick coverage mismatch')
    require([(e['verification']['lo_tick'],e['verification']['hi_tick']) for e in entries if e['verification']['kind']=='lower']==[(9151,9151)],'Lower tick mismatch')
    if args.lower_only: entries=entries[:1]
    if not args.recorded_only:
        require(args.receipts is not None,'Choose a new --receipts directory')
        args.receipts.mkdir(parents=True,exist_ok=False)
    for e in entries:
        cid=e['id']; require(Path(cid).name==cid and '/' not in cid and '\\' not in cid,'Invalid id')
        if args.recorded_only:
            out=ROOT/'independent_verification'/'receipts'/(cid+'.json')
        else:
            cert=certificate_dir(args.certificates,cid)
            require(sha(cert/'certificate.json')==e['verification']['certificate_manifest_sha256'],'Pinned manifest mismatch: '+cid)
            out=args.receipts/(cid+'.json')
            env=os.environ.copy(); env.pop('CP13_LEVEL',None); env.pop('PYTHONOPTIMIZE',None)
            subprocess.run([sys.executable,'-E','-B',str(ROOT/'independent_verification'/'cleanroom_verify.py'),str(cert),str(out)],env=env,check=True)
        result=read(out)
        if not args.recorded_only: require(result['manifest']==read(cert/'certificate.json'),'Receipt manifest contents differ from pinned file')
        compare(result,e); print('PASS receipt comparison:',cid,flush=True)
    print(('RECORDED_INDEPENDENT_PASS_ONLY' if args.recorded_only else 'FRESH_INDEPENDENT_PASS') + (' (LOWER ONLY)' if args.lower_only else ''))

if __name__=='__main__':
    try: main()
    except (ValueError,OSError,KeyError,TypeError,subprocess.CalledProcessError) as e: sys.exit('FAIL: '+str(e))
