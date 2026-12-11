"""Verify the pinned CP13-XA3 level-20 milestone; no solver or network calls."""
import argparse, json, hashlib, sys
from pathlib import Path
from datetime import datetime, timezone
import cp13xa3_verify as exact
ROOT=Path(__file__).resolve().parent

def require(ok, message):
    if not ok: raise ValueError(message)

def read_json(p): return json.loads(p.read_text(encoding='utf-8'))

def inventory(root=ROOT):
    e=root/'evidence'
    ix=read_json(e/'certificate_index.json')
    require((ix['schema'],ix['level'],ix['grid'],ix['best_tick'],ix['top_tick'])==('cp13-9151-milestone-v1',20,10000,9151,10000),'Unexpected milestone scope')
    report=read_json(e/'CP13XA_REPORT.json')
    review=json.loads((e/'CP13XA_SOLVER_REVIEW.md').read_text(encoding='utf-8').split('```json\n',1)[1].split('\n```',1)[0])
    require(report==review['overview'],'Report and review overview disagree')
    require(report['verification_mode']=='recorded','Unexpected report verification mode')
    lower=[r for r in review['best_exact_lower_records'] if r['level']==20 and r['lo_tick']==9151]
    uppers=sorted((r for r in review['upper_certificate_index'] if r['level']==20),key=lambda r:r['lo_tick'])
    require(len(lower)==1 and len(uppers)==10,'Expected one lower and ten upper certificates')
    expected=[{'id':r['id'],'verification':r['verification']} for r in lower+uppers]
    require(ix['certificates']==expected,'Certificate index differs from recorded evidence')
    require(len({r['id'] for r in expected})==11,'Duplicate certificate identity')
    next_tick=9152
    for i,r in enumerate(expected):
        v=r['verification']; ident=r['id']
        require(Path(ident).name==ident and '/' not in ident and '\\' not in ident and ident not in ('.','..'),'Invalid attempt identity')
        require(v['status']=='PASS' and v['level']==20 and v['rows']==3**19 and v['denominator']==10**9 and v['min_weight']>0 and v['min_row_slack']>=0,'Invalid recorded verification')
        digest=v['certificate_manifest_sha256']; require(len(digest)==64 and all(ch in '0123456789abcdef' for ch in digest),'Invalid digest')
        if i==0:
            require((v['kind'],v['lo_tick'],v['hi_tick'])==('lower',9151,9151),'Invalid lower scope')
        else:
            require(v['kind']=='upper' and v['min_strict_lift_gap']>0 and v['lo_tick']==next_tick and v['lo_tick']<=v['hi_tick']<=10000,'Gap, overlap or invalid upper scope')
            next_tick=v['hi_tick']+1
    require(next_tick==10001,'Incomplete upper grid coverage')
    levels=report['levels']
    require([x['level'] for x in levels]==list(range(12,21)),'Unexpected refinement history')
    for row in levels:
        k=row['level']; u=[r for r in review['upper_certificate_index'] if r['level']==k]
        require(sorted((r['lo_tick'],r['hi_tick']) for r in u)==sorted(map(tuple,row['upper_intervals'])),'Upper inventory mismatch')
        require(all(r['verification']['status']=='PASS' and r['verification']['rows']==3**(k-1) and r['verification']['min_row_slack']>=0 and r['verification']['min_strict_lift_gap']>0 for r in u),'Historical upper record invalid')
        covered={t for r in u for t in range(r['lo_tick'],r['hi_tick']+1)}
        require(set(range(row['best_certified_tick']+1,10001))<=covered and row['unresolved_grid_count']==0 and row['exact_grid_maximum_tick']==row['best_certified_tick'],'Historical coverage gap')
    return expected

def certificate_dir(base, ident):
    """Support both flat data archives and the original attempts directory."""
    p=Path(base)/ident
    return p if (p/'certificate.json').is_file() else p/'certificate'

def verify(root=ROOT, metadata_only=False, certificates=None, lower_only=False):
    records=inventory(root)
    base=Path(certificates) if certificates is not None else root/'certificates'
    if lower_only: records=records[:1]
    receipt={'schema':'cp13-9151-verification-v1','timestamp_utc':datetime.now(timezone.utc).isoformat(),'mode':'recorded_metadata_only' if metadata_only else 'fresh_exact_replay','grid':10000,'level':20,'best_tick':9151,'upper_grid_coverage':[9152,10000],'unresolved_grid_count':0,'certificates':[]}
    receipt['scope']='lower_only' if lower_only else 'all_level_20_witnesses'
    if lower_only:
        receipt.pop('upper_grid_coverage');receipt.pop('unresolved_grid_count')
    if metadata_only:
        receipt['status']='RECORDED_PASS_ONLY';receipt['certificates']=records;return receipt
    for r in records:
        p=certificate_dir(base,r['id']); v=r['verification']
        print('Replaying '+r['id']+' '+str(v['lo_tick'])+'..'+str(v['hi_tick']),file=sys.stderr,flush=True)
        require(exact.sha_file(p/'certificate.json')==v['certificate_manifest_sha256'],'Pinned manifest mismatch: '+str(p))
        m=read_json(p/'certificate.json')
        if v['kind']=='lower':require(m['coefficients']==[281225632,768543691,1449242665],'Lower coefficient mismatch with paper')
        actual=exact.verify(p)
        require(actual==v,'Fresh verification differs from recorded result: '+str(p))
        receipt['certificates'].append({'id':r['id'],'verification':actual})
    receipt['status']='PASS';return receipt

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--metadata-only',action='store_true');ap.add_argument('--receipt',type=Path);ap.add_argument('--certificates',type=Path,help='Flat certificate directory or original attempts directory');ap.add_argument('--lower-only',action='store_true');a=ap.parse_args()
    try:
        if a.receipt:require(not a.receipt.exists(),'Receipt exists; choose a new file')
        result=verify(metadata_only=a.metadata_only,certificates=a.certificates,lower_only=a.lower_only); text=json.dumps(result,indent=2)+'\n'
        if a.receipt:
            with a.receipt.open('x',encoding='utf-8') as f:f.write(text)
        print(text,end='')
    except (ValueError,OSError,KeyError,TypeError,IndexError,OverflowError) as e:ap.exit(2,'FAIL: '+str(e)+'\n')
