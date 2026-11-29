/* SPDX-License-Identifier: MIT */
#include "lift_cpp_core_select.h"
#include <stdio.h>
#include <string.h>
#include <errno.h>
/* Published before guest thread creation and never changed afterwards. */
unsigned lift_cpp_core_enabled;
static unsigned frozen;
int lift_cpp_core_parse(const char *s,unsigned long n){
 if(n && s[n-1]=='\n')--n;
 if(n==5 && !memcmp(s,"arm64",5))return 0;
 if(n==3 && !memcmp(s,"cpp",3))return 1;
 return -1;
}
void lift_cpp_core_boot(void){
 if(frozen)return;
 const char *path="sdmc:/me1/cpu-core.txt";
 char b[16];int selected=0,error=0;
 FILE *f=fopen(path,"rb");
 if(f){size_t n=fread(b,1,sizeof b,f);int bad=ferror(f)||!feof(f);if(fclose(f))bad=1;
  selected=bad?-1:lift_cpp_core_parse(b,n);
  if(selected<0){error=EINVAL;selected=0;}
 }else if(errno!=ENOENT)error=errno;
 lift_cpp_core_enabled=(unsigned)selected;frozen=1;
 printf("CPU_CORE T1122 applied=%s frozen=1 instrumentation=independent path=%s errno=%d restart_required=1\n",selected?"cpp":"arm64",path,error);
 fflush(stdout);
}
