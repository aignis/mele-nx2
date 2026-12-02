"""Actual instruction extraction with injected immutable base for ASLR oracle."""
from pathlib import Path
import struct,json,subprocess,hashlib
H=Path(__file__).resolve().parent;R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/packed-cache-asm';T=Path('/tmp/me1-build/t1841')
s=(H/'candidate.S').read_text();writer=s.split('    .macro CACHE_STORE\n#if LIFT_INDIRECT_PACKED_CACHE\n')[1].split('#else')[0];reader=s.split('#if LIFT_INDIRECT_PACKED_CACHE\n    adrp x1,recomp_indirect_packed_cache')[1].split('#else')[0];reader='    adrp x1,recomp_indirect_packed_cache'+reader
# All payload operations and bounds instructions unchanged. Base is argument rather than _start; no arbitrary target execution.
w=writer.replace('    adrp x4,_start\n    add x4,x4,:lo12:_start','    mov x4,x2').replace('.Lpacked_skip\\@','9f').replace('9f:\n','9:\n')
w=w.replace('9:\n','    mov x0,#1\n    add sp,sp,#32\n    ret\n9:\n    mov x0,#0\n    add sp,sp,#32\n    ret\n')
r=reader.replace('    adrp x1,_start\n    add x1,x1,:lo12:_start','    mov x1,x9').replace('.Lcache_miss\\@','9f')
asm='.text\n.global pack\npack:\n    sub sp,sp,#32\n    str x0,[sp,#16]\n    mov x16,x1\n'+w+'\n.global resolve\nresolve:\n    mov x9,x1\n    eor x17,x0,x0,lsr #12\n    and x17,x17,#4095\n'+r+'    mov x0,x16\n    ret\n9:\n    mov x0,#0\n    ret\n.bss\n.balign 64\n.hidden recomp_indirect_packed_cache\nrecomp_indirect_packed_cache:\n.zero 32768\n.section .note.GNU-stack,"",%progbits\n'
(O/'resolver.S').write_text(asm)
# Parse exact parent rows using already-reviewed parser, and independently check count/range/exec.
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns)
v=json.loads((R/'out/night-20261201/I02-quota-native/verification.json').read_text());ep=R/v['artifacts']['elf_final']['path'];assert hashlib.sha256(ep.read_bytes()).hexdigest()==v['artifacts']['elf_final']['sha256']
b,ss,sy,ph=ns['read'](ep);a=sy['recomp_dispatch_rows'][3]
for sec in ss.values():
 if sec[1]!=8 and sec[3]<=a and a+75320*16<=sec[3]+sec[5]:raw=b[sec[4]+a-sec[3]:sec[4]+a-sec[3]+75320*16];break
rows=list(struct.iter_unpack('<QQ',raw));assert len(rows)==75320 and sy['_start'][3]==0 and sy['_start'][1]&3==2
for k,t in rows:assert k<=0xffffffff and 0<t<=0xffffffff and t%4==0 and any(p[0]==1 and p[1]&1 and p[3]<=t<p[3]+p[5] for p in ph)
(O/'rows.bin').write_bytes(raw)
c=r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
extern uint64_t pack(uint64_t,uint64_t,uint64_t),resolve(uint64_t,uint64_t);
int main(int argc,char **argv){
 assert(argc==2);FILE *f=fopen(argv[1],"rb");assert(f);uint64_t row[2];unsigned n=0;
 const uint64_t bases[]={0x100000000ULL,0x200000000ULL,0x123450000000ULL,0x7fff00000000ULL};
 while(fread(row,16,1,f)==1){for(unsigned i=0;i<4;i++){uint64_t b=bases[i];assert(pack(row[0],b+row[1],b)==1);assert(resolve(row[0],b)==b+row[1]);assert(resolve(row[0]+0x100000000ULL,b)==0);assert(resolve(row[0]^0x8000000000000000ULL,b)==0);}n++;}assert(n==75320);fclose(f);
 const uint64_t keys[]={0,1,4095,0xffffffffULL};
 for(unsigned k=0;k<4;k++)for(unsigned i=0;i<4;i++){uint64_t b=bases[i];assert(pack(keys[k],b+0xfffffffcULL,b));assert(resolve(keys[k],b)==b+0xfffffffcULL);assert(!pack(keys[k],b,b));assert(!pack(keys[k],b+0x100000000ULL,b));assert(!pack(keys[k],b-4,b));assert(!pack(keys[k],b+1,b));assert(!pack(keys[k]+0x100000000ULL,b+4,b));}
 puts("ASM_RESOLVER_PASS rows75320 bases4 including negative-bias-from-0x200000000 high64-aliases uint32-boundaries rejected-fills");
}
'''
(O/'resolver.c').write_text(c)
results=[]
for mode in ['actual','low32']:
 src=O/('resolver-'+mode+'.S');src.write_text(asm if mode=='actual' else asm.replace('eor x3,x3,x0','eor w3,w3,w0'))
 cmd=['aarch64-linux-gnu-gcc','-static','-O2',str(O/'resolver.c'),str(src),'-o',str(T/('resolver-'+mode))];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
 p=subprocess.run(['qemu-aarch64-static',str(T/('resolver-'+mode)),str(O/'rows.bin')],capture_output=True,text=True,timeout=60);(O/('resolver-'+mode+'.log')).write_text(p.stdout+p.stderr);assert (p.returncode==0)==(mode=='actual'),p.stdout+p.stderr
 results.append(dict(mode=mode,rc=p.returncode,mutant_rejected=mode=='low32',command=cmd));print(mode,p.returncode,p.stdout[-300:])
# Deterministic split-width counterexample: assembly stores only one half, leaving incompatible RVA from prior fill.
split=asm.replace('    str x6,[x4]','    str w6,[x4]')
(O/'resolver-split.S').write_text(split)
p=subprocess.run(['aarch64-linux-gnu-gcc','-static','-O2',str(O/'resolver.c'),str(O/'resolver-split.S'),'-o',str(T/'resolver-split')],capture_output=True,text=True);assert not p.returncode,p.stderr
p=subprocess.run(['qemu-aarch64-static',str(T/'resolver-split'),str(O/'rows.bin')],capture_output=True,text=True,timeout=60);assert p.returncode!=0;(O/'resolver-split.log').write_text(p.stdout+p.stderr);results.append(dict(mode='split-width-missing-upper-store',rc=p.returncode,mutant_rejected=True,limit='width corruption; actual two-STR-W mixed-interleaving witness inherited from herd split litmus'))
(O/'resolver-results.json').write_text(json.dumps(dict(status='PASS_QEMU_ASM_RESOLVER_BOUNDED',rows=len(rows),tests=results,source_sha256=hashlib.sha256((H/'candidate.S').read_bytes()).hexdigest(),adaptations=['Inject immutable base argument instead of ADRP+ADD _start','return pointer rather than branch; no quota/gates here; tested separately','C never accesses payload; ASM BSS only, no reset'],limits=['synthetic biases; no actual loader ASLR execution','two-store split interleaving modeled separately; QEMU does not establish atomicity']),indent=2))
