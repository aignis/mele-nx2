"""Exercise the exact inserted hook generator and C observer under QEMU."""
import os,re,json,subprocess,hashlib,resource
from pathlib import Path
from transform import hook,transform
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2406');B=Path('/tmp/me1-build/t2406');B.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 sites=json.loads((O/'sites.json').read_text());asm='.text\n';selected=[]
 for name,pc in [('enter',0x8fdd2a),('publish',0x8fdf79),('leave',0x8fdf80),('ret',0x8fd777),('reset',0x8fd732)]:
  row=next(x for x in sites if x['pc']==hex(pc));reg=row['value_register'];injected=hook(row['event'],pc,reg)
  assert injected in (O/'sources'/row['chunk'].replace('.o','.s')).read_text()
  asm+='\n.global test_'+name+'\ntest_'+name+':\n    sub sp, sp, #96\n'
  asm+=''.join(f'    stp x{i}, x{i+1}, [sp, #{(i-19)*8}]\n' for i in range(19,31,2))
  asm+='    mov x28, x0\n    movz x12, #0x77a8\n    movk x12, #0x274, lsl #16\n'
  if reg!='xzr':asm+=f'    mov {reg}, x1\n'
  asm+=injected
  asm+=''.join(f'    ldp x{i}, x{i+1}, [sp, #{(i-19)*8}]\n' for i in range(19,31,2))
  asm+='    add sp, sp, #96\n    ret\n';selected.append(row)
 init_source=next((O/'sources'/r['chunk'].replace('.o','.s')).read_text() for r in sites if r['pc']=='0x8fdf80')
 init_block=next(b for b in re.split(r'(?=    // 0x[0-9a-f]+:)',init_source) if b.startswith('    // 0x8f6ad8:'))
 assert 'T2406 observer' not in init_block
 assert not any(r['pc']=='0x8f6ad8' for r in sites)
 # Execute the actual initializer lowering with x28 supplied by the bank.
 asm+='\n.global test_init\ntest_init:\n    str x28, [sp, #-16]!\n    mov x28, x0\n'+init_block+'    ldr x28, [sp], #16\n    ret\n'
 asm+='\n.section .note.GNU-stack,"",%progbits\n';(B/'bank.S').write_text(asm)
 c=r'''
#define _GNU_SOURCE
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <pthread.h>
#include <sys/resource.h>
extern void test_init(void*);
extern void test_enter(void*,uint64_t),test_publish(void*,uint64_t),test_leave(void*,uint64_t),test_ret(void*,uint64_t),test_reset(void*,uint64_t);
static void *arena;static void put(unsigned off,uint64_t v){*(uint64_t*)((char*)arena+off)=v;}
static void *other(void *p){test_enter(arena,0);return p;}
int main(int argc,char **argv){
 struct rlimit lim={0,0};setrlimit(RLIMIT_CORE,&lim);
 arena=calloc(1,0x2748000);put(0x2747798,0x1000);put(0x27477a0,0x201000);put(0x27477a8,0x1000);put(0x27477b8,0x1000);
 const char *mode=argc>1?argv[1]:"valid";
 test_init(arena);
 if(!strcmp(mode,"unmatched_release")){test_leave(arena,0);return 0;}
 if(!strcmp(mode,"range")){put(0x27477a8,0);test_enter(arena,0);return 0;}
 test_enter(arena,0);
 if(!strcmp(mode,"reentry")){test_enter(arena,0);return 0;}
 if(!strcmp(mode,"overlap")){pthread_t t;pthread_create(&t,0,other,0);pthread_join(t,0);return 0;}
 if(!strcmp(mode,"live")){put(0x27477b8,0x1010);test_publish(arena,0x1020);return 0;}
 if(!strcmp(mode,"unowned")){test_leave(arena,0);test_publish(arena,0x1010);return 0;}
 if(!strcmp(mode,"release")){test_leave(arena,0);test_leave(arena,0);return 0;}
 if(!strcmp(mode,"W")){test_publish(arena,0x1000);return 0;}
 if(!strcmp(mode,"R")){test_ret(arena,0);return 0;}
 if(!strcmp(mode,"past_W")){put(0x27477a8,0x1010);test_ret(arena,32);return 0;}
 if(!strcmp(mode,"early_reset")){test_reset(arena,0x1000);return 0;}
 if(!strcmp(mode,"reset")){test_reset(arena,0x1001);return 0;}
 test_publish(arena,0x201000);put(0x27477a8,0x201000);test_leave(arena,0);
 test_ret(arena,0x200000);put(0x27477b8,0x201000);
 test_enter(arena,0);test_publish(arena,0x1010);put(0x27477a8,0x1010);test_leave(arena,0);
 test_reset(arena,0x1000);put(0x27477b8,0x1000);test_ret(arena,16);put(0x27477b8,0x1010);
 puts("BANK_PASS initialization_reserve_publish_release=1 full_tail_padding_wrap_reuse=1");return 0;
}
'''
 (B/'bank.c').write_text(c);exe=O/'witness-bank';cmd=['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-march=armv8.4-a','-mno-outline-atomics',str(B/'bank.c'),str(B/'bank.S'),str(O/'objects/witness.o'),'-o',str(exe)]
 subprocess.run(cmd,check=True,capture_output=True);rows=[]
 causes={'unmatched_release':'release_without_owner','past_W':'R_sequence','early_reset':'R_reset','live':'W_sequence_or_live_overlap','unowned':'publication_without_owner','release':'release_without_owner','range':'cursor_range','reentry':'producer_reentry','overlap':'producer_overlap','W':'W_sequence_or_live_overlap','R':'R_sequence','reset':'R_reset'}
 for active in (None,False,True):
  for scenario in ['valid','init_then_publish',*causes]:
   env=dict(os.environ);env.pop("ME1_RING_WITNESS",None)
   if active is not None:env["ME1_RING_WITNESS"]=str(int(bool(active)))
   p=subprocess.run(['qemu-aarch64-static','-cpu','max',str(exe),scenario],env=env,capture_output=True,text=True,timeout=20)
   output=p.stdout+p.stderr;expected=active and scenario not in ['valid','init_then_publish']
   assert f'RING_WITNESS active={int(bool(active))}' in output
   if expected:
    assert p.returncode!=0 and 'cause='+causes[scenario] in output and re.search(r'tid=\d+ owner=\d+ PC=0x[0-9a-f]+ W=0x[0-9a-f]+ R=0x[0-9a-f]+',output),(scenario,p.returncode,output)
   else:assert p.returncode==0 and 'RING_INVARIANT_FAIL' not in output,(scenario,output)
   trace=O/f'bank-{str(active)}-{scenario}.log';trace.write_text(output)
   rows.append(dict(active=active,scenario=scenario,rc=p.returncode,trace=str(trace),sha256=sha(trace)))
 result=dict(status='PASS_IDENTICAL_GAME_HOOK_PATH_QEMU',selected_sites=selected,runs=rows,command=cmd,binary_sha256=sha(exe),selected_witness_object=dict(path=str(O/'objects/witness.o'),sha256=sha(O/'objects/witness.o')),inputs={str(p):sha(p) for p in [B/'bank.c',B/'bank.S',W/'scripts/t2406/witness.c']},limits=['Hook generator and observer identical to instrumented game; bank supplies synthetic cursors, not guest enqueue execution','QEMU checks activation and failures, not native timing or weak memory'])
 (O/'bank-results.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS',len(rows),'cases: default/OFF/ON initialization + valid wrap and twelve explicit invariant failures')
if __name__=='__main__':main()
