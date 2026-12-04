#include <stdint.h>
#include <string.h>
#include <stdio.h>
#define W_NODES 32
#define W_CHARS 128
struct wnode { uint64_t object,outer,entry; uint32_t id,number; char name[W_CHARS*4+32]; };
struct world_result { uint64_t world; unsigned count; int valid; const char *error; struct wnode nodes[W_NODES]; };
typedef int (*wreader)(uint64_t,void*,size_t);
static int wrange(uint64_t a,size_t n,uint64_t size) { return a && a<=size && n<=size-a; }
static int wname(wreader rd,uint64_t size,struct wnode *n,const char **err) {
 uint64_t chunk=0;uint8_t flags;unsigned pos=0;uint64_t slot=0x263cea0ull+8*(n->id>>29);
 if(!wrange(slot,8,size)||!rd(slot,&chunk,8)||!chunk||chunk>size|| (n->id&0x1fffffff)>size-chunk) { *err="chunk_range_or_unreadable";return 0; }
 n->entry=chunk+(n->id&0x1fffffff);
 if(!wrange(n->entry,12,size)||!rd(n->entry+3,&flags,1)) { *err="entry_range_or_unreadable";return 0; }
 unsigned width=(flags&0x40)?2:1;
 for(unsigned i=0;i<W_CHARS;i++) {
  uint16_t c=0;uint64_t at=n->entry+12+(uint64_t)i*width;
  if(!wrange(at,width,size)||!rd(at,&c,width)) { *err="text_range_or_unreadable";return 0; }
  if(!c) { n->name[pos]=0;if(n->number) snprintf(n->name+pos,sizeof(n->name)-pos,"_%u",n->number-1);return 1; }
  uint32_t cp=c;
  if(width==2 && c>=0xd800 && c<=0xdbff) {
   uint16_t lo=0;if(++i>=W_CHARS||!wrange(at+2,2,size)||!rd(at+2,&lo,2)||lo<0xdc00||lo>0xdfff) { *err="invalid_utf16";return 0; }
   cp=0x10000+((c-0xd800)<<10)+(lo-0xdc00);
  } else if(width==2 && c>=0xdc00 && c<=0xdfff) { *err="invalid_utf16";return 0; }
  if(width==1 && cp>127) { *err="invalid_ascii";return 0; }
  if(cp<0x80) n->name[pos++]=cp;
  else if(cp<0x800) { n->name[pos++]=0xc0|(cp>>6);n->name[pos++]=0x80|(cp&63); }
  else if(cp<0x10000) { n->name[pos++]=0xe0|(cp>>12);n->name[pos++]=0x80|((cp>>6)&63);n->name[pos++]=0x80|(cp&63); }
  else { n->name[pos++]=0xf0|(cp>>18);n->name[pos++]=0x80|((cp>>12)&63);n->name[pos++]=0x80|((cp>>6)&63);n->name[pos++]=0x80|(cp&63); }
 }
 *err="name_length_limit";return 0;
}
static struct world_result wdecode(wreader rd,uint64_t size,uint64_t world) {
 struct world_result r={.world=world,.error="null_world"};uint64_t obj=world;
 for(unsigned i=0;obj && i<W_NODES;i++) {
  if(!wrange(obj,0x58,size)) {r.error="object_range";return r;}
  for(unsigned j=0;j<i;j++) if(r.nodes[j].object==obj) {r.error="outer_cycle";return r;}
  struct wnode *n=&r.nodes[i];n->object=obj;r.count=i+1;
  if(!rd(obj+0x48,&n->outer,8)||!rd(obj+0x50,&n->id,4)||!rd(obj+0x54,&n->number,4)) {r.error="object_unreadable";return r;}
  if(!wname(rd,size,n,&r.error))return r;
  obj=n->outer;
  if(!obj) {r.valid=1;r.error="ok";return r;}
 }
 if(obj)r.error="outer_depth_limit";
 return r;
}
