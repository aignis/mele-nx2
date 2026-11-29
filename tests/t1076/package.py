
import subprocess,json,hashlib,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1076')
def git(*args):return subprocess.check_output(['git','-C',str(R),*args],text=True).strip()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert git('status','--porcelain')==''
commit=git('rev-parse','HEAD');assert git('rev-parse','HEAD^').startswith('8588962f')
O=W/commit[:8];O.mkdir(exist_ok=False)
for src in [R/'out/t1076/build.json',R/'out/t1076/audit.json',R/'out/t1076/trace.json',R/'out/t1076/control-compilation-check.json',R/'out/t1076/test/result.json',W/'summary.json',W/'decision.json',W/'candidate.json',W/'preregistration.json']:
 shutil.copyfile(src,O/src.name)
shutil.copytree(R/'tests/t1076',O/'tests',ignore=shutil.ignore_patterns('__pycache__'))
subprocess.run(['git','-C',str(R),'bundle','create',str(O/'candidate.bundle'),'HEAD','^8588962f'],check=True)
receipt=dict(commit=commit,parent=git('rev-parse','HEAD^'),branch=git('branch','--show-current'),binary_sha256=sha(W/'lift-host-t1076'),raw_evidence=str(W),scope='Only1a: sampling-gated global lookup diagnostic. No bank observer changes, no NRO, FTP, shader capture or producer changes.',production_semantics='Count includes sampled calls only, frozen while sampling off; callback, symbol, misses and cadence retained.',evidence={str(p.relative_to(O)):sha(p) for p in O.rglob('*') if p.is_file()})
(O/'receipt.json').write_text(json.dumps(receipt,indent=2))
print(O)
