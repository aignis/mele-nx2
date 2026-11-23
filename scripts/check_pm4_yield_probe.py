"""WSL/Linux: synthetic PM4 callback with real ARM cooperative scheduler.
No NRO, renderer or guest corpus. Requires AArch64 GCC and qemu-aarch64-static.
"""
import argparse, hashlib, json, subprocess, re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,required=True); p.add_argument('--baseline',type=Path,required=True); a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
src=root/'runtime/switch/source'; bare=root/'runtime/bare'; test=root/'runtime/switch/test/test_pm4_yield_probe.c'
commands=[]
def run(cmd,name,fail=False):
 r=subprocess.run(list(map(str,cmd)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
 (out/(name+'.txt')).write_bytes(r.stdout)
 commands.append({'command':list(map(str,cmd)),'exit':r.returncode,'log':name+'.txt'})
 if fail: assert r.returncode!=0 and b'Assertion' in r.stdout,(name,r.stdout[-2000:])
 else: assert r.returncode==0,(name,r.stdout[-2000:])
 return r.stdout
common=['aarch64-linux-gnu-gcc','-O2','-static','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Werror', '-I'+str(src),'-I'+str(bare)]
def build(folder,name):
 binary=out/(name+'.elf')
 run([*common,'-DLIFT_YIELD_PROBE','-DLIFT_YIELD_PROBE_TEST','-DLIFT_HLE_OBSERVER','-DLIFT_PM4_TEST',test,folder/'lift_threads.c',folder/'lift_pm4_queue.c',bare/'threads.S',bare/'guest_context.c',bare/'guest_context.S','-Wl,--gc-sections','-o',binary],name+'-build')
 return binary
def audit(data):
 # Independent trace replay: nested frames restore all parent payload fields;
 # SWITCH is intent, matched to an ARRIVE on the real destination after +1 switch.
 stacks={}; values={}; pending=None; arrivals=0; tokens=set()
 fields=['token','parent','depth','kind','phase','target']
 for line in data.decode().splitlines():
  if not line.startswith('EVENT '): continue
  e={k:int(v) for k,v in re.findall(r'(\w+)=(-?\d+)',line)}
  slot=e['slot']; st=stacks.setdefault(slot,[]); ev=e['event']
  if pending is not None:
   assert ev==9 and slot==pending[0] and e['switches']==pending[1]+1,('missing effective arrival',e,pending)
  if ev==1:
   prior=values.get(slot,dict.fromkeys(fields,0))
   assert e['parent']==prior['token'] and e['depth']==prior['depth']+1
   assert e['token'] not in tokens; tokens.add(e['token']); st.append((e['token'],prior.copy()))
  elif ev==7:
   token,prior=st.pop(); assert token==e['event_token']
   assert all(e[f]==prior[f] for f in fields),('parent not restored',e,prior)
  elif ev==8: st.clear()
  elif ev==9: assert pending is not None; arrivals+=1;pending=None
  if ev==4: pending=(e['target'],e['switches'])
  values[slot]={f:e[f] for f in fields}
 assert pending is None and arrivals>=2
 # Finished workers remain in the scheduler's terminal yield, not a live callback.
 assert values[-1]['depth']==0
 return arrivals
binary=build(src,'probe'); summaries=[]; arrival_counts=[]
for mode in range(3):
 data=run(['qemu-aarch64-static','-cpu','max',binary,str(mode)],'mode'+str(mode))
 assert b'PM4_YIELD_PASS' in data
 summaries.append(data.decode().splitlines()[-1]); arrival_counts.append(audit(data))
# Disabled source must compile to the same assembly as the branch parent.
for name in ['lift_threads','lift_pm4_queue']:
 original=a.baseline.resolve()/(name+'.c')
 texts=[]
 for tag,path in [('base',original),('current',src/(name+'.c'))]:
  asm=out/(name+'-'+tag+'.s')
  run([*common,'-S',path,'-o',asm],name+'-'+tag)
  texts.append('\n'.join(l for l in asm.read_text().splitlines() if not l.strip().startswith('.file')))
 assert texts[0]==texts[1],name+' disabled assembly changed'
mutations={
 'lost-parent':('lift_yield_probe_impl.h','yp_owner[i]=f->previous;','yp_owner[i]=(LiftYieldValue){0};'),
 'missing-selection':('lift_threads.c','YP_MARK(YP_DECISION, next);','/* missing selection */'),
 'missing-arrival':('lift_threads.c','YP_ARRIVAL();','/* missing arrival */'),
 'missing-callback':('lift_pm4_queue.c','YP_ENTER_FRAME(callback, YP_CALLBACK);','YP_ENTER_FRAME(callback, YP_PM4);'),
}
negative_verdicts={}
for name,(filename,old,new) in mutations.items():
 folder=out/name;folder.mkdir()
 for f in ['lift_threads.c','lift_pm4_queue.c','lift_yield_probe_impl.h','lift_yield_probe.h']:
  s=(src/f).read_text()
  if f==filename: assert old in s;s=s.replace(old,new)
  (folder/f).write_text(s)
 broken=build(folder,name)
 if name=='missing-arrival':
  data=run(['qemu-aarch64-static','-cpu','max',broken,'2'],name+'-negative')
  try: audit(data)
  except AssertionError: negative_verdicts[name]='rejected by independent event replay'
  else: raise AssertionError('missing arrival accepted')
 else:
  run(['qemu-aarch64-static','-cpu','max',broken,'2'],name+'-negative',fail=True)
  negative_verdicts[name]='rejected by fixture assertion'
regression=out/'pm4-regression.elf'
run([*common,'-DLIFT_PM4_TEST',root/'runtime/switch/test/test_pm4_queue.c',src/'lift_pm4_queue.c','-o',regression],'pm4-regression-build')
run(['qemu-aarch64-static','-cpu','max',regression],'pm4-regression-run')
inputs=[src/n for n in ['lift_threads.c','lift_pm4_queue.c','lift_yield_probe.h','lift_yield_probe_impl.h','lift_hle_observer.h','lift_hle_observer_impl.h']]+[test,Path(__file__).resolve(),bare/'threads.S',bare/'guest_context.c',bare/'guest_context.S']
manifest={'status':'PASS','synthetic':True,'disabled_assembly_equal':True,'baseline_revision':(a.baseline/'revision.txt').read_text().strip(), 'baseline_hashes':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in a.baseline.iterdir() if f.is_file()},'summaries':summaries,'effective_arrivals':arrival_counts,'negative_verdicts':negative_verdicts,'trace_replay_parent_restored':True,'commands':commands,'inputs':{str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in inputs}}
manifest['outputs']={str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.rglob('*')) if f.is_file()}
(out/'results.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('PM4_YIELD_DIRECTED_PASS');print('\n'.join(summaries))
