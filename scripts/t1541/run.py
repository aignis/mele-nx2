from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];S=R/'runtime/switch/source';T=R/'scripts/t1541';O=Path('/mnt/v/masseffect/me1-sw2/out/130-producer-real-stop');B=Path('/home/icasula/e2-t1541-test');B.mkdir(exist_ok=True)
# Extract exact lifecycle glue, not a rewritten model; full TUs compile separately on Switch.
chunks=[];hashes={}
for f,name in [('lift_audio_sw2.c','audio'),('lift_terminal_record.c','heartbeat'),('lift_nro_io.c','sampler')]:
 text=(S/f).read_text();a=text.index('void lift_'+name+'_real_stop');b=text.index('\n#endif',a);chunk=text[a:b];chunks.append(chunk);hashes[f]=hashlib.sha256(chunk.encode()).hexdigest()
(B/'actual_aux.h').write_text('\n'.join(chunks));(O/'actual-function-hashes.json').write_text(json.dumps(hashes,indent=2))
def run(cmd,name):
 p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,timeout=30);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.returncode,p.stderr[-2000:]);return p.stdout
flags=['-O2','-pthread','-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_TEST_ONLY=1','-I'+str(S),'-I'+str(B)]
sources=[S/'lift_real_stop.c',S/'lift_safe_dispatch.c',S/'lift_safe_producers.c',T/'test_real.c'];results={}
for cc,tag,extra,prefix in [('gcc','host',[],[]),('gcc','asan',['-fsanitize=address,undefined'],[]),('aarch64-linux-gnu-gcc','qemu',['-static'],['qemu-aarch64-static'])]:
 binary=B/('test-'+tag);run([cc,*flags,*extra,*sources,'-o',binary],tag+'-build')
 for mode in ['clean','blocked','error','generation','concurrent','timeout','aux']:results[tag+'-'+mode]=run([*prefix,binary,mode],tag+'-'+mode).strip()
# Actual watchdog TU, real pthread launch, stop, OS exit and handle close.
watch=B/'watch.c';watch.write_text('#include "lift_real_stop.h"\n#include <assert.h>\n#include <unistd.h>\nint me1_current_slot(void){return -1;}void lift_wg_start(void);int main(){lift_wg_start();lift_real_stop_all();for(int i=0;i<1000&&!lift_real_all_exited();i++){lift_real_poll_all();usleep(1000);}assert(lift_real_all_exited());assert(lift_real_close(LRS_WATCHDOG,1)==1);return 0;}\n')
run(['gcc',*flags,'-DLIFT_WAIT_GRAPH',S/'lift_sync.c',S/'lift_real_stop.c',watch,'-o',B/'watch'],'watchdog-build');run([B/'watch'],'actual-watchdog');results['actual-watchdog']='PASS'
# Actual native launch implementation with real pthread/lock/condition primitives,
# a test guest body (no translated game) and all 48 source slots.
text=(S/'lift_threads.c').read_text();a=text.index('static int me1_thread_launch_admitted(int idx)\n');a=text.index('{',a);depth=1;b=a+1
while depth:
 if text[b]=='{':depth+=1
 if text[b]=='}':depth-=1
 b+=1
