from pathlib import Path
import subprocess,json,re
root=Path('/mnt/v/masseffect/me1-sw2/out/128c-crash-ab');tmp=Path('/tmp/me1-build/t1684-qemu');tmp.mkdir(parents=True,exist_ok=True)
def fn(s,name):
 m=re.search(r'(?:int|void|const char \*)\s*'+name+r'\([^)]*\)\s*\{',s);assert m,name
 start=m.start();pos=m.end();depth=1
 while depth:
  if s[pos]=='{':depth+=1
  if s[pos]=='}':depth-=1
  pos+=1
 return s[start:pos]
a=(root/'A/runtime/switch/source/lift_session.c').read_text();b=(root/'B/runtime/switch/profiler/switch_capture.c').read_text();base=(root/'B/baseline/runtime/switch/profiler/switch_capture.c').read_text()
assert fn(b,'pf_switch_failure')==fn(base,'pf_switch_failure')
assert fn(b,'pf_switch_principal')==fn(base,'pf_switch_principal')
assert fn(b,'pf_switch_mark')==fn(base,'pf_switch_mark')
assert 'trace_bind' not in b and 'first_fatal' not in b
header=(root/'A/renderer/switch_videocore/diagnostics/t351_host_import.h').read_text();assert 'success?lift_session_record_write:lift_session_fatal_write' in header
code='''#include <stdatomic.h>
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
enum {PC_NORMAL,PC_FATAL,PC_STOP,PC_IO,PC_LIMIT,PC_START};
static atomic_uint reason,visible_reason,mark_state,rejected;
#define PF_BUILD_ENABLE 1
static int fatal_fd=1,emergency_fd=2,fail_primary,calls;
static int raw_record(int fd,const char *p,size_t n){(void)p;(void)n;calls++;return !(fd==1 && fail_primary);}
int lift_session_record_write(const char *,unsigned long);
'''+fn(base,'pf_switch_failure')+'\n'+fn(a,'lift_session_fatal_write')+'\n'+fn(a,'lift_session_record_write')+'\n'+fn(b,'pf_switch_reason')+'\n'+fn(b,'pf_switch_mark_result')+'''
int main(void){
 assert(lift_session_record_write("info",4));assert(!reason);fail_primary=1;calls=0;assert(lift_session_record_write("info",4));assert(calls==2 && !reason);
 assert(lift_session_fatal_write("fatal",5));assert(reason==PC_FATAL);assert(!strcmp(pf_switch_reason(),"FATAL"));
 const char *reasons[]={"NONE","FATAL","STOP","IO","LIMIT","START"};
 for(unsigned i=0;i<6;i++){atomic_store(&reason,i);assert(!strcmp(pf_switch_reason(),reasons[i]));}
 const char *marks[]={"WAIT","PENDING","PENDING","ACCEPT","REJECT"};
 for(unsigned i=0;i<5;i++){atomic_store(&mark_state,i);assert(!strcmp(pf_switch_mark_result(),marks[i]));}
 return 0;
}
'''
(tmp/'test.c').write_text(code);cmd=['aarch64-linux-gnu-gcc','-static','-std=c11','-Wall','-Wextra','-Werror',str(tmp/'test.c'),'-o',str(tmp/'test')];subprocess.run(cmd,check=True);subprocess.run(['qemu-aarch64-static',str(tmp/'test')],check=True)
(Path('/mnt/v/masseffect/me1-sw2/out/128d-crash-ab-prepared')/'qemu-checks.json').write_text(json.dumps({'result':'PASS_DIRECTED_AARCH64_QEMU_ONLY','command':cmd,'assertions':['informational record does not abort','fallback preserved','authentic fatal aborts','reason labels','marker labels','B preserves principal, mark and fatal functions exactly'],'scope':'directed functions from A/B sources; not Horizon NRO execution'},indent=2));print('PASS directed AArch64 QEMU checks; not Horizon NRO execution')
