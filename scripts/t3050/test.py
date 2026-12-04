"""Frozen-source cross-thread border tests using T3038's unmodified analyzer."""
from pathlib import Path
import subprocess,sys,json,tarfile,io,hashlib,importlib.util,shutil
repo=Path('/mnt/v/masseffect/me1-sw2');g=['git','-C',str(repo)];c=subprocess.check_output(g+['rev-parse',sys.argv[1]],text=True).strip()
o=Path(sys.argv[2]);o.mkdir(parents=True,exist_ok=True);b=Path('/tmp/me1-build/t3050-native');r=b/'inputs';r.mkdir(parents=True,exist_ok=True)
paths=['scripts/t3050','runtime/switch/source/t2736/cpu_sample.cpp','runtime/switch/source/t2736/profile.cpp','renderer/base133/layers/01/t3018_profile.h','renderer/base133/layers/01/t3039_sample.h']
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(g+['archive',c,*paths]))) as t:t.extractall(r,filter='data')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
input_paths=subprocess.check_output(g+['ls-tree','-r','--name-only',c,*paths],text=True).splitlines()
inputs={p:sha(r/p) for p in input_paths}
for p,h in inputs.items():assert hashlib.sha256(subprocess.check_output(g+['show',c+':'+p])).hexdigest()==h
cmd=['clang++-19','-std=c++23','-O2','-pthread','-DR0V3_TEST','-I'+str(r/'renderer/base133/layers/01'),*[str(r/p) for p in ['scripts/t3050/fixture.cpp','runtime/switch/source/t2736/cpu_sample.cpp','runtime/switch/source/t2736/profile.cpp']],'-o',str(b/'fixture')]
p=subprocess.run(cmd,capture_output=True,text=True);(o/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
shutil.copyfile(b/'fixture',o/'fixture.elf')
spec=importlib.util.spec_from_file_location('analysis',r/'scripts/t3050/analyze.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
report={'task':'T3050','compiled_commit':c,'inputs':inputs,'command':cmd,'binary_sha256':sha(o/'fixture.elf'),'cases':{}}
for mode,name in [(0,'reconciled'),(1,'failed'),(3,'handle-change')]:
 path=o/name;p=subprocess.run([str(b/'fixture'),str(path),str(mode)],capture_output=True,text=True,timeout=30);(o/(name+'.log')).write_text(p.stderr+p.stdout);assert p.returncode==0,p.stderr
 truth=json.loads(p.stdout);profile=json.loads(Path(str(path)+'.profile.json').read_text());cpu=json.loads(Path(str(path)+'.cpu.json').read_text());snap=json.loads(Path(str(path)+'.cpu-snapshots.json').read_text())
 assert truth['cp_handle']!=truth['presenter_handle']
 assert [s['frame'] for s in snap]==[1,2,3]
 assert all(s['wall_after_ns']>=s['wall_before_ns'] for s in snap)
 result=m.analyze(profile,cpu,[(1,3)],snap);w=result['windows'][0];assert w['packets']==64 and w['draws']==64
 if not mode:
  assert all(s['handle']==truth['cp_handle'] and s['rc']==0 for s in snap)
  assert not result['sampling_estimates_suppressed']
  measured=w['measured_cp_cpu_ns'];observed=w['observed_packet_cpu_ns'];residual=w['measured_cpu_minus_estimate_ns']
  assert measured>observed>0 and residual==measured-observed
  assert abs(measured-truth['truth_cpu_ns'])<max(500000,truth['truth_cpu_ns']*.15)
  assert w['opcode_elapsed_ns']>measured+10_000_000
 else:
  assert w['measured_cp_cpu_ns'] is None and w['measured_cpu_minus_estimate_ns'] is None
  assert all(b['failed']==0 for b in cpu['opcodes']) # Fault is confined to the border reader.
  assert ('read_failure' if mode==1 else 'handle_change') in result['excluded_cpu_readings']
 (o/(name+'.analysis.json')).write_text(json.dumps(result,indent=2)+'\n')
 report['cases'][name]={'truth':truth,'snapshots':snap,'window':w,'excluded':result['excluded_cpu_readings'],'file_sha256':{ext:sha(str(path)+ext) for ext in ['.cpu.json','.cpu-snapshots.json','.profile.json']}}
assert inputs=={p:sha(r/p) for p in inputs}
report['limits']=['Native Linux cross-thread clock, not Horizon SVC validation.','Sequential frame CPU read has explicit wall bracket; counters are not an atomic kernel snapshot.','Residual includes all CP activity and instrumentation outside packet samples; no subroute attribution.','No NRO, physical capture or HUD replacement.']
(o/'result.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS reconciled, failed and changed-handle CP windows; presenter != CP',flush=True)
