from pathlib import Path
import argparse,json,hashlib
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('dest',type=Path);a=p.parse_args();a.dest.mkdir(parents=True,exist_ok=True)
# Integrate existing context activation/reset and HLE boundaries. Thread identity is
# OS TLS address, stable per native owner; fiber identity is existing context pointer.
for name,relative in [('runtime_lift.c','runtime/switch/source/runtime_lift.c'),('guest_context.c','runtime/bare/guest_context.c'),('lift_threads.c','runtime/switch/source/lift_threads.c'),('lift_nro_io.c','runtime/switch/source/lift_nro_io.c')]:
 f=a.source/relative;s=f.read_text();original=s
 if name=='guest_context.c':
  s=s.replace('#include "guest_context.h"','#include "guest_context.h"\n#include "profiler.h"')
  s=s.replace('lift_host_active_context_v2=context;', 'pf_activate(context, (uintptr_t)&lift_host_active_context_v2);\n    lift_host_active_context_v2=context;')
  s=s.replace('void lift_guest_context_reset(LiftGuestContext *context) {','void lift_guest_context_reset(LiftGuestContext *context) {\n    pf_reset(context);')
 if name=='runtime_lift.c':
  s='#include "profiler.h"\n#include <stdlib.h>\n#ifndef PF_BUILD_ENABLE\n#define PF_BUILD_ENABLE 0\n#endif\n'+s
  s=s.replace('int main(void) {','int main(void) {\n    if(pf_configure(PF_BUILD_ENABLE))abort();')
  declaration='extern uint64_t call_guest_prologue(void *fn, uint64_t base, uint64_t sp, uint64_t fs, uint64_t rdi, uint64_t rsi);'
  wrapper='\nstatic uint64_t pf_call_guest_prologue(void *fn,uint64_t base,uint64_t sp,uint64_t fs,uint64_t rdi,uint64_t rsi) { pf_event(PF_ROOT,0,0); uint64_t r=call_guest_prologue(fn,base,sp,fs,rdi,rsi); pf_event(PF_END,0,0);return r;}\n'
  assert declaration in s
  s=s.replace(declaration,declaration+wrapper).replace('g_entry_rax = call_guest_prologue(', 'g_entry_rax = pf_call_guest_prologue(')
 if name=='lift_threads.c':
  s='#include "profiler.h"\n'+s
  declaration='extern uint64_t call_guest_thread(uint64_t fn, uint64_t base, uint64_t sp, uint64_t fs, uint64_t arg);'
  wrapper='\nstatic uint64_t pf_call_guest_thread(uint64_t fn,uint64_t base,uint64_t sp,uint64_t fs,uint64_t arg) {pf_event(PF_ROOT,0,0);uint64_t r=call_guest_thread(fn,base,sp,fs,arg);pf_event(PF_END,0,0);return r;}\n'
  assert declaration in s
  s=s.replace(declaration,declaration+wrapper).replace('result=call_guest_thread(', 'result=pf_call_guest_thread(')
  s=s.replace('void lift_hle_enter(void) {','void lift_hle_enter(void) { pf_event(PF_HLE_IN,0,0);')
  s=s.replace('void lift_hle_leave(void) {','void lift_hle_leave(void) {\n pf_event(PF_HLE_OUT,0,0);')
 if name=='lift_nro_io.c':
  s='#include "profiler.h"\n'+s
  needle='while (__atomic_load_n(&g_sampler_run, __ATOMIC_RELAXED)) {'
  assert s.count(needle)==1
  s=s.replace(needle,needle+'\n        pf_sample(armTicksToNs(armGetSystemTick()));')
 assert s!=original,name
 (a.dest/name).write_text(s)
print('runtime overlays: context, HLE, roots, frozen default OFF, existing 1 Hz sampler')

# Existing guest callback entry is the only certified HLE reentry gate.
from transform import hook
callback=a.source/'runtime/bare/guest_call.S'
text=callback.read_text();assert text.count('call_guest_cb:\n')==1
text=text.replace('call_guest_cb:\n','call_guest_cb:\n'+hook(8,0))
(a.dest/'guest_call.S').write_text(text)
