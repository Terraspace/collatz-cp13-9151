"""Copy pinned local certificates into a new self-contained publication directory; replay before publishing it."""
import argparse, json, shutil, sys, zipfile, os
from pathlib import Path
from datetime import datetime, timezone
from verify_milestone import inventory,verify,require,ROOT
from cp13xa3_verify import sha_file
from check_release import checked_files

def write_hashes(root):
    files=sorted(p for p in root.rglob('*') if p.is_file() and p!=root/'SHA256SUMS')
    with (root/'SHA256SUMS').open('w',encoding='utf-8',newline='\n') as f:
        for p in files:
            print('Hashing '+str(p.relative_to(root)),flush=True)
            f.write(sha_file(p)+'  '+p.relative_to(root).as_posix()+'\n')

def assemble(run,dest,make_zip=False,data_only=False):
    records=inventory();run=run.resolve();dest=dest.resolve();stage=dest.with_name(dest.name+'.partial');archive=dest.with_suffix('.zip');ztmp=archive.with_name(archive.name+'.partial')
    require(not (run/'RUNNING.lock').exists(),'Stop the solver and inspect any stale RUNNING.lock first')
    require(not dest.exists() and not stage.exists(),'Destination or partial directory already exists; choose a new destination')
    require(ROOT not in dest.parents and dest!=ROOT and run not in dest.parents and dest!=run,'Destination must be outside the source archive and solver run')
    if make_zip:require(not archive.exists() and not ztmp.exists(),'ZIP destination already exists')
    dest.parent.mkdir(parents=True,exist_ok=True)
    planned=[]
    for r in records:
        v=r['verification'];p=run/'attempts'/r['id']/'certificate'
        require(sha_file(p/'certificate.json')==v['certificate_manifest_sha256'],'Local manifest differs from pin: '+str(p))
        names=['certificate.json','c.npy']+(['d.npy'] if v['kind']=='upper' else [])
        for name in names:require((p/name).is_file(),'Missing payload '+str(p/name))
        planned.append((r,p,names))
    size=sum((p/n).stat().st_size for _,p,ns in planned for n in ns)
    require(shutil.disk_usage(dest.parent).free>=size*(2 if make_zip else 1)+1024**3,'Insufficient free disk (including 1 GiB reserve)')
    # Copy only checksum-pinned release files, never .git, secrets, or generated outputs.
    listed=checked_files(ROOT)
    stage.mkdir()
    for rel in listed:
        if data_only and rel.as_posix()!='evidence/certificate_index.json': continue
        target=stage.joinpath(*rel.parts); target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT.joinpath(*rel.parts),target)
    if data_only:
        (stage/'README_DATA.md').write_text(
            '# CP13-9151 original certificate data\n\n'
            'Eleven level-20 integer witnesses, byte-preserved manifests and NPY arrays.\n'
            'Use the matching v0.9151 source release and run its verify_milestone.py or replay_independent.py '
            'with --certificates pointing to this directory\'s certificates subdirectory. '
            'See evidence/certificate_index.json for immutable manifest pins and verification.json for assembly replay. '
            'The DOI and license are assigned by the archive depositor. No claim of Collatz convergence or priority.\n',
            encoding='utf-8')
    for r,p,names in planned:
        target=stage/'certificates'/r['id'];target.mkdir(parents=True)
        for n in names:
            print('Copying '+r['id']+'/'+n,flush=True);shutil.copyfile(p/n,target/n)
    result=verify(ROOT,certificates=stage/'certificates')
    (stage/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    (stage/'ASSEMBLY_STATUS.txt').write_text('COMPLETE: fresh exact replay PASS for all eleven pinned certificates.\nSee verification.json and SHA256SUMS.\n',encoding='utf-8')
    write_hashes(stage);require(not dest.exists(),'Destination appeared during assembly');stage.rename(dest)
    if make_zip:
        with zipfile.ZipFile(ztmp,'x',allowZip64=True,compression=zipfile.ZIP_STORED) as z:
            for p in sorted(dest.rglob('*')):
                if p.is_file():print('Archiving '+str(p.relative_to(dest)),flush=True);z.write(p,p.relative_to(dest).as_posix())
        require(not archive.exists(),'ZIP destination appeared during assembly');ztmp.rename(archive)
    print('COMPLETE:',dest,flush=True)
    if make_zip:print('ZIP:',archive,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',required=True,type=Path);ap.add_argument('--dest',required=True,type=Path);ap.add_argument('--zip',action='store_true');ap.add_argument('--data-only',action='store_true',help='Only certificate payloads, index and verification receipt, for a separate data deposit');a=ap.parse_args()
    try:assemble(a.run,a.dest,a.zip,a.data_only)
    except (ValueError,OSError,KeyError,TypeError,IndexError,OverflowError) as e:ap.exit(2,'STOP: '+str(e)+'\nPartial output may remain for inspection; the source ledger is untouched.\n')
