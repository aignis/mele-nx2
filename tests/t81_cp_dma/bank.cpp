#include "env_prefix.h"
#include "t8_generation_download.h"
#include "t8_cp_dma_write.h"
#include "lift_sync.h"
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <fstream>
#include <array>
extern "C" void t37_execute_guest_store(void*,uint64_t,const void*);
static std::atomic<bool> recorded,downloaded,guest_ready,guest_stop;
static std::atomic<unsigned> dma_count,pings;
static vk::Semaphore gate;static Env*env;
namespace Vulkan {
void t81_before_dma_submit(Scheduler&s){if(dma_count++==0){SubmitInfo info{};info.AddWait(gate,1);s.Flush(info);recorded=true;}}
}
extern "C" int t65_without_ack(){return 0;}
extern "C" void t65_copy_begin_hook(){check(!lift_sync_depth,"readback service lock");}
extern "C" void t65_copy_end_hook(){downloaded=true;}
extern "C" void t65_copy_failed(){std::terminate();}
extern "C" void t37_before_try_write(uint64_t,const void*,uint64_t){check(lift_pause_copy_allowed(),"copy without ack");}
extern "C" void t37_after_try_write(uint64_t){}
struct Backing {int fd;uint64_t offset;};
static Backing backing_for(uint64_t address){std::ifstream maps("/proc/self/maps");std::string line;
 while(std::getline(maps,line)){unsigned long lo,hi,off,inode;unsigned ma,mi;char perms[8];if(std::sscanf(line.c_str(),"%lx-%lx %7s %lx %x:%x %lu",&lo,&hi,perms,&off,&ma,&mi,&inode)!=7||address<lo||address>=hi)continue;
  check(perms[3]=='s'&&inode,"shared backing required");for(int fd=3;fd<1024;fd++){struct stat st{};if(!fstat(fd,&st)&&uint64_t(st.st_ino)==inode){int copy=fcntl(fd,F_DUPFD,3);check(copy>=0,"duplicate backing");std::fprintf(stderr,"T65_ALIAS inode=%lu offset=%lx fd=%d\n",inode,off+address-lo,copy);return {copy,off+address-lo};}}}throw std::runtime_error("physical alias backing not found");}

int main(){try{
 env=new Env;auto&e=*env;auto device=e.instance->GetDevice();vk::SemaphoreTypeCreateInfo timeline{.semaphoreType=vk::SemaphoreType::eTimeline,.initialValue=0};auto created=device.createSemaphore(vk::SemaphoreCreateInfo{.pNext=&timeline});check(created.result==vk::Result::eSuccess,"create timeline");gate=created.value;
 VAddr src=e.arena_base+0x400000,dst=src+0x10000,dst2=dst+0x10000;
 std::memset((void*)src,0x11,4096);std::memset((void*)dst,0x22,4096);
 auto backing=backing_for(dst);void*alias=mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,backing.fd,backing.offset);check(alias!=MAP_FAILED,"alias");
 void*code=mmap((void*)0x110000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);check(code==(void*)0x110000,"code map");const std::array<u8,7> instruction{0xc5,0xf8,0x11,0x44,0x2f,0x14,0xc3};memcpy((u8*)code+0x912,instruction.data(),7);check(!mprotect(code,4096,PROT_READ|PROT_EXEC),"code RX");
 e.on_gpu([&]{auto&bc=e.rasterizer->GetBufferCache();for(auto a:{src,dst,dst2}){auto[b,o]=bc.ObtainBuffer(a,4096,true);b->Fill(o,4096,a==src?0x3c3c3c3c:0x22222222);}e.scheduler->Finish();});
 std::thread guest([&]{lift_pause_guest_begin(7);guest_ready=true;while(!guest_stop){lift_pause_runtime_poll();std::this_thread::yield();}std::array<u8,16> value;for(unsigned i=0;i<16;i++)value[i]=0xa0+i;t37_execute_guest_store(alias,0x40,value.data());lift_pause_guest_end();});
 while(!guest_ready)std::this_thread::yield();auto packet=Env::make_dma_packet(src,dst,4096);e.gpu->SubmitGfx(packet,{});while(!recorded)std::this_thread::yield();
 // GPU queue waits on an unsignalled timeline; DMA cannot have executed.
 uint64_t g=lift_pause_request();LiftPauseReport report;check(g&&lift_pause_wait(g,1000000,&report)==ETIMEDOUT,"in-flight DMA acknowledged early");check(std::strstr(report.first_label,"DMA_DATA"),"DMA diagnostic");
 auto second=Env::make_dma_packet(src,dst2,4096);e.gpu->SubmitGfx(second,{});
 e.on_gpu([&]{++pings;});check(dma_count==1,"DMA admitted during pause");
 check(device.signalSemaphore(vk::SemaphoreSignalInfo{.semaphore=gate,.value=1})==vk::Result::eSuccess,"timeline release");
 check(!lift_pause_wait(g,2000000000,&report),"DMA retirement ack");e.on_gpu([&]{++pings;e.rasterizer->GetBufferCache().T37Download(dst,4096);});LiftPauseReport blocked;do{lift_pause_snapshot(&blocked);std::this_thread::yield();}while(!blocked.blocked_entries);check(dma_count==1,"second DMA entered while paused");check(!lift_pause_wait_retired(g,2000000000,&report),"download retirement");while(!downloaded)std::this_thread::yield();check(!lift_pause_resume(g,&report),"resume");guest_stop=true;guest.join();
 e.drain();check(dma_count==2&&pings==2,"CP progress");std::vector<u8> expected(4096,0x3c);for(unsigned i=0;i<16;i++)expected[0x54+i]=0xa0+i;check(!memcmp(alias,expected.data(),4096),"final alias bytes");auto second_bytes=e.readback_buffer(dst2,4096);check(second_bytes==std::vector<u8>(4096,0x3c),"second DMA did not resume");
 std::ofstream out("final.bin",std::ios::binary);out.write((const char*)alias,4096);out.close();std::printf("T81 PASS dma=2 pings=2 bytes=4096 alias=0x110912 blocked_ack=1 resumed=1 pause_ns=%llu\n",(unsigned long long)report.pause_ns);Common::Log::Flush();std::fflush(nullptr);::_exit(0);
 }catch(const std::exception&e){std::fprintf(stderr,"T81 FAIL %s\n",e.what());::_exit(1);}}
