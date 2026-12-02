"""Exercise production Liverpool publication/worker/ticket/destruction methods."""
import pathlib,subprocess,sys,json
R=pathlib.Path(sys.argv[1]);O=pathlib.Path(sys.argv[2]);W=pathlib.Path('/tmp/me1-build/t2004/worker');W.mkdir(parents=True,exist_ok=True)
s=(R/'renderer/base133/layers/09/liverpool.cpp').read_text();h=(R/'renderer/base133/base/video_core/amdgpu/liverpool.h').read_text()
def block(text,start):
 a=text.index(start);brace=text.index('{',a);depth=1;i=brace+1
 while depth:
  if text[i]=='{':depth+=1
  if text[i]=='}':depth-=1
  i+=1
 return text[a:i]
task=block(h,'    struct Task {')+';'
worker=block(s,'void Liverpool::Process(std::stop_token stoken)')
publish=block(s,'u64 Liverpool::SubmitOwnedGfx(')
done=block(s,'Liverpool::Task Liverpool::ProcessSubmitDone()')
dtor=block(s,'Liverpool::~Liverpool()')
methods=block(h,'    bool IsSubmitComplete(')+'\n'+block(h,'    bool WaitSubmitTicket(')
cpp=r'''
#include <atomic>
#include <array>
#include <cassert>
#include <chrono>
#include <condition_variable>
#include <coroutine>
#include <cstdio>
#include <future>
#include <mutex>
#include <queue>
#include <span>
#include <stop_token>
#include <thread>
#include <utility>
#include <vector>
using u64=uint64_t;using u32=uint32_t;
#define UNREACHABLE_MSG(...) std::abort()
namespace Common {void SetCurrentThreadName(const char*){} template<class C,class L,class P>void CondvarWait(C& c,L& l,std::stop_token s,P p){c.wait(l,s,p);}}
namespace VideoCore {void StartCapture(){}void EndCapture(){}}
namespace Platform {enum class InterruptId{GpuIdle};struct IrqC{static IrqC* Instance(){static IrqC c;return &c;}void Signal(InterruptId){}};}
std::atomic<bool> allowed[4]{};std::atomic<unsigned> probes{},finished{};int fail_enqueue=-1;
struct Probe {Probe(){++probes;}~Probe(){--probes;}};
struct Rasterizer {std::atomic<unsigned> submits{},flushes{};void OnSubmit(){++submits;}void Flush(){++flushes;}};
namespace AmdGpu {
struct Liverpool {
'''+task+r'''
 using CmdBuffer=std::pair<std::span<const u32>,std::span<const u32>>;
 struct Handles {std::queue<Task::Handle> q;void emplace(Task::Handle h){if(fail_enqueue>0 && --fail_enqueue==0)throw std::bad_alloc();q.emplace(h);}bool empty(){return q.empty();}auto front(){return q.front();}void pop(){q.pop();}};
 struct Queue {std::mutex m_access;Handles submits;};
 static constexpr u32 GfxQueueId=0;
 std::array<Queue,1> mapped_queues;
 std::atomic<u32> num_mapped_queues{1},num_submits{},num_commands{};
 std::atomic<bool> submit_done{};
 mutable std::mutex submit_mutex;std::condition_variable_any submit_cv;
 std::jthread process_thread;std::thread::id gpu_id;int curr_qid=-1;
 u64 cp_submit_requested{},cp_submit_completed{};bool cp_processing=false,cp_stopped=false;
 Rasterizer* rasterizer=nullptr;
 void ProcessCommands(){}
 Task Leaf(std::span<const u32> d){Probe probe;while(!allowed[d[0]])co_yield Task::promise_type::empty{};++finished;}
 Task ProcessGraphics(std::span<const u32> d,std::span<const u32>){Task child=Leaf(d);while(!child.handle.done()){child.handle.resume();if(!child.handle.done())co_yield Task::promise_type::empty{};}}
 Task ProcessSubmitDone();void Process(std::stop_token);u64 SubmitOwnedGfx(std::span<const CmdBuffer>,bool&);~Liverpool();
'''+methods+r'''
 void Start(){process_thread=std::jthread([this](std::stop_token s){Process(s);});}
};
'''+worker+'\n'+publish+'\n'+done+'\n'+dtor+r'''
}
int main(){using AmdGpu::Liverpool;u32 a=1,b=2;Liverpool::CmdBuffer one{{&a,1},{}},two{{&b,1},{}};
 {Liverpool gpu;Rasterizer raster;gpu.rasterizer=&raster;bool published=false;
  u64 t1=gpu.SubmitOwnedGfx({&one,1},published);assert(published);
  u64 t2=gpu.SubmitOwnedGfx({&two,1},published);assert(published&&gpu.num_submits==4);
  allowed[1]=true;gpu.Start();
  auto waiter=std::async(std::launch::async,[&]{return gpu.WaitSubmitTicket(t1);});
  assert(waiter.wait_for(std::chrono::seconds(2))==std::future_status::ready&&waiter.get());
  assert(gpu.IsSubmitComplete(t1)&&!gpu.IsSubmitComplete(t2));
  assert(gpu.num_submits>0&&raster.submits==1&&raster.flushes==1);
  allowed[2]=true;assert(gpu.WaitSubmitTicket(t2));assert(raster.submits==2&&raster.flushes==2);
 }
 assert(probes==0&&finished==2);
 {Liverpool gpu;bool published=true;fail_enqueue=1;
  try{gpu.SubmitOwnedGfx({&one,1},published);assert(false);}catch(const std::bad_alloc&){}
  assert(!published&&gpu.num_submits==0&&gpu.cp_submit_requested==0);
  // Destructor must join before it destroys unresumed/suspended handles.
  fail_enqueue=2;Liverpool::CmdBuffer pairs[]={one,two};
  try{gpu.SubmitOwnedGfx(pairs,published);assert(false);}catch(const std::bad_alloc&){}
  assert(published&&gpu.num_submits==1&&gpu.cp_submit_requested==0);
  allowed[1]=false;gpu.Start();
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(2);
  while(!probes&&std::chrono::steady_clock::now()<deadline)std::this_thread::yield();assert(probes>0);
 }
 assert(probes==0);puts("PASS production CP methods: two stopped batches, FIFO markers, independent tickets/flush, partial publication, nested coroutine cancellation and join-before-owner-release");
}
'''
(W/'worker.cpp').write_text(cpp)
rows=[]
for i,cmd in enumerate([['clang++-19','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined',str(W/'worker.cpp'),'-o',str(W/'worker')],[str(W/'worker')]]):
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);(O/f'worker-{i}.log').write_text(p.stdout+p.stderr);print('worker',i,p.returncode,p.stdout,p.stderr[-2500:] if p.returncode else '',flush=True);rows.append(dict(command=cmd,returncode=p.returncode));assert p.returncode==0
(O/'worker-bank.json').write_text(json.dumps(dict(status='PASS',actual_methods=['SubmitOwnedGfx','Process','IsSubmitComplete','WaitSubmitTicket','~Liverpool','Task'],commands=rows,limits='Fake PM4 body and queue allocation injection; production worker, publication, coroutine ownership and ticket code verbatim.'),indent=2))
