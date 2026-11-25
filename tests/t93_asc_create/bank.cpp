#include "env_prefix.h"
#include "t8_cp_completion.h"
#include "lift_sync.h"
#include "hle_call.h"
#include "core/debug_state.h"
#include "core/libraries/gnmdriver/gnm_error.h"
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <fstream>
#include "core/libraries/gnmdriver/gnmdriver.h"
static Env*env;static u8*alias;static VAddr index_address;static bool original,hold_entry;
static std::atomic<bool> attempted,entered,release_entry,mapped,zero_observed;
static std::atomic<unsigned> progress,pings;static std::vector<u32> values;
template<class F>void await(F f){auto until=std::chrono::steady_clock::now()+std::chrono::seconds(12);while(!f()){if(std::chrono::steady_clock::now()>=until)throw std::runtime_error("progress timeout");std::this_thread::yield();}}
namespace Vulkan {void t81_before_dma_submit(Scheduler&){} void t85_hold_completion(Scheduler&) {}}
extern "C" int t65_without_ack(){return 0;}
extern "C" void t65_copy_begin_hook(){check(!lift_sync_depth,"copy service lock");}
extern "C" void t65_copy_end_hook(){}
extern "C" void t65_copy_failed(){std::terminate();}
extern "C" void t37_before_try_write(uint64_t,const void*,uint64_t size){check(lift_pause_copy_allowed(),size==4096?"download admission":"publication admission");}
extern "C" void t37_after_try_write(uint64_t){}
extern "C" void t85_publication_gate(){}
extern "C" void t85_completion_ready(const char*){}
extern "C" void t85_completion_written(const char*,uint64_t,uint32_t){}
extern "C" void t85_signal(uint64_t,uint32_t){}
extern "C" void t86_write_pending(uint64_t,uint32_t){}
extern "C" void t86_write_publication(uint64_t,uint32_t){}
extern "C" void t86_write_done(uint64_t,uint32_t){}
extern "C" void t93_zero_written(uint64_t a){check(a==index_address&&lift_pause_copy_allowed(),"zero destination/admission");u32 v;memcpy(&v,alias+0x180,4);check(v==0,"initial zero through alias");zero_observed=true;}
extern "C" void t91_read_ptr_pending(uint64_t a,uint32_t){check(a==index_address&&zero_observed&&mapped,"progress before map completion/zero");}
extern "C" void t91_read_ptr_publication(uint64_t,uint32_t){check(lift_pause_copy_allowed(),"progress admission");}
extern "C" void t91_read_ptr_store(uint64_t a,uint32_t v){u32 observed;memcpy(&observed,alias+0x180,4);check(a==index_address&&observed==v,"progress alias");values.push_back(v);}
extern "C" void t91_read_ptr_done(uint64_t,uint32_t){++progress;}
static const char* me1_name_for(uint64_t site){return site==1?"sceGnmMapComputeQueue":"sceGnmDingDong";}
static void lift_hle_enter(){}static void lift_hle_leave(){}
static void host_shim_hit_inner(const void*,uint64_t site,LiftHleCall*call){
 if(site==1){entered=true;if(hold_entry)await([]{return release_entry.load();});auto map=Libraries::GnmDriver::sceGnmMapComputeQueue;call->result.value=map(call->args[5],call->args[4],call->args[3],call->args[2],reinterpret_cast<u32*>(call->args[1]));if(original){u32 v;memcpy(&v,alias+0x180,4);check(v==0,"original zero before leaving HLE");zero_observed=true;}}
 else {auto ding=Libraries::GnmDriver::sceGnmDingDong;ding(call->args[5],call->args[4]);}
}
#include "dispatch_entry.inc"
static int alias_fd(uint64_t address,uint64_t&offset){std::ifstream maps("/proc/self/maps");std::string line;while(std::getline(maps,line)){unsigned long lo,hi,off,inode;unsigned ma,mi;char perms[8];if(sscanf(line.c_str(),"%lx-%lx %7s %lx %x:%x %lu",&lo,&hi,perms,&off,&ma,&mi,&inode)!=7||address<lo||address>=hi)continue;check(perms[3]=='s',"shared mapping");for(int fd=3;fd<1024;fd++){struct stat st{};if(!fstat(fd,&st)&&st.st_ino==inode){offset=off+address-lo;return fcntl(fd,F_DUPFD,3);}}}throw std::runtime_error("alias backing");}


