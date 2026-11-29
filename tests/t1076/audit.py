
import subprocess,json,hashlib,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'out/t1076'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t976/build.json').read_text())
candidate=json.loads((O/'build.json').read_text())
old=m['link'];new=candidate['link']
diff=[(a,b) for a,b in zip(old,new) if a!=b]
assert len(old)==len(new) and len(diff)==3
assert sum(a.endswith('/dispatch_gen.o') for a,b in diff)==1
objects=[Path(x) for x in old if x.endswith('.o')]
assert len(objects)==517
pins={str(p):sha(p) for p in objects}
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
cmd=[str(O/'control-relinked') if x.endswith('/lift-host-t976') else '-Wl,-Map='+str(O/'control-relinked.map') if x.startswith('-Wl,-Map=') else x for x in old]
with (O/'control-relink.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
assert sha(O/'control-relinked')==m['binary_sha256'],'Control does not reproduce'
assert all(sha(p)==digest for p,digest in pins.items())
trace=subprocess.check_output(['git','-C',str(R),'grep','-n','-E','recomp_lookup_calls|recomp_sample_enabled|patch_dispatch_counter','--','runtime','tools','scripts'],text=True)
(O/'audit.json').write_text(json.dumps(dict(control_relinked_sha256=sha(O/'control-relinked'),expected_control=m['binary_sha256'],objects_total=517,objects_replaced=1,objects_unchanged=516,control_object_sha256=pins,link_substitutions=diff,production_trace=trace,candidate_sha256=sha(O/'lift-host-t1076'),c_free=shutil.disk_usage('/mnt/c').free),indent=2))
print('AUDIT_PASS control ELF reproduced exactly; one isolated dispatch object')
