#pragma once
/* Additive encoding for the existing STALL observer/sink, not a logger.
 * Caller captures before tick_end; only then formats and writes. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "lift_yield_probe.h"
#ifdef LIFT_YIELD_PROBE
#define YP_PERSIST_LINE 640u
#define YP_PERSIST_CHUNK 6u
static uint64_t yp_persist_hash(uint64_t h,const char *line) {
 for(size_t i=0;i<strlen(line);++i) { h^=(unsigned char)line[i]; h*=UINT64_C(1099511628211); }
 h^='\n';return h*UINT64_C(1099511628211);
}
static int yp_persist_build(const char *build) {
 if(!build)return 0;
 size_t i=0;
 for(;i<64 && build[i];++i) {
  unsigned char c=(unsigned char)build[i];
  if(!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='_'||c=='-'||c=='.'))return 0;
 }
 return i>0 && i<64 && !build[i];
}
/* Complete only when every call, including END, succeeded. No retry. */
static int lift_yp_persist_emit(const char *build,uint64_t run,uint64_t seq,
 uint64_t begin,uint64_t end,int status,const LiftYieldSnapshot *live,
 const LiftYieldSnapshot *fiber,const LiftHleSnapshot *hle,
 int (*sink)(const char *,void *),void *context) {
 static const char *names[]={"live_generation","fiber_generation","hle_generation",
#define YP_NAME(n) "yp_" #n,
 LIFT_YP_FIELDS(YP_NAME)
#undef YP_NAME
#define YP_HLE_NAME(n) "hle_" #n,
 LIFT_HLE_FIELDS(YP_HLE_NAME)
#undef YP_HLE_NAME
 };
 uint64_t values[]={live->generation,fiber->generation,hle->generation,
#define YP_VALUE(n) live->value.n,
 LIFT_YP_FIELDS(YP_VALUE)
#undef YP_VALUE
#define YP_HLE_VALUE(n) hle->value.n,
 LIFT_HLE_FIELDS(YP_HLE_VALUE)
#undef YP_HLE_VALUE
 };
 const unsigned count=sizeof(values)/sizeof(values[0]);
 const unsigned parts=(count+YP_PERSIST_CHUNK-1)/YP_PERSIST_CHUNK;
 if(!yp_persist_build(build)||!run||!seq||begin>end||status<0||status>2)return 0;
 if(status!=1) for(unsigned i=0;i<count;++i)if(values[i])return 0;
 char line[YP_PERSIST_LINE];
 int n=snprintf(line,sizeof line,"YIELD_CAPTURE build=%s run=%llu seq=%llu schema=1 probe=2 status=%u tick_begin=%llu tick_end=%llu parts=%u values=%u",
 build,(unsigned long long)run,(unsigned long long)seq,(unsigned)status,
 (unsigned long long)begin,(unsigned long long)end,parts,count);
 if(n<0||(size_t)n>=sizeof line)return 0;
 uint64_t hash=yp_persist_hash(UINT64_C(14695981039346656037),line);
 if(!sink(line,context))return 0;
 for(unsigned part=0;part<parts;++part) {
  n=snprintf(line,sizeof line,"YIELD_DATA build=%s run=%llu seq=%llu part=%u",build,(unsigned long long)run,(unsigned long long)seq,part);
  if(n<0||(size_t)n>=sizeof line)return 0;
  size_t used=(size_t)n;
  for(unsigned i=part*YP_PERSIST_CHUNK;i<count&&i<(part+1)*YP_PERSIST_CHUNK;++i) {
   n=snprintf(line+used,sizeof line-used," %s=%llu",names[i],(unsigned long long)values[i]);
   if(n<0||(size_t)n>=sizeof line-used)return 0;
   used+=(size_t)n;
  }
  hash=yp_persist_hash(hash,line);
  if(!sink(line,context))return 0;
 }
 n=snprintf(line,sizeof line,"YIELD_END build=%s run=%llu seq=%llu parts=%u values=%u checksum=%llu io_ok=1",build,(unsigned long long)run,(unsigned long long)seq,parts,count,(unsigned long long)hash);
 return n>=0&&(size_t)n<sizeof line&&sink(line,context);
}
#endif
