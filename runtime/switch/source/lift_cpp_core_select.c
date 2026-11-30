/* SPDX-License-Identifier: MIT */
#include "lift_cpp_core_select.h"
#include "lift_cpp_ordered_access.h"
#include <stdio.h>
#include <string.h>
#include <errno.h>
/* Published before guest thread creation and never changed afterwards. */
unsigned lift_cpp_core_enabled;
unsigned lift_cpp_prefix_enabled;
unsigned lift_cpp_access_mode;
/* Horizon has no capability query wired here. RCPC is deliberately unavailable;
 * its requested mode becomes baseline ARMv8 acquire/release, never guessed. */
const unsigned lift_cpp_rcpc_available=0;
int lift_cpp_access_parse(const char*s,unsigned long n){
 if(n&&s[n-1]=='\n')--n;
 if(n==3&&!memcmp(s,"dmb",3))return 0;
 if(n==7&&!memcmp(s,"acquire",7))return 1;
 if(n==4&&!memcmp(s,"rcpc",4))return 2;
 return -1;
}
static void access_boot(void){
 const char*path="sdmc:/me1/cpu-access.txt";char b[16];int selected=0,error=0;
 FILE*f=fopen(path,"rb");
 if(f){size_t n=fread(b,1,sizeof b,f);int bad=ferror(f)||!feof(f);if(fclose(f))bad=1;
  selected=bad?-1:lift_cpp_access_parse(b,n);if(selected<0){selected=0;error=EINVAL;}
 }else if(errno!=ENOENT)error=errno;
 unsigned effective=selected==2&&!lift_cpp_rcpc_available?1:(unsigned)selected;
 lift_cpp_access_mode=effective;
 printf("CPU_ACCESS T1174 requested=%d applied=%u rcpc_capability=%u core=%s frozen=1 instrumentation=independent restart_required=1 errno=%d\n",selected,effective,lift_cpp_rcpc_available,lift_cpp_core_enabled?"cpp":"arm64",error);
 fflush(stdout);
}

static unsigned frozen;
int lift_cpp_core_parse(const char *s,unsigned long n){
 if(n && s[n-1]=='\n')--n;
 if(n==5 && !memcmp(s,"arm64",5))return 0;
 if(n==3 && !memcmp(s,"cpp",3))return 1;
 if(n==6 && !memcmp(s,"prefix",6))return 2;
 if(n==10 && !memcmp(s,"cpp-prefix",10))return 3;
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
 lift_cpp_core_enabled=(unsigned)selected&1;lift_cpp_prefix_enabled=((unsigned)selected>>1)&1;access_boot();frozen=1;
 printf("CPU_REGIONS T1174 mask=%u core=%u prefix=%u frozen=1 restart_required=1\n",(unsigned)selected,lift_cpp_core_enabled,lift_cpp_prefix_enabled);
 printf("CPU_CORE T1122 applied=%s frozen=1 instrumentation=independent path=%s errno=%d restart_required=1\n",lift_cpp_core_enabled?"cpp":"arm64",path,error);
 fflush(stdout);
}
