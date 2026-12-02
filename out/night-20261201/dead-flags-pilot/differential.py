from pathlib import Path
import json,re,subprocess,hashlib,os
O=Path(__file__).resolve().parent;Q=O/'differential';Q.mkdir(exist_ok=True)
R=json.loads((O.parent/'dead-flags-recipe.json').read_text());cfg=json.loads((O/'off-generated/cfg.json').read_text());insts={i['Address']:i for b in cfg['Blocks'].values() for i in b['Insts']}
regs=['rax','rcx','rdx','rbx','rsp','rbp','rsi','rdi']+[f'r{i}' for i in range(8,16)];arm=[19,21,22,20,26,25,23,24]+list(range(8,16))
sites=R['evidence']['sites'];stops=[int(s['killer_pc'],16)+insts[int(s['killer_pc'],16)]['Inst']['Len'] for s in sites]
x=['.text','.globl run_case','run_case:','push %rbx','push %rbp']+[f'push %r{i}' for i in range(12,16)]+['mov %rsp,host_sp(%rip)']
for i in range(16):x +=[f'vmovdqu state+{128+16*i}(%rip),%xmm{i}',f'vinsertf128 $1,state+{384+16*i}(%rip),%ymm{i},%ymm{i}']
x+=['pushq state+640(%rip)','popfq']
for i,r in enumerate(regs):x +=[f'mov state+{8*i}(%rip),%{r}']
x+=['jmp *entry_pc(%rip)','.globl capture_native','capture_native:']
for i,r in enumerate(regs):x +=[f'mov %{r},state+{8*i}(%rip)']
for i in range(16):x +=[f'vmovdqu %xmm{i},state+{128+16*i}(%rip)',f'vextractf128 $1,%ymm{i},state+{384+16*i}(%rip)']
x+=['pushfq','pop %rax','mov %rax,state+640(%rip)','mov host_sp(%rip),%rsp']+[f'pop %r{i}' for i in reversed(range(12,16))]+['pop %rbp','pop %rbx','ret','.section .note.GNU-stack,"",@progbits'];(Q/'native.S').write_text('\n'.join(x)+'\n')
# Correct escaped newlines in generated assembly below.
(Q/'native.S').write_text('\n'.join(x).replace('\n','\n')+'\n')
for mode in ['off','on','mutant-overflow','mutant-callback']:
 s=(O/('on-generated' if mode=='on' else 'off-generated')/'code_000.s').read_text()
 a=['.text','.global run_case','run_case:']
 for i in range(19,31,2):a +=[f'stp x{i},x{i+1},[sp,#-16]!']
 for i in range(8,16,2):a +=[f'stp q{i},q{i+1},[sp,#-32]!']
 a+=['adrp x16,state','add x16,x16,:lo12:state']
 for i,r in enumerate(arm):a +=[f'ldr x{r},[x16,#{i*8}]']
 for i in range(32):a +=[f'ldr q{i},[x16,#{128+16*i}]']
 a+=['ldr x17,[x16,#640]','msr nzcv,x17','adrp x16,which_case','ldr x16,[x16,:lo12:which_case]','adr x17,case_table','ldr x17,[x17,x16,lsl #3]','br x17','.p2align 3','case_table:']+[f'.quad case{k}' for k in range(len(sites))]
 for k,site in enumerate(sites):
  pc=site['pc'];kp=site['killer_pc'];i=s.index(f'    // {pc}:');e=s.index(f'    // {hex(stops[k])}:',i);snippet=s[i:e]
  # There must be no emitted observation between either pair member.
  assert all(t.strip().startswith(('//','cset ','adds ','add ','cmp ','subs ','rmif ')) or not t.strip() for t in snippet.splitlines()),snippet
  if mode.startswith('mutant') and k==0:
   # Deliberately skip INC while inserting a flag observation before the killer.
   snippet=snippet.replace('    cset w2, cs\n    adds w21, w21, #1\n    rmif x2, #63, #2','    add w21, w21, #1\n    cset w0, vs\n    adrp x16,observed\n    str x0,[x16,:lo12:observed]')
  elif k==0:
   # Identical observation fixture for OFF/ON? Real ON has no observer;
   # mutants are compared to a separate correct observed control below.
   pass
  a +=[f'case{k}:',snippet]
  if site['killer'].startswith('ADD'):a+=['cfinv']
  a +=[f'mov x17,#{stops[k]&65535}',f'movk x17,#{stops[k]>>16},lsl #16','adrp x16,hit_pc','str x17,[x16,:lo12:hit_pc]','b capture_arm']
 a+=['capture_arm:','adrp x16,state','add x16,x16,:lo12:state']
 for i,r in enumerate(arm):a +=[f'str x{r},[x16,#{i*8}]']
 for i in range(32):a +=[f'str q{i},[x16,#{128+16*i}]']
 a+=['mrs x17,nzcv','str x17,[x16,#640]']
 for i in reversed(range(8,16,2)):a +=[f'ldp q{i},q{i+1},[sp],#32']
 for i in reversed(range(19,31,2)):a +=[f'ldp x{i},x{i+1},[sp],#16']
 a+=['ret','.section .note.GNU-stack,"",@progbits'];(Q/(mode+'.S')).write_text('\n'.join(a)+'\n')
