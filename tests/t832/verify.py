"""Independent forward certificate verifier; does not import the optimizer."""
import re
SAFE=frozenset("mov movz movn movk adr adrp add sub and orr orn eor eon bic mvn neg lsl lsr asr ror lslv lsrv asrv rorv ubfx sbfx bfi bfxil extr uxtb uxth uxtw sxtb sxth sxtw clz cls rbit rev rev16 rev32 mul mneg madd msub umulh smulh nop dmb dsb isb yield str strb strh stur sturb sturh stp stnp stlr stlrb stlrh ldr ldrb ldrh ldrsb ldrsh ldrsw ldur ldurb ldurh ldursb ldursh ldursw ldp ldnp ldpsw ldar ldarb ldarh ldapr ldaprb ldaprh".split())
WRITERS=frozenset("adds subs cmp cmn ands bics tst negs fcmp fcmpe".split())
def verify(before,after,audit):
    lines=before.splitlines(keepends=True);gone={a['line']-1 for a in audit}
    assert len(gone)==len(audit)
    assert ''.join(s for i,s in enumerate(lines) if i not in gone)==after
    for i in gone:assert lines[i].split('//')[0].strip()=='cfinv'
    # Function boundaries and opaque directives are observations, including falling through.
    code=[];labels={};pending=[]
    for ln,s in enumerate(lines):
        s=s.split('//')[0].strip()
        if not s:continue
        if s.endswith(':'):
            pending.append(s[:-1]);continue
        if s.startswith('.') and not s.startswith(('.inst','.word','.long','.quad')):continue
        for label in pending:labels[label]=len(code)
        pending=[];code.append((ln,s))
    byline={ln:i for i,(ln,_) in enumerate(code)}
    starts={v for k,v in labels.items() if k.startswith('_fn_')}
    memo={};visiting=set()
    def walk(i):
        if i in memo:return memo[i]
        if i>=len(code) or i in visiting or i in starts:return False
        visiting.add(i);s=code[i][1];op=s.split()[0];args=s[len(op):].strip();ok=False
        if op in WRITERS or (op=='msr' and re.fullmatch(r'nzcv,\s*(?:x(?:[0-9]|[12][0-9]|30)|xzr)',args)):ok=True
        elif op=='b':ok=args in labels and walk(labels[args])
        elif op in ('cbz','cbnz','tbz','tbnz'):
            target=args.split(',')[-1].strip();ok=target in labels and walk(i+1) and walk(labels[target])
        elif op in SAFE:ok=walk(i+1)
        visiting.remove(i);memo[i]=ok;return ok
    for ln in gone:
        assert walk(byline[ln]+1),('unproved deletion',ln+1)
    return len(gone)
