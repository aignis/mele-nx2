"""Real rings + real reserved session descriptors; injected POSIX I/O, no GPU."""
from pathlib import Path
import subprocess, tempfile, re
r=Path(__file__).resolve().parents[2]
source=r/'renderer/switch_videocore/diagnostics/t8_oom_diag.cpp'
prefix=(r/'tests/t537/test_ring.py').read_text().split('prefix=r"""')[1].split('"""')[0]
prefix='#include "'+str(r/'renderer/switch_videocore/include/t577_progress.h')+'"\n'+prefix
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
  if(m==3 || m==7){errno=EIO;return -1;}
  if(m==4)return 0;
  if(m==6){errno=EINTR;return -1;}
  if(m==8 && c==1){t33_fatal("recursive",-1);}
 }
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
 if(calls>64)return 2;
 if(m==0 && syncs>1)return 3;
 return 0;
}
"""
with tempfile.TemporaryDirectory() as d:
 out=Path(d)
 subprocess.run(['gcc','-std=gnu11','-c',str(r/'runtime/switch/source/lift_session.c'),'-o',str(out/'session.o')],check=True)
 old=subprocess.check_output(['git','show','5b83b383:'+str(source.relative_to(r))],cwd=r,text=True)
 for name,s in [('old',old),('fixed',source.read_text())]:
  (out/'test.cpp').write_text(prefix+ring(s)+harness)
  subprocess.run(['g++','-std=c++20','-pthread',str(out/'test.cpp'),str(out/'session.o'),'-Wl,--wrap=write,--wrap=fsync','-o',str(out/name)],check=True)
  modes=[(1,False)] if name=='old' else [(m,w) for m in range(11) for w in [False,True]]
  for m,w in modes:
   run=out/f'{name}-{m}-{w}';run.mkdir()
   subprocess.run([str(out/name),str(m)]+(['wrap'] if w else []),cwd=run,check=True,timeout=5,capture_output=True)
   fatal=next(run.rglob('t8-fatal.log')).read_text();em=next(run.rglob('emergency.log')).read_text()
   if name=='old':
    assert 'submit_total=39392' in fatal and 'seq=39392 ' not in fatal and 'T537_ALLOC' not in fatal
    print('BASELINE_REPRODUCED concurrent assert truncates before latest submit and all allocations',flush=True);continue
   data=em if m in (3,4,5,6) else fatal
   if m==7: assert 'T537_DUMP_END' not in data;print('PASS both sinks failed, finite return',flush=True);continue
   if m==9: assert 'snapshot=0' in data;print('PASS held ring lock, finite snapshot failure',flush=True);continue
   assert 'T33_SUBMIT seq=39392 tick=39392 ' in data,(m,w)
   if m!=10: assert 'T577_PROGRESS stream=1 queue=7 submit=123 id=1' in data,(m,w)
   assert f'T537_ALLOC seq={4200 if w else 17} ' in data,(m,w)
   assert 'T537_DUMP_END submit_latest=39392' in data,(m,w)
   submits=re.findall(r'T33_SUBMIT seq=(\d+) ',data)
   allocs=re.findall(r'T537_ALLOC seq=(\d+) ',data)
   assert len(submits)==64 and len(allocs)==(128 if w else 17),(m,w)
   assert int(submits[0])==39392 and int(submits[-1])==39329
   assert 'submit_omitted=39328' in data
   assert len(data)<65536
   print('PASS mode',m,'wrap',w,'latest submit + allocations, bounded newest-first',flush=True)
print('T537_FATAL_PASS')
