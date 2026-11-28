from pathlib import Path
import sys,json,subprocess
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'tools'))
from cfinv_dead import rewrite
from verify import verify
out=r/'out/t832/qemu';out.mkdir(parents=True,exist_ok=True)
cases={
 'overwrite':('cfinv\nadds x3,x20,x21',1),
 'diamond':('cfinv\ncbz x22,L_left\nadds x3,x20,x21\nb L_end\nL_left:\nsubs x3,x20,x21\nL_end:',1),
 'one_live_arm':('cfinv\ncbz x22,L_left\nadds x3,x20,x21\nb L_end\nL_left:\nmrs x4,nzcv\nL_end:',0),
 'loop_kill':('cfinv\nL_loop:\nadds x3,x20,x21\nsub x22,x22,#1\ncbnz x22,L_loop',1),
 'loop_live':('cfinv\nL_loop:\nsub x22,x22,#1\ncbnz x22,L_loop\nmrs x4,nzcv',0),
 'call':('cfinv\nbl observer\nadds x3,x20,x21',0),
 'indirect':('cfinv\nadr x17,L_exit\nbr x17\nL_exit:\nadds x3,x20,x21',0),
 'unknown':('cfinv\n.inst 0xd503201f\nadds x3,x20,x21',0),
 'barrier':('cfinv\ndmb ish\nsubs x3,x20,x21',1),
 'carry_read':('cfinv\nb.cs L_left\nadds x3,x20,x21\nL_left:\nsubs x3,x20,x21',0),
 'partial_rmif':('cfinv\nrmif x20,#0,#8\nadds x3,x20,x21',0),
 'sahf_popf':('cfinv\nmsr nzcv,x23',1),
 'lahf_pushf':('cfinv\nmrs x4,nzcv\nstr x4,[x28,#8]\nadds x3,x20,x21',0),
 'inc_dec':('cfinv\nmrs x4,nzcv\nadds x3,x20,#1\nbfi x4,x3,#0,#1\nmsr nzcv,x4',0),
 'shift0':('cfinv\ncbz x22,L_end\nlslv x3,x20,x22\nadds x3,x3,#0\nL_end:',0),
 'shift1':('cfinv\nlsr x3,x20,#63\nlsl x3,x3,#29\nmsr nzcv,x3',1),
 'exit':('cfinv',0),
}
for width in (8,16,32,64):
 for op in ('adc','adcs','sbc','sbcs'):
  reg='x' if width==64 else 'w'
  # Narrow inputs are explicitly truncated; ADC/SBB still observe incoming C.
  pre=f'and w20,w20,#{(1<<width)-1}\nand w21,w21,#{(1<<width)-1}\n' if width<32 else ''
  cases[f'{op}{width}']=(pre+f'cfinv\n{op} {reg}3,{reg}20,{reg}21\nadds x5,x20,x21',0)
