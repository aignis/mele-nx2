#include "guest_context.h"
#include "boundary_diag.h"
#include <pthread.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
static unsigned done;static unsigned long samples;
extern void stress_publish(uint64_t);
static void *worker(void *arg){
 LiftGuestContext ctx;lift_guest_context_reset(&ctx);lift_guest_context_activate(&ctx);
 for(unsigned i=0;i<20000;i++)stress_publish((uintptr_t)arg*100000+i);
 __atomic_add_fetch(&done,1,__ATOMIC_RELEASE);return NULL;
}
int main(int argc,char **argv){
 if(argc>1){
  assert(!lift_boundary_stalled(100,0));assert(!lift_boundary_stalled(20099,0));
  if(atoi(argv[1])){assert(!lift_boundary_stalled(20100,1));assert(!lift_boundary_stalled(40099,1));assert(lift_boundary_stalled(40100,1));}
  else assert(lift_boundary_stalled(20100,0));
  assert(!lift_boundary_stalled(999999,1));puts("WATCHDOG_PASS");return 0;
 }
 pthread_t threads[4];for(unsigned i=0;i<4;i++)assert(!pthread_create(&threads[i],NULL,worker,(void*)(uintptr_t)(i+1)));
 while(__atomic_load_n(&done,__ATOMIC_ACQUIRE)<4){
  for(unsigned i=0;i<64;i++){
   LiftBoundary b;if(!lift_boundary_snapshot(i,&b))continue;
   assert(!(b.seq&1)&&b.tag==55&&b.context==b.x18&&b.context);
   assert(b.gfs==(b.gsp^0xff)&&b.base==b.gsp+123&&b.pc&&b.lr&&b.tp);samples++;
  }
 }
 for(unsigned i=0;i<4;i++)assert(!pthread_join(threads[i],NULL));
 assert(lift_boundary_next==4&&samples);
 LiftBoundary b;assert(!lift_boundary_snapshot(64,&b));
 uint64_t seq=lift_boundary_records[0].seq;__atomic_store_n(&lift_boundary_records[0].seq,seq|1,__ATOMIC_RELEASE);
 assert(!lift_boundary_snapshot(0,&b));__atomic_store_n(&lift_boundary_records[0].seq,seq,__ATOMIC_RELEASE);
 printf("STRESS_PASS publications=80000 threads=4 coherent_samples=%lu odd_busy_rejected=1\n",samples);
}
