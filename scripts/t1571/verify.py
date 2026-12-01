from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/130-vs127-dispatch-cost');P=O.parent/'130-bounded-cpu-pie'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks={}
for name in ['bounded_dispatch.c','bounded_dispatch_guest.S','lift_safe_dispatch.c','partial-mode.c']:
 local=R/'runtime/switch/source'/name;fixed=P/'source/runtime/switch/source'/name
 assert sha(local)==sha(fixed),name
 checks[name]=sha(local)
selected=json.loads((O.parent/'130-bounded-dispatch-prepared/selected-inputs.json').read_text())
for name in ['bounded_dispatch.o','bounded_dispatch_guest.o','bounded_native_v2.o']:
 assert sha(P/'objects'/name)==selected['runtime'][name],name
 checks[name]=sha(P/'objects'/name)
for name in ['lift_safe_dispatch.o','partial-mode.o']:
 assert sha(P/'runtime'/name)==selected['runtime_v2_overrides'][name],name
 checks[name]=sha(P/'runtime'/name)
manifest=json.loads((O/'manifest.json').read_text())
for name,row in manifest.items():assert sha(O/name)==row['sha256'] and (O/name).stat().st_size==row['size'],name
(O/'verification.json').write_text(json.dumps(dict(pass_all=True,source_and_effective_object_hashes=checks,artifacts=len(manifest)),indent=2))
print('PASS exact source/effective candidate objects and',len(manifest),'artifacts')
