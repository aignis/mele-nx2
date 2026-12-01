from pathlib import Path
import sys,subprocess,re,json,hashlib
O=Path(__file__).resolve().parent.parent;W=Path('/home/icasula/e1-t1517-safe-dispatch');profile='--profile' in sys.argv;production='--production-contract' in sys.argv;Q=O/'tests'/('case-'+__import__('os').environ.get('CASE','pilot'));Q.mkdir(exist_ok=True)
sys.path.insert(0,str(W/'tools'));from macho_asm_to_elf import convert_line
sys.path.insert(0,str(O.parent/'130-safe-dispatch/source'));from safe_dispatch_corpus import transform
raw=(Q/'generated/code_000.s').read_text();raw='\n'.join(convert_line(l) for l in raw.splitlines())+'\n';
if profile:
 sys.path.insert(0,'/home/icasula/e2-t1214-profiler/tests/t1205');from transform import transform as pf_transform
 raw,pfc=pf_transform(raw,certified={'_lift_safe_call'})
 raw=re.sub(r'    // PF BEGIN\n    stp x29, x30, \[sp, #-16\]!\n    bl pf_bridge\n    \.word 3, 0\n    \.quad [0-9]+\n    ldp x29, x30, \[sp\], #16\n    // PF END\n(?=    b _lift_safe_jump_live)', '',raw)
