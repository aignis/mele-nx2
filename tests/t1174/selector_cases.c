#include "lift_cpp_core_select.h"
#include "lift_cpp_ordered_access.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <errno.h>
#include <pthread.h>
extern unsigned lift_cpp_core_enabled;
static const char *core,*access;static unsigned opens,expected_core,expected_access,expected_prefix;
FILE *__wrap_fopen(const char*path,const char*mode){
 assert(!strcmp(mode,"rb"));++opens;
 const char*v=!strcmp(path,"sdmc:/me1/cpu-core.txt")?core:access;
 assert(!strcmp(path,"sdmc:/me1/cpu-core.txt")||!strcmp(path,"sdmc:/me1/cpu-access.txt"));
 if(!strcmp(v,"missing")){errno=ENOENT;return NULL;}
 if(!strcmp(v,"denied")){errno=EACCES;return NULL;}
 FILE*f=tmpfile();assert(f);
 if(!strcmp(v,"nul")){char b[]={'c','p','p',0};assert(fwrite(b,1,4,f)==4);}
 else assert(fwrite(v,1,strlen(v),f)==strlen(v));
 rewind(f);return f;
}
static void*reader(void*p){(void)p;for(unsigned n=0;n<100000;n++){assert(lift_cpp_core_enabled==expected_core);assert(lift_cpp_access_mode==expected_access);assert(lift_cpp_prefix_enabled==expected_prefix);}return NULL;}
int main(int argc,char**argv){
 assert(argc==5);core=argv[1];access=argv[2];expected_core=atoi(argv[3]);expected_access=atoi(argv[4]);expected_prefix=!strcmp(core,"prefix")||!strcmp(core,"cpp-prefix");
 assert(!lift_cpp_core_enabled&&!lift_cpp_access_mode);lift_cpp_core_boot();
 assert(lift_cpp_core_enabled==expected_core&&lift_cpp_access_mode==expected_access&&opens==2);
 core="cpp";access="rcpc";lift_cpp_core_boot();assert(opens==2);
 pthread_t ts[4];for(unsigned i=0;i<4;i++)assert(!pthread_create(ts+i,NULL,reader,NULL));for(unsigned i=0;i<4;i++)assert(!pthread_join(ts[i],NULL));
 puts("SELECTOR PASS frozen combination and concurrent readers");return 0;
}
