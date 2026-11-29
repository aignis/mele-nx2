/* Diagnostic observer: original guest executes exactly once; never replay live memory. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/uio.h>
#include <string.h>
#include <time.h>
static int enabled;
static __thread unsigned count, active;
static __thread long tid;
static __thread uint64_t ranges[8];
__attribute__((constructor)) static void init(void) {
 const char *v=getenv("T1087_CAPTURE"); enabled=v && !strcmp(v,"1");
}
static int read_guest(void *out,uint64_t base,uint64_t addr,size_t n) {
 if(addr>=3584ull*1024*1024 || n>3584ull*1024*1024-addr) return 0;
 struct iovec local={out,n},remote={(void*)(base+addr),n};
 return syscall(SYS_process_vm_readv,getpid(),&local,1,&remote,1,0)==(long)n;
}
/* Hook buffer layout: x0..x30, raw NZCV, q0..q31. */
void t1087_capture(const uint64_t *s,unsigned phase,const void *context) {
 if(!enabled) return;
 if(!phase) { if(active || count>=8) return; active=1; ++count; tid=syscall(SYS_gettid); }
 else {if(!active) return;active=0;}
 char path[100]; snprintf(path,sizeof path,"t1087-%ld-%u-%u.bin",tid,count,phase);
 FILE *f=fopen(path,"wx"); if(!f){dprintf(1,"T1087_REJECT file_open\n");return;}
 uint64_t header[4]={0x5431303837000001ull,(uint64_t)tid,count,phase};
 fwrite(header,sizeof header,1,f);fwrite(s,768,1,f);fwrite(context,160,1,f);
 if(!phase) {
  uint64_t stack[2]={0};
  if(!read_guest(stack,s[28],s[26]-0x68,16)) {dprintf(1,"T1087_REJECT stack\n"); fclose(f);return;}
  /* Input, coefficients, masks, 32 destination words, quantization matrix, stack. */
  uint64_t quant=0;
  if(!read_guest(&quant,s[28],s[26]-0x60,8)) {fclose(f);return;}
  ranges[0]=s[19];ranges[1]=s[12];ranges[2]=s[15];ranges[3]=stack[0];
  ranges[4]=quant;ranges[5]=s[26]-0x80;
  if(!read_guest(&ranges[6],s[28],s[26]+0x898,8)) {fclose(f);return;}
 }
 const uint64_t sizes[7]={8192,4096,256,64,128,0x930,128};
 unsigned char data[8192];
 for(unsigned i=0;i<7;i++) {
  uint64_t rec[3]={ranges[i],sizes[i],read_guest(data,s[28],ranges[i],sizes[i])};
  fwrite(rec,sizeof rec,1,f);if(rec[2]) fwrite(data,sizes[i],1,f);
 }
 int bad=ferror(f);fclose(f);dprintf(1,"T1087_SNAPSHOT tid=%ld sample=%u phase=%u bad=%d\n",tid,count,phase,bad);
}
