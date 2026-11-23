"""Execute two-producer guest blocks, with real v2 context/callback, on/off liveness."""
import argparse,hashlib,json,subprocess,sys,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--lifter',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
commands=[]
def run(args,log):
 args=list(map(str,args));commands.append(args);r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);log.write_bytes(r.stdout)
 if r.returncode:raise RuntimeError((args[0],r.returncode,log))
 return r.stdout

def unix(p):
 s=Path(p).resolve().as_posix();return '/mnt/'+s[0].lower()+s[2:]
image=bytearray(65536);lines=['.section __TEXT,__recomp_guest,regular,pure_instructions'];entries=[];sites=[]
for i,first in enumerate(['83c005','83e805','83f005','83e005','83c805','83f805','85c0','f7d8','d1e0','d1e8','d1f8']):
 entry=0x1000+i*0x100;pc=entry;entries.append(entry)
 lines+=['.globl _fn_0x%x'%entry,'_fn_0x%x:'%entry,'L_fn_0x%x_loc_0x%x:'%(entry,entry)]
 def add(code,block=False):
  global pc
  if block:lines.append('L_fn_0x%x_loc_0x%x:'%(entry,pc))
  raw=bytes.fromhex(code);image[pc:pc+len(raw)]=raw;lines.append('    // 0x%x: fixture %s'%(pc,code));pc+=len(raw)
 add('8b07');sites.append(pc);add(first);add('034704');add('894710');add('0f9a4708');add('0f904709')
 for jump,offset in [('7a06','0a'),('7406','0b'),('7006','0c')]:
  add(jump);add('c647'+offset+'00',True);add('eb04');add('c647'+offset+'01',True)
  lines.append('L_fn_0x%x_loc_0x%x:'%(entry,pc))
 add('c3')
(out/'image.bin').write_bytes(image);(out/'code_001.s').write_text('\n'.join(lines)+'\n')
exe=(a.lifter.resolve().parent/'relift.exe')
assert exe.exists(),exe
for mode in ['on','off']:
 args=[exe]+(['--no-liveness'] if mode=='off' else [])+[out/'image.bin',out/'code_001.s',out/mode]
 run(args,out/(mode+'-emit.txt'))
 run([sys.executable,root/'tools/macho_asm_to_elf.py',out/mode/'code_001.s',out/mode/'elf.s'],out/(mode+'-elf.txt'))
 run([sys.executable,root/'scripts/prepare_cpu_chunk.py',out/mode/'elf.s',out/mode/'cpu.s'],out/(mode+'-lower.txt'))
 report=json.loads((out/mode/'relift.json').read_text());assert report['skip_flags_count']==(11 if mode=='on' else 0),report