body='static int me1_thread_launch_admitted(int idx)'+text[a:b]
native=B/'native.c';native.write_text(r"""#define _GNU_SOURCE
#include "lift_real_stop.h"
#include <pthread.h>
#include <assert.h>
#include <stdint.h>
#include <unistd.h>
#include <stdio.h>
#define THREAD_MAX 48
#define NATIVE_STACK_SIZE (4*1024*1024)
#define TH_RUNNABLE 1
#define TH_DONE 3
#define TH_FREE 0
#define __atomic_store_n __atomic_store_n
static int native_enabled=1;
typedef struct {pthread_t os_thread;int state,native_created,native_launching,native_joining,native_ready;uint64_t generation;} LiftGuestThread;
static LiftGuestThread g_threads[48];static pthread_mutex_t thread_lock=PTHREAD_MUTEX_INITIALIZER;static pthread_cond_t thread_changed=PTHREAD_COND_INITIALIZER;static int thread_cond_ready=1;
#define lift_sync_assert_unlocked() ((void)0)
#define lift_mutex_lock pthread_mutex_lock
#define lift_mutex_unlock pthread_mutex_unlock
#define lift_cond_broadcast pthread_cond_broadcast
static void native_real_stop(void *p){(void)p;}
static int native_real_wait(void *p,uint64_t ns){return lift_real_os_wait(&((LiftGuestThread *)p)->os_thread,ns);}
static int native_real_close(void *p){return lift_real_os_close(&((LiftGuestThread *)p)->os_thread);}
static void *native_pthread_entry(void *p){LiftGuestThread *t=p;pthread_mutex_lock(&thread_lock);while(!t->native_ready&&!lift_real_stopping())pthread_cond_wait(&thread_changed,&thread_lock);pthread_mutex_unlock(&thread_lock);while(!lift_real_stopping())usleep(1000);return 0;}
"""+body+r"""
static void *launch_all(void *p){(void)p;for(int i=0;i<48;i++){pthread_mutex_lock(&thread_lock);g_threads[i].state=TH_RUNNABLE;g_threads[i].generation=1;pthread_mutex_unlock(&thread_lock);int rc=me1_thread_launch_admitted(i);if(rc)break;}return 0;}
int main(int argc,char **argv){(void)argv;pthread_t launcher;assert(!pthread_create(&launcher,0,launch_all,0));if(argc>1)pthread_join(launcher,0);else usleep(1000);lift_real_stop_all();pthread_cond_broadcast(&thread_changed);if(argc==1)pthread_join(launcher,0);if(argc>1)for(int i=0;i<48;i++)assert(g_threads[i].native_created);for(int n=0;n<1000&&!lift_real_all_exited();n++){lift_real_poll_all();usleep(1000);}assert(lift_real_all_exited());for(int i=0;i<48;i++)if(g_threads[i].native_created){assert(lift_real_close(i+1,1)==1);assert(!lift_real_reserve(i+1,1));}puts("PASS actual native launch vs stop / 48 slots");}
""")
run(['gcc',*flags,native,S/'lift_real_stop.c','-o',B/'native'],'native-build');results['actual-native-launch']=run([B/'native'],'actual-native-launch').strip();results['actual-native-48']=run([B/'native','all'],'actual-native-48').strip()
eq=(R/'runtime/switch/test/test_equeue.c').read_text();eq=eq[:eq.index('int main(void)')]+r"""
#include <assert.h>
#include <pthread.h>
#include "lift_real_stop.h"
int me1_wait_concurrent(void){return 1;}
static uint64_t wait_eq,wait_result;
static void *waiting(void *p){(void)p;wait_result=call("sceKernelWaitEqueue",wait_eq,0x2000,1,0x3000,0);return 0;}
int main(){alarm(5);guest=calloc(1,64u<<20);sstr(0x1100,"cancel");assert(!call("sceKernelCreateEqueue",0x1000,0x1100,0,0,0));wait_eq=g64(0x1000);pthread_t t;assert(!pthread_create(&t,0,waiting,0));usleep(20000);lift_real_stop_all();assert(!pthread_join(t,0));assert(wait_result==0x80020055);assert(g32(0x3000)==0);puts("PASS actual equeue infinite wait cancellation");return 0;}
"""
(B/'equeue.c').write_text(eq)
run(['gcc',*flags,'-DLIFT_VIDEOOUT_TEST',B/'equeue.c',S/'lift_equeue.c',S/'lift_videoout.c',S/'lift_sync.c',S/'lift_real_stop.c','-o',B/'equeue'],'equeue-build');results['actual-equeue']=run([B/'equeue'],'actual-equeue').strip()
(O/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results))
