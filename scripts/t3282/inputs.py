"""Prelink ISA of receipt-bound objects; does not accept a final NRO."""
from pathlib import Path
import subprocess,json,hashlib,sys
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3282';O.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
auditor=R/'out/133-savedata-names-isa/audit.py';assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
cache=json.loads((O/'input-cache.json').read_text())if(O/'input-cache.json').exists()else {}
receipts=sys.argv[1:] or [str(R/'out/t3273/build/backend.receipt.json'),str(R/'out/t3278/lift_session.receipt.json'),str(R/'out/t3278/lift_profile_integration.receipt.json')]
for receipt_path in receipts:
 receipt=Path(receipt_path);data=json.loads(receipt.read_text());obj=data['object'];path=Path(obj['path']);h=obj['sha256']
 if not path.exists():path=receipt.parent/path.name
 assert sha(path)==h,(path,'object changed')
 if h in cache:continue
 report=O/(path.name+'-'+h[:8]+'-input.json');p=subprocess.run(['python3',str(auditor),str(path),str(report)],capture_output=True,text=True);report.with_suffix('.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 result=json.loads(report.read_text());assert not result['prohibited']and not result['observed_sme_sve'];assert sha(path)==h
 cache[h]=dict(report=str(report),sha256=sha(report),decoded_words=result['decoded_words'],receipt=str(receipt),receipt_sha256=sha(receipt),reused_from='T3282 receipt-bound prelink input ISA; linked bytes separately audited')
 (O/'input-cache.json').write_text(json.dumps(cache,indent=2));print('PASS input',path.name,flush=True)
