#include "cases.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"CASE_FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
#define ERR(n) (0xffffffff80820000ULL|(n))
static const uint64_t PATH=0x20000,HANDLE=0x21000;
static void put16(uint8_t*p,uint16_t v){memcpy(p,&v,2);}static void put32(uint8_t*p,uint32_t v){memcpy(p,&v,4);}static void put64(uint8_t*p,uint64_t v){memcpy(p,&v,8);}
static int open_file(const char*path){strcpy((char*)t51_guest+PATH,path);CHECK(t51_call("sceFiosFHOpenSync",0,HANDLE,PATH,0,0)==0);uint32_t h;memcpy(&h,t51_guest+HANDLE,4);return h;}
void t51_prepare(const char*id,uint8_t*arena,uint64_t address,T51Case*c){
 t51_guest=arena;memset(c,0,sizeof *c);c->id=id;c->address=address;
 if(!strncmp(id,"read",4)||!strncmp(id,"pread",5)||!strncmp(id,"patch",5)){
  int patch=!strncmp(id,"patch",5),memory=!strcmp(id,"read-memory");c->fh=open_file(patch?"Coalesced_INT.bin":memory?"OrbisTOC.bin":"data.bin");
  uint64_t start=2,off=5,len=20,n=20;
  CHECK(t51_call("sceFiosFHSeek",c->fh,start,0,0,0)==start);c->pos=start;
  int pread=!strncmp(id,"pread",5)||patch;
  c->name=pread?"sceFiosFHPreadSync":"sceFiosFHReadSync";c->args[1]=c->fh;c->args[2]=address;c->args[3]=len;c->args[4]=off;
  if(memory){len=20;n=5;}
  else if(!strcmp(id,"read-large")){len=16384;n=8190;}
  else if(!strcmp(id,"read-partial")){len=4096;n=17;}
  else if(!strcmp(id,"pread-partial")){len=20;n=3;}
  else if(!strcmp(id,"read-zero")){len=n=0;}
  else if(!strcmp(id,"read-eof")){start=8192;CHECK(t51_call("sceFiosFHSeek",c->fh,start,0,0,0)==start);c->pos=start;len=100;n=0;}
  else if(!strcmp(id,"read-seek-error")||!strcmp(id,"read-error")||!strcmp(id,"read-alloc-error")){len=4096;n=0;}
  if(patch){off=0x77442-2;len=n=12;if(!strcmp(id,"patch-short")){off=0x77442;len=8;n=3;}}
  c->args[3]=len;c->args[4]=off;c->size=n;c->ret=n;c->pos=pread?start:start+n;
  uint64_t filepos=pread?off:start;
  for(size_t i=0;i<n;i++)c->expected[i]=patch?0x7d:memory?(uint8_t)"TOCDATA"[filepos+i]:(uint8_t)('a'+(filepos+i)%26);
  if(patch){for(size_t i=0;i<n;i++){uint64_t p=filepos+i;if(p>=0x77442&&p<0x77446)c->expected[i]=(uint8_t[]){0x31,0,0x35,0}[p-0x77442];}if(n>=4&&filepos<=0x77442&&filepos+n>=0x77446){c->expected[0x77442-filepos]=0x30;c->expected[0x77444-filepos]=0x31;}}
  t51_reset_io();if(!strcmp(id,"read-partial"))t51_read_cap=17;if(!strcmp(id,"pread-partial")||!strcmp(id,"patch-short"))t51_read_cap=3;
  if(!strcmp(id,"read-seek-error"))t51_fail_seek=1;if(!strcmp(id,"read-error"))t51_fail_read=1;if(!strcmp(id,"read-alloc-error"))t51_fail_alloc=1;
  c->backend_pos=memory?UINT64_MAX:(!len||start>=8192||t51_fail_seek||t51_fail_alloc)?0:filepos+n;
  c->seeks=(!memory&&len&&start<8192&&!t51_fail_alloc)?1:0;c->reads=c->seeks&&!t51_fail_seek;c->request=memory?0:len;if(len>8192-filepos&&!patch)c->request=8192-filepos;
  return;
 }
 if(!strncmp(id,"open",4)){
  int alias=!strcmp(id,"open-alias");const char*path=!strcmp(id,"open-missing")?"missing.bin":"data.bin";strcpy((char*)arena+PATH,path);c->name="sceFiosFHOpenSync";c->args[1]=address;c->args[2]=alias?address:PATH;if(alias)strcpy((char*)arena+address,path);c->size=4;if(!strcmp(id,"open-missing")||alias)c->ret=ERR(5);else put32(c->expected,1);
 }else if(!strncmp(id,"stat",4)){
  int dir=!strcmp(id,"stat-dir"),missing=!strcmp(id,"stat-missing");strcpy((char*)arena+PATH,dir?"/app0/dir/":missing?"missing.bin":"data.bin");c->name="sceFiosStatSync";c->args[1]=PATH;c->args[2]=address;c->size=missing?0:64;if(missing)c->ret=ERR(5);else if(dir)put32(c->expected+0x20,1);else put64(c->expected,8192);
 }else if(!strncmp(id,"dir-open",8)){
  strcpy((char*)arena+PATH,"/app0/dir/");int async=strstr(id,"async")!=0,small=strstr(id,"small")!=0;c->name=async?"sceFiosDHOpen":"sceFiosDHOpenSync";c->args[1]=address;c->args[2]=PATH;c->args[3]=0x24000;c->args[4]=small?4095:4096;c->size=small?0:4;if(small){c->ret=ERR(8);c->op_result=ERR(8);c->op_count=4096;}else put32(c->expected,1);if(async){c->ret=1;c->op=1;}
 }else if(!strncmp(id,"dir",3)){
  strcpy((char*)arena+PATH,"/app0/dir/");CHECK(t51_call("sceFiosDHOpenSync",0,HANDLE,PATH,0x24000,4096)==0);uint32_t h;memcpy(&h,arena+HANDLE,4);c->dh=h;
  c->name="sceFiosDHReadSync";c->args[1]=h;c->args[2]=address;
  if(!strcmp(id,"dir-invalid")){c->args[2]=0xe0000000ULL-1024;c->ret=ERR(6);}
  else if(!strcmp(id,"dir-eof")){CHECK(t51_call(c->name,0,h,0x25000,0,0)==0);CHECK(t51_call(c->name,0,h,0x25000,0,0)==0);c->ret=ERR(0x10);}
  else{const char*path="/app0/dir/a.bin";size_t n=strlen(path);c->size=24+n+1;put64(c->expected,9);put32(c->expected+8,2);put16(c->expected+12,5);put16(c->expected+14,n);put16(c->expected+16,10);memcpy(c->expected+24,path,n+1);}
 }else CHECK(0);
 t51_reset_io();
}
uint64_t t51_execute(T51Case*c){return t51_call(c->name,c->args[0],c->args[1],c->args[2],c->args[3],c->args[4]);}
void t51_post(T51Case*c){
 CHECK(t51_read_calls==c->reads&&t51_seek_calls==c->seeks);if(c->reads)CHECK(t51_last_request==c->request);
 if(c->fh){CHECK(t51_backend_position()==c->backend_pos);CHECK(t51_call("sceFiosFHTell",c->fh,0,0,0,0)==c->pos);
  if(!strcmp(c->id,"patch-short")){t51_read_cap=0;CHECK(t51_call("sceFiosFHPreadSync",0,c->fh,0x26000,4,0x77442)==4);CHECK(!memcmp(t51_guest+0x26000,"0\0""1\0",4));}
  CHECK(t51_call("sceFiosFHCloseSync",0,c->fh,0,0,0)==0);
 }
 if(c->op){CHECK(t51_call("sceFiosOpWait",c->op,0,0,0,0)==c->op_result);CHECK(t51_call("sceFiosOpGetActualCount",c->op,0,0,0,0)==c->op_count);}
 if(c->dh){if(!strcmp(c->id,"dir-invalid")){CHECK(t51_call("sceFiosDHReadSync",0,c->dh,0x25000,0,0)==0);CHECK(!strcmp((char*)t51_guest+0x25000+24,"/app0/dir/sub"));}CHECK(t51_call("sceFiosDHCloseSync",0,c->dh,0,0,0)==0);}
}
