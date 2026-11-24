"""Exercise the SD parser and actual generated pre-selection GC path."""
from pathlib import Path
import json,os,subprocess,sys
r=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=False);u=Path('/home/icasula/e3-t5-f952-20261123/upstream');commands=[]
def run(c,label,expected=0,env=None):
 c=list(map(str,c));p=subprocess.run(c,cwd=r,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(out/(label+'.log')).write_text(p.stdout);commands.append({'label':label,'command':c,'rc':p.returncode,'expected':expected});(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert p.returncode==expected,p.stdout[-3500:]
s=(r/'out/candidate10-overlay/src/video_core/buffer_cache/buffer_cache.cpp').read_text();a=s.index('void BufferCache::RunGarbageCollector() {');b=s.index('    const bool aggressive =',a);prefix=s[a:b]+'    ++selected;\n}\n';ga=s.index('extern "C" int lift_vc_gc_submit_snapshot(');gb=s.index('\n#endif',ga);getter=s[ga:gb]
pre='''#include "lift_gc_mode.h"
#include "lift_gc_submit.h"
#include "common/scope_exit.h"
#include <atomic>
#include <cstdlib>
#include <cstdio>
#include <cassert>
#include <cstdint>
#include <algorithm>
using u64=uint64_t;using u32=uint32_t;
static std::atomic_flag t8_submit_lock=ATOMIC_FLAG_INIT;
static LiftGcSubmitSample t8_submit_work{},t8_submit_latest{};
static bool t8_submit_valid;
static u64 t8_dma_marked_count,t8_dma_marked_bytes;
static unsigned publications;
template<class T>void T8TraceEmit(unsigned,u64,const T&){++publications;}
struct Buffer{bool is_picked=false,dma_exposed=false;u64 trace_lru_tick=0;u64 CpuAddr()const{return 0;}u64 SizeBytes()const{return 32768;}};
using BufferId=unsigned;
struct Slots{Buffer items[2];const Buffer&operator[](unsigned i)const{return items[i];}};
struct Lru{template<class F>void ForEachItemBelow(u64,F&&f){for(unsigned i=0;i<2;i++)f(i);}};
struct Tracker{bool IsRegionGpuModified(u64,u64){return false;}bool IsRegionCpuModified(u64,u64){return false;}};
struct Ranges{bool Intersects(u64,u64){return false;}};
struct Textures{bool HasGpuModifiedImageInRegion(u64,u64){return false;}};
struct Instance{bool CanReportMemoryUsage(){return false;}u64 GetDeviceMemoryUsage(){return 0;}};
struct BufferCache{Instance instance;Slots slot_buffers;Lru lru_cache;Tracker tracker,*memory_tracker=&tracker;Ranges gpu_modified_ranges;Textures texture_cache;u64 gc_tick=0,total_used_memory=4096,critical_gc_memory=2000,trigger_gc_memory=1000;unsigned selected=0;void RunGarbageCollector();};
'''
post='''int main(int argc,char **argv){
 assert(argc==4);const int enabled=atoi(argv[2]),source=atoi(argv[3]);LiftGcMode before{};lift_gc_mode_snapshot(&before);assert(before.enabled==1&&!before.initialized);
 lift_gc_mode_init(argv[1]);LiftGcMode mode{};lift_gc_mode_snapshot(&mode);assert(mode.enabled==enabled&&mode.source==source&&mode.initialized);
 // Second init cannot change the process mode.
 lift_gc_mode_init(nullptr);assert(lift_gc_preventive_enabled()==enabled);
 BufferCache cache;cache.RunGarbageCollector();LiftGcSubmitSample sample{};
 assert(cache.gc_tick==1&&publications==1&&lift_vc_gc_submit_snapshot(&sample)==1);
 assert(sample.submit==0&&sample.age_bytes[0]==65536&&sample.eligible_clean_bytes==65536);
 if(cache.selected!=unsigned(enabled))return 77;
 printf("GC_SD_MODE_PASS enabled=%d source=%d selected=%u submit=%llu dry_bytes=%llu\\n",mode.enabled,mode.source,cache.selected,(unsigned long long)sample.submit,(unsigned long long)sample.age_bytes[0]);
}
'''
for name,body in [('normal',prefix),('negative',prefix.replace('    if (!lift_gc_preventive_enabled()) return; // SD mode: preserve dry sampling, skip victims\n',''))]:
 (out/(name+'.cpp')).write_text(pre+getter+'\n'+body+post)
run(['gcc','-O2','-Iruntime/switch/source','-c','runtime/switch/source/lift_session.c','-o',out/'session.o'],'compile-session')
for name in ['normal','negative']:run(['g++','-std=c++20','-O2','-DT8_GC_PREVENTIVE','-DT8_BUFFER_GC_HOST_TEST','-I'+str(r/'runtime/switch/source'),'-I'+str(u/'src'),out/(name+'.cpp'),out/'session.o','-o',out/name],'compile-'+name)
env=dict(os.environ,T8_FORCE_BUFFER_GC='1')
for name,content,enabled,source in [('missing',None,1,2),('on',b'1\n',1,1),('off',b'0\r\n',0,1),('invalid',b'no\n',1,3),('oversize',b'1'+b' '*20,1,3)]:
 path=out/(name+'.cfg')
 if content is not None:path.write_bytes(content)
 run([out/'normal',path,enabled,source],name,env=env)
run([out/'negative',out/'off.cfg',0,1],'negative-off',77,env)
print('GC_SD_MODE_PARSER_AND_REAL_PREFIX_PASS_NEGATIVE_DETECTED')
