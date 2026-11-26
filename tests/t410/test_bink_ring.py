import subprocess,tempfile
from pathlib import Path
r=Path(__file__).resolve().parents[2];s=(r/'renderer/switch_videocore/diagnostics/t8_oom_diag.cpp').read_text();s=s[s.index('#include <mutex>',s.index('extern "C" void t8_oom_report')):];s=s.replace('#include "t32_drain.h"','')
prefix=r"""
#include <cstdint>
#include <atomic>
#include <cstdio>
#include <unistd.h>
#include <fcntl.h>
#include <cstring>
extern "C" int lift_session_reserve(const char*,const char*,uint64_t,uint64_t);
extern "C" int lift_session_path(char*,size_t,const char*);
extern "C" int lift_session_fatal_write(const char*,unsigned long);
namespace T31 { std::atomic<uint64_t> type_used[3]{123}; }
namespace T32 { std::atomic<uint64_t> image_bytes{456}; }
extern "C" uint64_t t32_pending_bytes(){return 789;}
extern "C" uint64_t t33_active_bytes(){return 987;}
extern "C" uint64_t t33_cached_vma(){return 654321;}
"""
test=r"""
int main(){
 if(!lift_session_reserve("runs","0123456789abcdef0123456789abcdef",1,2))return 1;
 char p[512];if(!lift_session_path(p,sizeof p,"t8-fatal.log"))return 2;
 int in=open(p,O_RDONLY);if(in<0||unlink(p))return 3;
 for(int i=1;i<=40;++i){if(i==10)t33_bink_read("intro.BIK"); if(i==30)t33_bink_read("planet.bik"); if(i==35)t33_bink_read("ignore.txt"); t33_graphics(0x1234);t33_compute(0x5678);t33_submit(i,i==40);}
 char b[20000]={};ssize_t n=read(in,b,sizeof b-1);if(n<=0||strstr(b,"T33_"))return 4;
 t33_fatal("vkQueueSubmit",-4);lseek(in,0,SEEK_SET);n=read(in,b,sizeof b-1);if(n<=0)return 5;b[n]=0;
 if(!strstr(b,"seq=9 ")||!strstr(b,"seq=40 ")||!strstr(b,"result=-4")||strstr(b,"seq=8 "))return 6;
 if(!strstr(b,"bink=intro.BIK")||!strstr(b,"bink=planet.bik")||strstr(b,"bink=ignore.txt"))return 8;
 if(!strstr(b,"graphics_hash=0000000000001234")||!strstr(b,"vma_block_bytes=654321"))return 7;
 return 0;
}
"""
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'test.cpp').write_text(prefix+s+test)
 subprocess.run(['gcc','-std=gnu11','-c',str(r/'runtime/switch/source/lift_session.c'),'-o',str(p/'session.o')],check=True)
 subprocess.run(['g++','-std=c++20','-pthread',str(p/'test.cpp'),str(p/'session.o'),'-o',str(p/'test')],check=True)
 result=subprocess.run([str(p/'test')],cwd=p,capture_output=True,text=True,check=True);assert len(result.stderr.splitlines())==33
print('T351_FATAL_PASS reserved_fd unlinked_path ring32 no_normal_writes')
