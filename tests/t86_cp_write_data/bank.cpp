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

static std::atomic<unsigned> pending,written;
static std::atomic<bool> renderer_bound;
extern "C" void t86_write_pending(uint64_t,uint32_t){++pending;}
extern "C" void t86_write_publication(uint64_t,uint32_t){
 if(renderer_bound)t85_publication_gate();
 else {LiftPauseReport r;lift_pause_snapshot(&r);check(!r.generation&&r.active,"direct admission");}
}
extern "C" void t86_write_done(uint64_t,uint32_t){++written;}
int main(int argc,char**argv){try{
 check(argc==4,"mode width dst");bool direct=std::string(argv[1])=="direct";unsigned width=std::stoul(argv[2]),dst=std::stoul(argv[3]);
 env=new Env;auto&e=*env;VAddr base=e.arena_base+0x400000;
 uint64_t off;int fd=alias_fd(base,off);alias=(u8*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,off);check(alias!=MAP_FAILED,"alias map");memset(alias,0x22,4096);
 void*code=mmap((void*)0x110000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);check(code==(void*)0x110000,"store PC");const std::array<u8,7> instruction{0xc5,0xf8,0x11,0x44,0x2f,0x14,0xc3};memcpy((u8*)code+0x912,instruction.data(),7);check(!mprotect(code,4096,PROT_READ|PROT_EXEC),"RX");
 auto packet=[&](VAddr addr,u32 seed){std::vector<u32> v={std::bit_cast<u32>(AmdGpu::PM4Type3Header(AmdGpu::PM4ItOpcode::WriteData,2+width/4)),dst<<8,u32(addr),u32(addr>>32)};for(unsigned i=0;i<width/4;i++)v.push_back(seed+i);return v;};
 auto gfx=packet(base+0x180,0x12345678),asc=packet(base+0x800,0x89abcdef);auto expected=std::vector<u8>(4096,0x3c);memcpy(expected.data()+0x180,gfx.data()+4,width);memcpy(expected.data()+0x800,asc.data()+4,width);
 // Two packets on each queue prove ordered progress beyond the paused packet.
 auto g2=packet(base+0x400,0x11223344),a2=packet(base+0xb00,0x55667788);memcpy(expected.data()+0x400,g2.data()+4,width);memcpy(expected.data()+0xb00,a2.data()+4,width);gfx.insert(gfx.end(),g2.begin(),g2.end());asc.insert(asc.end(),a2.begin(),a2.end());
 uint32_t read_ptr=0;
 e.on_gpu([&]{auto&bc=e.rasterizer->GetBufferCache();auto[b,o]=bc.ObtainBuffer(base,4096,true);b->Fill(o,4096,0x3c3c3c3c);e.scheduler->Finish();AmdGpu::Liverpool::AscQueueInfo q{};q.read_addr=&read_ptr;q.ring_size_dw=1024;q.pipe_id=0;auto id=e.gpu->asc_queues.insert(q);check(id.index==0,"ASC slot");if(direct)e.gpu->BindRasterizer(nullptr);});renderer_bound=!direct;
 std::thread guest([&]{lift_pause_guest_begin(7);guest_started=true;while(!done){lift_pause_runtime_poll();std::this_thread::yield();}std::array<u8,16> value;for(unsigned i=0;i<16;i++)value[i]=0xa0+i;t37_execute_guest_store(alias,0x40,value.data());lift_pause_guest_end();});await([]{return guest_started.load();});
 LiftPauseReport report;auto generation=lift_pause_request();check(!lift_pause_wait(generation,1000000000,&report),"pause");
 e.gpu->SubmitGfx(gfx,{});e.gpu->SubmitAsc(1,asc);await([]{return pending.load()==2;});
 // Submitted storage may change while publication waits; the frame owns its copy.
 std::fill(gfx.begin()+4,gfx.begin()+4+width/4,0xeeeeeeee);std::fill(asc.begin()+4,asc.begin()+4+width/4,0xdddddddd);
 e.on_gpu([&]{++pings;e.rasterizer->GetBufferCache().T37Download(base,4096);});e.on_gpu([&]{++pings;});
 check(!lift_pause_wait_retired(generation,2000000000,&report),"download retired");await([]{return downloaded.load();});check(written==0&&pings==2,"WRITE_DATA escaped pause or blocked CP service");
 check(!memcmp(alias,std::vector<u8>(4096,0x3c).data(),4096),"download alias image before publication");check(!lift_pause_resume(generation,&report),"resume");
 await([]{return written.load()==4;});done=true;guest.join();e.drain();for(unsigned i=0;i<16;i++)expected[0x54+i]=0xa0+i;
 check(pending==4&&read_ptr==asc.size(),"both queues progress");check(!memcmp(alias,expected.data(),4096),"full alias image and neighbours");
 std::ofstream out("final.bin",std::ios::binary);out.write((char*)alias,4096);out.close();std::ofstream exp("expected.bin",std::ios::binary);exp.write((char*)expected.data(),4096);exp.close();
 printf("T86 PASS mode=%s width=%u dst=%u packets=4 queues=2 download-during-pause=1 guest-resumed=1 pings=2\n",direct?"direct":"renderer",width,dst);Common::Log::Flush();fflush(nullptr);::_exit(0);
 }catch(const std::exception&e){fprintf(stderr,"T86 FAIL %s\n",e.what());::_exit(1);}}
