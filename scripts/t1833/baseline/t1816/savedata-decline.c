/* SPDX-License-Identifier: GPL-2.0-or-later; fixture-only T1819 extraction. */
#include <stdint.h>
#include <string.h>
#include <pthread.h>
#include <stdlib.h>
#define EQ(x) (!strcmp(n,x))
static pthread_mutex_t mutex=PTHREAD_MUTEX_INITIALIZER;
static uint64_t dialog_call(const char*n,const uint64_t*a,uint8_t*g,uint64_t s){abort();}
static uint64_t save_call(const char*n,const uint64_t*a,uint8_t*g,uint64_t s){abort();}
static int dispatch(const char*n,const uint64_t*a,uint8_t*g,uint64_t s,uint64_t*r){
 if(!strncmp(n,"sceSaveDataDialog",17)){*r=dialog_call(n,a,g,s);return 1;}
 if(!strncmp(n,"sceSaveData",11)){*r=save_call(n,a,g,s);return 1;}
 /* T1462: FIOS ABI is unaccredited. No FIOS call reaches kernel error
  * translation or the private kernel descriptor table. Keep legacy dispatch. */
 if(!(EQ("sceKernelStat")||EQ("sceKernelOpen")||EQ("sceKernelRead")||EQ("sceKernelWrite")||EQ("sceKernelClose")||EQ("sceKernelLseek")||EQ("sceKernelFsync")))return 0;
 abort(); /* Recognized kernel names are outside this fixture domain. */
}
int lift_savedata_hle(const char*n,const uint64_t*a,uint8_t*g,uint64_t s,uint64_t*r){if(!n||!a||!g||!r)return 0;pthread_mutex_lock(&mutex);int handled=dispatch(n,a,g,s,r);pthread_mutex_unlock(&mutex);return handled;}