# Definite rejection of malicious deletion of live C (independent verifier).
bad='_fn_0x1:\ncfinv\nmrs x3,nzcv\nret\n'
try:verify(bad,bad.replace('cfinv\n',''),[{'line':2}])
except AssertionError:pass
else:raise AssertionError('verifier accepted live deletion')
asm=['.arch armv8.5-a\n.text']
manifest=[]
for i,(name,(body,count)) in enumerate(cases.items()):
 src='_fn_0x1:\n'+body+'\nret\n';new,audit=rewrite(src)
 try:verify(src,new,audit)
 except Exception as e:raise AssertionError(name) from e
 assert len(audit)==count,(name,audit);assert rewrite(new)==(new,[])
 for tag,code in [('control',src),('candidate',new)]:
  symbol=f'{tag}_{i}';code=code.replace('_fn_0x1:',symbol+':').rsplit('ret',1)[0]
  # Save C ABI and outputs pointer; initialize every observed scratch identically.
  pre=f'.global {symbol}\n'+symbol+':\nstp x19,x20,[sp,#-112]!\nstp x21,x22,[sp,#16]\nstp x23,x24,[sp,#32]\nstp x25,x26,[sp,#48]\nstp x27,x28,[sp,#64]\nstp x29,x30,[sp,#80]\nstr x1,[sp,#96]\nldp x20,x21,[x0]\nldp x22,x23,[x0,#16]\nmov x28,x2\nmsr nzcv,x23\nmov x3,#0\nmov x4,#0\nmov x5,#0\nmov x6,#0\nmov x7,#0\nmov x16,#0\nmov x17,#0\n'
  code=code.split(':',1)[1]
  post='\nldr x0,[sp,#96]\nstp x3,x4,[x0]\nstp x5,x6,[x0,#16]\nstp x7,x16,[x0,#32]\nstr x17,[x0,#48]\nstp x20,x21,[x0,#56]\nstp x22,x23,[x0,#72]\nmrs x2,nzcv\nstr x2,[x0,#88]\nldp x19,x20,[sp]\nldp x21,x22,[sp,#16]\nldp x23,x24,[sp,#32]\nldp x25,x26,[sp,#48]\nldp x27,x28,[sp,#64]\nldp x29,x30,[sp,#80]\nadd sp,sp,#112\nret\n'
  # Rename local labels per copy. Indirect target address differs, so omit x17 comparison for that fixture.
  import re
  code=re.sub(r'\bL_\w+',lambda m:m[0]+'_'+symbol,code)
  asm.append(pre+code+post)
 manifest.append({'name':name,'removed':count})
asm.append('observer:\nmrs x4,nzcv\nstr x4,[x28]\nret\n.section .note.GNU-stack,"",%progbits')
(out/'cases.S').write_text('\n'.join(asm))
protos='\n'.join(f'extern void {tag}_{i}(uint64_t*,uint64_t*,void*);' for i in range(len(cases)) for tag in ('control','candidate'))
rows=','.join('{control_%d,candidate_%d}'%(i,i) for i in range(len(cases)))
(out/'host.c').write_text('#include <stdint.h>\n#include <stdio.h>\n#include <string.h>\n#include <pthread.h>\n'+protos+\
'\ntypedef void(*F)(uint64_t*,uint64_t*,void*); F cases[][2]={'+rows+'};\n'+r"""
__thread uint8_t ctx[512];
void *worker(void *arg) {
 uint64_t seed=0x832+(uintptr_t)arg;
 for(unsigned c=0;c<sizeof(cases)/sizeof(cases[0]);c++) for(unsigned k=0;k<2048;k++) {
  seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;
  uint64_t v[4]={k<256?k:seed,~seed,1+(k%4),((uint64_t)(k%16))<<28},a[12],b[12];
  uint8_t expected[512];
  memset(ctx,0xa5,512);memset(a,0,sizeof a);cases[c][0](v,a,ctx);memcpy(expected,ctx,512);
  memset(ctx,0xa5,512);memset(b,0,sizeof b);cases[c][1](v,b,ctx);
  // ADR yields distinct native addresses, not guest data; compare other registers plus full NZCV.
  if(c==6)a[6]=b[6]=0;
  if(memcmp(a,b,sizeof a)||memcmp(expected,ctx,512)) {fprintf(stderr,"FAIL %u %u\n",c,k);return (void*)1;}
 }
 return 0;
}
int main(){pthread_t a,b;void *x,*y;pthread_create(&a,0,worker,(void*)1);pthread_create(&b,0,worker,(void*)2);pthread_join(a,&x);pthread_join(b,&y);if(x||y)return 1;puts("QEMU two-thread full NZCV + memory + registers PASS");}
""")
subprocess.run(['aarch64-linux-gnu-gcc','-static','-pthread','-O2',str(out/'host.c'),str(out/'cases.S'),'-o',str(out/'test')],check=True,capture_output=True)
p=subprocess.run(['qemu-aarch64-static',str(out/'test')],capture_output=True,text=True,timeout=50)
(out/'result.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
(out/'results.json').write_text(json.dumps({'pass':True,'cases':manifest,'threads':2,'iterations_per_case_per_thread':2048,'compare':'all NZCV bits and registers and 512 context bytes; no PF/AF mask','scope':'assembly CFG contract fixtures; not full game execution'},indent=2))
print(p.stdout)
