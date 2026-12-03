"""Directed flip tests: real runtime wiring and actual backend FIFO/ticket path.

Vulkan output is a controlled tail. These tests do not claim physical rendering.
"""
from pathlib import Path
import hashlib, json, subprocess
W=Path(__file__).resolve().parents[2];P=Path('/mnt/v/masseffect/me1-sw2')
B=Path('/tmp/me1-build/t2595-tests');O=P/'out/t2595/tests'
B.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=[]
def run(name,cmd):
    p=subprocess.run(list(map(str,cmd)),cwd=W,capture_output=True,text=True,timeout=120)
    (O/(name+'.log')).write_text(p.stdout+p.stderr)
    rows.append(dict(name=name,command=list(map(str,cmd)),returncode=p.returncode))
    assert not p.returncode,(name,(p.stdout+p.stderr)[-4000:])
    print('PASS',name,flush=True)
cflags=['-std=c11','-D_POSIX_C_SOURCE=200809L','-O1','-g','-pthread','-DLIFT_VIDEOOUT_TEST','-DLIFT_VIDEOCORE','-Iruntime/bare','-Iruntime/switch/source']
cs=['runtime/switch/test/test_async_flip.c','runtime/switch/source/lift_videoout.c','runtime/switch/source/lift_render_job.c','runtime/switch/source/lift_videocore_bridge.c']
run('runtime-asan-compile',['gcc',*cflags,'-fsanitize=address,undefined',*cs,'-o',B/'runtime-asan'])
run('runtime-asan',[B/'runtime-asan'])
run('runtime-locks-compile',['gcc',*cflags,'-D_GNU_SOURCE','-DLIFT_SYNC_CHECKS',*cs,'runtime/switch/source/lift_sync.c','-o',B/'runtime-locks'])
run('runtime-locks',[B/'runtime-locks'])
run('runtime-arm-compile',['aarch64-linux-gnu-gcc',*cflags,*cs,'-o',B/'runtime-arm'])
run('runtime-qemu',['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',B/'runtime-arm'])
for name,sources in [
    ('legacy-videoout',['runtime/switch/test/test_videoout.c','runtime/switch/source/lift_videoout.c']),
    ('legacy-render-job',['runtime/switch/test/test_render_job.c','runtime/switch/source/lift_render_job.c'])]:
    run(name+'-compile',['gcc',*[x for x in cflags if x!='-DLIFT_VIDEOCORE'],*sources,'-o',B/name])
    run(name,[B/name])
# Reuse the established controlled CP worker/ticket fixture; replace the entire
# API FIFO and submit bodies with the candidate, and use its new present prefix.
def block(s,start):
    i=s.index(start);j=s.index('{',i);n=1;k=j+1
    while n:n+=(s[k]=='{')-(s[k]=='}');k+=1
    return s[i:k]
backend=(W/'renderer/base133/layers/01/backend.cpp').read_text()
cpp=(P/'out/t2567/bank/bank.cpp').read_text().split('int main(){')[0]
cpp=cpp.replace(cpp.splitlines()[0],'#include "'+str(W/'runtime/switch/source/lift_t633_queue.h')+'"')
cpp='#include "t2595_flip_completion.h"\n#include "t2600_flip_measure.h"\n'+cpp
for start in ['class ApiFifo {','struct CapturedSubmit {','extern "C" int lift_vc_submit_gfx_capture(','extern "C" int lift_vc_submit_gfx(']:
    cpp=cpp.replace(block(cpp,start),block(backend,start))
