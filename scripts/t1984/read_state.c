#define _GNU_SOURCE
#include <sys/uio.h>
#include <unistd.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdint.h>
#include "decode.h"
static pid_t target;
static uint64_t base;
static int rd(uint64_t a,void *out,size_t n){
 if(!wrange(a,n,0x100000000ull))return 0;
 struct iovec l={out,n},r={(void*)(uintptr_t)(base+a),n};
 return process_vm_readv(target,&l,1,&r,1,0)==(ssize_t)n;
}
static uint64_t q(uint64_t a){uint64_t x=0;rd(a,&x,8);return x;}
static void names(const char *label,uint64_t p){
 struct world_result w=wdecode(rd,0x100000000ull,p);
 printf("OBJECT label=%s ptr=0x%llx valid=%d",label,(unsigned long long)p,w.valid);
 for(unsigned i=0;i<w.count;i++)printf(" name%u=%s",i,w.nodes[i].name);puts("");
}
static void strings(const char *label,uint64_t p,unsigned size){
 for(unsigned off=0x68;p && off+16<=size;off+=8){
  uint64_t a=q(p+off);unsigned n=0,cap=0;rd(p+off+8,&n,4);rd(p+off+12,&cap,4);
  if(!n||n>256||cap<n||cap>65536)continue;
  uint16_t b[256];if(!rd(a,b,n*2))continue;char text[257];unsigned i;
  for(i=0;i<n && b[i]>=32 && b[i]<127;i++)text[i]=b[i];text[i]=0;
  if(strstr(text,"MapNOR")||strstr(text,"BIOA_NOR"))printf("MAP_STRING label=%s offset=0x%x pointer=0x%llx count=%u text=%s\n",label,off,(unsigned long long)a,n,text);
 }
}
static void mapfields(const char *label,uint64_t p,unsigned size){
 if(!p)return;unsigned actual=0;rd(q(p+0x58)+0x80,&actual,4);if(actual>=0x68 && actual<size)size=actual;strings(label,p,size);
 for(unsigned off=0x68;off+8<=size;off+=4){
  struct wnode n={0};const char *err="ok";
  if(!rd(p+off,&n.id,4)||!rd(p+off+4,&n.number,4)||n.number>256)continue;
  if(wname(rd,0x100000000ull,&n,&err) && (strstr(n.name,"MapNOR")||strstr(n.name,"BIOA_NOR")))
   printf("MAP_FIELD label=%s offset=0x%x id=0x%x number=%u name=%s\n",label,off,n.id,n.number,n.name);
 }
}
static void properties(const char *label,uint64_t obj){
 uint64_t cls=q(obj+0x58);
 for(unsigned depth=0;cls && depth<16;depth++,cls=q(cls+0x68)){
 unsigned bytes=0;rd(cls+0x80,&bytes,4);printf("CLASS_SIZE label=%s depth=%u class=0x%llx bytes=0x%x\n",label,depth,(unsigned long long)cls,bytes);
 for(unsigned slot=0x68;slot<0xb0;slot+=8){
  uint64_t p=q(cls+slot);unsigned count=0;
  if(!strcmp(label,"source")) {struct world_result h=wdecode(rd,0x100000000ull,p);printf("SOURCE_CLASS_HEAD slot=0x%x ptr=0x%llx valid=%d name=%s\n",slot,(unsigned long long)p,h.valid,h.count?h.nodes[0].name:"");}
  for(;p && count<2048;count++){
   struct world_result a=wdecode(rd,0x100000000ull,p);
   struct world_result c=wdecode(rd,0x100000000ull,q(p+0x58));
   if(!a.valid||!c.valid)break;
   if(strstr(c.nodes[0].name,"Property") && (strstr(a.nodes[0].name,"Map")||strstr(a.nodes[0].name,"Location")||strstr(a.nodes[0].name,"Position")||strstr(a.nodes[0].name,"Rotation")||!strcmp(a.nodes[0].name,"Pawn")||!strcmp(a.nodes[0].name,"Controller"))){
    printf("PROPERTY label=%s class_slot=0x%x name=%s type=%s",label,slot,a.nodes[0].name,c.nodes[0].name);
    for(unsigned off=0x70;off<0xd0;off+=4){unsigned v=0;rd(p+off,&v,4);printf(" w%x=%x",off,v);}puts("");
   }
   uint64_t next=q(p+0x70);if(next==p)break;p=next;
  }
 }
 }
}
int main(int argc,char **argv){
 if(argc!=3)return 2;target=atoi(argv[1]);base=strtoull(argv[2],0,0);
 uint64_t world=0;if(!rd(0x275a880,&world,8)){perror("read_world");return 3;}
 printf("READ_ONLY_SELF_CHECK pid=%d base=0x%llx world=0x%llx\n",target,(unsigned long long)base,(unsigned long long)world);
 names("world",world);mapfields("world",world,0x1000);
 uint64_t level=q(world+0x90),actors=q(level+0x68);unsigned count=0;rd(level+0x70,&count,4);
 if(count>4096)return 4;
 for(unsigned i=0;i<count;i++){
  uint64_t a=q(actors+8ull*i);struct world_result c=wdecode(rd,0x100000000ull,q(a+0x58));
  if(!c.valid)continue;
  const char *cn=c.nodes[0].name;
  if(strstr(cn,"WorldInfo")||strstr(cn,"PlayerController")||strstr(cn,"Pawn_Player")){
   names(cn,a);mapfields(cn,a,0x1800);properties(cn,a);
  }
 }
 uint64_t manager=q(0x27569a8),source=q(manager+0x1f0);names("manager",manager);mapfields("manager",manager,0x2000);names("source",source);mapfields("source",source,0x528);properties("source",source);
 uint64_t engine=q(source+0x48);names("engine",engine);mapfields("engine",engine,0x4000);properties("engine",engine);
 uint64_t info=q(actors);
 for(unsigned off=0x68;info && off<0x1800;off+=8){
  uint64_t a=q(info+off);struct world_result c=wdecode(rd,0x100000000ull,q(a+0x58));
  struct world_result obj=wdecode(rd,0x100000000ull,a);
  if(!c.valid||!obj.valid)continue;
  const char *cn=c.nodes[0].name;
  if(strstr(cn,"Map")||strstr(cn,"Streaming")||strstr(cn,"Game")){
   printf("INFO_OBJECT offset=0x%x class=%s\n",off,cn);names(cn,a);mapfields(cn,a,0x2000);
  }
 }
 /* UWorld arrays are identified by decoded Level/LevelStreaming class, not
  * assumed offsets. Retain the array field and index for every accepted node. */
 for(unsigned off=0x98;off<0x600;off+=8){
  uint64_t a=q(world+off);unsigned n=0;rd(world+off+8,&n,4);
  if(!n||n>128||!wrange(a,(size_t)n*8,0x100000000ull))continue;
  for(unsigned i=0;i<n;i++){
   uint64_t p=q(a+8ull*i);struct world_result c=wdecode(rd,0x100000000ull,q(p+0x58));
   if(c.valid && (!strcmp(c.nodes[0].name,"Level")||!strncmp(c.nodes[0].name,"LevelStreaming",14))){
    printf("LEVEL_ARRAY offset=0x%x index=%u class=%s\n",off,i,c.nodes[0].name);names("level",p);
   }
  }
 }
 return 0;
}
