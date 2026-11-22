/* Whole ME1 function differential, reusing native_win.c's SysV/VirtualAlloc pattern
 * and the real runtime call_guest_cb bridge. This is a regression fixture, not HLE. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <windows.h>
#define SYSV __attribute__((sysv_abi))
#else
#define SYSV
#ifdef __SWITCH__
#include <switch.h>
#endif
#endif
#define ARENA (64u<<20)
#define STREAM 0x3000000u
#define CTX 0x3001000u
#define WIDTHS 0x3002000u
#define OUTPUT 0x3003000u
#define STACK 0x3ff0000u
#define TRIALS 32
struct Stream {uint64_t start,end;uint32_t bits,pad;};
struct Result {uint64_t consumed;uint32_t bits,ret;uint8_t output[192];};
#ifndef _WIN32
extern void _fn_0xb9c30(void);
extern uint64_t probe_call8(void*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern void probe_guest_shim(void);
extern uint64_t probe_seen_sp,probe_seen_float;
extern uint64_t shim_args[],shim_ret,shim_fret_set,shim_fret_bits;
void host_shim_hit(const void* fn,uint64_t site) {
 if((uintptr_t)fn!=1||site!=0x1234||shim_args[18]!=0x44000)exit(80);
 shim_ret=0x12345678;shim_fret_set=1;double f=3.25;memcpy(&shim_fret_bits,&f,8);
 __asm__ volatile("mov x8,#99\nmov x9,#98":::"x8","x9");
}
__attribute__((noreturn)) void unexpected_cpu_unsupported(uint64_t site,uint64_t fn,const char* message){
 (void)message;fprintf(stderr,"CONTROL_UNSUPPORTED site=0x%llx function=0x%llx\n",(unsigned long long)site,(unsigned long long)fn);exit(83);
}
__attribute__((noreturn)) void unexpected(void){fputs("UNEXPECTED_CHUNK_DEPENDENCY\n",stderr);exit(81);}
#endif
static uint32_t rng(uint32_t* state){*state=*state*1664525u+1013904223u;return *state;}
int main(int argc,char** argv) {
#ifdef __SWITCH__
 fsdevMountSdmc();
 if(!freopen("sdmc:/cpu-chunk.txt","w",stdout))return 10;
 setvbuf(stdout,NULL,_IONBF,0);
 char* fixed[]={"cpu-chunk","sdmc:/guest_image.bin","sdmc:/arm.bin"};argv=fixed;argc=3;
#endif
 if(argc!=3)return 2;
#ifdef _WIN32
 uint8_t* base=VirtualAlloc(NULL,ARENA,MEM_COMMIT|MEM_RESERVE,PAGE_EXECUTE_READWRITE);
#else
 uint8_t* base=calloc(1,ARENA);
#endif
 if(!base)return 3;
 FILE* f=fopen(argv[1],"rb");if(!f)return 4;size_t n=fread(base,1,ARENA,f);fclose(f);
 const uint8_t entry[]={0x55,0x48,0x89,0xe5,0x41,0x57,0x41,0x56};
 if(n<0x1d10000||memcmp(base+0xb9c30,entry,sizeof entry))return 5;
#ifndef _WIN32
 uint64_t result=probe_call8(probe_guest_shim,(uintptr_t)base,0x44000,STACK,0,0,0,0);
 double expected=3.25;uint64_t bits;memcpy(&bits,&expected,8);
 if(result!=0x12345678||probe_seen_sp!=STACK-8||probe_seen_float!=bits||shim_args[19]!=(uintptr_t)base)return 82;
 puts("RUNTIME_CALLBACK_SHIM_PASS RSP=one_pop FS=preserved base=preserved integer=match float=match");
#endif
 FILE* out=fopen(argv[2],"wb");if(!out)return 6;
 for(unsigned trial=0;trial<TRIALS;++trial) {
  uint32_t state=0x12345678u+trial;const unsigned count=(trial%5)*8;
  for(unsigned i=0;i<1024;++i)base[STREAM+i]=(uint8_t)(rng(&state)>>16);
  for(unsigned i=0;i<80;++i)base[WIDTHS+i]=(uint8_t)((rng(&state)>>24)%13);
  memset(base+OUTPUT,0xa5,192);
  struct Stream* s=(void*)(base+CTX);s->bits=trial%8;s->pad=0;
#ifdef _WIN32
  s->start=(uintptr_t)(base+STREAM);s->end=s->start+1024;
  typedef uint64_t(SYSV *Fn)(void*,void*,void*,unsigned);
  uint64_t ret=((Fn)(base+0xb9c30))(base+OUTPUT,s,base+WIDTHS,count);
  uint64_t consumed=s->start-(uintptr_t)(base+STREAM);
#else
  s->start=STREAM;s->end=STREAM+1024;
  uint64_t ret=probe_call8(_fn_0xb9c30,(uintptr_t)base,0,STACK,OUTPUT,CTX,WIDTHS,count);
  uint64_t consumed=s->start-STREAM;
#endif
  struct Result r={0};r.consumed=consumed;r.bits=s->bits;r.ret=ret&255;memcpy(r.output,base+OUTPUT,192);
  if(consumed>1024||r.bits>7)return 7;
  if(fwrite(&r,1,sizeof r,out)!=sizeof r)return 8;
 }
 if(fclose(out))return 9;
 puts("WHOLE_FUNCTION_EXECUTED cases=32 entry=b9c30 original_code=1 VPMULHUW_path=positive_counts callbacks=runtime");return 0;
}
