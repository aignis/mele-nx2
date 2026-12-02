from pathlib import Path
import subprocess,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/indirect-cache-two-way';T=Path('/tmp/me1-build/t1870')
cmd=['aarch64-linux-gnu-gcc','-E','-P','-x','assembler-with-cpp','-DLIFT_INDIRECT_CACHE','-DLIFT_INDIRECT_PACKED_CACHE=1','-DLIFT_INDIRECT_HIT_PROLOGUE=1','-DLIFT_INDIRECT_TWO_WAY=1','-I'+str(O),str(O/'candidate.S')]
s=subprocess.check_output(cmd,text=True)
fast=s.split('    .macro CACHE_FAST slow')[1].split('    .endm')[0]
reader=fast[fast.index('    eor x16,x0,x0,lsr #12'):fast.index('    mrs x1,tpidr_el0')]
secondary=fast[fast.index('.Lcache_secondary'+chr(92)+'@:'):fast.rindex('.Lcache_miss')]
writer=s.split('    .macro CACHE_STORE')[1].split('    .endm')[0]
slash=chr(92)+'@'
for name in ['cache_secondary','cache_decode','cache_miss']:
 reader=reader.replace('.L'+name+slash,'.R'+name)
 secondary=secondary.replace('.L'+name+slash,'.R'+name)
writer=writer.replace('.Lpacked_skip'+slash,'.Wskip')
reader=reader.replace('    adrp x1,_start\n    add x1,x1,:lo12:_start','    mov x1,x9')
writer=writer.replace('    adrp x4,_start\n    add x4,x4,:lo12:_start','    mov x4,x2')
writer=writer.replace('.Wskip:', '    mov x0,#1\n    add sp,sp,#32\n    ret\n.Wskip:\n    mov x0,#0\n    add sp,sp,#32\n    ret')
asm='.text\n.global pack\npack:\n    sub sp,sp,#32\n    str x0,[sp,#16]\n    mov x16,x1\n'+writer+'\n.global resolve\nresolve:\n    mov x9,x1\n'+reader+'    mov x0,x16\n    ret\n'+secondary+'.Rcache_miss:\n    mov x0,#0\n    ret\n'
asm+='''.global peek
peek:
 eor x16,x0,x0,lsr #12
 and x16,x16,#2047
 adrp x2,recomp_indirect_packed_cache
 add x2,x2,:lo12:recomp_indirect_packed_cache
 add x2,x2,x1,lsl #14
 ldr x0,[x2,x16,lsl #3]
 ret
.bss
.balign 64
.hidden recomp_indirect_packed_cache
recomp_indirect_packed_cache:
.zero 32768
.section .note.GNU-stack,"",%progbits
'''
(O/'resolver.S').write_text(asm)
c=r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
extern uint64_t pack(uint64_t,uint64_t,uint64_t),resolve(uint64_t,uint64_t),peek(uint64_t,uint64_t);
int main(int argc,char **argv){
 assert(argc==2);FILE *f=fopen(argv[1],"rb");assert(f);uint64_t row[2];unsigned n=0;
 const uint64_t bases[]={0x100000000ULL,0x200000000ULL,0x123450000000ULL,0x7fff00000000ULL};
 while(fread(row,16,1,f)==1){for(unsigned i=0;i<4;i++){uint64_t b=bases[i];pack(row[0],b+row[1],b);assert(resolve(row[0],b)==b+row[1]);assert(resolve(row[0]+0x100000000ULL,b)==0);assert(resolve(row[0]^0x8000000000000000ULL,b)==0);}n++;}assert(n==75320);fclose(f);
 const uint64_t keys[]={0,1,4095,0xffffffffULL};
 for(unsigned k=0;k<4;k++)for(unsigned i=0;i<4;i++){uint64_t b=bases[i];pack(keys[k],b+0xfffffffcULL,b);assert(resolve(keys[k],b)==b+0xfffffffcULL);assert(!pack(keys[k],b,b));assert(!pack(keys[k],b+0x100000000ULL,b));assert(!pack(keys[k],b-4,b));assert(!pack(keys[k],b+1,b));assert(!pack(keys[k]+0x100000000ULL,b+4,b));}
 uint64_t b=bases[2];pack(32,b+0x1000,b);pack(4129,b+0x2000,b);
 assert(resolve(32,b)==b+0x1000 && resolve(4129,b)==b+0x2000);
 uint64_t before=peek(32,1);assert(!pack(4129,b+0x2000,b));assert(peek(32,1)==before);
 pack(2080,b+0x3000,b);assert(resolve(32,b)==0 && resolve(4129,b)==b+0x2000 && resolve(2080,b)==b+0x3000);
 puts("SOA_ASM_RESOLVER_PASS rows75320 bases4 ranges64 aliases collisions secondary duplicate-no-demotion replacement");
}
'''
(O/'resolver.c').write_text(c)
rows=R/'out/night-20261201/packed-cache-asm/rows.bin';assert rows.stat().st_size==75320*16
mutants={'actual':asm,'low32':asm.replace('eor x16,x16,x0','eor w16,w16,w0'),'split-width':asm.replace('str x6,[x4]','str w6,[x4]'),'reader-writer-mismatch':asm.replace('str x7,[x4,#16384]','str x7,[x4,#8192]')}
results=[]
for mode,body in mutants.items():
 assert mode=='actual' or body!=asm
 src=O/('resolver-'+mode+'.S');src.write_text(body);exe=T/('resolver-'+mode)
 cmd=['aarch64-linux-gnu-gcc','-static','-O2',str(O/'resolver.c'),str(src),'-o',str(exe)]
 p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
 p=subprocess.run(['qemu-aarch64-static',str(exe),str(rows)],capture_output=True,text=True,timeout=60)
 (O/('resolver-'+mode+'.log')).write_text(p.stdout+p.stderr)
 assert (p.returncode==0)==(mode=='actual'),(mode,p.stdout,p.stderr)
 results.append({'mode':mode,'rc':p.returncode,'compile_command':cmd});print(mode,p.returncode,flush=True)
(O/'resolver-results.json').write_text(json.dumps({'status':'PASS_EXTRACTED_ASM_ASLR_RANGES_REPLACEMENT_MUTANTS','rows':75320,'bases':4,'tests':results,'source_sha256':hashlib.sha256((O/'candidate.S').read_bytes()).hexdigest(),'row_fixture':{'path':str(rows.relative_to(R)),'sha256':hashlib.sha256(rows.read_bytes()).hexdigest(),'scope':'Inherited I02 frozen numerical test vectors, not I07 ELF destination certification'},'adaptations':['CPP selects exact ON instruction sequences','Inject base argument in place of ADRP+ADD _start only','Return decoded pointer rather than branch; no gates/quota in this extraction, covered in real-provider banks','Test-only ASM peek for duplicate-no-demotion; no C payload accessor in production'],'limits':['Synthetic base biases, no actual loader ASLR execution','Width mutant corrupts payload; two-store mixed-visibility witness inherited from existing herd litmus, no hardware atomicity claim']},indent=2)+'\n')
