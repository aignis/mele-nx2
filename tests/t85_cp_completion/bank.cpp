#include "env_prefix.h"
#include "t8_cp_completion.h"
#include "lift_sync.h"
#include "core/platform.h"
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <fstream>
#include <array>
extern "C" void t37_execute_guest_store(void*,uint64_t,const void*);
static Env*env;static vk::Semaphore gate;
static std::atomic<bool> recorded,ready,done,downloaded,guest_started;
static std::atomic<unsigned> signals,pings,irq_observed;
static std::vector<u8> payload;static bool dynamic_value;static unsigned width,irq_count;
static u8*alias;static VAddr target;static u64 minimum_value;static bool use_perf;
template<class F>void await(F f){auto until=std::chrono::steady_clock::now()+std::chrono::seconds(12);while(!f()){if(std::chrono::steady_clock::now()>=until){fprintf(stderr,"WAIT recorded=%d ready=%d done=%d downloaded=%d guest=%d irq=%u pings=%u\n",int(recorded.load()),int(ready.load()),int(done.load()),int(downloaded.load()),int(guest_started.load()),signals.load(),pings.load());throw std::runtime_error("progress timeout");}std::this_thread::yield();}}
namespace Vulkan {
void t81_before_dma_submit(Scheduler&){}
void t85_hold_completion(Scheduler&s){SubmitInfo info{};info.AddWait(gate,1);s.Flush(info);recorded=true;}
}
extern "C" int t65_without_ack(){return 0;}
extern "C" void t65_copy_begin_hook(){check(!lift_sync_depth,"copy service lock");}
extern "C" void t65_copy_end_hook(){downloaded=true;}
extern "C" void t65_copy_failed(){std::terminate();}
extern "C" void t37_before_try_write(uint64_t,const void*,uint64_t size){if(size==4096)check(lift_pause_copy_allowed(),"copy before ack");else{LiftPauseReport state;lift_pause_snapshot(&state);check(lift_pause_copy_allowed()||(!state.generation&&state.active),"publication without admission");}}
extern "C" void t37_after_try_write(uint64_t){}
static void verify_write(){if(dynamic_value){u64 value;memcpy(&value,alias+0x180,8);check(value>=minimum_value&&value<=(use_perf?AmdGpu::GetGpuPerfCounter():AmdGpu::GetGpuClock64()),"clock/perf bounds");payload.assign(alias+0x180,alias+0x188);}else if(width)check(!memcmp(alias+0x180,payload.data(),width),"publication bytes");}
extern "C" void t85_publication_gate(){check(lift_pause_copy_allowed(),"publication outside exclusive generation");uint64_t competing=lift_pause_writer_register(99,"competing DMA admission probe");check(!lift_pause_writer_try_enter(competing),"DMA entered publication window");lift_pause_writer_unregister(competing);}
extern "C" void t85_completion_ready(const char*){fprintf(stderr,"CP_READY %s\n", "completion");ready=true;}
extern "C" void t85_signal(uint64_t address,uint32_t size){check(address==target&&size==width&&!done&&irq_observed==1,"signal destination/order");verify_write();++signals;}
extern "C" void t85_completion_written(const char*,uint64_t address,uint32_t size){check(address==target&&size==width&&signals==irq_count,"retire/signals");verify_write();fprintf(stderr,"CP_WRITTEN\n");done=true;}
static int alias_fd(uint64_t address,uint64_t&offset){std::ifstream maps("/proc/self/maps");std::string line;while(std::getline(maps,line)){unsigned long lo,hi,off,inode;unsigned ma,mi;char perms[8];if(sscanf(line.c_str(),"%lx-%lx %7s %lx %x:%x %lu",&lo,&hi,perms,&off,&ma,&mi,&inode)!=7||address<lo||address>=hi)continue;check(perms[3]=='s',"shared mapping");for(int fd=3;fd<1024;fd++){struct stat st{};if(!fstat(fd,&st)&&st.st_ino==inode){offset=off+address-lo;return fcntl(fd,F_DUPFD,3);}}}throw std::runtime_error("alias backing");}
template<class Packet>std::vector<u32> words(const Packet&p){std::vector<u32> v(sizeof(p)/4);memcpy(v.data(),&p,sizeof p);return v;}
int main(int argc,char**argv){try{
 check(argc==3,"case direct|deferred");std::string kind=argv[1];bool direct=std::string(argv[2])=="direct";env=new Env;auto&e=*env;
 VAddr base=e.arena_base+0x400000;target=base+0x180;
 uint64_t off;int fd=alias_fd(base,off);alias=(u8*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,off);check(alias!=MAP_FAILED,"alias map");memset(alias,0x22,4096);
 auto dev=e.instance->GetDevice();vk::SemaphoreTypeCreateInfo type{.semaphoreType=vk::SemaphoreType::eTimeline,.initialValue=0};auto created=dev.createSemaphore(vk::SemaphoreCreateInfo{.pNext=&type});check(created.result==vk::Result::eSuccess,"timeline");gate=created.value;
 void*code=mmap((void*)0x110000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);check(code==(void*)0x110000,"store PC");const std::array<u8,7> instruction{0xc5,0xf8,0x11,0x44,0x2f,0x14,0xc3};memcpy((u8*)code+0x912,instruction.data(),7);check(!mprotect(code,4096,PROT_READ|PROT_EXEC),"RX");
 bool release=kind.starts_with("release"),gds=kind.ends_with("gds"),eos=kind.starts_with("eos");
 auto select=kind=="eop-irq-only"?AmdGpu::DataSelect::None:kind.ends_with("clock")?AmdGpu::DataSelect::GpuClock64:kind.ends_with("perf")?AmdGpu::DataSelect::PerfCounter:gds?AmdGpu::DataSelect::GdsMemStore:kind.ends_with("32")?AmdGpu::DataSelect::Data32Low:AmdGpu::DataSelect::Data64;
 dynamic_value=kind.ends_with("clock")||kind.ends_with("perf");width=eos?4:select==AmdGpu::DataSelect::None?0:gds?12:select==AmdGpu::DataSelect::Data32Low?4:8;irq_count=(eos||kind=="eop-noirq")?0:1;use_perf=kind.ends_with("perf");
 payload.resize(width);u64 literal=0xf0debc9a78563412ULL;for(unsigned i=0;i<width;i++)payload[i]=gds?0x99:(literal>>(8*(i%8)))&255;
 std::vector<u32> packet;
 auto hdr=[&](AmdGpu::PM4ItOpcode op,u32 count){return std::bit_cast<u32>(AmdGpu::PM4Type3Header(op,count));};
 if(eos)packet={hdr(AmdGpu::PM4ItOpcode::EventWriteEos,3),0,u32(target),u32((target>>32)&0xffff)|((gds?1u:2u)<<29),gds?((1u<<16)|16u):u32(literal)};
 else if(!release)packet={hdr(AmdGpu::PM4ItOpcode::EventWriteEop,4),0,u32(target),u32((target>>32)&0xffff)|((kind=="eop-noirq"?0u:kind=="eop-irq-only"?1u:2u)<<24)|(u32(select)<<29),u32(literal),u32(literal>>32)};
 else packet={hdr(AmdGpu::PM4ItOpcode::ReleaseMem,5),0,((kind=="release-undoc"?3u:2u)<<24)|(u32(select)<<29),u32(target),u32(target>>32),gds?((3u<<16)|16u):u32(literal),u32(literal>>32)};
 if(irq_count)Platform::IrqC::Instance()->RegisterOnce(release?Platform::InterruptId::Compute0RelMem:Platform::InterruptId::GfxEop,[&](auto){verify_write();++irq_observed;});
 uint32_t read_ptr=0;
 e.on_gpu([&]{auto&bc=e.rasterizer->GetBufferCache();auto[b,o]=bc.ObtainBuffer(base,4096,true);b->Fill(o,4096,0x3c3c3c3c);const_cast<VideoCore::Buffer*>(bc.GetGdsBuffer())->Fill(16,12,0x99999999);if(direct)e.scheduler->Finish();if(release){AmdGpu::Liverpool::AscQueueInfo q{};q.read_addr=&read_ptr;q.ring_size_dw=1024;q.pipe_id=0;auto id=e.gpu->asc_queues.insert(q);check(id.index==0,"ASC slot");}if(direct)e.gpu->BindRasterizer(nullptr);});
 std::thread guest([&]{lift_pause_guest_begin(7);guest_started=true;while(!done){lift_pause_runtime_poll();std::this_thread::yield();}std::array<u8,16> value;for(unsigned i=0;i<16;i++)value[i]=0xa0+i;t37_execute_guest_store(alias,0x40,value.data());lift_pause_guest_end();});await([]{return guest_started.load();});
 uint64_t generation=0;LiftPauseReport report;minimum_value=dynamic_value?(use_perf?AmdGpu::GetGpuPerfCounter():AmdGpu::GetGpuClock64()):0;
 // Direct publication is submitted while admission is already closed.
 if(direct){generation=lift_pause_request();check(!lift_pause_wait(generation,1000000000,&report),"direct pause");}
 if(release)e.gpu->SubmitAsc(1,packet);else e.gpu->SubmitGfx(packet,{});
 if(!direct){await([]{return recorded.load();});generation=lift_pause_request();check(!lift_pause_wait(generation,1000000000,&report),"deferred pending is idle");}
 e.on_gpu([&]{++pings;e.rasterizer->GetBufferCache().T37Download(base,4096);});e.on_gpu([&]{++pings;});
 check(!done&&!signals,"published during pause");if(!direct){check(!ready,"ready before GPU timeline");check(dev.signalSemaphore(vk::SemaphoreSignalInfo{.semaphore=gate,.value=1})==vk::Result::eSuccess,"release GPU");await([]{return ready.load();});}
 check(!lift_pause_wait_retired(generation,2000000000,&report),"readback pending");await([]{return downloaded.load();});check(!done&&!signals,"completion escaped gate");check(!lift_pause_resume(generation,&report),"resume");
 await([]{return done.load();});guest.join();e.drain();auto expected=std::vector<u8>(4096,0x3c);for(unsigned i=0;i<16;i++)expected[0x54+i]=0xa0+i;std::copy(payload.begin(),payload.end(),expected.begin()+0x180);check(!memcmp(alias,expected.data(),4096),"full alias image");check(signals==irq_count&&irq_observed==irq_count&&pings==2,"progress/order");
 std::ofstream out("final.bin",std::ios::binary);out.write((char*)alias,4096);out.close();std::ofstream expected_out("expected.bin",std::ios::binary);expected_out.write((char*)expected.data(),4096);expected_out.close();
 printf("T85 PASS case=%s mode=%s bytes=%u irq=%u after-write=1 guest-resumed=1 pings=2 pause_ns=%llu\n",kind.c_str(),direct?"direct":"deferred",width,signals.load(),(unsigned long long)report.pause_ns);Common::Log::Flush();fflush(nullptr);::_exit(0);
 }catch(const std::exception&e){fprintf(stderr,"T85 FAIL %s\n",e.what());::_exit(1);}}
