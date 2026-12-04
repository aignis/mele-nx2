"""Paired component ablations and low-cost CP totals, not a game benchmark."""
from pathlib import Path
import subprocess,sys,json,statistics,hashlib,tarfile,io,shutil
r=Path(sys.argv[1]);o=Path(sys.argv[2]);o.mkdir(parents=True,exist_ok=True)
b=Path('/tmp/me1-build/t3031');b.mkdir(parents=True,exist_ok=True)
git=['git','-C','/mnt/v/masseffect/me1-sw2']
commit=subprocess.check_output(git+['rev-parse',sys.argv[3]],text=True).strip()
r=b/'inputs';r.mkdir(parents=True,exist_ok=True)
paths=['scripts/t2736','scripts/t3018','scripts/t3031','runtime/switch/source/t2736','renderer/base133/layers/01']
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(git+['archive',commit,*paths]))) as t:t.extractall(r,filter='data')
cmd=['clang++-19','-std=c++23','-O2','-pthread','-DR0V3_TEST','-I'+str(r/'renderer/base133/layers/01'),str(r/'scripts/t3031/fixture.cpp'),str(r/'runtime/switch/source/t2736/capture.cpp'),str(r/'runtime/switch/source/t2736/profile.cpp'),str(r/'runtime/switch/source/t2736/cpu_sample.cpp'),'-o',str(b/'fixture')]
inputs=['scripts/t3031/fixture.cpp','runtime/switch/source/t2736/capture.cpp','runtime/switch/source/t2736/profile.cpp','runtime/switch/source/t2736/v2_primitives.h','runtime/switch/source/t2736/cpu_sample.cpp','renderer/base133/layers/01/t3039_sample.h','renderer/base133/layers/01/t3018_profile.h','renderer/base133/layers/01/t2736_hooks.h']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
before={p:sha(r/p) for p in inputs}
for path,h in before.items():assert hashlib.sha256(subprocess.check_output(git+['show',commit+':'+path],stderr=subprocess.DEVNULL)).hexdigest()==h,path
p=subprocess.run(cmd,capture_output=True,text=True);(o/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
assert before=={p:sha(r/p) for p in inputs}
shutil.copyfile(b/'fixture',o/'fixture.elf')
subprocess.run(['python3',str(r/'scripts/t3018/test.py'),str(r),str(o/'regression')],check=True)
def run(mode,name):
 path=o/name;p=subprocess.run([str(b/'fixture'),str(path),mode],capture_output=True,text=True,timeout=60)
 (o/(name+'.log')).write_text(p.stderr+p.stdout);assert p.returncode==0,p.stderr
 row=json.loads(p.stdout);row.update(mode=mode)
 if mode!='off':
  data=json.loads(Path(str(path)+'.profile.json').read_text());row['profile']=data
  for field,total in [('packets',3000),('draws',3000),('state_changes',1500),('pipelines_created',3)]:
   assert sum(f[field] for f in data['frames'])==total,(mode,field)
   assert sum(t[field] for t in data['ticket_counts'])==total,(mode,field,'ticket')
  if mode.startswith('low'):
   assert not Path(str(path)+'.partial').exists()
   assert {t['ticket'] for t in data['ticket_counts']}=={1,2,3}
   assert {x['ticket'] for x in data['rows']}=={1,2,3}
   assert all(x['opcode']==257 for x in data['rows'])
   assert data['metadata']['opcode_time_coverage']==0
   assert data['metadata']['omitted_detail_events']==3006
   assert data['lost_detail_chunks']==0
 return row
report={'task':'T3031','compiled_commit':commit,'compiled_source_hashes':before,'native_binary_sha256':sha(o/'fixture.elf'),'compile_command':cmd,'variants':{},'limits':['Component ablations are non-additive: contention, buffering and shutdown interact.','Clock mode replaces aggregation with equivalent clock calls; aggregate mode uses zero timestamps and cannot measure execution.','Low mode preserves counts and resumed wall totals per bound ticket/frame, but has zero opcode time and detail coverage.','Resumed wall time includes blocking inside task.resume; it is not thread CPU or presentation wait.','Benchmark thread_cpu_ns is Linux CLOCK_THREAD_CPUTIME_ID on the producer thread, excludes writer CPU and includes profiler work on that thread.','No physical console performance, presentation-wait duration or GPU timing is inferred.']}
checksums=[]
for mode in ['clock','aggregate','profile','detail','on','low']:
 pairs=[]
 for i in range(8):
  order=['off',mode] if i%2==0 else [mode,'off'];rows={m:run(m,f'{mode}-{i}-{m}') for m in order}
  off,on=rows['off'],rows[mode];checksums.extend([off['checksum'],on['checksum']])
  pairs.append({'off':off,'on':on,'wall_pct':100*(on['ns']/off['ns']-1),'work_pct':100*(on['work_ns']/off['work_ns']-1),'thread_cpu_pct':100*(on['thread_cpu_ns']/off['thread_cpu_ns']-1)})
 report['variants'][mode]={'pairs':pairs,'wall_pct':{'median':statistics.median(p['wall_pct'] for p in pairs),'min':min(p['wall_pct'] for p in pairs),'max':max(p['wall_pct'] for p in pairs)},'thread_cpu_pct_median':statistics.median(p['thread_cpu_pct'] for p in pairs),'work_pct_median':statistics.median(p['work_pct'] for p in pairs)}
report['saturation']=run('low-saturation','low-saturation');report['suspended']=run('low-timing','low-timing')
s=report['suspended'];active=sum(x['ns'] for x in s['profile']['rows']);assert s['work_ns']-active>=60_000_000
assert active>=12_000_000 and s['work_ns']-s['thread_cpu_ns']>=60_000_000
assert len(set(checksums))==1
(o/'result.json').write_text(json.dumps(report,indent=2)+'\n')
for mode,v in report['variants'].items():print(mode,'wall',v['wall_pct'],'thread CPU',v['thread_cpu_pct_median'],flush=True)
print('PASS component pairs, exact ticket counts, low coverage declarations, full/low saturation and suspended wall/CPU distinction')
