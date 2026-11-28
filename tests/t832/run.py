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
# Architectural reader/writer contracts, labelled separately from game blocks.
flag_read='mrs x4,nzcv\nldrb w5,[x28,#0x9c]\nldrb w6,[x28,#0x9d]\norr x4,x4,x5,lsl #2\norr x4,x4,x6,lsl #4\n'
cases['LAHF_contract']=('cfinv\n'+flag_read+'str x4,[x28,#32]',0)
cases['PUSHF_contract']=('cfinv\n'+flag_read+'str x4,[sp,#-16]!\nldr x5,[sp],#16\nstr x5,[x28,#32]',0)
cases['SAHF_contract']=('cfinv\nmrs x5,nzcv\nrmif x20,#0,#14\nubfx x6,x20,#2,#1\nstrb w6,[x28,#0x9c]\nubfx x7,x20,#4,#1\nstrb w7,[x28,#0x9d]\n'+flag_read,0)
cases['POPF_contract']=('cfinv\nstr x20,[sp,#-16]!\nldr x5,[sp],#16\nmsr nzcv,x5\nubfx x6,x20,#2,#1\nstrb w6,[x28,#0x9c]\nubfx x7,x20,#4,#1\nstrb w7,[x28,#0x9d]\n'+flag_read,1)
# Exact emitted game blocks and separately identified emitter fixtures.
real=json.loads((r/'out/t832/real-fixtures.json').read_text())
provenance={}
for i,row in enumerate(json.loads((r/'out/t832/positive-fixtures.json').read_text())):
 name='actual_deleted_'+str(i);cases[name]=(row['body'],1);provenance[name]=row
for name,row in real.items():
 cases['real_'+name]=(row['body'],0);provenance['real_'+name]=row
 if name.startswith(('ADC','SBB','INC','DEC')):
  cases['incoming_'+name]=('cfinv\n'+row['body'],0)
generated_path=Path('/mnt/v/masseffect/me1-sw2/out/t832-emitter/generated.json')
generated=json.loads(generated_path.read_text(encoding='utf-8-sig'))
assert 'ADC16' not in real
for encoding,body in generated.items():
 from selector import accept
 # A zero-count shift emits comments only, correctly preserving all incoming flags.
 assert accept(body) or not any(l.partition('//')[0].strip() for l in body.splitlines()),encoding
 name='emitter_'+encoding;cases[name]=(body,0)
 provenance[name]={'game_block':False,'encoding':encoding,'emitter':str(generated_path),'body':body}
 cases[name+'_incoming']=('cfinv\n'+body,1 if encoding in ('48d1e0','48d1e8') else 0)
 # Killing C before a real ADC32/64 never licenses dropping its feeding CFINV.
for name in ('ADC32','ADC64'):
 body=real[name]['body'];assert 'cfinv' in body and 'adcs ' in body,name
 src='_fn_0x1:\n'+body+'\nret\n';new,audit=rewrite(src)
 assert not audit and new==src,name
 first=next(i for i,l in enumerate(src.splitlines()) if l.strip()=='cfinv')
 forced=''.join(l for i,l in enumerate(src.splitlines(keepends=True)) if i!=first)
 try:verify(src,forced,[{'line':first+1}])
 except AssertionError:pass
 else:raise AssertionError('verifier accepted ADC feeding CFINV deletion')
(out/'provenance.json').write_text(json.dumps(provenance,indent=2))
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
 uint64_t seed=0x832+(uintptr_t)arg;
 for(unsigned c=0;c<sizeof(cases)/sizeof(cases[0]);c++) for(unsigned k=0;k<2048;k++) {
  seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;
  uint64_t v[4]={k<256?k:seed,~seed,(c==3||c==4)?1+(k%4):(k%65),((uint64_t)(k%16))<<28},a[31],b[31];
  uint8_t expected[512];
  memset(ctx,0xa5,512);ctx[0x9c]=k&1;ctx[0x9d]=(k>>1)&1;memset(a,0,sizeof a);cases[c][0](v,a,ctx);memcpy(expected,ctx,512);
  memset(ctx,0xa5,512);ctx[0x9c]=k&1;ctx[0x9d]=(k>>1)&1;memset(b,0,sizeof b);cases[c][1](v,b,ctx);
  // ADR yields distinct native addresses, not guest data; compare other registers plus full NZCV.
  if(c==6)a[17]=b[17]=0;
  if(memcmp(a,b,sizeof a)||memcmp(expected,ctx,512)) {fprintf(stderr,"FAIL %u %u\n",c,k);return (void*)1;}
 }
 return 0;
}
int main(){pthread_t a,b;void *x,*y;pthread_create(&a,0,worker,(void*)1);pthread_create(&b,0,worker,(void*)2);pthread_join(a,&x);pthread_join(b,&y);if(x||y)return 1;puts("QEMU two-thread full NZCV + memory + registers PASS");}
""")
build=subprocess.run(['aarch64-linux-gnu-gcc','-static','-pthread','-O2',str(out/'host.c'),str(out/'cases.S'),'-I'+str(r/'runtime/bare'),str(r/'runtime/bare/guest_context.S'),'-o',str(out/'test')],capture_output=True,text=True)
(out/'build.log').write_text(build.stdout+build.stderr);assert build.returncode==0,build.stderr
p=subprocess.run(['qemu-aarch64-static',str(out/'test')],capture_output=True,text=True,timeout=50)
(out/'result.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
(out/'results.json').write_text(json.dumps({'pass':True,'cases':manifest,'threads':2,'iterations_per_case_per_thread':2048,'compare':'all NZCV bits and registers and 512 context bytes; no PF/AF mask','scope':'assembly CFG contract fixtures; not full game execution'},indent=2))
print(p.stdout)

# Prove the differential catches a wrongly deleted CFINV that feeds real ADCS.
idx=list(cases).index('real_ADC32');asm_text=(out/'cases.S').read_text()
a=asm_text.index('candidate_'+str(idx)+':');b=asm_text.index('.global',a)
chunk=asm_text[a:b];assert '    cfinv\n' in chunk
mutant=asm_text[:a]+chunk.replace('    cfinv\n','',1)+asm_text[b:]
(out/'mutant.S').write_text(mutant)
build_args=['aarch64-linux-gnu-gcc','-static','-pthread','-O2',str(out/'host.c'),str(out/'mutant.S'),'-I'+str(r/'runtime/bare'),str(r/'runtime/bare/guest_context.S'),'-o',str(out/'mutant')]
subprocess.run(build_args,check=True,capture_output=True)
x=subprocess.run(['qemu-aarch64-static',str(out/'mutant')],capture_output=True,text=True,timeout=50)
(out/'mutant.log').write_text(x.stdout+x.stderr)
assert x.returncode!=0 and f'FAIL {idx} ' in x.stderr,'negative control failed to detect wrong CFINV'
summary=json.loads((out/'results.json').read_text());summary['negative_wrong_ADC32_CFINV_detected']=True
summary['cases_total']=len(cases);summary['scope']='original/candidate full machine state comparison; exact game blocks, exact-emitter generated fixtures and labelled architecture contracts'
(out/'results.json').write_text(json.dumps(summary,indent=2))
print('QEMU negative real ADC32 wrong deletion detected')
