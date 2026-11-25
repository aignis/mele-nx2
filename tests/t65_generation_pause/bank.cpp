// SPDX-License-Identifier: GPL-3.0-or-later
#include "env_prefix.h"
#include "t8_generation_download.h"
#include "lift_sync.h"
extern "C" {
#include "hle_call.h"
}
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <fstream>
#include <numeric>
#include <optional>
#include <future>
extern "C" {void t37_execute_guest_store(void*,uint64_t,const void*);uint64_t hle_dispatch_frame(const char*,const uint64_t*,LiftHleResult*);void t65_fios_seed(int);int t65_fios_try_lock(void);uint64_t t65_fios_position(void);extern uint8_t*guest;}
namespace {
struct State {
 std::string mode,fios;VAddr begin{},store{};uint8_t*alias{};
 std::atomic<bool> alias_ready{},fios_entered{},pause_seen{},allow_io{},copy_entered{},record_returned{},retired{},failed{},store_done{},fios_second{},abort{};
 std::atomic<unsigned> copies{},read_count{};long executor_tid{},cp_tid{},retire_tid{},hle_tid{};
 std::exception_ptr error;std::mutex error_mutex;int pipefd[2]{-1,-1};uint64_t generation{};
} state;
template<class P>void await(P predicate,const char*message){const auto until=std::chrono::steady_clock::now()+std::chrono::seconds(8);while(!predicate()){check(std::chrono::steady_clock::now()<until,message);std::this_thread::yield();}}
static std::array<u8,64> first_data,second_data;static std::array<u8,16> store_data;
void read_exact(int fd,void*buffer,size_t n){for(size_t at=0;at<n;){auto got=read(fd,static_cast<u8*>(buffer)+at,n-at);check(got>0,"FIOS pipe read");at+=got;}}
void release_io(){if(state.fios=="blocked"){std::array<u8,112> rest;std::copy(first_data.begin()+16,first_data.end(),rest.begin());std::copy(second_data.begin(),second_data.end(),rest.begin()+48);check(write(state.pipefd[1],rest.data(),rest.size())==ssize_t(rest.size()),"FIOS pipe write");}state.allow_io=true;}
}
// Backing lookup and alias use the real physical file/inode, never a detached buffer.
struct Backing {int fd;uint64_t offset;};
static Backing backing_for(uint64_t address){std::ifstream maps("/proc/self/maps");std::string line;
 while(std::getline(maps,line)){unsigned long lo,hi,off,inode;unsigned ma,mi;char perms[8];if(std::sscanf(line.c_str(),"%lx-%lx %7s %lx %x:%x %lu",&lo,&hi,perms,&off,&ma,&mi,&inode)!=7||address<lo||address>=hi)continue;
  check(perms[3]=='s'&&inode,"shared backing required");for(int fd=3;fd<1024;fd++){struct stat st{};if(!fstat(fd,&st)&&uint64_t(st.st_ino)==inode){int copy=fcntl(fd,F_DUPFD,3);check(copy>=0,"duplicate backing");std::fprintf(stderr,"T65_ALIAS inode=%lu offset=%lx fd=%d\n",inode,off+address-lo,copy);return {copy,off+address-lo};}}}throw std::runtime_error("physical alias backing not found");}
