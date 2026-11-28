#define main old_worker_main
#define audoutAppendAudioOutBuffer legacy_append
#include "../e2_audio/test_worker.c"
#undef audoutAppendAudioOutBuffer
#undef main
static uint64_t signal_samples;
Result audoutAppendAudioOutBuffer(AudioOutBuffer *b){
 assert(b->buffer && b->data_size==4096 && wr-rd<8);
 int16_t *s=b->buffer;for(unsigned i=0;i<2048;i++)if(s[i]){assert(s[i]==4095 || s[i]==-4095);signal_samples++;}
 fifo[wr++%8]=b;return 0;
}
int lift_audio3d_console_probe(void);
int main(void){
 int rc=lift_audio3d_console_probe();
 if(getenv("AUDIO_FAIL")){assert((uint32_t)rc==0x80260001u);assert(!signal_samples);puts("AUDIO3D_DEVICE_OPEN_FAILURE_PROPAGATED_PASS");return 0;}
 assert(!rc);
 AudioDiagSnapshot d;lift_audio_diag_snapshot(&d);
 assert(signal_samples==288u*256*2);
 assert(d.backend[AB_DEVICE_PCM_SAMPLES]==signal_samples);
 assert(d.backend[AB_DEVICE_SAMPLES]>=signal_samples);
 lift_audio_test_shutdown();
 printf("AUDIO3D_REAL_WORKER_MOCK_DEVICE_PASS pcm_samples=%llu device_samples=%llu\n",(unsigned long long)signal_samples,(unsigned long long)d.backend[AB_DEVICE_SAMPLES]);
}
