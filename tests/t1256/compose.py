from pathlib import Path
import argparse,json,subprocess,shutil,os,hashlib
ap=argparse.ArgumentParser();ap.add_argument('--integration',type=Path,required=True);ap.add_argument('--name',required=True);ap.add_argument('--package',type=Path,required=True);a=ap.parse_args()
P=Path('/home/icasula/e2-t1214-profiler');B=P/'runtime/switch/build-104-profiler-off-ME1';O=a.package;recipe=json.loads((O/'e2-recipe.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(P/'dist/104-profiler-off-ME1.nro')==recipe['reference']['nro_sha256']
D=a.integration/'runtime/switch'/('build-'+a.name);assert not D.exists(),D;D.mkdir()
for f in B.iterdir():
 if f.is_file() and f.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(f,D/f.name)
assert {f.name:sha(f) for f in D.glob('*.o')}==recipe['all_original_objects']
for n,h in recipe['replace'].items():assert sha(O/'candidate'/n)==h;shutil.copy2(O/'candidate'/n,D/n)
assert sha(O/'candidate/libregistered_cpu.a')==recipe['extra_archive']['sha256']
link=json.loads((P/'out/t1214/off/link-command.json').read_text());cmd=[s.replace('104-profiler-off-ME1',a.name) for s in link['command']]
cmd=[('T1214_PROFILER_LIB='+recipe['preserve']['profiler_library']+' '+str(O/'candidate/libregistered_cpu.a')) if s.startswith('T1214_PROFILER_LIB=') else s for s in cmd]
# E2 must use the integration Makefile with the effective104 profiler/corpus contract.
assert 'T1214_PROFILER_LIB' in (a.integration/'runtime/switch/Makefile.runtime-lift').read_text()
with (O/'e2-run-link.log').open('w') as log:subprocess.run(cmd,cwd=a.integration/'runtime/switch',env=os.environ|link['env'],stdout=log,stderr=log,check=True)
actual={f.name:sha(f) for f in D.glob('*.o')};expect=recipe['all_original_objects']|recipe['replace'];assert actual==expect
(O/'e2-objects.json').write_text(json.dumps(actual,indent=2))
print('Clean link complete. E2 still must check NRO, ISA, effective map/payload and review before physical test.')
