
#include <assert.h>
#include "../../runtime/switch/source/lift_videocore_bridge.c"
int lift_vc_init(void*a,uint32_t b,uint32_t c,void*d,size_t e){return 0;}
int lift_vc_submit_gfx(const LiftVcSpan*a,uint32_t b,const LiftVcSpan*c,uint32_t d){return 0;}
int lift_vc_present(uint32_t a,uint64_t b){return 0;}
void lift_vc_shutdown(void){}
int main(void){
 uint64_t args[16]={0};
 pthread_mutex_lock(&bridge_lock);
 __atomic_store_n(&lift_vc_active,0,__ATOMIC_RELEASE);
 assert(lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",args,0,0)==0);
 __atomic_store_n(&lift_vc_active,1,__ATOMIC_RELEASE);
 assert(lift_vc_bridge_capture_submit("sceKernelGettimeofday",args,0,0)==0);
 assert(lift_vc_bridge_capture_submit(0,args,0,0)==-1);
 pthread_mutex_unlock(&bridge_lock);
 assert(lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",args,0,0)==-1);
 puts("BRIDGE_FILTER PASS: inactive/unrelated bypass held lock; matched still validates");
}
