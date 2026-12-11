"""Verify the SHA256SUMS inventory without relying on platform-specific tools."""
import argparse, hashlib, re, sys
from pathlib import Path, PurePosixPath

def file_sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''): h.update(block)
    return h.hexdigest()

def checked_files(root):
    root=Path(root).resolve(); seen=set(); result=[]
    for line in (root/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        match=re.fullmatch(r'([0-9a-f]{64})  (.+)',line)
        if not match: raise ValueError('Malformed checksum line: '+line)
        digest,name=match.groups(); rel=PurePosixPath(name)
        if rel.is_absolute() or '..' in rel.parts or '\\' in name or ':' in name or not rel.parts or rel in seen:
            raise ValueError('Unsafe or duplicate checksum path: '+name)
        p=root.joinpath(*rel.parts)
        if not p.is_file() or root not in p.resolve().parents or p.is_symlink(): raise ValueError('Missing or unsafe file: '+name)
        if file_sha(p)!=digest: raise ValueError('SHA-256 mismatch: '+name)
        seen.add(rel); result.append(rel)
    if not result: raise ValueError('Empty checksum list')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',nargs='?',type=Path,default=Path(__file__).resolve().parent);a=p.parse_args()
    try: print('SHA256 PASS:',len(checked_files(a.root)),'listed files (not a mathematical replay)')
    except (ValueError,OSError) as e: sys.exit('FAIL: '+str(e))
