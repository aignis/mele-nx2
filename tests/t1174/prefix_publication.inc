#include <pthread.h>
#include <time.h>
static unsigned char*shared_arena;static unsigned shared_object,reference_model;
constexpr unsigned PUBLICATIONS=2000;
static uint64_t mono(){timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static uint32_t flag_read(unsigned a){uint32_t v;asm volatile("ldr %w0,[%1]\ndmb ishld":"=r"(v):"r"(shared_arena+a):"memory");return v;}
static void flag_write(unsigned a,uint32_t v){asm volatile("dmb ish\nstr %w0,[%1]"::"r"(v),"r"(shared_arena+a):"memory");}
static void payload64(unsigned a,uint64_t v){asm volatile("dmb ish\nstr %0,[%1]"::"r"(v),"r"(shared_arena+a):"memory");}
static void waitfor(unsigned addr,unsigned expected){uint64_t deadline=mono()+20000000000ull;unsigned spins=0;while(flag_read(addr)!=expected){if((++spins&4095)==0&&mono()>deadline)bad("publication_timeout",expected);}}
static uint64_t value64(unsigned seq){return 0xaaaaaaaa55555555ull^(uint64_t(seq)*0x1020304050607ull);}
static uint32_t value32(unsigned seq){return seq*2654435761u;}
static void*writer(void*){
 for(unsigned seq=1;seq<=PUBLICATIONS;seq++){
  waitfor(0,seq-1);payload64(shared_object+8,value32(seq));payload64(shared_object+16,value64(seq));payload64(shared_object+24,6144);flag_write(64,seq);
 }
 return nullptr;
}
static void*reader(void*){
 for(unsigned seq=1;seq<=PUBLICATIONS;seq++){
  waitfor(64,seq);alignas(16)uint64_t state[96]={};unsigned char ctx[160];memset(ctx,0x5a,sizeof ctx);
  state[10]=5120;state[21]=1;state[23]=0xaaaaaaaa00000000ull;state[24]=shared_object;state[26]=7168;state[28]=(uintptr_t)shared_arena;state[31]=0xf0000000;
  (reference_model?t1111_f_arm_core:t1111_f_cpp_arm_core)(state,ctx);
  uint32_t got=flag_read(6144),expected=(uint32_t(value64(seq))-value32(seq))>>2;
  if(state[15]!=value64(seq)||state[25]!=value32(seq)||state[9]!=6144||got!=expected)bad("publication_payload",seq);
  flag_write(0,seq);
 }
 return nullptr;
}
int main(int argc,char**argv){
 if(argc!=2)return 2;lift_cpp_access_mode=strtoul(argv[1],nullptr,10);if(lift_cpp_access_mode>2)return 2;
 printf("CONFIG publication mode=%u rcpc=%u frozen_before_threads=1 writer=volatile_64_release flag=32_DMB\n",lift_cpp_access_mode,lift_cpp_rcpc_available);
 shared_arena=arena();const unsigned objects[]={512,513,519,520,524,525,527,568,569,572,573,575,4080,4081,4087,4090,4093,4095};unsigned handoffs=0;
 for(reference_model=0;reference_model<2;reference_model++)for(unsigned p:objects){
  memset(shared_arena,0,ARENA);shared_object=p;pthread_t a,b;if(pthread_create(&a,nullptr,writer,nullptr)||pthread_create(&b,nullptr,reader,nullptr))bad("pthread_create",p);
  if(pthread_join(a,nullptr)||pthread_join(b,nullptr))bad("pthread_join",p);handoffs+=PUBLICATIONS;
 }
 printf("PUBLICATION PASS handoffs=%u models=2 offsets=18 payload_width=64 aliasing=guest_object live_race=ordered_handshake unaligned_atomicity=NOT_CLAIMED hardware=QEMU\n",handoffs);return 0;
}
