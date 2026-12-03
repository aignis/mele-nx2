"""Local-only final identity preparation; collection remains explicitly gated."""
import hashlib,json
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2657'
def prepare():
    items=json.loads((R/'out/t2650/manifest.json').read_text())['files']
    d=json.loads((R/'out/t2655/ftp.json').read_text())
    items.append(dict(local=d['source'],sha256=d['sha256'],bytes=d['bytes']))
    builds=[]
    for label,prefix,item in zip(['r1-corrected','r3','f4-v1-t2592'],['88c2fc81','92a1387d','ff2f8ba0'],items):
        p=Path(item['local']);digest=hashlib.sha256(p.read_bytes()).hexdigest()
        assert digest==item['sha256'] and digest.startswith(prefix) and p.stat().st_size==item['bytes']
        with p.open('rb') as f:header=f.read(96)
        assert header[16:20]==b'NRO0'
        builds.append(dict(label=label,nro=str(p),sha256=digest,bytes=item['bytes'],build=header[64:80].hex()))
    spec=dict(task='T2657',builds=builds,execution_gate='USER_CONFIRM_ALL_TESTS_CLOSED_AND_FTP_AVAILABLE',selection_policy='Discover every pending run for these three exact final builds before any file transfer. This includes all crash/partial sessions. Persist selected IDs in receipt; do not collect other builds or runs-old.')
    (O/'batch.json').write_text(json.dumps(spec,indent=2)+'\n')
    print('PREPARED_NO_FTP',[(b['label'],b['build'],b['sha256'][:8]) for b in builds])
if __name__=='__main__':prepare()
