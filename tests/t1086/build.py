import hashlib,json,subprocess,shutil,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'out/t1086';O.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'tools'));from dispatch_hash import transform,index,ROW
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
m=json.loads(Path('/home/icasula/e1-t969-thor-elf/out/t969/manifest.json').read_text())
c=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t976/build.json').read_text())
for x in m['objects']:assert sha(x['path'])==x['sha256'],x['path']
src=Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/build/dispatch_gen_patched.c')
raw=src.read_text();new=transform(raw);(O/'dispatch_gen.c').write_text(new)
# Preserve the exact diagnostics before changing only the lookup body.
a=raw.index('unsigned long recomp_lookup_calls');b=raw.index('    size_t lo =')
assert raw[a:b]==new[new.index('unsigned long recomp_lookup_calls'):new.index('    size_t slot =')]
old=next(x['path'] for x in m['objects'] if x['path'].endswith('/dispatch_gen.o'))
cmd=['aarch64-linux-gnu-gcc','-pthread','-O2','-g','-w','-fshort-wchar','-DME1_HOST_BENCH','-c',str(O/'dispatch_gen.c'),'-o',str(O/'dispatch_gen.o')]
subprocess.run(cmd,check=True)
link=[str(O/'dispatch_gen.o') if x==old else str(O/'lift-host-t1086') if x.endswith('/lift-host-t976') else '-Wl,-Map='+str(O/'link.map') if x.startswith('-Wl,-Map=') else x for x in c['link']]
with (O/'link.log').open('w') as f:subprocess.run(link,stdout=f,stderr=subprocess.STDOUT,check=True)
for x in m['objects']:assert sha(x['path'])==x['sha256']
keys=[int(x[1],16) for x in ROW.finditer(raw)];slots,probes=index(keys)
sizes={}
for name,path in [('control',old),('candidate',O/'dispatch_gen.o')]:sizes[name]=subprocess.check_output(['aarch64-linux-gnu-size','-A',str(path)],text=True)
manifest=dict(binary_sha256=sha(O/'lift-host-t1086'),control_sha256=c['binary_sha256'],objects_replaced=1,objects_unchanged=516,compile=cmd,link=link,old_object_sha256=sha(old),new_object_sha256=sha(O/'dispatch_gen.o'),source_sha256=sha(src),generated_sha256=sha(O/'dispatch_gen.c'),selector='compile-time hash lookup only; no runtime branch, storage, getenv or selector overhead; independent of sampling/instrumentation; immutable before guest',policy='FAST_HLE=1, six-core, counters and observer unchanged; reference exact8588962f; no1a or other optimization',entries=len(keys),hash_slots=len(slots),additional_immutable_bytes=len(slots)*4,load_factor=len(keys)/len(slots),max_success_probes=max(probes),mean_success_probes=sum(probes)/len(probes),colliding_entries=sum(p>1 for p in probes),section_sizes=sizes)
(O/'build.json').write_text(json.dumps(manifest,indent=2));print('BUILD_PASS',manifest['binary_sha256'],len(keys),len(slots),max(probes),flush=True)
