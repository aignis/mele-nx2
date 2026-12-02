#define _GNU_SOURCE
#include <sys/uio.h>
#include <unistd.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdint.h>
#include <time.h>
#include "decode.h"
static pid_t target;static uint64_t base;
static int rd(uint64_t a,void *out,size_t n){if(!wrange(a,n,0x100000000ull))return 0;struct iovec l={out,n},r={(void*)(uintptr_t)(base+a),n};return process_vm_readv(target,&l,1,&r,1,0)==(ssize_t)n;}
static uint64_t q(uint64_t a){uint64_t x=0;rd(a,&x,8);return x;}
static int isclass(uint64_t a,const char *name){struct world_result c=wdecode(rd,0x100000000ull,q(a+0x58));return c.valid&&!strcmp(c.nodes[0].name,name);}
static unsigned field(uint64_t obj,const char *name,const char *type,unsigned bytes){
 uint64_t cls=q(obj+0x58);unsigned total=0;rd(cls+0x80,&total,4);
 for(unsigned depth=0;cls && depth<16;depth++,cls=q(cls+0x68)){
  uint64_t p=q(cls+0x78);
  for(unsigned i=0;p && i<2048;i++,p=q(p+0x70)){
   struct world_result a=wdecode(rd,0x100000000ull,p);
   if(!a.valid)break;
   if(!strcmp(a.nodes[0].name,name)){
    unsigned offset=0,size=0;rd(p+0x8c,&offset,4);rd(p+0x7c,&size,4);
    if(!isclass(p,type)||size!=bytes||!offset||offset>total||bytes>total-offset)exit(5);
    return offset;
   }
  }
 }
 exit(6);
}
static void hex(const unsigned char *b,unsigned n){for(unsigned i=0;i<n;i++)printf("%02x",b[i]);}
int main(int argc,char **argv){
 if(argc!=3)return 2;target=atoi(argv[1]);base=strtoull(argv[2],0,0);
 uint64_t world=0;if(!rd(0x275a880,&world,8))return 3;
 struct world_result identity=wdecode(rd,0x100000000ull,world);
 if(!identity.valid||strcmp(identity.nodes[identity.count-1].name,"BIOA_PRO00"))return 4;
 uint64_t source=q(q(0x27569a8)+0x1f0);if(!isclass(source,"SFXSaveGame"))return 7;
 unsigned mapoff=field(source,"m_sMapName","StrProperty",16);uint64_t map=q(source+mapoff);unsigned n=0;rd(source+mapoff+8,&n,4);
 uint16_t text[9];if(n!=9||!rd(map,text,sizeof text))return 8;const char expected[]="MapNOR01";
 for(unsigned i=0;i<9;i++)if(text[i]!=(unsigned char)expected[i])return 9;
 uint64_t level=q(world+0x90),actors=q(level+0x68),controller=0;unsigned count=0;rd(level+0x70,&count,4);if(count>4096)return 10;
 for(unsigned i=0;i<count;i++){uint64_t a=q(actors+8ull*i);if(isclass(a,"BioPlayerController")){if(controller)return 11;controller=a;}}
 if(!controller)return 12;
 unsigned poff=field(controller,"Pawn","ObjectProperty",8);uint64_t pawn=q(controller+poff);if(!isclass(pawn,"SFXPawn_Player"))return 13;
 unsigned coff=field(pawn,"Controller","ObjectProperty",8);if(q(pawn+coff)!=controller)return 14;
 unsigned loc=field(pawn,"Location","StructProperty",12),rot=field(pawn,"Rotation","StructProperty",12);
 unsigned char saved[24],applied[24];if(!rd(source+0x500,saved,24)||!rd(pawn+loc,applied,12)||!rd(pawn+rot,applied+12,12))return 15;
 if(memcmp(saved,applied,24))return 16;
 struct timespec now;clock_gettime(CLOCK_MONOTONIC,&now);
 printf("{\"status\":\"PASS_TYPED_RESTORATION\",\"pid\":%d,\"monotonic\":%lld,\"world\":\"0x%llx\",\"base_package\":\"BIOA_PRO00\",\"source\":\"0x%llx\",\"map_field\":%u,\"logical_map\":\"MapNOR01\",\"controller\":\"0x%llx\",\"pawn\":\"0x%llx\",\"controller_pawn_offset\":%u,\"pawn_controller_offset\":%u,\"location_offset\":%u,\"rotation_offset\":%u,\"source_transform_offset\":1280,\"transform_hex\":\"",target,(long long)now.tv_sec,(unsigned long long)world,(unsigned long long)source,mapoff,(unsigned long long)controller,(unsigned long long)pawn,poff,coff,loc,rot);hex(applied,24);puts("\",\"property_metadata_checked\":true}");return 0;
}
