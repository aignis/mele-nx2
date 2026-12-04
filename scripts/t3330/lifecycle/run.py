import json,subprocess,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[3];O=R/'out/t3330/lifecycle';O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3330/lifecycle');B.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];sel=json.loads((R/'out/t3280/link-selection.json').read_text());pins=[]
for member in ['lift_threads.o','lift_vc_pthread_stack.o','t3187_frame.o']:
 row=next(x for x in sel['objects']if x['member']==member);rec=json.loads(Path(row['receipt']).read_text())
 for x in rec['sources']+rec['headers']:
  if x.get('origin')!='git':continue
  blob=subprocess.check_output(G+['show',x['commit']+':'+x['git_path']]);(B/Path(x['git_path']).name).write_bytes(blob);pins.append(dict(member=member,path=x['git_path'],commit=x['commit'],sha256=hashlib.sha256(blob).hexdigest()))
for p in (W/'scripts/t3330/lifecycle').glob('*'):
 if p.suffix in ['.h','.c','.cpp']: (B/p.name).write_bytes(p.read_bytes())
(O/'pins.json').write_text(json.dumps(pins,indent=2))
cmd=['aarch64-linux-gnu-gcc','-D_GNU_SOURCE','-D__SWITCH__','-DLIFT_NATIVE_2CORE','-O1','-ffunction-sections','-fdata-sections','-I'+str(B),'-c',str(B/'lift_threads.c'),'-o',str(B/'threads.o')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);print(p.stderr[-5000:]);assert p.returncode==0
# Full selected guest thread TU, selected auxiliary wrapper and selected frame writer.
objects=[B/'threads.o']
for src in ['shim.c','lift_vc_pthread_stack.c','bank.c']:
 obj=B/(src+'.o');cmd=['aarch64-linux-gnu-gcc','-D_GNU_SOURCE','-D__SWITCH__','-DLIFT_NATIVE_2CORE','-O1','-ffunction-sections','-fdata-sections','-I'+str(B),'-c',str(B/src),'-o',str(obj)];p=subprocess.run(cmd,capture_output=True,text=True);(O/(src+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:];objects.append(obj)
obj=B/'frame.o';p=subprocess.run(['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-nostdinc++','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu','-I'+str(B),'-O1','-ffunction-sections','-fdata-sections','-c',str(B/'t3187_frame.cpp'),'-o',str(obj)],capture_output=True,text=True);assert p.returncode==0,p.stderr[-2000:];objects.append(obj)
cmd=['aarch64-linux-gnu-gcc','-pthread','-Wl,--gc-sections','-Wl,--wrap=pthread_create','-Wl,--wrap=threadWaitForExit',*[str(o)for o in objects],'/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-lm','-o',str(B/'bank')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);print(p.stderr[-6000:]);assert p.returncode==0
import importlib.util
sp=importlib.util.spec_from_file_location('reader',W/'scripts/t3191/read.py');reader=importlib.util.module_from_spec(sp);sp.loader.exec_module(reader);results=[]
for case in ['return','guest-exit','aux-return','aux-detached','pthread-exit','detached','join-failed','create-failed','start-failed','reuse','alias-CP','query-failed','overflow65']:
 d=O/case;d.mkdir(exist_ok=True);trace=d/'frame-cpu-waits.jsonl'
 if trace.exists():trace.rename(d/('previous-'+str(trace.stat().st_mtime_ns)+'.jsonl'))
 p=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(B/'bank'),case],cwd=d,capture_output=True,text=True,timeout=30);(d/'qemu.log').write_text(p.stdout+p.stderr);print(case,p.returncode,flush=True);assert p.returncode==0,p.stderr[-1500:]
 raw=[json.loads(l)for l in trace.read_text().splitlines()];life=[x for x in raw if x['kind']=='lifetime']
 try:r=reader.read(trace);rejected=None
 except ValueError as e:r=None;rejected=str(e)
 assert [x['cut'] for x in raw if x['kind']=='cut']==[0,1,2,3]
 if case in ['query-failed','overflow65']:assert rejected or not r['complete']
 if case in ['reuse','join-failed']:
  births=[x for x in life if x['exit']==0];assert len(births)==2 and births[0]['handle']==births[1]['handle'] and births[0]['tid']!=births[1]['tid'] and births[0]['generation']!=births[1]['generation']
 if case=='join-failed':assert any(x['exit']==4 and x['rc']==73 for x in life) and len([x for x in life if x['exit']==2])==2
 if case=='detached':assert len([x for x in life if x['exit']==2])==2
 if case=='alias-CP':
  for cut in [x for x in raw if x['kind']=='cut']:
   keys=[(p['tid'],p['generation'])for p in cut['threads']if not p['rc']];assert len(keys)==len(set(keys))
 if r:
  for frame in r['frames']:
   unknown=[t for t in frame.get('thread_cpu',[])if not t['valid']]
   assert all(t['cpu_ns'] is None for t in unknown)
   if unknown:assert frame['total_thread_cpu_ns'] is None
 (d/'reader.json').write_text(json.dumps(dict(report=r,rejected=rejected),indent=2));results.append(dict(case=case,lifetime=[dict(exit=x['exit'],tid=x['tid'],generation=x['generation'],handle=x['handle'],rc=x['rc'])for x in life],reader_rejection=rejected,complete=r['complete']if r else False,trace_sha256=hashlib.sha256(trace.read_bytes()).hexdigest()))
(O/'results.json').write_text(json.dumps(dict(cases=results,scope='Full selected __SWITCH__ lift_threads.c; selected aux wrapper/registry/frame writer. SDK thread services adapted to pthreads; CPU queries observed or OS-retained, affinity simulated; guest entry/context glue is fixture. No injected registry events or samples. No Horizon guarantee.',global_pass=False),indent=2))



(O/'artifacts.json').write_text(json.dumps(dict(binary_sha256=hashlib.sha256((B/'bank').read_bytes()).hexdigest(),compiled_inputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in B.iterdir()if p.suffix in ['.c','.h','.cpp']},sdk_recipe='create reserves pthread behind barrier; start releases; wait never joins; close joins; OS cleanup retains CPU until close; affinity simulated'),indent=2))

