from pathlib import Path
import re,subprocess,json,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/142/t1747');Q=O/'qemu';Q.mkdir(exist_ok=True)
regs=['rax','rcx','rdx','rbx','rsp','rbp','rsi','rdi']+[f'r{i}' for i in range(8,16)];arm=[19,21,22,20,26,25,23,24]+list(range(8,16))
x=['.text','.globl run_case','run_case:','push %rbx','push %rbp']+[f'push %r{i}' for i in range(12,16)]+['mov %rsp, host_sp(%rip)']
for i in range(16):x +=[f'vmovdqu state+{128+16*i}(%rip), %xmm{i}',f'vinsertf128 $1, state+{384+16*i}(%rip), %ymm{i}, %ymm{i}']
for i,r in enumerate(regs):x +=[f'mov state+{i*8}(%rip), %{r}']
x+=['jmp *entry_pc(%rip)','.globl capture_native','capture_native:']
for i,r in enumerate(regs):x +=[f'mov %{r}, state+{i*8}(%rip)']
for i in range(16):x +=[f'vmovdqu %xmm{i}, state+{128+16*i}(%rip)',f'vextractf128 $1, %ymm{i}, state+{384+16*i}(%rip)']
x+=['pushfq','pop %rax','mov %rax,state+640(%rip)','mov host_sp(%rip),%rsp']+[f'pop %r{i}' for i in reversed(range(12,16))]+['pop %rbp','pop %rbx','ret','.section .note.GNU-stack,"",@progbits'];(Q/'native.S').write_text('\n'.join(x)+'\n')
s=(O/'function.elf.s').read_text();a=['.text','.global run_case','run_case:']
for i in range(19,31,2):a +=[f'stp x{i},x{i+1},[sp,#-16]!']
for i in range(8,16,2):a +=[f'stp q{i},q{i+1},[sp,#-32]!']
a+=['adrp x16,state','add x16,x16,:lo12:state']
for i,r in enumerate(arm):a +=[f'ldr x{r},[x16,#{i*8}]']
for i in range(32):a +=[f'ldr q{i},[x16,#{128+16*i}]']
a+=['mov x27,#0','mov x28,#0','adrp x16,which_case','ldr x16,[x16,:lo12:which_case]','cbnz x16,case2','b case1']
targets=[[0x7e597,0x7e5b9,0x7e5ca,0x7e5ea,0x7e602,0x7e61a,0x7e5b2],[0x7f09a,0x7f0bd,0x7f0ce,0x7f0ef,0x7f108,0x7f120,0x7f0b6]]
for k,(lo,end) in enumerate([(0x7e578,0x7e597),(0x7f07a,0x7f09a)]):
 i=s.index(f'    // {hex(lo)}:');e=s.index(f'L_fn_0x7b330_loc_{hex(end)}:',i);a +=[f'case{k+1}:',s[i:e]]
 for target in targets[k]:a +=[f'L_fn_0x7b330_loc_{hex(target)}:',f'movz x17,#{target&65535}',f'movk x17,#{target>>16},lsl #16','adrp x16,hit_pc','str x17,[x16,:lo12:hit_pc]','b capture_arm']
