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
static void mapfields(const char *label,uint64_t p,unsigned size){
 if(!p)return;
 for(unsigned off=0x68;off+8<=size;off+=4){
  struct wnode n={0};const char *err="ok";
  if(!rd(p+off,&n.id,4)||!rd(p+off+4,&n.number,4)||n.number>256)continue;
  if(wname(rd,0x100000000ull,&n,&err) && (strstr(n.name,"MapNOR")||strstr(n.name,"BIOA_NOR")))
   printf("MAP_FIELD label=%s offset=0x%x id=0x%x number=%u name=%s\n",label,off,n.id,n.number,n.name);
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
   names(cn,a);mapfields(cn,a,0x1800);
  }
 }
 uint64_t source=q(q(0x27569a8)+0x1f0);names("source",source);mapfields("source",source,0x528);
 /* UWorld arrays are identified by decoded Level/LevelStreaming class, not
  * assumed offsets. Retain the array field and index for every accepted node. */
 for(unsigned off=0x98;off<0x600;off+=8){
  uint64_t a=q(world+off);unsigned n=0;rd(world+off+8,&n,4);
  if(!n||n>128||!wrange(a,(size_t)n*8,0x100000000ull))continue;
  for(unsigned i=0;i<n;i++){
   uint64_t p=q(a+8ull*i);struct world_result c=wdecode(rd,0x100000000ull,q(p+0x58));
   if(c.valid && strstr(c.nodes[0].name,"Level")){
    printf("LEVEL_ARRAY offset=0x%x index=%u class=%s\n",off,i,c.nodes[0].name);names("level",p);
   }
  }
 }
 return 0;
}
