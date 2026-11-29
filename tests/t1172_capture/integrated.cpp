#include "t1172_capture.h"
#include <cassert>
#include <cerrno>
#include <sys/stat.h>
#include <fcntl.h>
#include <stdexcept>
static std::string mode;static unsigned writes,reads,invalidates;static bool capture_io;static unsigned dirsyncs;
namespace T1059 {bool FailPersist(const std::string& name){return mode=="marker" && name=="complete";}}
extern "C" ssize_t __real_write(int,const void*,size_t);
extern "C" int __real_fsync(int);
extern "C" int __real_close(int);
extern "C" ssize_t __wrap_write(int fd,const void* p,size_t n){
 if(capture_io && mode=="zero")return 0;
 if(capture_io && mode=="short_fail"){if(writes++){errno=ENOSPC;return -1;}return __real_write(fd,p,1);}
 if(capture_io && mode=="short")return __real_write(fd,p,n>7?7:n);
 if(capture_io && mode=="corrupt"){char c=0;return __real_write(fd,&c,1);}
 return __real_write(fd,p,n);
}
extern "C" int __wrap_fsync(int fd){struct stat st{};fstat(fd,&st);char path[64],dest[4096]{};snprintf(path,sizeof path,"/proc/self/fd/%d",fd);readlink(path,dest,sizeof dest-1);bool marker=std::string(dest).ends_with("/complete");if(capture_io && (mode=="fsync" || (mode=="complete_fsync" && marker) || (S_ISDIR(st.st_mode) && (mode=="dirsync" || (mode=="dirsync2" && ++dirsyncs==2))))){errno=EIO;return -1;}return __real_fsync(fd);}
extern "C" int __wrap_close(int fd){int rc=__real_close(fd);return capture_io && mode=="close"?-1:rc;}
extern "C" int lift_session_fatal_write(const char*,unsigned long);
extern "C" void test_sinks(int,int);
int main(int argc,char** argv){
 assert(argc==4);mode=argv[2];std::string root=argv[1];
 int log=open((root+"/cpu.log").c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);assert(log>=0);test_sinks(mode=="journal"?-1:log,-1);
 auto c=T1172::Parse("d0b46c74 9472");assert(c.program==0xd0b46c74 && c.ordinal==9472);assert(!T1172::Parse("x 9472").program);assert(!T1172::Parse("d0b46c74 0").program);assert(!T1172::Parse("d0b46c74 9472 x").program);
 T1172::Snapshot s;s.ordinal=9472;s.program=c.program;s.tick=51791;s.key=0xd0b22be6cf4;s.spv={3,2,35,7};s.bindings={{1,16,4,0,0,7},{1,64,32,1,0,7},{1,128,32,2,0,7}};
 unsigned char arena[256];for(unsigned i=0;i<256;++i)arena[i]=i;
 s.cpu_base=(uint64_t)arena;
 bool halted=false;
 try {
  T1141::Drain(9472,T1141::Preparation,lift_session_fatal_write,[]{return uint64_t(51791);},[](auto){return mode=="lost"?-4:0;},[](auto,int rc){throw rc;});
 }catch(int){halted=true;}
 if(halted){assert(mode=="lost" || mode=="journal");assert(!T1141::durable_success.load());return 0;}
 if(mode=="minimal0" || mode=="minimalmax") {
  std::ifstream f(argv[3],std::ios::binary);s.spv.assign(std::istreambuf_iterator<char>(f),{});
  assert(T1059::Hash(s.spv.data(),s.spv.size())=="8390449bea82cfc3642117f87ac4077549802ac4");
  s.ud6=256;s.groups[0]=4;s.groups[1]=s.groups[2]=1;
  s.bindings={{1,16,1152,0,0,7},{1,1200,1024,1,0,7},{1,2400,1024,2,0,7}};
  unsigned char large[4096]{};uint32_t n=mode=="minimal0"?0:UINT32_MAX;memcpy(large+16,&n,4);
  std::vector<std::vector<unsigned char>> data;
  assert(T1172::ReadInputs(s,sizeof large,[](auto,auto){return true;},[&](auto a,void* p,size_t z){memcpy(p,large+a,z);return true;},data));
  assert(data[0].size()==4 && data[1].size()==(n?1024:4) && data[2].size()==1024);return 0;
 }
 if(mode=="bounds")s.bindings[2].offset=250;
 if(mode=="limit")s.bindings[0].range=65537;
 if(mode=="unconfirmed")T1141::durable_success=0;
 std::vector<std::vector<unsigned char>> bytes;
 bool ok=T1172::ReadInputs(s,256,[](auto,auto){++invalidates;return mode!="invalidate" || invalidates<2;},[&](auto a,void* p,size_t n){++reads;memcpy(p,arena+a,n);return true;},bytes);
 if(mode=="bounds"||mode=="limit"||mode=="unconfirmed"||mode=="invalidate"){assert(!ok && reads==0);return 0;}
 assert(ok && reads==3 && invalidates==3 && bytes[2][0]==128);
 // A failed dispatch cannot change the already materialized CPU snapshot.
 memset(arena,0,sizeof arena);assert(bytes[2][0]==128);
 if(mode=="collision")std::filesystem::create_directory(root+"/dispatch-input-9472");
 T1172::journal=lift_session_fatal_write;T1172::observing=true;T1172::Observe("fixture_callback_enter",51791);T1172::Observe("fixture_callback_return",51791);T1172::observing=false;
 capture_io=true;ok=T1172::Persist(root,"fixture-build","fixture-run",s,bytes);
 assert(ok==(mode=="success"||mode=="short"));
 return 0;
}
