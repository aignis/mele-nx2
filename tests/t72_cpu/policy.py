from pathlib import Path
import subprocess,json,hashlib
r=Path(__file__).resolve().parents[2];o=r/'out/t72_cpu/final/policy';o.mkdir(parents=True,exist_ok=True)
results=[]
for label,tree in [('base72',Path('/home/icasula/e2-t72-all-in-one')),('candidate',r)]:
 s=(tree/'runtime/switch/source/lift_dispatch.c').read_text();body=s[s.index('static void lift_fast_init(void)'):s.index('\n/* GOT/slot patching')]
 pre=r"""
 #include <stdint.h>
 #include <stddef.h>
 #include <string.h>
 #include <stdlib.h>
 #include <stdio.h>
 #define FAST_TABLE_SIZE 8192u
 typedef struct {uint64_t guest_entry;const char *resolved_name;} Me1Import;
 typedef uint64_t(*FastHleFn)(uint8_t*,uint64_t,uint64_t,uint64_t);
 uintptr_t lift_fast_tbl[FAST_TABLE_SIZE];uint64_t lift_fast_plt_base,lift_fast_tbl_count;
 unsigned lift_fast_hle_enabled,lift_fast_diag_block;int stats,diag;
 int *lift_fast_heap_stats_ptr;
 #define lift_heap_stats_on stats
 int lift_diag_enabled(void){return diag;}
 #define FN(N) uint64_t lift_fast_##N(uint8_t*a,uint64_t b,uint64_t c,uint64_t d){return b;}
 FN(memcpy) FN(memmove) FN(memset) FN(wcscmp) FN(heap_malloc) FN(heap_free)
 FN(threadid) FN(timecounter) FN(heap_realloc) FN(heap_calloc) FN(memcmp) FN(strlen) FN(wcslen)
 Me1Import me1_import_map[]={{0x100,"memcpy"},{0x110,"malloc"},{0x120,"strlen"},{0x130,"unknown"}};
 size_t me1_import_map_count=4;
 """
 post=r"""
 int main(void){
  const char *env[]={NULL,"","0","1","10","11","true"};unsigned cases=0,failures=0;
  for(unsigned i=0;i<7;i++)for(stats=0;stats<2;stats++)for(diag=0;diag<2;diag++)for(unsigned tier=0;tier<2;tier++){
   if(env[i])setenv("ME1_FAST_HLE",env[i],1);else unsetenv("ME1_FAST_HLE");
   setenv("ME1_FAST_TIER2",tier?"1":"0",1);
   lift_fast_hle_enabled=9;memset(lift_fast_tbl,0xff,sizeof lift_fast_tbl);lift_fast_init();
   unsigned expected=(!stats && (!env[i] || !strcmp(env[i],"1")));
   if(lift_fast_hle_enabled!=expected)failures++;
   if(lift_fast_diag_block!=(unsigned)diag || lift_fast_plt_base!=0x100 || lift_fast_tbl_count!=4 || lift_fast_tbl[3]!=0 || !lift_fast_tbl[0] || !lift_fast_tbl[1] || (!!lift_fast_tbl[2])!=tier)return 2;
   cases++;
  }
  printf("HLE_POLICY cases=%u enabled_failures=%u\n",cases,failures);return failures?1:0;
 }
 """
 (o/'policy.c').write_text(pre+body+post)
 for tag,flags,want in [(label,['-DLIFT_NOLOG','-DLIFT_TRACE_RING=0'],0)]:
  exe=o/tag;cmd=['aarch64-linux-gnu-gcc','-static','-O2','-D__SWITCH__','-DME1_FAST_HLE=1',*flags,str(o/'policy.c'),'-o',str(exe)]
  x=subprocess.run(cmd,capture_output=True,text=True);assert x.returncode==0,x.stderr
  x=subprocess.run(['qemu-aarch64-static',str(exe)],capture_output=True,text=True,timeout=20);assert x.returncode==want,(tag,x.stdout,x.stderr)
  results.append(dict(tag=tag,command=cmd,rc=x.returncode,stdout=x.stdout));print(tag,x.stdout.strip())
(o/'results.json').write_text(json.dumps(results,indent=2));print('POLICY72_PASS 112 cases total, default on, exact environment and stats veto preserved')
