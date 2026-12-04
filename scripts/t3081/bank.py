from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3081/bank';O.mkdir(parents=True,exist_ok=True);B=Path('/home/icasula/e2-build-t3081');B.mkdir(parents=True,exist_ok=True)
subprocess.run(['python3',str(W/'scripts/t3081/prepare.py')],check=True)
for rel in ['runtime/bare/guest_context_asm.h','runtime/bare/hle_call.h']:(B/Path(rel).name).write_bytes(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','59e6f053:'+rel]))
subprocess.run(['aarch64-linux-gnu-gcc','-O2','-I'+str(B),'-c',str(R/'out/t3081/sw_trampoline.S'),'-o',str(B/'sw_trampoline.o')],check=True)
s=(W/'scripts/t2013/bank.c').read_text();s='#include "'+str(W/'scripts/t3081/counters.c')+'"\n'+s;s=s.replace('int main(void){','int main(void){atomic_store(&t3081_enabled,1);');needle=' puts("PASS seven routes';s=s.replace(needle,''' uint64_t e[3]={0},d[3]={0},m[3]={0};for(unsigned t=0;t<atomic_load(&t3081_count);t++){assert(!t3081_threads[t].overflow);for(unsigned j=0;j<512;j++){Row*r=&t3081_threads[t].rows[j];assert(r->route<3);e[r->route]+=r->entry;d[r->route]+=r->done;m[r->route]+=r->maxret;}}assert(e[1]==12&&d[1]==12&&m[1]==5&&e[2]==9&&d[2]==9&&m[2]==0);assert(!atomic_load(&t3081_active));puts("PASS COUNTER CONSERVATION fast12 max5 generic9 max0; valid memcmp UINT64_MAX retained");
'''+needle);(B/'bank.c').write_text(s)
regs=(W/'scripts/t2013/registers.S').read_text()
save=' sub sp,sp,#512\n'+''.join(f' stp q{i},q{i+1},[sp,#{16*i}]\n' for i in range(0,32,2))
regs=regs.replace(' mov x28,x0',save+' mov x28,x0')
a=regs.index(' movi v0.16b');z=regs.index(' mov x0,#42',a)
regs=regs[:a]+''.join(f' movi v{i}.16b,#{i+1}\n' for i in range(32))+regs[z:]
a=regs.index(' fmov x16,d0');z=regs.index(' b .Lgood',a)
checks=''
for i in range(32):
 word=(i+1)*257
 checks+=f' movz x17,#{word}\n movk x17,#{word},lsl #16\n movk x17,#{word},lsl #32\n movk x17,#{word},lsl #48\n'
 for half in [0,1]:checks+=f' umov x16,v{i}.d[{half}]\n cmp x16,x17\n b.ne .Lbad\n'
regs=regs[:a]+checks+regs[z:]
restore=''.join(f' ldp q{i},q{i+1},[sp,#{16*i}]\n' for i in range(0,32,2))+' add sp,sp,#512\n'
regs=regs.replace(' mov x0,x19\n',' mov x0,x19\n'+restore)
(B/'registers.S').write_text(regs)
objs=R/'out/t2030-fast-path/linux-objects';cmd=['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-I'+str(B),'-I'+str(W/'runtime/bare'),'-I'+str(W/'runtime/switch/source'),'-I'+str(R/'out/codex-imports/final'),str(B/'bank.c'),str(B/'registers.S'),str(B/'sw_trampoline.o'),*[str(objs/(n+'.o')) for n in ['lift_fast_libc','lift_heap','lift_heap_core','lift_sync']],'-Wl,--gc-sections','-o',str(O/'bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run(['qemu-aarch64-static','-cpu','cortex-a53',str(O/'bank')],capture_output=True,text=True,timeout=60);(O/'run.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
(O/'receipt.json').write_text(json.dumps(dict(status='PASS_ABI_COUNTER_CONSERVATION',compile=cmd,binary_sha256=hashlib.sha256((O/'bank').read_bytes()).hexdigest(),output=p.stdout),indent=2));print(p.stdout)