a+=['capture_arm:','adrp x16,state','add x16,x16,:lo12:state']
for i,r in enumerate(arm):a +=[f'str x{r},[x16,#{i*8}]']
for i in range(32):a +=[f'str q{i},[x16,#{128+16*i}]']
a+=['mrs x17,nzcv','str x17,[x16,#640]']
for i in reversed(range(8,16,2)):a +=[f'ldp q{i},q{i+1},[sp],#32']
for i in reversed(range(19,31,2)):a +=[f'ldp x{i},x{i+1},[sp],#16']
a+=['ret','_recomp_indirect_jump:','brk #1','_recomp_guest_context_v2:','adrp x16,context','add x16,x16,:lo12:context','ret','.section .note.GNU-stack,"",@progbits'];(Q/'arm.S').write_text('\n'.join(a)+'\n')
(Q/'test.c').write_text(r"""
#define _GNU_SOURCE
#include <sys/mman.h>
#include <signal.h>
#include <ucontext.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
struct State{uint64_t r[16];uint8_t v[32][16];uint64_t flags;}state;
uint64_t host_sp,entry_pc,which_case,hit_pc;uint8_t context[4096];extern void run_case(void);
#ifndef __aarch64__
extern void capture_native(void);
static void trap(int sig,siginfo_t*info,void*v){ucontext_t*u=v;hit_pc=u->uc_mcontext.gregs[REG_RIP]-1;u->uc_mcontext.gregs[REG_RIP]=(uintptr_t)capture_native;}
#endif
int main(int argc,char**argv){if(argc!=3)return 1;FILE*f=fopen(argv[1],"rb");if(!f)return 2;fseek(f,0,SEEK_END);size_t n=ftell(f);rewind(f);void*p=mmap((void*)0x10000,n-0x10000,7,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);if(p==MAP_FAILED)return 3;fseek(f,0x10000,SEEK_SET);if(fread(p,1,n-0x10000,f)!=n-0x10000)return 4;fclose(f);if(mmap((void*)0x30000000,0x40000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==MAP_FAILED)return 5;
#ifndef __aarch64__
struct sigaction sa={0};sa.sa_sigaction=trap;sa.sa_flags=SA_SIGINFO;sigaction(SIGTRAP,&sa,0);
uintptr_t stops[]={0x7e597,0x7e5b9,0x7e5ca,0x7e5ea,0x7e602,0x7e61a,0x7e5b2,0x7f09a,0x7f0bd,0x7f0ce,0x7f0ef,0x7f108,0x7f120,0x7f0b6};for(int i=0;i<14;i++)*(uint8_t*)stops[i]=0xcc;
#endif
FILE*out=fopen(argv[2],"wb");if(!out)return 6;for(int k=0;k<64;k++){memset(&state,0,sizeof state);memset(context,0,sizeof context);for(int j=0;j<16;j++)state.r[j]=0x1234500000000000ull+j*0x102030405ull+k;for(int j=0;j<32;j++)for(int z=0;z<16;z++)state.v[j][z]=(uint8_t)(j*9+z+k);state.r[3]=(k%8==7)?UINT64_MAX:k%8;state.r[4]=0x30017800;state.r[5]=0x30018000;which_case=(k/8)%2;entry_pc=which_case?0x7f07a:0x7e578;hit_pc=0;run_case();
#ifdef __aarch64__
uint64_t nz=state.flags;state.flags=(((nz>>29)&1)^1)|(((nz>>30)&1)<<6)|(((nz>>31)&1)<<7)|(((nz>>28)&1)<<11);
#else
state.flags&=0x8c1;
#endif
fwrite(&state,1,sizeof state,out);fwrite(&hit_pc,1,8,out);}fclose(out);return 0;}
""")
def run(a):subprocess.run(a,cwd=Q,check=True)
img=Path('/mnt/v/masseffect/me1-sw2/out/126-cpu-jumptable/guest_image.bin')
run(['gcc','-O0','-fPIE','-pie','test.c','native.S','-o','native'])
run(['aarch64-linux-gnu-gcc','-static','-O0','-march=armv8.4-a','-Wl,-Ttext-segment=0x10000000','test.c','arm.S','-o','arm'])
run(['./native',str(img),'native.bin']);run(['qemu-aarch64-static','-cpu','max,sve=off','./arm',str(img),'arm.bin'])
n=(Q/'native.bin').read_bytes();a=(Q/'arm.bin').read_bytes();assert len(n)==len(a)==64*656
bad=[dict(case=k,bytes=[j for j,(u,v) in enumerate(zip(n[k*656:(k+1)*656],a[k*656:(k+1)*656])) if u!=v]) for k in range(64) if n[k*656:(k+1)*656]!=a[k*656:(k+1)*656]]
r=dict(status='FAIL' if bad else 'PASS',cases=64,tables=2,table_targets=12,default_paths=2,registers=16,vectors=32,flags='CF ZF SF OF',compare_stop_pc=True,failures=bad,native_sha256=hashlib.sha256(n).hexdigest(),arm_sha256=hashlib.sha256(a).hexdigest(),scope='Actual original guarded table-dispatch bytes versus regenerated ARM, stop before target body; indices 0..6 and UINT64_MAX; no full-function/game claim')
(Q/'comparison.json').write_text(json.dumps(r,indent=2));assert not bad,bad;print('PASS',r['cases'],'native/QEMU table dispatch cases')
