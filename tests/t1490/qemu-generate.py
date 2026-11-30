from pathlib import Path
import sys
O=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path('/mnt/v/masseffect/me1-sw2/out/126-cpu-jumptable');O.joinpath('qemu').mkdir(exist_ok=True)
# Linux wrappers for the original x86 block and the unchanged extracted ARM translation.
regs=['rax','rcx','rdx','rbx','rsp','rbp','rsi','rdi']+[f'r{i}' for i in range(8,16)]
arm=[19,21,22,20,26,25,23,24]+list(range(8,16))
x=['.text','.globl run_case','run_case:']
x+=['push %rbx','push %rbp']+[f'push %r{i}' for i in range(12,16)]+['mov %rsp, host_sp(%rip)']
for i in range(16):x+=[f'vmovdqu state+{128+16*i}(%rip), %xmm{i}',f'vinsertf128 $1, state+{128+256+16*i}(%rip), %ymm{i}, %ymm{i}']
for i,r in enumerate(regs):x+=[f'mov state+{i*8}(%rip), %{r}']
x+=['jmp *entry_pc(%rip)','.globl capture_native','capture_native:']
for i,r in enumerate(regs):x+=[f'mov %{r}, state+{i*8}(%rip)']
for i in range(16):x+=[f'vmovdqu %xmm{i}, state+{128+16*i}(%rip)',f'vextractf128 $1, %ymm{i}, state+{128+256+16*i}(%rip)']
x+=['pushfq','pop %rax','mov %rax, state+640(%rip)','mov host_sp(%rip), %rsp']+[f'pop %r{i}' for i in reversed(range(12,16))]+['pop %rbp','pop %rbx','ret','.section .note.GNU-stack,"",@progbits']
(O/'qemu/native.S').write_text('\n'.join(x)+'\n')
a=['.text','.global run_case','run_case:']
for i in range(19,31,2):a+=[f'stp x{i}, x{i+1}, [sp, #-16]!']
for i in range(8,16,2):a+=[f'stp q{i}, q{i+1}, [sp, #-32]!']
a+=['adrp x16, state','add x16, x16, :lo12:state']
for i,r in enumerate(arm):a+=[f'ldr x{r}, [x16, #{i*8}]']
for i in range(32):a+=[f'ldr q{i}, [x16, #{128+16*i}]']
a+=['mov x27, #0','mov x28, #0','b L_fn_0x57f210_loc_0x57f3eb']
s=(O/'function.elf.s').read_text();i=s.index('L_fn_0x57f210_loc_0x57f3eb:');e=s.index('L_fn_0x57f210_loc_0x57f590:');a+=[s[i:e],'L_fn_0x57f210_loc_0x57f590:','adrp x16, state','add x16, x16, :lo12:state']
for i,r in enumerate(arm):a+=[f'str x{r}, [x16, #{i*8}]']
for i in range(32):a+=[f'str q{i}, [x16, #{128+16*i}]']
a+=['mrs x17,nzcv','str x17,[x16,#640]']
for i in reversed(range(8,16,2)):a+=[f'ldp q{i}, q{i+1}, [sp], #32']
for i in reversed(range(19,31,2)):a+=[f'ldp x{i}, x{i+1}, [sp], #16']
a+=['ret','_recomp_indirect_jump:','brk #1','_recomp_guest_context_v2:','adrp x16, context','add x16,x16,:lo12:context','ret','_fn_0x4350a0:','fmov d0,#1.25','add x26,x26,#8','ret','_fn_0x1cf7200:','fmov s0,#0.5','add x26,x26,#8','ret','_fn_0x1cf6a60:','mov w16,#0x3f000000','str w16,[x24]','mov w16,#0x3f400000','str w16,[x23]','add x26,x26,#8','ret','.section .note.GNU-stack,"",@progbits']
(O/'qemu/arm.S').write_text('\n'.join(a)+'\n')
(O/'qemu/test.c').write_text(r'''
#define _GNU_SOURCE
#include <sys/mman.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
struct State {uint64_t r[16]; uint8_t v[32][16]; uint64_t flags;} state;
uint64_t host_sp,entry_pc=0x57f3eb; uint8_t context[4096];
extern void run_case(void);
#ifndef __aarch64__
extern void capture_native(void);
#endif
static void patch(uintptr_t at,const void*p,size_t n){memcpy((void*)at,p,n);}
int main(int argc,char**argv){
 if(argc!=3)return 1;
 FILE *f=fopen(argv[1],"rb");if(!f)return 2; fseek(f,0,SEEK_END);size_t n=ftell(f);rewind(f);
 void *img=mmap((void*)0x10000,n-0x10000,7,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);if(img==MAP_FAILED)return 3;
 fseek(f,0x10000,SEEK_SET);if(fread(img,1,n-0x10000,f)!=n-0x10000)return 4;fclose(f);
 void *mem=mmap((void*)0x30000000,0x40000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);if(mem==MAP_FAILED)return 5;
#ifndef __aarch64__
 // Controlled external providers; all arithmetic and table transfer bytes stay original.
 uint8_t d[]={0x48,0xb8,0,0,0,0,0,0,0,0,0x66,0x48,0x0f,0x6e,0xc0,0xc3};uint64_t q=0x3ff4000000000000ull;memcpy(d+2,&q,8);
 // Preserve RAX just as the ARM provider does.
 uint8_t stubd[]={0x50,0x48,0xb8,0,0,0,0,0,0,0,0,0x66,0x48,0x0f,0x6e,0xc0,0x58,0xc3};memcpy(stubd+3,&q,8);patch(0x4350a0,stubd,sizeof stubd);
 uint8_t stubs[]={0x50,0xb8,0,0,0,0,0x66,0x0f,0x6e,0xc0,0x58,0xc3};uint32_t h=0x3f000000;memcpy(stubs+2,&h,4);patch(0x1cf7200,stubs,sizeof stubs);
 uint8_t trig[]={0xc7,0x07,0,0,0,0x3f,0xc7,0x06,0,0,0x40,0x3f,0xc3};patch(0x1cf6a60,trig,sizeof trig);
 uint8_t jump[14]={0xff,0x25,0,0,0,0};void *stop=capture_native;memcpy(jump+6,&stop,8);patch(0x57f590,jump,14);
#endif
 FILE*out=fopen(argv[2],"wb");if(!out)return 6;
 for(int k=0;k<32;k++){
  memset(mem,0xa5,0x40000);memset(&state,0,sizeof state);
  for(int j=0;j<16;j++)state.r[j]=0x1234500000000000ull+j*0x102030405ull;
  for(int j=0;j<32;j++)for(int z=0;z<16;z++)state.v[j][z]=(uint8_t)(j*9+z+k);
  state.r[0]=0xabc00000+k;state.r[3]=0x30021000;state.r[4]=0x30017800;state.r[5]=0x30018000;state.r[7]=0x30020000;
  *(uint16_t*)0x30020018=(k%4)*2+((k&16)?0xfff8:0);
  *(uint64_t*)0x30017ee8=0x30022000;
  *(uint32_t*)0x3002201c=(k&4)?3:0;
  float x=(k&8)?-3.0f:3.0f,y=(k&8)?-4.0f:4.0f;
  memcpy((void*)0x30017f3c,&x,4);memcpy(state.v[1],&y,4);
  run_case();
#ifdef __aarch64__
  uint64_t nz=state.flags;state.flags=(((nz>>29)&1)^1)|(((nz>>30)&1)<<6)|(((nz>>31)&1)<<7)|(((nz>>28)&1)<<11);
#else
  state.flags&=0x8c1;
#endif
  fwrite(&state,1,sizeof state,out);fwrite((void*)0x30017ea0,1,0x160,out);
 }
 fclose(out);return 0;
}
''')
print('test wrappers generated')
