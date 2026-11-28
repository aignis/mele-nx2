"""T874: compare installed70 policy, relocation targets and real production fast initializer."""
from pathlib import Path
import sys,subprocess,json,hashlib,re
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'tests/t823'))
from elf import sections
n='77' if 't77b' in str(r) else '80';t='t823' if n=='77' else 't80';o=r/'out/t874';o.mkdir(exist_ok=True)
reference=Path('/home/icasula/e2-t735-nro70-audio-observable/runtime/switch/build-70-audio-observable-ME1/lift_dispatch.o')
previous=r/'out'/t/'final/runtime/build-runtime-lift-gfx/lift_dispatch.o'
corrected=o/'final/runtime/build-runtime-lift-gfx/lift_dispatch.o'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
sec='.text.lift_patch_imports'
assert len(sections(reference)[sec])//4==301 and len(sections(previous)[sec])//4==315
assert sections(reference)[sec]==sections(corrected)[sec],'different instruction bytes'
def relocs(p):
 s=subprocess.check_output([objdump,'-r',str(p)],text=True).split('RELOCATION RECORDS FOR ['+sec+']:')[1].split('\n\n')[0]
 def target(m):
  name=m[1];off=int(m[2] or '0',16);data=sections(p)[name][off:];return 'STRING:'+repr(data.split(b'\0')[0])
 return re.sub(r'(\.rodata\.str[\w.]+)(?:\+0x([0-9a-f]+))?',target,s)
assert relocs(reference)==relocs(corrected),'different resolved relocation targets'
(o/'relocations-normalized.txt').write_text(relocs(corrected))
rows=json.loads((o/'final/runtime.json').read_text())['objects']
audit=json.loads((o/'final/compiler-audit/lift_dispatch.o.json').read_text());m=audit['macros'];assert 'LIFT_NOLOG' not in m and m['LIFT_TRACE_RING']=='1' and m['ME1_FAST_HLE']=='0' and m['ME1_HOST_IMPORT_BUFFERS']=='1'
for row in rows:
 m2=json.loads((o/'final/compiler-audit'/(row['name']+'.json')).read_text())['macros'];assert m2['LIFT_T73_SIX_CORE']=='1' and m2['ME1_FAST_HLE']=='0' and m2['LIFT_RECIPE_HEAP']=='1'
# Production function source, no hand-reimplementation of the enable predicate.
s=(r/'runtime/switch/source/lift_dispatch.c').read_text();start=s.index('static void lift_fast_init(void)');end=s.index('\n/* GOT/slot patching',start);body=s[start:end]
s70=subprocess.check_output(['git','-C',str(r),'show','3e9e0ba6:runtime/switch/source/lift_dispatch.c'],text=True)
assert body==s70[s70.index('static void lift_fast_init(void)'):s70.index('\n/* GOT/slot patching')]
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
  if(lift_fast_hle_enabled)failures++;
  if(lift_fast_diag_block!=(unsigned)diag || lift_fast_plt_base!=0x100 || lift_fast_tbl_count!=4 || lift_fast_tbl[3]!=0 || !lift_fast_tbl[0] || !lift_fast_tbl[1] || (!!lift_fast_tbl[2])!=tier)return 2;
  cases++;
 }
 printf("HLE_POLICY cases=%u enabled_failures=%u\n",cases,failures);return failures?1:0;
}
"""
(o/'policy.c').write_text(pre+body+post)
results=[]
for tag,flags,want in [('corrected',['-DLIFT_TRACE_RING=1','-DME1_HOST_IMPORT_BUFFERS=1'],0),('previous-negative',['-DLIFT_NOLOG','-DLIFT_TRACE_RING=0'],1)]:
 exe=o/tag;cmd=['aarch64-linux-gnu-gcc','-static','-O2','-D__SWITCH__','-DME1_FAST_HLE=0',*flags,str(o/'policy.c'),'-o',str(exe)]
 x=subprocess.run(cmd,capture_output=True,text=True);assert x.returncode==0,x.stderr
 x=subprocess.run(['qemu-aarch64-static',str(exe)],capture_output=True,text=True,timeout=20);assert x.returncode==want,(tag,x.stdout,x.stderr)
 results.append(dict(tag=tag,command=cmd,rc=x.returncode,stdout=x.stdout));print(tag,x.stdout.strip())
# Exact14 additional instructions (offsets in old315-instruction object). All others
# move due CFG/register allocation; opcode301 + resolved relocations now equal70.
extra={'environment_parse':['36c','370','374','378','37c','3dc','3e0','3e4','3e8'],'heap_stats_override':['394','398','39c','3a0'],'extra_address_materialization':['388']}
dis=subprocess.check_output([objdump,'-dr','--disassemble=lift_patch_imports',str(previous)],text=True)
extra={k:[next(l.strip() for l in dis.splitlines() if re.match(r'^\s*'+a+r':',l)) for a in v] for k,v in extra.items()};assert sum(map(len,extra.values()))==14
(o/'analysis.json').write_text(json.dumps(dict(task='T874',function='lift_patch_imports (inlined lift_fast_init)',cause='installed70 dispatcher built with no LIFT_NOLOG and ring1; initial77b/80b NOLOG+ring0 allowed environment enable despite default FAST_HLE0. Not an ABI3 effect.',counts=[301,315,301],exact_instruction_bytes_equal70=True,resolved_relocations_equal70=True,extra14=extra,extra14_effect='nine env parse instructions allow only exact string1; four heap-stat instructions disable when stats active; one extra address materialization. No context/x18 operations.',regression=results,reference=dict(object=str(reference),sha256=sha(reference),compile_profile='/home/icasula/e1-t731-audio-observable/out/t731/switch/switch-command.json'),compiler=audit['command'],source_init_identical70=True,checker_changes=False),indent=2))
print('T874_PASS exact301 instruction bytes + resolved relocations equal70;112 QEMU policies; negative rejects old profile')