present=block(backend,'extern "C" int lift_vc_present_flip(')
start=present.index('  if(!blank)output_buffer(');end=present.index(' }catch(const std::exception& error){ptr->faulted')
present=present[:start]+'''  if(!blank && fail_present)throw std::runtime_error("controlled present failure");
  completion->wait_ns=T8::Profile::Now()-wait_begin;
  if(completion->done)T2600::cp.Frame(completion->flip,completion->ticket,completion->wait_ns,
    [](const char* p,size_t n){return lift_t633_enqueue && lift_t633_enqueue(p,n);});
  ++presented;completion->Complete(true);
'''+present[end:]
cpp=cpp.replace(block(cpp,'extern "C" int lift_vc_present('),'bool fail_present=false;\n'+present+'\n'+block(backend,'extern "C" int lift_vc_present('))
cpp+=r'''
struct Result {uint64_t seq,ticket,wait;bool success;};
std::mutex results_mutex;std::vector<Result> results;
void callback(const LiftVcFlip* d,int success,uint64_t ticket,uint64_t wait){
 std::lock_guard lock(results_mutex);results.push_back({d->sequence,ticket,wait,bool(success)});
}
int main(){
 T2600::Reporter reporter;std::string rows;auto sink=[&](const char* p,size_t n){rows.append(p,n);return true;};
 LiftVcFlip sample{9,8,0,1,0,0};
 for(unsigned i=0;i<119;i++)reporter.Frame(sample,17,450,sink);
 assert(rows.empty());sample.index=-1;reporter.Frame(sample,18,900,sink);
 assert(rows.find("labels_deferred=1 wait_samples=1 wait_max_ns=450")!=std::string::npos);
 assert(rows.find("labels_deferred=0 wait_samples=1 wait_max_ns=900")!=std::string::npos);
 assert(reporter.frames==0 && reporter.dropped_frames==0);
 reporter.Frame(sample,19,0,sink);reporter.Flush([](const char*,size_t){return false;});
 assert(reporter.dropped_frames==1);
 rows.clear();reporter.Frame(sample,20,0,sink);reporter.Flush(sink);
 assert(rows.find("dropped_frames=1")!=std::string::npos);
 puts("PASS per-frame telemetry: units, indexed/blank obligations, 120-frame batch, failed sink and tail flush");
 reset();std::vector<u32> direct{0xc0001000,11};assert(send(direct)==0);until([]{return probes.load()>0;});
 LiftVcFlip desc{1,10,0,1,0,22};assert(!lift_vc_present_flip(0,22,&desc,callback));desc.sequence=999;
 direct[1]=33;assert(send(direct)==0);assert(results.empty());assert(api_mutex.try_lock());api_mutex.unlock();
 gate=true;drain();assert(results.size()==1 && results[0].seq==10 && results[0].ticket==1 && results[0].success);
 context.reset();results.clear();puts("PASS producer overlap, copied descriptor, FIFO prior-ticket association, success exactly once");
 reset();assert(send(direct)==0);until([]{return probes.load()>0;});fail_present=true;
 desc.sequence=20;assert(!lift_vc_present_flip(0,22,&desc,callback));desc.sequence=21;assert(!lift_vc_present_flip(0,22,&desc,callback));
 gate=true;context->work->Close();assert(results.size()==2 && !results[0].success && !results[1].success);
 assert(results[0].seq==20 && results[1].seq==21);context.reset();results.clear();fail_present=false;
 puts("PASS output error and skipped FIFO work cancel each descriptor exactly once");
 reset();assert(lift_vc_present_flip(30,22,&desc,callback)==-EIO);assert(results.size()==1 && !results[0].success);
 context.reset();results.clear();puts("PASS rejected admission callback exactly once");
 reset();assert(send(direct)==0);until([]{return probes.load()>0;});desc.sequence=30;assert(!lift_vc_present_flip(0,22,&desc,callback));
 auto close=std::async(std::launch::async,[]{context->work->Close();});assert(close.wait_for(40ms)==std::future_status::timeout);
 gate=true;close.get();assert(results.size()==1 && results[0].success && results[0].ticket==1);context.reset();results.clear();
 puts("PASS close drains accepted completion before CP/owner teardown");
 reset();desc.index=-1;desc.sequence=40;assert(!lift_vc_present_flip(~0u,22,&desc,callback));context->work->Close();
 assert(results.size()==1 && results[0].success);context.reset();assert(probes==0);
 puts("PASS blank descriptor waits FIFO without indexing a buffer");
 T2600::cp.Flush([](const char* p,size_t n){return lift_t633_enqueue(p,n);});
 std::string telemetry;auto capture=[](const char* p,size_t n){assert(std::string(p,n).find("T2600 flip generation=")!=std::string::npos);return 1;};
 lift_t633_drain(capture);assert(t633_queue.accepted>0);
 puts("PASS backend present path activates per-frame telemetry through real recorder queue");
}
'''
(O/'backend-bank.cpp').write_text(cpp);(B/'backend-bank.cpp').write_text(cpp)
inc='-I'+str(W/'renderer/base133/layers/01')
run('backend-asan-compile',['clang++-19','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined',inc,B/'backend-bank.cpp','-o',B/'backend-asan'])
run('backend-asan',[B/'backend-asan'])
cross=B/'cross';cross.mkdir(exist_ok=True)
H=cross/'extracted/usr/aarch64-linux-gnu/include/c++/13'
if not H.is_dir():
    p=subprocess.run(['apt-get','download','libstdc++-13-dev-arm64-cross'],cwd=cross,capture_output=True,text=True)
    assert not p.returncode,p.stderr
    packages=list(cross.glob('libstdc++-13-dev-arm64-cross*.deb'));assert len(packages)==1
    run('cross-headers-extract',['dpkg-deb','-x',packages[0],cross/'extracted'])
run('backend-arm-compile',['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-O1','-g','-pthread','-nostdinc++','-isystem',H,'-isystem',H/'aarch64-linux-gnu','-isystem','/usr/aarch64-linux-gnu/include',inc,'-c',B/'backend-bank.cpp','-o',B/'backend-arm.o'])
run('backend-arm-link',['aarch64-linux-gnu-gcc','-pthread',B/'backend-arm.o','/usr/aarch64-linux-gnu/lib/libstdc++.so.6','-lm','-o',B/'backend-arm'])
run('backend-qemu',['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',B/'backend-arm'])
(O/'result.json').write_text(json.dumps(dict(task='T2595',status='PASS_DIRECTED_FLIP',commands=rows,backend_sha256=sha(W/'renderer/base133/layers/01/backend.cpp'),generated_bank_sha256=sha(O/'backend-bank.cpp'),limits=['Controlled Vulkan output; no GPU/physical acceptance','EOP/RELEASE_MEM unchanged; tests do not execute final Horizon ELF']),indent=2))
