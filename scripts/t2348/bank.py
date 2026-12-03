"""Directed x86 versus QEMU AArch64 flag-liveness bank; no corpus input."""
from pathlib import Path
import subprocess,json,hashlib,sys,shutil,re
O=Path('/mnt/v/masseffect/me1-sw2/out/t2348-memory-order');O.mkdir(exist_ok=True,parents=True)
B=Path('/tmp/me1-build/t2348-bank');B.mkdir(exist_ok=True,parents=True)
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
commands=[]
def run(cmd):
 inputs={str(Path(a)):sha(a) for i,a in enumerate(cmd) if isinstance(a,str) and Path(a).is_file() and (i==0 or Path(a).suffix in ['.c','.S','.py'])}
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
 if p.returncode: print(p.stdout,p.stderr,flush=True)
 p.check_returncode()
 assert all(sha(k)==v for k,v in inputs.items()),'Source changed during command'
 commands.append(dict(command=cmd,inputs_before_after_sha256=inputs))
 return p
rows=json.loads((O/'cases.json').read_text())
regs=['rax','rcx','rdx','rbx','rsp','rbp','rsi','rdi','r8','r9','r10','r11','r12','r13','r14','r15']
pins=['x19','x21','x22','x20','x26','x25','x23','x24','x8','x9','x10','x11','x12','x13','x14','x15']
common=r'''
#include <stdint.h>
#include <stdio.h>
#include <sys/mman.h>
#include <string.h>
uint64_t state[16],host_sp,which_case; unsigned char ctx[256];
extern void run_case(void);
int main(int argc,char**argv){
 FILE*f=fopen(argv[1],"wb");if(!f)return 2;
 uint64_t base=0x800000000ull;
 if(mmap((void*)base,65536,3,0x32,-1,0)!=(void*)base)return 3;
 uint64_t seed=0x513794aad;for(unsigned c=0;c<CASES;c++)for(unsigned n=0;n<128;n++){
 memset((void*)base,0,65536);memset(ctx,0,sizeof(ctx));
 for(int i=0;i<16;i++){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;state[i]=seed;}
 state[4]=base+64000;state[7]=base;which_case=c;
 run_case();state[2]&=0x8d5;state[4]-=base;state[7]-=base;
 fwrite(state,1,sizeof(state),f);fwrite((void*)base,1,64,f);
 }fclose(f);return 0;}
'''
offsets=','.join(str(r['offset']) for r in rows)
bitindex=','.join('1' if r['hex'].startswith(('f00fab07','66f00fbb07')) else '0' for r in rows)
wide8=','.join('1' if r['hex'].startswith('f00fc70f') else '0' for r in rows)
common=common.replace('uint64_t state[16]', 'static unsigned bitindex[]={'+bitindex+'}; static unsigned offsets[]={'+offsets+'}; static unsigned wide8[]={'+wide8+'}; uint64_t state[16]')
common=common.replace('state[7]=base;', 'state[7]=base+offsets[c]; if(bitindex[c])state[0]&=15; for(unsigned j=0;j<8192;j++)((unsigned char*)base)[j]=(unsigned char)(j*31+n*17); if(n&1){uint64_t a=state[0],d=state[2];if(wide8[c])a=(uint32_t)a|((uint64_t)(uint32_t)d<<32);memcpy((void*)state[7],&a,8);memcpy((void*)(state[7]+8),&d,8);}')
common=common.replace('base,1,64,f','base,1,8192,f')
(B/'test.c').write_text(common)
def arm_source(mode):
 # Helper model obeys output-only-x16 ABI; runtime TLS coverage is separate.
 arm='.text\n.global _recomp_guest_context_v2\n_recomp_guest_context_v2:\nadrp x16,ctx\nadd x16,x16,:lo12:ctx\nret\n.global run_case\nrun_case:\n'
 for a,b in [(19,20),(21,22),(23,24),(25,26),(27,28),(29,30)]:arm+=f'stp x{a},x{b},[sp,#-16]!\n'
 arm+='adrp x16,state\nadd x16,x16,:lo12:state\n'
 for i,r in enumerate(pins):arm+=f'ldr {r},[x16,#{i*8}]\n'
 arm+='mov x27,#0\nmov x28,#0\nadrp x16,which_case\nldr x16,[x16,:lo12:which_case]\n'
 for i,row in enumerate(rows):arm+=f'cmp x16,#{i}\nb.eq case{i}\n'
 for i,row in enumerate(rows):arm+=f'case{i}:\nmov x16,#0x20000000\nmsr nzcv,x16\n'+re.sub(r'\bL_[A-Za-z0-9_]+',lambda m:m[0]+'_case'+str(i),row[mode])+'b capture\n'
 arm+='capture:\nadrp x16,state\nadd x16,x16,:lo12:state\n'
 for i,r in enumerate(pins):arm+=f'str {r},[x16,#{i*8}]\n'
 # Preserve raw NZCV independently for off/on comparison.
 arm+='mrs x17,nzcv\nadrp x16,raw_nzcv\nstr x17,[x16,:lo12:raw_nzcv]\n'
 for a,b in [(29,30),(27,28),(25,26),(23,24),(21,22),(19,20)]:arm+=f'ldp x{a},x{b},[sp],#16\n'
 return arm+'ret\n'
