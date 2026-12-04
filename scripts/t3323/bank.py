"""Selected auxiliary registry + pthread wrapper, OS adapters only. Guest thread path pending."""
import json,subprocess,hashlib,importlib.util
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3323';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3323');B.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
s= json.loads((R/'out/t3280/link-selection.json').read_text());pins={}
for member in ['lift_threads.o','lift_vc_pthread_stack.o','t3187_frame.o']:
 row=next(x for x in s['objects']if x['member']==member);rec=json.loads(Path(row['receipt']).read_text())
 for x in rec['sources']+rec['headers']:
  if x.get('origin')!='git':continue
  name=Path(x['git_path']).name;data=subprocess.check_output(G+['show',x['commit']+':'+x['git_path']]);(B/name).write_bytes(data);pins[name]=dict(commit=x['commit'],path=x['git_path'],sha256=hashlib.sha256(data).hexdigest())
(B/'switch.h').write_text('#include <stdint.h>\ntypedef int Result;typedef struct {uint32_t handle;} Thread;\n')
fixture=r'''
#include "lift_frame_accounting.h"
#include <pthread.h>
#include <mutex>
#include <atomic>
#include <unistd.h>
#include <sys/syscall.h>
#include <ctime>
#include <cassert>
#include <cstdio>
#include <cstring>
using Mutex=std::mutex;static void mutexLock(Mutex*p){p->lock();}static void mutexUnlock(Mutex*p){p->unlock();}
struct Thread{uint32_t handle;};static thread_local Thread self;static Thread* threadGetSelf(){self.handle=syscall(SYS_gettid);return &self;}
#define __SWITCH__ 1
#define _Thread_local thread_local
#include "t3192_registry.h"
static std::atomic<int> ready{},release_worker{};static const char* mode;
extern "C" uint64_t wall(){timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
extern "C" int lift_threads_frame_one(uint32_t h,int32_t s,int32_t r,uint64_t g,LiftFrameThread*p){timespec t{};clockid_t clk=(((~(clockid_t)h)<<3)|6);int rc=clock_gettime(clk,&t);*p={h,h,g,uint64_t(t.tv_sec)*1000000000+t.tv_nsec,1000000000,wall(),wall(),s,r,rc?3:0,0,0};return rc?-1:1;}
extern "C" int lift_threads_frame_main(LiftFrameThread*p,int){return lift_threads_frame_one(syscall(SYS_gettid),-1,0,1,p);}
extern "C" int lift_threads_frame_all(LiftFrameThread*p,size_t n){lift_threads_frame_main(p,0);int k=lift_frame_aux_snapshot(p+1,n-1);return k<0?k:k+1;}
extern "C" const char* lift_session_build(){return "11111111111111111111111111111111";}extern "C" const char* lift_session_run(){return "22222222222222222222222222222222";}
extern "C" int lift_session_path(char*p,size_t n,const char*s){snprintf(p,n,"%s",s);return 1;}
extern "C" FILE* lift_capture_io_open(const char*p,const char*m){return fopen(p,m);}extern "C" int lift_capture_io_close(FILE*f){return fclose(f);}extern "C" void lift_capture_io_fail(const char*,int){}extern "C" void lift_capture_io_report(const char*,int){}
extern "C" int __real_threadWaitForExit(Thread*){return 0;}extern "C" void lift_2c0_forget_handle(uint32_t){}
extern "C" int __real_pthread_create(pthread_t*t,const pthread_attr_t*a,void*(*f)(void*),void*p){return pthread_create(t,a,f,p);}
extern "C" int __wrap_pthread_create(pthread_t*,const pthread_attr_t*,void*(*)(void*),void*);
static void* worker(void*){++ready;while(!release_worker) sched_yield();if(!strcmp(mode,"pthread-exit"))pthread_exit(nullptr);return nullptr;}
int main(int argc,char**argv){mode=argv[1];lift_frame_begin(1000);lift_frame_cut(1000,0);int n=!strcmp(mode,"overflow65")?65:1;pthread_t ts[65];uint32_t handles[64]{};
 for(int i=0;i<n;i++)assert(!__wrap_pthread_create(ts+i,nullptr,worker,nullptr));while(ready!=n)sched_yield();
 LiftFrameThread samples[64];int count=lift_frame_aux_snapshot(samples,64);if(n==65)assert(count==-7);else{assert(count==1);handles[0]=samples[0].handle;}
 lift_frame_cut(1000,1);release_worker=1;for(int i=0;i<n;i++)pthread_join(ts[i],nullptr);
 // Linux pthread_join does not call libnx threadWaitForExit: no fabricated join endpoint.
 lift_frame_cut(1000,2);lift_frame_cut(1000,3);lift_frame_end();}
'''
(B/'fixture.cpp').write_text(fixture)
inc=['-I'+str(B)];cmd=['aarch64-linux-gnu-gcc','-D__SWITCH__',*inc,'-c',str(B/'lift_vc_pthread_stack.c'),'-o',str(B/'wrapper.o')];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
cmd=['clang++-19','--target=aarch64-linux-gnu','-nostdlib++','-std=c++23','-nostdinc++','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu',*inc,str(B/'fixture.cpp'),str(B/'t3187_frame.cpp'),str(B/'wrapper.o'),'/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-pthread','-lm','-o',str(B/'bank')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
sp=importlib.util.spec_from_file_location('reader',W/'scripts/t3191/read.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);cases=[]
for case in ['return','pthread-exit','overflow65']:
 d=O/case;d.mkdir(exist_ok=True);p=d/'frame-cpu-waits.jsonl'
 if p.exists():p.rename(d/('previous-'+str(p.stat().st_mtime_ns)+'.jsonl'))
 run=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(B/'bank'),case],cwd=d,capture_output=True,text=True,timeout=40);assert run.returncode==0,run.stderr
 try:report=m.read(p);assert not report['complete']
 except ValueError as e:report=dict(complete=False,rejected=str(e))
 (d/'reader.json').write_text(json.dumps(report,indent=2));cases.append(dict(case=case,complete=False,trace=str(p)))
(O/'bank.json').write_text(json.dumps(dict(cases=cases,pins=pins,global_pass=False,gap='Linux pthread_join bypasses selected libnx threadWaitForExit wrapper: real return/pthread_exit emit exit=1 without joined exit=2; CPU final query fails after OS reap, unknown retained. Full __SWITCH__ lift_threads.c guest create/start failures and detached/reuse still pending.',Horizon='Only Horizon establishes actual threadWaitForExit wiring, svc read behavior and handle lifetime.'),indent=2));print('PASS real aux registry/wrapper under QEMU: return, pthread_exit, 65 overflow; incomplete CPU rejected')


