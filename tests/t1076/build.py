
import hashlib,json,subprocess,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'out/t1076';O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
m=json.loads(Path('/home/icasula/e1-t969-thor-elf/out/t969/manifest.json').read_text())
c=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t976/build.json').read_text())
for x in m['objects']:assert sha(x['path'])==x['sha256'],x['path']
assert sha('/home/icasula/e1-t976-thor-calibration/out/t976/capture.o')==sha('/home/icasula/e1-t976-thor-calibration-git/out/t976/capture.o') if Path('/home/icasula/e1-t976-thor-calibration-git/out/t976/capture.o').exists() else True
src=Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/build/dispatch_gen_patched.c')
raw=src.read_text()
p=subprocess.run(['python3',str(R/'scripts/patch_dispatch_counter.py')],input=raw,text=True,capture_output=True,check=True)
new=p.stdout
assert raw[:raw.index('unsigned long recomp_lookup_calls')]==new[:new.index('unsigned long recomp_lookup_calls')]
assert raw[raw.index('    size_t lo ='):]==new[new.index('    size_t lo ='):]
(O/'dispatch_gen.c').write_text(new)
old=next(x['path'] for x in m['objects'] if x['path'].endswith('/dispatch_gen.o'))
# Original GNU C17 13.3.0 options from DWARF; generated TU has no includes beyond stdint/stddef.
cmd=['aarch64-linux-gnu-gcc','-pthread','-O2','-g','-w','-fshort-wchar','-DME1_HOST_BENCH','-c',str(O/'dispatch_gen.c'),'-o',str(O/'dispatch_gen.o')]
subprocess.run(cmd,check=True)
link=[str(O/'dispatch_gen.o') if x==old else str(O/'lift-host-t1076') if x.endswith('/lift-host-t976') else '-Wl,-Map='+str(O/'link.map') if x.startswith('-Wl,-Map=') else x for x in c['link']]
with (O/'link.log').open('w') as f:subprocess.run(link,stdout=f,stderr=subprocess.STDOUT,check=True)
for x in m['objects']:assert sha(x['path'])==x['sha256']
manifest=dict(binary_sha256=sha(O/'lift-host-t1076'),control_sha256=c['binary_sha256'],objects_replaced=1,objects_unchanged=516,compile=cmd,link=link,old_object_sha256=sha(old),new_object_sha256=sha(O/'dispatch_gen.o'),source_sha256=sha(src),generated_sha256=sha(O/'dispatch_gen.c'),sampling='global cumulative count includes sampled calls only; frozen while off',policy='FAST_HLE=1 unchanged; capture and all other runtime/corpus objects unchanged')
(O/'build.json').write_text(json.dumps(manifest,indent=2))
print('BUILD_PASS',manifest['binary_sha256'],flush=True)
