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
static Env*env;static vk::Semaphore gate;static u8*alias;static VAddr index_address,payload_address;
static std::atomic<bool> recorded,downloaded,guest_started,done,renderer_bound;
static std::atomic<unsigned> pending,completed,stores,pings,operation_done;
static std::vector<u32> deltas,values;static bool retained_case,split_case;
template<class F>void await(F f){auto until=std::chrono::steady_clock::now()+std::chrono::seconds(12);while(!f()){if(std::chrono::steady_clock::now()>=until){fprintf(stderr,"timeout pending=%u completed=%u stores=%u op=%u\n",pending.load(),completed.load(),stores.load(),operation_done.load());throw std::runtime_error("progress timeout");}std::this_thread::yield();}}
namespace Vulkan {void t81_before_dma_submit(Scheduler&){} void t85_hold_completion(Scheduler&s){SubmitInfo info{};info.AddWait(gate,1);s.Flush(info);recorded=true;}}
extern "C" int t65_without_ack(){return 0;}
extern "C" void t65_copy_begin_hook(){check(!lift_sync_depth,"copy service lock");}
extern "C" void t65_copy_end_hook(){downloaded=true;}
extern "C" void t65_copy_failed(){std::terminate();}
extern "C" void t37_before_try_write(uint64_t,const void*,uint64_t size){if(size==4096)check(lift_pause_copy_allowed(),"copy before ack");else {LiftPauseReport r;lift_pause_snapshot(&r);check(lift_pause_copy_allowed()||(!r.generation&&r.active),"publication without admission");}}
extern "C" void t37_after_try_write(uint64_t){}
static void admission(){if(renderer_bound){check(lift_pause_copy_allowed(),"generation publication");auto token=lift_pause_writer_register(99,"competing writer");check(!lift_pause_writer_try_enter(token),"competitor entered");lift_pause_writer_unregister(token);}else{LiftPauseReport r;lift_pause_snapshot(&r);check(!r.generation&&r.active,"direct admission");}}
extern "C" void t85_publication_gate(){admission();}
extern "C" void t85_completion_ready(const char*){}
extern "C" void t85_completion_written(const char*,uint64_t,uint32_t){operation_done=true;}
extern "C" void t85_signal(uint64_t,uint32_t){}
extern "C" void t86_write_pending(uint64_t,uint32_t){}
extern "C" void t86_write_publication(uint64_t,uint32_t){admission();}
extern "C" void t86_write_done(uint64_t,uint32_t){operation_done=true;}
extern "C" void t91_read_ptr_pending(uint64_t a,uint32_t delta){check(a==index_address,"guest index destination");if(retained_case||(split_case&&pending.load()==1))check(operation_done==1,"read_ptr published before packet completion");deltas.push_back(delta);++pending;}
extern "C" void t91_read_ptr_publication(uint64_t a,uint32_t){check(a==index_address,"guest publication destination");admission();}
extern "C" void t91_read_ptr_store(uint64_t a,uint32_t value){check(a==index_address,"store address");u32 observed;memcpy(&observed,alias+0x180,4);check(observed==value,"store through physical alias");values.push_back(value);++stores;}
extern "C" void t91_read_ptr_done(uint64_t,uint32_t){++completed;}
static int alias_fd(uint64_t address,uint64_t&offset){std::ifstream maps("/proc/self/maps");std::string line;while(std::getline(maps,line)){unsigned long lo,hi,off,inode;unsigned ma,mi;char perms[8];if(sscanf(line.c_str(),"%lx-%lx %7s %lx %x:%x %lu",&lo,&hi,perms,&off,&ma,&mi,&inode)!=7||address<lo||address>=hi)continue;check(perms[3]=='s',"shared mapping");for(int fd=3;fd<1024;fd++){struct stat st{};if(!fstat(fd,&st)&&st.st_ino==inode){offset=off+address-lo;return fcntl(fd,F_DUPFD,3);}}}throw std::runtime_error("alias backing");}

