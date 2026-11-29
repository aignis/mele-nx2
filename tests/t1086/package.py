
import subprocess,json,hashlib,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1086')
def git(*args):return subprocess.check_output(['git','-C',str(R),*args],text=True).strip()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert git('status','--porcelain')==''
commit=git('rev-parse','HEAD');assert git('rev-parse','HEAD^').startswith('8588962f')
O=W/commit[:8];O.mkdir(exist_ok=False)
for src in [R/'out/t1086/build.json',R/'out/t1086/audit.json',R/'out/t1086/row-identity.json',R/'out/t1086/switch-recipe.json',R/'out/t1086/dispatch_gen.c',R/'out/t1086/dispatch_gen-switch.o',R/'out/t1086/librecomp-dispatch-hash.a',R/'out/t1086/test/result.json',W/'summary.json',W/'decision.json',W/'candidate.json',W/'preregistration.json']:
 shutil.copyfile(src,O/src.name)
shutil.copytree(R/'tests/t1086',O/'tests',ignore=shutil.ignore_patterns('__pycache__'))
subprocess.run(['git','-C',str(R),'bundle','create',str(O/'candidate.bundle'),'HEAD','^8588962f'],check=True)
receipt=dict(commit=commit,parent=git('rev-parse','HEAD^'),branch=git('branch','--show-current'),binary_sha256=sha(W/'lift-host-t1086'),raw_evidence=str(W),scope='Only1b: immutable hash dispatcher; original counters and sampling unchanged. No bank observer changes, no NRO, FTP, shader capture or producer changes.',production_semantics='All hits and misses counted regardless of sampling; exact control callback and cadence retained. uint64 keys; open addressing; immutable index adds1MiB. Compile-time option independent of instrumentation/sampling, frozen before guest; no runtime selector overhead.',evidence={str(p.relative_to(O)):sha(p) for p in O.rglob('*') if p.is_file()})
(O/'receipt.json').write_text(json.dumps(receipt,indent=2))
print(O)
