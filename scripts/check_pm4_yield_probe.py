"""WSL/Linux ARM directed discriminator. No NRO or renderer."""
import argparse, hashlib, json, re, subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
src=root/'runtime/switch/source';bare=root/'runtime/bare';test=root/'runtime/switch/test/test_pm4_yield_probe.c'
commands=[]
def run(cmd,name,expected='pass'):
 r=subprocess.run(list(map(str,cmd)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
 (out/(name+'.txt')).write_bytes(r.stdout)
 commands.append({'command':list(map(str,cmd)),'exit':r.returncode,'log':name+'.txt','expected':expected})
 if expected=='assert':assert r.returncode and b'Assertion' in r.stdout,(name,r.stdout[-2500:])
 elif expected=='link':assert r.returncode and b'undefined reference' in r.stdout,(name,r.stdout[-2500:])
 elif expected=='compile':assert r.returncode and b'LIFT_YIELD_PROBE_requires' in r.stdout,(name,r.stdout[-2500:])
 else:assert not r.returncode,(name,r.stdout[-3000:])
 return r.stdout
(out/'import_map.h').write_text('''#pragma once
#include <stdint.h>
#include <stddef.h>
typedef struct { const char *nid,*resolved_name; } Me1Import;
const Me1Import *me1_import_by_entry(uint64_t);
int me1_apply_function_imports(uint8_t *,size_t);
''')
common=['aarch64-linux-gnu-gcc','-O2','-static','-pthread','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-unused-variable','-I'+str(src),'-I'+str(bare),'-I'+str(out)]
def extract_function(text,name):
 m=re.search(r'^(?:static )?(?:void|int) '+re.escape(name)+r'\([^;]*?\) \{',text,re.M);assert m,name
 start=m.start();pos=m.end();depth=1
 while depth:
  if text[pos]=='{':depth+=1
  if text[pos]=='}':depth-=1
  pos+=1
 return text[start:pos]+'\n'
def trace_source(path):
 text=path.read_text()
 pre='''#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "lift_yield_probe.h"
#ifdef LIFT_YIELD_PROBE
const volatile unsigned lift_yp_io_v2=2;
#endif
#define LIFT_NOLOG 1
#define LIFT_TRACE_RING 0
#define LIFT_NOLOG_HLE 1u
#define TRACE_RECORD_SIZE 256
extern unsigned lift_hle_calls;
extern const char *lift_last_shim;
extern int me1_current_slot(void);
extern void lift_log_flush(void);
static uint64_t g_nolog_blocks;
static unsigned g_nolog_hle,g_nolog_n;
static int lift_diag_enabled(void){return 1;}
static uint64_t armGetSystemTick(void){return 0;}
static int trace_is_noisy(const char *n){(void)n;abort();}
static void trace_count_name(const char *n){(void)n;abort();}
static void trace_record(const char *n,size_t l){(void)n;(void)l;abort();}
static void nolog_hle_check(void);
'''
 return pre+'\n'.join(extract_function(text,n) for n in ['lift_trace','lift_trace_hle','nolog_crumb','nolog_hle_check'])
def build(folder,name):
 tracefile=folder/'probe_trace.c';tracefile.write_text(trace_source(folder/'lift_nro_io.c'))
 testfile=folder/'probe_test.c'
 testfile.write_text(test.read_text().replace('#include "lift_yield_probe.h"','#include "'+str(folder/'lift_yield_probe.h')+'"').replace('#include "../source/lift_dispatch.c"','#include "'+str(folder/'lift_dispatch.c')+'"'))
 binary=out/(name+'.elf')
 run([*common,'-DLIFT_YIELD_PROBE','-DLIFT_YIELD_PROBE_TEST','-DLIFT_HLE_OBSERVER','-DLIFT_PM4_TEST',testfile,tracefile,folder/'lift_threads.c',folder/'lift_pm4_queue.c',bare/'threads.S',bare/'guest_context.c',bare/'guest_context.S','-Wl,--gc-sections','-o',binary],name+'-build')
 return binary
files=['lift_threads.c','lift_pm4_queue.c','lift_dispatch.c','lift_nro_io.c','lift_yield_probe.h','lift_yield_probe_impl.h','lift_hle_observer.h','lift_hle_observer_impl.h']
def copy_source(folder,mutation=None):
 folder.mkdir()
 for name in files:
  s=(src/name).read_text()
  if mutation and name==mutation[0]:
   assert mutation[1] in s,mutation;s=s.replace(mutation[1],mutation[2])
  (folder/name).write_text(s)
def audit(data,mode):
 stacks={};values={};pending=None;tokens=set();arrivals=0;last_serial=0
 active=['token','parent','depth','kind','phase','target','hle_token','hle_epoch','hle_site','hle_identity','shim_phase','yield_token','yield_epoch','io_origin']
 totals={};slot_counts={};rejected=0
 for line in data.decode().splitlines():
  if not line.startswith('EVENT '):continue
  e={k:int(v) for k,v in re.findall(r'(\w+)=(-?\d+)',line)}
  slot=e['slot'];slot=slot if slot<2**63 else slot-2**64
  ev=e['event'];st=stacks.setdefault(slot,[])
  assert e['serial']>last_serial;last_serial=e['serial']
  for key,value in e.items():
   if key.startswith('global_'):assert value>=totals.get(key,0);totals[key]=value
   if key.startswith('slot_'):assert value>=slot_counts.get((slot,key),0);slot_counts[(slot,key)]=value
  if ev==1:
   prior=values.get(slot,dict.fromkeys(active,0));assert e['parent']==prior['token'] and e['depth']==prior['depth']+1
   assert e['token']==e['event_token'] and e['token'] not in tokens;tokens.add(e['token']);st.append((e['token'],prior.copy()))
  elif ev==7:
   token,prior=st.pop();assert token==e['event_token'];assert all(e[f]==prior[f] for f in active),('lost parent',e,prior)
  elif ev==8:st.clear()
  elif ev==9:
   assert pending and slot==pending[0] and e['effective_switches']==pending[1]+1 and e['depth']>0 and e['lifetime']>0,('bad arrival',e,pending)
   arrivals+=1;pending=None
  elif ev==13:
   rejected+=1
   if pending:
    assert mode==7 and slot==pending[0];pending=None
  if ev==4:
   assert pending is None
   target=e['target'];target=target if target<2**63 else target-2**64
   pending=(target,e['effective_switches'])
  values[slot]={f:e[f] for f in active}
 assert pending is None and arrivals>=1 and rejected>=1
 assert values[-1]['depth']==0
 assert totals['global_switches']==(4 if mode==2 else 2)
 assert totals['global_arrivals']==arrivals
 assert totals['global_rejected']==(2 if mode==7 else 1)
 return {'arrivals':arrivals,'rejected':rejected,'totals':totals}
folder=out/'actual';copy_source(folder);binary=build(folder,'actual');summaries=[];audits=[]
for mode in range(11):
 data=run(['qemu-aarch64-static','-cpu','max',binary,str(mode)],'mode'+str(mode))
 assert b'CORRELATED_YIELD_PASS' in data;summaries.append(data.decode().splitlines()[-1]);audits.append(audit(data,mode))
for name in ['lift_threads','lift_pm4_queue','lift_dispatch','trace']:
 texts=[]
 for tag,base in [('base',a.baseline.resolve()),('current',src)]:
  if name=='trace':
   path=out/('trace-'+tag+'.c');path.write_text(trace_source(base/'lift_nro_io.c'))
  else:path=base/(name+'.c')
  asm=out/(name+'-'+tag+'.s');run([*common,'-S',path,'-o',asm],name+'-'+tag)
  texts.append('\n'.join(l for l in asm.read_text().splitlines() if not l.strip().startswith('.file')))
 assert texts[0]==texts[1],name+' disabled assembly changed'
# Also preserve the original HLE-enabled / YP-disabled layout and code.
for name in ['lift_threads','lift_dispatch']:
 texts=[]
 for tag,base in [('base',a.baseline.resolve()),('current',src)]:
  asm=out/(name+'-hle-on-'+tag+'.s')
  run([*common,'-DLIFT_HLE_OBSERVER','-S',base/(name+'.c'),'-o',asm],name+'-hle-on-'+tag)
  texts.append('\n'.join(l for l in asm.read_text().splitlines() if not l.strip().startswith('.file')))
 assert texts[0]==texts[1],name+' HLE-only assembly changed'
mutations={
 'lost-parent':(('lift_yield_probe_impl.h','yp_owner[i]=f->previous;','yp_owner[i]=(LiftYieldValue){0};'),2),
 'bad-event-token':(('lift_yield_probe_impl.h','v.event_token=token;','v.event_token=token+1;'),0),
 'stale-arrival':(('lift_yield_probe_impl.h','if(f->slot!=slot || !v->lifetime || !v->depth || v->lifetime!=f->entered.lifetime || v->token!=f->entered.token || v->depth!=f->entered.depth)', 'if(0)'),7),
 'missing-body':(('lift_dispatch.c','YP_MARK(YP_BODY,-2);','YP_MARK(YP_PREFIX,-2);'),3),
 'missing-epilogue':(('lift_dispatch.c','YP_MARK(YP_EPILOGUE,-2);','YP_MARK(YP_BODY,-2);'),5),
 'missing-io':(('lift_nro_io.c','YP_ENTER_FRAME(io_probe,YP_IO);','YP_ENTER_FRAME(io_probe,YP_CRUMB);'),6),
 'bad-hle-binding':(('lift_yield_probe_impl.h','*epoch=i<0?0:yp_owner[i].hle_epoch;','*epoch=0;'),0),
 'missing-direct-switch':(('lift_threads.c','YP_MARK(YP_SWITCH,idx);','YP_MARK(YP_DECISION,idx);'),8),
 'missing-arrival':(('lift_threads.c','YP_ARRIVAL(probe);','/* lost arrival */'),0),
 'busy-accepted':(('lift_yield_probe_impl.h','if(seq&1) return 2;','if(seq&1) return 1;'),0),
 'moving-read-accepted':(('lift_yield_probe_impl.h','if(__atomic_load_n(&p->generation,__ATOMIC_SEQ_CST)!=seq) return 2;','/* accept moving snapshot */'),0),
 'transition-accepted':(('lift_yield_probe_impl.h','if(a.value.event==YP_RESET || a.value.event==YP_SWITCH || a.value.event==YP_REJECT) return 2;','/* accept transition */'),0),
 'mixed-epoch-accepted':(('lift_yield_probe_impl.h','h.value.probe_token!=a.value.hle_token || h.value.probe_epoch!=a.value.hle_epoch','0'),0),
}
negative_verdicts={}
for name,(mutation,mode) in mutations.items():
 folder=out/name;copy_source(folder,mutation);broken=build(folder,name)
 if name=='missing-arrival':
  data=run(['qemu-aarch64-static','-cpu','max',broken,str(mode)],name+'-negative')
  try:audit(data,mode)
  except AssertionError:negative_verdicts[name]='rejected by event replay'
  else:raise AssertionError('accepted missing arrival')
 else:
  run(['qemu-aarch64-static','-cpu','max',broken,str(mode)],name+'-negative','assert');negative_verdicts[name]='rejected by fixture assertion'
objects=[]
def obj(source,name,enabled):
 target=out/(name+'.o')
 defines=['-DLIFT_HLE_OBSERVER','-DLIFT_PM4_TEST']+(['-DLIFT_YIELD_PROBE','-DLIFT_YIELD_PROBE_TEST'] if enabled else [])
 run([*common,*defines,'-c',source,'-o',target],name+'-compile');return target
actual=out/'actual'
for path,name in [(actual/'probe_test.c','test'),(actual/'probe_trace.c','trace'),(actual/'lift_threads.c','threads'),(actual/'lift_pm4_queue.c','pm4'),(bare/'threads.S','ctx'),(bare/'guest_context.c','guestc'),(bare/'guest_context.S','guests')]:objects.append(obj(path,name,True))
for unit in ['pm4','threads','trace']:
 idx=['test','trace','threads','pm4','ctx','guestc','guests'].index(unit)
 off=obj({'pm4':actual/'lift_pm4_queue.c','threads':actual/'lift_threads.c','trace':actual/'probe_trace.c'}[unit],unit+'-off',False)
 mixed=objects.copy();mixed[idx]=off
 run([*common,*mixed,'-Wl,--gc-sections','-o',out/('mixed-'+unit+'.elf')],'mixed-'+unit,'link')
bad_dispatch=out/'dispatch-off.c';bad_dispatch.write_text((actual/'probe_test.c').read_text().replace('#include "'+str(actual/'lift_dispatch.c')+'"','#undef LIFT_YIELD_PROBE\n#include "'+str(actual/'lift_dispatch.c')+'"\n#define LIFT_YIELD_PROBE 1'))
off=obj(bad_dispatch,'dispatch-off',True);mixed=objects.copy();mixed[0]=off
run([*common,*mixed,'-Wl,--gc-sections','-o',out/'mixed-dispatch.elf'],'mixed-dispatch','link')
run([*common,'-DLIFT_YIELD_PROBE','-DLIFT_PM4_TEST','-c',src/'lift_pm4_queue.c','-o',out/'no-hle.o'],'missing-hle-macro','compile')
regression=out/'pm4-regression.elf';run([*common,'-DLIFT_PM4_TEST',root/'runtime/switch/test/test_pm4_queue.c',src/'lift_pm4_queue.c','-o',regression],'pm4-regression-build');run(['qemu-aarch64-static','-cpu','max',regression],'pm4-regression-run')
inputs=[src/n for n in files]+[test,Path(__file__).resolve(),bare/'threads.S',bare/'guest_context.c',bare/'guest_context.S']
manifest={'status':'PASS','synthetic':True,'disabled_assembly_equal':['threads','pm4','dispatch','extracted NOLOG trace','HLE-only threads+dispatch'],'baseline_revision':(a.baseline/'revision.txt').read_text().strip(),'summaries':summaries,'event_audits':audits,'negative_verdicts':negative_verdicts,'mixed_activation_link_rejected':['pm4','threads','trace','dispatch'],'commands':commands,'inputs':{str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in inputs}}
manifest['outputs']={str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.rglob('*')) if f.is_file()}
(out/'results.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('CORRELATED_YIELD_DIRECTED_PASS');print('\n'.join(summaries))