new,m=transform(raw);(Q/'guest.S').write_text(new);(Q/'metadata.json').write_text(json.dumps(m,indent=2))
regs=['rax','rcx','rdx','rbx','rsp','rbp','rsi','rdi']+[f'r{i}' for i in range(8,16)];arm=[19,21,22,20,26,25,23,24]+list(range(8,16))
x=['.text','.globl run_case','run_case:','push %rbx','push %rbp']+[f'push %r{i}' for i in range(12,16)]+['mov %rsp,host_sp(%rip)']
for i in range(16):x +=[f'vmovdqu state+{128+16*i}(%rip),%xmm{i}',f'vinsertf128 $1,state+{384+16*i}(%rip),%ymm{i},%ymm{i}']
for i,r in enumerate(regs):x +=[f'mov state+{i*8}(%rip),%{r}']
x+=['pushq state+640(%rip)','popfq','jmp *entry_pc(%rip)','.globl capture_native','capture_native:']
for i,r in enumerate(regs):x +=[f'mov %{r},state+{i*8}(%rip)']
for i in range(16):x +=[f'vmovdqu %xmm{i},state+{128+16*i}(%rip)',f'vextractf128 $1,%ymm{i},state+{384+16*i}(%rip)']
x+=['mov host_sp(%rip),%rsp','pushfq','pop %rax','mov %rax,state+640(%rip)','cld','mov host_sp(%rip),%rsp']+[f'pop %r{i}' for i in reversed(range(12,16))]+['pop %rbp','pop %rbx','ret','.section .note.GNU-stack,"",@progbits'];(Q/'native.S').write_text('\n'.join(x)+'\n')
a=['.text','.global run_case','run_case:']
for i in range(19,31,2):a +=[f'stp x{i},x{i+1},[sp,#-16]!']
for i in range(8,16,2):a +=[f'stp q{i},q{i+1},[sp,#-32]!']
a +=['adrp x16,state','add x16,x16,:lo12:state']
for i,r in enumerate(arm):a +=[f'ldr x{r},[x16,#{8*i}]']
for i in range(32):a +=[f'ldr q{i},[x16,#{128+16*i}]']
a+=['mov x27,#0','mov x28,#0','adrp x16,input_nzcv','ldr x17,[x16,:lo12:input_nzcv]','msr nzcv,x17','bl _fn_0x100000','adrp x16,state','add x16,x16,:lo12:state']
for i,r in enumerate(arm):a +=[f'str x{r},[x16,#{8*i}]']
for i in range(32):a +=[f'str q{i},[x16,#{128+16*i}]']
a+=['mrs x17,nzcv','str x17,[x16,#640]']
for i in reversed(range(8,16,2)):a +=[f'ldp q{i},q{i+1},[sp],#32']
for i in reversed(range(19,31,2)):a +=[f'ldp x{i},x{i+1},[sp],#16']
a+=['ret','.section .note.GNU-stack,"",@progbits'];(Q/'arm.S').write_text('\n'.join(a)+'\n')
(Q/'test.c').write_text(r"""
#define _GNU_SOURCE
#include <sys/mman.h>
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#ifdef __aarch64__
#include "lift_safe_dispatch.h"
#include "guest_context.h"
extern const LiftSafeRow __lift_safe_rows_begin[],__lift_safe_rows_end[];
static void unexpected(void*x){(void)x;abort();}
#endif
struct State{uint64_t r[16];uint8_t v[32][16];uint64_t flags;}state;
uint64_t host_sp,entry_pc=0x100000,input_nzcv;extern void run_case(void);
#ifndef __aarch64__
extern void capture_native(void);
#endif
int main(int argc,char**argv){assert(argc==3);FILE*f=fopen(argv[1],"rb");assert(f);fseek(f,0,SEEK_END);size_t n=ftell(f);rewind(f);void*p=mmap((void*)0x10000,n-0x10000,7,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(p!=MAP_FAILED);fseek(f,0x10000,SEEK_SET);assert(fread(p,1,n-0x10000,f)==n-0x10000);fclose(f);assert(mmap((void*)0x30000000,0x40000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)!=MAP_FAILED);
#ifndef __aarch64__
assert(mmap((void*)0x400000,4096,7,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)!=MAP_FAILED);uint8_t jump[14]={0xff,0x25,0,0,0,0};void*stop=capture_native;memcpy(jump+6,&stop,8);memcpy((void*)0x400000,jump,14);
#else
LiftSafeState s;size_t count=(size_t)(__lift_safe_rows_end-__lift_safe_rows_begin);assert(count>=5);
#ifdef LIFT_SAFE_CERTIFIED_SESSION
LiftSafeRow mutable[5];memcpy(mutable,__lift_safe_rows_begin,sizeof mutable);LiftSafeState invalid;assert(!lift_safe_init(&invalid,mutable,count,1));
#endif
assert(lift_safe_init(&s,__lift_safe_rows_begin,count,1));assert(lift_safe_register(&s,0));assert(lift_safe_arm(&s));assert(lift_safe_bind(&s,0,unexpected,0));
#endif
FILE*out=fopen(argv[2],"wb");assert(out);uint64_t values[]={0,UINT64_MAX,0x7fffffffffffffff,UINT64_MAX-1,14,15,0x8000000000000000,42,0x7f,0x80,0xff,0x7fff,0x8000,0xffff,0x7fffffff,0x80000000};for(unsigned k=0;k<4096;k++){memset((void*)0x30017700,0xa5,0x200);memset(&state,0,sizeof state);for(unsigned j=0;j<16;j++)state.r[j]=0x1234500000000000ull+j*0x102030405ull+k;for(unsigned j=0;j<32;j++)for(unsigned z=0;z<16;z++)state.v[j][z]=(uint8_t)(k+j*11+z);state.r[1]=0x1234500000000000ull|((k%64)+64*((k/1024)%4));state.r[3]=values[(k/64)%16];state.r[4]=0x30017800;*(uint64_t*)0x30017800=0x400000;*(uint64_t*)0x300177e8=values[(k/64)%16];unsigned seed=k/64;state.flags=(seed&1)|((seed&2)<<1)|((seed&4)<<2)|((seed&8)<<3)|((seed&16)<<3)|((seed&32)<<5)|((seed&2)<<10);input_nzcv=(((state.flags>>7)&1)<<31)|(((state.flags>>6)&1)<<30)|((!(state.flags&1))<<29)|(((state.flags>>11)&1)<<28);
#ifdef __aarch64__
LiftGuestContext*c=lift_guest_context_current();c->pf=(state.flags>>2)&1;c->af=(state.flags>>4)&1;c->df=(state.flags>>10)&1;
#endif
uint64_t raw_count=state.r[1];run_case();
#ifdef __aarch64__
uint64_t nz=state.flags;state.flags=(((nz>>29)&1)^1)|(((nz>>30)&1)<<6)|(((nz>>31)&1)<<7)|(((nz>>28)&1)<<11)|((uint64_t)c->pf<<2)|((uint64_t)c->af<<4)|((uint64_t)c->df<<10);state.flags&=MASK;
#else
state.flags&=MASK;
#endif
assert(state.r[4]==0x30017808);fwrite(&state,1,sizeof state,out);fwrite((void*)0x300177e0,1,0x40,out);}
fclose(out);
#ifdef __aarch64__
assert(atomic_load(&s.entries)==4096 && atomic_load(&s.locals)>=4096);lift_safe_unbind();
#endif
return 0;}
""".replace("MASK",__import__("os").environ.get("MASK","0xcd5")))
if 'ptest' in __import__('os').environ.get('CASE',''):
 p=Q/'test.c';s=p.read_text();s=s.replace('uint64_t raw_count=state.r[1];',r'for(unsigned z=0;z<32;z++){unsigned a=(k/16)%8,b=(k/128)%8;uint8_t va=a==0?0:a==1?255:a==2?(z<16?255:0):a==3?(z>=16?255:0):a==4?0x55:a==5?0xaa:a==6?(1u<<(z%8)):(uint8_t)~(1u<<(z%8));uint8_t vb=b==0?0:b==1?255:b==2?(z<16?255:0):b==3?(z>=16?255:0):b==4?0x55:b==5?0xaa:b==6?(1u<<(z%8)):(uint8_t)~(1u<<(z%8));state.v[z<16?0:16][z%16]=va;state.v[z<16?1:17][z%16]=vb;}memcpy((void*)0x300177c0,state.v[0],16);memcpy((void*)0x300177d0,state.v[16],16);uint64_t raw_count=state.r[1];');p.write_text(s)
