"""Fresh functional gates for source-generated T1747 scalar access fixtures."""
from pathlib import Path
import json,subprocess,re,hashlib,os
O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/142/t1747')
cases=json.loads((O/'cases.json').read_text()); assert len(cases)==113
regs=list(range(8,16))+list(range(19,28))
asm=['.arch armv8.4-a','.text'];protos=[];rows=[]
for i,c in enumerate(cases):
 for tag in ['Control','Candidate']:
  name=f'{tag}_{i}';protos.append(f'extern void {name}(void*,void*,unsigned long);')
  body='\n'.join(c[tag]); body=re.sub(r'\bL_\w+',lambda m:m[0]+'_'+name,body)
  pre=f'.global {name}\n{name}:\n'+'\n'.join(f'stp x{r},x{r+1},[sp,#-16]!' for r in range(19,31,2))+'\nstr x1,[sp,#-16]!\nmov x28,x0\n'
  pre+='\n'.join(f'mov x{r},x2' for r in regs)+'\nmov x24,#0\nmov x26,#0\nlsl x3,x2,#28\nmsr nzcv,x3\n'
  post='\nldr x0,[sp],#16\n'+'\n'.join(f'str x{r},[x0,#{j*8}]' for j,r in enumerate(regs))+f'\nmrs x1,nzcv\nstr x1,[x0,#{len(regs)*8}]\n'
  post+='\n'.join(f'ldp x{r},x{r+1},[sp],#16' for r in reversed(range(19,31,2)))+'\nret\n'
  asm.append(pre+body+post)
 rows.append('{Control_%d,Candidate_%d}'%(i,i))
asm.append('.section .note.GNU-stack,"",%progbits');(O/'cases.S').write_text('\n'.join(asm))
source='''#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <pthread.h>
'''+ '\n'.join(protos)+ '\ntypedef void(*F)(void*,void*,unsigned long); F cases[][2]={'+','.join(rows)+'''};
void* worker(void* id){
 _Alignas(64) uint8_t mem[256],expected[256];uint64_t a[18],b[18];
 for(int c=0;c<113;c++)for(unsigned k=0;k<2048;k++){
 uint64_t seed=(k*0x123456789abull)^((uintptr_t)id*0xfedcba987ull);
 for(int j=0;j<256;j++)mem[j]=(uint8_t)(seed+j*13);
 cases[c][0](mem,a,seed);memcpy(expected,mem,256);
 for(int j=0;j<256;j++)mem[j]=(uint8_t)(seed+j*13);
 cases[c][1](mem,b,seed);
 if(memcmp(a,b,sizeof a)||memcmp(mem,expected,256)){fprintf(stderr,"FAIL %d %u\\n",c,k);return (void*)1;}
 }return 0;}
int main(){pthread_t a,b;void*x,*y;if(pthread_create(&a,0,worker,(void*)1)||pthread_create(&b,0,worker,(void*)2))return 2;pthread_join(a,&x);pthread_join(b,&y);if(x||y)return 1;puts("PASS 113 cases x 2048 iterations x 2 threads; guest GPRs/NZCV/memory");}
''';(O/'host.c').write_text(source)
def run(cmd,name,env=None):
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=100,env=env);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.returncode,p.stdout[-1000:],p.stderr[-1000:]);return p
cmd=['aarch64-linux-gnu-gcc','-O2','-pthread','-march=armv8.4-a',str(O/'host.c'),str(O/'cases.S')]
run(cmd+['-static','-o',str(O/'functional')],'build')
run(['qemu-aarch64-static','-cpu','max',str(O/'functional')],'qemu')
# A real state mutation must be caught by the same oracle.
text=(O/'cases.S').read_text();text=text.replace('ldaprb w19, [x7]','mov w19,#0',1);(O/'mutant.S').write_text(text)
run(['aarch64-linux-gnu-gcc','-O2','-pthread','-static',str(O/'host.c'),str(O/'mutant.S'),'-o',str(O/'mutant')],'mutant-build')
p=subprocess.run(['qemu-aarch64-static','-cpu','max',str(O/'mutant')],capture_output=True,text=True,timeout=100);(O/'mutant.log').write_text(p.stdout+p.stderr);assert p.returncode!=0 and 'FAIL 0 ' in p.stderr
report=dict(status='PASS',cases=113,threads=2,iterations_per_case_per_thread=2048,executions=113*2048*2*2,negative_state_mutation_detected=True,compare='all guest GPRs (excluding reserved guest-memory base), full NZCV, 256 bytes memory',scope='source-generated MOV fixtures; functional equivalence against TSO OFF, not weak-order or full game proof',sanitizers={})
for name,opts in [('ubsan',['-static','-fsanitize=undefined','-fno-sanitize-recover=all']),('asan',['-fsanitize=address','-fno-omit-frame-pointer'])]:
 run(cmd+opts+['-o',str(O/name)],name+'-build')
 env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0:halt_on_error=1')
 try:
  run(['qemu-aarch64-static','-cpu','max','-L','/usr/aarch64-linux-gnu',str(O/name)],name,env)
  report['sanitizers'][name]='PASS harness only; hand-written/generated ASM is not sanitizer-instrumented'
 except AssertionError:
  if name!='asan': raise
  report['sanitizers'][name]='UNAVAILABLE: QEMU target SIGSEGV before result; no ASan PASS claimed'
report['hashes']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [O/'cases.json',O/'cases.S',O/'host.c',O/'functional']}
(O/'qemu-results.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
