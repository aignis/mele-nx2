#define _GNU_SOURCE
#include "lift_hle_counts.h"
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/syscall.h>
#define SAMPLE_CONTROL
#define SAMPLE_PERIOD_NS 50000000L
extern int me1_current_slot(void);
#include "collector.h"
static LiftHleCounts snapshot;
void t923_boundary(unsigned flip){
 const char *mode=getenv("T923_HLE_COUNTS");if(!mode||*mode!='1')return;
 if(me1_current_slot()!=-1 || syscall(SYS_gettid)!=getpid())abort();
 if(flip==30){host_enable_samples();host_sample_arm();}
 else if(flip==150)host_sample_disarm();else abort();
 int rc=flip==30?lift_hle_counts_begin():lift_hle_counts_end();
 dprintf(1,"T923_BOUNDARY requested=%u acknowledged=%u tid=%ld rc=%d\n",flip,flip,syscall(SYS_gettid),rc);
 if(rc)abort();
 if(flip!=150)return;
 if(lift_hle_counts_read(&snapshot))abort();
 FILE *f=fopen("hle-counts.tsv","w");if(!f)abort();
 fprintf(f,"tid=%llu generation=%llu used=%u dropped=%llu\n",(unsigned long long)snapshot.tid,(unsigned long long)snapshot.generation,snapshot.used,(unsigned long long)snapshot.dropped);
 fprintf(f,"identity\tsite\tapi\tgeneral\tfast\tfallback\tcache_hit\tcache_miss\tpointer_hit\tpointer_miss\teq_none\teq_classify\teq_select\tprefix_none\tprefix_classify\tprefix_select\tmatch_none\tmatch_classify\tmatch_select\tindexed\tdispatch_fallback\n");
 for(unsigned i=0;i<LIFT_HLE_COUNT_ROWS;i++){LiftHleCountRow *r=&snapshot.rows[i];if(!(r->calls[0]||r->calls[1]||r->calls[2]))continue;
 fprintf(f,"%llx\t%llx\t%s",(unsigned long long)r->identity,(unsigned long long)r->site,r->name?r->name:"<unresolved>");
 const uint64_t values[]={r->calls[0],r->calls[1],r->calls[2],r->cache_hit,r->cache_miss,r->pointer_hit,r->pointer_miss,r->eq[0],r->eq[1],r->eq[2],r->prefix[0],r->prefix[1],r->prefix[2],r->matches[0],r->matches[1],r->matches[2],r->indexed,r->dispatch_fallback};
 for(unsigned j=0;j<sizeof values/sizeof values[0];j++)fprintf(f,"\t%llu",(unsigned long long)values[j]);fputc('\n',f);}
 if(fclose(f))abort();
}
