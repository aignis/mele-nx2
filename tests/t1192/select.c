#include <stdio.h>
#include <string.h>
#include <errno.h>
unsigned lift_cpp_decode_enabled;
unsigned lift_cpp_decode_flags_enabled;
/* Independent region; ordered access policy is fixed conservative DMB here. */
unsigned lift_cpp_decode_access_mode;
const unsigned lift_cpp_decode_rcpc_available=0;
static unsigned frozen;
void lift_cpp_decode_boot(void){
 if(frozen)return;
 int error=0;char b[16];unsigned mode=0;
 FILE*f=fopen("sdmc:/me1/cpu-decode.txt","rb");
 if(f){size_t n=fread(b,1,sizeof b,f);int bad=ferror(f)||!feof(f);if(fclose(f))bad=1;
  if(n&&b[n-1]=='\n')--n;
  if(!bad&&n==3&&!memcmp(b,"cpp",3))mode=1;
  else if(bad||n!=5||memcmp(b,"arm64",5))error=EINVAL;
 }else if(errno!=ENOENT)error=errno;
 int flags_error=0;unsigned flags=0;
 FILE*g=fopen("sdmc:/me1/cpu-decode-flags.txt","rb");
 if(g){size_t n=fread(b,1,sizeof b,g);int bad=ferror(g)||!feof(g);if(fclose(g))bad=1;
  if(n&&b[n-1]=='\n')--n;
  if(!bad&&n==12&&!memcmp(b,"conservative",12))flags=1;
  else if(bad||n!=5||memcmp(b,"eager",5))flags_error=EINVAL;
 }else if(errno!=ENOENT)flags_error=errno;
 lift_cpp_decode_flags_enabled=flags;
 printf("CPU_FLAGS T1192 applied=%s frozen=1 restart_required=1 errno=%d\n",flags?"conservative":"eager",flags_error);
 lift_cpp_decode_enabled=mode;frozen=1;
 printf("CPU_DECODE T1190 applied=%s access=dmb frozen=1 restart_required=1 errno=%d\n",mode?"cpp":"arm64",error);fflush(stdout);
}
