#include "lift_session.h"
#include "lift_audio_diag.h"
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
extern void lift_audio_session_sample(uint64_t, int);
static uint64_t now;
void lift_sampler_stop(void) { lift_audio_session_sample(now, 1); }
int main(int argc,char **argv) {
 assert(argc==4); assert(lift_session_start(argv[1],"0123456789abcdef0123456789abcdef",1,2));
 assert(lift_session_attach_path(argv[2]));
 lift_audio_diag_open(0,3,48000,256,1); lift_audio_diag_add(0,AD_OUTPUT,7);
 lift_audio_session_sample(0,0); lift_audio_session_sample(4999,0);
 if (!strcmp(argv[3],"limit")) { for (unsigned i=1;i<4000;i++) { now=(uint64_t)i*5000; lift_audio_session_sample(now,0); } }
 else { now=5000; lift_audio_session_sample(now,0); }
 if (!strcmp(argv[3],"incomplete")) _exit(0);
 return 0;
}
