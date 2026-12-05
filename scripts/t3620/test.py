import pathlib,subprocess,sys,json
r=pathlib.Path(sys.argv[1]);o=pathlib.Path(sys.argv[2]);o.mkdir(parents=True,exist_ok=True)
w=pathlib.Path('/tmp/me1-build/t3620/tests');w.mkdir(parents=True,exist_ok=True)
vo=(r/'runtime/switch/source/lift_videoout.c').read_text()
a=vo.index('static void async_complete(');b=vo.index('/* Synchronous flip',a)
helper=vo[a:b]
bank=(r/'scripts/t3620/bank.c').read_text()
stubs=r"""
typedef pthread_mutex_t LiftMutex;
static LiftMutex g_vo_lock=PTHREAD_MUTEX_INITIALIZER;
#define lift_mutex_lock pthread_mutex_lock
#define lift_mutex_unlock pthread_mutex_unlock
static int async_failed;
static struct {uint64_t submit_tsc,flip_count,flip_process_time,flip_tsc;int64_t flip_arg;int current_buffer,prev_index,flip_pending_num,gc_queue_num;} vo={.prev_index=0};
static uint64_t vo_now_ns(void){return 123000;}
static uint64_t vo_tsc(void){return 123;}
static void label_set(int index,int value){(void)index;labels=value;}
static void lift_equeue_trigger_flip(int h,uint64_t arg){assert(h==1 && arg==77);assert(!labels && vo.flip_count==1 && vo.flip_arg==77);events++;}
"""
bank=bank.replace('static void done(',stubs+helper+'\nstatic void done(')
bank=bank.replace('labels=0;events++;finished=1;','async_complete(p,rc);finished=1;')
(w/'bank.c').write_text(bank)
cmd=['clang-19' ,'-std=gnu11','-O1','-g','-pthread','-fsanitize=address,undefined','-DLIFT_EXPERIMENT_ASYNC_PRESENT=1','-I'+str(r/'runtime/switch/source'),str(r/'runtime/switch/source/lift_async_present.c'),str(w/'bank.c'),'-o',str(w/'bank')]
rows=[]
for i,c in enumerate([cmd,['timeout','10',str(w/'bank')]]):
 p=subprocess.run(c,capture_output=True,text=True);(o/f'bank-{i}.log').write_text(p.stdout+p.stderr);print(p.stdout,p.stderr[-3000:]);assert p.returncode==0;rows.append(dict(command=c,rc=p.returncode))
(o/'tests.json').write_text(json.dumps(dict(status='PASS_HOST_COORDINATOR_ONLY',commands=rows,guest_memory='RISK_DETECTED: indirect mutation observed, not protected',limits='Fake render/PM4/locks: real coordinator and cancellation. GPU and guest correctness require Switch.'),indent=2))

# OFF is a separate binary: no worker, callbacks or render invocation permitted.
(w/'off.c').write_text('#include "lift_async_present.h"\n#include <assert.h>\n#include <errno.h>\n#include <stdlib.h>\nint lift_vc_is_cp_thread(void){abort();}\nvoid lift_render_flip_at(int32_t i,int64_t a,uint64_t p){abort();}\nint main(void){assert(!lift_async_present_enabled());assert(lift_async_present_submit(0,0)==-ENOTSUP);lift_async_present_close();}\n')
off=['clang-19','-std=gnu11','-pthread','-I'+str(r/'runtime/switch/source'),str(r/'runtime/switch/source/lift_async_present.c'),str(w/'off.c'),'-o',str(w/'off')]
for c in [off,[str(w/'off')]]:subprocess.run(c,check=True,timeout=20)
print('PASS OFF default: no worker or callback')

# CPU-only AArch64 directed fixture: no graphics or hosrun claim.
cross=['aarch64-linux-gnu-gcc','-std=gnu11','-O1','-g','-pthread','-DLIFT_EXPERIMENT_ASYNC_PRESENT=1','-I'+str(r/'runtime/switch/source'),str(r/'runtime/switch/source/lift_async_present.c'),str(w/'bank.c'),'-o',str(w/'bank-aarch64')]
for i,c in enumerate([cross,['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(w/'bank-aarch64')]]):
 p=subprocess.run(c,capture_output=True,text=True,timeout=30);(o/f'qemu-{i}.log').write_text(p.stdout+p.stderr);print('AArch64',i,p.returncode,p.stdout,p.stderr[-1000:]);assert p.returncode==0

proof=json.loads((o/'tests.json').read_text());proof.update(off_default='PASS_NO_WORKER',qemu='PASS_LINUX_AARCH64_CPU_ONLY',guest_completion='Actual async_complete extracted from task source; no early event and exactly one completion');(o/'tests.json').write_text(json.dumps(proof,indent=2))
