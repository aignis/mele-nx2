"""Directed VideoOut label/CP resource lifetime regression, no Vulkan emulation claim."""
import hashlib,json,pathlib,subprocess,sys
R=pathlib.Path(sys.argv[1]); O=pathlib.Path(sys.argv[2]); O.mkdir(parents=True,exist_ok=True)
W=pathlib.Path('/tmp/me1-build/t2507'); W.mkdir(parents=True,exist_ok=True)
# Reuse the production FIFO/CP fixture generator, without running its old tests.
ns={'__name__':'t2507_fixture'}
exec((R/'scripts/t2486/candidate_bank.py').read_text().split("(W/'bank.cpp').write_text(cpp)")[0],ns)
cpp=ns['cpp'].split('int main(){T2217::Arm();')[0]
cpp=cpp.replace('std::atomic<bool> allowed[4]{};', 'std::atomic<unsigned> resource{123},observed{};std::atomic<bool> allowed[4]{};')
cpp=cpp.replace('co_yield Task::promise_type::empty{};++finished;', 'co_yield Task::promise_type::empty{};observed=resource.load();++finished;')
assert 'observed=resource.load()' in cpp
v=(R/'runtime/switch/source/lift_videoout.c').read_text()
flip=ns['block'](v,'static uint64_t vo_flip(')
cpp+=r'''
#define LIFT_VIDEOCORE 1
constexpr int VO_BUFFERS=16,VO_OK=0,VO_E_INVALID_HANDLE=1,VO_E_INVALID_INDEX=2;
struct {int slot_group[16]{},prev_index=-1,current_buffer{},flip_pending_num{},gc_queue_num{};
 uint64_t slot_addr[16]{},submit_tsc{},flip_count{},flip_process_time{},flip_tsc{},flip_arg{};} vo;
std::mutex g_vo_lock;std::atomic<unsigned> label{1};int lift_vc_active=1;
bool port_ok(uint64_t){return true;}uint64_t vo_tsc(){return 1;}uint64_t vo_now_ns(){return 1;}
void label_set(int,int x){label=x;}void lift_mutex_unlock(std::mutex* m){m->unlock();}
void lift_mutex_lock(std::mutex* m){m->lock();}void lift_sync_assert_unlocked(){}
void (*lift_pm4_resume)()=nullptr;void (*lift_render_set_flip_addr)(uint64_t)=nullptr;
void (*lift_render_flip)(int,int64_t)=nullptr;
void sink_flip(int i,int64_t arg,uint64_t){assert(lift_vc_present(i,arg)==0);}
void (*lift_render_flip_at)(int,int64_t,uint64_t)=sink_flip;
void lift_equeue_trigger_flip(int,uint64_t){}
'''+flip+r'''
int main(){
 reset();assert(submit(1)==0);until([]{return probes.load()>0;});
 auto flip=std::async(std::launch::async,[]{g_vo_lock.lock();auto rc=vo_flip(1,0,9,0);g_vo_lock.unlock();return rc;});
 // CP is deliberately parked before reading a borrowed resource (not PM4 words).
 // A guest observes the real VideoOut completion label and reuses that resource.
 bool early=flip.wait_for(80ms)==std::future_status::ready;
 if(early){assert(flip.get()==0);assert(label==0);resource=999;}
 allowed[1]=true;
 if(!early){assert(flip.wait_for(3s)==std::future_status::ready);assert(flip.get()==0);assert(label==0);}
 context->work->Run([]{context->wait_pending();});context.reset();
 printf("VideoOut label released before CP read=%d; expected resource=123 observed=%u\n",early,observed.load());
 if(observed!=123)return 42;
 puts("PASS actual vo_flip + actual present FIFO boundary retains borrowed resources until CP/present tail");
}
'''
(W/'bank.cpp').write_text(cpp);(O/'bank.cpp').write_text(cpp)
rows=[]
for san,flags in [('plain',[]),('asan-ubsan',['-fsanitize=address,undefined']),('tsan',['-fsanitize=thread'])]:
 for phase,cmd in [('compile',['clang++-19','-std=c++23','-O1','-g','-pthread','-I'+str(R/'renderer/base133/layers/01'),*flags,str(W/'bank.cpp'),'-o',str(W/san)]),('run',[str(W/san)])]:
  p=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
  (O/f'{san}-{phase}.log').write_text(p.stdout+p.stderr)
  print(san,phase,p.returncode,(p.stdout+p.stderr)[-2500:],flush=True)
  rows.append(dict(command=cmd,phase=phase,returncode=p.returncode))
  if phase=='compile' and p.returncode:raise SystemExit(p.returncode)
(O/'result.json').write_text(json.dumps(dict(commands=rows,source_sha256={f:hashlib.sha256((R/f).read_bytes()).hexdigest() for f in ['renderer/base133/layers/01/backend.cpp','runtime/switch/source/lift_videoout.c']},limits=['Controlled PM4 borrowed-resource read; actual VideoOut flip, FIFO, present prerequisites and Liverpool worker/tickets','Vulkan tail replaced by presentation counter; not a Switch crash reproduction or GPU lifetime proof']),indent=2))
