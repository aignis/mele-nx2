#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Link both actual Switch objects. Unexpected non-writer callees are fatal,
 * rather than silently substituting a fake implementation. */
uint8_t *guest;
_Thread_local unsigned lift_sync_depth;
_Thread_local const void *lift_sync_stack[16];
void unexpected(void) { fputs("UNEXPECTED_NON_WRITER_CALLEE\n",stderr); abort(); }
#define STUB(n) void n(void) { unexpected(); }
STUB(lift_gnm_submit_hook)
STUB(lift_pm4_batch_commit_next)
STUB(lift_pm4_batch_discard)
STUB(lift_pm4_batch_prepare)
STUB(lift_service_owner_enter)
STUB(lift_service_owner_leave)
STUB(me1_direct_top)
STUB(me1_equeue_signal_flip)
STUB(me1_heap_top)
STUB(me1_log)
STUB(me1_puts)
STUB(mutexLock)
STUB(mutexUnlock)
STUB(sh)
STUB(__aarch64_read_tp)
extern int me1_gnm_dispatch(const char *,const uint64_t *,uint64_t *);
extern int me1_gnm_packet_dispatch(const char *,const uint64_t *,uint64_t *);
static const char *names[] = {
 "sceGnmDrawIndexAuto", "sceGnmDrawIndex", "sceGnmDrawIndexOffset",
 "sceGnmDrawIndirect", "sceGnmDrawIndexIndirect", "sceGnmSetVsShader",
 "sceGnmUpdateVsShader", "sceGnmSetPsShader350", "sceGnmUpdatePsShader350",
 "sceGnmSetCsShaderWithModifier", "sceGnmDispatchDirect", "sceGnmDispatchIndirect",
 "sceGnmDrawInitDefaultHardwareState350", "sceGnmDrawInitToDefaultContextState400",
 "sceGnmDispatchInitDefaultHardwareState", "sceGnmSetVgtControl", "sceGnmResetVgtControl",
 "sceGnmInsertWaitFlipDone", "sceGnmInsertPushMarker", "sceGnmInsertSetMarker", "sceGnmInsertPopMarker"
};
enum { BYTES=131072 };
static uint8_t seed[BYTES], reference[BYTES], candidate[BYTES];
static uint32_t rng=0x2087;
static uint32_t next(void) { rng^=rng<<13; rng^=rng>>17; rng^=rng<<5; return rng; }
int main(void) {
 const unsigned sizes[]={0,1,3,6,7,9,10,29,40,41,0x100,0x200};
 unsigned cases=0;
 for(unsigned n=0;n<sizeof names/sizeof names[0];++n) {
  unsigned writes=0, handled=0;
  for(unsigned k=0;k<256;++k) {
   for(unsigned j=0;j<BYTES;++j) seed[j]=(uint8_t)next();
   memset(seed+0x8000,0,256); strcpy((char *)seed+0x8000,"marker");
   /* Shader register validity and the stack's seventh argument. */
   memset(seed+0x9000,0,256); memset(seed+0xa000,0,32);
   for(unsigned j=0;j<16;++j) ((uint32_t *)(seed+0x9000))[j]=j*0x10201;
   ((uint32_t *)(seed+0x9000))[1]=0;
   uint64_t a[16]={0}, saved[16];
   a[5]=(k%7==0)?0:0x1000; a[4]=sizes[k%12];
   a[3]=(n>=5 && n<=9)?0x9000:((n==18 || n==19)?0x8000:3);
   a[2]=0; a[7]=0xa000;
   if(n==1) a[2]=0x8000;
   if(n==15) a[3]=16;
   if(k%11==0) a[3]=0;
   if(k%13==0) a[2]=1;
   if(n==5 || n==6) a[2]=(k%13==0)?1:0;
   if(n==18 || n==19) a[4]=8; /* marker("marker") packet size */
   memcpy(saved,a,sizeof a); memcpy(reference,seed,BYTES);memcpy(candidate,seed,BYTES);
   uint64_t r0=0x12345678, r1=r0;
   guest=reference;int h0=me1_gnm_dispatch(names[n],a,&r0);
   guest=candidate;int h1=me1_gnm_packet_dispatch(names[n],a,&r1);
   if(h0!=h1 || r0!=r1 || memcmp(reference,candidate,BYTES) || memcmp(a,saved,sizeof a)) {
    fprintf(stderr,"FAIL %s case=%u handled=%d/%d ret=%llx/%llx\n",names[n],k,h0,h1,(unsigned long long)r0,(unsigned long long)r1);return 1;
   }
   writes+=memcmp(seed,candidate,BYTES)!=0;handled+=h1;cases++;
  }
  if(!writes || handled!=256) {fprintf(stderr,"NO_VALID_WRITE %s writes=%u handled=%u\n",names[n],writes,handled);return 2;}
  printf("PASS %s cases=256 writes=%u\n",names[n],writes);
 }
 printf("PASS_SWITCH_WRITER_EQUIVALENCE cases=%u routes=%zu\n",cases,sizeof names/sizeof names[0]);
 return 0;
}
