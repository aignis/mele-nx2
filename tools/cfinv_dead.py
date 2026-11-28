"""Deletion-only CFINV pass. CarryDead is a must-overwrite property.
Own lossless CFG parser; unlike the old scratch liveness, calls and exits
observe C. Unknowns observe C. Cycles without an unconditional kill stay live.
No register, PF/AF, barrier or ABI rewrite is permitted.
"""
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

UNEXPANDED=re.compile(r'^\s*\.(?:macro|endm|rept|endr|irp|irpc|if\w*|else\w*|endif|include)\b',re.M|re.I)
LABEL=re.compile(r'^([A-Za-z_.$][\w.$]*|[0-9]+):\s*(.*)$')
META={'.globl','.global','.type','.size'}
def functions(lines):
    """Keep every opaque node; directives which can alter parsing exclude the unit.
    Function recognition matches the original corpus. Labels can be dotted/numeric,
    duplicated, or precede an instruction. Ambiguous targets never prove CarryDead.
    """
    text='\n'.join(lines)
    if UNEXPANDED.search(text) or '/*' in text or '*/' in text or '\\' in text:return
    fn=None;nodes=[];labels={}
    for ln,raw in enumerate(lines):
        s=raw.split('//')[0].strip()
        while True:
            m=LABEL.match(s)
            if not m:break
            label,s=m.groups()
            if re.fullmatch(r'_fn_0x[0-9a-fA-F]+',label):
                if fn:yield fn,nodes,labels
                fn=label;nodes=[];labels={}
            labels.setdefault(label,[]).append(len(nodes))
        if not s or not fn:continue
        op=s.split()[0].lower();rest=s[len(op):].strip()
        if op in META and ';' not in s:continue
        target=None;kind='seq'
        if ';' in s or s.startswith('#'):op='opaque'
        elif op=='b':kind='jump';target=rest
        elif op.startswith('b.') or op in ('cbz','cbnz','tbz','tbnz'):kind='cond';target=rest.split(',')[-1].strip()
        elif op in ('bl','blr'):kind='call'
        elif op in ('ret','br'):kind='exit'
        nodes.append((ln,op,0,0,target,kind))
    if fn:yield fn,nodes,labels

def resolve(target,k,labels):
    positions=labels.get(target,[])
    m=re.fullmatch(r'(\d+)([fb])',target or '')
    if m:
        candidates=[v for v in labels.get(m[1],[]) if (v>k if m[2]=='f' else v<=k)]
        positions=(candidates[:1] if m[2]=='f' else candidates[-1:])
    return positions[0] if len(positions)==1 else None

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
                dest=resolve(tgt,k,labels)
                if dest is not None and dest<n and not (tgt or '').startswith('_fn_'):ns.append(dest)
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
