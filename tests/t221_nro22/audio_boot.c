#include "lift_session.h"
#include "lift_audio_diag.h"
#include <assert.h>
#include <stdint.h>
extern void lift_audio_session_sample(uint64_t,int);
void lift_sampler_stop(void) {lift_audio_session_sample(2000,1);}
int main(int argc,char **argv) {
assert(argc==4);assert(lift_session_start(argv[1],argv[3],1,2));assert(lift_session_attach_path(argv[2]));
lift_audio_diag_open(0,3,48000,256,1);lift_audio_session_sample(0,0);
lift_audio_diag_add(0,AD_OUTPUT,1);lift_audio_diag_add(0,AD_INPUT_NONZERO,1);lift_audio_diag_add(0,AD_CONVERTED_NONZERO,1);lift_audio_diag_add(0,AD_ACCEPTED_NONZERO,1);
lift_audio_diag_backend(AB_POP_NONZERO,1);lift_audio_diag_backend(AB_APPEND_NONZERO,1);lift_audio_diag_backend(AB_RELEASE_NONZERO,1);lift_audio_diag_pad(0x40);lift_audio_diag_pad(0);lift_audio_session_sample(1000,0);return 0;}
