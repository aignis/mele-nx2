from pathlib import Path
import sys,json,subprocess
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'tools'))
from dmb_covered import rewrite
from verify import verify
out=r/'out/t837/qemu';out.mkdir(parents=True,exist_ok=True)
cases={
 'adjacent':('dmb ishld\ndmb ish',1),
 'flags':('dmb ishld\nadds x3,x20,x21\neor x4,x3,x20,lsr #4\nsubs x5,x21,#1\ndmb ish',1),
 'memory_boundary':('dmb ishld\nstr x20,[x28,#8]\ndmb ish',0),
 'system_boundary':('dmb ishld\nmrs x4,nzcv\ndmb ish',0),
 'opaque_boundary':('dmb ishld\n.inst 0xd503201f\ndmb ish',0),
 'label_boundary':('dmb ishld\nL_cut:\nadd x3,x20,x21\ndmb ish',0),
 'branch_boundary':('dmb ishld\ncbz x22,L_end\nadd x3,x20,x21\nL_end:\ndmb ish',0),
 'other_barrier':('dmb ishld\ndmb ishst\ndmb ish',0),
}
real=r/'out/t837/final/corpus.json'
provenance={}
if real.exists():
 for row in json.loads(real.read_text()):
  if row['deletions']:
   lines=Path(row['input']).read_text().splitlines()
   w=row['deletions'][0];body='\n'.join(lines[w['line']-1:w['cover_line']])
   name='game_'+row['name'].replace('.','_');cases[name]=(body,1)
   provenance[name]={'input':row['input'],'sha256':row['input_sha256'],'witness':w}
   if len(provenance)>=24:break
(out/'provenance.json').write_text(json.dumps(provenance,indent=2))
# Observable stores straddle each tested region; compare full context and NZCV.
cases={k:('str x20,[x28,#8]\n'+v[0]+'\nstr x3,[x28,#16]',v[1]) for k,v in cases.items()}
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
  pre+='mov x19,x20\nmov x0,#0\nmov x1,#0\nmov x2,#0\n'
  pre+=''.join(f'mov x{reg},x20\n' for reg in list(range(8,16))+list(range(24,28)))
  pre+='mov x18,#18\nmov x29,#29\n'
  code=code.split(':',1)[1]
  post='\nldr x30,[sp,#96]\n'+''.join(f'stp x{reg},x{reg+1},[x30,#{reg*8}]\n' for reg in range(0,30,2))
  post+='mrs x1,nzcv\nstr x1,[x30,#240]\nldp x19,x20,[sp]\nldp x21,x22,[sp,#16]\nldp x23,x24,[sp,#32]\nldp x25,x26,[sp,#48]\nldp x27,x28,[sp,#64]\nldp x29,x30,[sp,#80]\nadd sp,sp,#112\nret\n'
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
__thread uint8_t lift_host_main_context_v2[512];
__thread void *lift_host_active_context_v2;
void *worker(void *arg) {
 lift_host_active_context_v2=ctx;
 uint64_t seed=0x837+(uintptr_t)arg;
 for(unsigned c=0;c<sizeof(cases)/sizeof(cases[0]);c++) for(unsigned k=0;k<2048;k++) {
  seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;
  uint64_t v[4]={k<256?k:seed,~seed,(c==3||c==4)?1+(k%4):(k%65),((uint64_t)(k%16))<<28},a[31],b[31];
  uint8_t expected[512];
  memset(ctx,0xa5,512);ctx[0x9c]=k&1;ctx[0x9d]=(k>>1)&1;memset(a,0,sizeof a);cases[c][0](v,a,ctx);memcpy(expected,ctx,512);
  memset(ctx,0xa5,512);ctx[0x9c]=k&1;ctx[0x9d]=(k>>1)&1;memset(b,0,sizeof b);cases[c][1](v,b,ctx);
  // ADR yields distinct native addresses, not guest data; compare other registers plus full NZCV.
  
  if(memcmp(a,b,sizeof a)||memcmp(expected,ctx,512)) {fprintf(stderr,"FAIL %u %u\n",c,k);return (void*)1;}
 }
 return 0;
}
int main(){pthread_t a,b;void *x,*y;pthread_create(&a,0,worker,(void*)1);pthread_create(&b,0,worker,(void*)2);pthread_join(a,&x);pthread_join(b,&y);if(x||y)return 1;puts("QEMU two-thread full NZCV + memory + registers PASS");}
""")
build=subprocess.run(['aarch64-linux-gnu-gcc','-static','-pthread','-O2',str(out/'host.c'),str(out/'cases.S'),'-I'+str(r/'runtime/bare'),'-o',str(out/'test')],capture_output=True,text=True)
(out/'build.log').write_text(build.stdout+build.stderr);assert build.returncode==0,build.stderr
p=subprocess.run(['qemu-aarch64-static',str(out/'test')],capture_output=True,text=True,timeout=50)
(out/'result.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
(out/'results.json').write_text(json.dumps({'pass':True,'cases':manifest,'threads':2,'iterations_per_case_per_thread':2048,'compare':'all NZCV bits and registers and 512 context bytes; no PF/AF mask','scope':'assembly CFG contract fixtures; not full game execution'},indent=2))
print(p.stdout)