extern "C" int t65_without_ack(void){return state.mode=="raw";}
extern "C" int64_t host_sh_call(uint64_t op,uint64_t*b){
 if(op==0x0a)return 0; // Sequential pipe transport for the real FHReadSync state machine.
 check(op==0x06&&b[2]==64,"unexpected semihost IO operation");auto*dst=reinterpret_cast<u8*>(b[1]);unsigned index=state.read_count++;
 if(index==0){
  if(state.fios=="blocked"){read_exact(int(b[0]),dst,16);state.fios_entered=true;read_exact(int(b[0]),dst+16,48);}
  else{std::memcpy(dst,first_data.data(),32);state.fios_entered=true;await([]{return state.allow_io.load();},"active FIOS writer not released");std::memcpy(dst+32,first_data.data()+32,32);}
 }else{if(state.fios=="blocked")read_exact(int(b[0]),dst,64);else std::memcpy(dst,second_data.data(),64);}
 return 0;
}
extern "C" void t65_copy_begin_hook(void){await([]{return state.record_returned.load();},"deferred callback before record completion");state.retire_tid=syscall(SYS_gettid);check(!lift_sync_depth,"deferred copy holds service lock");}
extern "C" void t65_copy_end_hook(void){state.retired=true;}
extern "C" void t65_copy_failed(void){{std::lock_guard lock(state.error_mutex);state.error=std::current_exception();}state.failed=true;state.retired=true;}
extern "C" void t37_before_try_write(uint64_t address,const void*data,uint64_t size){if(address!=state.begin)return;check(size==4096&&static_cast<const u8*>(data)[0]==0x22,"actual Vulkan download bytes");
 check(!lift_sync_depth,"copy holds service lock");if(state.mode!="raw"){check(lift_pause_copy_allowed(),"copy without acknowledged generation");check(t65_fios_try_lock(),"FIOS service lock retained across acknowledgement");}
 state.copy_entered=true;if(state.mode=="raw"){await([]{return state.store_done.load();},"raw store did not progress");if(state.fios!="none")await([]{return state.fios_second.load();},"raw FIOS did not progress");}
}
extern "C" void t37_after_try_write(uint64_t address){if(address==state.begin){check(*reinterpret_cast<const u8*>(address)==0x22,"actual GPU memcpy missing");++state.copies;}}
int main(int argc,char**argv){std::setvbuf(stdout,0,_IONBF,0);std::setvbuf(stderr,0,_IONBF,0);
 try{check(argc==3,"fixed|raw|timeout none|active|blocked");state.mode=argv[1];state.fios=argv[2];state.hle_tid=syscall(SYS_gettid);check(__builtin_cpu_supports("avx"),"AVX required");auto*e=new Env;
  const std::array<u8,7> instruction{0xc5,0xf8,0x11,0x44,0x2f,0x14,0xc3};void*code=mmap(reinterpret_cast<void*>(0x110000),4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);check(code==reinterpret_cast<void*>(0x110000),"exact guest PC mapping");std::memcpy(static_cast<u8*>(code)+0x912,instruction.data(),7);check(!mprotect(code,4096,PROT_READ|PROT_EXEC),"guest RX");
  state.begin=e->arena_base+0x400000;state.store=state.begin+0x54;std::memset(reinterpret_cast<void*>(state.begin),0x11,4096);const auto backing=backing_for(state.begin);
  auto*base=static_cast<uint8_t*>(mmap(nullptr,0xe0000000ULL,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));check(base!=MAP_FAILED,"alias arena");check(mmap(base+state.begin,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,backing.fd,backing.offset)==base+state.begin,"physical alias mapping");check(mmap(base+0x20000,0x10000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==base+0x20000,"FIOS scratch");guest=base;state.alias=base+state.begin;
  for(unsigned i=0;i<16;i++)store_data[i]=0xa0+i;for(unsigned i=0;i<64;i++){first_data[i]=0x80+i;second_data[i]=0x30+i;}
  check(!pipe(state.pipefd),"FIOS pipe");if(state.fios=="blocked")check(write(state.pipefd[1],first_data.data(),16)==16,"prime partial kernel read");t65_fios_seed(state.pipefd[0]);
  e->on_gpu([&]{auto&bc=e->rasterizer->GetBufferCache();auto[buffer,offset]=bc.ObtainBuffer(state.begin,4096,true);buffer->Fill(offset,4096,0x22222222);check(bc.IsRegionGpuModified(state.begin,4096),"GPU dirty buffer");});
  std::jthread alias_writer([&]{lift_pause_guest_begin(7);state.alias_ready=true;await([]{return state.pause_seen.load();},"no request");lift_pause_runtime_poll();await([]{return state.copy_entered.load()||state.abort.load();},"copy or cancellation missing");if(!state.abort){t37_execute_guest_store(state.alias,0x40,store_data.data());}state.store_done=true;lift_pause_guest_end();});
  std::optional<std::jthread> fio;
  if(state.fios!="none")fio.emplace([&]{lift_pause_guest_begin(17);uint64_t a[38]={0};a[4]=1;a[3]=0x23000;a[2]=64;a[7]=0x2f000;LiftHleResult result={0};check(hle_dispatch_frame("sceFiosFHReadSync",a,&result)==64,"first FIOS result");check(std::equal(first_data.begin(),first_data.end(),guest+0x23000),"first FIOS bytes");await([]{return state.copy_entered.load()||state.abort.load();},"second FIOS admission");if(!state.abort){a[3]=state.begin+0x180;check(hle_dispatch_frame("sceFiosFHReadSync",a,&result)==64,"second FIOS result");check(t65_fios_position()==128,"FIOS position");}state.fios_second=true;lift_pause_guest_end();});
  await([]{return state.alias_ready.load();},"alias writer start");if(fio)await([]{return state.fios_entered.load();},"FIOS first write");
  std::jthread monitor([&]{if(state.mode!="raw"){LiftPauseReport out;await([&]{lift_pause_snapshot(&out);return out.generation!=0;},"generation request missing");check(!out.all_acked,"active writers acknowledged early");state.pause_seen=true;}
   else await([]{return state.pause_seen.load();},"raw control start");
   if(fio&&state.mode!="timeout"){std::this_thread::sleep_for(std::chrono::milliseconds(5));release_io();}
  });
  auto body=[&](uint64_t generation){state.generation=generation;state.executor_tid=syscall(SYS_gettid);check(!lift_sync_depth,"download executor holds service lock");e->on_gpu([&]{state.cp_tid=syscall(SYS_gettid);e->rasterizer->GetBufferCache().T37Download(state.begin,4096);});state.record_returned=true;if(state.mode=="raw"){await([]{return state.retired.load();},"raw deferred download did not retire");if(state.failed){std::lock_guard lock(state.error_mutex);std::rethrow_exception(state.error);}}};
  T8::GenerationDownloadExecutor executor;T8::PauseDownloadResult result;
  lift_pause_guest_begin(2);auto frame=lift_pause_hle_begin("HLE waiting for download");
  {T8::GuestIdleWait idle("HLE wait after last guest write");
   if(state.mode=="raw"){std::promise<T8::PauseDownloadResult> promise;auto future=promise.get_future();std::jthread worker([&]{T8::PauseDownloadResult out;uint64_t g=lift_pause_request();check(g,"raw request");check(lift_pause_wait(g,0,&out.pause)==ETIMEDOUT,"raw control must lack ack");check(!lift_pause_cancel(g,&out.pause),"raw cancel");state.pause_seen=true;body(0);promise.set_value(out);});result=future.get();worker.join();}
   else result=executor.Submit(body,state.mode=="timeout"?20000000:2000000000ULL).get();
  }
  lift_pause_hle_end(frame);lift_pause_guest_end();
  if(result.error){check(state.mode=="timeout"&&result.error==ETIMEDOUT&&!state.copies&&!state.record_returned,"unexpected pause failure");check(result.pause.first_owner==17&&std::strstr(result.pause.first_label,"sceFiosFHReadSync"),"first unsafe writer missing");state.abort=true;state.pause_seen=true;release_io();}
  monitor.join();alias_writer.join();if(fio)fio->join();e->drain();if(state.failed){std::lock_guard lock(state.error_mutex);std::rethrow_exception(state.error);}
  std::vector<u8> actual(4096);std::memcpy(actual.data(),reinterpret_cast<void*>(state.begin),4096);std::vector<u8> expected(4096,state.mode=="timeout"?0x11:0x22);
  if(state.mode!="timeout"){std::copy(store_data.begin(),store_data.end(),expected.begin()+0x54);if(fio)std::copy(second_data.begin(),second_data.end(),expected.begin()+0x180);check(state.copies==1&&state.record_returned&&state.retired,"deferred path missing");check(state.retire_tid!=state.cp_tid&&state.retire_tid!=state.hle_tid&&state.executor_tid!=state.hle_tid&&state.executor_tid!=state.cp_tid&&state.executor_tid!=state.retire_tid,"deferred executor not independent");}
  const size_t wrong=std::inner_product(actual.begin(),actual.end(),expected.begin(),0u,std::plus<>(),std::not_equal_to<>());check(wrong==(state.mode=="raw"?(fio?80u:16u):0u),"final bytes mismatch");
  {std::ofstream out("final.bin",std::ios::binary);out.write(reinterpret_cast<char*>(actual.data()),actual.size());}{std::ofstream out("expected.bin",std::ios::binary);out.write(reinterpret_cast<char*>(expected.data()),expected.size());}
  {std::ofstream out("pause.json");out<<"{\"generation\":"<<result.pause.generation<<",\"wait_ns\":"<<result.pause.wait_ns<<",\"pause_ns\":"<<result.pause.pause_ns<<",\"all_acked\":"<<result.pause.all_acked<<",\"cancelled\":"<<result.pause.cancelled<<",\"first_owner\":"<<result.pause.first_owner<<",\"first_label\":\""<<result.pause.first_label<<"\",\"copy_count\":"<<state.copies<<",\"executor_tid\":"<<state.executor_tid<<",\"cp_tid\":"<<state.cp_tid<<",\"retire_tid\":"<<state.retire_tid<<",\"hle_tid\":"<<state.hle_tid<<",\"record_returned\":"<<state.record_returned<<",\"retired\":"<<state.retired<<",\"store_done\":"<<state.store_done<<",\"fios_read_count\":"<<state.read_count<<",\"fios_position\":"<<t65_fios_position()<<",\"mismatching_bytes\":"<<wrong<<"}\n";}
  std::fprintf(stderr,"T65_RESULT mode=%s fios=%s generation=%llu ack=%u error=%d copies=%u mismatch=%zu wait_ns=%llu pause_ns=%llu first=%s\n",state.mode.c_str(),state.fios.c_str(),(unsigned long long)result.pause.generation,result.pause.all_acked,result.error,state.copies.load(),wrong,(unsigned long long)result.pause.wait_ns,(unsigned long long)result.pause.pause_ns,result.pause.first_label);Common::Log::Flush();std::fflush(nullptr);::_exit(state.mode=="raw"?42:0);
 }catch(const std::exception&e){std::fprintf(stderr,"T65_FAIL %s\n",e.what());std::fflush(nullptr);::_exit(1);}
}
