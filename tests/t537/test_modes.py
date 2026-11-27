from pathlib import Path
import subprocess,tempfile,os
r=Path(__file__).resolve().parents[2]
s=(r/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp').read_text()
a=s.index('    if (T8::Diag::Get(T8_DIAG_BINK_FINISH)');b=s.index('    { T272::Caller refresh_caller',a);gate=s[a:b]
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)
 text='''#include "t8_diag_switches.h"
#include <cassert>
namespace T8::Profile { inline int finish, count; void CountFinish(){++count;} struct Scope{Scope(int){}}; }
int active;int t537_bink_active(){return active;}
struct Master{int calls=0;uint64_t last=0;void Wait(uint64_t n){++calls;last=n;}};
int main(){Master master_semaphore;uint64_t signal_value=42;
assert(T8::Diag::Get(T8_DIAG_BINK_FINISH)==0 && T8::Diag::Get(T8_DIAG_PREALLOC64)==0);
for(int mode=0;mode<2;++mode)for(active=0;active<2;++active){T8::Diag::options[T8_DIAG_BINK_FINISH]=mode;int before=master_semaphore.calls;
'''+gate+'''assert(master_semaphore.calls==before+(mode&&active));}
assert(master_semaphore.last==42 && T8::Profile::count==1);}
'''
 (p/'gate.cpp').write_text(text)
 subprocess.run(['g++','-std=c++20','-I'+str(r/'renderer/switch_videocore/include'),str(p/'gate.cpp'),'-o',str(p/'gate')],check=True)
 subprocess.run([str(p/'gate')],check=True)
 source=(r/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_instance.cpp').read_text()
 assert 'VkMemoryRequirements req{32ull*1024*1024,256,1}' in source
 subprocess.run(['g++','-std=c++17','-O1','-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vma/include',str(r/'tests/t537/prealloc.cpp'),'-lvulkan','-o',str(p/'prealloc')],check=True)
 env=os.environ.copy();env['VK_DRIVER_FILES']='/usr/share/vulkan/icd.d/lvp_icd.json'
 subprocess.run([str(p/'prealloc')],env=env,check=True)
print('T537_MODES_PASS defaults_off bink_only_wait_submitted_tick default_pool_64MiB_reused')
