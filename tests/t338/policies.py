import subprocess,tempfile,json
from pathlib import Path
r=Path(__file__).resolve().parents[2]
s=(r/'renderer/switch_videocore/nro32/src/video_core/texture_cache/texture_cache.cpp').read_text()
i=s.index('    const auto clean_up = [&](ImageId image_id)');j=s.index('\n    };',i)+7
body=s[i:j]
buf=(r/'renderer/switch_videocore/nro32/src/video_core/buffer_cache/buffer_cache.cpp').read_text()
i=buf.index('    const bool aggressive = before >=');j=buf.index('    lru_cache.ForEachItemBelow',i)
lru=buf[i:j]
code=r'''#include <algorithm>
#include <cassert>
#include <sys/wait.h>
#include <unistd.h>
#include <sys/resource.h>
#include "t32_drain.h"
namespace T292 { unsigned long long Budget(){return 100;} }
#define T292_BUDGET_MIB 1
using ImageId=int;
struct Info {bool tiled;bool IsTiled(){return tiled;}};
struct Image {Info info;bool dirty;bool SafeToDownload(){return dirty;}};
int main(){
 assert((1ull<<30)<T32::Trigger); assert((1536ull<<20)==T32::Trigger); assert((1400ull<<20)==T32::BufferTrigger); assert((1800ull<<20)==T32::BufferCritical);
 Image slot_images[]={{{true},true},{{false},true},{{false},false}};
 unsigned num_deletions=1; bool pressured=false,aggresive=false;
 unsigned total_used_memory=100,critical_gc_memory=85,pressure_gc_memory=70,freed=0;
 auto FreeImage=[&](int){++freed;};auto DownloadImageMemory=[](int){};
'''+body+r'''
 assert(!clean_up(0));assert(num_deletions==1&&freed==0);
 assert(!clean_up(1));assert(num_deletions==1&&freed==0);
 assert(!clean_up(2));assert(num_deletions==0&&freed==1);
 assert(clean_up(2));assert(freed==1);
 num_deletions=1;freed=0;
 if((1ull<<30)>=T32::Trigger)clean_up(2);
 assert(freed==0 && num_deletions==1);
 if((1536ull<<20)>=T32::Trigger)clean_up(2);
 assert(freed==1 && num_deletions==0);
 assert(T31::visited==4&&T31::skipped==2&&T31::evicted==2);
 assert(T31::InRange((1ull<<36)-1,1));
 assert(!T31::InRange((1ull<<36)-1,2));
 assert(!T31::InRange(~0ull,2));
 T31::CheckVA((1ull<<36)-16384,16384,1ull<<36);
 assert(T31::va_peak==(1ull<<36));
 auto child=fork();assert(child>=0);
 if(!child){rlimit lim{0,0};setrlimit(RLIMIT_CORE,&lim);T31::CheckVA(1ull<<36,1,1ull<<36);_exit(1);}
 int status=0;waitpid(child,&status,0);assert(WIFSIGNALED(status)&&WTERMSIG(status)==SIGABRT);
}
'''
code=code.replace('int main(){', 'uint64_t age(uint64_t before,uint64_t gc_tick){'+lru+'return ticks_to_destroy;}\nint main(){ assert(age(60,200)==160); assert(age(100,200)==80); assert(age(100,5)==5);')
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);(p/'test.cpp').write_text(code)
 subprocess.run(['g++','-std=c++20','-I'+str(r/'renderer/switch_videocore/diagnostics'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vma/include','-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include',str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
print('NRO31_POLICIES_PASS actual_texture_lambda skip_budget bda_boundary')
