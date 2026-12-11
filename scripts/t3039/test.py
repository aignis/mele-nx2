"""Frozen-source tests: known CPU loads, blocking, reader failure, saturation and paired cost."""
from pathlib import Path
import subprocess,sys,json,statistics,hashlib,tarfile,io,importlib.util,shutil
g=['git','-C','/mnt/v/masseffect/me1-sw2'];commit=subprocess.check_output(g+['rev-parse',sys.argv[1]],text=True).strip()
o=Path(sys.argv[2]);o.mkdir(parents=True,exist_ok=True);b=Path('/tmp/me1-build/t3039-native');r=b/'inputs';r.mkdir(parents=True,exist_ok=True)
paths=['scripts/t2736','scripts/t3018','scripts/t3039','runtime/switch/source/t2736','renderer/base133/layers/01']
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(g+['archive',commit,*paths]))) as t:t.extractall(r,filter='data')
src=['scripts/t3039/fixture.cpp','runtime/switch/source/t2736/capture.cpp','runtime/switch/source/t2736/profile.cpp','runtime/switch/source/t2736/cpu_sample.cpp']
headers=['renderer/base133/layers/01/t3018_profile.h','renderer/base133/layers/01/t2736_hooks.h','renderer/base133/layers/01/t3039_sample.h','runtime/switch/source/t2736/v2_primitives.h']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
inputs={p:sha(r/p) for p in src+headers}
for p,h in inputs.items():assert hashlib.sha256(subprocess.check_output(g+['show',commit+':'+p])).hexdigest()==h
cmd=['clang++-19','-std=c++23','-O2','-pthread','-DR0V3_TEST','-I'+str(r/'renderer/base133/layers/01'),*[str(r/p) for p in src],'-o',str(b/'fixture')]
p=subprocess.run(cmd,capture_output=True,text=True);(o/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
assert inputs=={p:sha(r/p) for p in src+headers};shutil.copyfile(b/'fixture',o/'fixture.elf')
subprocess.run(['python3',str(r/'scripts/t3018/test.py'),str(r),str(o/'regression')],check=True)
spec=importlib.util.spec_from_file_location('analysis',r/'scripts/t3039/analyze.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
def run(mode,name,log=6,seed=3039):
 path=o/name;p=subprocess.run([str(b/'fixture'),str(path),mode,str(log),str(seed)],capture_output=True,text=True,timeout=60)
 (o/(name+'.log')).write_text(p.stderr+p.stdout);assert p.returncode==0,p.stderr
 row=json.loads(p.stdout);row.update(mode=mode,seed=seed,log_period=log)
 if mode!='off':
  data=json.loads(Path(str(path)+'.cpu.json').read_text());analysis=module.analyze(data);row.update(cpu=data,analysis=analysis)
  Path(str(path)+'.analysis.json').write_text(json.dumps(analysis,indent=2)+'\n')
 row['totals']=json.loads(Path(str(path)+'.profile.json').read_text())
 return row
report={'task':'T3039','compiled_commit':commit,'command':cmd,'inputs':inputs,'binary_sha256':sha(o/'fixture.elf')}
full=run('known','known-complete',0);report['complete']=full
assert sum(x['valid'] for x in full['cpu']['opcodes'])==6000
for i,opcode in enumerate([39,105]):
 x=next(x for x in full['analysis']['opcodes'] if x['opcode']==opcode)
 assert 0.8*full['truth_cpu_ns'][i]<x['observed_cpu_ns']<1.4*full['truth_cpu_ns'][i]
assert full['cpu']['read_failures']==0 and full['cpu']['outstanding_samples']==0
blocking=run('blocking','blocking',0);report['blocking']=blocking
block=next(x for x in blocking['analysis']['opcodes'] if x['opcode']==105)
assert block['observed_cpu_ns']<10_000_000 and blocking['work_wall_ns']-blocking['thread_cpu_ns']>=60_000_000
overflow=run('overflow','overflow',0);report['overflow']=overflow
assert sum(x['valid'] for x in overflow['cpu']['opcodes'])==18000
assert overflow['cpu']['dropped_observation_records']==18000-4096
assert sum(x['packets'] for x in overflow['totals']['frames'])==18000
for mode in ['failure','regression','crossframe']:
 row=run(mode,mode,0);report[mode]=row
 assert all(x['estimate_total_cpu_ns'] is None for x in row['analysis']['opcodes'])
 if mode=='failure':assert row['cpu']['read_failures']>0
 if mode=='regression':assert sum(x['failed'] for x in row['cpu']['opcodes'])==6000
 if mode=='crossframe':assert sum(x['cross_frame'] for x in row['cpu']['opcodes'])==1
pairs=[];checks=[];covered=0;truth=[0,0];estimates=[0,0]
for i in range(8):
 order=['off','known'] if i%2==0 else ['known','off'];rows={m:run(m,f'pair-{i}-{m}',6,3039+i*1009) for m in order};off,on=rows['off'],rows['known'];checks.extend([off['checksum'],on['checksum']])
 for k,opcode in enumerate([39,105]):
  x=next(x for x in on['analysis']['opcodes'] if x['opcode']==opcode);assert x['estimate_total_cpu_ns'] is not None
  truth[k]+=on['truth_cpu_ns'][k];estimates[k]+=x['estimate_total_cpu_ns'];lo,hi=x['normal_95_interval_ns'];covered+=lo<=on['truth_cpu_ns'][k]<=hi
 assert sum(x['packets'] for x in on['cpu']['opcodes'])==6000
 assert {x['ticket'] for x in on['cpu']['observations']}=={1,2,3}
 pairs.append({'off':off,'on':on,'cpu_overhead_pct':100*(on['thread_cpu_ns']/off['thread_cpu_ns']-1),'work_wall_overhead_pct':100*(on['work_wall_ns']/off['work_wall_ns']-1)})
assert len(set(checks))==1
for t,e in zip(truth,estimates):assert 0.7*t<e<1.3*t
cpu_cost=[p['cpu_overhead_pct'] for p in pairs]
report.update(pairs=pairs,estimate_vs_body_truth=[e/t for t,e in zip(truth,estimates)],normal_interval_body_truth_coverage=f'{covered}/16 (diagnostic, not an acceptance proof)',cpu_overhead_pct={'median':statistics.median(cpu_cost),'min':min(cpu_cost),'max':max(cpu_cost)})
(o/'result.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS CPU load/blocking/failure/regression/cross-frame/overflow and eight pairs',report['cpu_overhead_pct'],flush=True)