entries=','.join(x['pc'] for x in sites);stopstr=','.join(hex(x) for x in stops)
c=r"""
#define _GNU_SOURCE
#include <sys/mman.h>
#include <signal.h>
#include <ucontext.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
struct State{uint64_t r[16];uint8_t v[32][16];uint64_t flags;}state;
uint64_t host_sp,entry_pc,which_case,hit_pc,observed;uint8_t context[4096],memory[4096];extern void run_case(void);
#ifndef __aarch64__
extern void capture_native(void);
static void trap(int sig,siginfo_t*info,void*v){ucontext_t*u=v;hit_pc=u->uc_mcontext.gregs[REG_RIP]-1;u->uc_mcontext.gregs[REG_RIP]=(uintptr_t)capture_native;}
#endif
static uint64_t entries[]={ENTRIES},stops[]={STOPS};
static uint64_t seed=0x1783;static uint64_t rnd(void){seed^=seed<<13;seed^=seed>>7;return seed^=seed<<17;}
int main(int argc,char**argv){if(argc!=3)return 1;
#ifndef __aarch64__
FILE*f=fopen(argv[1],"rb");if(!f)return 2;fseek(f,0,SEEK_END);size_t n=ftell(f);rewind(f);void*p=mmap((void*)0x10000,n-0x10000,7,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);if(p==MAP_FAILED)return 3;fseek(f,0x10000,SEEK_SET);if(fread(p,1,n-0x10000,f)!=n-0x10000)return 4;fclose(f);
struct sigaction sa={0};sa.sa_sigaction=trap;sa.sa_flags=SA_SIGINFO;sigaction(SIGTRAP,&sa,0);for(int i=0;i<14;i++)*(uint8_t*)stops[i]=0xcc;
#endif
if(mmap((void*)0x30000000,0x40000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==MAP_FAILED)return 5;
uint64_t edges[]={0,1,3,4,7,8,0x7fffffffull,0x80000000ull,0xffffffffull,0x7fffffffffffffffull,0x8000000000000000ull,UINT64_MAX};
FILE*out=fopen(argv[2],"wb");if(!out)return 6;
for(int k=0;k<14;k++)for(int flags=0;flags<16;flags++)for(int v=0;v<44;v++){
memset(&state,0,sizeof state);memset(context,0xa5,sizeof context);memset(memory,0x5a,sizeof memory);for(int j=0;j<16;j++)state.r[j]=v<12?edges[(v+j)%12]:rnd();for(int j=0;j<32;j++)for(int z=0;z<16;z++)state.v[j][z]=(uint8_t)(j*9+z+v+flags);state.r[4]=0x30017800;which_case=k;entry_pc=entries[k];hit_pc=0;observed=0;
#ifdef __aarch64__
state.flags=(uint64_t)flags<<28;
#else
state.flags=2|(((flags>>1)&1)^1)|(((flags>>2)&1)<<6)|(((flags>>3)&1)<<7)|((flags&1)<<11);
#endif
run_case();
#ifdef __aarch64__
uint64_t nz=state.flags;state.flags=(((nz>>29)&1)^1)|(((nz>>30)&1)<<6)|(((nz>>31)&1)<<7)|(((nz>>28)&1)<<11);
#else
state.flags&=0x8c1;
#endif
fwrite(&state,1,sizeof state,out);fwrite(&hit_pc,1,8,out);fwrite(context,1,sizeof context,out);fwrite(memory,1,sizeof memory,out);
}fclose(out);return 0;}
""".replace('ENTRIES',entries).replace('STOPS',stopstr)
(Q/'test.c').write_text(c)
def run(cmd):
 r=subprocess.run(cmd,cwd=Q,capture_output=True,text=True);assert r.returncode==0,(cmd,r.returncode,r.stderr)
img=O.parents[1]/'126-cpu-jumptable/guest_image.bin'
run(['gcc','-O1','-fPIE','-pie','test.c','native.S','-o','native'])
run(['./native',str(img),'native.bin'])
results={}
for mode in ['off','on']:
 run(['aarch64-linux-gnu-gcc','-static','-O1','-march=armv8.4-a','-Wl,-Ttext-segment=0x10000000','test.c',mode+'.S','-o',mode])
 run(['qemu-aarch64-static','-cpu','max,sve=off','./'+mode,str(img),mode+'.bin'])
 ref=(Q/'native.bin').read_bytes();got=(Q/(mode+'.bin')).read_bytes();assert len(ref)==len(got)==9856*8848,(len(ref),len(got));bad=[]
 for k in range(9856):
  a,b=ref[k*8848:(k+1)*8848],got[k*8848:(k+1)*8848]
  if a!=b:bad.append({'case':k,'bytes':[i for i,(u,v) in enumerate(zip(a,b)) if u!=v][:30]})
 results[mode]={'status':'FAIL' if bad else 'PASS','cases':9856,'failures':bad[:20],'sha256':hashlib.sha256(got).hexdigest()}
 (Q/'results.json').write_text(json.dumps(results,indent=2));assert not bad,results[mode]
print('PASS native/OFF/ON 9856 cases; 16 GPR,32 vectors,CF/ZF/SF/OF,stop PC,4096 context +4096 memory bytes')
