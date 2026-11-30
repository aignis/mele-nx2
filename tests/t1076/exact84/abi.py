"""Exercise both exact84 resolver bodies through an AAPCS64 caller."""
from pathlib import Path
import subprocess,re,json
R=Path(__file__).resolve().parents[3];O=R/'out/t1076/exact84/abi';O.mkdir(parents=True,exist_ok=True)
asm=['.text','.global abi_probe','.type abi_probe,%function','abi_probe:','sub sp,sp,#192']
for k in range(6):asm+=['stp x%d,x%d,[sp,#%d]'%(19+2*k,20+2*k,16*k)]
for k in range(4):asm+=['stp d%d,d%d,[sp,#%d]'%(8+2*k,9+2*k,96+16*k)]
for k in range(19,30):asm+=['mov x%d,#%d'%(k,k)]
for k in range(8,16):asm+=['mov x9,#%d'%k,'fmov d%d,x9'%k]
asm+=['blr x1','mov x0,#0']
for k in range(19,30):asm+=['cmp x%d,#%d'%(k,k),'cset x9,ne','orr x0,x0,x9']
for k in range(8,16):asm+=['fmov x10,d%d'%k,'cmp x10,#%d'%k,'cset x9,ne','orr x0,x0,x9']
for k in range(4):asm+=['ldp d%d,d%d,[sp,#%d]'%(8+2*k,9+2*k,96+16*k)]
for k in range(6):asm+=['ldp x%d,x%d,[sp,#%d]'%(19+2*k,20+2*k,16*k)]
asm+=['add sp,sp,#192','ret','.size abi_probe,.-abi_probe','.section .note.GNU-stack,"",%progbits']
(O/'caller.S').write_text('\n'.join(asm)+'\n')
results=[]
for variant in ['control','candidate']:
 raw=(R/('out/t1076/exact84/'+variant+'.c')).read_text()
 raw=re.sub(r'\(void \(\*\)\(void\)\)_fn_0x([0-9a-f]+)',r'(void (*)(void))(uintptr_t)0x\1',raw)
 raw+='\n#include <assert.h>\n#include <stdio.h>\nextern unsigned long abi_probe(uint64_t,void *(*)(uint64_t));\nstatic unsigned long notes;\nvoid recomp_note_target(uint64_t rip,unsigned long n){(void)rip;assert(!(n&65535));notes++;}\nint main(void){for(int on=0;on<2;on++){recomp_sample_enabled=on;recomp_lookup_calls=0;uint64_t args[]={0,recomp_dispatch_rows[0].guest_addr,recomp_dispatch_rows[recomp_dispatch_count-1].guest_addr,UINT64_MAX};for(int i=0;i<4;i++){assert(!abi_probe(args[i],recomp_lookup_guest));}recomp_lookup_calls=65535;assert(!abi_probe(0,recomp_lookup_guest));}assert(notes==1);puts("AAPCS64_PASS");}\n'
 (O/(variant+'.c')).write_text(raw)
 subprocess.run(['aarch64-linux-gnu-gcc','-static','-pthread','-O2',str(O/(variant+'.c')),str(O/'caller.S'),'-o',str(O/variant)],check=True)
 out=subprocess.check_output(['qemu-aarch64-static',str(O/variant)],text=True);results.append(dict(variant=variant,result=out.strip()));print(variant,out.strip())
(O/'results.json').write_text(json.dumps(results,indent=2))
