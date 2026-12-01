from pathlib import Path
import subprocess,json,hashlib
w=Path(__file__).resolve().parents[2]; out=Path('/mnt/v/masseffect/me1-sw2/out/profile-lifecycle-fix')
p=w/'runtime/switch/profiler'
tmp=Path('/tmp/me1-build/t1656');tmp.mkdir(parents=True,exist_ok=True)
test=tmp/'test.c';test.write_text('''#include "capture.h"
#include <assert.h>
int main(void){PfCapture c={0};assert(!pc_configure(&c,1,0,45*PF_SECOND));assert(c.meta.state==PC_ARMED);assert(!pf_activate((void*)1,11));assert(!pf_activate(0,0));assert(!pf_activate((void*)1,12));PfBindTrace t[8];assert(pf_bind_trace(t,8)==3);assert(t[1].kind==2);assert(t[2].generation==2);assert(!pc_bind(&c,12,10));assert(!pc_mark(&c,20));assert(pc_mark(&c,21));pc_tick(&c,20);assert(c.meta.state==PC_RUNNING);pc_tick(&c,46*PF_SECOND);assert(c.meta.state==PC_COMPLETE);return 0;}
''')
cmd=['gcc','-std=c11','-Wall','-Wextra','-Werror','-I'+str(p),str(test),str(p/'capture.c'),str(p/'profiler.c'),'-o',str(tmp/'test')]
subprocess.run(cmd,check=True);subprocess.run([str(tmp/'test')],check=True)
s=(w/'runtime/switch/source/lift_session.c').read_text(); info=s.split('int lift_session_record_write(')[1].split('int lift_session_failure')[0];assert 'pf_switch_failure' not in info
assert 'raw_record(emergency_fd' in info
h=(w/'renderer/switch_videocore/diagnostics/t351_host_import.h').read_text();assert 'success?lift_session_record_write:lift_session_fatal_write' in h
result={'host_tests':'PASS','command':cmd,'scope':'host capture states, single capture marker, bind generation and retirement; source checks for diagnostic routing and fallback','switch_objects':'NOT_BUILT_NOT_VALIDATED','inherited_objects':'NO_NEW_PASS_CLAIM'}
(out/'t1656-checks.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