# Same harness/source on both architectures; native runs original guest bytes.
decls=''.join('extern void _fn_0x%x(void);\n'%e for e in entries)
header='static const unsigned entries[]={'+','.join(hex(e) for e in entries)+'};\n#ifndef _WIN32\n'+decls+'static void (*const funcs[])(void)={'+','.join('_fn_0x%x'%e for e in entries)+'};\n#endif\n'
(out/'cases.h').write_text(header)
harness=r'''#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <windows.h>
#define SYSV __attribute__((sysv_abi))
#else
#include "guest_context.h"
extern uint64_t call_guest_cb(void*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
#endif
#include "cases.h"
int main(int argc,char **argv){
 if(argc!=3)return 2;
#ifdef _WIN32
 uint8_t *arena=VirtualAlloc(NULL,65536,MEM_COMMIT|MEM_RESERVE,PAGE_EXECUTE_READWRITE);
#else
 uint8_t *arena=calloc(1,65536);LiftGuestContext context;
#endif
 if(!arena)return 3;
#ifdef _WIN32
 FILE *in=fopen(argv[1],"rb");if(!in)return 4;if(fread(arena,1,65536,in)!=65536)return 5;fclose(in);
#endif
 FILE *f=fopen(argv[2],"wb");if(!f)return 6;
 uint32_t values[]={0,1,2,3,0x7fffffff,0x80000000,0xffffffff,0x12345678,0xfffffffb,0x80000005,0x7ffffffa,0xaaaaaaaa,0x55555555,0x80,0x7f,0xff};
 for(unsigned fn=0;fn<11;fn++)for(unsigned i=0;i<256;i++){
  uint8_t *m=arena+0x3000;memset(m,0xa5,32);uint32_t x=values[i/16],y=values[i%16];memcpy(m,&x,4);memcpy(m+4,&y,4);
#ifdef _WIN32
  ((void(SYSV*)(void*))(arena+entries[fn]))(m);
#else
  lift_guest_context_reset(&context);context.pf=i&1;context.af=i&1;context.df=i&1;lift_guest_context_activate(&context);
  call_guest_cb(funcs[fn],(uint64_t)arena,0x4000,0xf000,0x3000,0,0);
#endif
  if(fwrite(m,32,1,f)!=1)return 7;
 }
 if(fclose(f))return 8;puts("SKIPFLAGS_EXECUTED functions=11 trials=256 records=2816");return 0;
}
'''
(out/'harness.c').write_text(harness)
clang='C:/Program Files/LLVM/bin/clang.exe'
run([clang,'-O2','-w',out/'harness.c','-o',out/'native.exe'],out/'native-build.txt');run([out/'native.exe',out/'image.bin',out/'native.bin'],out/'native-run.txt')
# Executable negative: stale PF even though the live ADD still produces NZCV.
text=(out/'on/cpu.s').read_text();bad,n=re.subn(r'(?m)^(\s*)strb\s+w[0-9]+,\s*\[x[0-9]+,\s*#(?:0x9c|156)\]$',r'\1nop // negative: drop PF store',text)
assert n>0, 'PF store not identified'
(out/'stale-pf').mkdir();(out/'stale-pf/cpu.s').write_text(bad)
# Second executable negative: invert emitted b.eq branch consumers (JP and JE), retaining all producers.
bad2,n2=re.subn(r'(?m)^(\s*)b\.eq(\s+L_fn_[^\n]+)$',r'\1b.ne\2',text)
assert n2>0,'parity branches not identified'
(out/'wrong-branch').mkdir();(out/'wrong-branch/cpu.s').write_text(bad2)
results={};native=(out/'native.bin').read_bytes();assert len(native)==2816*32
for mode in ['on','off','stale-pf','wrong-branch']:
 d=out/mode
 args=['wsl','-e','aarch64-linux-gnu-gcc','-O2','-static','-march=armv8.5-a','-I'+unix(root/'runtime/bare'),'-I'+unix(out),unix(out/'harness.c'),unix(d/'cpu.s'),unix(root/'runtime/bare/guest_context.c'),unix(root/'runtime/bare/guest_context.S'),unix(root/'runtime/bare/guest_call.S'),'-o',unix(d/'probe.elf')]
 run(args,d/'build.txt');run(['wsl','-e','qemu-aarch64-static','-cpu','max',unix(d/'probe.elf'),unix(out/'image.bin'),unix(d/'arm.bin')],d/'run.txt')
 arm=(d/'arm.bin').read_bytes();assert len(arm)==len(native)
 mismatches=[i for i in range(2816) if arm[i*32:(i+1)*32]!=native[i*32:(i+1)*32]]
 assert bool(mismatches)==(mode not in ['on','off']),(mode,len(mismatches))
 results[mode]={'records':2816,'mismatching_records':len(mismatches),'first_mismatch':mismatches[:1],'elf_sha256':hashlib.sha256((d/'probe.elf').read_bytes()).hexdigest()}
assert (out/'on/arm.bin').read_bytes()==(out/'off/arm.bin').read_bytes()
# Confirm that SkipFlags changes the first producer's assembly, rather than merely its metadata.
changed=[]
for site in sites:
 def segment(mode):
  t=(out/mode/'code_001.s').read_text();start=t.index('    // 0x%x:'%site);end=t.find('    // 0x',start+5);return t[start:end if end>=0 else len(t)]
 on,off=segment('on'),segment('off');assert on!=off,hex(site)
 assert 'parity' not in on.lower() or len(on)<len(off)
 changed.append({'site':hex(site),'on_bytes':len(on),'off_bytes':len(off)})
(out/'results.json').write_text(json.dumps({'status':'PASS','scope':'11 emitted two-producer blocks, native x86 vs AArch64 real callback/context; JP/SETP/JO/SETO/JE','results':results,'dead_producers_changed_assembly':changed,'negative_edits':{'dropped_PF_stores':n,'inverted_eq_branch_consumers':n2},'commands':commands},indent=2)+'\n');print('SKIPFLAGS_EXECUTION_PASS',results)
