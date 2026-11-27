#include "t8_cache_io.h"
#include "t521_vkpc_save.h"
#include <cassert>
#include <sys/wait.h>
#include <signal.h>
static const char* build="t521-build-A";
extern "C" const char* lift_session_build(){return build;}
struct Progress {unsigned calls=0; bool crash=false;};
static bool interrupt(void* ctx){auto& p=*static_cast<Progress*>(ctx);if(++p.calls==2){if(p.crash)raise(SIGKILL);return true;}return false;}
int main(int argc,char**argv){
 assert(argc==2);auto dir=std::filesystem::path(argv[1]);auto dst=dir/"vkpc.bin";
 T521::Cadence c(100);assert(!c.Due(100+T521::IntervalNs,0));assert(!c.Due(99+T521::IntervalNs,1));assert(c.Due(100+T521::IntervalNs,1));
 c.Attempt(100+T521::IntervalNs);assert(!c.Due(101+T521::IntervalNs,1));assert(c.Due(100+2*T521::IntervalNs,1));c.Saved(1);assert(!c.Due(100+3*T521::IntervalNs,1));assert(c.Due(100+3*T521::IntervalNs,2));assert(!c.Due(0,2));
 std::vector<unsigned char> original(512,0x4a), next(1024*1024,0x19),read;
 assert(T8::Cache::Write(dst,original.data(),original.size()));
 Progress cancelled;assert(!T8::Cache::Write(dst,next.data(),next.size(),interrupt,&cancelled));assert(cancelled.calls>=2);
 assert(T8::Cache::Read(dst,read)&&read==original);
 const pid_t child=fork();assert(child>=0);if(!child){Progress crash{0,true};T8::Cache::Write(dst,next.data(),next.size(),interrupt,&crash);_exit(99);}
 int status=0;assert(waitpid(child,&status,0)==child);assert(WIFSIGNALED(status)&&WTERMSIG(status)==SIGKILL);
 assert(T8::Cache::Read(dst,read)&&read==original);
 assert(T8::Cache::Write(dst,next.data(),next.size()));assert(T8::Cache::Read(dst,read)&&read==next);
 assert(!T8::Cache::Write(dst,next.data(),T8::Cache::MaxBlob+1));assert(T8::Cache::Read(dst,read)&&read==next);
 build="t521-build-B";assert(!T8::Cache::Read(dst,read));build="t521-build-A";assert(T8::Cache::Read(dst,read)&&read==next);
 puts("T521_PASS cadence no-clean-save retry cap cancel SIGKILL previous-cache restart-with-orphan-temp");
}