int main(int argc,char**argv){try{
 check(argc==3,"mode case");bool direct=std::string(argv[1])=="direct";std::string kind=argv[2];retained_case=kind=="retained";split_case=kind=="split";env=new Env;auto&e=*env;VAddr base=e.arena_base+0x400000;index_address=base+0x180;payload_address=base+0x800;const u32 seed=1023;
 uint64_t off;int fd=alias_fd(base,off);alias=(u8*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,off);check(alias!=MAP_FAILED,"alias mapping");memset(alias,0x22,4096);memcpy(alias+0x180,&seed,4);
 void*code=mmap((void*)0x110000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);check(code==(void*)0x110000,"store PC");const std::array<u8,7> instruction{0xc5,0xf8,0x11,0x44,0x2f,0x14,0xc3};memcpy((u8*)code+0x912,instruction.data(),7);check(!mprotect(code,4096,PROT_READ|PROT_EXEC),"RX");
 auto dev=e.instance->GetDevice();vk::SemaphoreTypeCreateInfo type{.semaphoreType=vk::SemaphoreType::eTimeline,.initialValue=0};auto created=dev.createSemaphore(vk::SemaphoreCreateInfo{.pNext=&type});check(created.result==vk::Result::eSuccess,"timeline");gate=created.value;
 e.on_gpu([&]{auto&bc=e.rasterizer->GetBufferCache();auto[b,o]=bc.ObtainBuffer(base,4096,true);b->Fill(o,4096,0x3c3c3c3c);b->Fill(o+0x180,4,seed);e.scheduler->Finish();AmdGpu::Liverpool::AscQueueInfo q{};q.read_addr=reinterpret_cast<u32*>(index_address);q.ring_size_dw=1024;q.pipe_id=0;auto id=e.gpu->asc_queues.insert(q);check(id.index==0,"ASC slot");if(direct)e.gpu->BindRasterizer(nullptr);});renderer_bound=!direct;
 std::thread guest([&]{lift_pause_guest_begin(7);guest_started=true;while(!done){lift_pause_runtime_poll();std::this_thread::yield();}std::array<u8,16> value;for(unsigned i=0;i<16;i++)value[i]=0xa0+i;t37_execute_guest_store(alias,0x40,value.data());lift_pause_guest_end();});await([]{return guest_started.load();});
 auto hdr=[](AmdGpu::PM4ItOpcode op,u32 count){return std::bit_cast<u32>(AmdGpu::PM4Type3Header(op,count));};std::vector<u32> packet,second;std::vector<u32> expected_deltas;
 if(kind=="split"){packet={hdr(AmdGpu::PM4ItOpcode::WriteData,3),5u<<8,u32(payload_address)};second={u32(payload_address>>32),0x12345678};expected_deltas={3,2};}
 else if(kind=="padding"){packet={0x80000000,hdr(AmdGpu::PM4ItOpcode::Nop,0),0};expected_deltas={1,2};}
 else if(kind=="retained"){check(!direct,"GPU retention requires renderer");packet={hdr(AmdGpu::PM4ItOpcode::ReleaseMem,5),0,(u32(AmdGpu::DataSelect::Data32Low)<<29),u32(payload_address),u32(payload_address>>32),0x12345678,0};expected_deltas={7};}
 else {packet={hdr(AmdGpu::PM4ItOpcode::Nop,0),0,hdr(AmdGpu::PM4ItOpcode::Nop,0),0};expected_deltas={2,2};}
 LiftPauseReport report;uint64_t generation;
 if(kind=="retained"){e.gpu->SubmitAsc(1,packet);await([]{return recorded.load();});check(pending==0&&operation_done==0,"index advanced before retained operation");generation=lift_pause_request();check(!lift_pause_wait(generation,1000000000,&report),"retained pause");}
 else {generation=lift_pause_request();check(!lift_pause_wait(generation,1000000000,&report),"pause");e.gpu->SubmitAsc(1,packet);await([]{return pending.load()==1;});}
 e.on_gpu([&]{++pings;e.rasterizer->GetBufferCache().T37Download(base,4096);});e.on_gpu([&]{++pings;});if(kind=="retained"){check(!completed&&!stores&&!operation_done,"index before GPU release");check(dev.signalSemaphore(vk::SemaphoreSignalInfo{.semaphore=gate,.value=1})==vk::Result::eSuccess,"release GPU");}check(!lift_pause_wait_retired(generation,2000000000,&report),"download retired");await([]{return downloaded.load();});
 auto expected=std::vector<u8>(4096,0x3c);memcpy(expected.data()+0x180,&seed,4);check(!memcmp(alias,expected.data(),4096),"index and neighbours while paused");check(!completed&&!stores&&pings==2,"publication escaped pause or CP blocked");
 if(kind=="retained")check(!completed&&!stores&&!operation_done,"operation/index escaped admission");
 check(!lift_pause_resume(generation,&report),"resume");await([&]{return completed.load()==(kind=="split"?1:expected_deltas.size());});
 if(kind=="split"){u32 v;memcpy(&v,alias+0x180,4);check(v==2&&!operation_done,"fragment progress before full packet");e.drain();e.gpu->SubmitAsc(1,second);await([]{return completed.load()==2;});}
 done=true;guest.join();e.drain();check(deltas==expected_deltas,"consumption order/deltas");std::vector<u32> expected_values;u32 index=seed;for(auto delta:expected_deltas){index+=delta;expected_values.push_back(index);index%=1024;expected_values.push_back(index);}check(values==expected_values&&stores==expected_values.size(),"original add then modulo stores");
 memcpy(expected.data()+0x180,&index,4);if(kind=="retained"||kind=="split"){check(operation_done,"operation before index completion");u32 literal=0x12345678;memcpy(expected.data()+0x800,&literal,4);}for(unsigned i=0;i<16;i++)expected[0x54+i]=0xa0+i;check(!memcmp(alias,expected.data(),4096),"full final alias image");
 std::ofstream out("final.bin",std::ios::binary);out.write((char*)alias,4096);out.close();std::ofstream exp("expected.bin",std::ios::binary);exp.write((char*)expected.data(),4096);exp.close();std::ofstream trace("progress.json");trace<<"{\"seed\":"<<seed<<",\"final\":"<<index<<",\"stores\":[";for(size_t i=0;i<values.size();i++)trace<<(i?",":"")<<values[i];trace<<"]}";trace.close();
 printf("T91 PASS mode=%s case=%s guest-index-alias=1 full-bytes=4096 download-during-pause=1 original-stores=%u guest-resumed=1\n",direct?"direct":"renderer",kind.c_str(),stores.load());Common::Log::Flush();fflush(nullptr);::_exit(0);
 }catch(const std::exception&e){fprintf(stderr,"T91 FAIL %s\n",e.what());::_exit(1);}}
