#!/usr/bin/env python3
"""Generate PF acceptance fixtures or compare externally rewritten copies; never rewrites corpus."""
import argparse, hashlib, json, random, re, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
a=argparse.ArgumentParser(); a.add_argument('--out',type=Path,required=True); a.add_argument('--candidate',type=Path); a.add_argument('--corpus',type=Path,default=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources')); args=a.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
# Exact production integer PF/AF writer, including context lookup and register saves.
source=args.corpus/'code_000.s'; text=source.read_text()
start=text.index('    eor w4, w3, w3, lsr #4'); end=text.index('    strb w5, [x6, #0x9d]',start)+len('    strb w5, [x6, #0x9d]')
writer=text[start:end]
assert 'bl _recomp_guest_context_v2' in writer and 'strb w4, [x6, #0x9c]' in writer
read='bl _recomp_guest_context_v2\nldrb w23, [x16, #0x9c]'
# Reader effects are materialized before C or helper calls can alter flags.
cases={}
for op,alu in {'add':'adds x3,x20,x21','sub':'subs x3,x20,x21','and':'ands x3,x20,x21','xor':'eor x3,x20,x21','inc':'adds x3,x20,#1','neg':'negs x3,x20'}.items():
    cases['writer_'+op]=('eor w5,w20,w21\n'+alu+'\n'+writer+'\n'+read,True)
cases.update({
 'dead_overwrite':('mov x3,x20\n'+writer+'\nmov x3,x21\n'+writer+'\n'+read,True),
 'conditional_write':('cbz x22,1f\nmov x3,x20\n'+writer+'\n1:\n'+read,True),
 'shift_zero':('cbz x22,1f\nlslv x3,x20,x22\n'+writer+'\n1:\n'+read,True),
 'shift_masked_zero':('and x22,x22,#63\ncbz x22,1f\nlslv x3,x20,x22\n'+writer+'\n1:\n'+read,True),
 'diamond':('cbz x22,1f\nmov x3,x20\n'+writer+'\nb 2f\n1: mov x3,x21\n'+writer+'\n2:\n'+read,True),
 'loop':('mov x3,x20\n'+writer+'\ncbz x22,2f\n1: sub x22,x22,#1\ncbnz x22,1b\n2:\n'+read,True),
 'call_boundary':('mov x3,x20\n'+writer+'\nbl observe_pf\nmov x23,x24',True),
 'unknown_exit':('mov x3,x20\n'+writer+'\nadr x17,3f\nbr x17\n3: '+read+'',True),
 'temporary_live':('mov x3,x20\n'+writer+'\nmov x23,x4\nmov x24,x5\nmov x25,x6',True),
 'setp':('mov x3,x20\n'+writer+'\n'+read+'\nand x23,x23,#1',True),
 'setnp':('mov x3,x20\n'+writer+'\n'+read+'\neor x23,x23,#1',True),
 'jp_jnp':('mov x3,x20\n'+writer+'\n'+read+'\ntbz w23,#0,1f\nmov x24,#123\nb 2f\n1: mov x24,#456\n2:',True),
 'cmovp':('mov x3,x20\n'+writer+'\n'+read+'\ncbz x23,1f\nmov x24,x21\n1:',True),
 'unknown_call_incoming':('bl observe_pf\nmov x23,x24',True),
})
# Additional live scratch consumers prohibit deleting their defining instructions.
for reg in ('x3','x4','x5','x6','x16'):
    cases['live_'+reg]=('mov x3,x20\n'+writer+'\nmov x23,'+reg,True)
# Real original instruction block: ADD RBX, 8 (not a replacement lifter).
blocks=re.split(r'    // (0x[0-9a-f]+: [^\n]+)\n',text)
for i in range(1,len(blocks),2):
    if blocks[i].endswith('ADD RBX, 0x8'):
        block=blocks[i+1].split('\nL_')[0]
        if 'strb w4' in block and not re.search(r'^\s*b(?!l )',block,re.M):
            cases['original_add_rbx_8']=(block+'\n'+read+'\nmov x24,x20',True)
            break
assert 'original_add_rbx_8' in cases

# x0/x1 host arguments are never used by snippets. x3..x7/x16 are scratch;
# x23..x25 materialize live consumers. NZCV, context bytes PF+AF always observable.
pre="""
.text
.global test_case
test_case:
 stp x19,x20,[sp,#-112]!
 stp x21,x22,[sp,#16]
 stp x23,x24,[sp,#32]
 stp x25,x26,[sp,#48]
 stp x27,x28,[sp,#64]
 stp x29,x30,[sp,#80]
 str x1,[sp,#96]
 ldp x20,x21,[x0]
 ldr x22,[x0,#16]
 mov x3,#77
 mov x4,#99
 mov x5,#55
 mov x6,#66
 mov x16,#1616
 mov x23,#0
 mov x24,#0
 mov x25,#0
 msr nzcv,xzr
 bl body
 ldr x0,[sp,#96]
 stp x23,x24,[x0]
 str x25,[x0,#16]
 mrs x2,nzcv
 str x2,[x0,#24]
 ldp x19,x20,[sp]
 ldp x21,x22,[sp,#16]
 ldp x23,x24,[sp,#32]
 ldp x25,x26,[sp,#48]
 ldp x27,x28,[sp,#64]
 ldp x29,x30,[sp,#80]
 add sp,sp,#112
 ret
observe_pf:
 stp x16,x30,[sp,#-16]!
 bl _recomp_guest_context_v2
 ldrb w24,[x16,#0x9c]
 ldp x16,x30,[sp],#16
 ret
body:
 str x30,[sp,#-16]!
"""
post='\nldr x30,[sp],#16\nret\n.section .note.GNU-stack,"",%progbits\n'
manifest={'corpus':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'cases':list(cases),'helper':'runtime/bare/guest_context.S (production, TLS)','scope':'PF/AF context bytes, NZCV, explicit live consumer x23-x25; not full guest execution or x86 instruction semantics'}
(args.out/'manifest.json').write_text(json.dumps(manifest,indent=2))
for name,(body,_) in cases.items():
    (args.out/(name+'.S')).write_text(pre+body+'\n'+post)
# C harness initializes both PF values, boundary and deterministic random operands.
(args.out/'host.c').write_text(r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
__thread unsigned char lift_host_main_context_v2[512];
__thread void *lift_host_active_context_v2;
extern void test_case(uint64_t*,uint64_t*);
int main(void) {
 uint64_t seed=0x78674, v[3], out[4];
 for(unsigned i=0;i<1024;i++) for(unsigned pf=0;pf<2;pf++) {
  seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;
  v[0]=i<256?i:seed; v[1]=~seed;
  static const unsigned counts[]={0,1,2,31,32,63,64,65,128,255};
  v[2]=counts[i%10];
  memset(lift_host_main_context_v2,0xa5,512);
  lift_host_main_context_v2[0x9c]=pf;
  memset(out,0,sizeof out); test_case(v,out);
  printf("%u %u %016lx %016lx %016lx %016lx %02x %02x\n",i,pf,out[0],out[1],out[2],out[3],lift_host_main_context_v2[0x9c],lift_host_main_context_v2[0x9d]);
 }
}
""")
def execute(src,tag):
    exe=args.out/(tag+'.elf')
    subprocess.run(['aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-I'+str(ROOT/'runtime/bare'),str(args.out/'host.c'),str(src),str(ROOT/'runtime/bare/guest_context.S'),'-o',str(exe)],check=True,capture_output=True)
    r=subprocess.run(['qemu-aarch64-static',str(exe)],check=True,capture_output=True,timeout=30)
    (args.out/(tag+'.log')).write_bytes(r.stdout)
    assert len(r.stdout.splitlines())==2048
    return r.stdout
# Native x86-64 SETP/PUSHFQ/LAHF are compared without the difftest PF masks.
native=args.out/'native-pf'
subprocess.run(['gcc','-O1',str(Path(__file__).with_name('native.c')),'-o',str(native)],check=True)
native_pf=subprocess.check_output([str(native)])
(args.out/'native.log').write_bytes(native_pf)
results=[]
for name in cases:
    original=args.out/(name+'.S'); ref=execute(original,name+'-original')
    candidate=args.candidate/(name+'.S') if args.candidate else original
    got=execute(candidate,name+'-candidate')
    results.append({'case':name,'pass':got==ref,'samples':2048,'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest()})
native_lines=native_pf.splitlines()
lifted_lines=(args.out/'writer_add-original.log').read_bytes().splitlines()
native_oracle=all(int(n.split()[2])==int(l.split()[-2],16) for n,l in zip(native_lines,lifted_lines)) and len(native_lines)==len(lifted_lines)==2048
assert native_oracle, 'real x86 PF disagrees with production context writer'
# Mandatory negative: context PF write suppressed must be detected (not a constant/stub oracle).
neg=args.out/'negative.S'; neg.write_text((args.out/'writer_add.S').read_text().replace('strb w4, [x6, #0x9c]','nop'))
negative_detected=execute(neg,'negative')!= (args.out/'writer_add-original.log').read_bytes()
report={'native_x86_pf':native_oracle,'mode':'candidate' if args.candidate else 'baseline-self-check','cases':results,'negative_detected':negative_detected,'candidate_accepted':bool(args.candidate) and all(x['pass'] for x in results) and negative_detected}
(args.out/'results.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'mode':report['mode'],'cases':len(results),'samples_per_case':2048,'native_x86_pf':native_oracle,'negative_detected':negative_detected,'candidate_accepted':report['candidate_accepted']}))
raise SystemExit(0 if all(x['pass'] for x in results) and negative_detected else 1)
