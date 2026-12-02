"""Deterministic instruction interleavings for exact two-W-store/read mutants."""
from pathlib import Path
import subprocess,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/packed-cache-asm';T=Path('/tmp/me1-build/t1841')
s=r'''
.text
.global split_store_witness
split_store_witness:
 adrp x4,payload
 add x4,x4,:lo12:payload
 mov x2,#1
 orr x2,x2,x2,lsl #32
 str x2,[x4]
 // B's low store becomes visible before its high store. A was complete.
 mov w3,#2
 str w3,[x4]
 ldr x0,[x4]
 str w3,[x4,#4]
 ret
.global split_read_witness
split_read_witness:
 adrp x4,payload
 add x4,x4,:lo12:payload
 mov x2,#1
 orr x2,x2,x2,lsl #32
 str x2,[x4]
 ldr w5,[x4]
 mov x2,#2
 orr x2,x2,x2,lsl #32
 str x2,[x4]
 ldr w6,[x4,#4]
 orr x0,x5,x6,lsl #32
 ret
.bss
.balign 64
.hidden payload
payload: .zero 8
.section .note.GNU-stack,"",%progbits
'''
c=r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
extern uint64_t split_store_witness(void),split_read_witness(void);
static int legal(uint64_t x){return x==0||x==0x100000001ULL||x==0x200000002ULL;}
int main(void){uint64_t w=split_store_witness(),r=split_read_witness();assert(w==0x100000002ULL&&!legal(w));assert(r==0x200000001ULL&&!legal(r));puts("EXACT_SPLIT_MUTANTS_REJECTED store=RA_KB read=RB_KA; deterministic instruction schedules, not physical stress");}
'''
(O/'split-witness.S').write_text(s);(O/'split-witness.c').write_text(c)
cmd=['aarch64-linux-gnu-gcc','-static','-O2',str(O/'split-witness.c'),str(O/'split-witness.S'),'-o',str(T/'split-witness')];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
p=subprocess.run(['qemu-aarch64-static',str(T/'split-witness')],capture_output=True,text=True,timeout=60);assert p.returncode==0,p.stderr;(O/'split-witness.log').write_text(p.stdout+p.stderr)
(O/'split-witness.json').write_text(json.dumps(dict(status='PASS_EXACT_SPLIT_MUTANTS_REJECTED',command=cmd,rc=p.returncode,sources={n:hashlib.sha256((O/n).read_bytes()).hexdigest() for n in ['split-witness.c','split-witness.S']},limit='Deterministic legal instruction schedules; complementary to reused mixed-width herd witnesses, no physical weak-order claim'),indent=2));print(p.stdout)
