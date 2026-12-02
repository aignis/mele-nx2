from pathlib import Path
import json,hashlib,subprocess,struct,re,datetime
O=Path(__file__).resolve().parent;T=Path('/tmp/me1-build/t1860');R=O.parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
assert json.loads((O/'off-reproduction.json').read_text())['whole_file_equal']
r=json.loads((O.parent/'arm64-dead-nzcv-recipe.json').read_text());src=(O/'code_125-frozen.s').read_text();lines=src.splitlines()
# Capture exact full BLSI prefix and selected window from frozen source.
full=[x.strip() for x in lines[8747:8766] if x.strip() and not x.strip().startswith('//')]
core=full[full.index('rmif x2, #63, #2'):]
expected=['rmif x2, #63, #2','mov w19, w1','eor w24, w24, w24','mov w13, w13','mov w21, w19','lsr w21, w21, #8','mov w16, #0xff00','ands w3, w19, w16']
assert core==expected
# Fail-closed recognizer admits only this exact local window.
def admitted(seq):return seq==expected
mutants=['cset w8, cs','mrs x8, nzcv','adc x8, x8, x9','sbc x8, x8, x9','cfinv','ccmp x8, x9, #0, eq','ldr x8, [x9]','str x8, [x9]','inside:','bl helper','b outside','cbz x8, outside','mov w4, w1','mov w5, w1','strb w4, [x6, #0x9c]','.word 0','unknown x0']
neg=[]
for m in mutants:
 seq=core[:1]+[m]+core[1:];assert not admitted(seq);neg.append(m)
for killer in ['setf8 w3','setf16 w3','rmif x3, #0, #8','nop']:
 assert not admitted(core[:-1]+[killer]);neg.append('killer='+killer)
assert admitted(core)
put('negative-matcher.json',dict(status='PASS',rejected=neg,accepted_sites=1,other_inventory_sites_enabled=0,policy='Exact eight-instruction whitelist; no generalized liveness'))
# ON full object: preserve all bytes except the single selected instruction.
onlines=lines[:];assert onlines[8753].strip()==core[0];onlines[8753]='    nop';(O/'code_125-on.s').write_text('\n'.join(onlines)+'\n')
cmd=['/usr/bin/clang-19','--target=aarch64-none-elf','-march=armv8.5-a+rcpc','-c',str(O/'code_125-on.s'),'-o',str(T/'code_125-on.o')];subprocess.run(cmd,check=True)
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns)
a,ss,sy,_=ns['read'](T/'code_125-off.o');b,ts,ty,_=ns['read'](T/'code_125-on.o');assert sy==ty and ss==ts
p=ss['.text'][4]+0x6ca4;assert a[p:p+4]==bytes.fromhex('42841fba');assert b[p:p+4]==bytes.fromhex('1f2003d5');assert a[:p]==b[:p] and a[p+4:]==b[p+4:]
put('on-object.json',dict(status='PASS',command=cmd,off_sha256=sha(T/'code_125-off.o'),on_sha256=sha(T/'code_125-on.o'),only_delta='.text+0x6ca4 RMIF -> NOP',symbols_sections_relocations_identical=True))
asm=['.text']
for mode,body in [('core',core),('full',full),('consumer',core[:1]+['cset x10, cs']+core[1:]),('partial',core[:-1]+['rmif x3, #0, #8'])]:
 for on in [False,True]:
  name=mode+('_on' if on else '_off');seq=[('nop' if on and x==core[0] else x) for x in body]
  asm+=['.global '+name,'.type '+name+',%function',name+':','sub sp,sp,#96']
  asm += [f'stp x{i},x{i+1},[sp,#{(i-19)*8}]' for i in range(19,31,2)]
  asm+=['sub sp,sp,#288','str x0,[sp,#264]','ldr x1,[x0,#248]','msr nzcv,x1','mov x30,x0']
  asm += [f'ldp x{i},x{i+1},[x30,#{i*8}]' for i in range(0,30,2)]
  asm+=['ldr x30,[x30,#240]']+seq
  asm += [f'stp x{i},x{i+1},[sp,#{i*8}]' for i in range(0,30,2)]
  asm+=['str x30,[sp,#240]','mrs x1,nzcv','str x1,[sp,#248]','mov x1,sp','str x1,[sp,#256]','ldr x2,[sp,#264]']
  for i in range(33):asm += [f'ldr x1,[sp,#{i*8}]',f'str x1,[x2,#{i*8}]']
  asm+=['add sp,sp,#288']+[f'ldp x{i},x{i+1},[sp,#{(i-19)*8}]' for i in range(19,31,2)]+['add sp,sp,#96','ret','.size '+name+',.-'+name]
