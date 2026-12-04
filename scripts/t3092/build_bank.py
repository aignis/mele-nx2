"""Reuse the T3081 ABI bank, original shim, and add A->B->A callbacks.

Run inside WSL with the published task commit as argument. No mutable checkout
is compiled. The receipt records blobs, transformation, command and binaries.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

R=Path('/mnt/v/masseffect/me1-sw2'); G=['git','--git-dir='+str(R/'.git')]
B=Path('/tmp/me1-build/t3092'); B.mkdir(parents=True,exist_ok=True)
O=R/'out/t3092/bank'; O.mkdir(parents=True,exist_ok=True)
commit=sys.argv[1]; inputs=[]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(ref,rel,name):
    ref=subprocess.check_output([*G,'rev-parse',ref],text=True).strip()
    data=subprocess.check_output([*G,'show',ref+':'+rel]);p=B/name;p.write_bytes(data)
    inputs.append(dict(commit=ref,path=rel,sha256=sha(p),output=str(p)))
    return p
for name in ['guest_context_asm.h','hle_call.h']:
    blob('59e6f0534bb8a217da39e127a8b58a2824a3471d','runtime/bare/'+name,name)
shim=blob('59e6f0534bb8a217da39e127a8b58a2824a3471d','runtime/switch/source/sw_trampoline.S','shim.S')
bank=blob('entrega/3081-shim-counts','scripts/t2013/bank.c','bank.c')
# Registers.S from T3081 checks every Q0-Q31 lane, integer registers and NZCV.
regs=blob('entrega/3081-shim-counts','scripts/t2013/registers.S','registers.S')
text=regs.read_text()
save=' sub sp,sp,#512\n'+''.join(f' stp q{i},q{i+1},[sp,#{16*i}]\n' for i in range(0,32,2))
text=text.replace(' mov x28,x0',save+' mov x28,x0')
a=text.index(' movi v0.16b');z=text.index(' mov x0,#42',a)
text=text[:a]+''.join(f' movi v{i}.16b,#{i+1}\n' for i in range(32))+text[z:]
a=text.index(' fmov x16,d0');z=text.index(' b .Lgood',a);checks=''
for i in range(32):
    word=(i+1)*257
    checks+=f' movz x17,#{word}\n movk x17,#{word},lsl #16\n movk x17,#{word},lsl #32\n movk x17,#{word},lsl #48\n'
    for half in [0,1]:checks+=f' umov x16,v{i}.d[{half}]\n cmp x16,x17\n b.ne .Lbad\n'
text=text[:a]+checks+text[z:]
restore=''.join(f' ldp q{i},q{i+1},[sp,#{16*i}]\n' for i in range(0,32,2))+' add sp,sp,#512\n'
regs.write_text(text.replace(' mov x0,x19\n',' mov x0,x19\n'+restore))
assert sha(regs)=='a8ffd344e2113de99c5f0d4afe38e99fffd1bf8caf93c567f27b7dc9099db3b4'
extra=blob(commit,'scripts/t3092/reentry.S','reentry.S')
s=bank.read_text().replace('#include <sys/mman.h>','#include <sys/mman.h>\n#include <time.h>\nint reentry_fallback; extern uint64_t reentry_a(),reentry_b();')
s=s.replace('int main(void){','int main(int argc,char **argv){')
needle=' puts("PASS seven routes'
addition='''
 lift_fast_tbl[5]=(uintptr_t)reentry_a|1;lift_fast_tbl[6]=(uintptr_t)reentry_b;
 struct timespec start,now;clock_gettime(CLOCK_MONOTONIC,&start);unsigned cycles=0;
 do {
   reentry_fallback=0;assert(call(5,0,0,0)==7);
   reentry_fallback=1;unsigned old=slow;assert(call(5,0,0,0)==12345&&slow==old+1);
   cycles++;clock_gettime(CLOCK_MONOTONIC,&now);
 } while(argc>1 ? now.tv_sec-start.tv_sec<65 : cycles<2);
 printf("PASS A-B-A cycles=%u fast-return7 B-valid-minus1 fallback12345 registers/NZCV/Q0-Q31\\n",cycles);
'''
assert needle in s;s=s.replace(needle,addition+needle);bank.write_text(s)
objects=R/'out/t2030-fast-path/linux-objects'
cmd=['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-I'+str(B),str(bank),str(B/'registers.S'),str(extra),str(shim),*[str(objects/(n+'.o')) for n in ['lift_fast_libc','lift_heap','lift_heap_core','lift_sync']],'-Wl,--gc-sections','-o',str(O/'bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run(['qemu-aarch64-static',str(O/'bank')],capture_output=True,text=True,timeout=60);(O/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
receipt=dict(commit=commit,inputs=inputs,transformed_bank_sha256=sha(bank),registers_sha256=sha(regs),command=cmd,binary_sha256=sha(O/'bank'),output=p.stdout,retained_objects=[dict(path=str(objects/(n+'.o')),sha256=sha(objects/(n+'.o'))) for n in ['lift_fast_libc','lift_heap','lift_heap_core','lift_sync']])
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(p.stdout)
