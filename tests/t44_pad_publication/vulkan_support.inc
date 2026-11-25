
#include "lift_hle_io.h"
#include "lift_sync.h"
extern "C" {
uint64_t __real_lift_vc_memory_write_acquire(uint64_t,uint64_t);
void __real_lift_vc_memory_write_release(uint64_t);
}
static thread_local bool pad_writer;
static unsigned pad_acquires,pad_releases,pad_samples;
static uint64_t pad_clock(){return 0x123456789abcULL;}
static int pad_sample(Me1PadSample*s){
 check(lift_sync_depth==1,"sample must stay under IO4");++pad_samples;me1_pad_neutral(s);
 s->buttons=0x4010;s->lx=10;s->ly=200;s->rx=0x40;s->ry=0xc0;s->l2=0x55;s->r2=0x66;
 s->orientation[0]=0.25f;s->orientation[3]=0.5f;s->acceleration[0]=1.5f;s->angular_velocity[2]=-2.5f;
 s->touch_num=1;s->touch[0].x=960;s->touch[0].y=475;s->touch[0].id=7;return 1;
}
static std::vector<u8> expected_pad(){
 std::vector<u8> p(120,0);auto put=[&](size_t off,const auto& value){std::memcpy(p.data()+off,&value,sizeof value);};
 put(0,u32(0x4010));p[4]=10;p[5]=200;p[6]=0x40;p[7]=0xc0;p[8]=0x55;p[9]=0x66;
 put(12,0.25f);put(24,0.5f);put(28,1.5f);put(32,9.81f);put(48,-2.5f);p[52]=1;
 put(60,uint16_t(960));put(62,uint16_t(475));p[64]=7;p[76]=p[104]=1;put(80,pad_clock());return p;
}
extern "C" uint64_t __wrap_lift_vc_memory_write_acquire(uint64_t address,uint64_t size){
 if(pad_writer){check(!lift_sync_depth,"write lease acquired under IO4/service lock");check(address==state.store&&size==120,"HLE normalized address/full 120-byte span mismatch");++pad_acquires;state.attempted.store(true,std::memory_order_release);}
 return __real_lift_vc_memory_write_acquire(address,size);
}
extern "C" void __wrap_lift_vc_memory_write_release(uint64_t token){
 if(pad_writer){check(!lift_sync_depth,"write lease released under IO4/service lock");++pad_releases;}
 __real_lift_vc_memory_write_release(token);
}
static void io4_probe(){
 std::atomic<bool> done{};std::jthread observer([&]{me1_io_set_time_us(pad_clock);done.store(true,std::memory_order_release);});
 await([&]{return done.load(std::memory_order_acquire);},"IO4 is held by writer blocked on readback");observer.join();
 std::fprintf(stderr,"T44_IO4_PROGRESS while_writer_waiting=1\n");
}
static std::array<uint8_t*,2> pad_aliases(const T40Backing& backing,uint64_t bytes){
 std::array<uint8_t*,2> arenas{};
 for(auto& base:arenas){
  void* a=mmap(nullptr,0x100000000ULL,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);check(a!=MAP_FAILED,"reserve full guest arena");base=static_cast<uint8_t*>(a);
  check(mmap(base+state.begin,bytes,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,backing.fd,backing.offset)==base+state.begin,"map guest resource alias");
 }
 return arenas;
}
