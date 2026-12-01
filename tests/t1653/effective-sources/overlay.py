"""Strict effective84 overlays; sources remain untouched. E2 verifies provenance."""
from pathlib import Path
import argparse,json,hashlib,sys
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R/'tests/t1205'))
from transform import hook
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('build',type=Path);p.add_argument('out',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
cert=json.loads(Path(__file__).with_name('certified84.json').read_text());receipt={}
for name,expected in cert.items():
 f=a.build/name[6:] if name.startswith('build/') else a.source/name
 raw=f.read_bytes();assert hashlib.sha256(raw).hexdigest()==expected,('Uncertified effective84 source',name)
 receipt[name]=dict(path=str(f),sha256=expected)
 (a.out/'originals'/Path(name).name).parent.mkdir(exist_ok=True)
 (a.out/'originals'/Path(name).name).write_bytes(raw)
def replace(s,old,new,count=1):
 assert s.count(old)==count,(old,s.count(old));return s.replace(old,new)
for name in ['guest_context.c','runtime_lift.c','lift_threads.c','guest_call.S','lift_session.c']:
 s=(a.out/'originals'/name).read_text()
 if name=='guest_context.c':
  s='#include "profiler.h"\n'+s
  s=replace(s,'lift_host_active_context_v2=context;','pf_activate(context,(uintptr_t)&lift_host_active_context_v2);\n    lift_host_active_context_v2=context;')
  s=replace(s,'void lift_guest_context_reset(LiftGuestContext *context) {','void lift_guest_context_reset(LiftGuestContext *context) { pf_reset(context);')
 if name=='runtime_lift.c':
  s='#include "capture.h"\n'+s
  s=replace(s,'lift_session_boot_trace("main.session.ready",1,0,lift_session_directory());','lift_session_boot_trace("main.session.ready",1,0,lift_session_directory());\n    pf_switch_init();')
  needle='g_entry_rax = call_guest_prologue('
  s=replace(s,needle,'pf_switch_principal();\n    pf_event(PF_ROOT,0,0);\n    '+needle)
  s=replace(s,'    g_entry_done = 1;\n#endif','    pf_event(PF_END,0,0);\n    g_entry_done = 1;\n#endif')
 if name=='lift_threads.c':
  s='#include "profiler.h"\n'+s
  d='extern uint64_t call_guest_thread(uint64_t fn, uint64_t base, uint64_t sp, uint64_t fs, uint64_t arg);'
  wrapper='\nstatic uint64_t pf_call_guest_thread(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e){pf_event(PF_ROOT,0,0);uint64_t v=call_guest_thread(a,b,c,d,e);pf_event(PF_END,0,0);return v;}\n'
  s=replace(s,d,d+wrapper).replace('result=call_guest_thread(','result=pf_call_guest_thread(')
  s=replace(s,'void lift_hle_enter(void) {','void lift_hle_enter(void) { pf_event(PF_HLE_IN,0,0);')
  s=replace(s,'void lift_hle_leave(void) {','void lift_hle_leave(void) { pf_event(PF_HLE_OUT,0,0);')
 if name=='guest_call.S':s=replace(s,'call_guest_cb:\n','call_guest_cb:\n'+hook(8,0))
 if name=='lift_session.c':
  s='#include "capture.h"\n'+s
  s=replace(s,'void lift_session_end(void) {','void lift_session_end(void) {\n    pf_switch_stop();')
  s=replace(s,'int lift_session_fatal_write(const char *data,unsigned long size){','int lift_session_fatal_write(const char *data,unsigned long size){pf_switch_failure();')
  for declaration in ['int lift_session_failure(const char*phase,const char*operation,int64_t result,uint64_t size,int32_t memory_type,uint32_t bits){','int lift_session_buffer_failure(const char *phase,const LiftBufferAllocationFailure *r){']:
   s=replace(s,declaration,declaration+'pf_switch_failure();')
  s+='\n'+Path(__file__).with_name('writer.inc').read_text()
 (a.out/name).write_text(s)
# Never touches lift_nro_io.c or its 1 Hz statistics; no bank monitor injection.
(a.out/'source-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS exact84 source certification and isolated Switch overlays')