int main(int argc,char**argv){try{
 check(argc==3,"original|fixed active|closed");original=std::string(argv[1])=="original";hold_entry=std::string(argv[2])=="active";env=new Env;auto&e=*env;VAddr base=e.arena_base+0x400000;index_address=base+0x180;VAddr ring=base+0x10000;
 uint64_t off;int fd=alias_fd(base,off);alias=(u8*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,off);check(alias!=MAP_FAILED,"alias mapping");memset(alias,0x22,4096);
 auto hdr=[](AmdGpu::PM4ItOpcode op,u32 count){return std::bit_cast<u32>(AmdGpu::PM4Type3Header(op,count));};std::vector<u32> packets={hdr(AmdGpu::PM4ItOpcode::Nop,0),0,hdr(AmdGpu::PM4ItOpcode::Nop,0),0};memcpy(reinterpret_cast<void*>(ring),packets.data(),packets.size()*4);
 e.on_gpu([&]{auto[b,o]=e.rasterizer->GetBufferCache().ObtainBuffer(base,4096,true);b->Fill(o,4096,0x3c3c3c3c);e.scheduler->Finish();});
 LiftHleCall call{};call.args[5]=0;call.args[4]=0;call.args[3]=ring;call.args[2]=1024;call.args[1]=index_address;
 LiftPauseReport report;uint64_t generation=0;if(!hold_entry){generation=lift_pause_request();check(!lift_pause_wait(generation,1000000000,&report),"closed pause");}
 std::thread mapper([&]{if(hold_entry)lift_pause_guest_begin(7);attempted=true;host_shim_hit(nullptr,1,&call);if(hold_entry)lift_pause_guest_end();mapped=true;});await([]{return attempted.load();});
 if(hold_entry){await([]{return entered.load();});generation=lift_pause_request();check(lift_pause_wait(generation,20000000,&report)==ETIMEDOUT,"active HLE failed to retain admission");check(report.active==1&&std::string(report.first_label)=="sceGnmMapComputeQueue","active HLE diagnostic");release_entry=true;}
 else {await([]{LiftPauseReport r;lift_pause_snapshot(&r);return r.registered&&r.blocked_entries;});check(!entered&&!mapped,"map entered while admission closed");}
 check(!lift_pause_wait(generation,1000000000,&report),"map safe point acknowledgement");e.on_gpu([&]{++pings;e.rasterizer->GetBufferCache().T37Download(base,4096);});e.on_gpu([&]{++pings;});check(!lift_pause_wait_retired(generation,2000000000,&report),"download retired");
 check(!memcmp(alias,std::vector<u8>(4096,0x3c).data(),4096),"first download neighbours");check(!lift_pause_resume(generation,&report),"resume map");await([]{return mapped.load();});mapper.join();check(call.result.value==1&&zero_observed,"real map result and zero");
 auto expected=std::vector<u8>(4096,0x3c);u32 zero=0;memcpy(expected.data()+0x180,&zero,4);
 // A second generation exposes stale GPU bytes after the HLE returns.
 generation=lift_pause_request();check(!lift_pause_wait(generation,1000000000,&report),"second pause");
 LiftHleCall ding{};ding.args[5]=call.result.value;ding.args[4]=packets.size();std::thread submitter([&]{host_shim_hit(nullptr,2,&ding);});
 await([]{LiftPauseReport r;lift_pause_snapshot(&r);return r.registered&&r.blocked_entries;});e.on_gpu([&]{++pings;e.rasterizer->GetBufferCache().T37Download(base,4096);});check(!lift_pause_wait_retired(generation,2000000000,&report),"second download retired");
 bool match=!memcmp(alias,expected.data(),4096);u32 observed;memcpy(&observed,alias+0x180,4);check(progress==0,"first use escaped HLE admission");
 if(original&&(!match)){std::vector<u8> observed_image(alias,alias+4096);check(observed==0x3c3c3c3c,"unexpected original failure");check(!lift_pause_resume(generation,&report),"resume negative");submitter.join();std::ofstream out("observed.bin",std::ios::binary);out.write((char*)observed_image.data(),4096);out.close();printf("T93 NEGATIVE_CONFIRMED mode=%s initial-zero-observed=1 stale-index=0x%08x\n",hold_entry?"active":"closed",observed);fflush(nullptr);::_exit(0);}
 check(match,"zero lost after concurrent download");check(!lift_pause_resume(generation,&report),"resume first use");submitter.join();await([]{return progress.load()==2;});e.drain();check(values==std::vector<u32>({2,2,4,4}),"first advances order");u32 final=4;memcpy(expected.data()+0x180,&final,4);check(!memcmp(alias,expected.data(),4096),"full alias neighbours and first advances");
 std::ofstream out("final.bin",std::ios::binary);out.write((char*)alias,4096);out.close();std::ofstream exp("expected.bin",std::ios::binary);exp.write((char*)expected.data(),4096);exp.close();printf("T93 PASS mode=%s original=%u zero=0 first-advances=2,4 neighbours=4096 pings=%u real-map-dingdong=1\n",hold_entry?"active":"closed",original,pings.load());Common::Log::Flush();fflush(nullptr);::_exit(0);
 }catch(const std::exception&e){fprintf(stderr,"T93 FAIL %s\n",e.what());::_exit(1);}}
