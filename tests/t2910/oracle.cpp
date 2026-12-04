#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <stdlib.h>
extern "C" void hardware_ret(void*,uint64_t*,unsigned);
extern "C" void hardware_push(void*,uint64_t*);
int main(int argc,char**argv){assert(argc==2);auto*m=(uint8_t*)calloc(0x30000,1);uint64_t values[4]={};
 for(unsigned mode=0;mode<3;mode++){uint64_t result[2]={};hardware_ret(m+0x1000,result,mode);assert(result[1]==0x1234);values[mode]=result[0]-(uintptr_t)(m+0x1000);}
 uint64_t saved;hardware_push(m+0x1000,&saved);values[3]=saved-(uintptr_t)(m+0x1000);
 assert(values[0]==0xf8cd&&values[1]==8&&values[2]==0x10007&&values[3]==0);
 FILE*f=fopen(argv[1],"wb");assert(f);assert(fwrite(values,sizeof values,1,f)==1);fclose(f);
 printf("{\"x86_ret_adjust\":[%llu,%llu,%llu],\"push_rsp_saved_offset\":%llu,\"landing_marker\":4660}\n",(unsigned long long)values[0],(unsigned long long)values[1],(unsigned long long)values[2],(unsigned long long)values[3]);free(m);
}