(O/'state.S').write_text('\n'.join(asm)+'\n')
c=r"""#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
typedef struct { uint64_t x[31],nzcv,sp; } State;
#define DECL(n) extern void n##_off(State*); extern void n##_on(State*);
DECL(core) DECL(full) DECL(consumer) DECL(partial)
static uint64_t rng=0x1860deadc0defeedULL;
static uint64_t next(void){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
struct Fixture {uint64_t before[2]; State s; uint64_t pf_af[2],after[2];};
static unsigned run(void(*off)(State*),void(*on)(State*),int negative){
 unsigned mismatches=0;uint64_t edges[]={0,1,2,0x80000000ULL,0xffffffffULL,0x100000000ULL,~0ULL,0xaaaaaaaa55555555ULL};
 for(unsigned seed=0;seed<16;seed++)for(unsigned n=0;n<4104;n++){
 struct Fixture a,b,initial;
 for(unsigned i=0;i<sizeof(a)/8;i++)((uint64_t*)&a)[i]=next();
 a.s.nzcv=(uint64_t)seed<<28;a.s.x[19]=n<8?edges[n]:next();a.s.x[2]=n<8?edges[n]:next();
 initial=a;b=a;off(&a.s);on(&b.s);
 if(memcmp(a.before,initial.before,16)||memcmp(b.before,initial.before,16)||memcmp(a.pf_af,initial.pf_af,32)||memcmp(b.pf_af,initial.pf_af,32)){puts("CANARY_FAIL");exit(2);}
 if(memcmp(&a.s,&b.s,sizeof(State))){mismatches++;if(!negative){printf("DIFF seed=%u case=%u\n",seed,n);exit(3);}}
 }
 return mismatches;
}
int main(void){unsigned a=run(core_off,core_on,0),b=run(full_off,full_on,0),c=run(consumer_off,consumer_on,1),d=run(partial_off,partial_on,1);if(!c||!d)return 4;printf("PASS cases_per_mode=65664 core=%u full=%u consumer_negative=%u partial_negative=%u all31GPR_SP_NZCV_PFAF_canaries\n",a,b,c,d);return 0;}
"""
(O/'state.c').write_text(c)
cmd=['aarch64-linux-gnu-gcc','-static','-O2','-march=armv8.5-a','-Wall','-Wextra',str(O/'state.c'),str(O/'state.S'),'-o',str(T/'bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'build-bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
cmd2=['qemu-aarch64-static','-cpu','max',str(T/'bank')];p=subprocess.run(cmd2,capture_output=True,text=True,timeout=90);(O/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
put('differential.json',dict(status='PASS_QEMU_BOUNDED',command=cmd2,build_command=cmd,output=p.stdout,seeds=16,cases_per_mode=65664,modes=['arbitrary entry RMIF to ANDS','full BLSI to ANDS','negative CSET consumer','negative partial RMIF killer'],registers='all x0..x30 plus SP and NZCV; PF/AF x4/x5 and context-memory canaries',rng='xorshift64 seed0x1860deadc0defeed',bank_sha256=sha(T/'bank')))
print(p.stdout)
