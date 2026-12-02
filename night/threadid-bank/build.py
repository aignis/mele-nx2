from pathlib import Path
import hashlib,json,subprocess,shutil
H=Path(__file__).resolve().parent;R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/threadid-bank';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t1836');B.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
recipe=json.loads((O.parent/'fast-hle-threadid-recipe.json').read_text())
for p,h in recipe['providers']['sources_sha256'].items():assert sha(p)==h
for x in recipe['providers']['I02_inputs']+[recipe['providers']['thread_slot_object']]:assert sha(x['path'])==x['sha256']
S=Path(recipe['providers']['thread_slot_object']['source']);assert sha(S)==recipe['providers']['thread_slot_object']['source_sha256'];s=S.read_text()
def fn(sig):
 a=s.index(sig);z=s.index('{',a);depth=1;i=z+1
 while depth:
  if s[i]=='{':depth+=1
  if s[i]=='}':depth-=1
  i+=1
 return s[a:i]
pre='''#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <pthread.h>
#include <assert.h>
#include "guest_context.h"
#define THREAD_MAX 48
#define HOST_STACK_SIZE (256u*1024u)
typedef pthread_mutex_t LiftMutex;
#define lift_mutex_lock pthread_mutex_lock
#define lift_mutex_unlock pthread_mutex_unlock
#define lift_sync_assert_unlocked() ((void)0)
static LiftMutex thread_lock=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t thread_changed=PTHREAD_COND_INITIALIZER;static int thread_cond_ready;
#define lift_cond_broadcast pthread_cond_broadcast
static unsigned native_enabled,native_progress_count,native_backoff_rounds,lift_yield_quota;
_Thread_local unsigned lift_preemptive_mode,lift_quota_left,lift_native_spin_left;
static _Thread_local int g_current_idx=-1;
static _Thread_local unsigned g_hle_depth[49];
static void lift_2c0_bind(const char*n,int i){}
'''
# Preserve actual structures and lifecycle bodies, adapt platform lock type only.
a=s.index('enum { TH_FREE');z=s.index('\nvoid me1_yield',a);pre+=s[a:z]+'\nstatic LiftGuestThread g_threads[48];static LiftGuestContext g_main_cpu;\n'
functions=[fn(x) for x in ['int me1_threads_bind_current(int idx)','uint64_t me1_terminal_generation(void)','void me1_threads_complete_current(uint64_t result)','void me1_threads_activate_main(void)','int me1_current_slot(void)']]
pre+='\n'.join(functions)
pre+='''
void lift_hle_enter(void){g_hle_depth[g_current_idx+1]++;}
void lift_hle_leave(void){assert(g_hle_depth[g_current_idx+1]);g_hle_depth[g_current_idx+1]--;}
unsigned fixture_depth(void){return g_hle_depth[g_current_idx+1];}
void fixture_prepare(int i){pthread_mutex_lock(&thread_lock);memset(&g_threads[i].cpu,0,sizeof g_threads[i].cpu);g_threads[i].state=TH_RUNNABLE;g_threads[i].native_bound=0;g_threads[i].generation++;pthread_mutex_unlock(&thread_lock);}
'''
(H/'lifecycle.c').write_text(pre)
# Independently frozen production bridge adapters; no production selector edits.
old=H.parent/'t1816'
for n in ['probe.S','paired-dependencies.S','savedata-decline.c','callback.S']:shutil.copy2(old/n,H/n)
f=(old/'paired-fixture.c').read_text();f=f[:f.index('static uint64_t oracle')];f=f.replace('int me1_current_slot(void){return -1;}','int me1_current_slot(void);').replace('static _Thread_local unsigned hle_depth;\nvoid lift_hle_enter(void){hle_depth++;} void lift_hle_leave(void){if(!hle_depth)abort();hle_depth--;}','void lift_hle_enter(void); void lift_hle_leave(void); unsigned fixture_depth(void);')
f=f.replace('hle_depth==1','fixture_depth()==1').replace('"memcmp"','"scePthreadGetthreadid"').replace('==UINT64_MAX','==(uint64_t)(0x100+me1_current_slot())')
f=f.replace('extern uint64_t lift_fast_memcmp','extern uint64_t lift_fast_threadid')
# Actual body name is checked below, not invented.
fast=Path('/home/icasula/e2-t72-all-in-one/runtime/switch/source/lift_fast_libc.c').read_text();assert 'lift_fast_threadid(' in fast
f+='\n#include "lifecycle.c"\n'+(H/'tests.c').read_text();(H/'fixture.c').write_text(f)
# Dispatcher copied byte-exact from effective provider, tier2 ON only in fixture setup.
shutil.copy2(Path('/home/icasula/e1-t1472-runtime-diagnostic/runtime/switch/source/lift_dispatch.c'),H/'dispatcher.c')
T=Path('/home/icasula/e1-t1446-terminal-runtime');D=Path('/home/icasula/e1-t1472-runtime-diagnostic');SH=Path('/home/icasula/e2-t1476-compose125/runtime/switch/source/sw_libc_shims125.c')
inc=['-I'+str(old/'include'),'-I'+str(T/'runtime/bare'),'-I'+str(SH.parent),'-I'+str(D/'runtime/switch/source'),'-I/home/icasula/e2-t72-all-in-one/out/codex-imports/final']
base=['aarch64-linux-gnu-gcc','-O2','-fshort-wchar','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-DLIFT_NOLOG']+inc
cmd=base+['-c',str(SH),'-o',str(B/'shim.o')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'shim-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
sources=[H/'fixture.c',H/'probe.S',H/'callback.S',T/'runtime/bare/guest_call.S',H/'dispatcher.c',H/'paired-dependencies.S',H/'savedata-decline.c',T/'runtime/switch/source/sw_trampoline.S',D/'runtime/switch/source/lift_terminal_record.c',Path('/home/icasula/e2-t72-all-in-one/runtime/switch/source/lift_fast_libc.c'),T/'runtime/bare/guest_context.c',T/'runtime/bare/guest_context.S',B/'shim.o']
cmd=base+['-static','-no-pie']+list(map(str,sources))+['-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock','-Wl,--wrap=pthread_mutex_unlock','-pthread','-lm','-o',str(B/'bank')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2500:]
p=subprocess.run(['qemu-aarch64-static',str(B/'bank'),str(O/'terminal.log')],capture_output=True,text=True,timeout=60);(O/'run.log').write_text(p.stdout+p.stderr);print(p.returncode,p.stdout,p.stderr[-1500:]);assert p.returncode==0
(O/'first-cut.json').write_text(json.dumps(dict(status='PARTIAL_BANK',command=cmd,stdout=p.stdout,inputs={str(p):sha(p) for p in sources},recipe_sha256=sha(O.parent/'fast-hle-threadid-recipe.json'),limits=['Bounded exact lifecycle extraction; pthread platform adapters; HLE depth adapter; not complete scheduler','Cooperative switching and full production callback activation not yet certified','No candidate/selector/runtime change, NRO or physical claim']),indent=2))
