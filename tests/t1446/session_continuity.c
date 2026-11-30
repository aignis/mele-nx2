#include "lift_session.h"
#include "lift_terminal_runtime.h"
#include <assert.h>
#include <string.h>
#include <unistd.h>
int main(int argc,char **argv){assert(argc==2);assert(lift_session_reserve(argv[1],"0123456789abcdef0123456789abcdef",1,2));char path[512];assert(lift_session_path(path,sizeof path,"terminal.log"));assert(lift_terminal_init(path,lift_session_build(),lift_session_run()));assert(lift_session_path(path,sizeof path,"t8-telemetry.log"));assert(lift_session_attach_path(path));assert(lift_terminal_start_heartbeat());
 char buf[8192];memset(buf,'P',sizeof buf);buf[sizeof buf-1]='\n';int truncated=0;for(int i=0;i<50;i++)if(!lift_session_append_profile(buf,sizeof buf,0))truncated=1;assert(truncated);
 lift_terminal_record("after_real_PROFILE_TRUNCATED",NULL,0);for(int i=0;i<400;i++)lift_terminal_record("uncapped_after_profile",buf,sizeof buf);
 assert(lift_session_append_audio("AUDIO_AFTER_PROFILE_TRUNCATED\n",30,0));sleep(2);lift_terminal_stop_heartbeat();lift_terminal_record("continuity_complete",NULL,0);lift_session_end();return 0;}
