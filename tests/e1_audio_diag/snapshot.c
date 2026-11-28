#include "lift_audio_diag.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <pthread.h>
#include <stdint.h>
static unsigned lines;static int maximal;
static void sink(void *ctx,const char *line){assert(ctx==(void *)&lines);assert(strlen(line)<1024);if(maximal && !strncmp(line,"LIFT_AUDIO_PORT",15))assert(strstr(line,"pcm_nz=18446744073709551615"));if (!strncmp(line,"LIFT_AUDIO_STATS ",17) || !strncmp(line,"LIFT_AUDIO_IMPORTS ",19) || !strncmp(line,"LIFT_AUDIO_PORT ",16) || !strncmp(line,"LIFT_AUDIO3D ",13)) lines++;AudioDiagSnapshot s;lift_audio_diag_snapshot(&s);}
static void *add(void *unused){(void)unused;for(unsigned i=0;i<20000;i++)lift_audio_diag_add(2,AD_OUTPUT,1);return NULL;}
static void *errors(void *arg){uintptr_t v=(uintptr_t)arg;for(unsigned i=0;i<100000;i++)lift_audio_diag_error((unsigned)v,(uint32_t)(v+100));return NULL;}
int main(void){pthread_t t[4];
 for(uintptr_t i=0;i<4;i++)assert(!pthread_create(&t[i],NULL,errors,(void *)(i+1)));
 for(unsigned i=0;i<100000;i++){AudioDiagSnapshot v;lift_audio_diag_snapshot(&v);assert(!v.last_error || v.last_error==v.last_error_site+100);}
 for(unsigned i=0;i<4;i++){assert(!pthread_join(t[i],NULL));}
 for(unsigned i=0;i<4;i++)assert(!pthread_create(&t[i],NULL,add,NULL));
 for(unsigned i=0;i<100;i++){AudioDiagSnapshot s;lift_audio_diag_snapshot(&s);assert(s.port[2].count[AD_OUTPUT]<=80000);}
 for(unsigned i=0;i<4;i++){assert(!pthread_join(t[i],NULL));}
 AudioDiagSnapshot s;lift_audio_diag_snapshot(&s);assert(s.port[2].count[AD_OUTPUT]==80000);
 lift_audio_diag_emit(0,NULL,&lines);assert(lines==0);lift_audio_diag_emit(0,sink,&lines);assert(lines==3);unsigned before=lines;
 lift_audio_diag_emit(999,sink,&lines);assert(lines==before);lift_audio_diag_emit(1000,sink,&lines);assert(lines==before+3);lift_audio_diag_emit(12,sink,&lines);assert(lines==before+3);
 float invalid=0.0f/0.0f;int16_t silent[2]={0};lift_audio_diag_block(0,&invalid,1,3,silent);lift_audio_diag_snapshot(&s);assert(s.port[0].count[AD_INPUT_NONZERO]==1 && s.port[0].count[AD_CONVERTED_NONZERO]==0);
 for(unsigned p=0;p<AUDIO_DIAG_PORTS;p++)for(unsigned k=0;k<AD_COUNT;k++) {AudioDiagSnapshot v;lift_audio_diag_snapshot(&v);lift_audio_diag_add(p,(enum AudioDiagCounter)k,UINT64_MAX-v.port[p].count[k]);}
 for(unsigned k=0;k<AB_COUNT;k++)lift_audio_diag_backend((enum AudioDiagBackend)k,UINT64_MAX);
 maximal=1;lift_audio_diag_emit(2000,sink,&lines);assert(lines<=3*(2+AUDIO_DIAG_PORTS+AUDIO_DIAG_3D));
 puts("AUDIO_DIAG_SNAPSHOT_ATOMICS_PACING_BOUNDS_PASS");}
