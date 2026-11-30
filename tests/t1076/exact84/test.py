
import subprocess,sys,re,json
from pathlib import Path
R=Path(__file__).resolve().parents[3];O=R/'out/t1076/exact84/test';O.mkdir(parents=True,exist_ok=True)
def run(cmd,**kw):return subprocess.run(list(map(str,cmd)),check=True,text=True,capture_output=True,**kw).stdout
raw=(R/'out/t1076/exact84/candidate.c').read_text()
# Preserve every production address and expected pointer identity. Substitute only
# symbol relocations with unique inert pointer values for a standalone lookup test.
part=raw[raw.index('const dispatch_row recomp_dispatch_rows[]'):raw.index('const size_t recomp_dispatch_count')]
rows=[(l.split('0x',1)[1].split('ull')[0],l.split('))')[1].split()[0]) for l in part.splitlines() if 'ull,' in l]
assert len(rows)>69000
raw=chr(10).join(l.replace('(void (*)(void))'+l.split('))')[1].split()[0], '(void (*)(void))(uintptr_t)0x'+l.split('0x',1)[1].split('ull')[0]) if 'ull, (void (*)(void))' in l else l for l in raw.splitlines())
fixture=r'''
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
static unsigned long notes;
void recomp_note_target(uint64_t rip,unsigned long n){(void)rip;assert((n&65535)==0);__atomic_add_fetch(&notes,1,__ATOMIC_RELAXED);}
static void *worker(void *unused){(void)unused;for(int i=0;i<65536;i++)assert(recomp_lookup_guest(1)==0);return 0;}
int main(void){
 for(size_t i=0;i<recomp_dispatch_count;i++){
  uint64_t a=recomp_dispatch_rows[i].guest_addr;
  assert(recomp_lookup_guest(a)==(void*)(uintptr_t)a);
  if(i+1==recomp_dispatch_count || a+1<recomp_dispatch_rows[i+1].guest_addr)assert(recomp_lookup_guest(a+1)==0);
 }
 assert(recomp_lookup_guest(0)==0);assert(recomp_lookup_guest(UINT64_MAX)==0);
 assert(recomp_lookup_calls==0 && notes==0);
 recomp_sample_enabled=1;
 pthread_t ts[4];for(int i=0;i<4;i++)assert(!pthread_create(&ts[i],0,worker,0));
 for(int i=0;i<4;i++)pthread_join(ts[i],0);
 assert(recomp_lookup_calls==4*65536 && notes==4);
 recomp_sample_enabled=0;worker(0);assert(recomp_lookup_calls==4*65536 && notes==4);
 recomp_sample_enabled=1;worker(0);assert(recomp_lookup_calls==5*65536 && notes==5);
 puts("LOOKUP_CORPUS_AND_SAMPLING_PASS");return 0;
}
'''
(O/'test.c').write_text(raw+fixture)
results=[]
for cc,runner,n in [('gcc',[],'host'),('aarch64-linux-gnu-gcc',['qemu-aarch64-static'],'arm')]:
 exe=O/n
 run([cc,'-O2','-static','-pthread',O/'test.c','-o',exe])
 text=run([*runner,exe]);results.append(dict(case=n,result=text.strip()));print(text.strip(),flush=True)
# Adapter is idempotent, accepts legacy and atomic source, refuses unknown layouts.
patched=run(['python3',R/'scripts/patch_dispatch_counter.py'],input=(R/'out/t1076/exact84/candidate.c').read_text())
assert patched==(R/'out/t1076/exact84/candidate.c').read_text()
bad=subprocess.run(['python3',str(R/'scripts/patch_dispatch_counter.py')],input='unknown',text=True,capture_output=True)
assert bad.returncode!=0
lift=O/'lift';lift.mkdir();(lift/'x.s').write_text(chr(10).join(['.globl _fn_0x100','.globl _fn_0x200','']))
run(['python3',R/'tools/gen_dispatch_table.py',lift,O/'tiny'])
tiny=(O/'tiny/dispatch_gen.c').read_text()
assert 'if (__atomic_load_n(&recomp_sample_enabled' in tiny
assert run(['python3',R/'scripts/patch_dispatch_counter.py'],input=tiny)==tiny
(O/'result.json').write_text(json.dumps(dict(corpus_entries=len(rows),cases=results,table_addresses_and_results=True,misses=True,sampling_threads=4,adapter_idempotent=True,unknown_rejected=True),indent=2))
