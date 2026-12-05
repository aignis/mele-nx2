"""Initialize the real provider, then run actual terminal trampoline; no manual table activation."""
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent/'t1816';s=(P/'paired-fixture.c').read_text();s=s[:s.index('static uint64_t oracle(')]
s+=r'''
extern int lift_patch_imports(void);
static unsigned cases;
static void check_call(unsigned active,uint64_t a,uint64_t b,uint64_t n,uint64_t expected,unsigned invalid){
 unsigned f=lift_fast_hle_calls,sl=lift_hle_calls,l=locks,u=unlocks,h=hle_guard_hits;unsigned long long tc=lift_tier2_counts[4];unsigned char *ctx=(unsigned char*)lift_guest_context_current();ctx[0x9c]=ctx[0x9d]=ctx[0x9e]=1;
 errno=77;assert(test_enter_trampoline(guest,0x1000,a,b,n)==expected);assert(errno==77 && !hle_depth);assert(lift_fast_hle_calls==f+active && lift_hle_calls==sl+!active);assert(locks==l+!active && unlocks==u+!active);assert(hle_guard_hits==h+invalid && lift_tier2_counts[4]==tc+active);for(unsigned i=0;i<7;i++)if(i!=4)assert(!lift_tier2_counts[i]);assert(ctx[0x9c]==1 && ctx[0x9d]==1 && ctx[0x9e]==1);cases++;
}
static void init(const char*value){if(value)setenv("ME1_FAST_MEMCMP",value,1);else unsetenv("ME1_FAST_MEMCMP");assert(!lift_patch_imports());lift_fast_trace_left=0;}
int main(int argc,char**argv){assert(argc==2 && lift_terminal_init(argv[1],"T1828","activation"));guest=calloc(1,4096);assert(guest);setenv("ME1_FAST_HLE","1",1);unsetenv("ME1_FAST_TIER2");
 const char *values[]={0,"0","1","0",0,"","01","10","true","1 "," 1"};
 for(unsigned i=0;i<sizeof(values)/sizeof(*values);i++){
  const char*v=values[i];unsigned selected=v?(!strcmp(v,"1")):
#if defined(ME1_FAST_MEMCMP_DEFAULT) && ME1_FAST_MEMCMP_DEFAULT
  1;
#else
  0;
#endif
  init(v);assert((lift_fast_tbl[0]!=0)==selected);if(selected)assert(lift_fast_tbl[0]==(uintptr_t)lift_fast_memcmp);assert(lift_fast_plt_base==0x1000 && lift_fast_tbl_count==1);
#ifdef ME1_HLE_HISTORY
  unsigned active=0;assert(!lift_fast_hle_enabled);
#else
  unsigned active=selected;assert(lift_fast_hle_enabled);
#endif
  guest[64]=1;guest[80]=2;check_call(active,64,80,1,UINT64_MAX,0);guest[64]=255;guest[80]=1;check_call(active,64,80,1,254,0);check_call(active,64,64,1,0,0);check_call(active,64,80,0,0,0);check_call(active,UINT64_MAX,80,0,0,1);check_call(active,64,80,UINT64_MAX,0,1);
  lift_terminal_record("activation_state",v,v?strlen(v):0);
 }
 init("1");int stats=0;lift_fast_heap_stats_ptr=&stats;
 for(unsigned gate=0;gate<5;gate++){
  init("1");lift_fast_heap_stats_ptr=&stats;lift_hle_limit=lift_fast_diag_block=stats=0;
  if(gate==0)lift_fast_hle_enabled=0;if(gate==1)lift_fast_trace_left=1;if(gate==2)lift_hle_limit=UINT32_MAX;if(gate==3)lift_fast_diag_block=1;if(gate==4)stats=1;
  guest[64]=1;guest[80]=2;check_call(0,64,80,1,UINT64_MAX,0);
 }
 lift_hle_limit=lift_fast_diag_block=stats=0;init("0");check_call(0,64,80,1,UINT64_MAX,0);assert(!lift_fast_tbl[0]);lift_terminal_record("activation_complete",0,0);
 printf("ACTIVE_BRIDGE_PASS cases=%u fast=%u slow=%u guards=%u explicit0_restores_OFF gates5 tier2_other6_zero history_checked\n",cases,lift_fast_hle_calls,lift_hle_calls,hle_guard_hits);return 0;}
''';(H/'activation-fixture.c').write_text(s)
# Use the sealed 12-entry identity table to prove no other tier2 selection changes.
s=(P/'selector.c').read_text();s=s[:s.index('int main(void)')]+r'''
int main(void){setenv("ME1_FAST_HLE","1",1);unsetenv("ME1_FAST_TIER2");setenv("ME1_FAST_MEMCMP","0",1);CHECK(!lift_patch_imports());uintptr_t baseline[12];for(unsigned i=0;i<12;i++)baseline[i]=lift_fast_tbl[i];CHECK(!baseline[7]);
const char*values[]={0,"0","1","0",0,"","01","10","true","1 "," 1"};
for(unsigned k=0;k<sizeof(values)/sizeof(*values);k++){const char*v=values[k];unsigned selected=v?(!strcmp(v,"1")):
#if defined(ME1_FAST_MEMCMP_DEFAULT) && ME1_FAST_MEMCMP_DEFAULT
1;
#else
0;
#endif
if(v)setenv("ME1_FAST_MEMCMP",v,1);else unsetenv("ME1_FAST_MEMCMP");CHECK(!lift_patch_imports());for(unsigned i=0;i<12;i++)if(i!=7)CHECK(lift_fast_tbl[i]==baseline[i]);CHECK((lift_fast_tbl[7]!=0)==selected);if(selected){extern uint64_t lift_fast_memcmp(uint8_t*,uint64_t,uint64_t,uint64_t);CHECK(lift_fast_tbl[7]==(uintptr_t)lift_fast_memcmp);}}
setenv("ME1_FAST_TIER2","1",1);CHECK(!lift_patch_imports());for(unsigned i=5;i<12;i++)CHECK(lift_fast_tbl[i]);
#ifdef ME1_HLE_HISTORY
CHECK(!lift_fast_hle_enabled);
#endif
puts("ACTIVE_SELECTOR_PASS absent/0/1/control_OFF other11unchanged tier2_compatible");return 0;}
''';(H/'selector.c').write_text(s);print('BANK_SOURCES_PREPARED')
