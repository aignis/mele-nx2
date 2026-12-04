"""Receipt-bound input ISA while link is running; linked ISA remains pending."""
from pathlib import Path
import subprocess,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3265';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();auditor=R/'out/133-savedata-names-isa/audit.py';handoff=R/'out/t3264/handoff.json';cache={}
for row in json.loads(handoff.read_text())['objects']:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 report=O/(row['member']+'-input.json');p=subprocess.run(['python3',str(auditor),row['path'],str(report)],capture_output=True,text=True);report.with_suffix('.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;r=json.loads(report.read_text());assert not r['prohibited'] and not r['observed_sme_sve'];assert sha(row['path'])==row['sha256']
 cache[row['sha256']]=dict(report=str(report),sha256=sha(report),decoded_words=r['decoded_words'],receipt=row['receipt'],receipt_sha256=row['receipt_sha256'],reused_from='T3265 prelink input audit; linked contribution still audited separately')
(O/'input-cache.json').write_text(json.dumps(cache,indent=2));print('PASS prelink input ISA',len(cache))
