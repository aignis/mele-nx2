
import subprocess,json,hashlib,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'out/t1086'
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
(O/'audit.json').write_text(json.dumps(dict(control_relinked_sha256=sha(O/'control-relinked'),expected_control=m['binary_sha256'],objects_total=517,objects_replaced=1,objects_unchanged=516,control_object_sha256=pins,link_substitutions=diff,production_trace=trace,candidate_sha256=sha(O/'lift-host-t1086'),c_free=shutil.disk_usage('/mnt/c').free),indent=2))
print('AUDIT_PASS control ELF reproduced exactly; one isolated dispatch object')

# Guest addresses and every pointer relocation retain offset, symbol and addend.
for name,path in [('old',next(str(p) for p in objects if p.name=='dispatch_gen.o')),('new',str(O/'dispatch_gen.o'))]:
 subprocess.run(['aarch64-linux-gnu-objcopy','-O','binary','--only-section=.data.rel.ro',path,str(O/(name+'-rows.bin'))],check=True)
 (O/(name+'-relocations.txt')).write_text(subprocess.check_output(['aarch64-linux-gnu-readelf','-Wr',path],text=True))
def rowrel(name):
 s=(O/(name+'-relocations.txt')).read_text();a=s.index("Relocation section '.rela.data.rel.ro'");b=s.find('Relocation section',a+1)
 # ELF symbol table numbering may change when the immutable hash symbol is added.
 return [(f[0],*f[2:]) for line in s[a:b if b>=0 else None].splitlines()[2:] if len(f:=line.split())>=7]
assert (O/'old-rows.bin').read_bytes()==(O/'new-rows.bin').read_bytes()
assert rowrel('old')==rowrel('new') and len(rowrel('old'))==75320
(O/'row-identity.json').write_text(json.dumps(dict(bytes=(O/'old-rows.bin').stat().st_size,sha256=sha(O/'old-rows.bin'),relocations_equal=True,relocations=75320),indent=2))
print('ROW_IDENTITY_PASS')
