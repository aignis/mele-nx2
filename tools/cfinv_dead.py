"""Deletion-only CFINV pass. CarryDead is a must-overwrite property.
Reuse function CFG from rewrite_flagm2; unlike scratch liveness, calls and exits
observe C. Unknowns observe C. Cycles without an unconditional kill stay live.
No register, PF/AF, barrier or ABI rewrite is permitted.
"""
from rewrite_flagm2 import functions
import re
# Explicit non-flag-writing forms. New instructions default to a C observation.
PRESERVE=set("mov movz movn movk adr adrp add sub and orr orn eor eon bic mvn neg lsl lsr asr ror lslv lsrv asrv rorv ubfx sbfx bfi bfxil extr uxtb uxth uxtw sxtb sxth sxtw clz cls rbit rev rev16 rev32 mul mneg madd msub umulh smulh nop dmb dsb isb yield str strb strh stur sturb sturh stp stnp stlr stlrb stlrh ldr ldrb ldrh ldrsb ldrsh ldrsw ldur ldurb ldurh ldursb ldursh ldursw ldp ldnp ldpsw ldar ldarb ldarh ldapr ldaprb ldaprh".split())
KILL=set("adds subs cmp cmn ands bics tst negs fcmp fcmpe".split())
def effect(op,s):
    if op in KILL:return 'kill'
    if op=='msr' and re.fullmatch(r'msr\s+nzcv,\s*(?:x(?:[0-9]|[12][0-9]|30)|xzr)',s):return 'kill'
    if op in PRESERVE or op in ('b','cbz','cbnz','tbz','tbnz'):return 'pass'
    # All conditional flag readers, MRS, partial writers, calls and opaque code are live.
    return 'read'

def rewrite(text):
    lines=text.splitlines(keepends=True);deleted=set();audit=[]
    for fn,insns,labels in functions([l.rstrip('\r\n') for l in lines]):
        n=len(insns);succ=[];effects=[]
        for k,(line,op,_,__,tgt,kind) in enumerate(insns):
            s=lines[line].split('//')[0].strip();eff=effect(op,s);ns=[]
            if kind in ('exit','call'):eff='read'
            if kind in ('seq','call','cond'):
                if k+1<n:ns.append(k+1)
                else:eff='read'
            if kind in ('jump','cond'):
                if tgt in labels and labels[tgt]<n:ns.append(labels[tgt])
                else:eff='read'
            succ.append(ns);effects.append(eff)
        CarryDead=[False]*n;changed=True
        while changed:
            changed=False
            for k in range(n-1,-1,-1):
                v=effects[k]=='kill' or (effects[k]=='pass' and bool(succ[k]) and all(CarryDead[j] for j in succ[k]))
                if v and not CarryDead[k]:CarryDead[k]=True;changed=True
        for k,(line,op,*_) in enumerate(insns):
            if op=='cfinv' and lines[line].split('//')[0].strip()=='cfinv' and succ[k] and all(CarryDead[j] for j in succ[k]):
                deleted.add(line);audit.append({'function':fn,'line':line+1})
    return ''.join(l for i,l in enumerate(lines) if i not in deleted),audit
