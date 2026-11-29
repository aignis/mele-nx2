import json,hashlib,subprocess,shlex,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'out/t984';O.mkdir(parents=True,exist_ok=True)
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ref=Path('/home/icasula/e1-t945-thor-paths/out/t945');parent=Path('/home/icasula/e1-t976-thor-calibration/out/t976/build.json')
p=json.loads(parent.read_text());cmd=p['link'];assert p['binary_sha256']=='0e7dca8415217dc57cbdb586d5305af8f49c4468a915880f23a08419eb747a29'
base=Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/project/runtime/bare/libc_shims.c').read_text()
new=(R/'runtime/bare/libc_shims.c').read_text();generated=(ref/'delivery/sw_libc_shims.c').read_text()
for start,end in [('#define SYNC_MAX','/* ---- wide printf'),('    if (str_pref(name, "scePthreadMutex")','    /* --- P-AUDIT')]:
 before=base[base.index(start):base.index(end,base.index(start))];after=new[new.index(start):new.index(end,new.index(start))]
 assert generated.count(before)==1
 generated=generated.replace(before,after)
(O/'sw_libc_shims.c').write_text(generated)
compile=shlex.split(next(l for l in (ref/'build.log').read_text().splitlines() if l.startswith('aarch64-linux-gnu-gcc') and 'sw_libc_shims.c' in l))
compile=[str(O/'sw_libc_shims.c') if x.endswith('/sw_libc_shims.c') else str(O/'sw_libc_shims.o') if x.endswith('/sw_libc_shims.o') else x for x in compile]
with (O/'compile.log').open('w') as f:subprocess.run(compile,cwd=ref/'project/runtime/host',stdout=f,stderr=subprocess.STDOUT,check=True)
old=str(ref/'delivery/sw_libc_shims.o');assert cmd.count(old)==1
objects=[x for x in cmd if x.endswith('.o')];pins={x:sha(x) for x in objects};assert len(pins)==517
link=[str(O/'sw_libc_shims.o') if x==old else str(O/'lift-host-t984') if x.endswith('/lift-host-t976') else '-Wl,-Map='+str(O/'link.map') if x.startswith('-Wl,-Map=') else x for x in cmd]
with (O/'link.log').open('w') as f:subprocess.run(link,stdout=f,stderr=subprocess.STDOUT,check=True)
assert all(sha(x)==h for x,h in pins.items())
manifest=dict(task='T984',parent=str(parent),parent_sha256=sha(parent),control_binary_sha256=p['binary_sha256'],candidate_binary_sha256=sha(O/'lift-host-t984'),compile=compile,link=link,objects_pinned=pins,objects_replaced=1,objects_unchanged=516,source_sha256=sha(R/'runtime/bare/libc_shims.c'),generated_source_sha256=sha(O/'sw_libc_shims.c'),observer_object_sha256=sha(next(x for x in objects if x.endswith('/capture.o'))))
(O/'build.json').write_text(json.dumps(manifest,indent=2)+'\n');print(manifest['candidate_binary_sha256'])
