"""Precise observer counterexample: fault of CALL return-address store, before callee ADD.
The signal observer is a controlled test witness, not a claim about a console fault handler.
"""
from pathlib import Path
import subprocess,json,hashlib,struct,shutil
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2350-call-observers');B=Path('/tmp/me1-build/t2350-observer');B.mkdir(parents=True,exist_ok=True)
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
prior=Path('/mnt/v/masseffect/me1-sw2/out/t2347-call-flags/cases.json');row=next(r for r in json.loads(prior.read_text()) if r['name']=='01d8-call-83c001c3')
common=r'''
#define _GNU_SOURCE
#include <stdint.h>
#include <signal.h>
#include <ucontext.h>
#include <sys/mman.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdlib.h>
uint64_t seedA,seedB,guestsp,host_sp;unsigned char ctx[832];static int fd;
static void observer(int sig,siginfo_t*info,void*context){
 uint64_t out[3]={0,(uintptr_t)info->si_addr,(unsigned)sig};
#ifdef __x86_64__
 out[0]=((ucontext_t*)context)->uc_mcontext.gregs[REG_EFL]&0x14;
#else
 out[0]=((uint64_t)(ctx[0x9c]&1)<<2)|((uint64_t)(ctx[0x9d]&1)<<4);
#endif
 if(write(fd,out,sizeof out)!=sizeof out)_exit(9);_exit(0);
}
extern void run_case(void);
int main(int argc,char**argv){
 unsigned n=(unsigned)atoi(argv[1]);unsigned a[]={0,15,15,1},b[]={0,1,15,1};if(n>=4)return 2;
 seedA=a[n];seedB=b[n];fd=open(argv[2],O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0)return 3;
 uintptr_t base=0x800000000ull;if(mmap((void*)base,16384,3,0x32,-1,0)!=(void*)base)return 4;
 if(mprotect((void*)(base+4096),4096,PROT_NONE))return 5;guestsp=base+8192;
 stack_t alt={.ss_sp=malloc(65536),.ss_size=65536};if(sigaltstack(&alt,0))return 6;
 struct sigaction sa={.sa_sigaction=observer,.sa_flags=SA_SIGINFO|SA_ONSTACK};sigemptyset(&sa.sa_mask);if(sigaction(SIGSEGV,&sa,0))return 7;
 run_case();return 8;
}
'''
(B/'observer.c').write_text(common)
native='.text\n.global run_case\nrun_case:\nmov %rsp,host_sp(%rip)\nmov guestsp(%rip),%rsp\nmov seedA(%rip),%eax\nmov seedB(%rip),%ebx\n.byte '+','.join('0x'+row['hex'][j:j+2] for j in range(0,len(row['hex']),2))+'\nud2\n.section .note.GNU-stack,"",@progbits\n'
(B/'native.S').write_text(native);cmds=[]
def run(cmd):
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
 assert p.returncode==0,(cmd,p.stdout,p.stderr);cmds.append(cmd);return p
run(['gcc','-O2','-no-pie',str(B/'observer.c'),str(B/'native.S'),'-o',str(B/'native')])
for mode in ['off','on']:
 asm='.text\n.global _recomp_guest_context_v2\n_recomp_guest_context_v2:\nadrp x16,ctx\nadd x16,x16,:lo12:ctx\nret\n.global run_case\nrun_case:\nadrp x16,seedA\nldr w19,[x16,:lo12:seedA]\nadrp x16,seedB\nldr w20,[x16,:lo12:seedB]\nadrp x16,guestsp\nldr x26,[x16,:lo12:guestsp]\nmov x28,#0\nmov x16,#0x20000000\nmsr nzcv,x16\n'+row[mode]+'brk #0\n'
 (B/(mode+'.S')).write_text(asm)
 run(['aarch64-linux-gnu-gcc','-static','-O2','-march=armv8.4-a+rcpc+flagm',str(B/'observer.c'),str(B/(mode+'.S')),'-o',str(B/mode)])
results=[]
for n in range(4):
 values={}
 for mode in ['native','off','on']:
  path=O/f'observer-{n}-{mode}.bin';cmd=[str(B/mode),str(n),str(path)]
  if mode!='native':cmd=['qemu-aarch64-static','-cpu','max',*cmd]
  run(cmd);v=struct.unpack('<QQQ',path.read_bytes());assert v[1]==0x800000000+8192-8 and v[2]==11;values[mode]=v[0]
 assert values['native']==values['off'],values
 results.append(dict(sample=n,observed_flags=values,on_mismatch=values['on']!=values['native']))
assert sum(x['on_mismatch'] for x in results)==3
(O/'observer-result.json').write_text(json.dumps(dict(status='PASS_PRE_OVERWRITE_FAULT_COUNTEREXAMPLE',source_case=row['name'],case_sha256=hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest(),results=results,commands=cmds,generated_sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in B.iterdir() if p.suffix in ['.c','.S']},scope='Actual T2347 emitted off/on case; native x86 fault EFLAGS compared with QEMU context PF/AF at failed guest return-address store. Controlled Linux signal observer, not production console handler. No callee instruction executes.'),indent=2)+'\n');print('PASS native==OFF 4/4; deliberately ungated ON diverges3/4 at CALL store fault')
