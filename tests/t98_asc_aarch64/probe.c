#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "hle_call.h"
#include "lift_videocore_abi.h"
#include "lift_guest_arena.h"
extern int me1_current_slot(void);
void __real_host_shim_hit(const void*,uint64_t,LiftHleCall*);
volatile uint64_t t98_map_guest_rax=UINT64_MAX,t98_map_guest_returns;
static unsigned maps,dings,backend_maps,backend_dings;static uint64_t noted_returns,last_index;
static _Thread_local const uint64_t* current_args;static _Thread_local int current_game;
static uint64_t now_us(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000+t.tv_nsec/1000;}
static int valid(uint64_t a,uint64_t n){return a&&a<=LIFT_GUEST_SIZE&&n<=LIFT_GUEST_SIZE-a;}
static uint32_t index_at(uint64_t a){uint32_t v=0xbadbad00;if(valid(a,4))memcpy(&v,guest+a,4);return v;}
static int map_site(uint64_t s){return s==0x1cf6ec0||s==0x1cf6ed0;}
static int ding_site(uint64_t s){return s==0x1cf6d50||s==0x1cf6d60;}
#define CHECK(x) do{if(!(x)){dprintf(1,"T98_PROBE_FAIL line=%d\n",__LINE__);_exit(98);}}while(0)
void __wrap_host_shim_hit(const void*shim,uint64_t site,LiftHleCall*call){
 if(t98_map_guest_returns!=noted_returns){noted_returns=t98_map_guest_returns;dprintf(1,"T98_GAME_RETURN count=%llu guest_rax=%llu next_site=0x%llx slot=%d index_addr=0x%llx index=%u\n",(unsigned long long)noted_returns,(unsigned long long)t98_map_guest_rax,(unsigned long long)site,me1_current_slot(),(unsigned long long)last_index,index_at(last_index));}
 if(!map_site(site)&&!ding_site(site)){__real_host_shim_hit(shim,site,call);return;}
 uint64_t*raw=(uint64_t*)((uint8_t*)call+HLE_BRIDGE_SIZE);CHECK(raw[5]==UINT64_C(0x544d523854499831)&&raw[4]==site);CHECK(raw[2]==call->args[10]&&raw[3]==(uint64_t)(uintptr_t)shim);
 uint64_t caller=0;if(valid(call->args[7],8))memcpy(&caller,guest+call->args[7],8);
 const uint64_t*previous=current_args;int previous_game=current_game;current_args=call->args;current_game=1;
 if(map_site(site)){++maps;last_index=raw[2];dprintf(1,"T98_MAP_ENTER source=game mono_us=%llu site=0x%llx caller=0x%llx slot=%d raw_r8=0x%llx frame_r8=0x%llx rbx=0x%llx pipe=%llu queue=%llu ring=0x%llx dwords=%llu before=0x%x\n",(unsigned long long)now_us(),(unsigned long long)site,(unsigned long long)caller,me1_current_slot(),(unsigned long long)raw[2],(unsigned long long)call->args[10],(unsigned long long)call->args[1],(unsigned long long)call->args[5],(unsigned long long)call->args[4],(unsigned long long)call->args[3],(unsigned long long)call->args[2],index_at(raw[2]));}
 else {++dings;dprintf(1,"T98_DING_ENTER source=game mono_us=%llu site=0x%llx caller=0x%llx slot=%d id=%llu offset=%llu\n",(unsigned long long)now_us(),(unsigned long long)site,(unsigned long long)caller,me1_current_slot(),(unsigned long long)call->args[5],(unsigned long long)call->args[4]);}
 __real_host_shim_hit(shim,site,call);
 if(map_site(site))dprintf(1,"T98_MAP_FRAME_RETURN source=game ret=%lld index_addr=0x%llx after=0x%x backend_maps=%u\n",(long long)call->result.value,(unsigned long long)raw[2],index_at(raw[2]),backend_maps);
 else dprintf(1,"T98_DING_RETURN source=game ret=%lld backend_dings=%u\n",(long long)call->result.value,backend_dings);
 current_args=previous;current_game=previous_game;
}
/* Diagnostic transport endpoint only. No GPU, no CP packet execution, no
 * manufactured DingDong or read_ptr progress. The PC T95 test covers Vulkan. */
static struct {uint64_t ring,index;uint32_t dwords;} queues[64];static unsigned count;
int lift_vc_compute_call(uint32_t op,const uint64_t p[6],uint64_t*result){
 CHECK(current_game&&current_args);
 for(unsigned i=0;i<6;i++){unsigned slots[]={5,4,3,2,10,11};CHECK(p[i]==current_args[slots[i]]);}
 if(op==0||op==2){CHECK(p[0]<8&&p[1]<8&&p[3]&&!(p[3]&(p[3]-1))&&!(p[2]&255)&&!(p[4]&3)&&valid(p[2],p[3]*4)&&valid(p[4],4)&&count<64);unsigned id=++count;queues[id-1]=(typeof(queues[0])){p[2],p[4],p[3]};uint32_t before=index_at(p[4]),zero=0;memcpy(guest+p[4],&zero,4);*result=id;++backend_maps;dprintf(1,"T98_DIAGNOSTIC_MAP backend=VC_MOCK_ASC_DIAGNOSTIC source=game id=%u index_addr=0x%llx before=0x%x after=%u raw_r8_verified=1 gpu=0 cp_execution=0\n",id,(unsigned long long)p[4],before,index_at(p[4]));}
 else {CHECK(p[0]>0&&p[0]<=count);++backend_dings;uint32_t header=0;memcpy(&header,guest+queues[p[0]-1].ring,4);*result=0;dprintf(1,"T98_DIAGNOSTIC_DING backend=VC_MOCK_ASC_DIAGNOSTIC source=game id=%llu offset=%llu first_header=0x%x index=%u gpu=0 cp_execution=0\n",(unsigned long long)p[0],(unsigned long long)p[1],header,index_at(queues[p[0]-1].index));}
 return 0;
}
__attribute__((constructor)) static void config(void){dprintf(1,"T98_CONFIG backend_gfx=VC_MOCK backend_compute=%s synthetic_submits=0 entry=_fn_0x80 real_corpus=466 raw_r8_wrapper=1\n",getenv("T98_ASC_ACTIVE")?"VC_MOCK_ASC_DIAGNOSTIC":"UNHANDLED_ORIGINAL");}
