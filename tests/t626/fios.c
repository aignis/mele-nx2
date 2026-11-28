#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#define ME1_FIOS_TEST 1
#define ME1_RESOLUTION_FIOS_TEST 1
#include "../../runtime/bare/libc_shims.c"
#include "../../runtime/switch/source/lift_overlay.h"
uint8_t guest[4096];
void me1_memcpy_note(uint64_t n) {(void)n;}
static FILE *host_files[32];static const char *fixture;static unsigned boot_mode, host_opens;static int profile_result=-1;
void lift_overlay_resolution_result(int accepted){profile_result=accepted;}
unsigned lift_overlay_resolution_mode(void){return boot_mode;}
int64_t resolution_test_sh_call(uint64_t op,uint64_t *a) {
 if(op==1){for(unsigned i=3;i<32;i++)if(!host_files[i]){host_files[i]=fopen(fixture,"rb");host_opens++;return host_files[i]?i:-1;}return -1;}
 if(a[0]>=32 || !host_files[a[0]])return -1;
 FILE *f=host_files[a[0]];
 if(op==2){fclose(f);host_files[a[0]]=0;return 0;}
 if(op==0x0c){long p=ftell(f);assert(!fseek(f,0,SEEK_END));long n=ftell(f);assert(!fseek(f,p,SEEK_SET));return n;}
 if(op==0x0a)return fseek(f,(long)a[1],SEEK_SET);
 if(op==6){/* Deliberately short host reads exercise cache fill. */
  size_t n=(size_t)a[2];if(n>97)n=97;size_t got=fread((void *)(uintptr_t)a[1],1,n,f);return a[2]-got;}
 return -1;
}
static uint64_t call(const char *name,uint64_t di,uint64_t si,uint64_t dx,uint64_t cx,uint64_t off){
 uint64_t a[12]={0};a[5]=di;a[4]=si;a[3]=dx;a[2]=cx;a[10]=off;return hle_dispatch(name,a);
}
static unsigned open_file(void){assert(!call("sceFiosFHOpenSync",0,16,32,0,0));return *(uint32_t *)(void *)(guest+16);}
static uint64_t read_file(unsigned h,unsigned n){return call("sceFiosFHReadSync",0,h,512,n,0);}
int main(int argc,char **argv){
 assert(argc==5);fixture=argv[1];boot_mode=(unsigned)atoi(argv[3]);int reject=atoi(argv[4]);
 strcpy((char *)guest+32,"/app0/ME1/BioGame/CookedOrbis/Coalesced_INT.bin");
 if(reject){assert(call("sceFiosFHOpenSync",0,16,32,0,0)!=0);assert(!*(uint32_t *)(void *)(guest+16));assert(resolution_cache_state==-1 && profile_result==0);puts("incompatible archive refused: PASS");return 0;}
 FILE *exp=fopen(argv[2],"rb");assert(exp);fseek(exp,0,SEEK_END);size_t size=ftell(exp);rewind(exp);uint8_t *want=malloc(size),*got=malloc(size);assert(want&&got);assert(fread(want,1,size,exp)==size);fclose(exp);
 assert(call("sceFiosFileGetSizeSync",0,32,0,0,0)==size);
 assert(!call("sceFiosStatSync",0,32,256,0,0));assert(*(uint64_t *)(void *)(guest+256)==size);
 unsigned h=open_file(),h2=open_file();assert(h!=h2);assert(call("sceFiosFHGetSize",h,0,0,0,0)==size);
 size_t pos=0;while(pos<size){unsigned n=(unsigned)((size-pos)>71?71:size-pos);uint64_t rd=read_file(h,n);assert(rd && rd<=n);memcpy(got+pos,guest+512,rd);pos+=rd;}
 assert(!memcmp(got,want,size));assert(read_file(h,7)==0);assert(call("sceFiosFHTell",h,0,0,0,0)==size);
 /* Pread never moves either cursor; seek bases and reads after shifted FString. */
 for(size_t at=0;at<size;at+=13){unsigned n=(unsigned)((size-at)>29?29:size-at);uint64_t rd=call("sceFiosFHPreadSync",0,h2,512,n,at);assert(rd && rd<=n);assert(!memcmp(guest+512,want+at,rd));assert(call("sceFiosFHTell",h2,0,0,0,0)==0);}
 assert(call("sceFiosFHSeek",h,5,0,0,0)==5);assert(read_file(h,7)==7);assert(!memcmp(guest+512,want+5,7));
 assert(call("sceFiosFHSeek",h,(uint64_t)-3,2,0,0)==size-3);assert(read_file(h,9)==3);assert(!memcmp(guest+512,want+size-3,3));
 assert(!call("sceFiosFHCloseSync",0,h,0,0,0));assert(!call("sceFiosFHCloseSync",0,h2,0,0,0));
 h=open_file();assert(read_file(h,13)==13);assert(!memcmp(guest+512,want,13));
 assert(!call("sceFiosFHCloseSync",0,h,0,0,0));
 if(boot_mode){assert(profile_result==1);assert(host_opens==1);for(unsigned i=0;i<32;i++)assert(!host_files[i]);}else assert(resolution_cache_state==0);
 LiftOverlay ui;lift_overlay_init(&ui);ui.config.resolution=boot_mode;lift_overlay_boot_resolution(&ui);ui.open=1;ui.submenu=1;ui.selected=10;
 lift_overlay_input(&ui,OVERLAY_RIGHT,1);assert(ui.config.resolution!=boot_mode && ui.resolution_applied==boot_mode);
 lift_overlay_input(&ui,0,2);lift_overlay_input(&ui,OVERLAY_LEFT,3);assert(ui.config.resolution==boot_mode);
 lift_overlay_input(&ui,0,4);lift_overlay_input(&ui,OVERLAY_RIGHT,5);assert(ui.config.resolution!=boot_mode);
 LiftOverlayConfig bad=ui.config;
 assert(!lift_overlay_parse(&bad,"hud=1\napm=0\nfps=60\nresolution=2\n"));
 assert(!memcmp(&bad,&ui.config,sizeof bad));
 char path[512],line[160];snprintf(path,sizeof(path),"%s.cfg",argv[2]);assert(lift_overlay_save(&ui.config,path));LiftOverlay reboot;lift_overlay_init(&reboot);assert(lift_overlay_load(&reboot.config,path));lift_overlay_boot_resolution(&reboot);assert(reboot.resolution_applied==ui.config.resolution);remove(path);
 lift_overlay_resolution_line(line,sizeof line,ui.config.resolution,ui.resolution_applied);assert(strstr(line,"requiere reiniciar")&&strstr(line,"pendiente"));
 ui.submenu=0;ui.selected=5;ui.previous=0;lift_overlay_input(&ui,OVERLAY_A,10);
 assert(ui.config.resolution==0 && ui.resolution_applied==boot_mode);
 free(want);free(got);puts("FIOS size/stat/open/read/pread/seek/reopen + immutable boot + persistence: PASS");return 0;
}
