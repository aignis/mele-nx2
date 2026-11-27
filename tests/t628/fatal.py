"""Real rings + real reserved session descriptors; injected POSIX I/O, no GPU."""
from pathlib import Path
import subprocess, tempfile, re, sys, contextlib
r=Path(__file__).resolve().parents[2]
source=r/'renderer/switch_videocore/diagnostics/t8_oom_diag.cpp'
prefix=(r/'tests/t537/test_ring.py').read_text().split('prefix=r"""')[1].split('"""')[0]
prefix=r"""
#include <atomic>
#include <thread>
static std::atomic<int> publish_stop{-1},publish_seen{-1};
static std::atomic<bool> publish_release{};
static void publish_hook(int stage,unsigned long long){if(stage==publish_stop.load()){publish_seen=stage;while(!publish_release.load())std::this_thread::yield();}}
#define T628_PUBLISH_HOOK(stage,seq) publish_hook(stage,seq)
"""+'#include "'+str(r/'renderer/switch_videocore/include/t577_progress.h')+'"\n'+prefix
def ring(s):
 return s[s.index('#include <mutex>',s.index('extern "C" void t8_oom_report')):].replace('#include "t32_drain.h"','')
harness=r"""
#include <thread>
#include <chrono>
#include <cstdlib>
#include <cerrno>
#include <sys/stat.h>
extern "C" ssize_t __real_write(int,const void*,size_t);
extern "C" int __real_fsync(int);
static std::atomic<int> mode{}, primary{-1}, entered{}, calls{}, syncs{};
extern "C" ssize_t __wrap_write(int fd,const void *p,size_t n){
 int m=mode.load();if(!m)return __real_write(fd,p,n);
 if(fd==2) return n; // baseline stderr must not affect scheduling
 int unset=-1;primary.compare_exchange_strong(unset,fd);
 if(fd==primary){
  int c=++calls;
  if(m==1){if(c>=2 || n>4096)entered=1;std::this_thread::sleep_for(std::chrono::milliseconds(4));}
  if(m==2 && c<4){errno=EINTR;return -1;}
  if(m==2 && n>2048)n=2048;
  if((m==11 && c>2) || m==3 || m==7){errno=EIO;return -1;}
  if(m==4)return 0;
  if(m==6){errno=EINTR;return -1;}
  if(m==8 && c==1){t33_fatal("recursive",-1);}
 }
 if(m==12 && n>1)n=1;
 if(m==7){errno=ENOSPC;return -1;}
 return __real_write(fd,p,n);
}
extern "C" int __wrap_fsync(int fd){
 if(mode && fd==primary){++syncs;if(mode==5){errno=EIO;return -1;}}
 return __real_fsync(fd);
}
int main(int argc,char**argv){
 if(!lift_session_reserve("runs","0123456789abcdef0123456789abcdef",1,2))return 1;
 int m=atoi(argv[1]);bool wrap=argc>2;
 for(int i=1;i<=39392;++i){t33_graphics(i);t33_submit(i,0);}
 for(int i=1;i<=(wrap?4200:17);++i)t537_allocate(i,0,i==17?-2:0,i);
 if(m==10){
  memset(t33_bink,'x',47);t33_bink[47]=0;
  for(auto &v:t33_rows){auto seq=v.seq;memset(&v,255,sizeof v);v.seq=seq;v.tick=seq;memset(v.bink,'x',47);v.bink[47]=0;}
  for(auto &v:allocations){auto seq=v.seq;memset(&v,255,sizeof v);v.seq=seq;}
 }
 if(m!=10){auto& w=T577::windows[0];w.queue=7;w.stream=1;w.rows[0]={7,123,1,0x456,0,42};w.initialized.store(true,std::memory_order_release);w.latest.store(1,std::memory_order_release);}
 for(unsigned i=0;i<T55::Capacity+33;++i){T55::Row row{};row.name="worst_case_complete_record";row.count=T55::Words;row.words.fill(UINT64_MAX);row.queue=row.tick=row.domain=row.object=row.generation=row.user=row.completed=UINT64_MAX;T55::trace.Record(row);}
 if(m==13)T55::trace.lock.test_and_set();
 std::thread publisher;
 if(m>=14){publish_stop=m-14;publisher=std::thread([]{T55::Row row{};row.name="inflight_fatal";T55::trace.Record(row);});while(publish_seen!=m-14)std::this_thread::yield();}
 mode=m;
 if(m==1){
  std::thread a([]{t33_fatal("vkQueueSubmit",-4);});
  while(!entered)std::this_thread::yield();
  // Same competing path as platform.cpp: return from t33_fatal then terminate.
  t33_fatal("upstream_assert",INT32_MIN);
  _exit(0);
 }
 if(m==9){
  std::thread holder([]{t33_mutex.lock();entered=1;std::this_thread::sleep_for(std::chrono::milliseconds(100));t33_mutex.unlock();});
  while(!entered)std::this_thread::yield();t33_fatal("locked",-4);holder.join();
 }else t33_fatal("vkQueueSubmit",-4);
 if(m>=14){publish_release=true;publisher.join();}
 if(calls>4096)return 2;
 if((m==7 || m==12) != (t628_fatal_write_result.load()==0))return 40;
 if(m==0 && syncs>1)return 3;
 return 0;
}
"""
target=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
if target:target.mkdir(parents=True,exist_ok=False)
with (contextlib.nullcontext(str(target)) if target else tempfile.TemporaryDirectory()) as d:
 out=Path(d)
 subprocess.run(['gcc','-std=gnu11','-c',str(r/'runtime/switch/source/lift_session.c'),'-o',str(out/'session.o')],check=True)
 old=subprocess.check_output(['git','show','5b83b383:'+str(source.relative_to(r))],cwd=r,text=True)
 for name,s in [('fixed',source.read_text())]:
  (out/'test.cpp').write_text(prefix+ring(s)+harness)
  subprocess.run(['g++','-std=c++20','-pthread',str(out/'test.cpp'),str(out/'session.o'),'-Wl,--wrap=write,--wrap=fsync','-o',str(out/name)],check=True)
  modes=[(1,False)] if name=='old' else [(m,w) for m in range(18) for w in [False,True]]
  for m,w in modes:
   run=out/f'{name}-{m}-{w}';run.mkdir()
   subprocess.run([str(out/name),str(m)]+(['wrap'] if w else []),cwd=run,check=True,timeout=5,capture_output=True)
   fatal=next(run.rglob('t8-fatal.log')).read_text();em=next(run.rglob('emergency.log')).read_text()
   if name=='old':
    assert 'submit_total=39392' in fatal and 'seq=39392 ' not in fatal and 'T537_ALLOC' not in fatal
    print('BASELINE_REPRODUCED concurrent assert truncates before latest submit and all allocations',flush=True);continue
   data=em if m in (3,4,5,6,11) else fatal
   if m in (7,12):
    assert 'T55_END' not in fatal and 'T55_END' not in em
    print('PASS both sinks failed finite; partial_header='+str('T55_CPU' in fatal)+' no_complete_end',flush=True);continue
   assert len(re.findall(r'^T55_ROW ',data,re.M))==2048,(m,w,len(data))
   assert 'T55_END last_sequence=2081 retained=2048 emitted=2048 unavailable=0 incomplete='+str(int(m>=14))+' complete=1' in data
   if m>=14:assert 'inflight_fatal' not in data
   assert 'ordinal=34 ' in data and 'ordinal=2081 ' in data and 'output_omitted=0' in data
   if m==9: assert 'T537_DUMP snapshot=0' in data;print('PASS legacy ring lock busy; CPU window fully recovered',flush=True);continue
   assert 'T33_SUBMIT seq=39392 tick=39392 ' in data,(m,w)
   if m!=10: assert 'T577_PROGRESS stream=1 queue=7 submit=123 id=1' in data,(m,w)
   assert f'T537_ALLOC seq={4200 if w else 17} ' in data,(m,w)
   assert 'T537_DUMP_END submit_latest=39392' in data,(m,w)
   submits=re.findall(r'T33_SUBMIT seq=(\d+) ',data)
   allocs=re.findall(r'T537_ALLOC seq=(\d+) ',data)
   assert len(submits)==64 and len(allocs)==(128 if w else 17),(m,w)
   assert int(submits[0])==39392 and int(submits[-1])==39329
   assert 'submit_omitted=39328' in data
   assert 65536<len(data)<2*1024*1024
   print('PASS mode',m,'wrap',w,'latest submit + allocations, bounded newest-first',flush=True)
print('T628_FATAL_PASS full2048 partial/EINTR/zero/EIO/ENOSPC/fsync failures concurrent/reentrant wrap CPU_lock_busy')
