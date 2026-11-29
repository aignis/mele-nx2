#include "lift_cpp_core_select.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <assert.h>
extern unsigned lift_cpp_core_enabled;
static const char *value;static unsigned opens;
FILE *__wrap_fopen(const char *path,const char *mode){
 assert(!strcmp(mode,"rb"));++opens;
 if(!strcmp(path,"sdmc:/me1/cpu-access.txt")){errno=ENOENT;return NULL;}
 assert(!strcmp(path,"sdmc:/me1/cpu-core.txt"));
 if(!strcmp(value,"missing")){errno=ENOENT;return NULL;}
 FILE *f=tmpfile();assert(f);fwrite(value,1,strlen(value),f);rewind(f);return f;
}
int main(int argc,char **argv){
 assert(argc==3);value=argv[1];
 assert(lift_cpp_core_parse("cpp",3)==1);assert(lift_cpp_core_parse("cpp\n",4)==1);
 assert(lift_cpp_core_parse("arm64",5)==0);assert(lift_cpp_core_parse("arm64\n",6)==0);
 assert(lift_cpp_core_parse("cppjunk",7)==-1);assert(lift_cpp_core_parse("",0)==-1);
 assert(lift_cpp_core_enabled==0);lift_cpp_core_boot();assert(lift_cpp_core_enabled==(unsigned)atoi(argv[2]));
 value="cpp";lift_cpp_core_boot();assert(opens==2 && lift_cpp_core_enabled==(unsigned)atoi(argv[2]));
 return 0;
}
