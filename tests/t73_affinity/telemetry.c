#define main t61_policy_model_main
#include "policy.c"
#undef main
#include "lift_session.h"
#include "lift_vc_profile.h"
#include <string.h>
extern void lift_profile_integration_register(void);
int lift_vc_profile_snapshot(LiftVcProfile*out){memset(out,0,sizeof *out);out->frames=100;return 1;}
int lift_vc_profile_error_snapshot(LiftVcProfileError*out){memset(out,0,sizeof *out);return 0;}
int lift_vc_shutdown_snapshot(LiftVcShutdownStatus*out){memset(out,0,sizeof *out);return 0;}
void lift_vc_bridge_profile_snapshot(LiftVcBridgeProfile*out){memset(out,0,sizeof *out);}
void lift_vc_shutdown_set_fatal_sink(LiftVcShutdownFatalSink sink,void*ctx){(void)sink;(void)ctx;}
void lift_profile_final(void){(void)lift_profile_sample(3000,1);}
int main(int argc,char**argv){
 assert(argc==3);int unavailable=!strcmp(argv[2],"unavailable");
 assert(lift_session_start("session.partial","0123456789abcdef0123456789abcdef",0x1111,0x2222));
 assert(lift_session_attach_path(argv[1]));lift_profile_integration_register();
 for(int role=0;role<LIFT_2C0_ROLES;role++){
  reset(unavailable?3:0x3f);armed=1;
  if(!setjmp(trap)){lift_2c0_bind_role((Lift2c0Role)role);if(unavailable)assert(0);}
  else{assert(unavailable);/* Guest denial marks unavailable in its persisted record. */break;}
  armed=0;
 }
 if(!unavailable){assert(lift_2c0_profile_available()==1);assert(lift_profile_sample(1000,0));assert(lift_profile_sample(2000,0));}
 else puts("T73_PROFILE_UNAVAILABLE_PERSISTED");
 lift_session_end();assert(!lift_profile_write_failed());return 0;
}
