#pragma once
#include "lift_hle_counts.h"
#ifdef LIFT_HLE_COUNTS
#ifndef __linux__
#error LIFT_HLE_COUNTS currently requires Linux principal TID identity
#endif
#include <sys/syscall.h>
#include <unistd.h>
#include <string.h>
extern int me1_current_slot(void);
static LiftHleCounts lhc;
static _Thread_local unsigned lhc_owner,lhc_phase;
static _Thread_local LiftHleCountRow *lhc_row;
static unsigned lhc_on;
static int lhc_main(void) { return lhc_owner && me1_current_slot()==-1; }
int lift_hle_counts_begin(void) {
 if(me1_current_slot()!=-1 || syscall(SYS_gettid)!=getpid() || lhc_on || lhc_row) return -1;
 uint64_t generation=lhc.generation+1;
 memset(&lhc,0,sizeof lhc); lhc.generation=generation;
 lhc.tid=(uint64_t)syscall(SYS_gettid);lhc_owner=1;lhc_on=1;return 0;
}
int lift_hle_counts_end(void) { if(!lhc_main())return -1;lhc_on=0;return 0; }
int lift_hle_counts_read(LiftHleCounts *out) {
 if(!out || !lhc_main() || lhc_on)return -1;*out=lhc;return 0;
}
void lift_hle_counts_enter(uint64_t identity,uint64_t site,const char *name,unsigned route,LiftHleCountScope *s) {
 *s=(LiftHleCountScope){lhc_row,lhc_phase,lhc_main()?lhc.generation:0};
 lhc_row=0;lhc_phase=LHC_NONE;
 if(!lhc_main() || !lhc_on || route>=LHC_ROUTES)return;
 unsigned h=(unsigned)((identity>>3)^site^(site>>12))&(LIFT_HLE_COUNT_ROWS-1);
 for(unsigned j=0;j<8;j++) {
  LiftHleCountRow *r=&lhc.rows[(h+j)&(LIFT_HLE_COUNT_ROWS-1)];
  if(!r->calls[0]&&!r->calls[1]&&!r->calls[2]) {r->identity=identity;r->site=site;r->name=name;++lhc.used;}
  if(r->identity==identity && r->site==site) {++r->calls[route];lhc_row=r;return;}
 }
 ++lhc.dropped;
}
void lift_hle_counts_leave(const LiftHleCountScope *s) {
 lhc_row=lhc_main()&&s->generation==lhc.generation?s->previous:0;lhc_phase=s->previous_phase;
}
void lift_hle_counts_service(const char *name,LiftHleCountScope *s) {
 if(lhc_main() && lhc_on && lhc_row && lhc_row->name==name) {
  *s=(LiftHleCountScope){lhc_row,lhc_phase,lhc.generation};return;
 }
 lift_hle_counts_enter((uint64_t)(uintptr_t)name,0,name,LHC_GENERAL,s);
}
void lift_hle_counts_name(const char *name,int hit) {
 if(!lhc_main()||!lhc_on||!lhc_row)return;
 lhc_row->name=name;if(hit)++lhc_row->cache_hit;else ++lhc_row->cache_miss;
}
unsigned lift_hle_counts_phase(unsigned phase) { unsigned old=lhc_phase;lhc_phase=phase;return old; }
void lift_hle_counts_pointer(int hit) {
 if(!lhc_main()||!lhc_on||!lhc_row)return;
 if(hit)++lhc_row->pointer_hit;else ++lhc_row->pointer_miss;
}
void lift_hle_counts_compare(int prefix,int match) {
 if(!lhc_main()||!lhc_on||!lhc_row||lhc_phase>2)return;
 if(prefix)++lhc_row->prefix[lhc_phase];else ++lhc_row->eq[lhc_phase];
 if(match)++lhc_row->matches[lhc_phase];
}
/* Fast entries use the same PLT-site key. Name lookup is diagnostic-only and
 * bounded by the existing immutable import map; only when explicitly armed. */
void lift_hle_counts_fast(uint64_t site,unsigned fallback) {
 if(!lhc_main()||!lhc_on)return;
 const char *name=0;
 for(size_t i=0;i<me1_import_map_count;i++)if(me1_import_map[i].guest_entry==site){name=me1_import_map[i].resolved_name;break;}
 LiftHleCountScope s;lift_hle_counts_enter(0,site,name,fallback?LHC_FAST_FALLBACK:LHC_FAST,&s);lift_hle_counts_leave(&s);
}
#endif
