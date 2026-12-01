from pathlib import Path
import subprocess,json,shutil
W=Path(__file__).resolve().parent;P=Path('/mnt/v/masseffect/me1-sw2/out/130-graphics-stop');D=P/'tests';D.mkdir(exist_ok=True)
cmd=['g++','-std=c++20','-g','-O1','-pthread','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie','-I'+str(W),str(W/'test.cpp'),'-o',str(D/'test')]
subprocess.run(cmd,check=True)
r=subprocess.run([str(D/'test')],capture_output=True,text=True);(D/'host.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
# Exercise the literal production stop/wake/join method bodies on real threads.
methods=[]
for n in ['video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_scheduler.h']:
 t=(P/'source'/n).read_text();a=t.index('    void SafeStopJoin1537()');z=t.index('\n    }',a)+6;methods.append(t[a:z])
fixture='\n'.join(['#include <thread>','#include <condition_variable>','#include <mutex>','#include <cassert>','#include <atomic>'])+'\n'
for i,(method,thread,cv) in enumerate(zip(methods,['process_thread','priority_pending_ops_thread'],['submit_cv','priority_pending_ops_cv'])):
 fixture+=f'struct Worker{i} {{ std::jthread {thread}; std::condition_variable_any {cv}; std::mutex mutex; std::atomic<bool> entered=false,exited=false; Worker{i}(){{{thread}=std::jthread([this](std::stop_token token){{std::unique_lock lock(mutex);entered=true;{cv}.wait(lock,token,[]{{return false;}});exited=true;}});}} '+method+' };\n'
fixture+='int main(){Worker0 a;Worker1 b;while(!a.entered||!b.entered)std::this_thread::yield();a.SafeStopJoin1537();b.SafeStopJoin1537();assert(a.exited&&b.exited);assert(!a.process_thread.joinable()&&!b.priority_pending_ops_thread.joinable());a.SafeStopJoin1537();b.SafeStopJoin1537();}\n'
(D/'literal-methods.cpp').write_text(fixture)
subprocess.run(['g++','-std=c++20','-pthread','-fsanitize=address,undefined','-no-pie',str(D/'literal-methods.cpp'),'-o',str(D/'literal-methods')],check=True)
subprocess.run([str(D/'literal-methods')],check=True)
backend=(P/'source/backend.cpp').read_text()
assert backend.count('G1537_LEASE_OR_RETURN(-ECANCELED);')==2
assert backend.count('G1537_LEASE_OR_RETURN();')==1
assert backend.index('G1537_LEASE_OR_RETURN();')<backend.index('const auto result=invalidations.Push')
assert 'while(!graphics_gate.Idle())std::this_thread::yield();ApiLock lock(api_mutex)' in backend
assert 'graphics_gate.FinishDestroy();' in backend
assert 'Graphics1537::Lease cache_lease(graphics_gate);if(!cache_lease)break;' in backend
(D/'results.json').write_text(json.dumps({'asan_ubsan':'PASS','real_worker_join':True,'literal_PM4_scheduler_stop_wake_join':'PASS','backend_admission_placement':'PASS','closer_timeout_sticky':'PASS','timeout_latched':True,'gpu_errors':'all 7 stages reject destruction','post_stop_attempts':80000},indent=2));print(r.stdout)
