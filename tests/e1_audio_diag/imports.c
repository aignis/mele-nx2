#include "lift_audio_diag.h"
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include <string.h>
static unsigned id, seen;
static const char *names[]={
#include "lift_audio_imports.inc"
};
static void *writer(void *p){(void)p;for(unsigned n=0;n<10000;n++)lift_audio_import_record(id,0x8002004e);return NULL;}
static void sink(void *p,const char *line){(void)p;if(strncmp(line,"LIFT_AUDIO_IMPORTS ",19))return;seen++;
 assert(strstr(line,"sceAjmInitialize=40000/0x000000008002004e"));
 assert(!strstr(line,"sceAjmFinalize="));assert(strstr(line,"total=40000 symbols=1"));}
static void all_sink(void *p,const char *line){(void)p;if(strncmp(line,"LIFT_AUDIO_IMPORTS ",19))return;
 assert(strlen(line)<AUDIO_DIAG_LINE_BYTES);for(unsigned i=0;i<sizeof names/sizeof names[0];i++)assert(strstr(line,names[i]));}
int main(void){pthread_t t[4];id=lift_audio_import_index("sceAjmInitialize");assert(id);assert(!lift_audio_import_index("sceAudioOutOutput"));assert(!lift_audio_import_index(NULL));
 for(unsigned i=0;i<4;i++)assert(!pthread_create(&t[i],NULL,writer,NULL));
 for(unsigned i=0;i<4;i++)assert(!pthread_join(t[i],NULL));
 AudioDiagReader r={0};assert(lift_audio_diag_poll(&r,0,sink,NULL)==1);assert(seen==1);
 for(unsigned i=0;i<sizeof names/sizeof names[0];i++){unsigned k=lift_audio_import_index(names[i]);assert(k);lift_audio_import_record(k,UINT64_MAX);}
 assert(lift_audio_diag_final(&r,1,all_sink,NULL)==1);puts("AUDIO_IMPORTS_CONCURRENCY_RETURNS_CATALOGUE_PASS");}
