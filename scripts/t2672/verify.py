"""Verify collected flip capture identities and device-generated binary digest offline."""
import hashlib,json,subprocess,datetime
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2672';C=R/'out/t2671/collection';W=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fnv(data):
    h=14695981039346656037
    for b in data:h=((h^b)*1099511628211)&0xffffffffffffffff
    return '%016x'%h

def main():
    c=json.loads((C/'receipt.json').read_text());assert c['complete'] and all(x['complete'] for x in c['archives'])
    m=json.loads((C/'flip-trace/manifest.sha256.json').read_text());assert m['complete'];files=[];captures=[]
    for f in m['files']:
        p=Path(f['local']);p=p if p.is_absolute() else R/p
        assert f['complete'] and f['verified'] and p.stat().st_size==f['bytes'] and sha(p)==f['sha256']
        files.append(dict(f,local=str(p.resolve())))
    for f in files:
        if Path(f['local']).name!='flip-trace-120.json':continue
        p=Path(f['local']);j=json.loads(p.read_text());parts=f['remote'].split('/');build,run=parts[3:5]
        assert j['build']==build and j['run']==run and j['binary']=='flip-trace-120.bin'
        binary=next(x for x in files if x['remote']=='/me1/runs/'+build+'/'+run+'/flip-trace-120.bin')
        computed=fnv(Path(binary['local']).read_bytes());assert computed==j['binary_fnv1a64'].lower()
        captures.append(dict(build=build,run=run,binary=binary['local'],metadata=str(p),binary_sha256=binary['sha256'],metadata_sha256=f['sha256'],binary_bytes=binary['bytes'],binary_fnv1a64=computed,digest_verified=True,window_complete=j.get('window_complete'),persistence_verified=j.get('persistence_verified'),completed_flips=j.get('completed_flips'),persisted_records=j.get('persisted_records'),errors=j.get('errors'),lost=j.get('lost'),io_errno=j.get('io_errno')))
    assert captures,'Required flip-trace-120 bin/json pair absent'
    receipt=dict(task='T2672',complete=True,verification=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip(),collection_receipt=str(C/'receipt.json'),collection_receipt_sha256=sha(C/'receipt.json'),archives=c['archives'],captures=captures,files=files,limits=['Transfer and binary digest verified. Semantic analysis and invariants belong to extractor T2654; capture status is preserved without converting it into a performance PASS.'])
    (O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');(O/'t2654-inputs.json').write_text(json.dumps(dict(task='T2672',captures=captures),indent=2)+'\n')
    print('PASS',len(files),'files',len(captures),'capture pairs, device FNV verified')
if __name__=='__main__':main()