native='.text\n.global run_case\nrun_case:\n'
for r in ['rbx','rbp','r12','r13','r14','r15']:native+=f'push %{r}\n'
native+='mov %rsp,host_sp(%rip)\n'
for i,r in enumerate(regs):native+=f'mov state+{i*8}(%rip),%{r}\n'
native+='mov which_case(%rip),%rdx\nlea table(%rip),%rax\nmov (%rax,%rdx,8),%rax\nmov %rax,entry(%rip)\nmov state(%rip),%rax\nmov state+16(%rip),%rdx\npushq $0x202\npopfq\njmp *entry(%rip)\n'
for i,row in enumerate(rows):native+=f'case{i}:\n.byte '+','.join('0x'+row['hex'][j:j+2] for j in range(0,len(row['hex']),2))+'\njmp capture\n'
native+='capture:\n'
for i,r in enumerate(regs):native+=f'mov %{r},state+{i*8}(%rip)\n'
native+='mov host_sp(%rip),%rsp\n'
for r in ['r15','r14','r13','r12','rbp','rbx']:native+=f'pop %{r}\n'
native+='ret\n.data\nentry: .quad 0\ntable:\n'+''.join(f'.quad case{i}\n' for i in range(len(rows)))
(B/'native.S').write_text(native)
run(['gcc','-O2','-DCASES='+str(len(rows)),'-no-pie',str(B/'test.c'),str(B/'native.S'),'-o',str(B/'native')])
run([str(B/'native'),str(O/'native.bin')])
for mode in ['off','on']:
 (B/(mode+'.S')).write_text(arm_source(mode))
 arm_c=common.replace('uint64_t state[16]', 'uint64_t raw_nzcv; uint64_t state[16]').replace('FILE*f=fopen', 'FILE*z=fopen(argv[2],"wb"); FILE*f=fopen').replace('run_case();','run_case();fwrite(&raw_nzcv,1,8,z);').replace('}fclose(f);','}fclose(z);fclose(f);')
 (B/'test-arm.c').write_text(arm_c)
 run(['aarch64-linux-gnu-gcc','-static','-O2','-march=armv8.4-a+rcpc+flagm','-DCASES='+str(len(rows)),str(B/'test-arm.c'),str(B/(mode+'.S')),'-o',str(B/mode)])
 run(['qemu-aarch64-static','-cpu','max',str(B/mode),str(O/(mode+'.bin')),str(O/(mode+'-nzcv.bin'))])
 a=(O/(mode+'.bin')).read_bytes();n=(O/'native.bin').read_bytes()
 if a!=n:
  import struct
  i=next(i for i,(x,y) in enumerate(zip(a,n)) if x!=y);case=i//8320//128;sample=i//8320%128
  print('MISMATCH',mode,rows[case]['name'],sample,'word',i%8320//8,hex(struct.unpack_from('<Q',a,i//8*8)[0]),hex(struct.unpack_from('<Q',n,i//8*8)[0]),flush=True)
  raise AssertionError(mode)
print('PASS',len(rows)*128,'states per mode; defined AF/PF/CF/ZF/SF/OF, 16 GPRs, 8192 memory bytes')

assert (O/'on-nzcv.bin').read_bytes()==(O/'off-nzcv.bin').read_bytes(), 'NZCV on/off'
(O/'result.json').write_text(json.dumps(dict(task='T2348',status='PASS_DIRECTED_BANK',commands=commands,toolchains={c:run([c,'--version']).stdout.splitlines()[0] for c in ['gcc','aarch64-linux-gnu-gcc','qemu-aarch64-static']},binaries={name:sha(B/name) for name in ['native','off','on']},generated_sources={p.name:sha(p) for p in B.iterdir() if p.suffix in ['.c','.S']},cases=len(rows),states_per_mode=len(rows)*128,outputs={p.name:sha(p) for p in O.glob('*.bin')},inputs={p.name:sha(p) for p in [O/'cases.json',Path(__file__)]},scope='Single-thread native x86 vs QEMU: ordinary accesses at offsets 0/1/15/63/4095; LOCK, implicit XCHG, compare-exchange success/failure, explicit fences. 16 GPRs, 8192 memory bytes, defined flags via PUSHFQ and raw NZCV on/off. Atomic/fence emitted text identical for both modes. Does not prove weak-memory ordering or whole-game correctness; relaxed ordinary accesses intentionally remove x86 ordering. No Thor/SD.'),indent=2)+'\n')
print('PASS_RAW_NZCV_ON_OFF')
