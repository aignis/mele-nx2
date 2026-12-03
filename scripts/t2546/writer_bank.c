/* Synthetic writer closure/publication/error bank; no actual coverage attestation. */
#include "lift_frame_v2.h"
#include <assert.h>
int main(int argc,char **argv){
 assert(argc==2);unsigned char f4[32]={1},backend[32]={2};Fv2Writer w;
 char path[4096];snprintf(path,sizeof path,"%s/complete",argv[1]);
 assert(!fv2_open(&w,path,f4,backend,FV2_ALL));
 uint32_t words[2]={0xc0001000,0xaaaa};uint64_t id=fv2_blob(&w,1,1,0,0x1000,words,sizeof words);assert(id);
 unsigned char pair[24];fv2_put(pair,1,8);fv2_put(pair+8,id,8);fv2_put(pair+16,0,8);uint64_t dep=w.seq;
 assert(!fv2_event(&w,FV2_SUBMIT,1,1,0,0,&dep,1,pair,sizeof pair));++w.submits;assert(!fv2_close(&w,1));
 FILE*f=fopen(path,"rb");assert(f);fclose(f);assert(fv2_open(&w,path,f4,backend,FV2_ALL));assert(fv2_close(&w,0));
 snprintf(path,sizeof path,"%s/cancel",argv[1]);assert(!fv2_open(&w,path,f4,backend,FV2_DIRECT));assert(!fv2_close(&w,0));assert(!fopen(path,"rb"));
 /* Partial collision fails without replacing preserved evidence. */
 assert(fv2_open(&w,path,f4,backend,FV2_DIRECT));assert(fv2_close(&w,0));
 snprintf(path,sizeof path,"%s/missing-coverage",argv[1]);assert(!fv2_open(&w,path,f4,backend,FV2_DIRECT));assert(fv2_close(&w,1));assert(!fopen(path,"rb"));
 snprintf(path,sizeof path,"%s/bad-dep",argv[1]);assert(!fv2_open(&w,path,f4,backend,FV2_ALL));dep=999;assert(fv2_event(&w,FV2_FLIP,1,0,0,0,&dep,1,pair,sizeof pair));assert(fv2_close(&w,1));assert(!fopen(path,"rb"));
 snprintf(path,sizeof path,"%s/write-fail",argv[1]);assert(!fv2_open(&w,path,f4,backend,FV2_ALL));fclose(w.f);w.f=fopen("/dev/full","wb");assert(w.f);fv2_blob(&w,1,1,0,0x1000,words,sizeof words);assert(fv2_close(&w,1));assert(!fopen(path,"rb"));
 puts("WRITER_OK verified_close atomic_no_replace partial_collision cancellation missing_coverage sticky_dependency_error write_failure");
}
