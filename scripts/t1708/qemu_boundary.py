from pathlib import Path
import subprocess,json
o=Path('/mnt/v/masseffect/me1-sw2/out/136-profile-owner-prepared');t=Path('/tmp/me1-build/t1708/qemu');t.mkdir(parents=True,exist_ok=True)
# Compile the actual production handoff block against creation/start failure stubs.
src=Path('/mnt/v/masseffect/me1-sw2/out/profile-owner-fix/runtime_lift.c').read_text();block=src[src.index('        static Thread t;'):src.index('        if (LIFT_STOP == 4)')]
fixture=r"""
#include <assert.h>
#include <stddef.h>
typedef int Thread;typedef int Result;
#define RUNTIME_STACK 4096
#define R_SUCCEEDED(x) ((x)==0)
#define mark(x) ((void)0)
#define markf(...) ((void)0)
static int active,create_result,start_result,started;
static void runtime_thread(void*p){}
static void lift_guest_context_activate(void*p){assert(!p&&active);active=0;}
static int threadCreate(Thread*t,void(*fn)(void*),void*a,void*b,int n,int p,int c){assert(!active);return create_result;}
static int threadStart(Thread*t){assert(!active);started++;return start_result;}
static void boundary(void){BLOCK}
int main(void){for(int i=0;i<3;i++){active=1;started=0;create_result=i==0?-1:0;start_result=i==1?-1:0;boundary();assert(!active);assert(started==(i!=0));}}
""".replace('BLOCK',block)
f=t/'boundary.c';f.write_text(fixture);subprocess.run(['aarch64-linux-gnu-gcc','-static',str(f),'-o',str(t/'boundary')],check=True);subprocess.run(['qemu-aarch64-static',str(t/'boundary')],check=True)
(o/'qemu-boundary.json').write_text(json.dumps({'status':'PASS','actual_source_block':True,'execution':'AArch64 QEMU, actual production handoff block with Thread stubs; no Horizon/GPU','paths':['create failure','start failure','success'],'initializer_unbound_all_paths':True},indent=2))

print("PASS AArch64 QEMU production handoff: create failure, start failure, success")
