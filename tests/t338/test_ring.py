import subprocess,tempfile
from pathlib import Path
r=Path(__file__).resolve().parents[2]
s=(r/'renderer/switch_videocore/diagnostics/t8_oom_diag.cpp').read_text()
s=s[s.index('#include <mutex>',s.index('extern "C" void t8_oom_report')):]
s=s.replace('#include "t32_drain.h"','')
prefix=r"""
#include <cstdint>
#include <atomic>
#include <cstdio>
#include <cstring>
#include <unistd.h>
#include <fcntl.h>
namespace T31 { std::atomic<uint64_t> type_used[3]{123}; }
namespace T32 { std::atomic<uint64_t> image_bytes{456}; }
extern "C" uint64_t t32_pending_bytes(){return 789;}
extern "C" uint64_t t33_active_bytes(){return 987;}
extern "C" uint64_t t33_cached_vma(){return 654321;}
static int fatal_test_fd;
extern "C" int lift_session_fatal_write(const char* p,unsigned long n){return write(fatal_test_fd,p,n)==(ssize_t)n;}
"""
test=r"""
int main(){
 fatal_test_fd=open("fatal.log",O_CREAT|O_TRUNC|O_WRONLY,0600);
 for(int i=1;i<=40;++i){t33_graphics(0x1234);t33_compute(0x5678);t33_submit(i,i==40);}
 if(access("fatal.log",F_OK)) return 1;
 FILE* f=fopen("fatal.log","rb");fseek(f,0,SEEK_END);if(ftell(f)!=0)return 2;fclose(f);
 t33_fatal("vkQueueSubmit",-4);t33_fatal("upstream_assert",0);return 0;
}
"""
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'test.cpp').write_text(prefix+s+test)
 subprocess.run(['g++','-std=c++20','-pthread',str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 run=subprocess.run([str(p/'test')],cwd=p,capture_output=True,text=True,check=True)
 out=(p/'fatal.log').read_text();assert run.stderr==out
 lines=out.splitlines();assert len(lines)==33 and 'result=-4' in lines[0]
 assert 'seq=9 ' in lines[1] and 'seq=40 ' in lines[-1] and 'preventive=1' in lines[-1]
 assert all('graphics_hash=0000000000001234' in x and 'compute_hash=0000000000005678' in x and 'vma_block_bytes=654321' in x for x in lines[1:])
print('T338_RING_PASS no_normal_writes last_32 hashes vma device_lost')