if False:
 p=Q/'test.c';s=p.read_text();s=s.replace('uint64_t raw_count=state.r[1];run_case();','uint64_t fp[]={0,0x8000000000000000ull,0x3ff0000000000000ull,0xbff0000000000000ull,0x7ff0000000000000ull,0xfff0000000000000ull,0x7ff8000000000001ull,0xfff8000000000001ull};memcpy(state.v[0],&fp[k%8],8);memcpy(state.v[1],&fp[(k/8)%8],8);uint64_t raw_count=state.r[1];run_case();');p.write_text(s)
if False:
 p=Q/'test.c';p.write_text(p.read_text().replace('atomic_load(&s.entries)==4096','atomic_load(&s.entries)==0'))
if profile:
 p=Q/'test.c';c=p.read_text().replace('#include "guest_context.h"','#include "guest_context.h"\n#include "lift_safe_adapters.h"\n#include "profiler.h"\nstatic int identity;\nstatic void observe(void*x,const LiftSafeFrame*f,unsigned kind){lift_safe_profiler_event(x,f,kind);pf_sample(1);}')
 c=c.replace('assert(lift_safe_arm(&s));','assert(pf_configure(1)==0);pf_activate(&identity,1);assert(lift_safe_set_profile(&s,observe,0));assert(lift_safe_arm(&s));')
 c=c.replace('LiftGuestContext*c=lift_guest_context_current();','pf_reset(&identity);pf_event(PF_ROOT,0,0);LiftGuestContext*c=lift_guest_context_current();')
 c=c.replace('assert(atomic_load(&s.entries)==4096', 'PfFailure failures[4];assert(pf_failures(failures,4)==0);const PfSample*records;size_t nr=pf_records(&records);assert(nr==128);for(size_t z=0;z<nr;z++)assert(records[z].coverage==PF_VALID && records[z].function==0x100000 && records[z].depth==1);assert(atomic_load(&s.entries)==4096')
 p.write_text(c)
def run(a):
 if production and a[0]=='aarch64-linux-gnu-gcc':a=[('-DLIFT_SAFE_CERTIFIED_SESSION=1' if x=='-DLIFT_SAFE_TEST_ONLY=1' else x) for x in a]
 if profile and a[0]=='aarch64-linux-gnu-gcc':
  P=Path('/home/icasula/e2-t1214-profiler/runtime/switch/profiler');a[1:1]=['-I'+str(P),str(P/'profiler.c'),str(P/'bridge.S'),str(W/'runtime/bare/lift_safe_profiler.c')]
 subprocess.run(a,cwd=Q,check=True)

run(['gcc','-O0','-fPIE','-pie','test.c','native.S','-o','native'])
B=W/'runtime/bare';run(['aarch64-linux-gnu-gcc','-static','-O0','-march=armv8.4-a','-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_TEST_ONLY=1','-I'+str(B),'-Wl,-Ttext-segment=0x10000000','-Wl,-T,'+str(O.parent/'130-safe-dispatch/source/safe_dispatch_metadata.ld'),'test.c','arm.S','guest.S',str(B/'lift_safe_dispatch.c'),str(B/'safe_dispatch_guest.S'),str(B/'guest_context.c'),str(B/'guest_context.S'),'-o','arm'])
img=Q/'generated/guest.bin';run(['./native',str(img),'native.bin']);run(['qemu-aarch64-static','-cpu','max,sve=off','./arm',str(img),'arm.bin'])
n=(Q/'native.bin').read_bytes();a=(Q/'arm.bin').read_bytes();assert len(n)==len(a)==4096*(648+64);bad=[dict(case=k,bytes=[j for j,(u,v) in enumerate(zip(n[k*712:(k+1)*712],a[k*712:(k+1)*712])) if u!=v]) for k in range(4096) if n[k*712:(k+1)*712]!=a[k*712:(k+1)*712]]
r=dict(status='FAIL' if bad else 'PASS',cases=4096,scope='Actual x86 versus opt-in safe-lifter and real typed bridge: 16 GPR, 32 vector halves, 64 stack bytes; defined integer flags selected by per-case input mask. PF/AF generation or preservation is opcode-dependent; undefined flags are excluded.',failures=bad,native_sha256=hashlib.sha256(n).hexdigest(),arm_sha256=hashlib.sha256(a).hexdigest());(Q/'comparison.json').write_text(json.dumps(r,indent=2));assert not bad,bad;print('PASS native/QEMU safe-lifter + immutable metadata',4096)
