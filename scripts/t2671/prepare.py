"""Offline preparation and post-collection verification. Never opens FTP."""
import argparse,hashlib,json,subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2671';W=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare():
    receipt=json.loads((R/'out/t2665/ftp.json').read_text());p=Path(receipt['source'])
    assert sha(p)==receipt['sha256']=='fab53a0b27cd66377e5b4bf77c31e2bc074d96fdcc6d63aa5fb297e6d5b11100'
    with p.open('rb') as f:h=f.read(96)
    assert h[16:20]==b'NRO0' and p.stat().st_size==receipt['bytes']
    spec=dict(task='T2671',execution_gate='WAIT_P22_CLOSED_NO_FTP_OR_PROBES_BEFORE_CONFIRMATION',builds=[dict(label='flip-trace',nro=str(p),sha256=sha(p),bytes=p.stat().st_size,build=h[64:80].hex())],selection_policy='Discover all pending sessions of exact final build within the single collection connection; recursively retain capture bin/json and logs. No runs-old retrieval.')
    (O/'batch.json').write_text(json.dumps(spec,indent=2)+'\n');print('PREPARED_NO_FTP',spec['builds'][0]['build'])
def verify():
    receipt_path=O/'collection/receipt.json';receipt=json.loads(receipt_path.read_text());assert receipt['complete']
    manifest=O/'collection/flip-trace/manifest.sha256.json';m=json.loads(manifest.read_text());assert m['complete']
    files=[]
    for f in m['files']:
        p=Path(f['local']);p=p if p.is_absolute() else R/p
        assert f['verified'] and f['complete'] and p.stat().st_size==f['bytes'] and sha(p)==f['sha256']
        row=dict(remote=f['remote'],local=str(p.resolve()),bytes=f['bytes'],sha256=f['sha256'])
        if p.suffix=='.json':json.loads(p.read_text(encoding='utf-8-sig'));row['json_parse_verified']=True
        files.append(row)
    captures=[f for f in files if Path(f['local']).suffix in ('.bin','.json')]
    result=dict(task='T2671',collection_receipt=str(receipt_path),manifest=str(manifest),complete=True,build_runs=receipt['selected_runs'],files=files,capture_candidates=captures,capture_bin_json_present=any(f['local'].endswith('.bin') and f['bytes']>0 for f in captures) and any(f['local'].endswith('.json') for f in captures),limits=['Capture candidates require E1 semantic identification/decoding; transfer verification does not prove capture completeness or event validity.'])
    (O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('VERIFIED',len(files),'files; bin/json present',result['capture_bin_json_present'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--verify',action='store_true');a=p.parse_args();verify() if a.verify else prepare()
