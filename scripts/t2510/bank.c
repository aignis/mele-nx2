#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "lift_overlay.h"
int lift_session_path(char *p,size_t n,const char *s){(void)p;(void)n;(void)s;return 0;}
void lift_session_log_line(const char *s){(void)s;}
void lift_perf_clock_format(char *p,size_t n){snprintf(p,n,"clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200 clk_rc=0x0");}
uint64_t lift_overlay_clk_gpu_mhz(void){return 1007;}
static int64_t sh_open(const char *p){(void)p;return (int64_t)(intptr_t)fopen("coalesced.bin","rb");}
static int64_t sh_flen(int64_t f){FILE *p=(FILE*)(intptr_t)f;fseek(p,0,SEEK_END);long n=ftell(p);rewind(p);return n;}
static uint64_t sh_read(int64_t f,void *p,uint64_t n){return fread(p,1,n,(FILE*)(intptr_t)f);}
static void sh_close(int64_t f){fclose((FILE*)(intptr_t)f);}
static int fios_lower(int c){return c>='A'&&c<='Z'?c+32:c;}
static int fios_suffix(const char *p,const char *s){size_t n=strlen(p),m=strlen(s);return n>=m && !strcmp(p+n-m,s);}
static void lift_resolution_trace(const char *s,const char *p,uint64_t a,uint64_t b){printf("TRACE %s %s %llu %llu\n",s,p,(unsigned long long)a,(unsigned long long)b);}
static void lift_resolution_line(const char *s){fputs(s,stdout);}
#include "resolution_excerpt.h"
int main(int argc,char **argv){
 assert(argc==2); LiftOverlayConfig c={0};
 assert(lift_overlay_load(&c,"primary.cfg") && c.resolution==0);
 assert(lift_overlay_load(&c,"backup.cfg") && c.resolution==1);
 assert(lift_overlay_load(&c,"fallback.cfg") && c.resolution==1);
 const char *bad[]={"instrumentation=2","instrumentation=10","instrumentation=-1","instrumentation=1\nunknown=1","unknown=1","instrumentation=1\ninstrumentation=0"};
 for(unsigned i=0;i<sizeof bad/sizeof *bad;i++){char b[256];snprintf(b,sizeof b,"hud=1\napm=0\nfps=60\nresolution=1\n%s\n",bad[i]);LiftOverlayConfig old=c;assert(!lift_overlay_parse(&c,b));assert(!memcmp(&c,&old,sizeof c));}
 assert(lift_overlay_parse(&c,"hud=1\napm=0\nfps=60\n"));
 assert(lift_overlay_parse(&c,"hud=1\napm=0\nfps=60\nresolution=1\ninstrumentation=0\n"));
 lift_overlay_runtime_init();
 int fixed=!strcmp(argv[1],"fixed720");assert(lift_overlay_resolution_mode()==(unsigned)fixed);
 int result=fios_resolution_file("BioGame/CookedOrbis/Coalesced_INT.bin");
 assert(result==fixed);
 if(fixed){assert(lift_resolution_hud_status()==1 && resolution_cache_size>0);FILE *f=fopen("effective.bin","wb");assert(f);assert(fwrite(resolution_output,1,resolution_cache_size,f)==resolution_cache_size);fclose(f);}
 else assert(resolution_cache_state==0);
 puts("PASS_REAL_LOAD_BOOT_FIOS_TRANSFORM");return 0;
}
